"""Tests for codebase discovery and callable resolution."""

from pathlib import Path
import pytest
from ant_tester.discovery import discover_codebase, scan_file
from ant_tester.loader import load_test_suite_from_dict
from ant_tester.resolver import resolve_suite

SAMPLE_DIR = Path(__file__).parent.parent.parent / "examples" / "sample_project"


def test_discover_sample_project():
    registry = discover_codebase(SAMPLE_DIR)
    assert len(registry.files) >= 3

    # Check calculator.py
    calc_file = registry.files.get("calculator.py")
    assert calc_file is not None
    assert "add" in calc_file.functions
    assert "divide" in calc_file.functions
    assert "square_root" in calc_file.functions

    add_meta = calc_file.functions["add"]
    assert "def add(" in add_meta.signature
    assert add_meta.line_start > 0
    assert "Adds two numbers" in (add_meta.docstring or "")


def test_resolve_suite_success():
    data = {
        "schema_version": "1.0",
        "files": {
            "calculator.py": {
                "functions": {
                    "add": {
                        "tests": [
                            {
                                "id": "t1",
                                "description": "add test",
                                "input": {"args": [2, 3]},
                                "golden_output": {"type": "value", "value": 5},
                            }
                        ]
                    }
                }
            }
        },
    }
    suite = load_test_suite_from_dict(data)
    registry = discover_codebase(SAMPLE_DIR)
    resolution = resolve_suite(suite, SAMPLE_DIR, registry=registry)

    assert resolution.is_resolved("calculator.py", "add")
    callable_obj = resolution.get_callable("calculator.py", "add")
    assert callable_obj is not None
    assert callable_obj(2, 3) == 5

    # Check untested functions detected
    assert any("stats.py" in k[0] for k in resolution.untested_functions)


def test_resolve_suite_unresolved_function():
    data = {
        "schema_version": "1.0",
        "files": {
            "calculator.py": {
                "functions": {
                    "non_existent_fn": {
                        "tests": [
                            {
                                "id": "t1",
                                "description": "unresolved fn",
                                "input": {"args": []},
                                "golden_output": {"type": "value", "value": None},
                            }
                        ]
                    }
                }
            }
        },
    }
    suite = load_test_suite_from_dict(data)
    resolution = resolve_suite(suite, SAMPLE_DIR)
    assert not resolution.is_resolved("calculator.py", "non_existent_fn")
    reason = resolution.get_unresolved_reason("calculator.py", "non_existent_fn")
    assert "not found" in (reason or "")
