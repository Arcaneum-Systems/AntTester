"""Tests for test JSON schema validation and loader."""

import pytest
from ant_tester.loader import (
    SchemaValidationError,
    load_test_suite_from_dict,
    load_test_suite_from_json,
    normalize_test_data,
)


def test_valid_minimal_schema():
    data = {
        "schema_version": "1.0",
        "files": {
            "math.py": {
                "functions": {
                    "add": {
                        "tests": [
                            {
                                "id": "test_1",
                                "description": "Adds two numbers",
                                "input": {"args": [1, 2], "kwargs": {}},
                                "golden_output": {"type": "value", "value": 3},
                            }
                        ]
                    }
                }
            }
        },
    }
    suite = load_test_suite_from_dict(data)
    assert suite.schema_version == "1.0"
    assert "math.py" in suite.files
    assert len(suite.files["math.py"].functions["add"].tests) == 1


def test_flexible_compact_schema():
    """Tests ultra-simple compact JSON format (handwritten / LLM style)."""
    compact_data = {
        "calculator.py": {
            "add": [
                {
                    "description": "Simple addition",
                    "input": [5, 10],
                    "golden_output": 15,
                }
            ],
            "divide": [
                {
                    "description": "Zero division",
                    "input": [10, 0],
                    "golden_output": {"exception_type": "ZeroDivisionError"},
                }
            ],
        }
    }
    suite = load_test_suite_from_dict(compact_data)
    assert "calculator.py" in suite.files
    add_tests = suite.files["calculator.py"].functions["add"].tests
    assert len(add_tests) == 1
    assert add_tests[0].id == "add_test_1"  # Auto-generated ID
    assert add_tests[0].input.args == [5, 10]
    assert add_tests[0].golden_output.type == "value"
    assert add_tests[0].golden_output.value == 15

    div_tests = suite.files["calculator.py"].functions["divide"].tests
    assert div_tests[0].golden_output.type == "exception"
    assert div_tests[0].golden_output.exception_type == "ZeroDivisionError"


def test_valid_exception_schema():
    data = {
        "schema_version": "1.0",
        "files": {
            "calc.py": {
                "functions": {
                    "divide": {
                        "tests": [
                            {
                                "id": "zero_div",
                                "description": "Handles zero div",
                                "input": {"args": [10, 0]},
                                "golden_output": {
                                    "type": "exception",
                                    "exception_type": "ZeroDivisionError",
                                    "exception_message_contains": "division by zero",
                                },
                            }
                        ]
                    }
                }
            }
        },
    }
    suite = load_test_suite_from_dict(data)
    test_case = suite.files["calc.py"].functions["divide"].tests[0]
    assert test_case.golden_output.type == "exception"
    assert test_case.golden_output.exception_type == "ZeroDivisionError"


def test_invalid_json_syntax():
    with pytest.raises(SchemaValidationError) as excinfo:
        load_test_suite_from_json("{ invalid json ")
    assert "Malformed JSON" in str(excinfo.value)
