"""Build the CivicPulse data warehouse tables from SQL files.

Executes SQL DDL and population scripts in dependency order against DuckDB.
Each file runs in its own transaction; failures stop execution with clear error messages.
"""

import sys
import time
from pathlib import Path

import duckdb

DB_PATH = "data/clean/civicpulse.duckdb"
SQL_DIR = Path("sql")

# Execution order enforces dependencies:
# dims are independent → fact needs staging → daily needs fact
SQL_FILES_IN_ORDER = [
    "dim_date.sql",
    "dim_category.sql",
    "dim_site.sql",
    "fact_requests.sql",
    "daily_summary.sql",
    # hourly_demand.sql is optional; uncomment to build:
    # "hourly_demand.sql",
]


def build_warehouse(db_path: str = DB_PATH, sql_dir: Path = SQL_DIR) -> list[str]:
    """Execute warehouse SQL files in dependency order.
    
    Args:
        db_path: Path to DuckDB database file
        sql_dir: Directory containing SQL files
        
    Returns:
        List of executed filenames
        
    Raises:
        FileNotFoundError: If SQL file not found
        duckdb.Error: If SQL execution fails
    """
    # Ensure database directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    
    con = duckdb.connect(db_path)
    executed = []
    
    print(f"\n{'='*60}")
    print("CivicPulse Warehouse Build")
    print(f"{'='*60}")
    print(f"Database: {db_path}")
    print(f"SQL directory: {sql_dir}")
    print(f"Files to execute: {len(SQL_FILES_IN_ORDER)}\n")
    
    for sql_file in SQL_FILES_IN_ORDER:
        file_path = sql_dir / sql_file
        
        if not file_path.exists():
            con.close()
            raise FileNotFoundError(f"SQL file not found: {file_path}")
        
        print(f"Executing: {sql_file}")
        start = time.perf_counter()
        
        try:
            # Read and execute SQL file in one transaction
            sql_content = file_path.read_text(encoding='utf-8')
            con.begin()
            con.execute(sql_content)
            con.commit()
            
            # Extract table name from filename (e.g., dim_date.sql → dim_date)
            table_name = sql_file.replace('.sql', '')
            
            # Get row count if table was created
            try:
                row_count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
                duration = time.perf_counter() - start
                print(f"  OK {table_name}: {row_count:,} rows ({duration:.2f}s)")
            except duckdb.CatalogException:
                # File might not create a table with matching name
                duration = time.perf_counter() - start
                print(f"  OK Executed ({duration:.2f}s)")
            
            executed.append(sql_file)
            
        except Exception as e:
            con.rollback()
            con.close()
            print(f"\n  FAILED: {sql_file}")
            print(f"  Error: {e}")
            raise RuntimeError(f"Warehouse build failed at {sql_file}: {e}")
    
    con.close()
    
    print(f"\n{'='*60}")
    print(f"Build complete: {len(executed)}/{len(SQL_FILES_IN_ORDER)} files executed")
    print(f"{'='*60}\n")
    
    return executed


if __name__ == "__main__":
    try:
        build_warehouse()
        sys.exit(0)
    except Exception as e:
        print(f"\nBuild failed: {e}", file=sys.stderr)
        sys.exit(1)
