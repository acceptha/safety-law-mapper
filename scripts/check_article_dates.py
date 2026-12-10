#!/usr/bin/env python
r"""기록된 valid_from 이 그 뒤의 개정을 놓쳤는지 대조한다.

`valid_from` 은 **요약이 서술하는 의무의 시행일**이다(docs/CONTRIBUTING.md).
조문 페이지의 `<개정 YYYY. M. D.>` 는 공포일이고, 시행일은 공포일보다 빠를 수
없다. 그래서 판정은 한쪽 방향으로만 한다.

    기록값 < 그 조문에 붙은 개정 태그의 날짜  →  그 개정을 놓쳤을 수 있다

"공포됐으나 아직 시행 전"인 개정은 잡지 않는다 — 그건 낡은 게 아니다.

**놓친 게 아니라 무관한 개정**도 있다. 제87조는 2024. 6. 28. 제8항·제9항이
개정됐지만 제1항만 요약한 항목의 시행일은 2011-07-06 그대로다. 이런 항목은
`data/amendments/osh-rule.yaml` 의 `unchanged_since` 에 (매핑, 조문, 날짜)별로
뒤의 부령 번호와 이유를 적는다. 이 스크립트는 기록이 **기록값 뒤의 개정 전부**를
가리킬 때만 그 항목을 통과시킨다. 그래서

  - 기록 없이 이른 날짜를 적으면 걸린다.
  - 기록을 남긴 뒤 조문이 또 개정되면(스냅샷을 다시 뜨면) 기록이 그 부령을
    가리키지 않으므로 다시 걸린다 — 새 개정을 읽고 기록을 고쳐야 통과한다.
  - 더는 필요 없는 기록(기록값 뒤에 개정이 없는 조문)도 걸린다.

날짜표는 law.go.kr 조문 본문에서 뜬다. 본문은 lsInfoR.do 가 돌려주며, 주소의
lsiSeq·efYd 는 연혁 목록(/LSW/lsHstListR.do?lsId=007363)에서 현행 판의 값을 읽는다.

    python scripts/check_article_dates.py --snapshot \
        "https://www.law.go.kr/LSW/lsInfoR.do?lsiSeq=273603&efYd=20260302" \
        > tests/fixtures/osh-rule-amendments-YYYY-MM-DD.json
    python scripts/check_article_dates.py tests/fixtures/osh-rule-amendments-YYYY-MM-DD.json

낡은 것이 나오면 숫자만 바꾸지 말 것. 그 개정이 무엇을 바꿨는지 연혁의 앞뒤 판을
나란히 읽는다. 요약한 의무가 바뀌었으면 요약과 시행일(부칙)을 고치고, 바뀌지
않았으면 `unchanged_since` 에 적는다.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

import yaml

from safety_law_mapper.amendments import AmendmentTable

REPO_ROOT = Path(__file__).resolve().parent.parent
LAW_ID = "osh-rule"

_ARTICLE = re.compile(r"^\s*(제\d+조(?:의\d+)?)\(")
# 편·장·절·관 제목에도 <개정>·<신설> 태그가 붙는다. 앞 조문의 것으로 세지 않는다.
_NOT_ARTICLE = re.compile(r"^\s*제\d+(?:편|장|절|관)\s|^\s*제\d+조(?:의\d+)?\s+삭제")
_TAG = re.compile(r"<(?:개정|신설)[^>]*>|\[(?:전문개정|본조신설|제목개정)[^\]]*\]")
_DATE = re.compile(r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.")
_ADDENDA = re.compile(r"부\s*칙\s*<")


def page_text(page: str) -> str:
    """lsInfoR.do 가 돌려준 HTML 을 줄 단위 본문으로 편다. 개정 태그는 남긴다."""
    page = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", "", page)
    page = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", page)
    page = re.sub(r"<(?![개신])[^>]*>", "", page)
    return html.unescape(page)


def history_from_text(text: str) -> dict[str, list[str]]:
    """조문 → 그 조문에 붙은 개정 태그 날짜 전부(오름차순). 태그 없는 조문은 뺀다."""
    found: dict[str, set[str]] = {}
    current = None
    for line in text.split("\n"):
        if _ADDENDA.search(line):  # 부칙의 조문 번호는 본칙과 겹친다
            break
        match = _ARTICLE.match(line)
        if match:
            current = match.group(1)
        elif _NOT_ARTICLE.match(line):
            current = None
        if current is None:
            continue
        for tag in _TAG.findall(line):
            for year, month, day in _DATE.findall(tag):
                found.setdefault(current, set()).add(f"{year}-{int(month):02d}-{int(day):02d}")
    return {ref: sorted(dates) for ref, dates in sorted(found.items())}


def load_history(path: Path) -> dict[str, list[str]]:
    return _normalize(json.loads(path.read_text(encoding="utf-8")))


def _normalize(history: dict) -> dict[str, list[str]]:
    """값이 날짜 하나인 옛 형식(마지막 개정일만)도 받는다."""
    return {
        ref: sorted([dates] if isinstance(dates, str) else dates)
        for ref, dates in history.items()
        if dates
    }


def _entries(mappings_dir: Path):
    for path in sorted(mappings_dir.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for law in data["applicable_laws"]:
            if law["law_id"] != LAW_ID:
                continue
            for article in law["articles"]:
                yield path.name, data["mapping_id"], article["article_ref"], str(article["valid_from"])


def stale_entries(
    mappings_dir: Path, history: dict, table: AmendmentTable | None = None
) -> list[tuple]:
    """(파일, 조문, 기록값, 마지막 개정 공포일, 이유) 목록. 날짜표에 없는 조문은 건너뛴다.

    기록값 뒤에 개정이 있어도 `unchanged_since` 가 그 개정 전부를 가리키면 통과한다.
    """
    history = _normalize(history)
    found = []
    for name, mapping_id, ref, recorded in _entries(mappings_dir):
        later = [d for d in history.get(ref, []) if d > recorded]
        if not later:
            continue
        record = table.unchanged_record(mapping_id, ref, recorded) if table else None
        if record is None:
            why = "unchanged_since 기록 없음"
        else:
            named = sorted(table.promulgated_on(n) or f"제{n}호?" for n in record.later_amendments)
            if named == later:
                continue
            why = (
                f"unchanged_since 가 가리킨 개정({', '.join(named)})이"
                f" 기록값 뒤의 개정({', '.join(later)})과 다릅니다"
            )
        found.append((name, ref, recorded, later[-1], why))
    return found


def unneeded_records(mappings_dir: Path, history: dict, table: AmendmentTable) -> list[str]:
    """기록값 뒤에 개정이 없는데 남아 있는 `unchanged_since` 기록."""
    history = _normalize(history)
    recorded = {(m, ref, vf) for _, m, ref, vf in _entries(mappings_dir)}
    problems = []
    for record in table.unchanged_since:
        if record.key not in recorded:
            continue  # 짝 없는 기록은 slm validate 가 잡는다
        if not any(d > record.valid_from for d in history.get(record.article_ref, [])):
            problems.append(
                f"{record.mapping_id} {record.article_ref} {record.valid_from}:"
                f" 이 날짜 뒤에 개정된 적이 없는 조문입니다 — unchanged_since 에서 지웁니다"
            )
    return problems


def load_table(data_dir: Path) -> AmendmentTable | None:
    path = data_dir / "amendments" / f"{LAW_ID}.yaml"
    if not path.is_file():
        return None
    return AmendmentTable.from_doc(yaml.safe_load(path.read_text(encoding="utf-8")), path.name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dates", type=Path, nargs="?", help="조문 → 개정 공포일 목록 JSON")
    parser.add_argument("--snapshot", metavar="URL", help="law.go.kr 본문에서 날짜표를 떠서 출력")
    parser.add_argument("--data", type=Path, default=REPO_ROOT / "data")
    args = parser.parse_args()

    if args.snapshot:
        request = urllib.request.Request(args.snapshot, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
            page = response.read().decode("utf-8", "replace")
        history = history_from_text(page_text(page))
        if not history:
            print("개정 태그를 하나도 찾지 못했습니다 — 주소를 확인하세요", file=sys.stderr)
            return 1
        body = ",\n".join(
            f"{json.dumps(ref, ensure_ascii=False)}: {json.dumps(dates)}"
            for ref, dates in history.items()
        )
        sys.stdout.write("{\n" + body + "\n}\n")
        return 0
    if args.dates is None:
        parser.error("날짜표 JSON 또는 --snapshot 이 필요합니다")

    history = load_history(args.dates)
    table = load_table(args.data)
    mappings = args.data / "mappings"
    rows = stale_entries(mappings, history, table)
    unneeded = unneeded_records(mappings, history, table) if table else []
    if not rows and not unneeded:
        print("✅ 기록된 시행일 이후의 개정은 모두 확인된 것입니다")
        return 0

    if rows:
        print(f"⚠️ 기록 이후 개정된 조문 {len(rows)}건 — 원문을 읽고 확인하세요\n")
        for name, ref, recorded, amended, why in rows:
            print(f"  {name:32} {ref:12} 기록 {recorded}  <  개정 {amended}  ({why})")
    if unneeded:
        print(f"\n⚠️ 필요 없는 unchanged_since 기록 {len(unneeded)}건\n")
        for line in unneeded:
            print(f"  {line}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
