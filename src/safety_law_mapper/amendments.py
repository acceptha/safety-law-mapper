"""개정 부령의 공포일·시행일 표와 valid_from 대조 (#22).

`valid_from` 은 시행일이다. 조문 페이지의 `<개정 YYYY. M. D.>` 는 공포일이라
그대로 옮겨 적기 쉽고, 스키마는 날짜 형식만 보므로 그 실수를 잡지 못한다.
`data/amendments/<law_id>.yaml` 은 사람이 law.go.kr 원문으로 확인해 적은
부령별 시행일 표이고, 여기서는 매핑의 날짜가 그 표에 있는 시행일인지 본다.

표가 없는 법령은 검사하지 않는다.

`valid_from` 은 조 단위가 아니라 **요약이 서술하는 의무** 단위다. 조문이 나중에
개정됐어도 요약한 항·호가 그대로면 이른 날짜가 맞다. 그런 항목은 표의
`unchanged_since` 에 (매핑, 조문, 날짜)별로 "뒤의 어느 부령이 왜 무관한지"를
적어 둔다. 이 기록이 없는 이른 날짜는 `scripts/check_article_dates.py` 가 낡은
값으로 잡는다.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from pathlib import Path


def iter_amendment_files(data_dir: Path) -> list[Path]:
    return sorted((data_dir / "amendments").glob("*.yaml"))


@dataclass(frozen=True)
class Deferral:
    enforced_on: str
    scope: str  # "article" | "partial"
    articles: frozenset[str]
    clause: str


@dataclass(frozen=True)
class Amendment:
    number: int
    promulgated_on: str
    enforced_on: str
    deferrals: tuple[Deferral, ...] = ()

    def wholly_deferred(self, article_ref: str) -> Deferral | None:
        for d in self.deferrals:
            if d.scope == "article" and article_ref in d.articles:
                return d
        return None

    def allows(self, article_ref: str, date: str) -> bool:
        if date == self.enforced_on and not self.wholly_deferred(article_ref):
            return True
        return any(
            date == d.enforced_on and article_ref in d.articles for d in self.deferrals
        )


@dataclass(frozen=True)
class UnchangedSince:
    """뒤의 개정이 요약한 의무를 바꾸지 않아 이른 valid_from 을 유지하는 항목."""

    mapping_id: str
    article_ref: str
    valid_from: str
    later_amendments: tuple[int, ...]
    reason: str

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.mapping_id, self.article_ref, self.valid_from)


@dataclass(frozen=True)
class AmendmentTable:
    law_id: str
    file_name: str
    amendments: tuple[Amendment, ...]
    # (mapping_id, article_ref, valid_from) — 규칙 도입 전부터 있던 위반
    known_exceptions: frozenset[tuple[str, str, str]] = field(default_factory=frozenset)
    unchanged_since: tuple[UnchangedSince, ...] = ()

    @classmethod
    def from_doc(cls, doc: dict, file_name: str) -> AmendmentTable:
        amendments = tuple(
            Amendment(
                number=row["number"],
                promulgated_on=str(row["promulgated_on"]),
                enforced_on=str(row["enforced_on"]),
                deferrals=tuple(
                    Deferral(
                        enforced_on=str(d["enforced_on"]),
                        scope=d["scope"],
                        articles=frozenset(d["articles"]),
                        clause=d["clause"],
                    )
                    for d in row.get("deferrals") or []
                ),
            )
            for row in doc["amendments"]
        )
        exceptions = frozenset(
            (e["mapping_id"], e["article_ref"], str(e["valid_from"]))
            for e in doc.get("known_exceptions") or []
        )
        unchanged = tuple(
            UnchangedSince(
                mapping_id=e["mapping_id"],
                article_ref=e["article_ref"],
                valid_from=str(e["valid_from"]),
                later_amendments=tuple(e["later_amendments"]),
                reason=e["reason"],
            )
            for e in doc.get("unchanged_since") or []
        )
        return cls(
            law_id=doc["law_id"],
            file_name=file_name,
            amendments=amendments,
            known_exceptions=exceptions,
            unchanged_since=unchanged,
        )

    def consistency_errors(self) -> list[str]:
        """스키마가 못 보는 표 자체의 모순."""
        errors = []
        seen: set[int] = set()
        for a in self.amendments:
            label = f"{self.file_name}: 제{a.number}호"
            if a.number in seen:
                errors.append(f"{label}: 부령 번호가 중복됩니다")
            seen.add(a.number)
            if a.enforced_on < a.promulgated_on:
                errors.append(
                    f"{label}: 시행일 {a.enforced_on} 이 공포일 {a.promulgated_on} 보다 빠릅니다"
                )
            for d in a.deferrals:
                # 유예는 기본 시행일보다 늦어야 한다. 같거나 빠르면 유예가 아니다.
                if d.enforced_on <= a.enforced_on:
                    errors.append(
                        f"{label}: 유예 시행일 {d.enforced_on} ({d.clause}) 이"
                        f" 기본 시행일 {a.enforced_on} 보다 늦지 않습니다"
                    )
        return errors

    def promulgated_on(self, number: int) -> str | None:
        for a in self.amendments:
            if a.number == number:
                return a.promulgated_on
        return None

    def unchanged_record(
        self, mapping_id: str, article_ref: str, date: str
    ) -> UnchangedSince | None:
        for record in self.unchanged_since:
            if record.key == (mapping_id, article_ref, date):
                return record
        return None

    def unchanged_since_errors(self, recorded: set[tuple[str, str, str]]) -> list[str]:
        """`unchanged_since` 기록 자체의 모순.

        recorded 는 매핑에 실제로 있는 (mapping_id, article_ref, valid_from) 이다.
        매핑이 고쳐지거나 지워져 짝이 없어진 기록은 남겨 두지 않는다 — 아무도
        대조하지 않는 기록이 다음 사람에게 "검토된 값"으로 보이기 때문이다.
        """
        errors = []
        seen: set[tuple[str, str, str]] = set()
        for record in self.unchanged_since:
            label = (
                f"{self.file_name}: unchanged_since {record.mapping_id}"
                f" {record.article_ref} {record.valid_from}"
            )
            if record.key in seen:
                errors.append(f"{label}: 같은 항목이 두 번 적혀 있습니다")
            seen.add(record.key)
            if record.key not in recorded:
                errors.append(
                    f"{label}: 이 valid_from 을 가진 매핑 항목이 없습니다 —"
                    f" 매핑을 고쳤다면 이 기록도 지우거나 고칩니다"
                )
            for number in record.later_amendments:
                promulgated = self.promulgated_on(number)
                if promulgated is None:
                    errors.append(f"{label}: 제{number}호는 표에 없는 부령입니다")
                elif promulgated <= record.valid_from:
                    errors.append(
                        f"{label}: 제{number}호({promulgated} 공포)는 {record.valid_from}"
                        f" 보다 뒤의 개정이 아닙니다"
                    )
        return errors

    def is_known_exception(self, mapping_id: str, article_ref: str, date: str) -> bool:
        return (mapping_id, article_ref, date) in self.known_exceptions

    def problem(self, article_ref: str, date: str) -> str | None:
        """이 조문의 valid_from 으로 date 가 가능한지. 가능하면 None, 아니면 이유."""
        if any(a.allows(article_ref, date) for a in self.amendments):
            return None

        # 1. 이 조문은 통째로 유예됐는데 부령의 기본 시행일(=공포일)을 적었다.
        for a in self.amendments:
            deferral = a.wholly_deferred(article_ref)
            if deferral and date in (a.enforced_on, a.promulgated_on):
                return (
                    f"{date} 은 이 조문의 시행일이 아닙니다 — 고용노동부령 제{a.number}호"
                    f" 부칙이 {deferral.clause}의 개정규정을 {deferral.enforced_on} 로"
                    f" 유예했습니다"
                )

        # 2. 시행일이 따로 있는 부령의 공포일을 적었다.
        for a in self.amendments:
            if date == a.promulgated_on and a.promulgated_on != a.enforced_on:
                hint = "".join(
                    f", {d.clause}는 {d.enforced_on}" for d in a.deferrals
                )
                return (
                    f"{date} 은 고용노동부령 제{a.number}호의 공포일입니다 —"
                    f" 시행일은 {a.enforced_on}{hint}"
                )

        # 3. 다른 조문에만 준 유예 시행일을 적었다.
        for a in self.amendments:
            for d in a.deferrals:
                if date == d.enforced_on:
                    return (
                        f"{date} 은 고용노동부령 제{a.number}호가 {d.clause}에만 준"
                        f" 유예 시행일입니다 — 이 조문에는 해당하지 않습니다"
                        f" (그 부령의 기본 시행일은 {a.enforced_on})"
                    )

        # 4. 표에 없는 날짜.
        first = min(a.enforced_on for a in self.amendments)
        if date < first:
            return (
                f"{date} 은 이 규칙의 전부개정 시행일 {first} 보다 빠릅니다 —"
                f" 전부개정 이후 바뀌지 않은 조문이면 {first} 를 적습니다"
            )
        near = self._nearby(article_ref, date)
        return (
            f"{date} 은 개정 부령 시행일 표에 없는 날짜입니다{near} — law.go.kr 연혁에서"
            f" 그 개정의 [시행 …] 헤더와 부칙 제1조를 확인하세요. 날짜가 맞다면"
            f" data/amendments/{self.file_name} 에 확인한 행(부령 번호·공포일·시행일·"
            f"조항별 유예)을 추가하고, 공포일이었다면 시행일로 고칩니다"
        )

    def _nearby(self, article_ref: str, date: str) -> str:
        """하루 이틀 어긋난 날짜에 붙이는 힌트.

        "공포 후 1년이 경과한 날"은 공포일의 1년 뒤 다음 날이라, 직접 세면
        하루가 빠지기 쉽다.
        """
        try:
            target = datetime.date.fromisoformat(date)
        except ValueError:
            return ""
        candidates = set()
        for a in self.amendments:
            dates = [a.enforced_on] + [
                d.enforced_on for d in a.deferrals if article_ref in d.articles
            ]
            for iso in dates:
                gap = abs((datetime.date.fromisoformat(iso) - target).days)
                if gap <= 3 and a.allows(article_ref, iso):
                    candidates.add((iso, a.number))
        if not candidates:
            return ""
        listed = ", ".join(f"{iso}(제{n}호)" for iso, n in sorted(candidates))
        return f" (이 조문에 가능한 가까운 시행일: {listed})"
