-- Reproducible SQL queries for the CivicPulse Phase 1 findings report (Week 4).
-- Every figure in report/findings.md traces directly back to a query in this file.
-- Written for DuckDB over the cleaned AEFS requests and targets tables.

-- =============================================================================
-- Q1: Penalty exposure by site (monthly cap applied per site)
-- Answers: Which sites account for most of the penalty exposure?
-- Note: Caps are calculated per site on the combined P1-P3 total each month.
-- =============================================================================
WITH site_monthly AS (
    SELECT
        r.site,
        strftime(r.raised_on, '%Y-%m') AS month,
        COUNT(*) AS total_requests,
        SUM(CASE WHEN r.status = 'COMPLETED' AND r.is_breach THEN 1 ELSE 0 END) AS breaches,
        SUM(CASE WHEN r.status = 'COMPLETED' AND r.is_breach THEN r.penalty_rate ELSE 0 END) AS raw_exposure_rs,
        MAX(r.monthly_cap_rs) AS monthly_cap_rs
    FROM fact_requests r
    WHERE r.site IS NOT NULL
      AND r.site <> 'Unallocated'
    GROUP BY r.site, strftime(r.raised_on, '%Y-%m')
)
SELECT
    site,
    SUM(total_requests) AS total_requests,
    SUM(breaches) AS total_breaches,
    ROUND(SUM(raw_exposure_rs), 0) AS raw_exposure_rs,
    ROUND(SUM(LEAST(raw_exposure_rs, monthly_cap_rs)), 0) AS capped_exposure_rs,
    SUM(CASE WHEN raw_exposure_rs >= monthly_cap_rs THEN 1 ELSE 0 END) AS months_at_cap
FROM site_monthly
GROUP BY site
ORDER BY capped_exposure_rs DESC;

-- =============================================================================
-- Q2: Penalty exposure by derived priority and category
-- Answers: Which categories of request drive most of the penalty exposure?
-- Note: Priority comes from the category mapping, not the entered PRIORITY column.
-- =============================================================================
SELECT
    derived_priority,     
    category,
    COUNT(*) AS total_requests,
    SUM(CASE WHEN status = 'COMPLETED' AND is_breach THEN 1 ELSE 0 END) AS breaches,
    ROUND(
        100.0 * SUM(CASE WHEN status = 'COMPLETED' AND is_breach THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN status = 'COMPLETED' THEN 1 ELSE 0 END), 0),
        1
    ) AS breach_rate_pct,
    ROUND(SUM(CASE WHEN status = 'COMPLETED' AND is_breach THEN penalty_rate ELSE 0 END), 0) AS raw_exposure_rs
FROM fact_requests
WHERE site IS NOT NULL
  AND site <> 'Unallocated'
GROUP BY derived_priority, category
ORDER BY raw_exposure_rs DESC;

-- =============================================================================
-- Q3: On-hold share of requests and penalty exposure
-- Answers: How much of the penalty exposure comes from requests that ended on hold?
-- Note: Only requests whose current status is ON HOLD can be identified from past
-- exports (hold start/end timestamps are not recorded until January 2027).
-- =============================================================================
SELECT
    site,
    COUNT(*) AS total_requests,
    SUM(CASE WHEN UPPER(TRIM(status)) = 'ON HOLD' THEN 1 ELSE 0 END) AS on_hold_requests,
    ROUND(
        100.0 * SUM(CASE WHEN UPPER(TRIM(status)) = 'ON HOLD' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        1
    ) AS on_hold_share_pct,
    SUM(CASE WHEN is_breach THEN 1 ELSE 0 END) AS total_breaches,
    SUM(CASE WHEN UPPER(TRIM(status)) = 'ON HOLD' AND is_breach THEN 1 ELSE 0 END) AS on_hold_breaches,
    ROUND(
        SUM(CASE WHEN UPPER(TRIM(status)) = 'ON HOLD' AND is_breach THEN penalty_rate ELSE 0 END),
        0
    ) AS on_hold_raw_exposure_rs
FROM fact_requests
WHERE site IS NOT NULL
  AND site <> 'Unallocated'
GROUP BY site
ORDER BY on_hold_requests DESC;

-- =============================================================================
-- Q4: Shift-end completion check (17:45 to 18:15) & June vs. May hourly profile
-- Note: Flags technician batch-closures at shift end so breaches can be shown
-- both with and without them. Also lets reviewers verify the June +5h30m fix.
-- =============================================================================
SELECT
    site,
    COUNT(*) AS completed_requests,
    SUM(CASE WHEN is_breach THEN 1 ELSE 0 END) AS breaches_all_completed,
    SUM(CASE WHEN is_shift_end_flag THEN 1 ELSE 0 END) AS shift_end_flagged_count,
    SUM(CASE WHEN is_breach AND NOT is_shift_end_flag THEN 1 ELSE 0 END) AS breaches_excl_shift_end
FROM fact_requests
WHERE UPPER(TRIM(status)) = 'COMPLETED'
  AND site IS NOT NULL
  AND site <> 'Unallocated'
GROUP BY site
ORDER BY shift_end_flagged_count DESC;