"""Test suite loader, normalization, and schema validation module."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple
from pydantic import ValidationError

from ant_tester.schema import TestSuiteSchema


class SchemaValidationError(Exception):
    """Raised when the Test JSON schema validation fails with formatted error details."""

    def __init__(self, errors: List[str], raw_errors: List[Dict[str, Any]]):
        self.errors = errors
        self.raw_errors = raw_errors
        message = "Test JSON failed schema validation:\n" + "\n".join(f"  • {e}" for e in errors)
        super().__init__(message)


def _format_validation_error(err: Dict[str, Any]) -> str:
    """Formats a Pydantic validation error dict into a friendly human-readable message."""
    loc = " -> ".join(str(item) for item in err.get("loc", []))
    msg = err.get("msg", "Invalid value")
    err_type = err.get("type", "")
    return f"At '{loc}': {msg} (type: {err_type})"


def _normalize_test_case(raw_test: Any, func_name: str, index: int) -> Dict[str, Any]:
    """Normalizes various flexible test case shapes into a standardized dictionary."""
    if not isinstance(raw_test, dict):
        raise ValueError(f"Test case #{index + 1} for '{func_name}' must be an object/dict, got {type(raw_test).__name__}")

    normalized: Dict[str, Any] = {}

    # 1. Test ID
    test_id = raw_test.get("id")
    if not test_id or not str(test_id).strip():
        normalized["id"] = f"{func_name}_test_{index + 1}"
    else:
        normalized["id"] = str(test_id).strip()

    # 2. Description
    desc = raw_test.get("description")
    if not desc or not str(desc).strip():
        normalized["description"] = f"Tests {func_name}()"
    else:
        normalized["description"] = str(desc).strip()

    # 3. Input args & kwargs
    raw_input = raw_test.get("input")
    if raw_input is None:
        normalized["input"] = {"args": [], "kwargs": {}}
    elif isinstance(raw_input, list):
        normalized["input"] = {"args": raw_input, "kwargs": {}}
    elif isinstance(raw_input, dict):
        if "args" in raw_input or "kwargs" in raw_input:
            normalized["input"] = {
                "args": raw_input.get("args", []),
                "kwargs": raw_input.get("kwargs", {}),
            }
        else:
            # Treat entire dict as keyword arguments
            normalized["input"] = {"args": [], "kwargs": raw_input}
    else:
        # Single scalar positional argument
        normalized["input"] = {"args": [raw_input], "kwargs": {}}

    # 4. Golden Output
    if "golden_output" in raw_test:
        raw_golden = raw_test["golden_output"]
    elif "expected_output" in raw_test:
        raw_golden = raw_test["expected_output"]
    elif "expected" in raw_test:
        raw_golden = raw_test["expected"]
    elif "output" in raw_test:
        raw_golden = raw_test["output"]
    else:
        raw_golden = None

    if isinstance(raw_golden, dict) and "type" in raw_golden:
        # Standard shape
        normalized["golden_output"] = raw_golden
    elif isinstance(raw_golden, dict) and ("exception" in raw_golden or "exception_type" in raw_golden):
        # Exception shorthand e.g. {"exception_type": "ValueError"}
        normalized["golden_output"] = {
            "type": "exception",
            "exception_type": raw_golden.get("exception_type") or raw_golden.get("exception"),
            "exception_message_contains": raw_golden.get("exception_message_contains"),
        }
    else:
        # Raw value
        normalized["golden_output"] = {
            "type": "value",
            "value": raw_golden,
        }

    # Optional fields
    if "float_tolerance" in raw_test:
        normalized["float_tolerance"] = raw_test["float_tolerance"]
    if "timeout_seconds" in raw_test:
        normalized["timeout_seconds"] = raw_test["timeout_seconds"]
    if "tags" in raw_test:
        normalized["tags"] = raw_test["tags"]

    return normalized


def normalize_test_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalizes flexible user test JSON into the standard TestSuiteSchema shape."""
    if not isinstance(data, dict):
        raise ValueError("Root JSON element must be an object/dict.")

    normalized: Dict[str, Any] = {
        "schema_version": data.get("schema_version", "1.0"),
        "project": data.get("project", {"name": "project", "root": "."}),
        "files": {},
    }

    # Check if files is wrapped in "files" or is direct top-level dict
    raw_files = data.get("files", data)

    for file_key, file_val in raw_files.items():
        if file_key in ("schema_version", "project"):
            continue
        if not isinstance(file_val, dict):
            continue

        normalized_file: Dict[str, Any] = {"functions": {}}

        # Check if functions is wrapped in "functions" or is direct dict
        raw_functions = file_val.get("functions", file_val)

        for func_key, func_val in raw_functions.items():
            if not isinstance(func_val, (dict, list)):
                continue

            raw_tests: List[Any] = []
            if isinstance(func_val, list):
                raw_tests = func_val
            elif isinstance(func_val, dict):
                raw_tests = func_val.get("tests", [])

            normalized_tests = [
                _normalize_test_case(t, func_key, idx) for idx, t in enumerate(raw_tests)
            ]

            normalized_file["functions"][func_key] = {"tests": normalized_tests}

        normalized["files"][file_key] = normalized_file

    return normalized


def load_test_suite_from_dict(data: Dict[str, Any]) -> TestSuiteSchema:
    """Normalizes and validates raw dictionary data against the TestSuiteSchema."""
    try:
        normalized_data = normalize_test_data(data)
        return TestSuiteSchema.model_validate(normalized_data)
    except ValidationError as val_err:
        errors = [_format_validation_error(err) for err in val_err.errors()]
        raise SchemaValidationError(errors=errors, raw_errors=val_err.errors()) from val_err
    except Exception as exc:
        raise SchemaValidationError(errors=[str(exc)], raw_errors=[]) from exc


def load_test_suite_from_json(json_content: str) -> TestSuiteSchema:
    """Parses a JSON string, normalizes it, and validates it against the TestSuiteSchema."""
    try:
        data = json.loads(json_content)
    except json.JSONDecodeError as json_err:
        raise SchemaValidationError(
            errors=[f"Malformed JSON syntax at line {json_err.lineno}, col {json_err.colno}: {json_err.msg}"],
            raw_errors=[{"loc": ["json_syntax"], "msg": str(json_err), "type": "json_decode_error"}],
        ) from json_err

    if not isinstance(data, dict):
        raise SchemaValidationError(
            errors=["Root JSON element must be an object/dict."],
            raw_errors=[{"loc": ["root"], "msg": "Expected object", "type": "type_error"}],
        )

    return load_test_suite_from_dict(data)


def load_test_suite_from_file(file_path: str | Path) -> Tuple[TestSuiteSchema, Path]:
    """Reads a JSON file from disk, normalizes it, and validates it against the TestSuiteSchema."""
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Test JSON file not found: {path}")

    content = path.read_text(encoding="utf-8")
    suite = load_test_suite_from_json(content)
    return suite, path
