"""Test suite runner and orchestration engine."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Optional
from ant_tester.comparator import compare_output
from ant_tester.discovery import discover_codebase
from ant_tester.executor import execute_test_case
from ant_tester.loader import load_test_suite_from_file, load_test_suite_from_json
from ant_tester.models import (
    FileResult,
    FunctionResult,
    SuiteResult,
    SuiteSummary,
    TestCaseResult,
    TestStatus,
)
from ant_tester.resolver import resolve_suite
from ant_tester.schema import TestSuiteSchema


def _calculate_function_status(tests: list[TestCaseResult], is_unresolved: bool) -> TestStatus:
    """Computes roll-up status for a function based on its test cases."""
    if is_unresolved:
        return TestStatus.UNRESOLVED
    if not tests:
        return TestStatus.UNTESTED

    has_fail = any(t.status == TestStatus.FAIL for t in tests)
    has_error = any(t.status == TestStatus.ERROR for t in tests)
    has_unresolved = any(t.status == TestStatus.UNRESOLVED for t in tests)

    if has_fail:
        return TestStatus.FAIL
    if has_error:
        return TestStatus.ERROR
    if has_unresolved:
        return TestStatus.UNRESOLVED
    return TestStatus.PASS


def _calculate_file_status(functions: dict[str, FunctionResult], parse_error: Optional[str]) -> TestStatus:
    """Computes roll-up status for a file based on its functions."""
    if parse_error:
        return TestStatus.UNRESOLVED
    if not functions:
        return TestStatus.UNTESTED

    statuses = [f.status for f in functions.values()]
    if any(s == TestStatus.FAIL for s in statuses):
        return TestStatus.FAIL
    if any(s == TestStatus.ERROR for s in statuses):
        return TestStatus.ERROR
    if any(s == TestStatus.UNRESOLVED for s in statuses):
        return TestStatus.UNRESOLVED
    if all(s == TestStatus.UNTESTED for s in statuses):
        return TestStatus.UNTESTED
    return TestStatus.PASS


def run_discovery_only(project_root: str | Path) -> SuiteResult:
    """Builds a baseline SuiteResult representing the codebase discovery before tests are loaded."""
    root = Path(project_root).resolve()
    registry = discover_codebase(root)
    files_result: dict[str, FileResult] = {}
    total_untested = 0

    for file_path, disc_file in registry.files.items():
        funcs: dict[str, FunctionResult] = {}
        for fn_name, fn_meta in disc_file.functions.items():
            total_untested += 1
            funcs[fn_name] = FunctionResult(
                name=fn_name,
                signature=fn_meta.signature,
                docstring=fn_meta.docstring,
                line_start=fn_meta.line_start,
                line_end=fn_meta.line_end,
                source_code=fn_meta.source_code,
                status=TestStatus.UNTESTED,
                tests=[],
                unresolved_reason=None,
            )

        files_result[file_path] = FileResult(
            file_path=file_path,
            status=TestStatus.UNTESTED,
            functions=funcs,
            parse_error=disc_file.error,
        )

    summary = SuiteSummary(
        total_tests=0,
        passed=0,
        failed=0,
        errors=0,
        unresolved=0,
        untested_functions=total_untested,
        duration_ms=0.0,
    )

    return SuiteResult(
        schema_version="1.0",
        project_name=root.name,
        project_root=str(root).replace("\\", "/"),
        summary=summary,
        files=files_result,
    )


def run_suite(
    project_root: str | Path,
    tests_path_or_content: Optional[str | Path | TestSuiteSchema] = None,
    filter_file: Optional[str] = None,
    filter_function: Optional[str] = None,
    filter_test_id: Optional[str] = None,
    include_untested: bool = True,
) -> SuiteResult:
    """Runs tests across the project and returns a complete SuiteResult."""
    if not tests_path_or_content:
        return run_discovery_only(project_root)

    suite_start_time = time.perf_counter()
    root = Path(project_root).resolve()

    # 1. Load test suite
    if isinstance(tests_path_or_content, TestSuiteSchema):
        suite = tests_path_or_content
    elif isinstance(tests_path_or_content, (str, Path)) and Path(str(tests_path_or_content)).exists():
        suite, _ = load_test_suite_from_file(tests_path_or_content)
    elif isinstance(tests_path_or_content, str):
        suite = load_test_suite_from_json(tests_path_or_content)
    else:
        raise ValueError(f"Invalid tests input: {tests_path_or_content}")

    # 2. Discover AST codebase
    registry = discover_codebase(root)

    # 3. Resolve callables
    resolution = resolve_suite(suite, root, registry=registry)

    # Prepare results container
    files_result: dict[str, FileResult] = {}
    summary = SuiteSummary()

    # Normalize filter file path
    norm_filter_file = filter_file.replace("\\", "/") if filter_file else None

    # 4. Iterate over test suite files
    for file_key, file_schema in suite.files.items():
        norm_file_key = file_key.replace("\\", "/")

        if norm_filter_file and norm_filter_file != norm_file_key and not norm_file_key.endswith(norm_filter_file):
            continue

        file_res = FileResult(
            file_path=norm_file_key,
            status=TestStatus.UNTESTED,
            functions={},
            parse_error=None,
        )

        if norm_file_key in registry.files and registry.files[norm_file_key].error:
            file_res.parse_error = registry.files[norm_file_key].error

        for func_name, func_schema in file_schema.functions.items():
            if filter_function and filter_function != func_name:
                continue

            disc_meta = None
            if norm_file_key in registry.files:
                disc_meta = registry.files[norm_file_key].functions.get(func_name)

            unresolved_reason = resolution.get_unresolved_reason(norm_file_key, func_name)
            is_unresolved = unresolved_reason is not None
            callable_obj = resolution.get_callable(norm_file_key, func_name)
            resolved_meta = resolution.metadata.get((norm_file_key, func_name))
            is_async = resolved_meta.is_async if resolved_meta else False

            test_results: list[TestCaseResult] = []

            for test_case in func_schema.tests:
                if filter_test_id and filter_test_id != test_case.id:
                    continue

                summary.total_tests += 1

                if is_unresolved:
                    res = TestCaseResult(
                        id=test_case.id,
                        description=test_case.description,
                        status=TestStatus.UNRESOLVED,
                        input=test_case.input,
                        golden_output=test_case.golden_output,
                        actual_output=None,
                        diff_message=unresolved_reason,
                        duration_ms=0.0,
                        error_message=unresolved_reason,
                        tags=test_case.tags or [],
                    )
                    summary.unresolved += 1
                else:
                    actual_out, dur_ms = execute_test_case(
                        target_callable=callable_obj,  # type: ignore
                        test_case=test_case,
                        is_async=is_async,
                    )
                    status, diff_msg = compare_output(
                        actual=actual_out,
                        golden=test_case.golden_output,
                        float_tolerance=test_case.float_tolerance,
                    )

                    res = TestCaseResult(
                        id=test_case.id,
                        description=test_case.description,
                        status=status,
                        input=test_case.input,
                        golden_output=test_case.golden_output,
                        actual_output=actual_out,
                        diff_message=diff_msg,
                        duration_ms=dur_ms,
                        error_message=actual_out.exception_message if status in (TestStatus.FAIL, TestStatus.ERROR) else None,
                        tags=test_case.tags or [],
                    )

                    if status == TestStatus.PASS:
                        summary.passed += 1
                    elif status == TestStatus.FAIL:
                        summary.failed += 1
                    elif status == TestStatus.ERROR:
                        summary.errors += 1
                    elif status == TestStatus.UNRESOLVED:
                        summary.unresolved += 1

                test_results.append(res)

            func_status = _calculate_function_status(test_results, is_unresolved)
            file_res.functions[func_name] = FunctionResult(
                name=func_name,
                signature=disc_meta.signature if disc_meta else None,
                docstring=disc_meta.docstring if disc_meta else None,
                line_start=disc_meta.line_start if disc_meta else None,
                line_end=disc_meta.line_end if disc_meta else None,
                source_code=disc_meta.source_code if disc_meta else None,
                status=func_status,
                tests=test_results,
                unresolved_reason=unresolved_reason,
            )

        file_res.status = _calculate_file_status(file_res.functions, file_res.parse_error)
        files_result[norm_file_key] = file_res

    # 5. Include untested functions discovered in the codebase
    if include_untested and not filter_file and not filter_function and not filter_test_id:
        for (untested_file, untested_fn_name), fn_meta in resolution.untested_functions.items():
            if untested_file not in files_result:
                files_result[untested_file] = FileResult(
                    file_path=untested_file,
                    status=TestStatus.UNTESTED,
                    functions={},
                )

            if untested_fn_name not in files_result[untested_file].functions:
                summary.untested_functions += 1
                files_result[untested_file].functions[untested_fn_name] = FunctionResult(
                    name=untested_fn_name,
                    signature=fn_meta.signature,
                    docstring=fn_meta.docstring,
                    line_start=fn_meta.line_start,
                    line_end=fn_meta.line_end,
                    source_code=fn_meta.source_code,
                    status=TestStatus.UNTESTED,
                    tests=[],
                    unresolved_reason=None,
                )

    total_duration_ms = (time.perf_counter() - suite_start_time) * 1000.0
    summary.duration_ms = total_duration_ms

    return SuiteResult(
        schema_version=suite.schema_version,
        project_name=suite.project.name if suite.project and suite.project.name else root.name,
        project_root=str(root).replace("\\", "/"),
        summary=summary,
        files=files_result,
    )
