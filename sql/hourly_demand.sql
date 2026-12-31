-- =============================================================================
-- hourly_demand.sql
-- Purpose : Pre-aggregated hourly demand view for the dashboard trend chart.
-- Grain   : One row per hour-bucket × site × category.
-- Inputs  : fact_requests
-- Note    : Optional. Only build this table if the BRD / dashboard requires hourly granularity.
--           If daily is sufficient, use daily_summary.sql instead.
--           Adapted to use natural text columns (site, category) matching fact_requests schema.
-- =============================================================================

CREATE OR REPLACE TABLE hourly_demand (
    hour_bucket    TIMESTAMP NOT NULL,
    site           VARCHAR NOT NULL,
    category       VARCHAR NOT NULL,
    request_count  INTEGER DEFAULT 0,

    PRIMARY KEY (hour_bucket, site, category)
);

-- Populate from fact_requests
INSERT INTO hourly_demand
SELECT
    DATE_TRUNC('hour', raised_on) AS hour_bucket,
    site,
    category,
    COUNT(*) AS request_count
FROM fact_requests
WHERE raised_on IS NOT NULL
GROUP BY DATE_TRUNC('hour', raised_on), site, category
ORDER BY hour_bucket, site, category;
