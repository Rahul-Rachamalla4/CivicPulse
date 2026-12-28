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


if __name__ == "__main__":
    paths = generate_part1_preview()
    for p in paths:
        print(f"Saved: {p}")