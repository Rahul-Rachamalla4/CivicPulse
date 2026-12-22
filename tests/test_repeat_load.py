"""
tests/test_repeat_load.py
==========================
Test that loading the same month twice leaves row counts unchanged.

This test verifies idempotency: running the ingest command multiple times
with the same file should not create duplicate rows.

Run with: python -m pytest tests/test_repeat_load.py -v
"""
import duckdb
from pathlib import Path
import pandas as pd

from pipeline.ingest import ingest_aefs


def test_repeat_load_idempotency(tmp_path):
    """
    Test that loading the same month twice leaves row counts unchanged.
    
    This test:
    1. Creates a synthetic AEFS CSV file
    2. Loads it once and records row counts
    3. Loads it again and records row counts
    4. Asserts that row counts are identical
    """
    # Create a synthetic AEFS monthly file
    csv_file = tmp_path / "AEFS_requests_2025_11.csv"
    csv_file.write_text(
        "REQ_NO,RAISED_ON,COMPLETED_ON,CATEGORY,SITE,STATUS,SOURCE,RESIDENT,MOBILE,FLAT,PRIORITY\n"
        "AE001,08-11-2025 20:24,09-11-2025 10:00,Plumbing,Tower A,CLOSED,Web,John Doe,1234567890,A-101,P1\n"
        "AE002,09-11-2025 15:30,,Electrical,Tower B,OPEN,App,Jane Smith,0987654321,B-202,P2\n"
        "AE003,10-11-2025 08:15,11-11-2025 14:20,Maintenance,Tower C,CLOSED,Call,Bob Johnson,1112223333,C-303,P3\n"
        "AE004,11-11-2025 12:00,,Cleaning,Tower A,OPEN,Web,Alice Brown,4445556666,A-404,P1\n"
        "AE005,12-11-2025 09:45,13-11-2025 16:30,Security,Tower B,CLOSED,App,Charlie Davis,7778889999,B-505,P2\n"
    )
    
    db_file = tmp_path / "test.duckdb"
    
    # === FIRST LOAD ===
    print("\n=== FIRST LOAD ===")
    result1 = ingest_aefs(str(csv_file), str(db_file))
    
    con = duckdb.connect(str(db_file))
    
    # Record counts after first load
    requests_count_1 = con.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    set_aside_count_1 = con.execute("SELECT COUNT(*) FROM requests_set_aside").fetchone()[0]
    run_log_count_1 = con.execute("SELECT COUNT(*) FROM run_log").fetchone()[0]
    
    print(f"First load - requests: {requests_count_1}")
    print(f"First load - set_aside: {set_aside_count_1}")
    print(f"First load - run_log entries: {run_log_count_1}")
    
    # === SECOND LOAD (REPEAT) ===
    print("\n=== SECOND LOAD (REPEAT) ===")
    result2 = ingest_aefs(str(csv_file), str(db_file))
    
    # Record counts after second load
    requests_count_2 = con.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
    set_aside_count_2 = con.execute("SELECT COUNT(*) FROM requests_set_aside").fetchone()[0]
    run_log_count_2 = con.execute("SELECT COUNT(*) FROM run_log").fetchone()[0]
    
    print(f"Second load - requests: {requests_count_2}")
    print(f"Second load - set_aside: {set_aside_count_2}")
    print(f"Second load - run_log entries: {run_log_count_2}")
    
    # === COMPARISON ===
    print("\n=== COMPARISON ===")
    print(f"Requests count unchanged: {requests_count_1} == {requests_count_2}")
    print(f"Set-aside count unchanged: {set_aside_count_1} == {set_aside_count_2}")
    print(f"Run log incremented: {run_log_count_1} -> {run_log_count_2}")
    
    # === ASSERTIONS ===
    # Row counts in requests table should be identical (idempotent)
    assert requests_count_1 == requests_count_2, \
        f"Requests count changed: {requests_count_1} != {requests_count_2}"
    
    # Row counts in set_aside table should be identical (idempotent)
    assert set_aside_count_1 == set_aside_count_2, \
        f"Set-aside count changed: {set_aside_count_1} != {set_aside_count_2}"
    
    # Run log should have one additional entry (tracks each load)
    assert run_log_count_2 == run_log_count_1 + 1, \
        f"Run log should increment by 1: {run_log_count_1} + 1 != {run_log_count_2}"
    
    # Verify no duplicate req_no in requests table
    unique_req_no = con.execute("SELECT COUNT(DISTINCT req_no) FROM requests").fetchone()[0]
    assert requests_count_2 == unique_req_no, \
        f"Duplicate req_no found: {requests_count_2} rows but only {unique_req_no} unique"
    
    con.close()
    
    print("\n✅ All assertions passed!")
    print("✅ Loading the same month twice leaves row counts unchanged")
    print("✅ Idempotency verified")


if __name__ == "__main__":
    import sys
    import tempfile
    
    print("=" * 60)
    print("REPEAT LOAD IDEMPOTENCY TEST")
    print("=" * 60)
    
    # Create a temporary directory for the test
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        
        try:
            test_repeat_load_idempotency(tmp_path)
            print("\n" + "=" * 60)
            print("🎉 TEST PASSED 🎉")
            print("=" * 60)
            sys.exit(0)
        except AssertionError as e:
            print("\n" + "=" * 60)
            print("❌ TEST FAILED ❌")
            print(f"Error: {e}")
            print("=" * 60)
            sys.exit(1)
        except Exception as e:
            print("\n" + "=" * 60)
            print("❌ TEST ERROR ❌")
            print(f"Error: {e}")
            print("=" * 60)
            sys.exit(1)
