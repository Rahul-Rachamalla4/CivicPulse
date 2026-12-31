-- =============================================================================
-- fact_requests.sql
-- Purpose : Central fact table for AEFS service requests.
-- Grain   : One row per service request (unique req_no).
-- Inputs  : stg_requests
-- Note    : Schema aligned with consumers (findings_queries.sql, measures.py, generate_charts.py).
--           derived_priority computed via SQL CASE mirroring metrics/measures.py::assign_priority().
--           is_shift_end_flag: TRUE if completed_on between 17:45–18:15 (shift-end batch closures).
--           Penalty/SLA columns (is_breach, penalty_rate, monthly_cap_rs, sla_hours) are NULL
--           pending per-site contract data (see design.md Q-01, Q-02). Do not invent values.
-- =============================================================================

CREATE OR REPLACE TABLE fact_requests (
    req_no            VARCHAR,
    site              VARCHAR,
    category          VARCHAR,
    derived_priority  VARCHAR,     -- P1/P2/P3 from category substring match
    raised_on         TIMESTAMP,
    completed_on      TIMESTAMP,
    status            VARCHAR,
    source            VARCHAR,
    flat              VARCHAR,
    priority          VARCHAR,     -- entered priority (not used for SLA; kept for audit)
    source_file       VARCHAR,
    source_month      VARCHAR,
    is_shift_end_flag BOOLEAN,     -- TRUE if completed 17:45–18:15
    is_breach         BOOLEAN,     -- NULL until contract data
    penalty_rate      DOUBLE,      -- NULL until contract data
    monthly_cap_rs    DOUBLE,      -- NULL until contract data
    sla_hours         DOUBLE       -- NULL until contract data
);

-- Populate from staging
INSERT INTO fact_requests
SELECT
    req_no,
    site,
    category,
    -- derived_priority: mirror metrics/measures.py::assign_priority()
    -- P1_CATEGORIES = {lift, flooding, power failure, fire alarm}
    -- P2_CATEGORIES = {plumbing, electrical, intercom}
    CASE
        WHEN LOWER(category) LIKE '%lift%' 
          OR LOWER(category) LIKE '%flooding%' 
          OR LOWER(category) LIKE '%power failure%' 
          OR LOWER(category) LIKE '%fire alarm%' THEN 'P1'
        WHEN LOWER(category) LIKE '%plumbing%' 
          OR LOWER(category) LIKE '%electrical%' 
          OR LOWER(category) LIKE '%intercom%' THEN 'P2'
        ELSE 'P3'
    END AS derived_priority,
    raised_on,
    completed_on,
    status,
    source,
    flat,
    priority,
    source_file,
    source_month,
    -- is_shift_end_flag: TRUE if completed between 17:45–18:15 inclusive
    CASE
        WHEN completed_on IS NOT NULL 
         AND EXTRACT(HOUR FROM completed_on) * 60 + EXTRACT(MINUTE FROM completed_on) >= 17 * 60 + 45
         AND EXTRACT(HOUR FROM completed_on) * 60 + EXTRACT(MINUTE FROM completed_on) <= 18 * 60 + 15
        THEN TRUE
        ELSE FALSE
    END AS is_shift_end_flag,
    -- Penalty/SLA columns: NULL pending contract data
    NULL AS is_breach,
    NULL AS penalty_rate,
    NULL AS monthly_cap_rs,
    NULL AS sla_hours
FROM stg_requests;
