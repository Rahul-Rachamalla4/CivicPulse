"""Load ONE monthly file into DuckDB. Safe to re-run: a month already loaded is skipped.

Usage: python -m pipeline.ingest data/raw/<file>.csv|.parquet
Skeleton - column handling is finished in Week 2 once the client's BRD data
dictionary is known. Nothing here guesses column names.
"""
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb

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
    con.execute("""
        CREATE TABLE IF NOT EXISTS run_log (
            file_name VARCHAR, file_hash VARCHAR, rows_read BIGINT,
            rows_loaded BIGINT, rows_quarantined BIGINT,
            status VARCHAR, run_at TIMESTAMP)""")
    return con


def ingest(path: str, db_path: str = DB_PATH) -> str:
    p = Path(path)
    con = connect(db_path)
    h = file_hash(p)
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
