"""Output comparison engine: compares actual output against golden output contracts."""

from __future__ import annotations

import math
from typing import Any, Optional, Tuple, Union
from ant_tester.models import ActualOutput, TestStatus
from ant_tester.schema import FloatToleranceConfig, GoldenOutput


def _deep_close_equal(
    a: Any,
    b: Any,
    rel_tol: float = 1e-5,
    abs_tol: float = 1e-6,
) -> Tuple[bool, Optional[str]]:
    """Recursively checks if two data structures are equal with float tolerance support."""
    # If same object or direct equality
    if a == b:
        return True, None

    # Handle float / int comparisons
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        # Don't equate booleans to numbers
        if isinstance(a, bool) or isinstance(b, bool):
            if type(a) is not type(b) or a != b:
                return False, f"Expected {b} ({type(b).__name__}), got {a} ({type(a).__name__})"
            return True, None

        if math.isclose(float(a), float(b), rel_tol=rel_tol, abs_tol=abs_tol):
            return True, None
        return False, f"Numeric mismatch: actual {a} != expected {b} (within rel_tol={rel_tol}, abs_tol={abs_tol})"

    # Handle list or tuple
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            return False, f"Length mismatch: actual len {len(a)} != expected len {len(b)}"
        for i, (item_a, item_b) in enumerate(zip(a, b)):
            matched, reason = _deep_close_equal(item_a, item_b, rel_tol=rel_tol, abs_tol=abs_tol)
            if not matched:
                return False, f"Item at index [{i}] mismatch: {reason}"
        return True, None

    # Handle dicts
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a.keys()) != set(b.keys()):
            missing_keys = set(b.keys()) - set(a.keys())
            extra_keys = set(a.keys()) - set(b.keys())
            diff_parts = []
            if missing_keys:
                diff_parts.append(f"missing keys: {list(missing_keys)}")
            if extra_keys:
                diff_parts.append(f"unexpected keys: {list(extra_keys)}")
            return False, f"Dictionary key mismatch ({', '.join(diff_parts)})"

        for k in b:
            matched, reason = _deep_close_equal(a[k], b[k], rel_tol=rel_tol, abs_tol=abs_tol)
            if not matched:
                return False, f"Field '{k}' mismatch: {reason}"
        return True, None

    # Fallback to direct equality
    if a != b:
        return False, f"Expected {repr(b)}, got {repr(a)}"

    return True, None


def compare_output(
    actual: ActualOutput,
    golden: GoldenOutput,
    float_tolerance: Optional[Union[float, FloatToleranceConfig]] = None,
) -> Tuple[TestStatus, Optional[str]]:
    """Compares actual output with expected golden output and returns (TestStatus, diff_message)."""
    # 1. Golden expects a return value
    if golden.type == "value":
        if actual.type == "exception":
            if actual.exception_type == "TimeoutError":
                return (
                    TestStatus.ERROR,
                    f"Test execution timed out: {actual.exception_message}",
                )
            return (
                TestStatus.FAIL,
                f"Expected return value {repr(golden.value)}, but function raised {actual.exception_type}: {actual.exception_message}",
            )

        # Both are values
        if float_tolerance is not None:
            if isinstance(float_tolerance, float):
                rel_tol = float_tolerance
                abs_tol = float_tolerance
            elif isinstance(float_tolerance, FloatToleranceConfig):
                rel_tol = float_tolerance.rel_tol
                abs_tol = float_tolerance.abs_tol
            else:
                rel_tol = 1e-5
                abs_tol = 1e-6

            matched, reason = _deep_close_equal(
                actual.value, golden.value, rel_tol=rel_tol, abs_tol=abs_tol
            )
            if matched:
                return TestStatus.PASS, None
            return TestStatus.FAIL, reason or f"Expected {repr(golden.value)}, got {repr(actual.value)}"
        else:
            # Exact equality
            if actual.value == golden.value:
                # Disallow True == 1 or False == 0 type confusion if types differ
                if type(actual.value) is type(golden.value) or not (
                    isinstance(actual.value, bool) or isinstance(golden.value, bool)
                ):
                    return TestStatus.PASS, None

            return (
                TestStatus.FAIL,
                f"Expected value:\n  {repr(golden.value)}\nActual value:\n  {repr(actual.value)}",
            )

    # 2. Golden expects an exception
    elif golden.type == "exception":
        if actual.type == "value":
            return (
                TestStatus.FAIL,
                f"Expected exception '{golden.exception_type}', but function returned value {repr(actual.value)}",
            )

        if actual.exception_type == "TimeoutError" and golden.exception_type != "TimeoutError":
            return (
                TestStatus.ERROR,
                f"Test execution timed out before exception could be raised: {actual.exception_message}",
            )

        # Check exception class name
        if actual.exception_type != golden.exception_type:
            return (
                TestStatus.FAIL,
                f"Expected exception type '{golden.exception_type}', but caught '{actual.exception_type}' ({actual.exception_message})",
            )

        # Check message substring if required
        if golden.exception_message_contains:
            actual_msg = actual.exception_message or ""
            if golden.exception_message_contains.lower() not in actual_msg.lower():
                return (
                    TestStatus.FAIL,
                    f"Exception message '{actual_msg}' does not contain expected substring '{golden.exception_message_contains}'",
                )

        return TestStatus.PASS, None

    return TestStatus.ERROR, f"Unknown golden output type: {golden.type}"
