"""Core service measures for CivicPulse (Aravali Estates).

All five Phase 1 measures are defined once in this module so the
dashboard, statements, and findings report share identical numbers.
"""

from __future__ import annotations

import pandas as pd

# Client-confirmed category-to-priority mapping (ignore entered PRIORITY column)
P1_CATEGORIES = {"lift", "flooding", "power failure", "fire alarm"}
P2_CATEGORIES = {"plumbing", "electrical", "intercom"}


def assign_priority(category: str) -> str:
    """Map a request category string to P1, P2, or P3."""
    if not isinstance(category, str):
        return "P3"
    cat = category.strip().lower()
    if any(k in cat for k in P1_CATEGORIES):
        return "P1"
    if any(k in cat for k in P2_CATEGORIES):
        return "P2"
    return "P3"


def flag_shift_end(completed_on: pd.Series) -> pd.Series:
    """Return True for rows completed between 17:45 and 18:15 (shift-end batching)."""
    ts = pd.to_datetime(completed_on, errors="coerce")
    minutes = ts.dt.hour * 60 + ts.dt.minute
    return (minutes >= 17 * 60 + 45) & (minutes <= 18 * 60 + 15)


def _time_to_close_hours(df: pd.DataFrame) -> pd.Series:
    """Compute non-negative time to close in hours for COMPLETED requests."""
    status = df["status"].astype(str).str.strip().str.upper()
    raised = pd.to_datetime(df["raised_on"], errors="coerce")
    completed = pd.to_datetime(df["completed_on"], errors="coerce")
    hours = (completed - raised).dt.total_seconds() / 3600.0
    valid = (status == "COMPLETED") & raised.notna() & completed.notna() & (hours >= 0)
    return hours.where(valid).dropna()


def compute_volume(df: pd.DataFrame) -> int:
    """Return total number of service requests in the filtered dataset."""
    return int(len(df))


def compute_median_time_to_close(df: pd.DataFrame) -> float:
    """Return median time to close in hours for completed requests."""
    hours = _time_to_close_hours(df)
    if hours.empty:
        return 0.0
    return round(float(hours.median()), 2)


def compute_p90_time_to_close(df: pd.DataFrame) -> float:
    """Return 90th percentile time to close in hours for completed requests."""
    hours = _time_to_close_hours(df)
    if hours.empty:
        return 0.0
    return round(float(hours.quantile(0.90)), 2)


def compute_open_backlog(df: pd.DataFrame) -> int:
    """Return count of requests currently not closed (OPEN or ON HOLD)."""
    if df.empty:
        return 0
    status = df["status"].astype(str).str.strip().str.upper()
    return int(status.isin({"OPEN", "ON HOLD"}).sum())


def compute_share_within_sla(
    df: pd.DataFrame,
    sla_hours_col: str = "sla_hours",
    restated_site_name: str | None = None,
) -> float:
    """Return percentage (0.0-100.0, 1 decimal) of completed requests closed within SLA.

    If restated_site_name is provided (Week 3 Change Request), rows for that site
    whose status ended ON HOLD are excluded from the denominator. The official
    baseline calculation leaves restated_site_name as None.
    """
    if df.empty or sla_hours_col not in df.columns:
        return 0.0

    work = df.copy()
    status = work["status"].astype(str).str.strip().str.upper()

    if restated_site_name and "site" in work.columns:
        is_target_site = work["site"].astype(str).str.strip() == restated_site_name.strip()
        work = work[~(is_target_site & (status == "ON HOLD"))]
        status = work["status"].astype(str).str.strip().str.upper()

    raised = pd.to_datetime(work["raised_on"], errors="coerce")
    completed = pd.to_datetime(work["completed_on"], errors="coerce")
    hours = (completed - raised).dt.total_seconds() / 3600.0
    sla = pd.to_numeric(work[sla_hours_col], errors="coerce")

    eligible = (status == "COMPLETED") & raised.notna() & completed.notna() & sla.notna() & (hours >= 0)
    if not eligible.any():
        return 0.0

    within = (hours[eligible] <= sla[eligible]).sum()
    return round(float((within / eligible.sum()) * 100.0), 1)