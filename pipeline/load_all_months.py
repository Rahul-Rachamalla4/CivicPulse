"""
CivicPulse - Week 2: Load all 12 monthly AEFS CSV files in any order
with zero duplicates on REQ_NO and one run-log entry per month.
"""

from __future__ import annotations

import argparse
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import duckdb
import pandas as pd

# Default paths matching the repository layout
DEFAULT_RAW_DIR = Path("data/raw")
DEFAULT_DB_PATH = Path("data/clean/civicpulse.duckdb")

# Columns containing PII that must NEVER be stored outside raw files
PII_COLUMNS = {"RESIDENT", "MOBILE"}

# Client-approved monthly file pattern (skips AEFS_requests_targets.csv)
MONTHLY_FILE_PATTERN = re.compile(r"^AEFS_requests_(\d{4}_\d{2})\.csv$")

# Priority ranking for status deduplication (lower number wins)
STATUS_PRIORITY = {
    "COMPLETED": 1,
    "CLOSED": 1,
    "ON HOLD": 2,
    "OPEN": 3,
    "PENDING": 3,
}


def list_monthly_files(raw_dir: Path = DEFAULT_RAW_DIR, reverse: bool = False) -> list[Path]:
    """Return all 12 monthly CSV files sorted chronologically (or reversed)."""
    files = [
        p for p in raw_dir.iterdir()
        if p.is_file() and MONTHLY_FILE_PATTERN.match(p.name)
    ]
    files.sort(key=lambda p: p.name, reverse=reverse)
    return files


def _parse_mixed_timestamps(series: pd.Series) -> pd.Series:
    """Parse mixed date/timestamp formats cleanly to naive pandas datetime."""
    cleaned = series.astype(str).str.strip().replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    return pd.to_datetime(cleaned, format="mixed", dayfirst=True, errors="coerce")


def _normalize_month_df(csv_path: Path) -> tuple[pd.DataFrame, int]:
    """Read one monthly CSV, drop PII, standardize columns, and apply June +5:30 fix."""
    df = pd.read_csv(csv_path, dtype=str)
    rows_read = len(df)

    # Normalize column headers to uppercase stripped
    df.columns = [c.strip().upper() for c in df.columns]

    # Immediately drop PII columns (BRD Annexure A.3)
    cols_to_drop = [c for c in df.columns if c in PII_COLUMNS]
    if cols_to_drop:
        df = df.drop(columns=cols_to_drop)

    # Ensure required key columns exist
    for col in ("REQ_NO", "RAISED_ON", "COMPLETED_ON", "CATEGORY", "SITE", "STATUS", "FLAT", "PRIORITY", "SOURCE"):
        if col not in df.columns:
            df[col] = pd.NA

    # Trim text fields
    df["REQ_NO"] = df["REQ_NO"].astype(str).str.strip()
    df["CATEGORY"] = df["CATEGORY"].astype(str).str.strip().str.upper()
    df["SITE"] = df["SITE"].fillna("Unallocated").astype(str).str.strip()
    df.loc[df["SITE"] == "", "SITE"] = "Unallocated"
    df["STATUS"] = df["STATUS"].astype(str).str.strip().str.upper()

    # Parse timestamps
    df["RAISED_ON"] = _parse_mixed_timestamps(df["RAISED_ON"])
    df["COMPLETED_ON"] = _parse_mixed_timestamps(df["COMPLETED_ON"])

    # Client-confirmed rule: June 2026 export is in UTC -> shift +5h30m to IST
    if "2026_06" in csv_path.name:
        df["RAISED_ON"] = df["RAISED_ON"] + pd.Timedelta(hours=5, minutes=30)
        df["COMPLETED_ON"] = df["COMPLETED_ON"] + pd.Timedelta(hours=5, minutes=30)

    # Extract month tag (e.g., '2025_11') and source filename
    match = MONTHLY_FILE_PATTERN.match(csv_path.name)
    month_tag = match.group(1) if match else csv_path.stem
    df["SOURCE_FILE"] = csv_path.name
    df["SOURCE_MONTH"] = month_tag

    # Lowercase column names for DuckDB consistency
    df.columns = [c.lower() for c in df.columns]
    return df, rows_read


def _deduplicate_requests(df: pd.DataFrame) -> pd.DataFrame:
    """
    Deduplicate by req_no using the client-approved rule:
      - earliest raised_on
      - earliest completed_on (if closed)
      - COMPLETED status takes precedence over OPEN / ON HOLD
    """
    if df.empty:
        return df

    work = df.copy()
    work["_status_rank"] = work["status"].map(STATUS_PRIORITY).fillna(99).astype(int)

    # Sort so the winning row for each field is easy to aggregate
    work = work.sort_values(
        by=["req_no", "_status_rank", "raised_on", "completed_on"],
        ascending=[True, True, True, True],
        na_position="last",
    )

    agg_df = work.groupby("req_no", as_index=False).agg(
        raised_on=("raised_on", "min"),
        completed_on=("completed_on", "min"),
        category=("category", "first"),
        site=("site", "first"),
        status=("status", "first"),
        flat=("flat", "first"),
        priority=("priority", "first"),
        source=("source", "first"),
        source_file=("source_file", "first"),
        source_month=("source_month", "first"),
    )
    return agg_df


def init_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Create the staging/requests table and run log table if they do not exist."""
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS stg_requests (
            req_no        VARCHAR PRIMARY KEY,
            raised_on     TIMESTAMP,
            completed_on  TIMESTAMP,
            category      VARCHAR,
            site          VARCHAR,
            status        VARCHAR,
            flat          VARCHAR,
            priority      VARCHAR,
            source        VARCHAR,
            source_file   VARCHAR,
            source_month  VARCHAR
        );
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS etl_run_log (
            month_tag     VARCHAR PRIMARY KEY,
            file_name     VARCHAR NOT NULL,
            rows_read     INTEGER NOT NULL,
            rows_loaded   INTEGER NOT NULL,
            rows_deduped  INTEGER NOT NULL,
            duration_sec  DOUBLE  NOT NULL,
            loaded_at     TIMESTAMP NOT NULL
        );
        """
    )


def load_one_file(con: duckdb.DuckDBPyConnection, csv_path: Path) -> dict:
    """Load a single monthly CSV into DuckDB idempotently and update etl_run_log."""
    start = time.perf_counter()
    df_norm, rows_read = _normalize_month_df(csv_path)
    match = MONTHLY_FILE_PATTERN.match(csv_path.name)
    month_tag = match.group(1) if match else csv_path.stem

    # Deduplicate inside the file first
    df_dedup = _deduplicate_requests(df_norm)
    rows_deduped_in_file = rows_read - len(df_dedup)

    # Combine with any existing rows that share the same req_no so order never matters
    existing = con.execute("SELECT * FROM stg_requests").df()
    combined = pd.concat([existing, df_dedup], ignore_index=True) if not existing.empty else df_dedup
    merged = _deduplicate_requests(combined)

    # Atomically replace stg_requests with the order-independent deduplicated set
    con.register("_merged_df", merged)
    con.execute("BEGIN TRANSACTION;")
    con.execute("DELETE FROM stg_requests;")
    con.execute(
        """
        INSERT INTO stg_requests (
            req_no, raised_on, completed_on, category, site,
            status, flat, priority, source, source_file, source_month
        )
        SELECT
            req_no, raised_on, completed_on, category, site,
            status, flat, priority, source, source_file, source_month
        FROM _merged_df;
        """
    )
    con.unregister("_merged_df")

    duration = round(time.perf_counter() - start, 3)
    loaded_at = datetime.now(timezone.utc).replace(tzinfo=None)

    # Upsert run log so each month appears EXACTLY ONCE
    con.execute(
        """
        INSERT OR REPLACE INTO etl_run_log (
            month_tag, file_name, rows_read, rows_loaded,
            rows_deduped, duration_sec, loaded_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        [month_tag, csv_path.name, rows_read, len(df_dedup), rows_deduped_in_file, duration, loaded_at],
    )
    con.execute("COMMIT;")

    return {
        "month_tag": month_tag,
        "file_name": csv_path.name,
        "rows_read": rows_read,
        "rows_loaded": len(df_dedup),
        "rows_deduped": rows_deduped_in_file,
        "duration_sec": duration,
    }


def load_all_months(
    raw_dir: Path = DEFAULT_RAW_DIR,
    db_path: Path = DEFAULT_DB_PATH,
    reverse: bool = False,
    files: Iterable[Path] | None = None,
) -> tuple[int, int]:
    """Load all monthly CSV files and return (total_rows_in_table, run_log_count)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    target_files = list(files) if files is not None else list_monthly_files(raw_dir, reverse=reverse)
    if not target_files:
        raise FileNotFoundError(f"No monthly AEFS CSV files found in {raw_dir}")

    con = duckdb.connect(str(db_path))
    try:
        init_tables(con)
        for csv_path in target_files:
            result = load_one_file(con, csv_path)
            print(
                f"[LOADED] {result['file_name']} | "
                f"read={result['rows_read']} | loaded={result['rows_loaded']} | "
                f"deduped={result['rows_deduped']} | {result['duration_sec']}s"
            )

        total_rows = con.execute("SELECT COUNT(*) FROM stg_requests").fetchone()[0]
        log_count = con.execute("SELECT COUNT(*) FROM etl_run_log").fetchone()[0]
        dupes = con.execute(
            "SELECT COUNT(*) FROM (SELECT req_no FROM stg_requests GROUP BY req_no HAVING COUNT(*) > 1)"
        ).fetchone()[0]

        print("-" * 60)
        print(f"Total unique rows in stg_requests : {total_rows}")
        print(f"Months recorded in etl_run_log    : {log_count}")
        print(f"Duplicate req_no count            : {dupes}")
        return total_rows, log_count
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Load all 12 monthly AEFS CSV files into DuckDB.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--reverse", action="store_true", help="Load files in reverse chronological order.")
    args = parser.parse_args()
    load_all_months(raw_dir=args.raw_dir, db_path=args.db_path, reverse=args.reverse)


if __name__ == "__main__":
    main()