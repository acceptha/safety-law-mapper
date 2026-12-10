import pytest

from safety_law_mapper.matcher import _FALSE_COMPOUNDS, Query, _contains, match
from safety_law_mapper.models import WorkCategory


def _mappings(dataset):
    return list(dataset.mappings.values())


def test_empty_query_matches_nothing(dataset):
    assert match(_mappings(dataset), Query()) == []


def test_keyword_match(dataset):
    results = match(_mappings(dataset), Query(keywords=["밀폐공간"]))
    ids = [r.mapping.mapping_id for r in results]
    assert "confined-space-work" in ids


def test_composite_query_ranks_composite_first(dataset):
    results = match(_mappings(dataset), Query(keywords=["밀폐공간", "용접"]))
    assert results[0].mapping.mapping_id == "confined-space-welding"


def test_category_match(dataset):
    results = match(_mappings(dataset), Query(category=WorkCategory.CONFINED_SPACE))
    ids = {r.mapping.mapping_id for r in results}
    assert ids == {"confined-space-work", "confined-space-welding"}


def test_category_beats_keyword_count(dataset):
    # welding-cutting gets keyword hits; confined-space entries get category match
    results = match(
        _mappings(dataset),
        Query(keywords=["용접"], category=WorkCategory.CONFINED_SPACE),
    )
    assert results[0].category_match is True


def test_equipment_condition_excludes_on_mismatch(dataset):
    # welding-cutting requires welding-machine; a disjoint equipment list excludes it
    results = match(_mappings(dataset), Query(keywords=["용접"], equipment=["forklift"]))
    ids = [r.mapping.mapping_id for r in results]
    assert "welding-cutting" not in ids


def test_absent_query_fields_do_not_exclude(dataset):
    # No equipment given in query -> equipment-conditioned entries still match
    results = match(_mappings(dataset), Query(keywords=["용접"]))
    ids = [r.mapping.mapping_id for r in results]
    assert "welding-cutting" in ids


def test_deterministic_order(dataset):
    q = Query(keywords=["밀폐공간", "용접"])
    r1 = [r.mapping.mapping_id for r in match(_mappings(dataset), q)]
    r2 = [r.mapping.mapping_id for r in match(_mappings(dataset), q)]
    assert r1 == r2


def test_exact_keyword_beats_substring_crane(dataset):
    # '크레인' is an exact keyword of crane-lifting; tower-crane-assembly
    # matches only via containment ('크레인' in '타워크레인'). Before this
    # change both scored 1 hit and specificity put tower-crane-assembly first.
    results = match(_mappings(dataset), Query(keywords=["크레인"]))
    assert results[0].mapping.mapping_id == "crane-lifting"


def test_exact_keyword_beats_substring_gas_welding(dataset):
    # '가스용접' is an exact keyword of gas-welding; other welding mappings
    # match only via '용접' containment
    results = match(_mappings(dataset), Query(keywords=["가스용접"]))
    assert results[0].mapping.mapping_id == "gas-welding"


# --- 가짜 합성어: 글자로만 품은 부분일치는 세지 않는다 (#20) -----------------


def _ids(dataset, *keywords):
    return [r.mapping.mapping_id for r in match(_mappings(dataset), Query(keywords=list(keywords)))]


@pytest.mark.parametrize(
    ("keyword", "wrong"),
    [
        ("크레인", "excavator-operation"),  # 포크레인
        ("포크", "excavator-operation"),
        ("포크레인", "crane-lifting"),
        ("포크레인", "forklift-operation"),
        ("낙하물", "crane-lifting"),  # 하물
        ("낙하물 방지망", "crane-lifting"),
        ("하물", "falling-object-protection"),
        ("선반", "falling-object-protection"),  # 방호선반
        ("방호선반", "machine-servicing"),
    ],
)
def test_false_compound_does_not_match(dataset, keyword, wrong):
    ids = _ids(dataset, keyword)
    assert ids, f"{keyword!r} 가 아무것도 돌려주지 않는다"
    assert wrong not in ids


@pytest.mark.parametrize(
    ("keyword", "kept"),
    [
        ("크레인", "tower-crane-assembly"),  # 타워크레인은 크레인이다
        ("가스용접", "welding-cutting"),
        ("용접", "gas-welding"),
        ("비계", "suspended-scaffold-work"),  # '하물'⊂'낙하물'과 모양이 같은 2음절 접미
        ("달비계", "scaffold-assembly"),
        ("굴착", "excavator-operation"),
        ("고소작업", "aerial-work-platform"),
        ("구축물", "demolition-work"),  # name_ko 부분일치 (keyword_policy.yaml)
        ("해체", "tower-crane-assembly"),
        ("해체", "scaffold-assembly"),
    ],
)
def test_real_compound_still_matches_partially(dataset, keyword, kept):
    """길이·위치로 자르지 않는다 — 의도한 부분일치는 그대로다."""
    assert kept in _ids(dataset, keyword)


def test_false_compound_keeps_a_standalone_occurrence():
    assert not _contains("포크레인", "크레인")
    assert not _contains("낙하물 방지망", "하물")
    assert _contains("타워크레인", "크레인")
    # 가짜 합성어 밖에 한 번이라도 따로 서 있으면 센다.
    assert _contains("포크레인과 크레인", "크레인")
    assert _contains("낙하물과 하물", "하물")
    # 표에 적힌 쌍만 막는다 — 같은 합성어 안의 다른 말은 그대로다.
    assert _contains("낙하물", "낙하")


def test_false_compound_applies_to_free_text_query(dataset):
    """어휘에 없는 질의어 안에 든 가짜 합성어도 같다."""
    ids = _ids(dataset, "포크레인 작업")
    assert "excavator-operation" in ids
    assert "crane-lifting" not in ids and "forklift-operation" not in ids


def test_false_compound_exact_keyword_is_untouched(dataset):
    """정확일치는 표를 거치지 않는다."""
    results = match(_mappings(dataset), Query(keywords=["포크레인"]))
    assert [(r.mapping.mapping_id, r.keyword_score) for r in results] == [
        ("excavator-operation", 2)
    ]


def test_false_compound_table_names_live_keywords(dataset):
    """표의 낱말이 어휘에서 사라지면 그 줄은 죽은 줄이다 — 지우라고 알린다."""
    vocabulary = {k for m in _mappings(dataset) for k in m.work_type.keywords}
    for compound, parts in _FALSE_COMPOUNDS.items():
        assert compound in vocabulary, compound
        for part in parts:
            assert part in compound and part != compound
            assert part in vocabulary, part
