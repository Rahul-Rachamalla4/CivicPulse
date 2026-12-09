-- =============================================================================
-- dimensions.sql
-- Purpose : Create all dimension (lookup) tables for the CivicPulse warehouse.
-- Grain   : One row per unique dimension member.
-- Inputs  : clean_requests (populated by pipeline/validate.py)
-- Note    : Column names are placeholders — finalise from BRD (open_questions.md Q2, Q7, Q8)
-- =============================================================================

-- Dimension: service category
-- One row per category of work (e.g. Plumbing, Electrical).
-- sla_hours_allowed comes from the contract / BRD (open_questions.md Q5).
CREATE TABLE IF NOT EXISTS dim_category (
    category_id      INTEGER PRIMARY KEY,   -- surrogate key
    category_name    VARCHAR NOT NULL,      -- exact string from the data (BRD Q7)
    sla_hours_allowed DOUBLE               -- hours within which job must close (BRD Q5)
);

-- Dimension: society
-- One row per housing society.
CREATE TABLE IF NOT EXISTS dim_society (
    society_id   INTEGER PRIMARY KEY,       -- surrogate key
    society_name VARCHAR NOT NULL,          -- exact string from the data (BRD Q8)
    area         VARCHAR                    -- locality / sector in Gurugram
);

-- Dimension: date
-- One row per calendar date in the data range.
-- Pre-populated by the pipeline so SQL queries avoid repeated date arithmetic.
CREATE TABLE IF NOT EXISTS dim_date (
    date_id  DATE PRIMARY KEY,
    year     INTEGER,
    month    INTEGER,   -- 1–12
    week     INTEGER,   -- ISO week number
    day      INTEGER,   -- day of month
    weekday  VARCHAR    -- e.g. 'Monday'
);
