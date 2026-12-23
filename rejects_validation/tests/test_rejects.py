
import sys
import json
import duckdb
from pathlib import Path

# Locate the src folder
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from validate_data import validate_row

# Create a separate test database
db_path = ROOT / "output" / "rejects_test.duckdb"
con = duckdb.connect(str(db_path))

# Create test rejects table
con.execute("""
CREATE TABLE IF NOT EXISTS rejects (
    source_file VARCHAR,
    row_number BIGINT,
    req_no VARCHAR,
    reason_code VARCHAR,
    raw_row JSON,
    rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# Create a deliberately invalid record
test_row = {
    "REQ_NO": "TEST_REJECT_001",
    "RAISED_ON": "",
    "COMPLETED_ON": "",
    "CATEGORY": "PLUMBING",
    "SITE": "SITE A",
    "STATUS": "OPEN",
    "SOURCE": "EMAIL",
    "RESIDENT": "Test Resident",
    "MOBILE": "0000000000",
    "FLAT": "A-101",
    "PRIORITY": "P2"
}

# Validate the record
reasons = validate_row(test_row)

print("Validation results:", reasons)

# Check that the expected error was identified
assert "MISSING_RAISED_ON" in reasons

# Preserve original record and source information
source_file = "manual_test.csv"
row_number = 1

# Avoid duplicate test records on repeated runs
con.execute("""
DELETE FROM rejects
WHERE source_file = ? AND row_number = ?
""", [source_file, row_number])

# Insert the rejected record
for reason in reasons:
    con.execute("""
        INSERT INTO rejects
        (source_file, row_number, req_no,
         reason_code, raw_row)
        VALUES (?, ?, ?, ?, CAST(? AS JSON))
    """, [
        source_file,
        row_number,
        test_row["REQ_NO"],
        reason,
        json.dumps(test_row)
    ])

# Query the rejected record
result = con.execute("""
SELECT source_file, row_number, req_no,
       reason_code, raw_row
FROM rejects
WHERE req_no = 'TEST_REJECT_001'
""").fetchall()

print("\nRejected record found:")
for record in result:
    print(record)

# Verify the result
assert len(result) == len(reasons)
assert any(
    record[3] == "MISSING_RAISED_ON"
    for record in result
)

print("\nSUCCESS: Invalid record sent to rejects!")
print("SUCCESS: Reason code recorded!")
print("SUCCESS: Source filename recorded!")

con.close()
