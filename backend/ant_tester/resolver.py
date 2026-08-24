"""Callable resolution module: maps JSON file and function entries to live Python callables."""

from __future__ import annotations

import importlib.util
import inspect
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple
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
        normalized_file = file_path.replace("\\", "/")
        return (normalized_file, func_name) in self.callables

    def get_callable(self, file_path: str, func_name: str) -> Optional[Callable[..., Any]]:
        normalized_file = file_path.replace("\\", "/")
        return self.callables.get((normalized_file, func_name))

    def get_unresolved_reason(self, file_path: str, func_name: str) -> Optional[str]:
        normalized_file = file_path.replace("\\", "/")
        return self.unresolved.get((normalized_file, func_name))


def _import_module_from_file(file_path: Path, module_name: str) -> Any:
    """Dynamically imports a Python module from a file path."""
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module spec from {file_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    return module


def resolve_suite(
    suite: TestSuiteSchema,
    codebase_root: str | Path,
    registry: Optional[DiscoveryRegistry] = None,
) -> ResolutionResult:
    """Resolves all file and function keys in the test suite against the target codebase."""
    root = Path(codebase_root).resolve()
    result = ResolutionResult(root_path=root)

    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)

    tested_pairs: set[Tuple[str, str]] = set()

    for file_key, file_schema in suite.files.items():
        norm_file_key = file_key.replace("\\", "/")
        target_file = (root / file_key).resolve()

        if not target_file.exists():
            for func_name in file_schema.functions:
                tested_pairs.add((norm_file_key, func_name))
                result.unresolved[(norm_file_key, func_name)] = (
                    f"File '{file_key}' does not exist under project root '{root}'."
                )
            continue

        module_name = f"_ant_tester_{target_file.stem}_{abs(hash(str(target_file)))}"
        try:
            module = _import_module_from_file(target_file, module_name)
        except Exception as exc:
            for func_name in file_schema.functions:
                tested_pairs.add((norm_file_key, func_name))
                result.unresolved[(norm_file_key, func_name)] = (
                    f"Failed to import file '{file_key}': {exc}"
                )
            continue

        for func_name in file_schema.functions:
            tested_pairs.add((norm_file_key, func_name))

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
                    f"Function or method '{func_name}' not found in '{file_key}'."
                )
                continue

            is_async = inspect.iscoroutinefunction(target_obj)

            meta: Optional[DiscoveredFunction] = None
            if registry and norm_file_key in registry.files:
                meta = registry.files[norm_file_key].functions.get(func_name)

            result.callables[(norm_file_key, func_name)] = target_obj
            result.metadata[(norm_file_key, func_name)] = ResolvedCallable(
                file_path=norm_file_key,
                function_name=func_name,
                is_async=is_async,
                discovered_meta=meta,
            )

    if registry:
        for reg_file_path, disc_file in registry.files.items():
            norm_reg_file = reg_file_path.replace("\\", "/")
            for fn_name, fn_meta in disc_file.functions.items():
                if (norm_reg_file, fn_name) not in tested_pairs:
                    result.untested_functions[(norm_reg_file, fn_name)] = fn_meta

    return result
