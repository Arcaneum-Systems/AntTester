"""Internal data models and result structures for Ant Tester."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from ant_tester.schema import GoldenOutput, TestInput


class TestStatus(str, Enum):
    """Execution status for a test, function, or file."""
    __test__ = False  # Prevent pytest from collecting this enum

    PASS = "PASS"
    FAIL = "FAIL"
    ERROR = "ERROR"
    UNRESOLVED = "UNRESOLVED"
    UNTESTED = "UNTESTED"


class ActualOutput(BaseModel):
    """Actual outcome captured when running the function."""
    type: str = Field(..., description="'value' or 'exception'")
    value: Optional[Any] = Field(default=None, description="Actual return value if normal return")
    value_repr: Optional[str] = Field(default=None, description="String representation of return value")
    exception_type: Optional[str] = Field(
        default=None, description="Exception class name if raised"
    )
    exception_message: Optional[str] = Field(
        default=None, description="Exception string message if raised"
    )
    traceback: Optional[str] = Field(
        default=None, description="Formatted exception traceback if raised"
    )


class TestCaseResult(BaseModel):
    """Result of running a single test case."""
    __test__ = False  # Prevent pytest from collecting this model

    id: str
    description: str
    status: TestStatus
    input: TestInput
    golden_output: GoldenOutput
    actual_output: Optional[ActualOutput] = None
    diff_message: Optional[str] = None
    duration_ms: float = 0.0
    error_message: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class FunctionResult(BaseModel):
    """Aggregated result for all tests on a function."""
    name: str
    signature: Optional[str] = None
    docstring: Optional[str] = None
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    source_code: Optional[str] = None
    status: TestStatus = TestStatus.UNTESTED
    tests: List[TestCaseResult] = Field(default_factory=list)
    unresolved_reason: Optional[str] = None


class FileResult(BaseModel):
    """Aggregated result for all functions in a file."""
    file_path: str
    status: TestStatus = TestStatus.UNTESTED
    functions: Dict[str, FunctionResult] = Field(default_factory=dict)
    parse_error: Optional[str] = None


class SuiteSummary(BaseModel):
    """Summary counts for the entire test suite."""
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    errors: int = 0
    unresolved: int = 0
    untested_functions: int = 0
    duration_ms: float = 0.0


class SuiteResult(BaseModel):
    """Full execution result for the suite."""
    schema_version: str = "1.0"
    project_name: str = "project"
    project_root: str = "."
    summary: SuiteSummary = Field(default_factory=SuiteSummary)
    files: Dict[str, FileResult] = Field(default_factory=dict)


class DiscoveredFunction(BaseModel):
    """Function metadata extracted via AST."""
    name: str
    signature: str
    docstring: Optional[str] = None
    line_start: int
    line_end: int
    is_method: bool = False
    class_name: Optional[str] = None
    source_code: Optional[str] = None


class DiscoveredFile(BaseModel):
    """File metadata and its contained functions."""
    file_path: str
    functions: Dict[str, DiscoveredFunction] = Field(default_factory=dict)
    error: Optional[str] = None


class DiscoveryRegistry(BaseModel):
    """Complete registry of discovered files and functions across a codebase."""
    root_path: str
    files: Dict[str, DiscoveredFile] = Field(default_factory=dict)
