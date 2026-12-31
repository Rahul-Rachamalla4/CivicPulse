"""Generate charts (1-3 of max 6) for the CivicPulse Phase 1 findings report.

Each chart corresponds to a reproducible query in sql/findings_queries.sql
and saves as a PNG inside report/charts/ for embedding in report/findings.md.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Safe for headless environments & CI
import matplotlib.pyplot as plt
import pandas as pd

CHARTS_DIR = Path("report/charts")
CHARTS_DIR.mkdir(parents=True, exist_ok=True)


def plot_site_exposure(df_site: pd.DataFrame, out_path: Path = CHARTS_DIR / "01_site_exposure.png") -> Path:
    """Chart 1: Raw vs. capped penalty exposure by site (Q1)."""
    data = df_site.sort_values("capped_exposure_rs", ascending=True)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    y = range(len(data))
    ax.barh([i - 0.18 for i in y], data["raw_exposure_rs"], height=0.36, label="Raw Exposure (INR)", color="#94a3b8")
    ax.barh([i + 0.18 for i in y], data["capped_exposure_rs"], height=0.36, label="Capped Exposure (INR)", color="#1d4ed8")

    ax.set_yticks(list(y))
    ax.set_yticklabels(data["site"])
    ax.set_xlabel("Penalty Exposure (INR)")
    ax.set_title("Penalty Exposure by Site: Raw vs. Monthly-Capped (Q1)")
    ax.legend()
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_category_exposure(
    df_cat: pd.DataFrame,
    top_n: int = 8,
    out_path: Path = CHARTS_DIR / "02_category_exposure.png",
) -> Path:
    """Chart 2: Top request categories by raw penalty exposure (Q2)."""
    data = df_cat.sort_values("raw_exposure_rs", ascending=False).head(top_n).sort_values("raw_exposure_rs", ascending=True)
    labels = data["derived_priority"] + " - " + data["category"]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(labels, data["raw_exposure_rs"], color="#0f766e")
    ax.set_xlabel("Raw Penalty Exposure (INR)")
    ax.set_title(f"Top {len(data)} Categories by Raw Penalty Exposure (Q2)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_on_hold_share(df_hold: pd.DataFrame, out_path: Path = CHARTS_DIR / "03_on_hold_share.png") -> Path:
    """Chart 3: Share of requests ending ON HOLD by site (Q3)."""
    data = df_hold.sort_values("on_hold_share_pct", ascending=True)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(data["site"], data["on_hold_share_pct"], color="#d97706")
    ax.set_xlabel("Requests Ending ON HOLD (%)")
    ax.set_title("Share of Requests Ending ON HOLD by Site (Q3)")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def generate_part1_preview() -> list[Path]:
    """Quick runnable smoke test using small sample tables so charts can be verified locally."""
    df_site = pd.DataFrame(
        [
            {"site": "Aravali Heights", "raw_exposure_rs": 42000, "capped_exposure_rs": 30000},
            {"site": "Palm Court", "raw_exposure_rs": 28000, "capped_exposure_rs": 25000},
            {"site": "Greenwood Enclave", "raw_exposure_rs": 15000, "capped_exposure_rs": 15000},
        ]
    )
    df_cat = pd.DataFrame(
        [
            {"derived_priority": "P1", "category": "Lift", "raw_exposure_rs": 31000},
            {"derived_priority": "P1", "category": "Power failure", "raw_exposure_rs": 22000},
            {"derived_priority": "P2", "category": "Plumbing", "raw_exposure_rs": 18000},
            {"derived_priority": "P2", "category": "Electrical", "raw_exposure_rs": 14000},
        ]
    )
    df_hold = pd.DataFrame(
        [
            {"site": "Aravali Heights", "on_hold_share_pct": 12.4},
            {"site": "Palm Court", "on_hold_share_pct": 8.1},
            {"site": "Greenwood Enclave", "on_hold_share_pct": 4.5},
        ]
    )
    return [
        plot_site_exposure(df_site),
        plot_category_exposure(df_cat),
        plot_on_hold_share(df_hold),
    ]

def plot_shift_end_comparison(
    df_shift: pd.DataFrame,
    out_path: Path = CHARTS_DIR / "04_shift_end_split.png",
) -> Path:
    """Chart 4: Completed breaches with vs. without shift-end (17:45-18:15) flag (Q4)."""
    data = df_shift.sort_values("breaches_all_completed", ascending=True)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    y = range(len(data))
    ax.barh([i - 0.18 for i in y], data["breaches_all_completed"], height=0.36, label="All Completed Breaches", color="#dc2626")
    ax.barh([i + 0.18 for i in y], data["breaches_excl_shift_end"], height=0.36, label="Excl. Shift-End (17:45-18:15)", color="#2563eb")

    ax.set_yticks(list(y))
    ax.set_yticklabels(data["site"])
    ax.set_xlabel("Breach Count")
    ax.set_title("Breaches With vs. Without Shift-End Batch Closures (Q4)")
    ax.legend()
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_june_vs_may_hours(
    df_hours: pd.DataFrame,
    out_path: Path = CHARTS_DIR / "05_june_vs_may_hours.png",
) -> Path:
    """Chart 5: Hourly request volume comparison verifying June UTC->IST (+5h30m) fix."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(df_hours["hour"], df_hours["may_count"], marker="o", label="May (IST baseline)", color="#0f766e")
    ax.plot(df_hours["hour"], df_hours["june_count"], marker="s", label="June (after +5h30m fix)", color="#7c3aed")

    ax.set_xlabel("Hour of Day (IST)")
    ax.set_ylabel("Requests Raised")
    ax.set_title("Hourly Request Profile: May vs. June (UTC to IST Check)")
    ax.set_xticks(range(0, 24, 2))
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_monthly_exposure_trend(
    df_monthly: pd.DataFrame,
    out_path: Path = CHARTS_DIR / "06_monthly_exposure_trend.png",
) -> Path:
    """Chart 6: Monthly capped penalty exposure trend across sites."""
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(df_monthly["month"], df_monthly["capped_exposure_rs"], marker="o", linewidth=2, color="#1d4ed8")
    ax.fill_between(df_monthly["month"], df_monthly["capped_exposure_rs"], alpha=0.12, color="#1d4ed8")

    ax.set_xlabel("Month")
    ax.set_ylabel("Capped Penalty Exposure (INR)")
    ax.set_title("Monthly Capped Penalty Exposure Trend")
    ax.tick_params(axis="x", rotation=30)
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path

def generate_all_charts_preview() -> list[Path]:
    """Generate all 6 preview charts locally so formatting can be verified."""
    paths = generate_part1_preview()

    df_shift = pd.DataFrame(
        [
            {"site": "Aravali Heights", "breaches_all_completed": 48, "breaches_excl_shift_end": 39},
            {"site": "Palm Court", "breaches_all_completed": 31, "breaches_excl_shift_end": 26},
            {"site": "Greenwood Enclave", "breaches_all_completed": 19, "breaches_excl_shift_end": 17},
        ]
    )
    df_hours = pd.DataFrame(
        {
            "hour": [8, 9, 10, 12, 14, 16, 18, 20],
            "may_count": [12, 45, 52, 38, 41, 36, 28, 9],
            "june_count": [11, 44, 50, 39, 43, 35, 27, 10],
        }
    )
    df_monthly = pd.DataFrame(
        {
            "month": ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08"],
            "capped_exposure_rs": [24000, 27500, 29000, 26500, 30000],
        }
    )

    paths.extend(
        [
            plot_shift_end_comparison(df_shift),
            plot_june_vs_may_hours(df_hours),
            plot_monthly_exposure_trend(df_monthly),
        ]
    )
    return paths


if __name__ == "__main__":
    for p in generate_all_charts_preview():
        print(f"Saved: {p}")