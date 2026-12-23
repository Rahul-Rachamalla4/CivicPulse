
# Aravali Estates - Data Engineering Pipeline

## Project Overview

This project processes monthly complaint data
provided by Aravali Estates.

## Assigned Task

Set aside failing rows with a reason code in
a rejects table, without dropping or correcting
the original records.

## Objectives

- Identify invalid complaint records.
- Store rejected records separately.
- Assign rejection reason codes.
- Preserve original record values.
- Record source filenames.
- Verify row count reconciliation.
- Prevent duplicate loads.

## Technologies Used

- Python
- Pandas
- DuckDB
- PyArrow
- Pytest
- SQL
- Visual Studio Code

## Input Data

- 12 monthly complaint CSV files.
- 1 contract targets CSV file.

## Validation Rules

- Missing request number.
- Missing raised date.
- Invalid raised date.
- Invalid completion date.
- Completion date before raised date.
- Missing required columns.

## Reason Codes

- MISSING_REQ_NO
- MISSING_RAISED_ON
- INVALID_RAISED_ON
- INVALID_COMPLETED_ON
- COMPLETED_BEFORE_RAISED
- MISSING_REQUIRED_COLUMN

## Database Tables

- raw_data
- loaded_data
- rejects
- run_log

## Rejects Table

The rejects table stores:

- Source filename
- Source row number
- Request number
- Reason code
- Original record
- Rejection timestamp

## Installation

python -m pip install -r requirements.txt

## How to Run

1. Process monthly data:

   python src/validate_data.py

2. Verify reconciliation:

   python src/verify_reconciliation.py

3. Test rejected records:

   python tests/test_rejects.py

4. Generate reports:

   python src/generate_reports.py

5. Verify original CSV counts:

   python src/final_verification.py

6. Run end-to-end test:

   python tests/test_pipeline.py

## Row Reconciliation

CSV Rows = Raw Rows

Raw Rows = Loaded Rows + Rejected Rows

## Generated Reports

- monthly_quality_report.csv
- rejection_reason_report.csv
- processing_run_log.csv
- final_verification_report.csv

## Data Protection

Original CSV files remain unchanged.
Rejected records retain their original values.
Personal information must not be exposed
in public reports or repositories.

## Limitations

The implemented validation covers required
fields and date-related checks.

Additional business validation rules require
team approval and integration.

## Conclusion

The pipeline is designed to identify failing
records, preserve rejected data, record reason
codes and verify row count reconciliation.
