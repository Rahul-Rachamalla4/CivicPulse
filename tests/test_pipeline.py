"""
tests/test_pipeline.py
======================
Unit tests for the pipeline and metrics layer.

Week 1: only stub-level tests (validate returns 0, Python version).
Week 2: column-level ingest and validation tests added once BRD arrives.
Week 3: metric function tests added when metrics/metrics.py is implemented.

All tests use synthetic data only — never real client files.
"""
from pathlib import Path
import pandas as pd
import duckdb

from pipeline.validate import validate, validate_aefs, parse_aefs_timestamps
from pipeline.ingest import ingest_aefs


def test_validate_returns_zero():
    """validate() must return 0 (success) until real rules are wired in Week 2."""
    assert validate() == 0


def test_timestamp_format_dd_mm_yyyy_hm(tmp_path):
    """Test parsing format: 08-11-2025 20:24"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,08-11-2025 20:24,09-11-2025 10:00,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    parsed = parse_aefs_timestamps(df)
    assert not parsed["_bad_raised_on"].any()
    assert not parsed["_bad_completed_on"].any()
    assert parsed["raised_ts"].iloc[0] == pd.Timestamp("2025-11-08 20:24:00")
    assert parsed["completed_ts"].iloc[0] == pd.Timestamp("2025-11-09 10:00:00")


def test_timestamp_format_dd_mm_yy_12h(tmp_path):
    """Test parsing format: 14/11/25 06:22 AM"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE002,14/11/25 06:22 AM,15/11/25 02:30 PM,Test,Site2,CLOSED,App,R2,5678,F2,P2\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    parsed = parse_aefs_timestamps(df)
    assert not parsed["_bad_raised_on"].any()
    assert not parsed["_bad_completed_on"].any()
    assert parsed["raised_ts"].iloc[0] == pd.Timestamp("2025-11-14 06:22:00")
    assert parsed["completed_ts"].iloc[0] == pd.Timestamp("2025-11-15 14:30:00")


def test_timestamp_format_iso(tmp_path):
    """Test parsing format: 2025-11-08T20:24:00"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE003,2025-11-08T20:24:00,2025-11-09T10:00:00,Test,Site3,OPEN,Call,R3,9012,F3,P3\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    parsed = parse_aefs_timestamps(df)
    assert not parsed["_bad_raised_on"].any()
    assert not parsed["_bad_completed_on"].any()
    assert parsed["raised_ts"].iloc[0] == pd.Timestamp("2025-11-08 20:24:00")
    assert parsed["completed_ts"].iloc[0] == pd.Timestamp("2025-11-09 10:00:00")


def test_reject_missing_req_no(tmp_path):
    """Test missing_req_no rejection"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        ",08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE001,08-11-2025 21:00,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    loaded, set_aside = validate_aefs(df)
    assert len(loaded) == 1
    assert len(set_aside) == 1
    assert set_aside["reject_reason"].iloc[0] == "missing_req_no"


def test_reject_bad_raised_on(tmp_path):
    """Test bad_raised_on rejection"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,INVALID_DATE,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE002,08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    loaded, set_aside = validate_aefs(df)
    assert len(loaded) == 1
    assert len(set_aside) == 1
    assert set_aside["reject_reason"].iloc[0] == "bad_raised_on"


def test_reject_bad_completed_on(tmp_path):
    """Test bad_completed_on rejection (non-blank but unparseable)"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,08-11-2025 20:24,INVALID_DATE,Test,Site1,CLOSED,Web,R1,1234,F1,P1\n"
        "AE002,08-11-2025 20:24,09-11-2025 10:00,Test,Site1,CLOSED,Web,R1,1234,F1,P1\n"
        "AE003,08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    loaded, set_aside = validate_aefs(df)
    assert len(loaded) == 2  # AE002 and AE003 (blank completed_on is valid)
    assert len(set_aside) == 1
    assert set_aside["reject_reason"].iloc[0] == "bad_completed_on"


def test_reject_completed_before_raised(tmp_path):
    """Test completed_before_raised rejection"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,09-11-2025 20:24,08-11-2025 10:00,Test,Site1,CLOSED,Web,R1,1234,F1,P1\n"
        "AE002,08-11-2025 20:24,09-11-2025 10:00,Test,Site1,CLOSED,Web,R1,1234,F1,P1\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    loaded, set_aside = validate_aefs(df)
    assert len(loaded) == 1
    assert len(set_aside) == 1
    assert set_aside["reject_reason"].iloc[0] == "completed_before_raised"


def test_reject_duplicate_req_no(tmp_path):
    """Test duplicate_req_no rejection (keeps first occurrence)"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE001,08-11-2025 21:00,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE001,08-11-2025 22:00,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE002,08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    loaded, set_aside = validate_aefs(df)
    assert len(loaded) == 2  # AE001 (first) and AE002
    assert len(set_aside) == 2  # AE001 duplicates
    assert all(set_aside["reject_reason"] == "duplicate_req_no")


def test_reconciliation(tmp_path):
    """Test rows_read == rows_loaded + rows_set_aside"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        ",08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE002,INVALID_DATE,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE003,08-11-2025 20:24,07-11-2025 10:00,Test,Site1,CLOSED,Web,R1,1234,F1,P1\n"
        "AE004,08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE004,08-11-2025 21:00,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
    )
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    loaded, set_aside = validate_aefs(df)
    assert len(df) == len(loaded) + len(set_aside)


def test_ingest_idempotency(tmp_path):
    """Test running ingest twice leaves no duplicate req_no and adds 2 run_log rows"""
    csv = tmp_path / "test.csv"
    csv.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,08-11-2025 20:24,,Test,Site1,OPEN,Web,R1,1234,F1,P1\n"
        "AE002,08-11-2025 21:00,,Test,Site2,CLOSED,App,R2,5678,F2,P2\n"
    )
    db = tmp_path / "test.duckdb"
    
    # First run
    ingest_aefs(str(csv), str(db))
    con = duckdb.connect(str(db))
    
    req_count_1 = con.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    unique_req_1 = con.execute("SELECT COUNT(DISTINCT req_no) FROM requests").fetchone()[0]
    log_count_1 = con.execute("SELECT COUNT(*) FROM run_log").fetchone()[0]
    
    assert req_count_1 == 2
    assert unique_req_1 == 2
    assert log_count_1 == 1
    
    # Second run
    ingest_aefs(str(csv), str(db))
    
    req_count_2 = con.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    unique_req_2 = con.execute("SELECT COUNT(DISTINCT req_no) FROM requests").fetchone()[0]
    log_count_2 = con.execute("SELECT COUNT(*) FROM run_log").fetchone()[0]
    
    assert req_count_2 == 2  # Still 2, not 4
    assert unique_req_2 == 2  # All unique
    assert log_count_2 == 2  # 2 run_log entries
    
    con.close()
