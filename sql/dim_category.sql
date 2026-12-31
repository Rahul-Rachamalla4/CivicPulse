-- =============================================================================
-- dim_category.sql
-- Purpose : Service category lookup table with SLA hours placeholder.
-- Grain   : One row per unique service category.
-- Inputs  : stg_requests (category column)
-- Note    : sla_hours_allowed is NULL pending per-site contract data (see design.md R-15, Q-01).
--           Client rule: "Every site has its own contract: its own time allowed for each priority."
--           SLA is per-(site × priority), not per-category global. Do not invent values.
-- =============================================================================

CREATE OR REPLACE TABLE dim_category (
    category_id      INTEGER PRIMARY KEY,
    category_name    VARCHAR NOT NULL UNIQUE,
    sla_hours_allowed DOUBLE  -- NULL until contract data supplied
);

-- Populate with deterministic surrogate keys
INSERT INTO dim_category
SELECT
    ROW_NUMBER() OVER (ORDER BY category) AS category_id,
    category AS category_name,
    NULL AS sla_hours_allowed
FROM (
    SELECT DISTINCT category
    FROM stg_requests
    WHERE category IS NOT NULL
) categories
ORDER BY category;
