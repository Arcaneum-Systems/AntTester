"""Test execution module: runs individual test cases with timeout enforcement and exception capture."""

from __future__ import annotations

import asyncio
import concurrent.futures
import time
import traceback
from typing import Any, Callable, Tuple
from ant_tester.models import ActualOutput
from ant_tester.schema import TestCaseSchema


def _execute_sync(func: Callable[..., Any], args: list[Any], kwargs: dict[str, Any]) -> Any:
    return func(*args, **kwargs)


def execute_test_case(
    target_callable: Callable[..., Any],
    test_case: TestCaseSchema,
    is_async: bool = False,
) -> Tuple[ActualOutput, float]:
    """Executes a single test case with timeout protection and returns (ActualOutput, duration_ms)."""
    timeout = test_case.timeout_seconds if test_case.timeout_seconds is not None else 5.0
    start_time = time.perf_counter()

    try:
        if is_async:
            # Run async function in an event loop with asyncio.timeout
            async def _run_async_wrapper() -> Any:
                return await target_callable(*test_case.input.args, **test_case.input.kwargs)

            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            try:
                result = loop.run_until_complete(
                    asyncio.wait_for(_run_async_wrapper(), timeout=timeout)
                )
            except asyncio.TimeoutError:
                duration_ms = (time.perf_counter() - start_time) * 1000.0
                return (
                    ActualOutput(
                        type="exception",
                        exception_type="TimeoutError",
                        exception_message=f"Test case timed out after {timeout} seconds.",
                        traceback=None,
                    ),
                    duration_ms,
                )
        else:
            # Run sync function in thread pool to enforce timeout
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(
                    _execute_sync,
                    target_callable,
                    test_case.input.args,
                    test_case.input.kwargs,
                )
                try:
                    result = future.result(timeout=timeout)
                except concurrent.futures.TimeoutError:
                    duration_ms = (time.perf_counter() - start_time) * 1000.0
                    return (
                        ActualOutput(
                            type="exception",
                            exception_type="TimeoutError",
                            exception_message=f"Test case timed out after {timeout} seconds.",
                            traceback=None,
                        ),
                        duration_ms,
                    )

        duration_ms = (time.perf_counter() - start_time) * 1000.0
        return (
            ActualOutput(
                type="value",
                value=result,
                value_repr=repr(result),
            ),
            duration_ms,
        )

    except Exception as exc:
        duration_ms = (time.perf_counter() - start_time) * 1000.0
        tb_str = traceback.format_exc()
        return (
            ActualOutput(
                type="exception",
                exception_type=type(exc).__name__,
                exception_message=str(exc),
                traceback=tb_str,
            ),
            duration_ms,
        )
