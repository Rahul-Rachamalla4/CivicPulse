"""Unit tests verifying Week 4 findings SQL queries and chart helpers."""

from __future__ import annotations

from pathlib import Path

from report import generate_charts

SQL_PATH = Path("sql/findings_queries.sql")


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


def test_generate_all_charts_preview_creates_six_pngs(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(generate_charts, "CHARTS_DIR", tmp_path)

    outputs = generate_charts.generate_all_charts_preview()
    assert len(outputs) == 6, f"Expected 6 charts, got {len(outputs)}"

    for out_path in outputs:
        assert out_path.exists(), f"Chart file was not created: {out_path}"
        assert out_path.suffix == ".png"
        assert out_path.stat().st_size > 0