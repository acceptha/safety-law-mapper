import pytest
import yaml

from safety_law_mapper.matcher import Query, match
from safety_law_mapper.models import WorkCategory

from .conftest import FIXTURES

_CASE_KEYS = {
    "name",
    "query",
    "must_include_mappings",
    "must_exclude_mappings",
    "top_mapping",
    "must_include_articles",
}


class _NoDuplicateKeyLoader(yaml.SafeLoader):
    """safe_load keeps the last of two identical keys and says nothing, so a
    case that repeats `must_include_articles` silently loses its first list."""


def _construct_mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key {key!r}", key_node.start_mark
            )
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)


_NoDuplicateKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping
)


def _parse_cases(text: str):
    return yaml.load(text, Loader=_NoDuplicateKeyLoader)


def _load_cases():
    return _parse_cases((FIXTURES / "golden_queries.yaml").read_text(encoding="utf-8"))


def _case_failures(case: dict, mappings: dict) -> list[str]:
    """Run one golden case against the matcher; return what it violates."""
    name = case.get("name", "?")
    failures = [f"[{name}] unknown key: {k}" for k in sorted(set(case) - _CASE_KEYS)]

    q = case["query"]
    query = Query(
        keywords=q.get("keywords", []),
        category=WorkCategory(q["category"]) if q.get("category") else None,
        employees=q.get("employees"),
    )
    results = match(list(mappings.values()), query)
    by_id = {r.mapping.mapping_id: r.mapping for r in results}
    got_ids = list(by_id)

    for mid in case.get("must_include_mappings", []):
        if mid not in by_id:
            failures.append(f"[{name}] missing mapping: {mid}")

    for mid in case.get("must_exclude_mappings", []):
        # An id that names no mapping would be "excluded" forever, typo or not.
        if mid not in mappings:
            failures.append(f"[{name}] must_exclude_mappings names no such mapping: {mid}")
        elif mid in by_id:
            failures.append(f"[{name}] mapping must not appear: {mid} (got {got_ids})")

    top = case.get("top_mapping")
    if top and got_ids[:1] != [top]:
        failures.append(f"[{name}] expected top {top}, got {got_ids[:3]}")

    for req in case.get("must_include_articles", []):
        # Read the article off the result, not off the YAML: an article on a
        # mapping the query never returns reaches no user (#19).
        mapping = by_id.get(req["mapping_id"])
        if mapping is None:
            failures.append(
                f"[{name}] {req['law_id']} {req['article_ref']} is expected via "
                f"{req['mapping_id']}, which the query does not return (got {got_ids})"
            )
            continue
        refs = {
            (al.law_id, art.article_ref)
            for al in mapping.applicable_laws
            for art in al.articles
        }
        if (req["law_id"], req["article_ref"]) not in refs:
            failures.append(
                f"[{name}] {req['mapping_id']} must include "
                f"{req['law_id']} {req['article_ref']}"
            )
    return failures


def test_golden_queries(dataset):
    cases = _load_cases()
    assert cases, "golden fixture file is empty"
    failures = [f for case in cases for f in _case_failures(case, dataset.mappings)]
    assert not failures, "\n".join(failures)


def test_golden_case_names_are_unique():
    names = [c["name"] for c in _load_cases()]
    assert len(names) == len(set(names)), sorted(n for n in set(names) if names.count(n) > 1)


def test_golden_fixture_pins_exclusions():
    """must_exclude_mappings가 문법만 있고 쓰이지 않는 상태로 돌아가지 않게 한다."""
    assert any(c.get("must_exclude_mappings") for c in _load_cases())


# --- 검사기 자체가 실제로 무는지 (합성 케이스) ---------------------------------


def test_excluded_mapping_in_results_fails(dataset):
    """'굴착'은 굴착기(excavator-operation)를 부분일치로 끌어온다."""
    case = {
        "name": "synthetic",
        "query": {"keywords": ["굴착"]},
        "must_exclude_mappings": ["excavator-operation"],
    }
    failures = _case_failures(case, dataset.mappings)
    assert len(failures) == 1 and "must not appear: excavator-operation" in failures[0]


def test_excluded_mapping_absent_passes(dataset):
    case = {
        "name": "synthetic",
        "query": {"keywords": ["굴착"]},
        "must_exclude_mappings": ["forklift-operation"],
    }
    assert _case_failures(case, dataset.mappings) == []


def test_excluding_an_unknown_mapping_fails(dataset):
    case = {
        "name": "synthetic",
        "query": {"keywords": ["굴착"]},
        "must_exclude_mappings": ["excavator-opration"],
    }
    failures = _case_failures(case, dataset.mappings)
    assert len(failures) == 1 and "no such mapping" in failures[0]


def test_article_on_mapping_outside_results_fails(dataset):
    """조문이 데이터에 있어도, 질의가 그 매핑을 돌려주지 않으면 실패다 (#19)."""
    case = {
        "name": "synthetic",
        "query": {"keywords": ["지게차"]},
        "must_include_articles": [
            {"mapping_id": "confined-space-work", "law_id": "osh-rule", "article_ref": "제619조"}
        ],
    }
    failures = _case_failures(case, dataset.mappings)
    assert len(failures) == 1 and "does not return" in failures[0]


def test_article_missing_from_returned_mapping_fails(dataset):
    case = {
        "name": "synthetic",
        "query": {"keywords": ["지게차"]},
        "must_include_articles": [
            {"mapping_id": "forklift-operation", "law_id": "osh-rule", "article_ref": "제619조"}
        ],
    }
    failures = _case_failures(case, dataset.mappings)
    assert len(failures) == 1 and "must include osh-rule 제619조" in failures[0]


def test_misspelled_case_key_fails(dataset):
    """오타 난 키는 조용히 무시되어 아무것도 검사하지 않는다."""
    case = {
        "name": "synthetic",
        "query": {"keywords": ["지게차"]},
        "must_exclude_mapping": ["forklift-operation"],
    }
    assert _case_failures(case, dataset.mappings) == [
        "[synthetic] unknown key: must_exclude_mapping"
    ]


def test_duplicate_key_in_fixture_is_rejected():
    text = (
        "- name: dup\n"
        "  query: {keywords: [지게차]}\n"
        "  must_include_articles: []\n"
        "  must_include_articles: []\n"
    )
    with pytest.raises(yaml.YAMLError, match="duplicate key"):
        _parse_cases(text)
