"""
tests/test_pipeline.py
======================
Unit tests for the pipeline and metrics layer.

Week 1: only stub-level tests (validate returns 0, Python version).
Week 2: column-level ingest and validation tests added once BRD arrives.
Week 3: metric function tests added when metrics/metrics.py is implemented.

All tests use synthetic data only — never real client files.
"""
from pipeline.validate import validate


def test_validate_returns_zero():
    """validate() must return 0 (success) until real rules are wired in Week 2."""
    assert validate() == 0
