"""Tests for order-independent, duplicate-free 12-month loading."""

from pathlib import Path

import duckdb

from pipeline.load_all_months import load_all_months


def _write_csv(path: Path, rows: str) -> None:
    header = "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,FLAT,PRIORITY,SOURCE,RESIDENT,MOBILE\n"
    path.write_text(header + rows, encoding="utf-8")


def test_forward_and_reverse_order_match(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()

    # Create two synthetic monthly files with a cross-month duplicate REQ_NO
    _write_csv(
        raw_dir / "AEFS_requests_2025_11.csv",
        "AE001,2025-11-01 09:00:00,,PLUMBING,Palm Court,OPEN,A-101,P2,APP,Alice,9999999999\n"
        "AE002,2025-11-02 10:00:00,2025-11-02 12:00:00,LIFT,Aravali Heights,COMPLETED,B-202,P1,PHONE,Bob,8888888888\n",
    )
    _write_csv(
        raw_dir / "AEFS_requests_2026_06.csv",
        "AE001,2025-11-01 09:05:00,2025-11-01 11:00:00,PLUMBING,Palm Court,COMPLETED,A-101,P2,PHONE,Alice,9999999999\n"
        "AE003,2026-06-10 04:30:00,2026-06-10 06:00:00,ELECTRICAL,Palm Court,COMPLETED,C-303,P2,APP,Cara,7777777777\n",
    )

    fwd_db = tmp_path / "fwd.duckdb"
    rev_db = tmp_path / "rev.duckdb"

    fwd_rows, fwd_logs = load_all_months(raw_dir=raw_dir, db_path=fwd_db, reverse=False)
    rev_rows, rev_logs = load_all_months(raw_dir=raw_dir, db_path=rev_db, reverse=True)

    assert fwd_rows == rev_rows == 3
    assert fwd_logs == rev_logs == 2

    # Confirm zero duplicates and PII stripped
    con = duckdb.connect(str(fwd_db))
    dupes = con.execute(
        "SELECT COUNT(*) FROM (SELECT req_no FROM stg_requests GROUP BY req_no HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    cols = {r[1] for r in con.execute("PRAGMA table_info('stg_requests')").fetchall()}
    con.close()

    assert dupes == 0
    assert "resident" not in cols
    assert "mobile" not in cols