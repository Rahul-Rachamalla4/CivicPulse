import pandas as pd

from metrics.measures import (
    assign_priority,
    compute_median_time_to_close,
    compute_open_backlog,
    compute_p90_time_to_close,
    compute_share_within_sla,
    compute_volume,
    flag_shift_end,
)


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            # Completed in 2h, SLA 4h -> within SLA
            {
                "req_no": "R1",
                "raised_on": "2026-08-10 09:00:00",
                "completed_on": "2026-08-10 11:00:00",
                "status": "COMPLETED",
                "site": "Aravali Heights",
                "category": "Plumbing",
                "sla_hours": 4.0,
            },
            # Completed in 4h, SLA 4h -> within SLA
            {
                "req_no": "R2",
                "raised_on": "2026-08-10 10:00:00",
                "completed_on": "2026-08-10 14:00:00",
                "status": "COMPLETED",
                "site": "Aravali Heights",
                "category": "Electrical",
                "sla_hours": 4.0,
            },
            # Completed in 10h, SLA 4h -> breach, also shift-end (18:00)
            {
                "req_no": "R3",
                "raised_on": "2026-08-10 08:00:00",
                "completed_on": "2026-08-10 18:00:00",
                "status": "COMPLETED",
                "site": "Palm Court",
                "category": "Lift stuck",
                "sla_hours": 4.0,
            },
            # Open backlog
            {
                "req_no": "R4",
                "raised_on": "2026-08-10 12:00:00",
                "completed_on": None,
                "status": "OPEN",
                "site": "Palm Court",
                "category": "Carpentry",
                "sla_hours": 24.0,
            },
            # On hold backlog
            {
                "req_no": "R5",
                "raised_on": "2026-08-10 13:00:00",
                "completed_on": None,
                "status": "ON HOLD",
                "site": "Aravali Heights",
                "category": "Painting",
                "sla_hours": 24.0,
            },
        ]
    )


def test_five_core_measures():
    df = _sample_df()
    # Closed durations: [2.0, 4.0, 10.0]
    assert compute_volume(df) == 5
    assert compute_median_time_to_close(df) == 4.0
    assert compute_p90_time_to_close(df) == 8.8
    assert compute_open_backlog(df) == 2
    # 2 of 3 completed rows are within SLA -> 66.7%
    assert compute_share_within_sla(df) == 66.7


def test_priority_mapping():
    assert assign_priority("Lift stuck") == "P1"
    assert assign_priority("PLUMBING") == "P2"
    assert assign_priority("Carpentry") == "P3"


def test_shift_end_flag():
    s = pd.Series(["2026-08-10 11:00:00", "2026-08-10 18:00:00", "2026-08-10 18:15:00"])
    assert flag_shift_end(s).tolist() == [False, True, True]