-- =============================================================================
-- daily_summary.sql
-- Purpose : Pre-aggregated daily demand summary for dashboard trend charts.
-- Grain   : One row per raised_date × site × category.
-- Inputs  : fact_requests
-- Note    : Count-only initially. Do not add median/percentile columns at daily grain
--           (not aggregable across days; those measures live in metrics/measures.py).
-- =============================================================================

CREATE OR REPLACE TABLE daily_summary (
    raised_date   DATE NOT NULL,
    site          VARCHAR NOT NULL,
    category      VARCHAR NOT NULL,
    request_count INTEGER NOT NULL,
    PRIMARY KEY (raised_date, site, category)
);

-- Populate from fact_requests
INSERT INTO daily_summary
SELECT
    CAST(raised_on AS DATE) AS raised_date,
    site,
    category,
    COUNT(*) AS request_count
FROM fact_requests
WHERE raised_on IS NOT NULL
GROUP BY CAST(raised_on AS DATE), site, category
ORDER BY raised_date, site, category;
