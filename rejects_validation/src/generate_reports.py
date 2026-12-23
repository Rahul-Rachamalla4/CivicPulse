
import duckdb
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DB_PATH = ROOT / "output" / "validation.duckdb"
OUTPUT = ROOT / "output"

con = duckdb.connect(str(DB_PATH), read_only=True)

# 1. Generate monthly quality report
monthly_report = con.execute("""
WITH raw_counts AS (
    SELECT source_file, COUNT(*) AS raw_rows
    FROM raw_data
    GROUP BY source_file
),
loaded_counts AS (
    SELECT source_file, COUNT(*) AS loaded_rows
    FROM loaded_data
    GROUP BY source_file
),
reject_counts AS (
    SELECT source_file, COUNT(*) AS rejected_rows
    FROM rejects
    GROUP BY source_file
)
SELECT
    r.source_file,
    r.raw_rows,
    COALESCE(l.loaded_rows, 0) AS loaded_rows,
    COALESCE(x.rejected_rows, 0) AS rejected_rows,
    r.raw_rows - COALESCE(l.loaded_rows, 0)
        - COALESCE(x.rejected_rows, 0) AS difference
FROM raw_counts r
LEFT JOIN loaded_counts l
    ON r.source_file = l.source_file
LEFT JOIN reject_counts x
    ON r.source_file = x.source_file
ORDER BY r.source_file
""").fetchdf()

monthly_report.to_csv(
    OUTPUT / "monthly_quality_report.csv",
    index=False
)

# 2. Generate rejection reason report

reason_report = con.execute("""
SELECT
    TRIM(t.code) AS reason_code,
    COUNT(*) AS rejected_rows
FROM rejects AS r,
UNNEST(STRING_SPLIT(r.reason_code, '|')) AS t(code)
GROUP BY TRIM(t.code)
ORDER BY rejected_rows DESC
""").fetchdf()


reason_report.to_csv(
    OUTPUT / "rejection_reason_report.csv",
    index=False
)

# 3. Generate processing run log
run_log = con.execute("""
SELECT
    source_file,
    rows_read,
    rows_loaded,
    rows_rejected,
    reconciliation,
    processing_seconds,
    processed_at
FROM run_log
ORDER BY processed_at
""").fetchdf()

run_log.to_csv(
    OUTPUT / "processing_run_log.csv",
    index=False
)

# 4. Display report summaries
print("\nMONTHLY QUALITY REPORT")
print(monthly_report.to_string(index=False))

print("\nREJECTION REASON REPORT")
print(reason_report.to_string(index=False))

print("\nPROCESSING RUN LOG")
print(run_log.to_string(index=False))

print("\nReports saved successfully!")

con.close()
