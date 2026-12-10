"""`scripts/build_coverage_report.py` — 폴백이 커버리지를 부풀리지 않는지.

작업 신호 없는 떨어짐 사고는 일반 추락 조문(제42조 계열)을 받는다
(`incidents._fall_fallback`). 그 사고를 매핑으로 세면 커버리지는 오르지만
'렉시콘이 작업을 읽지 못했다'는 사실이 리포트에서 사라진다. 여기서 지키는
성질은 둘이다 — 폴백은 커버리지에 들어가지 않을 것, 공백 큐에 남을 것.
"""

import datetime
import importlib.util

from safety_law_mapper.incidents import Incident, SiteType

from .conftest import REPO_ROOT


def _load_report():
    path = REPO_ROOT / "scripts" / "build_coverage_report.py"
    spec = importlib.util.spec_from_file_location("build_coverage_report", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _incident(pst_no: str, accident_type: list[str], keywords: list[str]) -> Incident:
    return Incident(
        pst_no=pst_no,
        posted_at=datetime.date(2026, 8, 27),
        occurred_at=datetime.datetime(2026, 8, 19, 14, 8),
        region="부산 강서구",
        site_type=SiteType.CONSTRUCTION,
        accident_type=accident_type,
        fatalities=1,
        work_keywords=keywords,
        source_url=f"https://portal.kosha.or.kr/{pst_no}",
        fetched_at=datetime.date(2026, 8, 28),
        title=f"[8/19, 부산 강서구] {pst_no}",
    )


def _build(monkeypatch, records):
    report = _load_report()
    monkeypatch.setattr(report, "load_incidents", lambda: records)
    return report.build()


def test_fallbacks_stay_out_of_coverage_and_in_the_gap_queue(monkeypatch):
    text = _build(
        monkeypatch,
        [
            _incident("MAPPED-A", ["떨어짐"], ["이동식비계"]),
            _incident("MAPPED-B", ["떨어짐"], ["이동식비계"]),
            _incident("FALLBACK", ["떨어짐"], []),
            _incident("UNMAPPED", ["부딪힘"], []),
        ],
    )

    assert "- 커버리지: **2/4 = 50%**" in text
    assert "- 일반 추락 폴백: **1건**" in text
    assert "- 미매핑: **1건**" in text
    assert "| 건설현장 | 2 | 1 | 4 | 50% " in text
    assert "| 떨어짐 | 3 | 1 | 0 |" in text
    assert "| 부딪힘 | 1 | 0 | 1 |" in text

    queue = text[text.index("## 데이터 공백 큐") :]
    unmapped, _, fallback = queue.partition("### 일반 추락 폴백 (낮은 우선순위)")
    assert "[UNMAPPED](" in unmapped and "[FALLBACK](" not in unmapped
    assert "[FALLBACK](" in fallback and "[UNMAPPED](" not in fallback
    assert "MAPPED-A" not in queue


def test_fallback_section_is_absent_when_there_are_none(monkeypatch):
    text = _build(monkeypatch, [_incident("MAPPED-A", ["떨어짐"], ["이동식비계"])])

    assert "- 일반 추락 폴백: **0건**" in text
    assert "### 일반 추락 폴백" not in text
    assert "미매핑 사고가 없습니다." in text


def test_fallbacks_are_listed_even_when_nothing_is_unmapped(monkeypatch):
    """미매핑이 0건이 되어도 폴백 목록은 남는다 — '공백 없음' 한 줄에 묻히면
    안 된다."""
    text = _build(monkeypatch, [_incident("FALLBACK", ["떨어짐"], [])])

    assert "미매핑 사고가 없습니다." in text
    assert "[FALLBACK](" in text[text.index("### 일반 추락 폴백") :]

