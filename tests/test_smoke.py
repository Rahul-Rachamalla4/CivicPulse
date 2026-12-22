import subprocess
import sys
import duckdb
from pipeline.ingest import ingest


def test_python_version():
    assert sys.version_info >= (3, 11)


def test_pipeline_stub_exits_zero():
    r = subprocess.run([sys.executable, "run_pipeline.py"], capture_output=True, text=True)
    assert r.returncode == 0 and "stub OK" in r.stdout


def test_pipeline_stub_prints_original_output():
    """Verify python run_pipeline.py with no args still prints original two lines"""
    r = subprocess.run([sys.executable, "run_pipeline.py"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "stub OK" in r.stdout
    assert "Next steps:" in r.stdout


def test_loading_twice_changes_nothing(tmp_path):
    f = tmp_path / "m.csv"
    f.write_text("id,val\n1,a\n2,b\n3,c\n")
    db = str(tmp_path / "t.duckdb")
    assert ingest(str(f), db) == "loaded"
    assert ingest(str(f), db) == "skipped"
    con = duckdb.connect(db)
    assert con.execute("select count(*) from raw_requests").fetchone()[0] == 3
    rr, rl, rq = con.execute("select rows_read, rows_loaded, rows_quarantined from run_log").fetchone()
    assert rr == rl + rq
