-- =============================================================================
-- facts.sql
-- Purpose : Create the central fact table for service requests.
-- Grain   : One row per service request (one job raised by a society).
-- Inputs  : clean_requests, dim_category, dim_society, dim_date
-- Note    : Column names are placeholders — finalise from BRD (open_questions.md Q2–Q4)
-- =============================================================================

CREATE TABLE IF NOT EXISTS fact_requests (
    -- Business key (source system request ID — BRD Q3)
    request_id          VARCHAR NOT NULL,

    -- Foreign keys to dimensions
    category_id         INTEGER,            -- FK → dim_category
    society_id          INTEGER,            -- FK → dim_society
    opened_date_id      DATE,               -- FK → dim_date (opened date)
    closed_date_id      DATE,               -- FK → dim_date (closed date, NULL if open)

    -- Raw timestamps (kept for time-to-close calculation)
    opened_at           TIMESTAMP NOT NULL, -- BRD Q4
    closed_at           TIMESTAMP,          -- BRD Q4; NULL = still open

    -- Computed at load time
    hours_to_close      DOUBLE,             -- (closed_at - opened_at) in hours; NULL if open
    is_within_sla       BOOLEAN,            -- hours_to_close <= dim_category.sla_hours_allowed

    -- Audit columns
    _source_file        VARCHAR,            -- which monthly file this row came from
    _file_hash          VARCHAR             -- SHA-256 of that file
);
