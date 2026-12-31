# Phase 1 — Findings Report

## 1. Executive Summary
This report summarizes penalty exposure, breach drivers, and data-quality limitations across sites using the DuckDB warehouse (`pipeline/build_warehouse.py` and `sql/fact_requests.sql`) and reproducible analytical queries (`sql/findings_queries.sql`).

*Note: Pending written confirmation of the restated `SITE` name (tracked in `docs/open_questions.md`), `restated_site_name` remains a configurable parameter and is not hard-coded.*

## 2. Key Findings & Charts

### 2.1 Site-Level Penalty Exposure (Q1)
Comparing raw vs. monthly-capped penalty exposure isolates which sites hit the monthly contractual cap.

![Site Penalty Exposure](charts/01_site_exposure.png)

### 2.2 Category-Level Exposure Drivers (Q2)
Breaking raw penalty exposure down by derived priority and category highlights where operational focus yields the highest impact.

![Category Exposure](charts/02_category_exposure.png)

### 2.3 On-Hold Share of Requests & Exposure (Q3)
Only requests whose current status is `ON HOLD` can be identified from historical exports; hold start/end timestamps are scheduled for January 2027.

![On-Hold Share](charts/03_on_hold_share.png)

### 2.4 Shift-End Batch Closure Check (Q4)
Flagging completions between `17:45` and `18:15` allows reviewers to compare breach counts with and without potential shift-end batch closures.

![Shift-End Split](charts/04_shift_end_split.png)

### 2.5 June UTC→IST (+5h30m) Verification
Comparing hourly request volume between May and June confirms the timestamp normalization aligns the demand profile.

![June vs May Hours](charts/05_june_vs_may_hours.png)

### 2.6 Monthly Capped Exposure Trend
Tracks monthly capped penalty exposure across active sites.

![Monthly Exposure Trend](charts/06_monthly_exposure_trend.png)

## 3. Recommendations
1. Focus preventative maintenance on top P1/P2 categories identified in Q2 to reduce raw penalty exposure before sites hit the monthly cap.
2. Capture hold start and end timestamps in the source system starting January 2027 so paused SLA duration can be audited accurately.
3. Monitor shift-end (`17:45–18:15`) closures separately in monthly reviews to distinguish genuine SLA breaches from batch-closing behavior.

## 4. Limitations & Open Questions
- Restated `SITE` name: Kept as a configurable setting until written confirmation arrives from the client.
- On-hold history: Historical exports only reflect current `ON HOLD` status without pause duration.
- Reproducibility: Warehouse tables are built via `python pipeline/build_warehouse.py` (`sql/fact_requests.sql`), analytical queries live in `sql/findings_queries.sql`, and all charts are generated via `python report/generate_charts.py`.