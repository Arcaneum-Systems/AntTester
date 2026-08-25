"""Tests for codebase discovery and callable resolution."""

from pathlib import Path
from ant_tester.discovery import discover_codebase
from ant_tester.loader import load_test_suite_from_dict
from ant_tester.resolver import resolve_suite

SAMPLE_DIR = Path(__file__).parent.parent.parent / "examples" / "sample_project"


def test_discover_sample_project():
    registry = discover_codebase(SAMPLE_DIR)
    assert len(registry.files) >= 3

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
                        "tests": [{
                            "id": "t1",
                            "description": "add test",
                            "input": {"args": [2, 3]},
                            "golden_output": {"type": "value", "value": 5},
                        }]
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
    assert any("stats.py" in k[0] for k in resolution.untested_functions)


def test_resolve_suite_rejects_wrong_folder():
    data = {
        "files": {
            "wrong_folder/calculator.py": {
                "functions": {
                    "add": {"tests": []}
                }
            }
        }
    }
    suite = load_test_suite_from_dict(data)
    registry = discover_codebase(SAMPLE_DIR)
    resolution = resolve_suite(suite, SAMPLE_DIR, registry=registry)

    assert not resolution.is_resolved("wrong_folder/calculator.py", "add")
    reason = resolution.get_unresolved_reason("wrong_folder/calculator.py", "add")
    assert reason and "does not exist" in reason


def test_resolve_suite_rejects_path_outside_project():
    data = {
        "files": {
            "../calculator.py": {
                "functions": {
                    "add": {"tests": []}
                }
            }
        }
    }
    suite = load_test_suite_from_dict(data)
    resolution = resolve_suite(suite, SAMPLE_DIR, registry=discover_codebase(SAMPLE_DIR))

    assert not resolution.is_resolved("../calculator.py", "add")
    reason = resolution.get_unresolved_reason("../calculator.py", "add")
    assert reason and "outside project root" in reason


def test_resolve_suite_rejects_function_not_in_discovery():
    data = {
        "files": {
            "calculator.py": {
                "functions": {
                    "some_imported_or_stale_name": {"tests": []}
                }
            }
        }
    }
    suite = load_test_suite_from_dict(data)
    resolution = resolve_suite(suite, SAMPLE_DIR, registry=discover_codebase(SAMPLE_DIR))

    assert not resolution.is_resolved("calculator.py", "some_imported_or_stale_name")
    reason = resolution.get_unresolved_reason("calculator.py", "some_imported_or_stale_name")
    assert reason and "not discovered" in reason


def test_resolve_suite_unresolved_function():
    data = {
        "files": {
            "calculator.py": {
                "functions": {
                    "non_existent_fn": {
                        "tests": [{
                            "id": "t1",
                            "description": "unresolved fn",
                            "input": {"args": []},
                            "golden_output": {"type": "value", "value": None},
                        }]
                    }
                }
            }
        }
    }
    suite = load_test_suite_from_dict(data)
    resolution = resolve_suite(suite, SAMPLE_DIR, registry=discover_codebase(SAMPLE_DIR))
    assert not resolution.is_resolved("calculator.py", "non_existent_fn")
    reason = resolution.get_unresolved_reason("calculator.py", "non_existent_fn")
    assert "not discovered" in (reason or "")
