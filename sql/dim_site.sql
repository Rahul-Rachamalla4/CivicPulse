-- =============================================================================
-- dim_site.sql
-- Purpose : Society/site lookup table.
-- Grain   : One row per unique site.
-- Inputs  : stg_requests (site column)
-- Note    : Renamed from dim_society to match source data terminology (column is 'site').
--           Former name: dim_society with society_id/society_name.
--           Includes 'Unallocated' as a valid site value.
--           area column has no source data; left NULL.
-- =============================================================================

CREATE OR REPLACE TABLE dim_site (
    site_id   INTEGER PRIMARY KEY,
    site_name VARCHAR NOT NULL UNIQUE,
    area      VARCHAR  -- NULL; no source data for locality/sector
);

-- Populate with deterministic surrogate keys, including 'Unallocated'
INSERT INTO dim_site
SELECT
    ROW_NUMBER() OVER (ORDER BY site) AS site_id,
    site AS site_name,
    NULL AS area
FROM (
    SELECT DISTINCT site
    FROM stg_requests
    WHERE site IS NOT NULL
) sites
ORDER BY site;
