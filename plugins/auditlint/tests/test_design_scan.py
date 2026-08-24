"""Regression suite for design_scan.py.

pytest auditlint/tests/test_design_scan.py -v
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from design_scan import scan

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def fixture(name):
    return os.path.join(FIXTURES_DIR, name)


def rules(result):
    return {f["rule"] for f in result["findings"]}


def severities(result):
    return {f["severity"] for f in result["findings"]}


# -- test-selection mismatch: independent test on paired-looking data --

def test_demographic_independent_test_on_paired_columns_flags():
    r = scan(fixture("fixture_paired_used_wrong.py"))
    assert "test-selection-mismatch" in rules(r)
    assert "FLAG" in severities(r)


def test_clinical_before_after_independent_test_flags():
    r = scan(fixture("fixture_clinical_before_after.py"))
    assert "test-selection-mismatch" in rules(r)
    assert "FLAG" in severities(r)


def test_model_version_comparison_independent_test_flags():
    r = scan(fixture("fixture_model_version_regression.py"))
    assert "test-selection-mismatch" in rules(r)
    assert "FLAG" in severities(r)


def test_loc_style_column_access_still_detected():
    r = scan(fixture("fixture_loc_paired.py"))
    assert "test-selection-mismatch" in rules(r)


def test_column_name_stored_in_variable_still_detected():
    r = scan(fixture("fixture_var_column_names.py"))
    assert "test-selection-mismatch" in rules(r)


# -- test-selection mismatch: paired test on independently filtered groups --

def test_ab_test_paired_test_on_independent_groups_blocks():
    r = scan(fixture("fixture_ab_test_conversion.py"))
    assert "test-selection-mismatch" in rules(r)
    assert "BLOCKING" in severities(r)

# -- correctly-designed comparisons should pass silently --

def test_correctly_used_independent_test_passes():
    r = scan(fixture("fixture_independent_correct.py"))
    assert r["findings"] == []


def test_correctly_used_paired_test_passes():
    r = scan(fixture("fixture_paired_correct.py"))
    assert r["findings"] == []


def test_query_style_independent_groups_passes():
    r = scan(fixture("fixture_query_independent.py"))
    assert r["findings"] == []


def test_mask_stored_in_variable_independent_groups_passes():
    r = scan(fixture("fixture_mask_indirection_independent.py"))
    assert r["findings"] == []


# -- missing multiple-comparison correction --

def test_loop_over_demographic_attributes_without_correction_flags():
    r = scan(fixture("fixture_multi_no_correction.py"))
    assert "missing-multiple-comparison-correction" in rules(r)


def test_loop_over_product_metrics_without_correction_flags():
    r = scan(fixture("fixture_engagement_no_correction.py"))
    assert "missing-multiple-comparison-correction" in rules(r)


def test_loop_with_correction_applied_passes():
    r = scan(fixture("fixture_multi_with_correction.py"))
    assert "missing-multiple-comparison-correction" not in rules(r)

# -- fit/eval leakage --

def test_fit_and_score_on_identical_data_blocks():
    r = scan(fixture("fixture_leakage.py"))
    assert "fit-eval-leakage" in rules(r)
    assert "BLOCKING" in severities(r)


def test_fit_and_score_on_held_out_data_passes():
    r = scan(fixture("fixture_leakage_mitigated.py"))
    assert "fit-eval-leakage" not in rules(r)


def test_recommender_style_leakage_blocks():
    r = scan(fixture("fixture_recommender_leakage.py"))
    assert "fit-eval-leakage" in rules(r)


# -- boundaries of single-file static analysis --

def test_scope_boundary_leakage_via_transformed_copy_is_not_detected():
    r = scan(fixture("fixture_leakage_via_copy.py"))
    assert "fit-eval-leakage" not in rules(r)


def test_scope_boundary_test_call_inside_a_function_invoked_from_a_loop_is_not_detected():
    r = scan(fixture("fixture_helper_function_loop.py"))
    assert "missing-multiple-comparison-correction" not in rules(r)



# -- relevance signal used by the hook --

def test_irrelevant_code_reports_not_relevant(tmp_path):
    p = tmp_path / "not_stats.py"
    p.write_text("def add(a, b):\n    return a + b\n")
    r = scan(str(p))
    assert r["relevant"] is False
    assert r["findings"] == []