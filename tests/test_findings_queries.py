"""Unit tests verifying Week 4 findings SQL queries and chart generator."""

from __future__ import annotations

from pathlib import Path

SQL_PATH = Path("sql/findings_queries.sql")
CHART_SCRIPT_PATH = Path("report/generate_charts.py")


def test_findings_sql_exists_and_has_all_four_queries() -> None:
    assert SQL_PATH.exists(), "sql/findings_queries.sql is missing"
    content = SQL_PATH.read_text(encoding="utf-8")

    for marker in ("Q1:", "Q2:", "Q3:", "Q4:"):
        assert marker in content, f"Expected query marker {marker} in {SQL_PATH}"


def test_findings_sql_excludes_unallocated_and_applies_cap() -> None:
    content = SQL_PATH.read_text(encoding="utf-8")
    assert "Unallocated" in content, "Queries should filter out Unallocated site rows"
    assert "LEAST(raw_exposure_rs, monthly_cap_rs)" in content, "Q1 must apply monthly cap per site"
    assert "ON HOLD" in content, "Q3 must count requests ending ON HOLD"
    assert "is_shift_end_flag" in content, "Q4 must compare breaches with/without shift-end flag"


def test_chart_generator_defines_all_six_charts() -> None:
    assert CHART_SCRIPT_PATH.exists(), "report/generate_charts.py is missing"
    content = CHART_SCRIPT_PATH.read_text(encoding="utf-8")

    expected_functions = (
        "plot_site_exposure",
        "plot_category_exposure",
        "plot_on_hold_share",
        "plot_shift_end_comparison",
        "plot_june_vs_may_hours",
        "plot_monthly_exposure_trend",
    )
    for fn_name in expected_functions:
        assert f"def {fn_name}(" in content, f"Missing {fn_name} in {CHART_SCRIPT_PATH}"