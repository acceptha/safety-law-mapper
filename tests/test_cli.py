from typer.testing import CliRunner

from safety_law_mapper import DISCLAIMER
from safety_law_mapper.cli import app

runner = CliRunner()


def test_search_found_exit_0_and_disclaimer():
    result = runner.invoke(app, ["search", "밀폐공간", "용접"])
    assert result.exit_code == 0
    assert "제619조" in result.output
    assert DISCLAIMER in result.output


def test_search_not_found_exit_1():
    result = runner.invoke(app, ["search", "존재하지않는키워드xyz"])
    assert result.exit_code == 1
    assert DISCLAIMER in result.output


def test_show():
    result = runner.invoke(app, ["show", "confined-space-welding"])
    assert result.exit_code == 0
    assert "밀폐공간 용접" in result.output
    assert DISCLAIMER in result.output


def test_show_missing_exit_1():
    result = runner.invoke(app, ["show", "nope"])
    assert result.exit_code == 1


def test_validate_ok():
    result = runner.invoke(app, ["validate"])
    assert result.exit_code == 0
    assert "검증 통과" in result.output


def _incident(pst_no, accident_type, keywords):
    import datetime

    from safety_law_mapper.incidents import Incident

    return Incident(
        pst_no=pst_no,
        posted_at=datetime.date(2026, 1, 1),
        source_url=f"https://portal.kosha.or.kr/{pst_no}",
        fetched_at=datetime.date(2026, 1, 2),
        accident_type=accident_type,
        work_keywords=keywords,
        title=f"[1/1, 테스트] {pst_no}",
    )


def _store(monkeypatch):
    """매핑 1 / 폴백 1 / 미매핑 1 로 된 사고 저장소."""
    records = [
        _incident("MAPPED", ["떨어짐"], ["이동식비계"]),
        _incident("FALLBACK", ["떨어짐"], []),
        _incident("UNMAPPED", ["부딪힘"], []),
    ]
    monkeypatch.setattr("safety_law_mapper.incidents.load_incidents", lambda: records)


def test_incidents_counts_the_fall_fallback_apart_and_labels_it(monkeypatch):
    """폴백은 조문을 보여 주되 추정임을 밝히고, 매핑 건수에 섞지 않는다."""
    _store(monkeypatch)

    result = runner.invoke(app, ["incidents"])

    assert result.exit_code == 0
    assert "사고 3건 중 매핑 1건 / 일반 추락 폴백 1건 / 미매핑 1건" in result.stdout
    blocks = {b.splitlines()[1].split("] ")[-1]: b for b in result.stdout.split("\n▸ ")[1:]}
    assert "△ 추정" in blocks["FALLBACK"]
    assert "[work-at-height]" in blocks["FALLBACK"] and "제42조" in blocks["FALLBACK"]
    assert "△ 추정" not in blocks["MAPPED"]
    assert "⚠️ 미매핑" in blocks["UNMAPPED"]


def test_incidents_gaps_keeps_fallbacks_in_the_queue_after_the_unmapped(monkeypatch):
    """--gaps 는 기여 대상 목록이다. 폴백이 여기서 빠지면 렉시콘에 넣을
    표현을 찾을 길이 없다. 다만 조문조차 없는 쪽이 먼저다."""
    _store(monkeypatch)

    result = runner.invoke(app, ["incidents", "--gaps"])

    assert result.exit_code == 0
    assert "MAPPED]" not in result.stdout and "] MAPPED" not in result.stdout
    assert result.stdout.index("] UNMAPPED") < result.stdout.index("] FALLBACK")
