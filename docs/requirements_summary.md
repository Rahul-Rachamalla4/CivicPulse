# Requirements Summary — CivicPulse Phase 1

**Status:** DRAFT — awaiting BRD and data files (see `open_questions.md`)  
**Release:** v1.0.0  
**Last updated:** 2026-12-09

---

## 1. The Client's Question

> *"Are the penalties being deducted by the associations accurate, given our actual service
> performance over the past 12 months?"*

The client (Aravali Estates Facility Services Pvt Ltd) has no independent figures to check
association penalty deductions. Two contracts renew in March 2027. This project must provide
evidence from the client's own operational data.

---

## 2. Functional Requirements

| ID | Requirement | Source | Satisfied by |
|----|-------------|--------|--------------|
| FR-01 | Load 12 monthly files, one at a time, in any order, without duplicates | Project brief | `pipeline/ingest.py` + `run_log` table |
| FR-02 | Every load writes a `run_log` row with file name, hash, row counts, status, timestamp | Project brief | `pipeline/ingest.py` |
| FR-03 | Same file loaded twice → no change (idempotent, hash + business-key check) | Project brief | `pipeline/ingest.py`; tested in `test_smoke.py` |
| FR-04 | rows_read = rows_loaded + rows_quarantined, enforced in code and tested | Project brief | `pipeline/ingest.py`; tested in `test_smoke.py` |
| FR-05 | Failing rows go to quarantine table with reason code; never dropped or silently fixed | Project brief | `pipeline/validate.py` (Week 2) |
| FR-06 | Fact table, dimension tables, daily table from SQL files in `sql/` | Project brief | `sql/*.sql` (Week 3) |
| FR-07 | Metrics: volume, time-to-close (median + p90), open backlog, share closed within SLA | Project brief | `metrics/definitions.py` (Week 3) |
| FR-08 | Streamlit dashboard: date/category/area filters, ranked table, trend charts | Project brief | `dashboard/app.py` (Week 3) |
| FR-09 | Pipeline rebuilds from raw with one command | Project brief | `make run` / `.\run.ps1` |
| FR-10 | No PII outside raw files; hash/drop/mask in clean layer | Project brief | `pipeline/validate.py` (Week 2) |
| FR-11 | Findings report: ≤ 6 charts, 3 recommendations, direct answer to client question | Project brief | `docs/report.md` (Week 4) |
| FR-12 | Client-specific requirements from BRD | **BRD — TBD** | TBD |

---

## 3. Data Dictionary

*To be completed once the BRD and sample files are received (see `open_questions.md` Q1–Q4).*

| Column | Type | Description | Source | PII? |
|--------|------|-------------|--------|------|
| TBD | | | | |

---

## 4. Acceptance Criteria

| ID | Criterion | Test / Check |
|----|-----------|--------------|
| AC-01 | rows_read = rows_loaded + rows_quarantined for every file | `tests/test_smoke.py::test_loading_twice_changes_nothing` |
| AC-02 | Loading a month twice changes nothing | `tests/test_smoke.py::test_loading_twice_changes_nothing` |
| AC-03 | Three dashboard figures reproducible by plain SQL | `docs/reproduce_figures.md` (Week 3) |
| AC-04 | No PII outside raw files | PII scan test (Week 2) |
| AC-05 | Pipeline rebuilds with one command | `make run` / `.\run.ps1 run` |
| AC-06 | BRD acceptance points pass | TBD (after BRD) |
| AC-07 | Client walkthrough passes live | Manual check (Week 4) |

---

## 5. Out of Scope (Phase 1)

Prefect, scikit-learn, LightGBM, MLflow, FastAPI — these are Phase 2.
