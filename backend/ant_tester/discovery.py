"""AST-based codebase discovery module for scanning Python files and extracting functions."""

from __future__ import annotations

import ast
import os
from pathlib import Path
from typing import Dict, List, Optional, Set
from ant_tester.models import DiscoveredFile, DiscoveredFunction, DiscoveryRegistry

EXCLUDED_DIRS: Set[str] = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "node_modules",
    ".mypy_cache",
    ".pytest_cache",
    ".gemini",
    "dist",
    "build",
    ".idea",
    ".vscode",
}


def _format_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Reconstructs a clean Python function signature string from an AST node."""
    try:
        # Create a dummy function header without body to get clean signature
        header_args: List[str] = []
        args = node.args

        # Positional only args
        for arg in getattr(args, "posonlyargs", []):
            anno = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
            header_args.append(f"{arg.arg}{anno}")
        if getattr(args, "posonlyargs", []):
            header_args.append("/")

        # Standard positional & keyword args
        # Match defaults from the right
        num_defaults = len(args.defaults)
        num_args = len(args.args)
        defaults_start = num_args - num_defaults

        for i, arg in enumerate(args.args):
            anno = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
            if i >= defaults_start:
                default_val = ast.unparse(args.defaults[i - defaults_start])
                header_args.append(f"{arg.arg}{anno}={default_val}")
            else:
                header_args.append(f"{arg.arg}{anno}")

        # *vararg
        if args.vararg:
            anno = f": {ast.unparse(args.vararg.annotation)}" if args.vararg.annotation else ""
            header_args.append(f"*{args.vararg.arg}{anno}")
        elif args.kwonlyargs:
            header_args.append("*")

        # kwonlyargs
        for i, arg in enumerate(args.kwonlyargs):
            anno = f": {ast.unparse(arg.annotation)}" if arg.annotation else ""
            if i < len(args.kw_defaults) and args.kw_defaults[i] is not None:
                default_val = ast.unparse(args.kw_defaults[i])
                header_args.append(f"{arg.arg}{anno}={default_val}")
            else:
                header_args.append(f"{arg.arg}{anno}")

        # **kwarg
        if args.kwarg:
            anno = f": {ast.unparse(args.kwarg.annotation)}" if args.kwarg.annotation else ""
            header_args.append(f"**{args.kwarg.arg}{anno}")

        ret_anno = f" -> {ast.unparse(node.returns)}" if node.returns else ""
        return f"def {node.name}({', '.join(header_args)}){ret_anno}"
    except Exception:
        # Fallback to simple name
        return f"def {node.name}(...)"


def scan_file(file_path: Path, relative_to: Path) -> DiscoveredFile:
    """Parses a single python file using AST and discovers all top-level functions and methods."""
    rel_path_str = str(file_path.relative_to(relative_to)).replace("\\", "/")

    try:
        source_text = file_path.read_text(encoding="utf-8")
        file_lines = source_text.splitlines()
        tree = ast.parse(source_text, filename=str(file_path))
    except Exception as exc:
        return DiscoveredFile(
            file_path=rel_path_str,
            functions={},
            error=f"Failed to parse AST: {exc}",
        )

    discovered_funcs: Dict[str, DiscoveredFunction] = {}

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            line_start = node.lineno
            line_end = getattr(node, "end_lineno", node.lineno)
            source_snippet = "\n".join(file_lines[line_start - 1: line_end])

            discovered_funcs[node.name] = DiscoveredFunction(
                name=node.name,
                signature=_format_signature(node),
                docstring=doc,
                line_start=line_start,
                line_end=line_end,
                is_method=False,
                class_name=None,
                source_code=source_snippet,
            )

        elif isinstance(node, ast.ClassDef):
            class_name = node.name
            for class_node in node.body:
                if isinstance(class_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # Check decorators for staticmethod or classmethod
                    decorator_names = [
                        ast.unparse(d) if hasattr(ast, "unparse") else ""
                        for d in class_node.decorator_list
                    ]
                    is_static = any("staticmethod" in d for d in decorator_names)
                    is_class = any("classmethod" in d for d in decorator_names)

                    # We capture methods: top-level class methods or static methods
                    doc = ast.get_docstring(class_node)
                    line_start = class_node.lineno
                    line_end = getattr(class_node, "end_lineno", class_node.lineno)
                    source_snippet = "\n".join(file_lines[line_start - 1: line_end])

                    func_key = f"{class_name}.{class_node.name}"
                    discovered_funcs[func_key] = DiscoveredFunction(
                        name=func_key,
                        signature=_format_signature(class_node),
                        docstring=doc,
                        line_start=line_start,
                        line_end=line_end,
                        is_method=True,
                        class_name=class_name,
                        source_code=source_snippet,
                    )

    return DiscoveredFile(
        file_path=rel_path_str,
        functions=discovered_funcs,
        error=None,
    )


def discover_codebase(root_path: str | Path) -> DiscoveryRegistry:
    """Walks the codebase directory and builds an AST discovery registry."""
    root = Path(root_path).resolve()
    registry = DiscoveryRegistry(root_path=str(root).replace("\\", "/"), files={})

    if not root.exists():
        return registry

    if root.is_file() and root.suffix == ".py":
        discovered = scan_file(root, root.parent)
        registry.files[discovered.file_path] = discovered
        return registry

    for dirpath, dirnames, filenames in os.walk(root):
        # Exclude directories in-place
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]

        for filename in filenames:
            if filename.endswith(".py"):
                full_path = Path(dirpath) / filename
                discovered = scan_file(full_path, root)
                registry.files[discovered.file_path] = discovered

    return registry
