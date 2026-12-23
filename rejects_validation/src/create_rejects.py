
import duckdb
import json
import os

os.makedirs("output", exist_ok=True)

con = duckdb.connect("output/aravali.duckdb")

con.execute("""
CREATE TABLE IF NOT EXISTS rejects (
    reject_id BIGINT PRIMARY KEY,
    source_file VARCHAR NOT NULL,
    row_number BIGINT,
    req_no VARCHAR,
    reason_code VARCHAR NOT NULL,
    raw_row JSON NOT NULL,
    rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

source_file = "manual_test.csv"
row_number = 1
req_no = "DEMO-001"
reason_code = "MISSING_RAISED_ON"

raw_row = {
    "REQ_NO": "DEMO-001",
    "RAISED_ON": "",
    "COMPLETED_ON": "",
    "CATEGORY": "Plumbing",
    "SITE": "Site A",
    "STATUS": "OPEN",
    "SOURCE": "Email",
    "RESIDENT": "",
    "MOBILE": "",
    "FLAT": "",
    "PRIORITY": "P2"
}

existing = con.execute("""
SELECT COUNT(*) FROM rejects
WHERE source_file = ? AND row_number = ? AND reason_code = ?
""", [source_file, row_number, reason_code]).fetchone()[0]

if existing == 0:
    next_id = con.execute(
        "SELECT COALESCE(MAX(reject_id), 0) + 1 FROM rejects"
    ).fetchone()[0]

    con.execute("""
    INSERT INTO rejects
    (reject_id, source_file, row_number, req_no, reason_code, raw_row)
    VALUES (?, ?, ?, ?, ?, CAST(? AS JSON))
    """, [
        next_id,
        source_file,
        row_number,
        req_no,
        reason_code,
        json.dumps(raw_row)
    ])

print("Rejects table created successfully!")

result = con.execute("""
SELECT source_file, row_number, req_no, reason_code, raw_row
FROM rejects
WHERE source_file = 'manual_test.csv'
""").fetchall()

print("\nRejected record:")
for record in result:
    print(record)

con.close()
