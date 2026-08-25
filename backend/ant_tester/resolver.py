"""Callable resolution module: maps JSON file/function entries to target-project callables."""

from __future__ import annotations

import importlib.util
import inspect
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple
from uuid import uuid4

from pydantic import BaseModel, ConfigDict

from ant_tester.models import DiscoveredFunction, DiscoveryRegistry
from ant_tester.schema import TestSuiteSchema


class ResolvedCallable(BaseModel):
    """Holds a successfully resolved callable and its metadata."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    file_path: str
    function_name: str
    is_async: bool = False
    discovered_meta: Optional[DiscoveredFunction] = None


class ResolutionResult:
    """Mapping of resolved and unresolved callables for a test suite."""

    def __init__(self, root_path: Path):
        self.root_path = root_path
        self.callables: Dict[Tuple[str, str], Callable[..., Any]] = {}
        self.metadata: Dict[Tuple[str, str], ResolvedCallable] = {}
        self.unresolved: Dict[Tuple[str, str], str] = {}
        self.untested_functions: Dict[Tuple[str, str], DiscoveredFunction] = {}

    def is_resolved(self, file_path: str, func_name: str) -> bool:
        normalized_file = _normalize_relative_key(file_path)
        return (normalized_file, func_name) in self.callables

    def get_callable(self, file_path: str, func_name: str) -> Optional[Callable[..., Any]]:
        normalized_file = _normalize_relative_key(file_path)
        return self.callables.get((normalized_file, func_name))

    def get_unresolved_reason(self, file_path: str, func_name: str) -> Optional[str]:
        normalized_file = _normalize_relative_key(file_path)
        return self.unresolved.get((normalized_file, func_name))


def _normalize_relative_key(path: str | Path) -> str:
    """Normalize a project-relative file key without allowing absolute-path semantics."""
    return str(path).replace("\\", "/").lstrip("/")


def _resolve_project_file(root: Path, file_key: str) -> tuple[Optional[Path], Optional[str]]:
    """Resolve a JSON file key only when it remains inside the selected project root."""
    normalized = _normalize_relative_key(file_key)
    raw = Path(normalized)

    if raw.is_absolute() or normalized in {"", "."}:
        return None, f"File '{file_key}' must be a non-empty project-relative Python path."

    try:
        target = (root / raw).resolve()
        target.relative_to(root)
    except ValueError:
        return None, f"File '{file_key}' resolves outside project root '{root}'."

    if target.suffix.lower() != ".py":
        return None, f"File '{file_key}' is not a Python source file (.py)."

    if not target.is_file():
        return None, f"File '{file_key}' does not exist under project root '{root}'."

    return target, None


def _import_module_from_file(file_path: Path, module_name: str, project_root: Path) -> Any:
    """Dynamically import a target module with the target project first on sys.path."""
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module spec from {file_path}")

    module = importlib.util.module_from_spec(spec)
    previous_path = list(sys.path)
    previous_module = sys.modules.get(module_name)
    sys.modules[module_name] = module

    # Target modules should resolve their own local imports before Ant Tester internals.
    sys.path[:] = [str(project_root)] + [entry for entry in previous_path if entry != str(project_root)]
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        if previous_module is not None:
            sys.modules[module_name] = previous_module
        raise
    finally:
        sys.path[:] = previous_path

    return module


def resolve_suite(
    suite: TestSuiteSchema,
    codebase_root: str | Path,
    registry: Optional[DiscoveryRegistry] = None,
) -> ResolutionResult:
    """Resolve only the exact project-relative files/functions named by the test suite."""
    root = Path(codebase_root).resolve()
    result = ResolutionResult(root_path=root)
    tested_pairs: set[Tuple[str, str]] = set()

    # Do not globally inject the target project into the server process. Import isolation is
    # handled inside _import_module_from_file for each target module.
    for file_key, file_schema in suite.files.items():
        norm_file_key = _normalize_relative_key(file_key)

        target_file, path_error = _resolve_project_file(root, file_key)
        if path_error:
            for func_name in file_schema.functions:
                tested_pairs.add((norm_file_key, func_name))
                result.unresolved[(norm_file_key, func_name)] = path_error
            continue

        assert target_file is not None

        # The discovery registry is the source of truth for navigation/resolution. If the
        # JSON names a real Python file that was skipped/failed discovery, keep it unresolved.
        discovered_file = registry.files.get(norm_file_key) if registry else None
        if registry is not None and discovered_file is None:
            reason = f"File '{norm_file_key}' was not discovered under project root '{root}'."
            for func_name in file_schema.functions:
                tested_pairs.add((norm_file_key, func_name))
                result.unresolved[(norm_file_key, func_name)] = reason
            continue

        module_name = f"_ant_tester_target_{target_file.stem}_{uuid4().hex}"
        try:
            module = _import_module_from_file(target_file, module_name, root)
        except Exception as exc:
            for func_name in file_schema.functions:
                tested_pairs.add((norm_file_key, func_name))
                result.unresolved[(norm_file_key, func_name)] = (
                    f"Failed to import file '{norm_file_key}': {type(exc).__name__}: {exc}"
                )
            continue

        for func_name in file_schema.functions:
            tested_pairs.add((norm_file_key, func_name))

            # If discovery is available, require the function to exist in the AST registry too.
            if discovered_file is not None and func_name not in discovered_file.functions:
                result.unresolved[(norm_file_key, func_name)] = (
                    f"Function or method '{func_name}' was not discovered in '{norm_file_key}'."
                )
                continue

            target_obj: Any = module
            parts = func_name.split(".")
            found = True
            for part in parts:
                if hasattr(target_obj, part):
                    target_obj = getattr(target_obj, part)
                else:
                    found = False
                    break

            if not found or not callable(target_obj):
                result.unresolved[(norm_file_key, func_name)] = (
                    f"Function or method '{func_name}' not found in '{norm_file_key}'."
                )
                continue

            is_async = inspect.iscoroutinefunction(target_obj)
            meta: Optional[DiscoveredFunction] = None
            if discovered_file is not None:
                meta = discovered_file.functions.get(func_name)

            result.callables[(norm_file_key, func_name)] = target_obj
            result.metadata[(norm_file_key, func_name)] = ResolvedCallable(
                file_path=norm_file_key,
                function_name=func_name,
                is_async=is_async,
                discovered_meta=meta,
            )

    if registry:
        for reg_file_path, disc_file in registry.files.items():
            norm_reg_file = _normalize_relative_key(reg_file_path)
            for fn_name, fn_meta in disc_file.functions.items():
                if (norm_reg_file, fn_name) not in tested_pairs:
                    result.untested_functions[(norm_reg_file, fn_name)] = fn_meta

    return result
