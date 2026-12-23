
import sys
import csv
import json
import duckdb
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from validate_data import (
    create_tables,
    process_file,
    REQUIRED_COLUMNS
)


def test_pipeline():

    with TemporaryDirectory() as folder:

        path = Path(folder) / "known_bad.csv"

        row = {
            col: "" for col in REQUIRED_COLUMNS
        }

        row["REQ_NO"] = "TEST-001"
        row["RAISED_ON"] = ""
        row["STATUS"] = "OPEN"

        # Create a temporary CSV with an invalid row
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=REQUIRED_COLUMNS
            )
            writer.writeheader()
            writer.writerow(row)

        # Use a temporary database
        con = duckdb.connect(":memory:")

        create_tables(con)

        # Run the actual loading function
        process_file(con, path)

        # Query the rejected record
        result = con.execute("""
            SELECT source_file, reason_code, raw_row
            FROM rejects
            WHERE req_no = 'TEST-001'
        """).fetchone()

        assert result is not None
        assert result[0] == "known_bad.csv"
        assert "MISSING_RAISED_ON" in result[1].split("|")
        assert json.loads(result[2]) == row

        # Verify row counts
        assert con.execute(
            "SELECT COUNT(*) FROM raw_data"
        ).fetchone()[0] == 1

        assert con.execute(
            "SELECT COUNT(*) FROM loaded_data"
        ).fetchone()[0] == 0

        assert con.execute(
            "SELECT COUNT(*) FROM rejects"
        ).fetchone()[0] == 1

        # Run again to check duplicate prevention
        process_file(con, path)

        assert con.execute(
            "SELECT COUNT(*) FROM rejects"
        ).fetchone()[0] == 1

        assert con.execute(
            "SELECT COUNT(*) FROM raw_data"
        ).fetchone()[0] == 1

        con.close()

        print("ALL PIPELINE TESTS PASSED!")


if __name__ == "__main__":
    test_pipeline()
