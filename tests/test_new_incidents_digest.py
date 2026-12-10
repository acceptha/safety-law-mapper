"""`scripts/report_new_incidents.py` — 묶음 알림의 발송 조건.

지키는 성질은 네 가지다.

1. 덜 쌓이고 덜 지났으면 **보내지 않는다** (빈 출력이 '보내지 않음'의 신호)
2. 임계값만큼 쌓이면 보낸다
3. 덜 쌓여도 상한 일수가 지나면 보낸다 — **순수 개수 임계값은 조용한 달에
   20일을 묵힌다**(`simulate_alert_policies.py`). 상한이 그걸 막는다
4. 보낼 게 없으면 날짜가 아무리 지나도 보내지 않는다
"""

import datetime
import importlib.util

from safety_law_mapper.incidents import Incident, SiteType

from .conftest import REPO_ROOT

SINCE = datetime.date(2026, 8, 20)


def _load_digest():
    path = REPO_ROOT / "scripts" / "report_new_incidents.py"
    spec = importlib.util.spec_from_file_location("report_new_incidents", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _incident(
    n: int,
    fetched_at: datetime.date,
    keywords: list[str] | None = None,
    accident_type: list[str] | None = None,
) -> Incident:
    return Incident(
        pst_no=f"TESTDIGEST{n:010d}",
        posted_at=fetched_at - datetime.timedelta(days=1),
        occurred_at=datetime.datetime(2026, 8, 19, 14, 8),
        region="부산 강서구",
        site_type=SiteType.CONSTRUCTION,
        accident_type=accident_type or [],
        fatalities=1,
        work_keywords=keywords if keywords is not None else ["이동식비계"],
        source_url="https://portal.kosha.or.kr/test",
        fetched_at=fetched_at,
        title="[8/19, 부산 강서구] 이동식 비계가 넘어져 떨어짐",
    )


def test_holds_until_the_batch_is_worth_sending(dataset):
    digest = _load_digest()
    collected = SINCE + datetime.timedelta(days=1)
    pending = [_incident(n, collected) for n in range(digest.THRESHOLD - 1)]

    body = digest.render(pending, list(dataset.mappings.values()), SINCE, collected)

    assert body == ""


def test_sends_once_the_threshold_is_reached(dataset):
    digest = _load_digest()
    collected = SINCE + datetime.timedelta(days=1)
    pending = [_incident(n, collected) for n in range(digest.THRESHOLD)]

    body = digest.render(pending, list(dataset.mappings.values()), SINCE, collected)

    assert f"**{digest.THRESHOLD}건**" in body
    assert "건 쌓임" in body


def test_sends_a_small_batch_once_it_has_waited_long_enough(dataset):
    """순수 개수 임계값이면 조용한 달에 20일을 묵는다. 상한이 그걸 막는다."""
    digest = _load_digest()
    collected = SINCE + datetime.timedelta(days=1)
    late = SINCE + datetime.timedelta(days=digest.MAX_AGE_DAYS)
    pending = [_incident(0, collected)]

    assert digest.render(pending, list(dataset.mappings.values()), SINCE, collected) == ""
    body = digest.render(pending, list(dataset.mappings.values()), SINCE, late)
    assert f"{digest.MAX_AGE_DAYS}일 경과" in body


def test_silence_when_nothing_arrived(dataset):
    """오래 지났다는 이유만으로 빈 알림을 보내면 안 된다."""
    digest = _load_digest()
    long_after = SINCE + datetime.timedelta(days=digest.MAX_AGE_DAYS * 5)

    assert digest.render([], list(dataset.mappings.values()), SINCE, long_after) == ""


def test_body_mentions_the_owner_and_separates_mapped_from_gaps(dataset):
    """봇이 만든 이슈는 멘션이 없으면 소유자에게 알림이 가지 않는다."""
    digest = _load_digest()
    collected = SINCE + datetime.timedelta(days=1)
    pending = [_incident(n, collected) for n in range(digest.THRESHOLD - 1)]
    pending.append(_incident(99, collected, keywords=[]))  # 매핑 못 받는 사고

    body = digest.render(pending, list(dataset.mappings.values()), SINCE, collected)

    assert body.startswith(digest.MENTION)
    assert "아직 못 받은 사고: **1건**" in body
    assert "**없음**" in body


def test_a_fallback_row_is_labelled_and_counted_on_its_own_line(dataset):
    """폴백 줄을 매핑된 줄과 같은 모양으로 실으면 읽는 사람이 구분할 수 없다.
    '조문을 받은 사고'에 섞어 세면 그 숫자가 조용히 부푼다."""
    digest = _load_digest()
    collected = SINCE + datetime.timedelta(days=1)
    pending = [_incident(n, collected) for n in range(digest.THRESHOLD - 2)]
    pending.append(_incident(98, collected, keywords=[], accident_type=["떨어짐"]))
    pending.append(_incident(99, collected, keywords=[]))

    body = digest.render(pending, list(dataset.mappings.values()), SINCE, collected)

    assert f"조문을 받은 사고: **{digest.THRESHOLD - 2}건**" in body
    assert "일반 추락 조문만 받은 사고(폴백): **1건**" in body
    assert "아직 못 받은 사고: **1건**" in body
    assert body.count("<sub>추정 — 일반 추락 폴백</sub>") == 1


def test_only_counts_what_arrived_after_the_last_send(dataset):
    digest = _load_digest()
    older = _incident(1, SINCE)  # 경계일 = 이미 보낸 묶음
    newer = _incident(2, SINCE + datetime.timedelta(days=1))

    assert [i.pst_no for i in digest.pending_since([older, newer], SINCE)] == [newer.pst_no]



def test_table_says_the_answer_is_a_ranked_set(dataset):
    """1순위만 실으면 읽는 사람이 그것만 답으로 받는다.

    추락 사망 사고에서 1순위가 '하던 작업'(용접·도장·철거)으로 가고 추락
    조문이 2순위에 있는 경우가 수집분에 16건 있다. 답을 좁혀 보여주는
    알림은 그 자체로 틀린 답을 만든다.
    """
    digest = _load_digest()
    collected = SINCE + datetime.timedelta(days=1)
    # '달비계'는 suspended-scaffold-work 와 scaffold-assembly 양쪽에 걸린다.
    pending = [_incident(n, collected, keywords=["달비계"]) for n in range(digest.THRESHOLD)]

    body = digest.render(pending, list(dataset.mappings.values()), SINCE, collected)

    assert "외 " in body and "종</sub>" in body


def test_simulation_shows_why_a_day_cap_is_needed():
    """정책 상수의 근거가 되는 시뮬레이터 자체를 고정한다.

    게시가 드문드문한 구간을 만들어, 순수 개수 임계값이 묶음을 더 오래
    묵히고 일수 상한이 그걸 끊는지 본다. 이게 뒤집히면 상수를 다시 재야 한다.
    """
    import importlib.util

    path = REPO_ROOT / "scripts" / "simulate_alert_policies.py"
    spec = importlib.util.spec_from_file_location("simulate_alert_policies", path)
    sim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sim)

    start = datetime.date(2026, 1, 1)
    # 열흘에 한 건씩만 올라오는 조용한 구간.
    arrivals = {
        start + datetime.timedelta(days=10 * n): [_incident(n, start)] for n in range(6)
    }
    calendar = [start + datetime.timedelta(days=k) for k in range(70)]

    count_only = sim.simulate(arrivals, calendar, set(), lambda p, t, h: len(p) >= 8)
    hybrid = sim.simulate(arrivals, calendar, set(), lambda p, t, h: len(p) >= 8 or h >= 7)

    assert count_only == []  # 8건이 끝내 차지 않아 한 번도 울리지 않는다
    assert len(hybrid) == 6  # 상한이 걸려 건건이 나간다


def test_simulation_counts_fallbacks_as_needing_a_hand(monkeypatch, capsys):
    """공백 알림은 폴백에도 울린다. 시뮬레이터가 폴백을 빼고 재면 알림 빈도와
    유효 비율이 실제보다 조용하게 나온다."""
    import importlib.util

    path = REPO_ROOT / "scripts" / "simulate_alert_policies.py"
    spec = importlib.util.spec_from_file_location("simulate_alert_policies", path)
    sim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sim)

    day = datetime.date(2026, 1, 5)
    records = [
        _incident(1, day),
        _incident(2, day + datetime.timedelta(days=3), keywords=[], accident_type=["떨어짐"]),
        _incident(3, day + datetime.timedelta(days=6), keywords=[]),
    ]
    monkeypatch.setattr(sim, "load_incidents", lambda: records)

    assert sim.main() == 0
    out = capsys.readouterr().out

    assert "사고 3건 / 미매핑 1건 / 일반 추락 폴백 1건" in out
    # 폴백이 든 날과 미매핑이 든 날, 이틀 모두 공백 알림이 울린다.
    (immediate,) = [line for line in out.splitlines() if line.startswith("공백 생기면 즉시")]
    assert "   2회" in immediate
