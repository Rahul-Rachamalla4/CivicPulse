"""
run_pipeline.py
===============
Top-level one-command entry point.  Run from the project root:

    python run_pipeline.py           # full pipeline stub
    python -m pipeline.run_all       # same thing via module

Week 1: prints a confirmation message and exits 0.
Week 2: will call ingest -> validate for every file in data/raw/.
Week 3: will also build SQL warehouse tables and compute metrics.
"""
import sys
from pipeline.run_all import main

if __name__ == "__main__":
    sys.exit(main())
