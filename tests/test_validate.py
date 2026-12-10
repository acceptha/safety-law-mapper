import shutil

import yaml

from safety_law_mapper.amendments import AmendmentTable
from safety_law_mapper.validate import validate_data

from .conftest import DATA_DIR, SCHEMA_DIR


def test_seed_data_validates():
    report = validate_data(DATA_DIR, SCHEMA_DIR)
    assert report.ok, report.errors
    assert report.checked_files >= 5


def test_seed_data_has_no_unreviewed_shared_keywords():
    """일반어 소유권 결함(§7.8)이 다시 들어오면 여기서 걸린다."""
    report = validate_data(DATA_DIR, SCHEMA_DIR)
    assert report.warnings == [], report.warnings


def test_over_shared_keyword_warns(tmp_path):
    data = _copy_data(tmp_path)
    for name in ("ladder-work.yaml", "aerial-work-platform.yaml"):
        f = data / "mappings" / name
        f.write_text(
            f.read_text(encoding="utf-8").replace(
                "  keywords: [", "  keywords: [추락, ", 1
            ),
            encoding="utf-8",
        )
    report = validate_data(data, SCHEMA_DIR)
    assert report.ok, report.errors  # 경고이지 오류가 아니다
    assert any("'추락'" in w for w in report.warnings), report.warnings


def test_allowlisted_keyword_is_not_warned(tmp_path):
    """정책 파일에 근거와 함께 등록된 공유는 경고하지 않는다."""
    data = _copy_data(tmp_path)
    report = validate_data(data, SCHEMA_DIR)
    assert not any("'협착'" in w for w in report.warnings)
    (data / "keyword_policy.yaml").write_text("shared_keywords: []\n", encoding="utf-8")
    report = validate_data(data, SCHEMA_DIR)
    assert any("'협착'" in w for w in report.warnings), report.warnings


def _copy_data(tmp_path):
    dst = tmp_path / "data"
    shutil.copytree(DATA_DIR, dst)
    return dst


def test_unknown_law_fk_is_caught(tmp_path):
    data = _copy_data(tmp_path)
    f = data / "mappings" / "confined-space-work.yaml"
    f.write_text(
        f.read_text(encoding="utf-8").replace("law_id: osh-rule", "law_id: no-such-law"),
        encoding="utf-8",
    )
    report = validate_data(data, SCHEMA_DIR)
    assert not report.ok
    assert any("unknown law_id" in e for e in report.errors)


def test_bad_category_is_caught(tmp_path):
    data = _copy_data(tmp_path)
    f = data / "mappings" / "welding-cutting.yaml"
    f.write_text(
        f.read_text(encoding="utf-8").replace("category: hot-work", "category: nonsense"),
        encoding="utf-8",
    )
    report = validate_data(data, SCHEMA_DIR)
    assert not report.ok


def test_duplicate_mapping_id_is_caught(tmp_path):
    data = _copy_data(tmp_path)
    src = data / "mappings" / "welding-cutting.yaml"
    (data / "mappings" / "zz-copy.yaml").write_text(
        src.read_text(encoding="utf-8"), encoding="utf-8"
    )
    report = validate_data(data, SCHEMA_DIR)
    assert not report.ok
    assert any("duplicate mapping_id" in e for e in report.errors)


def test_bad_date_range_is_caught(tmp_path):
    data = _copy_data(tmp_path)
    f = data / "mappings" / "welding-cutting.yaml"
    txt = f.read_text(encoding="utf-8").replace(
        'valid_from: "2021-05-28"\n        valid_until: null',
        'valid_from: "2021-05-28"\n        valid_until: "2018-01-01"',
    )
    f.write_text(txt, encoding="utf-8")
    report = validate_data(data, SCHEMA_DIR)
    assert not report.ok
    assert any("valid_from" in e for e in report.errors)


def _inject_keyword(path, keyword: str) -> None:
    """매핑의 keywords 목록 맨 앞에 키워드를 끼워 넣는다.

    문자열을 통째로 치환하면 키워드 목록이 바뀔 때 치환이 조용히 실패하고
    (no-op) 경고가 없는 이유를 추적하기 어려워진다. 주입 성공을 단언한다.
    """
    text = path.read_text(encoding="utf-8")
    marker = "  keywords: ["
    assert marker in text, f"{path.name}: keywords 목록을 찾지 못했습니다"
    path.write_text(text.replace(marker, marker + keyword + ", ", 1), encoding="utf-8")


def test_generic_term_monopolised_by_narrow_mapping_warns(tmp_path):
    """공유 개수로는 영원히 안 걸리는 모양 — 좁은 매핑이 일반어를 독점한 경우."""
    data = _copy_data(tmp_path)
    _inject_keyword(data / "mappings" / "gas-welding.yaml", "산소")
    report = validate_data(data, SCHEMA_DIR)
    assert report.ok, report.errors  # 경고이지 오류가 아니다
    assert any("'산소'" in w for w in report.warnings), report.warnings


def test_generic_term_taken_from_its_owner_warns(tmp_path):
    data = _copy_data(tmp_path)
    _inject_keyword(data / "mappings" / "tower-crane-assembly.yaml", "해체")
    report = validate_data(data, SCHEMA_DIR)
    assert any("'해체'" in w and "demolition-work" in w for w in report.warnings), report.warnings


def test_owner_itself_is_not_warned():
    """소유자가 자기 일반어를 갖는 것은 정상이다."""
    report = validate_data(DATA_DIR, SCHEMA_DIR)
    assert not any("'추락'" in w for w in report.warnings), report.warnings


# --- 개정 부령 시행일 표 대조 (#22) ---------------------------------------


def _amendment_table():
    path = DATA_DIR / "amendments" / "osh-rule.yaml"
    return AmendmentTable.from_doc(yaml.safe_load(path.read_text(encoding="utf-8")), path.name)


def _rewrite_yaml(path, edit) -> None:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    edit(doc)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _set_valid_from(data, mapping_file: str, article_ref: str, date: str) -> None:
    """복사한 데이터에서 한 조문의 valid_from 을 바꾼다. 못 찾으면 실패한다."""
    hits = []

    def edit(doc):
        for law in doc["applicable_laws"]:
            for article in law["articles"]:
                if law["law_id"] == "osh-rule" and article["article_ref"] == article_ref:
                    article["valid_from"] = date
                    hits.append(article_ref)

    _rewrite_yaml(data / "mappings" / mapping_file, edit)
    assert hits, f"{mapping_file}: {article_ref} 를 찾지 못했습니다"


def _valid_from_errors(report) -> list[str]:
    return [e for e in report.errors if "valid_from" in e]


def test_enforcement_date_passes(tmp_path):
    """제417호는 공포한 날(2024-06-28)부터 시행한다."""
    data = _copy_data(tmp_path)
    _set_valid_from(data, "ladder-work.yaml", "제42조", "2024-06-28")
    report = validate_data(data, SCHEMA_DIR)
    assert report.ok, report.errors


def test_promulgation_date_is_rejected(tmp_path):
    """제273호는 2019-12-26 공포, 2020-01-16 시행. 공포일은 시행일 자리에 못 온다."""
    data = _copy_data(tmp_path)
    _set_valid_from(data, "ladder-work.yaml", "제42조", "2019-12-26")
    errors = _valid_from_errors(validate_data(data, SCHEMA_DIR))
    assert len(errors) == 1, errors
    assert "ladder-work.yaml: 제42조" in errors[0]
    assert "제273호의 공포일" in errors[0] and "2020-01-16" in errors[0]


def test_wholly_deferred_article_must_use_its_deferral_date(tmp_path):
    """제179조는 제273호 부칙 단서로 2021-01-16 시행 — 기본 시행일도 틀린 값이다."""
    table = _amendment_table()
    assert table.problem("제179조", "2021-01-16") is None
    for wrong in ("2020-01-16", "2019-12-26"):
        assert "2021-01-16" in table.problem("제179조", wrong)
    # 제367호 굴착기 조문
    assert table.problem("제221조의2", "2023-07-01") is None
    assert "2023-07-01" in table.problem("제221조의2", "2022-10-18")

    data = _copy_data(tmp_path)
    _set_valid_from(data, "forklift-operation.yaml", "제179조", "2020-01-16")
    errors = _valid_from_errors(validate_data(data, SCHEMA_DIR))
    assert len(errors) == 1 and "제179조" in errors[0] and "유예" in errors[0], errors


def test_deferral_date_belongs_only_to_its_articles():
    """2023-07-01 은 제221조의2~4 만의 시행일이다."""
    problem = _amendment_table().problem("제42조", "2023-07-01")
    assert problem and "제367호" in problem and "2022-10-18" in problem


def test_partially_deferred_article_accepts_both_dates():
    """제442조는 제1항 단서만 유예됐다. 요약한 의무에 따라 두 날짜가 모두 가능하다."""
    table = _amendment_table()
    assert table.problem("제442조", "2020-01-16") is None
    assert table.problem("제442조", "2021-01-16") is None


def test_unknown_date_tells_the_contributor_to_add_a_verified_row(tmp_path):
    data = _copy_data(tmp_path)
    _set_valid_from(data, "ladder-work.yaml", "제42조", "2022-02-02")
    errors = _valid_from_errors(validate_data(data, SCHEMA_DIR))
    assert len(errors) == 1, errors
    assert "표에 없는 날짜" in errors[0]
    assert "data/amendments/osh-rule.yaml" in errors[0]


def test_off_by_one_date_gets_a_nearby_hint():
    """'공포 후 1년이 경과한 날'은 2025-06-29 다. 하루 이른 값에 맞는 날짜를 알려 준다."""
    problem = _amendment_table().problem("제87조", "2025-06-28")
    assert problem and "2025-06-29(제417호)" in problem


def test_date_before_the_full_revision_is_rejected():
    problem = _amendment_table().problem("제42조", "2009-01-01")
    assert problem and "2011-07-06" in problem


def test_law_without_a_table_is_not_checked(tmp_path):
    """표가 없는 법령의 날짜는 이 규칙이 건드리지 않는다."""
    data = _copy_data(tmp_path)
    (data / "amendments" / "osh-rule.yaml").unlink()
    _set_valid_from(data, "ladder-work.yaml", "제42조", "2019-12-26")
    report = validate_data(data, SCHEMA_DIR)
    assert report.ok, report.errors


def test_known_exceptions_are_the_only_offenders_in_seed_data(tmp_path):
    """표의 known_exceptions 를 비우면 드러나는 위반은 전부 거기 적힌 것이어야 한다.

    매핑이 먼저 고쳐져 목록에만 남는 것은 허용한다(그때 목록에서 지운다).
    """
    data = _copy_data(tmp_path)
    listed = set()

    def edit(doc):
        for e in doc["known_exceptions"]:
            listed.add((f"{e['mapping_id']}.yaml", e["article_ref"], e["valid_from"]))
        doc["known_exceptions"] = []

    _rewrite_yaml(data / "amendments" / "osh-rule.yaml", edit)
    surfaced = set()
    for error in _valid_from_errors(validate_data(data, SCHEMA_DIR)):
        file_name, ref, rest = error.split(": ", 2)
        surfaced.add((file_name, ref, rest.split()[1]))
    assert surfaced <= listed, surfaced - listed


def test_inconsistent_table_is_caught(tmp_path):
    """시행일이 공포일보다 빠른 행은 표 자체의 오류다."""
    data = _copy_data(tmp_path)

    def edit(doc):
        row = next(a for a in doc["amendments"] if a["number"] == 273)
        row["enforced_on"] = "2019-01-16"

    _rewrite_yaml(data / "amendments" / "osh-rule.yaml", edit)
    report = validate_data(data, SCHEMA_DIR)
    assert any("제273호" in e and "공포일" in e for e in report.errors), report.errors


def test_table_schema_violation_is_caught(tmp_path):
    data = _copy_data(tmp_path)

    def edit(doc):
        del doc["amendments"][0]["promulgated_on"]

    _rewrite_yaml(data / "amendments" / "osh-rule.yaml", edit)
    report = validate_data(data, SCHEMA_DIR)
    assert any("osh-rule.yaml" in e and "promulgated_on" in e for e in report.errors), report.errors


# --- unchanged_since: 뒤의 개정이 요약한 의무를 바꾸지 않은 항목 -------------


def _unchanged_errors(report) -> list[str]:
    return [e for e in report.errors if "unchanged_since" in e]


def test_unchanged_since_record_without_its_mapping_entry_is_an_error(tmp_path):
    """매핑의 날짜를 고치면 기록도 따라 고쳐야 한다. 짝 없는 기록은 남지 않는다."""
    data = _copy_data(tmp_path)
    _set_valid_from(data, "machine-servicing.yaml", "제87조", "2025-06-29")
    report = validate_data(data, SCHEMA_DIR)
    errors = _unchanged_errors(report)
    assert len(errors) == 1 and report.errors == errors, report.errors
    assert "machine-servicing 제87조 2011-07-06" in errors[0]
    assert "매핑 항목이 없습니다" in errors[0]


def test_unchanged_since_must_name_known_later_amendments(tmp_path):
    data = _copy_data(tmp_path)

    def edit(doc):
        record = next(
            r for r in doc["unchanged_since"]
            if r["mapping_id"] == "machine-servicing" and r["article_ref"] == "제87조"
        )
        record["later_amendments"] = [30, 9999]

    _rewrite_yaml(data / "amendments" / "osh-rule.yaml", edit)
    errors = _unchanged_errors(validate_data(data, SCHEMA_DIR))
    assert len(errors) == 2, errors
    assert any("제30호" in e and "뒤의 개정이 아닙니다" in e for e in errors)
    assert any("제9999호" in e and "표에 없는 부령" in e for e in errors)


def test_unchanged_since_duplicate_is_an_error(tmp_path):
    data = _copy_data(tmp_path)
    _rewrite_yaml(
        data / "amendments" / "osh-rule.yaml",
        lambda doc: doc["unchanged_since"].append(dict(doc["unchanged_since"][0])),
    )
    errors = _unchanged_errors(validate_data(data, SCHEMA_DIR))
    assert len(errors) == 1 and "두 번" in errors[0], errors


def test_unchanged_since_requires_amendments_and_a_reason(tmp_path):
    """부령 번호와 이유 없이 날짜만 통과시키는 기록은 스키마가 받지 않는다."""
    data = _copy_data(tmp_path)

    def edit(doc):
        del doc["unchanged_since"][0]["reason"]
        doc["unchanged_since"][1]["later_amendments"] = []

    _rewrite_yaml(data / "amendments" / "osh-rule.yaml", edit)
    report = validate_data(data, SCHEMA_DIR)
    assert any("'reason' is a required property" in e for e in report.errors), report.errors
    assert any("later_amendments" in e for e in report.errors), report.errors


def test_base_date_is_rejected_when_the_whole_change_to_the_article_was_deferred():
    """부령이 그 조에서 고친 것이 유예된 항·호뿐이면 기본 시행일은 그 조의 날짜가 아니다.

    제417호는 제87조에서 제8항·제9항만 고쳤고 둘 다 2025-06-29 로 유예했다.
    제450호의 제241조(제2항제4호 후단), 제206호의 제14조(제2항 후단)도 같다.
    """
    table = _amendment_table()
    assert table.problem("제87조", "2025-06-29") is None
    assert "2025-06-29" in table.problem("제87조", "2024-06-28")
    assert table.problem("제241조", "2026-03-02") is None
    assert "2026-03-02" in table.problem("제241조", "2025-09-01")
    assert table.problem("제14조", "2018-12-29") is None
    assert "2018-12-29" in table.problem("제14조", "2017-12-28")
    # 같은 단서에 묶였어도 다른 항이 기본 시행일에 시행된 조문은 두 날짜를 다 받는다.
    assert table.problem("제42조", "2017-12-28") is None
    assert table.problem("제184조", "2024-06-28") is None
