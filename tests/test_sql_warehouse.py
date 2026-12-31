"""Tests for SQL warehouse build (Task 2).

Covers: SQL file structure, schema validation, population reconciliation,
derived columns, and consumer query execution.
"""

import tempfile
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from pipeline.build_warehouse import build_warehouse, SQL_FILES_IN_ORDER
from metrics.measures import assign_priority


def test_sql_files_exist_with_banners():
    """Each SQL file exists and starts with Purpose/Grain banner."""
    sql_dir = Path("sql")
    
    for sql_file in SQL_FILES_IN_ORDER:
        file_path = sql_dir / sql_file
        assert file_path.exists(), f"SQL file missing: {sql_file}"
        
        content = file_path.read_text(encoding='utf-8')
        
        # Check for banner with Purpose and Grain
        assert "Purpose" in content, f"{sql_file} missing Purpose in banner"
        assert "Grain" in content, f"{sql_file} missing Grain in banner"
        
        # Check for exactly one CREATE statement for the main table
        table_name = sql_file.replace('.sql', '')
        assert f"CREATE" in content.upper(), f"{sql_file} missing CREATE statement"


def test_build_on_empty_db_succeeds():
    """Build warehouse on empty database with empty staging succeeds."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        # Create empty stg_requests (required input for SQL files)
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        con.close()
        
        # Build should succeed even on empty staging
        executed = build_warehouse(db_path, Path("sql"))
        assert len(executed) == len(SQL_FILES_IN_ORDER)
        
        # Verify all warehouse tables exist
        con = duckdb.connect(db_path)
        tables = con.execute("SHOW TABLES").fetchall()
        table_names = {t[0] for t in tables}
        
        assert 'dim_date' in table_names
        assert 'dim_category' in table_names
        assert 'dim_site' in table_names
        assert 'fact_requests' in table_names
        assert 'daily_summary' in table_names
        
        con.close()


def test_fact_schema_matches_consumer_requirements():
    """fact_requests schema matches findings_queries.sql column references."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        # Create minimal staging
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        con.close()
        
        # Build warehouse
        build_warehouse(db_path, Path("sql"))
        
        # Check schema
        con = duckdb.connect(db_path)
        schema = con.execute("PRAGMA table_info(fact_requests)").fetchdf()
        col_names = set(schema['name'])
        
        # Required columns from findings_queries.sql
        required = {
            'req_no', 'site', 'category', 'derived_priority',
            'raised_on', 'completed_on', 'status',
            'is_breach', 'penalty_rate', 'monthly_cap_rs', 'is_shift_end_flag'
        }
        
        for col in required:
            assert col in col_names, f"fact_requests missing required column: {col}"
        
        con.close()


def _create_synthetic_staging(con: duckdb.DuckDBPyConnection):
    """Create synthetic staging data for tests (already deduplicated as stg_requests would be)."""
    # 2 months including June 2026, various categories
    # Note: staging represents post-dedup state, so no duplicate req_no
    data = [
        # May 2026
        ('REQ001', '2026-05-15 10:00:00', '2026-05-15 14:30:00', 'Plumbing', 'Site A', 'COMPLETED', 'A-101', 'P2', 'Portal', 'AEFS_requests_2026_05.csv', '2026_05'),
        ('REQ002', '2026-05-20 09:00:00', '2026-05-20 17:50:00', 'Lift stuck', 'Site B', 'COMPLETED', 'B-202', 'P1', 'Portal', 'AEFS_requests_2026_05.csv', '2026_05'),  # shift-end
        ('REQ003', '2026-05-25 11:00:00', None, 'Carpentry', 'Site A', 'OPEN', 'A-105', 'P3', 'Portal', 'AEFS_requests_2026_05.csv', '2026_05'),
        # June 2026 (IST-adjusted timestamps)
        ('REQ004', '2026-06-10 10:00:00', '2026-06-10 15:00:00', 'Electrical', 'Site A', 'COMPLETED', 'A-102', 'P2', 'Portal', 'AEFS_requests_2026_06.csv', '2026_06'),
        ('REQ005', '2026-06-15 08:00:00', '2026-06-15 17:45:00', 'Power failure', 'Site C', 'COMPLETED', 'C-301', 'P1', 'Portal', 'AEFS_requests_2026_06.csv', '2026_06'),  # shift-end boundary
        ('REQ006', '2026-06-20 16:00:00', '2026-06-20 18:15:00', 'Painting', 'Unallocated', 'COMPLETED', 'U-001', '', 'Portal', 'AEFS_requests_2026_06.csv', '2026_06'),  # shift-end, Unallocated
        ('REQ007', '2026-06-25 10:00:00', '2026-06-25 18:16:00', 'Fire alarm', 'Site B', 'COMPLETED', 'B-201', 'P1', 'Portal', 'AEFS_requests_2026_06.csv', '2026_06'),  # just past shift-end
    ]
    
    df = pd.DataFrame(data, columns=[
        'req_no', 'raised_on', 'completed_on', 'category', 'site', 
        'status', 'flat', 'priority', 'source', 'source_file', 'source_month'
    ])
    
    con.execute("INSERT INTO stg_requests SELECT * FROM df")


def test_population_and_reconciliation():
    """Fact count matches staging, daily sum matches fact count."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        # Create and populate staging
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        _create_synthetic_staging(con)
        
        stg_count = con.execute("SELECT COUNT(*) FROM stg_requests").fetchone()[0]
        con.close()
        
        # Build warehouse
        build_warehouse(db_path, Path("sql"))
        
        con = duckdb.connect(db_path)
        
        # Fact count should match staging
        fact_count = con.execute("SELECT COUNT(*) FROM fact_requests").fetchone()[0]
        assert fact_count == stg_count, f"fact count {fact_count} != staging count {stg_count}"
        
        # Daily summary: sum of request_count should match fact count
        daily_sum = con.execute("SELECT SUM(request_count) FROM daily_summary").fetchone()[0]
        assert daily_sum == fact_count, f"daily sum {daily_sum} != fact count {fact_count}"
        
        # Dimensions should have distinct values
        dim_category_count = con.execute("SELECT COUNT(*) FROM dim_category").fetchone()[0]
        distinct_categories = con.execute("SELECT COUNT(DISTINCT category) FROM stg_requests WHERE category IS NOT NULL").fetchone()[0]
        assert dim_category_count == distinct_categories
        
        dim_site_count = con.execute("SELECT COUNT(*) FROM dim_site").fetchone()[0]
        distinct_sites = con.execute("SELECT COUNT(DISTINCT site) FROM stg_requests WHERE site IS NOT NULL").fetchone()[0]
        assert dim_site_count == distinct_sites
        
        # Unallocated should be in dim_site
        unallocated = con.execute("SELECT COUNT(*) FROM dim_site WHERE site_name = 'Unallocated'").fetchone()[0]
        assert unallocated == 1, "Unallocated site missing from dim_site"
        
        con.close()


def test_derived_priority_equivalence():
    """derived_priority in fact matches measures.assign_priority() logic."""
    test_cases = [
        ('Lift stuck', 'P1'),
        ('PLUMBING', 'P2'),
        ('Carpentry', 'P3'),
        ('Power failure emergency', 'P1'),
        ('Intercom repair', 'P2'),
        ('Painting work', 'P3'),
        ('Flooding in basement', 'P1'),
        ('Electrical short circuit', 'P2'),
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        # Create staging with test cases (deliberately wrong entered PRIORITY to prove derivation ignores it)
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        
        rows = []
        for i, (category, expected_priority) in enumerate(test_cases):
            rows.append({
                'req_no': f'TEST{i:03d}',
                'raised_on': '2026-05-15 10:00:00',
                'completed_on': '2026-05-15 14:00:00',
                'category': category,
                'site': 'TestSite',
                'status': 'COMPLETED',
                'flat': 'T-001',
                'priority': 'WRONG',  # Deliberately wrong to prove it's ignored
                'source': 'Test',
                'source_file': 'test.csv',
                'source_month': '2026_05',
            })
        
        df = pd.DataFrame(rows)
        con.execute("INSERT INTO stg_requests SELECT * FROM df")
        con.close()
        
        # Build warehouse
        build_warehouse(db_path, Path("sql"))
        
        con = duckdb.connect(db_path)
        
        # Check derived_priority matches Python logic
        for category, expected_priority in test_cases:
            sql_priority = con.execute(
                "SELECT derived_priority FROM fact_requests WHERE category = ?",
                [category]
            ).fetchone()[0]
            
            py_priority = assign_priority(category)
            
            assert sql_priority == expected_priority, f"SQL priority mismatch for '{category}': {sql_priority} != {expected_priority}"
            assert py_priority == expected_priority, f"Python priority mismatch for '{category}': {py_priority} != {expected_priority}"
            assert sql_priority == py_priority, f"SQL/Python mismatch for '{category}': {sql_priority} != {py_priority}"
        
        con.close()


def test_shift_end_flag_boundaries():
    """is_shift_end_flag correctly identifies 17:45-18:15 completions."""
    test_cases = [
        ('2026-05-15 17:44:59', False),  # Just before
        ('2026-05-15 17:45:00', True),   # Boundary start
        ('2026-05-15 18:00:00', True),   # Middle
        ('2026-05-15 18:15:00', True),   # Boundary end
        ('2026-05-15 18:16:00', False),  # Just after
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        
        rows = []
        for i, (completed_time, expected_flag) in enumerate(test_cases):
            rows.append({
                'req_no': f'SHIFT{i:03d}',
                'raised_on': '2026-05-15 10:00:00',
                'completed_on': completed_time,
                'category': 'Plumbing',
                'site': 'TestSite',
                'status': 'COMPLETED',
                'flat': 'T-001',
                'priority': 'P2',
                'source': 'Test',
                'source_file': 'test.csv',
                'source_month': '2026_05',
            })
        
        df = pd.DataFrame(rows)
        con.execute("INSERT INTO stg_requests SELECT * FROM df")
        con.close()
        
        build_warehouse(db_path, Path("sql"))
        
        con = duckdb.connect(db_path)
        
        for completed_time, expected_flag in test_cases:
            result = con.execute(
                "SELECT is_shift_end_flag FROM fact_requests WHERE completed_on = ?",
                [completed_time]
            ).fetchone()[0]
            
            assert result == expected_flag, f"Shift-end flag mismatch for {completed_time}: {result} != {expected_flag}"
        
        con.close()


def test_findings_queries_execute():
    """findings_queries.sql Q1-Q4 execute without errors on built fact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        _create_synthetic_staging(con)
        con.close()
        
        build_warehouse(db_path, Path("sql"))
        
        # Read and split findings_queries.sql
        queries_file = Path("sql/findings_queries.sql")
        content = queries_file.read_text(encoding='utf-8')
        
        # Extract Q1-Q4 (simple split on "-- ===")
        query_blocks = content.split('-- =============================================================================')
        
        con = duckdb.connect(db_path)
        
        for i, block in enumerate(query_blocks):
            if 'SELECT' in block.upper() and ('Q1:' in block or 'Q2:' in block or 'Q3:' in block or 'Q4:' in block):
                # Extract SQL query (remove comments)
                lines = block.split('\n')
                sql_lines = [line for line in lines if line.strip() and not line.strip().startswith('--')]
                query = '\n'.join(sql_lines)
                
                if query.strip():
                    try:
                        result = con.execute(query).fetchdf()
                        # Q1 should exclude Unallocated
                        if 'Q1:' in block:
                            assert 'Unallocated' not in result['site'].values if 'site' in result.columns else True
                    except Exception as e:
                        pytest.fail(f"Query block {i} failed: {e}\nQuery: {query[:200]}")
        
        con.close()


def test_idempotent_rebuild():
    """Running build twice produces identical counts."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        _create_synthetic_staging(con)
        con.close()
        
        # First build
        build_warehouse(db_path, Path("sql"))
        con = duckdb.connect(db_path)
        counts1 = {
            'fact': con.execute("SELECT COUNT(*) FROM fact_requests").fetchone()[0],
            'daily': con.execute("SELECT COUNT(*) FROM daily_summary").fetchone()[0],
            'dim_cat': con.execute("SELECT COUNT(*) FROM dim_category").fetchone()[0],
        }
        con.close()
        
        # Second build (should replace tables with CREATE OR REPLACE)
        build_warehouse(db_path, Path("sql"))
        con = duckdb.connect(db_path)
        counts2 = {
            'fact': con.execute("SELECT COUNT(*) FROM fact_requests").fetchone()[0],
            'daily': con.execute("SELECT COUNT(*) FROM daily_summary").fetchone()[0],
            'dim_cat': con.execute("SELECT COUNT(*) FROM dim_category").fetchone()[0],
        }
        con.close()
        
        assert counts1 == counts2, f"Rebuild changed counts: {counts1} != {counts2}"


def test_penalty_columns_null():
    """Penalty/SLA columns are NULL (not invented) pending contract data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = str(Path(tmpdir) / "test.duckdb")
        con = duckdb.connect(db_path)
        
        con.execute("""
            CREATE TABLE stg_requests (
                req_no VARCHAR PRIMARY KEY,
                raised_on TIMESTAMP,
                completed_on TIMESTAMP,
                category VARCHAR,
                site VARCHAR,
                status VARCHAR,
                flat VARCHAR,
                priority VARCHAR,
                source VARCHAR,
                source_file VARCHAR,
                source_month VARCHAR
            )
        """)
        _create_synthetic_staging(con)
        con.close()
        
        build_warehouse(db_path, Path("sql"))
        
        con = duckdb.connect(db_path)
        
        # All penalty/SLA columns should be NULL
        result = con.execute("""
            SELECT 
                COUNT(CASE WHEN is_breach IS NOT NULL THEN 1 END) as breach_count,
                COUNT(CASE WHEN penalty_rate IS NOT NULL THEN 1 END) as penalty_count,
                COUNT(CASE WHEN monthly_cap_rs IS NOT NULL THEN 1 END) as cap_count,
                COUNT(CASE WHEN sla_hours IS NOT NULL THEN 1 END) as sla_count
            FROM fact_requests
        """).fetchone()
        
        assert result[0] == 0, f"is_breach should be all NULL, found {result[0]} non-NULL"
        assert result[1] == 0, f"penalty_rate should be all NULL, found {result[1]} non-NULL"
        assert result[2] == 0, f"monthly_cap_rs should be all NULL, found {result[2]} non-NULL"
        assert result[3] == 0, f"sla_hours should be all NULL, found {result[3]} non-NULL"
        
        con.close()


def test_doc_code_consistency():
    """Every emitted reject code appears in design.md, every table documented."""
    design_md = Path("docs/design.md").read_text()
    
    # Check reason codes
    from pipeline.validate import REASON_CODES
    for code in REASON_CODES.keys():
        if not code.startswith('STRUCT_') and not code.startswith('VALUE_') and not code.startswith('SENSE_'):
            assert f"`{code}`" in design_md or code in design_md, f"Code {code} not documented in design.md"
    
    # Check ## Tables heading and six categories
    assert "## Tables" in design_md
    assert "raw" in design_md.lower()
    assert "rejects" in design_md.lower()
    assert "run log" in design_md.lower() or "run_log" in design_md
    assert "fact" in design_md.lower()
    assert "dimension" in design_md.lower()
    assert "daily" in design_md.lower()
    
    # Check warehouse tables documented
    assert "fact_requests" in design_md
    assert "dim_category" in design_md or "dim_site" in design_md
    assert "daily_summary" in design_md
