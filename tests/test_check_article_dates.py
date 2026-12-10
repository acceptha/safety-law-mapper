import importlib.util
import shutil

import pytest
import yaml

from safety_law_mapper.amendments import AmendmentTable

from .conftest import DATA_DIR, FIXTURES, REPO_ROOT

# 날짜표는 law.go.kr 원문에서 뜬 스냅샷이다(조문 → 개정 태그 날짜 전부). 파일명의
# 날짜가 그 시점이고, 법이 바뀌면 사람이 다시 떠야 한다 — 이 테스트는 그 사실을
# 알지 못한다. 뜨는 법은 scripts/check_article_dates.py 머리말.
AMENDMENTS = FIXTURES / "osh-rule-amendments-2026-12-10.json"


@pytest.fixture(scope="module")
def checker():
    path = REPO_ROOT / "scripts" / "check_article_dates.py"
    spec = importlib.util.spec_from_file_location("check_article_dates", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _table(edit=None) -> AmendmentTable:
    path = DATA_DIR / "amendments" / "osh-rule.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    if edit:
        edit(doc)
    return AmendmentTable.from_doc(doc, path.name)


def _record(doc, mapping_id, article_ref):
    return next(
        r
        for r in doc["unchanged_since"]
        if r["mapping_id"] == mapping_id and r["article_ref"] == article_ref
    )


def test_flags_an_article_amended_after_the_recorded_date(checker):
    rows = checker.stale_entries(DATA_DIR / "mappings", {"제42조": "2099-01-01"})
    assert rows, "기록 이후 개정된 조문을 잡지 못했습니다"
    assert {r[1] for r in rows} == {"제42조"}


def test_a_later_enforcement_date_is_not_an_alarm(checker):
    """valid_from 은 시행일이라 공포일보다 늦다. 그 차이를 경보로 내면 안 된다.

    제179조가 실제 사례다 — 2019. 12. 26. 공포, 2021. 1. 16. 시행.
    """
    rows = checker.stale_entries(DATA_DIR / "mappings", {"제179조": "2019-12-26"})
    assert rows == []


def test_unknown_article_is_skipped(checker):
    assert checker.stale_entries(DATA_DIR / "mappings", {"제99999조": "2099-01-01"}) == []


def test_seed_data_has_no_article_older_than_its_last_amendment(checker):
    """감사 결과를 고정한다.

    마지막 개정보다 이른 valid_from 은 unchanged_since 에 그 뒤의 개정 전부와
    이유를 적은 것만 통과한다.
    """
    history = checker.load_history(AMENDMENTS)
    table = _table()
    rows = checker.stale_entries(DATA_DIR / "mappings", history, table)
    assert rows == [], rows
    assert checker.unneeded_records(DATA_DIR / "mappings", history, table) == []


# --- unchanged_since: 요약한 의무가 그대로인 이른 날짜 ----------------------


def test_earlier_date_without_a_record_is_stale(checker):
    """제87조제1항은 2011년 그대로지만, 그 판단을 적지 않은 이른 날짜는 받지 않는다."""
    history = checker.load_history(AMENDMENTS)

    def edit(doc):
        doc["unchanged_since"].remove(_record(doc, "machine-servicing", "제87조"))

    rows = checker.stale_entries(DATA_DIR / "mappings", history, _table(edit))
    assert [(r[0], r[1], r[2], r[3]) for r in rows] == [
        ("machine-servicing.yaml", "제87조", "2011-07-06", "2024-06-28")
    ]
    assert "기록 없음" in rows[0][4]


def test_record_covers_only_its_own_mapping(checker):
    """기록은 (매핑, 조문, 날짜) 단위다. 같은 조문의 다른 매핑까지 통과시키지 않는다."""
    history = checker.load_history(AMENDMENTS)
    table = _table()
    assert table.unchanged_record("machine-servicing", "제87조", "2011-07-06")
    # compactor-crusher-work 는 제8항·제9항을 요약하므로 기록이 없고, 날짜도 2025-06-29 다.
    assert table.unchanged_record("compactor-crusher-work", "제87조", "2011-07-06") is None
    assert table.unchanged_record("machine-servicing", "제87조", "2012-03-05") is None
    assert checker.stale_entries(DATA_DIR / "mappings", history, table) == []


def test_record_goes_stale_when_the_article_is_amended_again(checker):
    """기록을 남긴 뒤 조문이 또 개정되면 그 부령을 읽고 기록을 고쳐야 통과한다."""
    history = checker.load_history(AMENDMENTS)
    history["제87조"] = [*history["제87조"], "2025-12-01"]
    rows = checker.stale_entries(DATA_DIR / "mappings", history, _table())
    why = {r[0]: r[4] for r in rows}
    assert set(why) == {
        "carwash-operation.yaml",
        "compactor-crusher-work.yaml",
        "machine-servicing.yaml",
    }
    # 기록이 있던 두 항목은 "기록이 새 개정을 가리키지 않는다"로, 없던 항목은 그냥 낡은 값으로.
    assert "2025-12-01" in why["machine-servicing.yaml"]
    assert "2025-12-01" in why["carwash-operation.yaml"]
    assert "기록 없음" in why["compactor-crusher-work.yaml"]


def test_record_must_name_every_later_amendment(checker):
    """제442조는 2011년 뒤 제49호·제273호 두 번 개정됐다. 하나만 적으면 통과하지 못한다."""
    history = checker.load_history(AMENDMENTS)

    def edit(doc):
        _record(doc, "painting-work", "제442조")["later_amendments"] = [273]

    rows = checker.stale_entries(DATA_DIR / "mappings", history, _table(edit))
    assert [(r[0], r[1]) for r in rows] == [("painting-work.yaml", "제442조")]
    assert "2012-03-05" in rows[0][4]


def test_record_for_an_article_with_no_later_amendment_is_reported(checker):
    """뒤에 개정이 없는 조문의 기록은 필요 없는 기록이다. 조용히 남지 않는다."""
    history = checker.load_history(AMENDMENTS)
    history["제87조"] = []
    problems = checker.unneeded_records(DATA_DIR / "mappings", history, _table())
    assert len(problems) == 2 and all("제87조" in p for p in problems), problems


def test_cli_fails_on_a_missing_record(checker, tmp_path, monkeypatch, capsys):
    data = tmp_path / "data"
    shutil.copytree(DATA_DIR, data)
    path = data / "amendments" / "osh-rule.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    doc["unchanged_since"].remove(_record(doc, "cold-environment-work", "제559조"))
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")

    monkeypatch.setattr("sys.argv", ["check_article_dates.py", str(AMENDMENTS), "--data", str(data)])
    assert checker.main() == 1
    assert "cold-environment-work.yaml" in capsys.readouterr().out

    monkeypatch.setattr("sys.argv", ["check_article_dates.py", str(AMENDMENTS)])
    assert checker.main() == 0


# --- 날짜표 뜨기 -----------------------------------------------------------

PAGE = """
<div><p>제86조(탑승의 제한) ① 사업주는 크레인을 사용하여 근로자를 운반해서는 아니 된다.</p>
<p>② 사업주는 이동식 크레인을 사용하여… &lt;개정 2022. 10. 18.&gt;</p>
<p>⑪ 사업주는 전조등… &lt;신설 2017. 3. 3., 2024. 6. 28.&gt;</p>
<p>제87조(원동기ㆍ회전축 등의 위험 방지) ① 사업주는 기계의 원동기…</p>
<p>제3관 굴착기 &lt;신설 2022. 10. 18.&gt;</p>
<p>제219조 삭제 &lt;2022. 10. 18.&gt;</p>
<p>제562조(고열ㆍ폭염장해 예방 조치) ① 사업주는…</p>
<p>③ 사업주는… &lt;개정 2025. 12. 1.&gt;</p>
<p>[전문개정 2025. 7. 17.]</p>
<p><a href="#">부 칙 &lt;고용노동부령 제30호, 2011. 7. 6.&gt;</a></p>
<p>제7조(경과조치) 이 규칙 시행 당시… &lt;개정 2024. 6. 12.&gt;</p></div>
"""


def test_snapshot_collects_every_tag_date_per_article(checker):
    history = checker.history_from_text(checker.page_text(PAGE))
    assert history == {
        "제562조": ["2025-07-17", "2025-12-01"],
        "제86조": ["2017-03-03", "2022-10-18", "2024-06-28"],
    }


def test_snapshot_does_not_charge_section_headings_to_the_previous_article(checker):
    """'제3관 굴착기 <신설 …>' 은 앞 조문(제87조)의 개정이 아니다. 부칙의 조문도 세지 않는다."""
    history = checker.history_from_text(checker.page_text(PAGE))
    assert "제87조" not in history and "제7조" not in history and "제219조" not in history


def test_old_latest_only_format_is_still_read(checker, tmp_path):
    path = tmp_path / "dates.json"
    path.write_text('{"제42조": "2024-06-28", "제1조": null}', encoding="utf-8")
    assert checker.load_history(path) == {"제42조": ["2024-06-28"]}
