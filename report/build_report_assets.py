"""One-command runner to rebuild all Week 4 charts and validate findings.md."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from report import generate_charts
from report.validate_report import REPORT_PATH, validate_report


def build_and_validate() -> int:
    """Generate all 6 report charts and validate report/findings.md."""
    print("1/2 Generating Week 4 PNG charts...")
    outputs = generate_charts.generate_all_charts_preview()
    print(f"    Generated {len(outputs)} chart(s) in {generate_charts.CHARTS_DIR}")

    print(f"2/2 Validating {REPORT_PATH}...")
    errors = validate_report(REPORT_PATH)
    if errors:
        for err in errors:
            print(f"    ERROR: {err}")
        return 1

    print("PASS: All Week 4 report assets built and validated successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(build_and_validate())