
# Aravali Estates - Data Validation and Rejects Design

## 1. Project Overview

This project processes monthly service request CSV files
provided by Aravali Estates.

The objective is to read, validate, process and store
the records without losing any original data.

Invalid records will be stored separately in a Rejects
Table with a reason code and source filename.

## 2. Project Objectives

1. Read all monthly CSV files.
2. Validate records for missing and invalid values.
3. Identify records that fail validation.
4. Store rejected records with their original data.
5. Record a reason code for every rejected record.
6. Maintain source filename information.
7. Reconcile the number of rows read, loaded and rejected.
8. Generate data quality reports.

## 3. Technology Stack

- Python: Data processing and validation.
- Pandas: Reading and processing CSV files.
- DuckDB: Storing and querying processed records.
- PyArrow: Working with Parquet files.
- Pytest: Testing validation and rejection logic.

## 4. Input Data

The input folder is:

data/raw/

It contains:

- 12 monthly service request CSV files.
- 1 targets CSV file.

The monthly request files contain fields such as:

REQ_NO
RAISED_ON
COMPLETED_ON
CATEGORY
SITE
STATUS
SOURCE
RESIDENT
MOBILE
FLAT
PRIORITY

The targets file contains site-level contract and
service-level information.

## 5. Data Validation Rules

### 5.1 Required Information

- Request number must not be empty.
- Raised date must not be empty.
- Required columns must be present in the input file.

### 5.2 Date Validation

- Raised date must be parseable using the documented
  date formats.
- A non-empty completion date must be valid.
- Completion date must not be earlier than raised date.
- An empty completion date is allowed for OPEN requests.

### 5.3 Site Validation

- Missing SITE values must be assigned to
  Unallocated according to the BRD.
- Missing SITE values must not automatically be rejected.

### 5.4 Status Validation

- Status values must be checked against the approved
  status vocabulary.
- Case variations must not be silently changed.
- Any normalization must follow documented rules.

### 5.5 Priority Validation

- Priority values must be checked against approved
  priority rules.
- Blank or unfamiliar priority values must not be
  automatically rejected without an approved rule.
- Do not invent category-to-priority mappings.

### 5.6 Duplicate Records

- Duplicate REQ_NO values must be investigated.
- A duplicate request number must not automatically
  cause rejection because a request may appear through
  multiple channels.

### 5.7 Special Records

- TEST records must be identified separately.
- Amenity bookings and visitor passes must be identified
  separately from service requests.
- These records must not be silently deleted.

## 6. Reject Reason Codes

The following are proposed project reason codes.
They must be used consistently in the validation code.

| Reason Code | Description |
| MISSING_REQ_NO | Request number is missing |
| MISSING_RAISED_ON | Raised date is missing |
| INVALID_RAISED_ON | Raised date cannot be parsed |
| INVALID_COMPLETED_ON | Non-empty completion date cannot be parsed |
| COMPLETED_BEFORE_RAISED | Completion date is earlier than raised date |
| MISSING_REQUIRED_COLUMN | Required input column is missing |

Only records that fail an applicable validation rule
will be sent to the Rejects Table.

If a record has multiple errors, all applicable reason
codes must be recorded.

## 7. Rejects Table Design

The Rejects Table will contain:

- REQ_NO
- SOURCE_FILE
- REASON_CODE
- RAW_ROW
- REJECTED_AT

The original values must be preserved.

Rejected records must never be silently deleted or
automatically corrected.

## 8. Data Storage

The pipeline will maintain:

1. Raw data: Original CSV files.
2. Loaded data: Records that pass validation.
3. Rejects data: Records that fail validation.
4. Run log: Processing information for each file.

## 9. Data Reconciliation

For every input file:

ROWS_READ = ROWS_LOADED + ROWS_REJECTED

The processing system must record:

- Source filename
- Total rows read
- Total rows loaded
- Total rows rejected
- Processing time

Any separately classified or excluded records must
also be accounted for in the reconciliation.

## 10. Data Quality Reporting

A monthly data quality report will include:

- Total records processed.
- Total accepted records.
- Total rejected records.
- Rejection counts by reason code.
- Examples of rejected records.

Resident names and mobile numbers must not appear
in reports, logs, dashboards or screenshots.

## 11. Important Data Protection Rules

- Original CSV files must remain unchanged.
- Raw data must not be uploaded to GitHub.
- Resident names and mobile numbers must be protected.
- Rejected records must retain their original values.
- Every rejected record must have a source filename
  and reason code.
