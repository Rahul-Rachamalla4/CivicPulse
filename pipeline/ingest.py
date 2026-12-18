"""Load ONE monthly file into DuckDB. Safe to re-run: a month already loaded is skipped.

Usage: python -m pipeline.ingest data/raw/<file>.csv|.parquet
Skeleton - column handling is finished in Week 2 once the client's BRD data
dictionary is known. Nothing here guesses column names.
"""
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import duckdb
import pandas as pd

from pipeline.validate import validate_aefs

DB_PATH = "data/clean/civicpulse.duckdb"


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def connect(db_path: str = DB_PATH) -> duckdb.DuckDBPyConnection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(db_path)
    # Create legacy run_log table for backward compatibility with ingest()
    con.execute("""
        CREATE TABLE IF NOT EXISTS run_log_legacy (
            file_name VARCHAR, file_hash VARCHAR, rows_read BIGINT,
            rows_loaded BIGINT, rows_quarantined BIGINT,
            status VARCHAR, run_at TIMESTAMP)""")
    return con


def ingest_aefs(path: str, db_path: str = DB_PATH) -> str:
    """Load AEFS monthly CSV into DuckDB with validation.
    
    Args:
        path: Path to AEFS CSV file
        db_path: Path to DuckDB database
        
    Returns:
        "loaded" or "skipped"
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    
    # Read CSV with pandas
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    rows_read = len(df)
    
    # Validate and split
    loaded, set_aside = validate_aefs(df)
    rows_loaded = len(loaded)
    rows_set_aside = len(set_aside)
    
    # Reconciliation check
    if rows_read != rows_loaded + rows_set_aside:
        raise ValueError(
            f"Reconciliation failed: rows_read={rows_read}, "
            f"rows_loaded={rows_loaded}, rows_set_aside={rows_set_aside}"
        )
    
    # Connect and create tables
    con = connect(db_path)
    
    con.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            req_no VARCHAR,
            raised_ts TIMESTAMP,
            completed_ts TIMESTAMP,
            category VARCHAR,
            site VARCHAR,
            status VARCHAR,
            source VARCHAR,
            resident VARCHAR,
            mobile VARCHAR,
            flat VARCHAR,
            priority VARCHAR,
            source_file VARCHAR
        )
    """)
    
    con.execute("""
        CREATE TABLE IF NOT EXISTS requests_set_aside (
            REQ_NO VARCHAR,
            RAISED_ON VARCHAR,
            COMPLETED_ON VARCHAR,
            CATEGORY VARCHAR,
            SITE VARCHAR,
            STATUS VARCHAR,
            SOURCE VARCHAR,
            RESIDENT VARCHAR,
            MOBILE VARCHAR,
            FLAT VARCHAR,
            PRIORITY VARCHAR,
            reject_reason VARCHAR,
            source_file VARCHAR
        )
    """)
    
    con.execute("""
        CREATE TABLE IF NOT EXISTS run_log (
            run_id INTEGER PRIMARY KEY,
            run_at TIMESTAMP,
            source_file VARCHAR,
            rows_read BIGINT,
            rows_loaded BIGINT,
            rows_set_aside BIGINT,
            status VARCHAR
        )
    """)
    
    # Load in one transaction
    try:
        con.begin()
        
        # Delete existing rows for this source file (idempotent)
        con.execute("DELETE FROM requests WHERE source_file = ?", [p.name])
        con.execute("DELETE FROM requests_set_aside WHERE source_file = ?", [p.name])
        
        # Insert loaded rows
        loaded["source_file"] = p.name
        con.execute("INSERT INTO requests SELECT * FROM loaded")
        
        # Insert set-aside rows
        set_aside["source_file"] = p.name
        con.execute("INSERT INTO requests_set_aside SELECT * FROM set_aside")
        
        # Insert run_log entry
        run_id = con.execute("SELECT COALESCE(MAX(run_id), 0) + 1 FROM run_log").fetchone()[0]
        con.execute(
            "INSERT INTO run_log VALUES (?, ?, ?, ?, ?, ?, ?)",
            [run_id, datetime.now(timezone.utc), p.name, rows_read, rows_loaded, rows_set_aside, "loaded"]
        )
        
        con.commit()
        
        # Print summary
        print(f"\n=== AEFS Ingest Complete ===")
        print(f"File: {p.name}")
        print(f"Rows read: {rows_read}")
        print(f"Rows loaded: {rows_loaded}")
        print(f"Rows set aside: {rows_set_aside}")
        print(f"Reconciles: {rows_read == rows_loaded + rows_set_aside}")
        
        # Print run_log entry
        print("\n--- Run Log Entry ---")
        log_entry = con.execute(
            "SELECT * FROM run_log WHERE run_id = ?", [run_id]
        ).fetchdf()
        print(log_entry.to_string(index=False))
        
        # Print set-aside breakdown
        if rows_set_aside > 0:
            print("\n--- Set-Aside Breakdown ---")
            breakdown = con.execute("""
                SELECT reject_reason, COUNT(*) as count
                FROM requests_set_aside
                WHERE source_file = ?
                GROUP BY reject_reason
                ORDER BY count DESC
            """, [p.name]).fetchdf()
            print(breakdown.to_string(index=False))
        
        return "loaded"
        
    except Exception as e:
        con.rollback()
        raise e


def ingest(path: str, db_path: str = DB_PATH) -> str:
    p = Path(path)
    con = connect(db_path)
    h = file_hash(p)
    
    # Ensure legacy run_log table exists
    con.execute("""
        CREATE TABLE IF NOT EXISTS run_log (
            file_name VARCHAR, file_hash VARCHAR, rows_read BIGINT,
            rows_loaded BIGINT, rows_quarantined BIGINT,
            status VARCHAR, run_at TIMESTAMP)""")
    
    if con.execute("SELECT count(*) FROM run_log WHERE file_hash=? AND status='loaded'", [h]).fetchone()[0]:
        print(f"SKIP {p.name}: already loaded (no change made)")
        return "skipped"

    reader = "read_parquet" if p.suffix == ".parquet" else "read_csv_auto"
    rows_read = con.execute(f"SELECT count(*) FROM {reader}(?)", [str(p)]).fetchone()[0]
    con.execute(f"""CREATE TABLE IF NOT EXISTS raw_requests AS
        SELECT *, ''::VARCHAR AS _source_file, ''::VARCHAR AS _file_hash
        FROM {reader}('{p}') LIMIT 0""")
    con.execute(f"""INSERT INTO raw_requests
        SELECT *, ?, ? FROM {reader}(?)""", [p.name, h, str(p)])
    # TODO Week 2: call validate; rows_loaded = passed, rows_quarantined = failed
    con.execute("INSERT INTO run_log VALUES (?,?,?,?,?,?,?)",
                [p.name, h, rows_read, rows_read, 0, "loaded", datetime.now(timezone.utc)])
    print(f"LOADED {p.name}: {rows_read} rows")
    return "loaded"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m pipeline.ingest <file>")
        sys.exit(1)
    ingest(sys.argv[1])
