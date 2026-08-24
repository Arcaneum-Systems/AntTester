"""Tests for the LLM Markdown report exporter."""

from pathlib import Path
import pytest
from ant_tester.exporter import export_suite_to_markdown
from ant_tester.runner import run_suite

ROOT_DIR = Path(__file__).parent.parent.parent
SAMPLE_PROJECT = ROOT_DIR / "examples" / "sample_project"
SAMPLE_TESTS = ROOT_DIR / "examples" / "sample_tests.json"


def test_export_suite_to_markdown_structure():
    result = run_suite(SAMPLE_PROJECT, SAMPLE_TESTS)
    md = export_suite_to_markdown(result)

    # 1. Header & Summary
    assert "# Ant Tester — Test Report" in md
    assert "## Project" in md
    assert "**Project:** sample_project" in md
    assert "### Suite Summary" in md
    assert "- **Total Tests:**" in md

    # 2. Files & Functions
    assert "# Files" in md
    assert "## `calculator.py`" in md
    assert "### Function: `add`" in md
    assert "#### Function Source" in md
    assert "def add(" in md

    # 3. Test Cases
    assert "##### Test: `add_integers`" in md
    assert "**Purpose**" in md
    assert "**Input**" in md
    assert "**Golden Output**" in md
    assert "**Actual Output**" in md
    assert "**Status**" in md
    assert "PASS" in md

    # 4. Failed test mismatch
    assert "##### Test: `palindrome_failing_demo`" in md
    assert "**Status**\n\nFAIL" in md
    assert "**Mismatch**" in md

    # 5. Untested function
    assert "### Function: `variance`" in md
    assert "No tests defined." in md


def test_export_scoped_file_and_function():
    result = run_suite(SAMPLE_PROJECT, SAMPLE_TESTS)

    # Export single file
    file_md = export_suite_to_markdown(result, file_filter="calculator.py")
    assert "## `calculator.py`" in file_md
    assert "## `string_utils.py`" not in file_md

    # Export single function
    func_md = export_suite_to_markdown(result, file_filter="calculator.py", function_filter="divide")
    assert "### Function: `divide`" in func_md
    assert "### Function: `add`" not in func_md
