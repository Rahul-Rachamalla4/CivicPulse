
import pandas as pd
import duckdb
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_FOLDER = ROOT / "data" / "raw"
OUTPUT = ROOT / "output"
DB_PATH = OUTPUT / "validation.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

results = []

files = sorted([
    path for path in DATA_FOLDER.glob("*.csv")
    if re.fullmatch(
        r"AEFS_requests_\d{4}_\d{2}\.csv",
        path.name
    )
])

assert len(files) == 12, "Expected 12 monthly files"

for path in files:

    df = pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        skip_blank_lines=False
    )

    csv_count = len(df)

    counts = []

    for table in [
        "raw_data",
        "loaded_data",
        "rejects"
    ]:

        count = con.execute(
            f"SELECT COUNT(*) FROM {table} "
            "WHERE source_file = ?",
            [path.name]
        ).fetchone()[0]

        counts.append(count)

    raw_count, loaded_count, reject_count = counts

    if csv_count == raw_count == loaded_count + reject_count:
        status = "PASS"
    else:
        status = "FAIL"

    results.append({
        "source_file": path.name,
        "csv_rows": csv_count,
        "raw_rows": raw_count,
        "loaded_rows": loaded_count,
        "rejected_rows": reject_count,
        "status": status
    })

report = pd.DataFrame(results)

print("\nFINAL VERIFICATION REPORT\n")
print(report.to_string(index=False))

print("\nTOTAL CSV ROWS:", report["csv_rows"].sum())
print("TOTAL RAW ROWS:", report["raw_rows"].sum())
print("TOTAL LOADED ROWS:", report["loaded_rows"].sum())
print("TOTAL REJECTED ROWS:", report["rejected_rows"].sum())

report.to_csv(
    OUTPUT / "final_verification_report.csv",
    index=False
)

if (report["status"] == "PASS").all():
    print("\nSUCCESS: All 12 files reconcile!")
else:
    print("\nFAIL: Some files do not reconcile.")

con.close()
