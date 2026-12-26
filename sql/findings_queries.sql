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