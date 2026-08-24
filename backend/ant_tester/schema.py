"""Pydantic schemas defining the Test JSON contract for Ant Tester."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator, model_validator


class FloatToleranceConfig(BaseModel):
    """Configuration for float comparison tolerances."""
    abs_tol: float = Field(default=1e-6, description="Absolute tolerance")
    rel_tol: float = Field(default=1e-5, description="Relative tolerance")


class TestInput(BaseModel):
    """Positional and keyword arguments to pass to the function."""
    __test__ = False

    args: List[Any] = Field(default_factory=list, description="Positional arguments")
    kwargs: Dict[str, Any] = Field(default_factory=dict, description="Keyword arguments")


class GoldenOutput(BaseModel):
    """Expected output, either a return value or an expected exception."""
    type: Literal["value", "exception"] = Field(
        default="value", description="Output type: 'value' or 'exception'"
    )
    value: Optional[Any] = Field(
        default=None, description="Expected return value when type is 'value'"
    )
    exception_type: Optional[str] = Field(
        default=None, description="Expected exception class name when type is 'exception'"
    )
    exception_message_contains: Optional[str] = Field(
        default=None, description="Optional substring to match against str(exception)"
    )

    @model_validator(mode="after")
    def validate_golden_output(self) -> GoldenOutput:
        if self.type == "exception":
            if not self.exception_type or not self.exception_type.strip():
                raise ValueError(
                    "When golden_output.type is 'exception', 'exception_type' is required and cannot be empty."
                )
        return self


class TestCaseSchema(BaseModel):
    """Schema for an individual test case."""
    __test__ = False

    id: str = Field(default="", description="Unique test case identifier within the function")
    description: str = Field(
        default="", description="Short natural-language description of what this test case checks"
    )
    input: TestInput = Field(default_factory=TestInput, description="Input args and kwargs")
    golden_output: GoldenOutput = Field(
        default_factory=lambda: GoldenOutput(type="value", value=None),
        description="Expected golden output",
    )
    float_tolerance: Optional[Union[float, FloatToleranceConfig]] = Field(
        default=None, description="Optional tolerance for float comparison"
    )
    timeout_seconds: Optional[float] = Field(
        default=5.0, description="Execution timeout in seconds for this test case"
    )
    tags: Optional[List[str]] = Field(
        default_factory=list, description="Optional category or metadata tags"
    )


class FunctionTestsSchema(BaseModel):
    """Tests belonging to a single function."""
    tests: List[TestCaseSchema] = Field(
        default_factory=list, description="List of test cases for this function"
    )


class FileTestsSchema(BaseModel):
    """Functions belonging to a single file."""
    functions: Dict[str, FunctionTestsSchema] = Field(
        default_factory=dict, description="Map of function name to its test cases"
    )


class ProjectMeta(BaseModel):
    """Metadata describing the target project."""
    name: Optional[str] = Field(default="project", description="Project name")
    root: Optional[str] = Field(default=".", description="Root path of the project codebase")


class TestSuiteSchema(BaseModel):
    """Top-level test suite contract."""
    __test__ = False

    schema_version: str = Field(
        default="1.0", description="Test JSON schema version, e.g. '1.0'"
    )
    project: Optional[ProjectMeta] = Field(
        default_factory=ProjectMeta, description="Optional project metadata"
    )
    files: Dict[str, FileTestsSchema] = Field(
        default_factory=dict, description="Map of relative file paths to their functions"
    )
