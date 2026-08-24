"""Tests for suite runner orchestrator."""

from pathlib import Path
import pytest
from ant_tester.models import TestStatus
from ant_tester.runner import run_suite

ROOT_DIR = Path(__file__).parent.parent.parent
SAMPLE_PROJECT = ROOT_DIR / "examples" / "sample_project"
SAMPLE_TESTS = ROOT_DIR / "examples" / "sample_tests.json"


def test_run_sample_suite():
    result = run_suite(SAMPLE_PROJECT, SAMPLE_TESTS)

    assert result.project_name == "sample_project"
    assert result.summary.total_tests > 0
    assert result.summary.passed > 0
    # In sample_tests.json we intentionally included 1 failing test and 1 unresolved test
    assert result.summary.failed == 1
    assert result.summary.unresolved == 1

    # Check file results
    assert "calculator.py" in result.files
    calc_res = result.files["calculator.py"]
    assert "add" in calc_res.functions
    assert calc_res.functions["add"].status == TestStatus.PASS


def test_run_suite_filtered_function():
    result = run_suite(
        SAMPLE_PROJECT,
        SAMPLE_TESTS,
        filter_file="calculator.py",
        filter_function="add",
    )
    assert len(result.files) == 1
    calc_res = result.files["calculator.py"]
    assert list(calc_res.functions.keys()) == ["add"]
    assert calc_res.functions["add"].status == TestStatus.PASS
    assert result.summary.total_tests == 3
    assert result.summary.passed == 3
    assert result.summary.failed == 0
