
import duckdb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "output" / "validation.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

print("\n========== FINAL DATA VERIFICATION ==========\n")

# 1. Get total row counts
raw = con.execute(
    "SELECT COUNT(*) FROM raw_data"
).fetchone()[0]

loaded = con.execute(
    "SELECT COUNT(*) FROM loaded_data"
).fetchone()[0]

rejected = con.execute(
    "SELECT COUNT(*) FROM rejects"
).fetchone()[0]

print("Total raw rows:", raw)
print("Total loaded rows:", loaded)
print("Total rejected rows:", rejected)

# 2. Check overall reconciliation
print("\nOverall reconciliation:")

if raw == loaded + rejected:
    print("PASS: All rows are accounted for.")
else:
    print("FAIL: Row counts do not match.")

# 3. Check each monthly file individually
print("\n========== FILE-WISE VERIFICATION ==========\n")

query = """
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
    CASE
        WHEN r.raw_rows =
             COALESCE(l.loaded_rows, 0)
             + COALESCE(x.rejected_rows, 0)
        THEN 'PASS'
        ELSE 'FAIL'
    END AS result
FROM raw_counts r
LEFT JOIN loaded_counts l
    ON r.source_file = l.source_file
LEFT JOIN reject_counts x
    ON r.source_file = x.source_file
ORDER BY r.source_file
"""

report = con.execute(query).fetchdf()
print(report.to_string(index=False))

# 4. Check missing reason codes
missing_reasons = con.execute("""
    SELECT COUNT(*)
    FROM rejects
    WHERE reason_code IS NULL
       OR TRIM(reason_code) = ''
""").fetchone()[0]

# 5. Check missing source filenames
missing_sources = con.execute("""
    SELECT COUNT(*)
    FROM rejects
    WHERE source_file IS NULL
       OR TRIM(source_file) = ''
""").fetchone()[0]

# 6. Check whether any row appears in both
# loaded_data and rejects
overlap = con.execute("""
    SELECT COUNT(*)
    FROM loaded_data l
    INNER JOIN rejects r
      ON l.source_file = r.source_file
     AND l.row_number = r.row_number
""").fetchone()[0]

# 7. Check all file-wise results
failed_files = (
    (report["result"] != "PASS").sum()
)

print("\n========== QUALITY CHECKS ==========")

print("Missing reason codes:", missing_reasons)
print("Missing source filenames:", missing_sources)
print("Rows in both loaded and rejects:", overlap)
print("Files failing reconciliation:", failed_files)

if (
    raw == loaded + rejected
    and missing_reasons == 0
    and missing_sources == 0
    and overlap == 0
    and failed_files == 0
):
    print("\nSUCCESS: ALL RECONCILIATION CHECKS PASSED!")
else:
    print("\nWARNING: SOME CHECKS FAILED. INVESTIGATION REQUIRED.")

con.close()
