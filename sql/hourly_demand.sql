-- =============================================================================
-- hourly_demand.sql
-- Purpose : Pre-aggregated hourly demand view for the dashboard trend chart.
-- Grain   : One row per hour-bucket × society × category.
-- Inputs  : fact_requests
-- Note    : Only build this table if the BRD / dashboard requires hourly granularity.
--           If daily is sufficient, use daily_summary.sql instead.
-- =============================================================================

CREATE TABLE IF NOT EXISTS hourly_demand (
    hour_bucket    TIMESTAMP NOT NULL,  -- truncated to the hour (e.g. 2024-01-15 09:00:00)
    society_id     INTEGER,             -- FK → dim_society
    category_id    INTEGER,             -- FK → dim_category
    request_count  INTEGER DEFAULT 0,

    PRIMARY KEY (hour_bucket, society_id, category_id)
);

-- Populate / refresh from fact_requests:
-- INSERT INTO hourly_demand
-- SELECT
--     date_trunc('hour', opened_at) AS hour_bucket,
--     society_id,
--     category_id,
--     count(*)                      AS request_count
-- FROM fact_requests
-- GROUP BY 1, 2, 3;
