"""
run_pipeline.py
===============
One-command pipeline entry point.  Run from the project root:

    python run_pipeline.py

Week 1: prints a confirmation message and exits 0.
Week 2: will call ingest -> validate for every file in data/raw/.
Week 3: will also build SQL warehouse tables and compute metrics.
"""
import sys


def main() -> int:
    print(f"CivicPulse pipeline stub OK (Python {sys.version.split()[0]})")
    print("Next steps: ingest -> validate -> build SQL tables -> dashboard")
    return 0


if __name__ == "__main__":
    sys.exit(main())
