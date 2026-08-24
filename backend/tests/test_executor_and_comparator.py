"""Tests for executor and output comparator."""

import time
import pytest
from ant_tester.comparator import compare_output
from ant_tester.executor import execute_test_case
from ant_tester.models import ActualOutput, TestStatus
from ant_tester.schema import FloatToleranceConfig, GoldenOutput, TestCaseSchema, TestInput


def dummy_add(a: int, b: int) -> int:
    return a + b


def dummy_divide(a: float, b: float) -> float:
    if b == 0:
        raise ZeroDivisionError("Division by zero forbidden")
    return a / b


def dummy_slow_function(duration: float) -> str:
    time.sleep(duration)
    return "done"


def test_execute_value_success():
    tc = TestCaseSchema(
        id="t1",
        description="add two numbers",
        input=TestInput(args=[10, 20]),
        golden_output=GoldenOutput(type="value", value=30),
    )
    actual, dur = execute_test_case(dummy_add, tc)
    assert actual.type == "value"
    assert actual.value == 30

    status, diff = compare_output(actual, tc.golden_output)
    assert status == TestStatus.PASS
    assert diff is None


def test_execute_value_failure():
    tc = TestCaseSchema(
        id="t1",
        description="add two numbers wrong golden",
        input=TestInput(args=[10, 20]),
        golden_output=GoldenOutput(type="value", value=999),
    )
    actual, _ = execute_test_case(dummy_add, tc)
    status, diff = compare_output(actual, tc.golden_output)
    assert status == TestStatus.FAIL
    assert diff is not None


def test_execute_exception_success():
    tc = TestCaseSchema(
        id="t_div_zero",
        description="divide by zero exception",
        input=TestInput(args=[5, 0]),
        golden_output=GoldenOutput(
            type="exception",
            exception_type="ZeroDivisionError",
            exception_message_contains="zero forbidden",
        ),
    )
    actual, _ = execute_test_case(dummy_divide, tc)
    assert actual.type == "exception"
    assert actual.exception_type == "ZeroDivisionError"

    status, diff = compare_output(actual, tc.golden_output)
    assert status == TestStatus.PASS


def test_execute_float_tolerance():
    golden = GoldenOutput(type="value", value=0.30000000000000004)
    actual = ActualOutput(type="value", value=0.3)

    # Without tolerance -> might fail exact equality if values differ
    status, _ = compare_output(actual, golden, float_tolerance=1e-4)
    assert status == TestStatus.PASS


def test_execute_timeout():
    tc = TestCaseSchema(
        id="t_timeout",
        description="should timeout",
        input=TestInput(args=[1.0]),
        golden_output=GoldenOutput(type="value", value="done"),
        timeout_seconds=0.1,
    )
    actual, dur = execute_test_case(dummy_slow_function, tc)
    assert actual.type == "exception"
    assert actual.exception_type == "TimeoutError"

    status, diff = compare_output(actual, tc.golden_output)
    assert status == TestStatus.ERROR
