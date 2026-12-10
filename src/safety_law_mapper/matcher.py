"""Condition-matching engine. Pure functions only — no I/O.

Ranking (confirmed 2026-08-26; keyword axis refined 2026-08-27, #11):
  1. exact category match
  2. keyword score — an exact keyword match counts double a substring match,
     so entries whose keyword equals the query term outrank entries matched
     only via containment ('크레인' in '타워크레인'). A match against
     work_type.name_ko counts as partial even when exact. Deliberate
     tradeoff of the single-integer score: two partial matches tie with
     one exact match (2*PARTIAL == EXACT); match-count and precision are
     not separately ranked. Containment that is only spelling, not meaning
     ('크레인' in '포크레인'), does not count — see _FALSE_COMPOUNDS (#20)
  3. condition specificity (number of non-empty conditions on the entry)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import Conditions, Mapping, WorkCategory


@dataclass(frozen=True)
class Query:
    keywords: list[str] = field(default_factory=list)
    category: WorkCategory | None = None
    employees: int | None = None
    substances: list[str] = field(default_factory=list)
    equipment: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class MatchResult:
    mapping: Mapping
    category_match: bool
    keyword_score: int
    specificity: int

    @property
    def score(self) -> tuple[int, int, int]:
        return (int(self.category_match), self.keyword_score, self.specificity)


def _conditions_allow(cond: Conditions, query: Query) -> bool:
    """A mapping is excluded only when the query explicitly contradicts its conditions.

    Absent query fields never exclude — we only return what data explicitly encodes,
    and an unknown query field means "no constraint given".
    """
    if query.employees is not None:
        if cond.min_employees is not None and query.employees < cond.min_employees:
            return False
        if cond.max_employees is not None and query.employees > cond.max_employees:
            return False
    if query.substances and cond.substances:
        if not set(query.substances) & set(cond.substances):
            return False
    if query.equipment and cond.equipment:
        if not set(query.equipment) & set(cond.equipment):
            return False
    return True


_EXACT_WEIGHT = 2
_PARTIAL_WEIGHT = 1


# 가짜 합성어 — 글자로는 다른 키워드를 품고 있지만 뜻으로는 품지 않는 말.
# {품은 말: (그 안에서 세지 않을 말, ...)}
#
# 부분일치는 "합성어는 제 머리말의 일종"이라는 데 기댄다: 타워크레인은
# 크레인이고 가스용접은 용접이다. 그 전제가 깨지는 말만 여기 적는다.
#
# 길이·위치 규칙으로는 가를 수 없다 (#20, 2026-12 측정: 어휘 252개 안의
# 부분일치 56쌍). 틀린 쌍과 의도한 쌍의 모양이 같다 — '크레인'은
# '타워크레인'에서도 '포크레인'에서도 3음절 접미이고, '하물'⊂'낙하물'과
# '비계'⊂'달비계'는 둘 다 2음절 접미다. 최소 음절 길이를 걸면 비계·용접·
# 해체·운반·굴착의 의도한 부분일치가 같이 죽는다.
#
# 같은 문제를 사고속보 쪽은 렉시콘의 `suppress` 로 푼다 (incidents.
# _fully_absorbed). web/matcher.js 에 같은 표가 있다 — 함께 고칠 것.
_FALSE_COMPOUNDS: dict[str, tuple[str, ...]] = {
    # 포클레인(Poclain)은 굴착기의 상표명이다. 크레인도 지게차 포크도 아니다.
    "포크레인": ("크레인", "포크"),
    # 낙하+물이지 낙+하물이 아니다. 하물은 크레인이 매단 짐이다.
    "낙하물": ("하물",),
    # 방호선반은 낙하물을 받는 선반(shelf), 키워드 '선반'은 공작기계(lathe)다.
    "방호선반": ("선반",),
}


def _contains(whole: str, part: str) -> bool:
    """`part in whole`, not counting occurrences that sit inside a false compound.

    '낙하물 방지망' does not contain '하물'; '포크레인과 크레인' still contains
    '크레인' because one occurrence stands on its own.
    """
    if part not in whole:
        return False
    for compound, parts in _FALSE_COMPOUNDS.items():
        if part in parts:
            whole = whole.replace(compound, "\0")
    return part in whole


def _keyword_score(mapping: Mapping, query_keywords: list[str]) -> int:
    score = 0
    entry_keywords = mapping.work_type.keywords
    for qk in query_keywords:
        if qk in entry_keywords:
            score += _EXACT_WEIGHT
        elif any(_contains(ek, qk) or _contains(qk, ek) for ek in entry_keywords):
            score += _PARTIAL_WEIGHT
        elif _contains(mapping.work_type.name_ko, qk):
            score += _PARTIAL_WEIGHT
    return score


def _specificity(cond: Conditions) -> int:
    n = 0
    if cond.min_employees is not None:
        n += 1
    if cond.max_employees is not None:
        n += 1
    n += len(cond.substances)
    n += len(cond.equipment)
    return n


def match(mappings: list[Mapping], query: Query) -> list[MatchResult]:
    """Return ranked matches. A mapping matches if it has at least one positive
    signal (category match or keyword hit) and its conditions don't exclude the query.
    A query with no keywords and no category matches nothing (never guess)."""
    results: list[MatchResult] = []
    for m in mappings:
        if not _conditions_allow(m.conditions, query):
            continue
        category_match = query.category is not None and m.work_type.category == query.category
        keyword_score = _keyword_score(m, query.keywords) if query.keywords else 0
        if not category_match and keyword_score == 0:
            continue
        results.append(
            MatchResult(
                mapping=m,
                category_match=category_match,
                keyword_score=keyword_score,
                specificity=_specificity(m.conditions),
            )
        )
    results.sort(key=lambda r: (-r.score[0], -r.score[1], -r.score[2], r.mapping.mapping_id))
    return results
