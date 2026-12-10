import datetime
import json
import os
import sys

import pytest

from safety_law_mapper.incidents import (
    POST_URL,
    AccidentType,
    Incident,
    SiteType,
    build_incident,
    coverage,
    extract_keywords,
    load_incidents,
    load_lexicon,
    map_incident,
    map_incidents,
    parse_occurred_at,
    parse_region,
    parse_site_type,
    tally,
    strip_html,
    write_incidents,
)

from .conftest import DATA_DIR, FIXTURES, REPO_ROOT

FETCHED = datetime.date(2026, 8, 28)


@pytest.fixture(scope="module")
def posts():
    return json.loads((FIXTURES / "incident_posts.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def lexicon():
    return load_lexicon(DATA_DIR / "incidents" / "lexicon.yaml")


@pytest.fixture(scope="module")
def mapping_keywords(dataset):
    return {k for m in dataset.mappings.values() for k in m.work_type.keywords}


def _build(post, lexicon, mapping_keywords, **kw):
    return build_incident(
        pst_no=post["pstNo"],
        title=post["pstNm"],
        body=post["pstCn"],
        posted_at=datetime.datetime.strptime(post["regYmd"], "%Y%m%d").date(),
        fetched_at=FETCHED,
        lexicon=lexicon,
        mapping_keywords=mapping_keywords,
        **kw,
    )


def test_strip_html_collapses_per_character_markup():
    html = "<p>2026. 8. 19 <span>(</span><span>수</span><span>)</span></p><p>떨어짐</p>"
    assert strip_html(html) == "2026. 8. 19 (수)\n떨어짐"


def test_parse_region_handles_comma_and_bare_forms():
    assert parse_region("[8/19, 부산 강서구] 이동식 비계가 넘어져 떨어짐") == "부산 강서구"
    assert parse_region("[8/23 경기 파주시] 철근 다발이 떨어져 깔림") == "경기 파주시"
    assert parse_region("제목만 있고 대괄호가 없음") is None


def test_parse_occurred_at_reads_date_and_time():
    body = "2026. 8. 19 (수), 14:08경\n부산 강서구 소재 공사현장에서"
    assert parse_occurred_at(body, datetime.date(2026, 8, 27)) == datetime.datetime(
        2026, 8, 19, 14, 8
    )


def test_parse_occurred_at_rejects_future_misread():
    body = "2099. 1. 1 발생"
    assert parse_occurred_at(body, datetime.date(2026, 8, 27)) is None


def test_build_incident_extracts_structured_facts(posts, lexicon, mapping_keywords):
    inc = _build(posts[0], lexicon, mapping_keywords)
    assert inc.region == "부산 강서구"
    assert inc.site_type is SiteType.CONSTRUCTION
    assert inc.fatalities == 1
    assert inc.fall_height_m == 1.8
    assert AccidentType.FALL in inc.accident_type
    # '이동식 비계'는 제68조를 가진 전용 매핑의 어휘로 옮겨진다. 맨 '비계'로
    # 떨어뜨리면 비계 조립작업(제56~58조)으로 가 버린다.
    assert inc.work_keywords == ["이동식비계"]
    assert inc.source_url.endswith(inc.pst_no)


def test_stopwords_do_not_become_signals(posts, lexicon, mapping_keywords):
    """'해체'/'작업' 같은 범용어는 단독 신호가 되면 안 된다 (기획서 §4.3)."""
    roof = _build(posts[2], lexicon, mapping_keywords)
    assert "해체" not in roof.work_keywords
    assert "작업" not in roof.work_keywords


def test_extract_keywords_maps_surface_variants(lexicon, mapping_keywords):
    # 원문은 띄어 쓰지만 매핑 키워드는 '연삭숫돌' — 렉시콘이 이어줘야 한다.
    kws = extract_keywords("깨진 연삭 숫돌 파편에 맞음", lexicon, mapping_keywords)
    assert "연삭기" in kws


@pytest.mark.parametrize(
    "text",
    [
        "송전탑 위에서 전선 교체 작업 중 지상으로 떨어짐",
        "나무에 올라가 열매 수확 작업 중 떨어짐",
        "낙석방지망 설치작업 중 떨어짐",
        "밟고 있던 판넬이 파손되면서 떨어짐",
        "밟은 패널이 파손되어 바닥으로 떨어짐",
        "천막이 찢어져 떨어짐",
    ],
)
def test_fall_location_phrases_become_a_fall_signal(text, lexicon, mapping_keywords):
    assert "추락" in extract_keywords(text, lexicon, mapping_keywords)


@pytest.mark.parametrize(
    "text",
    [
        # 탑·나무·판넬·천막이 나오지만 추락이 아닌 사고들. 맨 단어를 열면 걸린다.
        "철탑 설치를 위해 벌목 작업 중 쓰러지는 나무에 맞음",
        "로프에 감긴 재해자가 끌려가 송전탑에 부딪힘",
        "크레인으로 암석을 운반하던 중 낙석에 맞음",
        "쓰러지는 세라믹 판넬에 깔림",
        "고소작업대에 탑승하여 천막 부착작업 중 상부 구조물 사이에 끼임",
    ],
)
def test_fall_location_phrases_stay_narrow(text, lexicon, mapping_keywords):
    assert "추락" not in extract_keywords(text, lexicon, mapping_keywords)


def test_site_type_handles_multiword_phrase():
    """'기계ˑ기구 제조 사업장'처럼 공백이 든 표현도 잡아야 한다 (종전 정규식 실패)."""
    body = "2026. 8. 20. (목), 15:43경\n인천 미추홀구 소재 기계ˑ기구 제조 사업장에서\n떨어짐"
    assert parse_site_type(body) is SiteType.MANUFACTURING


def test_site_type_without_sojae_strips_region():
    """'소재'가 없는 형식은 지역 접두어를 떼고 분류한다."""
    body = "2026. 6. 1. (월), 09:00경\n경남 창원시 목재 야적장에서 재해자가\n떨어짐"
    assert parse_site_type(body) is SiteType.LOGISTICS


def test_site_type_phrase_ending_without_eseo():
    """'…해체공사 현장'처럼 '에서'로 끝나지 않는 줄도 처리한다."""
    body = "2026. 8. 12. (수), 10:00경\n경기 동두천시 소재 지붕 해체공사 현장\n떨어짐"
    assert parse_site_type(body) is SiteType.CONSTRUCTION


def test_site_type_unknown_phrase_falls_back_to_other():
    body = "2026. 1. 1. (수), 09:00경\n서울 강남구 소재 채석장에서\n깔림"
    assert parse_site_type(body) is SiteType.OTHER


def test_region_name_does_not_leak_a_keyword(posts, lexicon, mapping_keywords):
    """'인천 연수구'의 연수구가 '수구'로 읽혀 벌목 매핑을 끌어오면 안 된다."""
    post = {
        "pstNo": "TESTREGIONLEAK000001",
        "regYmd": "20260325",
        "pstNm": "[3/22, 인천 연수구] 배관 보온 작업 중 떨어짐",
        "pstCn": "2026. 3. 22. (일), 11:00경\n인천광역시 연수구 소재 제조업 사업장 내 캐노피에서\n"
        "재해자가 배관 보온 작업 중 바닥 마감재가 탈락되며 떨어짐",
    }
    inc = _build(post, lexicon, mapping_keywords)
    assert "수구" not in inc.work_keywords


def test_compound_word_does_not_leak_a_keyword(lexicon, mapping_keywords):
    """'가용접된 러그' 때문에 인양 사고가 용접으로 매칭되면 안 된다."""
    text = "호이스트로 철판을 인양하던 중 철판에 가용접된 인양용 러그가 파단되면서"
    assert "용접" not in extract_keywords(text, lexicon, mapping_keywords)
    assert "인양" in extract_keywords(text, lexicon, mapping_keywords)


def test_suppression_keeps_a_genuine_mention(lexicon, mapping_keywords):
    """합성어가 있어도 진짜 용접 작업이 함께 언급되면 신호를 유지해야 한다."""
    text = "용접 작업 중 가용접된 브래킷이 떨어져"
    assert "용접" in extract_keywords(text, lexicon, mapping_keywords)


def test_roof_incident_maps_to_roof_work(posts, lexicon, mapping_keywords, dataset):
    inc = _build(posts[2], lexicon, mapping_keywords)
    m = map_incident(inc, list(dataset.mappings.values()))
    assert not m.is_gap
    assert m.results[0].mapping.mapping_id == "roof-work"


def test_septic_tank_incident_maps_to_confined_space(
    posts, lexicon, mapping_keywords, dataset
):
    inc = _build(posts[3], lexicon, mapping_keywords)
    m = map_incident(inc, list(dataset.mappings.values()))
    assert "confined-space-work" in [r.mapping.mapping_id for r in m.results]


def test_unknown_work_type_is_reported_as_gap(posts, lexicon, mapping_keywords, dataset):
    """관광버스 차고지의 버스는 차량계 하역운반기계도 건설기계도 아니라
    기준규칙에 대응 조문이 없다. 구내 교통안전은 도로교통법과 안전보건관리
    규정의 영역이다. 조용히 그럴듯한 오답을 내지 말고 공백으로 남겨야 한다."""
    inc = _build(posts[4], lexicon, mapping_keywords)
    m = map_incident(inc, list(dataset.mappings.values()))
    assert m.is_gap


def test_incident_without_keywords_never_guesses(dataset):
    inc = Incident(
        pst_no="X",
        posted_at=datetime.date(2026, 1, 1),
        source_url="https://portal.kosha.or.kr/x",
        fetched_at=FETCHED,
    )
    assert map_incident(inc, list(dataset.mappings.values())).is_gap


def _bare(accident_type):
    return Incident(
        pst_no="X",
        posted_at=datetime.date(2026, 1, 1),
        source_url="https://portal.kosha.or.kr/x",
        fetched_at=FETCHED,
        accident_type=accident_type,
    )


def test_a_fall_with_no_work_signal_falls_back_to_fall_protection(dataset):
    """'중심을 잃고 떨어짐'에는 작업도 장소도 없다. 그래도 사람이 떨어졌다는
    사실 하나로 제42조의 영역이다. 키워드에서 온 결과가 아님은 표시해 둔다."""
    m = map_incident(_bare(["떨어짐"]), list(dataset.mappings.values()))

    assert [r.mapping.mapping_id for r in m.results] == ["work-at-height"]
    assert m.fallback


def test_the_fall_fallback_does_not_reach_other_accident_types(dataset):
    """'떨어짐/깔림'은 물체가 떨어진 사고일 수 있다. 떨어짐 하나일 때만 건다."""
    mappings = list(dataset.mappings.values())

    assert map_incident(_bare(["깔림"]), mappings).is_gap
    assert map_incident(_bare(["떨어짐", "깔림"]), mappings).is_gap


def test_the_fall_fallback_never_displaces_a_keyword_match(
    dataset, lexicon, mapping_keywords
):
    incident = _build(
        {
            "pstNo": "TESTFALLFORK00000001",
            "pstNm": "[6/1, 경남 김해시] 지게차 위에 올라가 작업 중 떨어짐",
            "pstCn": "2026. 6. 1 (월), 10:00경\n경남 김해시 소재 공장에서\n"
            "지게차 위에 올라가 작업 중 떨어짐 (사망1명)",
            "regYmd": "20260603",
        },
        lexicon,
        mapping_keywords,
    )

    m = map_incident(incident, list(dataset.mappings.values()))

    assert m.results[0].mapping.mapping_id == "forklift-operation"
    assert not m.fallback


def test_a_fallback_is_neither_mapped_nor_a_gap(dataset):
    """폴백은 조문을 보여 주지만 매핑으로 세지 않는다. 커버리지에 섞으면
    '렉시콘이 작업을 읽지 못한 추락'이 숫자에서 조용히 사라진다."""
    mappings = list(dataset.mappings.values())
    mapped = Incident(
        pst_no="M",
        posted_at=datetime.date(2026, 1, 1),
        source_url="https://portal.kosha.or.kr/x",
        fetched_at=FETCHED,
        accident_type=["떨어짐"],
        work_keywords=["이동식비계"],
    )
    matches = map_incidents([mapped, _bare(["떨어짐"]), _bare(["깔림"])], mappings)

    assert [m.is_mapped for m in matches] == [True, False, False]
    assert [m.fallback for m in matches] == [False, True, False]
    assert [m.is_gap for m in matches] == [False, False, True]
    # 공백을 찾는 쪽이 보는 것: 폴백도 기여 대상이다.
    assert [m.needs_lexicon for m in matches] == [False, True, True]

    counts = tally(matches)
    assert (counts.mapped, counts.fallback, counts.unmapped, counts.total) == (1, 1, 1, 3)
    assert coverage(matches) == (1, 3)


def test_store_title_can_be_omitted(posts, lexicon, mapping_keywords):
    inc = _build(posts[0], lexicon, mapping_keywords, store_title=False)
    assert inc.title is None
    # 제목을 빼도 매핑 신호는 유지된다.
    assert inc.work_keywords


def test_jsonl_roundtrip_is_lossless(tmp_path, posts, lexicon, mapping_keywords):
    built = [_build(p, lexicon, mapping_keywords) for p in posts]
    path = tmp_path / "alerts.jsonl"
    write_incidents(built, path)
    loaded = load_incidents(path)
    assert {i.pst_no for i in loaded} == {i.pst_no for i in built}
    assert loaded == sorted(loaded, key=lambda i: (i.posted_at, i.pst_no), reverse=True)


def test_load_incidents_missing_file_is_empty(tmp_path):
    assert load_incidents(tmp_path / "nope.jsonl") == []


def test_reprocess_preserves_original_fetch_date(tmp_path):
    """--reprocess는 재수집이 아니다. 수집일을 오늘로 덮어쓰면 출처 이력이 사라진다."""
    import subprocess

    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "TESTPROVENANCE000001.json").write_text(
        json.dumps(
            {
                "pstNo": "TESTPROVENANCE000001",
                "pstNm": "[8/19, 부산 강서구] 이동식 비계가 넘어져 떨어짐",
                "regYmd": "20260827",
                "body": "2026. 8. 19 (수), 14:08경\n부산 강서구 소재 공사현장에서\n"
                "이동식 비계가 넘어지며 떨어짐 (사망1명)",
                "fetchedAt": "2026-08-28",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out = tmp_path / "alerts.jsonl"
    script = REPO_ROOT / "scripts" / "fetch_kosha_incidents.py"
    result = subprocess.run(
        [sys.executable, str(script), "--reprocess", "--cache-dir", str(cache), "--out", str(out)],
        capture_output=True,
        text=True,
        # 이 스크립트는 한글을 찍는다. 양쪽 끝을 다 고정하지 않으면 Windows
        # 기본 코덱(cp949)과 어긋나 파이프 디코딩이 깨지고, 깨지는 쪽이
        # stderr라 스크립트가 실패한 바로 그 순간 이유가 사라진다.
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 0, result.stderr
    (incident,) = load_incidents(out)
    assert incident.fetched_at == datetime.date(2026, 8, 28)


def test_reprocess_keeps_records_it_has_no_cache_for(tmp_path):
    """캐시는 .gitignore 대상이라 저장소보다 짧을 수 있다. 짧다는 이유로
    기존 기록을 지우면, 자동 수집이 러너에서 모아 둔 사고가 다른 PC에서
    재처리 한 번에 사라진다."""
    import subprocess

    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "CACHED00000000000001.json").write_text(
        json.dumps(
            {
                "pstNo": "CACHED00000000000001",
                "pstNm": "[8/19, 부산 강서구] 이동식 비계가 넘어져 떨어짐",
                "regYmd": "20260827",
                "body": "2026. 8. 19 (수), 14:08경\n부산 강서구 소재 공사현장에서\n"
                "이동식 비계가 넘어지며 떨어짐 (사망1명)",
                "fetchedAt": "2026-08-28",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out = tmp_path / "alerts.jsonl"
    orphan = {
        "pst_no": "UNCACHED000000000001",
        "posted_at": "2026-10-09",
        "occurred_at": "2026-10-06T15:20:00",
        "region": "전남광주 광산구",
        "site_type": "서비스·판매",
        "accident_type": ["깔림"],
        "fatalities": 1,
        "work_keywords": [],
        "source_url": POST_URL.format(pst_no="UNCACHED000000000001"),
        "fetched_at": "2026-10-09",
        "title": "[10/6, 전남광주 광산구] 넘어지는 펜스에 깔림",
    }
    out.write_text(json.dumps(orphan, ensure_ascii=False) + "\n", encoding="utf-8")

    script = REPO_ROOT / "scripts" / "fetch_kosha_incidents.py"
    result = subprocess.run(
        [sys.executable, str(script), "--reprocess", "--cache-dir", str(cache), "--out", str(out)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 0, result.stderr
    kept = {i.pst_no for i in load_incidents(out)}
    assert kept == {"CACHED00000000000001", "UNCACHED000000000001"}, result.stdout
    assert "재처리하지 못한 기존 기록 1건" in result.stdout


def test_coverage_counts_mapped_and_total(posts, lexicon, mapping_keywords, dataset):
    built = [_build(p, lexicon, mapping_keywords) for p in posts]
    matches = map_incidents(built, list(dataset.mappings.values()))
    mapped, total = coverage(matches)
    assert total == len(posts)
    assert 0 < mapped < total  # 버스 1건은 공백으로 남아야 한다


def _load_collector():
    """수집기는 scripts/ 아래라 패키지가 아니다. 파일에서 직접 읽는다."""
    import importlib.util

    path = REPO_ROOT / "scripts" / "fetch_kosha_incidents.py"
    spec = importlib.util.spec_from_file_location("kosha_collector", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_scan_stops_at_the_last_page_of_the_board(tmp_path, monkeypatch):
    """게시판의 끝을 한 페이지라도 넘겨 요청하면 grid 자체가 없는 응답이 온다.
    그건 API 구조 변경이 아니라 정상적인 끝인데, 가드가 예외를 던지면 그때까지
    모은 수집분이 **전부** 버려진다. 매일 도는 증분 수집은 '신규 없는 첫 페이지'
    에서 멈춰 여기 닿지 않으므로, 고장 나 있는 것은 전량 백필 쪽이다.

    응답의 totalCnt 가 끝을 알려 주므로 짧은 페이지로 추측할 필요가 없다.
    """
    collector = _load_collector()
    total = collector.PAGE_SIZE + 2  # 2페이지가 마지막, 거기 2건

    def row(n: int) -> dict:
        return {
            "pstNo": f"TESTPAGE{n:012d}",
            "pstNm": f"[8/19, 부산 강서구] 이동식 비계가 넘어져 떨어짐 {n}",
            "regYmd": "20260827",
        }

    pages = {
        1: [row(n) for n in range(collector.PAGE_SIZE)],
        2: [row(n) for n in range(collector.PAGE_SIZE, total)],
    }

    def fake_fetch_list(page: int):
        if page not in pages:
            raise collector.ApiError("list response has no bbsPstGrid — API shape changed")
        return pages[page], total

    monkeypatch.setattr(collector, "fetch_list", fake_fetch_list)
    monkeypatch.setattr(
        collector,
        "fetch_detail",
        lambda pst_no: "2026. 8. 19 (수), 14:08경\n부산 강서구 소재 공사현장에서\n"
        "이동식 비계가 넘어지며 떨어짐 (사망1명)",
    )

    out = tmp_path / "alerts.jsonl"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "fetch_kosha_incidents.py",
            "--pages",
            "250",
            "--delay",
            "0",
            "--cache-dir",
            str(tmp_path / "cache"),
            "--out",
            str(out),
        ],
    )

    assert collector.main() == 0
    assert len(load_incidents(out)) == total


def test_a_fatal_fall_leads_with_the_fall_provision(dataset, lexicon, mapping_keywords):
    """매처는 '무슨 작업을 하고 있었나'로만 순위를 매긴다. 그래서 지붕 철거 중
    떨어진 사망 사고가 demolition-work 를 1순위로 받았다. 철거도 실제로 하던
    작업이지만 **사람이 죽은 경위는 추락**이고, 그걸 규정하는 것은 제45조다."""
    incident = _build(
        {
            "pstNo": "TESTFALLROOF00000001",
            "pstNm": "[9/5, 경기 부천시] 지붕 철거 작업 중 떨어짐",
            "pstCn": "2026. 9. 5 (금), 11:20경\n경기 부천시 소재 공사현장에서\n"
            "지붕 철거 작업 중 떨어짐 (사망1명)",
            "regYmd": "20260908",
        },
        lexicon,
        mapping_keywords,
    )
    mappings = list(dataset.mappings.values())

    ranked = [r.mapping.mapping_id for r in map_incident(incident, mappings).results]

    assert ranked[0] == "roof-work"
    # 하던 작업이 사라지는 것은 아니다. 뒤로 갈 뿐이다.
    assert "demolition-work" in ranked


def test_a_partial_keyword_hit_does_not_outrank_an_exact_one(dataset, lexicon, mapping_keywords):
    """'리프트'는 '테이블리프트'·'시저리프트'에 부분 일치로 걸린다. 추락이라는
    이유만으로 그걸 올리면 화물용 승강기 추락이 고소작업대(제186조)로 간다.
    화물용 승강기는 양중기이지 고소작업대가 아니다."""
    incident = _build(
        {
            "pstNo": "TESTFALLLIFT00000001",
            "pstNm": "[5/13, 인천 미추홀구] 운반용 리프트에서 떨어짐",
            "pstCn": "2026. 5. 13 (수), 09:40경\n인천 미추홀구 소재 공장에서\n"
            "운반용 리프트에서 떨어짐 (사망1명)",
            "regYmd": "20260520",
        },
        lexicon,
        mapping_keywords,
    )
    mappings = list(dataset.mappings.values())

    ranked = [r.mapping.mapping_id for r in map_incident(incident, mappings).results]

    assert ranked[0] == "hoist-lift-operation"
    assert ranked.index("hoist-lift-operation") < ranked.index("aerial-work-platform")


def test_the_search_api_is_untouched_by_the_fall_rule(dataset):
    """사고 유형은 사고의 사실이지 질의어가 아니다. slm search 와 MCP 는
    사고 유형을 모르고, 알 필요도 없다 — 매처는 건드리지 않았다."""
    from safety_law_mapper.matcher import Query, match

    ranked = [r.mapping.mapping_id for r in match(list(dataset.mappings.values()), Query(keywords=["지붕", "철거"]))]

    assert ranked[0] == "demolition-work"
