"""
run_pipeline.py
===============
One-command pipeline entry point.  Run from the project root:

    python run_pipeline.py

Week 1: prints a confirmation message and exits 0.
Week 2: will call ingest -> validate for every file in data/raw/.
Week 3: will also build SQL warehouse tables and compute metrics.
"""
import argparse
import sys
from pathlib import Path

from pipeline.ingest import ingest_aefs
from pipeline.build_warehouse import build_warehouse


def main() -> int:
    print(f"CivicPulse pipeline stub OK (Python {sys.version.split()[0]})")
    print("Next steps: ingest -> validate -> build SQL tables -> dashboard")
    return 0


def run_ingest(args: argparse.Namespace) -> int:
    """Run the AEFS ingest process."""
    # Find the first monthly file if not specified
    if args.file is None:
        raw_dir = Path("data/raw")
        candidates = sorted(raw_dir.glob("AEFS_requests_20??_??.csv"))
        if not candidates:
            print("ERROR: No AEFS monthly file found in data/raw/", file=sys.stderr)
            return 1
        args.file = str(candidates[0])
    
    try:
        ingest_aefs(args.file, args.db)
        return 0
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


def run_build(args: argparse.Namespace) -> int:
    """Build the SQL warehouse tables."""
    try:
        build_warehouse(args.db, Path(args.sql_dir))
        return 0
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CivicPulse pipeline")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # ingest subcommand
    ingest_parser = subparsers.add_parser("ingest", help="Load AEFS monthly file into DuckDB")
    ingest_parser.add_argument("--file", type=str, help="Path to AEFS CSV file (default: first monthly file in data/raw/)")
    ingest_parser.add_argument("--db", type=str, default="data/clean/civicpulse.duckdb", help="Path to DuckDB database")
    
    # build subcommand
    build_parser = subparsers.add_parser("build", help="Build SQL warehouse tables from sql/ directory")
    build_parser.add_argument("--db", type=str, default="data/clean/civicpulse.duckdb", help="Path to DuckDB database")
    build_parser.add_argument("--sql-dir", type=str, default="sql", help="Directory containing SQL files")
    
    args = parser.parse_args()
    
    if args.command == "ingest":
        sys.exit(run_ingest(args))
    elif args.command == "build":
        sys.exit(run_build(args))
    elif args.command is None:
        # No subcommand: run the original stub
        sys.exit(main())
    else:
        parser.print_help()
        sys.exit(1)
