"""Row checks. A failing row is set aside with a reason code - never dropped, never silently fixed.
Skeleton: real rules come from the client's BRD (Week 2)."""

from typing import Tuple
import pandas as pd

REASON_CODES = {
    "missing_req_no": "Request number is blank, so the row has no business key.",
    "bad_raised_on": "Raised-on is blank or matches none of the three accepted timestamp formats.",
    "bad_completed_on": "Completed-on is present but matches none of the three accepted timestamp formats.",
    "completed_before_raised": "Completion timestamp is earlier than the raised timestamp.",
    "duplicate_req_no": "Same request number appears again in this file; first occurrence kept.",
    # Retired skeleton codes (never emitted):
    # "STRUCT_MISSING": "required field is empty",
    # "VALUE_INVALID": "value not in allowed list / wrong type",
    # "SENSE_DATES": "closed date is before opened date",
}


def parse_aefs_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """Parse RAISED_ON and COMPLETED_ON with explicit formats.
    
    Returns a copy with parsed timestamps and _bad_raised_on/_bad_completed_on flags.
    """
    df = df.copy()
    df["_bad_raised_on"] = False
    df["_bad_completed_on"] = False
    
    # Try three day-first formats in order
    formats = ["%d-%m-%Y %H:%M", "%d/%m/%y %I:%M %p", "%Y-%m-%dT%H:%M:%S"]
    
    # Parse RAISED_ON
    df["raised_ts"] = pd.NaT
    for fmt in formats:
        mask = df["raised_ts"].isna()
        df.loc[mask, "raised_ts"] = pd.to_datetime(df.loc[mask, "RAISED_ON"], format=fmt, errors="coerce")
    df["_bad_raised_on"] = df["raised_ts"].isna()
    
    # Parse COMPLETED_ON (blank is valid)
    df["completed_ts"] = pd.NaT
    for fmt in formats:
        mask = df["completed_ts"].isna() & (df["COMPLETED_ON"] != "")
        df.loc[mask, "completed_ts"] = pd.to_datetime(df.loc[mask, "COMPLETED_ON"], format=fmt, errors="coerce")
    # Flag non-blank but unparseable
    df["_bad_completed_on"] = (df["COMPLETED_ON"] != "") & df["completed_ts"].isna()
    
    return df


def validate_aefs(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split AEFS rows into loaded vs set_aside.
    
    Returns:
        (loaded_df, set_aside_df)
        set_aside_df has original columns + reject_reason
    """
    # Check for expected columns
    expected_cols = ["REQ_NO", "RAISED_ON", "COMPLETED_ON", "CATEGORY", "SITE", 
                     "STATUS", "SOURCE", "RESIDENT", "MOBILE", "FLAT", "PRIORITY"]
    missing = set(expected_cols) - set(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns: {missing}")
    
    df = df.copy()
    
    # Standardize: strip whitespace, upper-case STATUS, blank PRIORITY -> None
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].str.strip()
    df["STATUS"] = df["STATUS"].str.upper()
    df.loc[df["PRIORITY"] == "", "PRIORITY"] = None
    
    # Parse timestamps
    df = parse_aefs_timestamps(df)
    
    # Apply rejection rules in order (first match wins)
    df["reject_reason"] = ""
    
    # 1. missing_req_no
    mask = df["REQ_NO"] == ""
    df.loc[mask, "reject_reason"] = "missing_req_no"
    
    # 2. bad_raised_on
    mask = (df["reject_reason"] == "") & df["_bad_raised_on"]
    df.loc[mask, "reject_reason"] = "bad_raised_on"
    
    # 3. bad_completed_on (non-blank but unparseable)
    mask = (df["reject_reason"] == "") & df["_bad_completed_on"]
    df.loc[mask, "reject_reason"] = "bad_completed_on"
    
    # 4. completed_before_raised
    mask = (df["reject_reason"] == "") & (~df["completed_ts"].isna()) & (df["completed_ts"] < df["raised_ts"])
    df.loc[mask, "reject_reason"] = "completed_before_raised"
    
    # 5. duplicate_req_no (keep first occurrence among otherwise valid rows)
    valid_so_far = df[df["reject_reason"] == ""].copy()
    duplicates = valid_so_far[valid_so_far.duplicated(subset=["REQ_NO"], keep="first")]
    df.loc[duplicates.index, "reject_reason"] = "duplicate_req_no"
    
    # Split
    loaded = df[df["reject_reason"] == ""].copy()
    set_aside = df[df["reject_reason"] != ""].copy()
    
    # Keep only needed columns in loaded
    loaded = loaded[["REQ_NO", "raised_ts", "completed_ts", "CATEGORY", "SITE", 
                    "STATUS", "SOURCE", "RESIDENT", "MOBILE", "FLAT", "PRIORITY"]]
    loaded.columns = ["req_no", "raised_ts", "completed_ts", "category", "site", 
                     "status", "source", "resident", "mobile", "flat", "priority"]
    
    # Keep original columns + reject_reason in set_aside
    set_aside = set_aside[expected_cols + ["reject_reason"]]
    
    return loaded, set_aside


def validate() -> int:
    print("validate stub: rules will be added in Week 2")
    return 0


if __name__ == "__main__":
    raise SystemExit(validate())
