# CivicPulse Data Foundation — Design Document

**Project:** CivicPulse Phase 1: Data Foundation and Service Analytics  
**Client:** Aravali Estates Facility Services Private Limited (AEFS)  
**Purpose:** Document all DuckDB tables, row-check reason codes, and design decisions for the CivicPulse data pipeline.  
**Status:** Ready for mentor/client approval

---

## Tables

This section documents every DuckDB table created by the CivicPulse pipeline, including:
- **raw** — input data as received
- **rejects** — rows that failed validation checks
- **run log** — pipeline execution audit trail
- **fact** — central warehouse fact table
- **dimension** — lookup/reference tables
- **daily** — pre-aggregated daily summaries

### Raw Tables

#### raw_requests (legacy path only)

**Purpose:** Stores raw CSV/Parquet data as loaded, with minimal transformation.  
**Grain:** One row per input row from a monthly file.  
**Source:** Created by `pipeline/ingest.py::ingest()` (legacy path via `make ingest`)  
**Population:** Direct load via DuckDB's `read_csv_auto()` or `read_parquet()`

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| *(dynamic)* | *(varies)* | Yes | — | Schema mirrors input file structure at runtime |
| _source_file | VARCHAR | Yes | — | Original filename |
| _file_hash | VARCHAR | Yes | — | SHA-256 hash of source file |

**Note:** Schema is not fixed; it depends on input file columns. This is the only table matching LogicVeda's literal term "raw". Used only by legacy `ingest()` path.

---

### Rejects Tables

#### requests_set_aside

**Purpose:** Quarantine for rows that failed validation checks. Original data preserved for audit.  
**Grain:** One row per rejected input row, with the first-match rejection reason.  
**Source:** Created by `pipeline/ingest.py::ingest_aefs()` (Flow A)  
**Population:** Written by `validate_aefs()` during ingest transaction

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| REQ_NO | VARCHAR | Yes | — | Request number (original, may be blank) |
| RAISED_ON | VARCHAR | Yes | — | Raised timestamp (original string, may be unparseable) |
| COMPLETED_ON | VARCHAR | Yes | — | Completed timestamp (original string) |
| CATEGORY | VARCHAR | Yes | — | Service category |
| SITE | VARCHAR | Yes | — | Society/site name |
| STATUS | VARCHAR | Yes | — | Request status (upper-cased) |
| SOURCE | VARCHAR | Yes | — | Source system |
| RESIDENT | VARCHAR | Yes | — | Resident name (PII) |
| MOBILE | VARCHAR | Yes | — | Mobile number (PII) |
| FLAT | VARCHAR | Yes | — | Flat/unit number |
| PRIORITY | VARCHAR | Yes | — | Entered priority (may differ from derived priority) |
| reject_reason | VARCHAR | No | — | Reason code (see Row-check reason codes section) |
| source_file | VARCHAR | Yes | — | Source CSV filename |

**Note:** Only the first-match rejection reason is recorded per row (see §Row-check reason codes).

---

### Run Log Tables

**KNOWN CONFLICT:** Two different `run_log` schemas currently exist with the same table name. Running `ingest()` and `ingest_aefs()` against the same database in either order causes binder errors. See §Open decisions D-06.

#### run_log (Flow A schema — ingest_aefs)

**Purpose:** Audit trail of pipeline execution runs with reconciliation counts.  
**Grain:** One row per ingest run (re-runs append; supports idempotency verification).  
**Source:** Created by `pipeline/ingest.py::ingest_aefs()`  
**Population:** One row inserted per `ingest_aefs()` call

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| run_id | INTEGER | No | PRIMARY KEY | Sequential run identifier |
| run_at | TIMESTAMP | Yes | — | Execution timestamp (UTC) |
| source_file | VARCHAR | Yes | — | Input filename |
| rows_read | BIGINT | Yes | — | Total rows read from CSV |
| rows_loaded | BIGINT | Yes | — | Rows passing validation |
| rows_set_aside | BIGINT | Yes | — | Rows rejected with reason codes |
| status | VARCHAR | Yes | — | Execution status ('loaded') |

**Reconciliation invariant:** `rows_read = rows_loaded + rows_set_aside` (asserted before commit)

#### run_log (legacy schema — ingest)

**Purpose:** File-hash-based skip-if-loaded tracking for legacy ingest path.  
**Grain:** One row per unique file hash loaded.  
**Source:** Created by `pipeline/ingest.py::ingest()` (legacy path)  
**Population:** One row inserted per unique file loaded

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| file_name | VARCHAR | Yes | — | Input filename |
| file_hash | VARCHAR | Yes | — | SHA-256 hash of input file |
| rows_read | BIGINT | Yes | — | Total rows read |
| rows_loaded | BIGINT | Yes | — | Rows loaded (no validation yet) |
| rows_quarantined | BIGINT | Yes | — | Reserved (always 0 currently) |
| status | VARCHAR | Yes | — | Execution status ('loaded') |
| run_at | TIMESTAMP | Yes | — | Execution timestamp (UTC) |

**WARNING:** Creating this table with `CREATE TABLE IF NOT EXISTS run_log` after Flow A's `run_log` exists will silently fail; positional INSERTs then reference non-existent columns.

#### run_log_legacy

**Purpose:** Backward-compatibility table created by `connect()` function.  
**Grain:** Same as legacy run_log schema.  
**Source:** Created by `pipeline/ingest.py::connect()`  
**Population:** Not currently written to by any code path

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| *(same as legacy run_log schema)* | | | | Dead/compatibility table; nothing reads it |

#### etl_run_log (Flow B — load_all_months)

**Purpose:** Month-granularity execution log for 12-month loader with deduplication tracking.  
**Grain:** One row per month_tag (upserted; re-loading a month replaces its row).  
**Source:** Created by `pipeline/load_all_months.py::init_tables()`  
**Population:** Upserted by `load_one_file()` per monthly CSV

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| month_tag | VARCHAR | No | PRIMARY KEY | Month identifier (YYYY_MM from filename) |
| file_name | VARCHAR | No | NOT NULL | Input CSV filename |
| rows_read | INTEGER | No | NOT NULL | Rows read from this month's file |
| rows_loaded | INTEGER | No | NOT NULL | Rows loaded after in-file dedup |
| rows_deduped | INTEGER | No | NOT NULL | Rows deduplicated within this file |
| duration_sec | DOUBLE | No | NOT NULL | Load duration in seconds |
| loaded_at | TIMESTAMP | No | NOT NULL | Load completion timestamp |

**Note:** `rows_loaded = rows_read - rows_deduped` counts in-file dedup only. No cross-month dedup count or validation/quarantine counts currently.

---

### Clean Staging Tables

#### requests (Flow A — single-month validated)

**Purpose:** Validated, loaded service requests from Flow A (single-month ingest).  
**Grain:** One row per valid request in a monthly file (uniqueness enforced procedurally per file).  
**Source:** Created by `pipeline/ingest.py::ingest_aefs()`  
**Population:** Loaded rows from `validate_aefs()`, inserted per source file (idempotent via DELETE-then-INSERT)

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| req_no | VARCHAR | Yes | — | Request number (business key) |
| raised_ts | TIMESTAMP | Yes | — | Raised timestamp (parsed from RAISED_ON) |
| completed_ts | TIMESTAMP | Yes | — | Completed timestamp (parsed from COMPLETED_ON; NULL if open) |
| category | VARCHAR | Yes | — | Service category |
| site | VARCHAR | Yes | — | Society/site name |
| status | VARCHAR | Yes | — | Request status (upper-cased) |
| source | VARCHAR | Yes | — | Source system |
| resident | VARCHAR | Yes | — | Resident name (PII — see D-05) |
| mobile | VARCHAR | Yes | — | Mobile number (PII — see D-05) |
| flat | VARCHAR | Yes | — | Flat/unit number |
| priority | VARCHAR | Yes | — | Entered priority |
| source_file | VARCHAR | Yes | — | Source CSV filename |

**Note:** No PRIMARY KEY declared. Contains PII (resident/mobile). June 2026 timestamps NOT adjusted for UTC→IST (see D-01).

#### stg_requests (Flow B — 12-month deduplicated)

**Purpose:** Deduplicated, PII-free staging table for all months (Flow B loader).  
**Grain:** One row per unique REQ_NO across all loaded months.  
**Source:** Created by `pipeline/load_all_months.py::init_tables()`  
**Population:** Order-independent upsert by `load_one_file()` using client deduplication rule

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| req_no | VARCHAR | No | PRIMARY KEY | Request number (business key) |
| raised_on | TIMESTAMP | Yes | — | Raised timestamp (June 2026 +5:30 IST-adjusted) |
| completed_on | TIMESTAMP | Yes | — | Completed timestamp (IST-adjusted; NULL if open) |
| category | VARCHAR | Yes | — | Service category (upper-cased) |
| site | VARCHAR | Yes | — | Society/site name ('Unallocated' for blanks) |
| status | VARCHAR | Yes | — | Request status (upper-cased) |
| flat | VARCHAR | Yes | — | Flat/unit number |
| priority | VARCHAR | Yes | — | Entered priority |
| source | VARCHAR | Yes | — | Source system |
| source_file | VARCHAR | Yes | — | Source CSV filename |
| source_month | VARCHAR | Yes | — | Month tag (YYYY_MM) |

**Deduplication rule (client-confirmed):** earliest `raised_on`, earliest `completed_on`, status rank COMPLETED/CLOSED (1) > ON HOLD (2) > OPEN/PENDING (3).  
**Note:** PII columns (RESIDENT, MOBILE) dropped per BRD Annexure A.3. No validation/quarantine in Flow B currently (see R-06).

---

### Dimension Tables

**Note:** Current SQL file `sql/dimensions.sql` bundles all three dimension tables in one file. Task 2 requires splitting into one file per table.

#### dim_category

**Purpose:** Lookup table for service categories with SLA hours.  
**Grain:** One row per unique service category.  
**Source:** `sql/dimensions.sql` (to be split to `sql/dim_category.sql`)  
**Population:** To be populated from `SELECT DISTINCT category` from canonical clean table

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| category_id | INTEGER | No | PRIMARY KEY | Surrogate key |
| category_name | VARCHAR | No | NOT NULL | Category name from source data |
| sla_hours_allowed | DOUBLE | Yes | — | SLA hours per category |

**Note:** `sla_hours_allowed` is a placeholder. Per client rule (platform banner): "Every site has its own contract: its own time allowed for each priority". SLA is per-(site × priority), not per-category global. See R-15 and Q-01. This column should remain NULL until per-site contract data is supplied.

#### dim_society

**Purpose:** Lookup table for societies/sites.  
**Grain:** One row per unique site.  
**Source:** `sql/dimensions.sql` (to be split; naming per D-07)  
**Population:** To be populated from `SELECT DISTINCT site` including 'Unallocated'

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| society_id | INTEGER | No | PRIMARY KEY | Surrogate key |
| society_name | VARCHAR | No | NOT NULL | Site name from source data |
| area | VARCHAR | Yes | — | Locality/sector in Gurugram |

**Note:** Source data uses term "site" not "society". See D-07 for naming decision. 'Unallocated' is a valid site value that should be included. `area` has no source data; leave NULL.

#### dim_date

**Purpose:** Calendar dimension for date-based queries and joins.  
**Grain:** One row per calendar date in the data range.  
**Source:** `sql/dimensions.sql` (to be split to `sql/dim_date.sql`)  
**Population:** To be populated from distinct raised_on and completed_on dates from clean staging

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| date_id | DATE | No | PRIMARY KEY | Calendar date |
| year | INTEGER | Yes | — | Year (extracted from date_id) |
| month | INTEGER | Yes | — | Month 1–12 |
| week | INTEGER | Yes | — | ISO week number |
| day | INTEGER | Yes | — | Day of month |
| weekday | VARCHAR | Yes | — | Day name (e.g., 'Monday') |

---

### Fact Tables

#### fact_requests (current placeholder — incompatible with consumers)

**Purpose (placeholder):** Central fact table for service requests.  
**Grain:** One row per service request.  
**Source:** `sql/facts.sql` (placeholder DDL, never populated)  
**Population:** None currently

**Current placeholder columns (from `sql/facts.sql`):**

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| request_id | VARCHAR | No | NOT NULL | Business key (REQ_NO from source) |
| category_id | INTEGER | Yes | — | FK → dim_category |
| society_id | INTEGER | Yes | — | FK → dim_society |
| opened_date_id | DATE | Yes | — | FK → dim_date (raised date) |
| closed_date_id | DATE | Yes | — | FK → dim_date (completed date, NULL if open) |
| opened_at | TIMESTAMP | No | NOT NULL | Raised timestamp |
| closed_at | TIMESTAMP | Yes | — | Completed timestamp (NULL if open) |
| hours_to_close | DOUBLE | Yes | — | Duration in hours |
| is_within_sla | BOOLEAN | Yes | — | SLA compliance flag |
| _source_file | VARCHAR | Yes | — | Source CSV filename |
| _file_hash | VARCHAR | Yes | — | SHA-256 hash of source file |

**KNOWN INCOMPATIBILITY (R-02):** Consumer SQL `sql/findings_queries.sql` expects columns: `site, raised_on, completed_on, status, category, derived_priority, is_breach, penalty_rate, monthly_cap_rs, is_shift_end_flag`. Running Q1–Q4 against current placeholder schema fails with binder error: "Table 'r' does not have a column named 'site'". Task 2 requires rewriting this table to match consumer requirements.

**Required fact_requests columns (from consumer analysis):**

| Column Name | Type | Nullable | Expected Source | Description |
|-------------|------|----------|----------------|-------------|
| req_no | VARCHAR | No | stg_requests.req_no | Request number (business key) |
| site | VARCHAR | Yes | stg_requests.site | Society/site name (text, not FK) |
| category | VARCHAR | Yes | stg_requests.category | Service category (text, not FK) |
| derived_priority | VARCHAR | Yes | Computed via measures.py logic | P1/P2/P3 from category substring match |
| raised_on | TIMESTAMP | Yes | stg_requests.raised_on | Raised timestamp |
| completed_on | TIMESTAMP | Yes | stg_requests.completed_on | Completed timestamp |
| status | VARCHAR | Yes | stg_requests.status | Request status |
| source | VARCHAR | Yes | stg_requests.source | Source system |
| flat | VARCHAR | Yes | stg_requests.flat | Flat/unit number |
| priority | VARCHAR | Yes | stg_requests.priority | Entered priority (not used for SLA) |
| source_file | VARCHAR | Yes | stg_requests.source_file | Source CSV filename |
| source_month | VARCHAR | Yes | stg_requests.source_month | Month tag |
| is_shift_end_flag | BOOLEAN | Yes | Computed | True if completed_on 17:45–18:15 |
| is_breach | BOOLEAN | Yes | NULL pending contract data | SLA breach flag |
| penalty_rate | DOUBLE | Yes | NULL pending contract data | Per-breach penalty (Rs) |
| monthly_cap_rs | DOUBLE | Yes | NULL pending contract data | Per-site monthly penalty cap (Rs) |
| sla_hours | DOUBLE | Yes | NULL pending contract data | Per-(site × priority) SLA hours |

**Note:** Penalty/SLA columns must remain NULL until per-site contract/targets data is supplied (see Q-01, Q-02). Do not invent values.

---

### Daily Tables

**Current state:** No daily table exists. File `sql/hourly_demand.sql` provides hourly granularity (unpopulated) and references a missing `daily_summary.sql`.

#### daily_summary (required, missing)

**Purpose:** Pre-aggregated daily demand summary for dashboard and analysis.  
**Grain:** One row per raised_date × site × category.  
**Source:** To be created as `sql/daily_summary.sql`  
**Population:** To be computed from fact_requests

**Required columns:**

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| raised_date | DATE | No | PRIMARY KEY (composite) | Calendar date requests were raised |
| site | VARCHAR | No | PRIMARY KEY (composite) | Society/site name |
| category | VARCHAR | No | PRIMARY KEY (composite) | Service category |
| request_count | INTEGER | No | NOT NULL | Count of requests raised this day/site/category |

**Note:** Count-only initially. Do not add median/percentile columns at daily grain (not aggregable; those live in `metrics/measures.py`).

#### hourly_demand (optional)

**Purpose:** Pre-aggregated hourly demand for detailed trend charts (optional).  
**Grain:** One row per hour-bucket × society × category.  
**Source:** `sql/hourly_demand.sql` (exists but unpopulated)  
**Population:** INSERT commented out; to be adapted to new fact schema or marked optional

| Column Name | Type | Nullable | Constraints | Description |
|-------------|------|----------|-------------|-------------|
| hour_bucket | TIMESTAMP | No | PRIMARY KEY (composite) | Hour truncated timestamp |
| society_id | INTEGER | Yes | PRIMARY KEY (composite) | FK → dim_society |
| category_id | INTEGER | Yes | PRIMARY KEY (composite) | FK → dim_category |
| request_count | INTEGER | Yes | DEFAULT 0 | Count of requests in this hour |

**Note:** Population INSERT is commented out in current file. Per file header: "Only build if hourly granularity required. If daily sufficient, use daily_summary.sql instead."

---

## Row-check reason codes

The validation module `pipeline/validate.py::validate_aefs()` applies five rejection rules **in evaluation order** to each input row. **First match wins** — only the first triggered rule is recorded in `reject_reason`. Rows with multiple simultaneous failures are recorded once with the earliest-triggered code.

| # | Code | Trigger Condition | One-line Meaning | Example |
|---|------|-------------------|------------------|---------|
| 1 | `missing_req_no` | `REQ_NO == ""` after strip | Request number is blank, so the row has no business key. | REQ_NO: "" |
| 2 | `bad_raised_on` | `RAISED_ON` blank or matches none of three accepted formats | Raised-on is blank or matches none of the three accepted timestamp formats. | RAISED_ON: "2025-13-45 99:99" or "" |
| 3 | `bad_completed_on` | `COMPLETED_ON` non-blank but matches none of three formats | Completed-on is present but matches none of the three accepted timestamp formats. | COMPLETED_ON: "BADDATE" (blank is valid) |
| 4 | `completed_before_raised` | Both timestamps parsed successfully and `completed_ts < raised_ts` | Completion timestamp is earlier than the raised timestamp. | RAISED_ON: 2025-11-05 10:00, COMPLETED_ON: 2025-11-04 09:00 |
| 5 | `duplicate_req_no` | `REQ_NO` already seen among otherwise-valid rows in same file | Same request number appears again in this file; first occurrence kept. | REQ_NO: "REQ123" appears on rows 10 and 50; row 50 rejected |

**Accepted timestamp formats (evaluated in order):**
1. `%d-%m-%Y %H:%M` (e.g., "15-11-2025 09:30")
2. `%d/%m/%y %I:%M %p` (e.g., "15/11/25 09:30 AM")
3. `%Y-%m-%dT%H:%M:%S` (ISO 8601, e.g., "2025-11-15T09:30:00")

**Important notes:**
- Blank `COMPLETED_ON` is valid (open requests) — only flagged if non-blank but unparseable.
- Duplicate check (`duplicate_req_no`) applies only within one file, after rules 1–4.
- Secondary failures are not recorded — a row failing rules 1+2+3 appears once as `missing_req_no`.
- Current implementation does NOT apply validation in Flow B (`load_all_months.py`) — see R-06.

### Retired skeleton codes (not emitted)

The following reason codes are declared in `REASON_CODES` dict but **never emitted** by any code path:

- `STRUCT_MISSING` — "required field is empty" (Week-1 skeleton label)
- `VALUE_INVALID` — "value not in allowed list / wrong type" (Week-1 skeleton label)
- `SENSE_DATES` — "closed date is before opened date" (Week-1 skeleton label)

**Status:** Pending team decision D-02 on vocabulary alignment or multi-reason recording.

---

## Open decisions

The following design decisions require mentor/client approval before final implementation:

### D-01: Canonical clean staging table

**Options:**
- (a) Flow A `requests` (validated single-month, keeps PII, no June fix)
- (b) Flow B `stg_requests` (12-month deduplicated, PII-free, June +5:30 applied, client dedup rule)

**Recommendation:** **(b) stg_requests** — Implements client-confirmed deduplication rule, drops PII per BRD Annexure A.3, applies June 2026 UTC→IST correction, order-independent tested behavior.

**Impact:** Warehouse tables build from `stg_requests`. Flow A becomes single-month validated loader writing to same staging, or is retired for multi-month use.

### D-02: Reason-code vocabulary and multi-failure recording

**Options:**
- (a) Five emitted codes, first-match wins (status quo, documented above)
- (b) Add multi-reason column (`reject_reasons VARCHAR[]`) for complete failure tracking
- (c) Revive three skeleton codes (`STRUCT_MISSING/VALUE_INVALID/SENSE_DATES`) as actual emitted codes

**Recommendation:** **(a)** for current tasks (minimal change, tested, sufficient for Task 1 approval).

**Impact:** Option (b) is a schema change to `requests_set_aside` requiring test updates and alters rejection counts. Option (c) requires renaming existing emitted codes.

### D-03: Accepted timestamp formats

**Options:**
- (a) Strict three formats only (Flow A: `%d-%m-%Y %H:%M`, `%d/%m/%y %I:%M %p`, `%Y-%m-%dT%H:%M:%S`)
- (b) Mixed dayfirst parsing including `YYYY-MM-DD HH:MM:SS` (Flow B uses pandas `dayfirst=True` with `errors='coerce'`)

**Recommendation:** **(b) superset** — Accept all Flow A formats explicitly plus `%Y-%m-%d %H:%M:%S` to avoid false rejections. Re-baseline known month counts (2025_11: currently 2321/2230/91) and document delta.

**Impact:** `bad_raised_on`/`bad_completed_on` counts may decrease. Requires test update.

### D-04: Duplicate winner rule

**Options:**
- (a) Keep-first by row order (Flow A current behavior)
- (b) Client rule: earliest `raised_on`, earliest `completed_on`, status rank COMPLETED/CLOSED > ON HOLD > OPEN/PENDING (Flow B, confirmed in `open_questions.md` Q7)

**Recommendation:** **(b) client rule** — Client-confirmed logic, implemented and tested in Flow B.

**Impact:** Cross-file duplicate resolution differs by entry point until aligned. Affects breach/closure counts.

### D-05: PII in clean/reject tables

**Options:**
- (a) Keep `resident`/`mobile` columns in clean `requests` and rejects (Flow A)
- (b) Drop PII everywhere before clean tables (Flow B citing BRD Annexure A.3)

**Recommendation:** **(b) drop PII** — Drop from clean staging, fact, daily tables. For rejects: either drop, hash, or mask (mentor to confirm audit requirements). Do not retain raw mobile numbers unless legally required.

**Impact:** Privacy/compliance. Schema change to Flow A `requests` table.

### D-06: Single run-log schema/name

**Current conflict:** Two `run_log` tables with different schemas. Running both paths against same DB causes binder errors (R-01).

**Options:**
- Merged schema: Flow A columns (`run_id, run_at, source_file, rows_read, rows_loaded, rows_set_aside, status`) with Flow B granularity (`month_tag`)
- Retire legacy `ingest()` entirely; keep only `ingest_aefs()` Flow A run_log
- Keep both separate: rename legacy table consistently to avoid collision

**Recommendation:** One canonical `run_log` with Flow A shape + `rows_set_aside` column; `etl_run_log` retained as Flow-B-specific or merged. Legacy `ingest()` retired or table renamed `run_log_legacy_raw`.

**Impact:** Requires updating `Makefile` `ingest` target and `test_smoke.py::test_loading_twice_changes_nothing`.

### D-07: dim_society vs dim_site naming

**Options:**
- Keep Week-1 name `dim_society` with `society_id`/`society_name`
- Rename to `dim_site` with `site_id`/`site_name` to match source data

**Recommendation:** **Rename to `dim_site`** — Source data, `findings_queries.sql`, `measures.py`, and client language all use "site". Document former name in SQL banner.

**Impact:** File rename, column rename, DDL change. No behavioral impact.

### D-08: Fact/daily shape and foreign keys

**Options:**
- Surrogate-key fact with integer FKs (`category_id`, `society_id`) requiring joins for all queries
- Natural-text fact with text columns (`category`, `site`) matching consumer queries directly

**Recommendation:** **Natural-text fact** — `findings_queries.sql` groups by text columns. Build dimension tables anyway (required for Task 2 "dimension tables") but fact keeps natural keys. Surrogate keys can be added later additively.

**Impact:** Fact DDL matches consumer schema; Q1–Q4 run without modification.

---

## Known schema conflicts

### R-01: run_log collision

Two `run_log` schemas with same name cause runtime crashes when both entry points used against same database file. `ingest()` creates schema B (file_hash-based); `ingest_aefs()` creates schema A (run_id-based). Positional INSERTs fail with "column not found" binder errors.

**Resolution:** Requires D-06 decision.

### R-02: fact_requests incompatibility

Current `sql/facts.sql` placeholder defines columns (`request_id, society_id, opened_at, is_within_sla`) that do not match consumer requirements (`req_no, site, raised_on, is_breach, derived_priority, penalty_rate, monthly_cap_rs, is_shift_end_flag`). Running `findings_queries.sql` Q1–Q4 fails with binder error.

**Resolution:** Task 2 requires rewriting `fact_requests` to consumer-aligned schema (see §Fact Tables required columns).

### R-06: Flow B has no validation

`pipeline/load_all_months.py` performs no row validation or quarantine. Bad timestamps become `NaT`, blank `REQ_NO` becomes `NaN` or literal "nan" string, `completed < raised` unchecked. Week 2 task "Load and Check the Data" only half-implemented in 12-month path.

**Resolution:** Route Flow B through `validate_aefs()` rules (adapted for Flow B formats per D-03) before dedup, writing to `requests_set_aside`. Add reconciliation invariant.

### R-15: SLA modeling conflict

`dim_category.sla_hours_allowed` models SLA as global per-category. Client platform banner states: "Every site has its own contract: its own time allowed for each priority, its own penalty rate and its own monthly cap."

**Resolution:** SLA is per-(site × derived_priority), not per-category. Contract data required (Q-01). Until supplied, `sla_hours_allowed`, `is_breach`, `penalty_rate`, `monthly_cap_rs`, `sla_hours` columns must remain NULL. Never invent values.

---

## Missing contract/targets data

The following data is required for correct penalty/breach calculations but does not exist in the repository:

**Q-01 / Q-02: Per-site contract data**
- SLA hours per site × priority (with working-hours clock rules: Mon–Sat 09:00–18:00 for P2/P3 at 4 sites; 24/7 for P1)
- `penalty_rate` per breach (Rs)
- `monthly_cap_rs` per site (5% or 10% of monthly fee — fee base unknown)
- Mid-year site penalty start dates (e.g., Mar 2026 + 1-month grace → Apr 2026)
- File format/schema of `AEFS_requests_targets.csv`

**Status:** Pending client/mentor response. File `AEFS_requests_targets.csv` mentioned in code comments but no loader, schema, or values exist.

**Interim handling:** Fact columns `is_breach`, `penalty_rate`, `monthly_cap_rs`, `sla_hours` present but NULL. SQL file banners document dependency on contract data. Never compute from invented hours.

---

## Approval

**Approver:** _(Team lead to complete after mentor/client review)_  
**Approval date:** _____________________  
**Pull request:** _____________________  
**LogicVeda task link:** _____________________  

**Mentor review notes:**  
_______________________________________________________________________  
_______________________________________________________________________  

---

*Document version: 1.0*  
*Last updated: 2026-12-31*  
*Covers: All DuckDB tables in CivicPulse repository at Task 1/Task 2 implementation*
