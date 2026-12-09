# Design Document — CivicPulse Phase 1

**Status:** DRAFT — data flow is final; table schemas and metric SQL are filled in Week 2–3  
**Release:** v1.0.0  
**Last updated:** 2026-12-09

---

## 1. Data Flow

```mermaid
flowchart TD
    A[12 monthly CSV/Parquet files\ndata/raw/] -->|pipeline/ingest.py| B[DuckDB\nraw_requests table]
    B -->|pipeline/validate.py| C{Row checks}
    C -->|pass| D[clean_requests table]
    C -->|fail| E[quarantine table\nwith reason_code]
    B --> F[run_log table]
    D -->|sql/dimensions.sql| G[dim_category\ndim_society\ndim_date]
    D -->|sql/facts.sql| H[fact_requests]
    H -->|sql/daily.sql| I[daily_summary]
    G --> J[metrics/definitions.py]
    H --> J
    J -->|dashboard/app.py| K[Streamlit Dashboard]
    J -->|scripts/generate_charts.py| L[docs/report.md\ndocs/report.pdf]
```

---

## 2. Table List

| Table | Grain | Built by | Purpose |
|-------|-------|----------|---------|
| `raw_requests` | one row per source row | `ingest.py` | Exact copy of source file + `_source_file`, `_file_hash` metadata columns |
| `quarantine` | one row per rejected source row | `validate.py` | Failed rows with `reason_code` and `source_row_number` |
| `run_log` | one row per file load | `ingest.py` | Audit trail: file name, hash, row counts, status, timestamp, duration |
| `clean_requests` | one row per valid service request | `validate.py` | PII-masked, type-cast, validated rows ready for analysis |
| `dim_society` | one row per society | `dimensions.sql` | Society name, area, contract details |
| `dim_category` | one row per service category | `dimensions.sql` | Category name, SLA hours allowed |
| `dim_date` | one row per calendar date | `dimensions.sql` | Year, month, week, day, weekday |
| `fact_requests` | one row per service request | `facts.sql` | Requests with FK to dimensions, computed `hours_to_close`, `is_within_sla` |
| `daily_summary` | one row per society × date × category | `daily.sql` | Pre-aggregated counts for dashboard performance |

*Column-level schemas are added once the BRD data dictionary is received.*

---

## 3. Metric Definitions

All metrics are defined once in `metrics/definitions.py` and imported everywhere else.
No metric is re-implemented in the dashboard or the report.

| Metric | Definition | Grain | Column(s) needed |
|--------|-----------|-------|-----------------|
| Volume | count of rows in `fact_requests` | any | `request_id` |
| Time to close — median | median of `hours_to_close` | any | `hours_to_close` |
| Time to close — p90 | 90th percentile of `hours_to_close` | any | `hours_to_close` |
| Open backlog | count where `closed_at IS NULL` | any | `closed_at` |
| SLA compliance | count(is_within_sla=true) / count(*) | any | `is_within_sla` |

*SLA column (`hours_allowed`) comes from `dim_category`, populated from the BRD.*

---

## 4. Validation Rules

| Rule ID | Check | Reason code | Action |
|---------|-------|-------------|--------|
| R-01 | Required fields not null | `STRUCT_MISSING` | Quarantine |
| R-02 | Category value in allowed list | `VALUE_INVALID` | Quarantine |
| R-03 | Society value in allowed list | `VALUE_INVALID` | Quarantine |
| R-04 | `closed_at` >= `opened_at` | `SENSE_DATES` | Quarantine |
| R-05 | `hours_to_close` >= 0 | `SENSE_DURATION` | Quarantine |
| R-06 | No PII columns in clean layer | `PII_DETECTED` | Mask/hash before insert |

*Rule R-02, R-03 category lists filled once BRD arrives.*

---

## 5. Idempotency Approach

1. **File hash check:** `run_log` stores the SHA-256 hash of each raw file. `ingest.py` checks this before loading; a matching hash with status `loaded` causes an immediate skip.
2. **Business-key check:** (Week 2) After the BRD confirms the request ID column, `ingest.py` will also de-duplicate on the business key, so even a re-named file cannot create duplicates.
3. **Re-runnable SQL:** All `CREATE TABLE` statements use `CREATE TABLE IF NOT EXISTS`. All warehouse build scripts delete and re-create aggregated tables from `clean_requests`.

---

## 6. PII Handling

Columns identified as PII (tenant name, phone, flat number, email — exact columns TBD from data) are:
- **Dropped** from `clean_requests` (not stored at all in the analytical layer).
- **Hashed** if a pseudonymous ID is analytically needed (SHA-256, no salt stored in repo).
- A test scans `clean_requests` and the dashboard query output for phone/email patterns.

---

## 7. Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| BRD column names differ from skeleton assumptions | High | Medium | Skeleton uses zero hard-coded column names; real names added in Week 2 |
| Monthly files have different schemas across months | Medium | High | `ingest.py` reads schema dynamically; schema-drift check added in `validate.py` |
| Data has >5 % quarantine rate | Medium | High | Surface immediately in `run_log`; alert in dashboard; ask client |
| `make` not available on Windows | Certain | Low | `run.ps1` provided as equivalent |
| Docker base image doesn't have `make` | Medium | Low | Dockerfile installs `make` via apt |
