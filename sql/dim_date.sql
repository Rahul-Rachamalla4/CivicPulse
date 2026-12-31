-- =============================================================================
-- dim_date.sql
-- Purpose : Calendar dimension table for date-based queries and joins.
-- Grain   : One row per calendar date in the data range.
-- Inputs  : stg_requests (raised_on, completed_on dates)
-- Note    : Pre-populated from staging dates to avoid repeated date arithmetic in queries.
-- =============================================================================

CREATE OR REPLACE TABLE dim_date (
    date_id  DATE PRIMARY KEY,
    year     INTEGER,
    month    INTEGER,   -- 1–12
    week     INTEGER,   -- ISO week number
    day      INTEGER,   -- day of month
    weekday  VARCHAR    -- e.g. 'Monday'
);

-- Populate from all distinct dates in staging
INSERT INTO dim_date
SELECT DISTINCT
    date_col AS date_id,
    EXTRACT(YEAR FROM date_col) AS year,
    EXTRACT(MONTH FROM date_col) AS month,
    EXTRACT(WEEK FROM date_col) AS week,
    EXTRACT(DAY FROM date_col) AS day,
    DAYNAME(date_col) AS weekday
FROM (
    SELECT CAST(raised_on AS DATE) AS date_col FROM stg_requests WHERE raised_on IS NOT NULL
    UNION
    SELECT CAST(completed_on AS DATE) AS date_col FROM stg_requests WHERE completed_on IS NOT NULL
) dates
ORDER BY date_id;
