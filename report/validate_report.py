"""Validate that report/findings.md meets Week 4 structural requirements."""

from __future__ import annotations

import re
from pathlib import Path

REPORT_PATH = Path("report/findings.md")
MAX_CHARTS = 6
MAX_RECOMMENDATIONS = 3
REQUIRED_HEADINGS = (
    "## 1. Executive Summary",
    "## 2. Key Findings & Charts",
    "## 3. Recommendations",
    "## 4. Limitations & Open Questions",
)


def validate_report(report_path: Path = REPORT_PATH) -> list[str]:
    """Return a list of validation errors (empty list means report is valid)."""
    errors: list[str] = []

    if not report_path.exists():
        return [f"Report file not found: {report_path}"]

    text = report_path.read_text(encoding="utf-8")

    for heading in REQUIRED_HEADINGS:
        if heading not in text:
            errors.append(f"Missing required heading: {heading}")

    image_links = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
    if len(image_links) > MAX_CHARTS:
        errors.append(f"Too many charts embedded: {len(image_links)} (max {MAX_CHARTS})")

    rec_section = text.split("## 3. Recommendations", 1)[-1].split("## 4.", 1)[0]
    rec_items = re.findall(r"^\s*\d+\.\s+", rec_section, flags=re.MULTILINE)
    if len(rec_items) > MAX_RECOMMENDATIONS:
        errors.append(
            f"Too many recommendations: {len(rec_items)} (max {MAX_RECOMMENDATIONS})"
        )

    return errors


if __name__ == "__main__":
    issues = validate_report()
    if issues:
        for issue in issues:
            print(f"ERROR: {issue}")
        raise SystemExit(1)
    print(f"PASS: {REPORT_PATH} meets all Week 4 checks (headings, charts, recommendations).")