
import pandas as pd
import duckdb
import json
import re
import time
from pathlib import Path
from datetime import datetime

# Folder locations
ROOT = Path(__file__).resolve().parent.parent
DATA_FOLDER = ROOT / "data" / "raw"
OUTPUT_FOLDER = ROOT / "output"

OUTPUT_FOLDER.mkdir(exist_ok=True)

# Separate database from the earlier manual test
DB_PATH = OUTPUT_FOLDER / "validation.duckdb"

REQUIRED_COLUMNS = [
    "REQ_NO", "RAISED_ON", "COMPLETED_ON",
    "CATEGORY", "SITE", "STATUS", "SOURCE",
    "RESIDENT", "MOBILE", "FLAT", "PRIORITY"
]

# Supported date formats
DATE_FORMATS = [
    "%d-%m-%Y %H:%M",
    "%d/%m/%y %I:%M %p",
    "%Y-%m-%dT%H:%M:%S"
]


# Function to understand dates
def parse_date(value):

    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue

    return None


# Function to validate each row
def validate_row(row):

    reasons = []

    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in row
    ]

    if missing:
        reasons.append("MISSING_REQUIRED_COLUMN")

    if "REQ_NO" in row and not row["REQ_NO"].strip():
        reasons.append("MISSING_REQ_NO")

    raised = None
    completed = None

    if "RAISED_ON" in row:
        if not row["RAISED_ON"].strip():
            reasons.append("MISSING_RAISED_ON")
        else:
            raised = parse_date(row["RAISED_ON"])

            if raised is None:
                reasons.append("INVALID_RAISED_ON")

    if row.get("COMPLETED_ON", "").strip():

        completed = parse_date(row["COMPLETED_ON"])

        if completed is None:
            reasons.append("INVALID_COMPLETED_ON")

    if raised is not None and completed is not None:

        if completed < raised:
            reasons.append("COMPLETED_BEFORE_RAISED")

    return reasons


# Create database tables
def create_tables(con):

    con.execute("""
        CREATE TABLE IF NOT EXISTS raw_data (
            source_file VARCHAR,
            row_number BIGINT,
            req_no VARCHAR,
            raw_row JSON,
            PRIMARY KEY (source_file, row_number)
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS loaded_data (
            source_file VARCHAR,
            row_number BIGINT,
            req_no VARCHAR,
            raw_row JSON,
            PRIMARY KEY (source_file, row_number)
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS rejects (
            source_file VARCHAR,
            row_number BIGINT,
            req_no VARCHAR,
            reason_code VARCHAR NOT NULL,
            raw_row JSON NOT NULL,
            rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (source_file, row_number)
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS run_log (
            source_file VARCHAR,
            rows_read BIGINT,
            rows_loaded BIGINT,
            rows_rejected BIGINT,
            reconciliation VARCHAR,
            processing_seconds DOUBLE,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


# Process one monthly file
def process_file(con, path):

    start = time.time()

    df = pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        skip_blank_lines=False
    )

    source_file = path.name

    raw_rows = []
    loaded_rows = []
    rejected_rows = []

    for index, row in enumerate(
        df.to_dict("records"), start=1
    ):

        original = json.dumps(
            row, ensure_ascii=False
        )

        req_no = row.get("REQ_NO", "")

        raw_rows.append((
            source_file,
            index,
            req_no,
            original
        ))

        reasons = validate_row(row)

        if reasons:

            rejected_rows.append((
                source_file,
                index,
                req_no,
                "|".join(reasons),
                original
            ))

        else:

            loaded_rows.append((
                source_file,
                index,
                req_no,
                original
            ))

    total = len(raw_rows)
    loaded = len(loaded_rows)
    rejected = len(rejected_rows)

    assert total == loaded + rejected

    con.execute("BEGIN TRANSACTION")

    try:

        # Replace the previous processing result
        # for this file to prevent duplicate loads.
        for table in [
            "raw_data", "loaded_data", "rejects"
        ]:
            con.execute(
                f"DELETE FROM {table} WHERE source_file = ?",
                [source_file]
            )

        if raw_rows:
            con.executemany("""
                INSERT INTO raw_data
                VALUES (?, ?, ?, ?)
            """, raw_rows)

        if loaded_rows:
            con.executemany("""
                INSERT INTO loaded_data
                VALUES (?, ?, ?, ?)
            """, loaded_rows)

        if rejected_rows:
            con.executemany("""
                INSERT INTO rejects
                (source_file, row_number, req_no,
                 reason_code, raw_row)
                VALUES (?, ?, ?, ?, ?)
            """, rejected_rows)

        # Verify actual stored database counts
        counts = []

        for table in [
            "raw_data", "loaded_data", "rejects"
        ]:
            count = con.execute(
                f"SELECT COUNT(*) FROM {table} "
                "WHERE source_file = ?",
                [source_file]
            ).fetchone()[0]

            counts.append(count)

        assert counts == [total, loaded, rejected]
        assert counts[0] == counts[1] + counts[2]

        elapsed = time.time() - start

        con.execute("""
            INSERT INTO run_log
            (source_file, rows_read, rows_loaded,
             rows_rejected, reconciliation,
             processing_seconds)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            source_file,
            total,
            loaded,
            rejected,
            "PASS",
            elapsed
        ])

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    print("\nFile:", source_file)
    print("Rows read:", total)
    print("Rows loaded:", loaded)
    print("Rows rejected:", rejected)
    print("Reconciliation: PASS")


# Main program
def main():

    con = duckdb.connect(str(DB_PATH))

    create_tables(con)

    files = sorted([
        path for path in DATA_FOLDER.glob("*.csv")
        if re.fullmatch(
            r"AEFS_requests_\d{4}_\d{2}\.csv",
            path.name
        )
    ])

    if len(files) != 12:
        con.close()
        raise ValueError(
            f"Expected 12 monthly files, found {len(files)}"
        )

    for path in files:
        process_file(con, path)

    print("\n" + "=" * 40)
    print("FINAL SUMMARY")
    print("=" * 40)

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

    assert raw == loaded + rejected

    print("Final reconciliation: PASS")

    print("\nRejection reasons:")

    print(con.execute("""
        SELECT reason_code, COUNT(*) AS total
        FROM rejects
        GROUP BY reason_code
        ORDER BY total DESC
    """).fetchdf().to_string(index=False))

    con.close()


if __name__ == "__main__":
    main()
