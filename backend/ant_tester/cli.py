"""Command Line Interface for Ant Tester."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

# Ensure UTF-8 output encoding on Windows terminals if possible
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

from ant_tester.discovery import discover_codebase
from ant_tester.exporter import export_suite_to_markdown
from ant_tester.models import SuiteResult, TestStatus
from ant_tester.runner import run_suite

console = Console(force_terminal=True)


def _format_status_badge(status: TestStatus) -> Text:
    if status == TestStatus.PASS:
        return Text(" PASS ", style="bold black on green")
    elif status == TestStatus.FAIL:
        return Text(" FAIL ", style="bold white on red")
    elif status == TestStatus.ERROR:
        return Text(" ERROR ", style="bold black on bright_yellow")
    elif status == TestStatus.UNRESOLVED:
        return Text(" UNRESOLVED ", style="bold white on dark_orange")
    elif status == TestStatus.UNTESTED:
        return Text(" UNTESTED ", style="bold white on grey50")
    return Text(f" {status.value} ", style="dim")


def _print_rich_results(result: SuiteResult, verbose: bool = False) -> None:
    """Prints the test suite results in a clean, hierarchical terminal tree."""
    header_text = Text(f"Ant Tester Results: {result.project_name}", style="bold cyan")
    console.print()
    console.print(Panel(header_text, subtitle=f"Root: {result.project_root}  |  Duration: {result.summary.duration_ms:.2f}ms"))
    console.print()

    root_tree = Tree("[bold white]Project Files[/bold white]")

    failures: list[tuple[str, str, str, str, str]] = []

    for file_path, file_res in result.files.items():
        file_status_badge = _format_status_badge(file_res.status)
        file_branch = root_tree.add(Text.assemble((f"{file_path} ", "bold white"), file_status_badge))

        if file_res.parse_error:
            file_branch.add(Text(f"[!] Parse Error: {file_res.parse_error}", style="red"))

        for func_name, func_res in file_res.functions.items():
            func_badge = _format_status_badge(func_res.status)
            func_label = Text.assemble((f"{func_name} ", "bold cyan"), func_badge)
            if func_res.signature:
                func_label.append(f"  ({func_res.signature})", style="dim")
            func_branch = file_branch.add(func_label)

            if func_res.unresolved_reason:
                func_branch.add(Text(f"[?] {func_res.unresolved_reason}", style="yellow"))

            for test_case in func_res.tests:
                test_badge = _format_status_badge(test_case.status)
                time_str = f" ({test_case.duration_ms:.2f}ms)" if test_case.duration_ms > 0 else ""
                test_label = Text.assemble(
                    (f"- {test_case.id} ", "white"),
                    test_badge,
                    (time_str, "dim"),
                )
                if verbose or test_case.status != TestStatus.PASS:
                    test_label.append(f" -- {test_case.description}", style="italic dim")

                func_branch.add(test_label)

                if test_case.status in (TestStatus.FAIL, TestStatus.ERROR, TestStatus.UNRESOLVED):
                    failures.append((
                        file_path,
                        func_name,
                        test_case.id,
                        test_case.description,
                        test_case.diff_message or test_case.error_message or "Unknown failure",
                    ))

    console.print(root_tree)
    console.print()

    # If there are failures, print diagnostics section
    if failures:
        console.print("[bold red]Failure & Diagnostic Details:[/bold red]")
        for file_p, fn_n, t_id, desc, msg in failures:
            panel_content = Text()
            panel_content.append(f"Location: {file_p} -> {fn_n}() -> {t_id}\n", style="bold")
            panel_content.append(f"Description: {desc}\n\n", style="italic")
            panel_content.append(f"{msg}\n", style="red")
            console.print(Panel(panel_content, border_style="red"))
        console.print()

    # Summary table
    table = Table(title="Test Suite Summary", show_header=True, header_style="bold magenta")
    table.add_column("Metric", style="dim", width=24)
    table.add_column("Count", justify="right", style="bold")

    table.add_row("Total Test Cases", str(result.summary.total_tests))
    table.add_row("Passed", f"[green]{result.summary.passed}[/green]")
    table.add_row("Failed", f"[red]{result.summary.failed}[/red]" if result.summary.failed > 0 else "0")
    table.add_row("Errors", f"[yellow]{result.summary.errors}[/yellow]" if result.summary.errors > 0 else "0")
    table.add_row("Unresolved Tests", f"[dark_orange]{result.summary.unresolved}[/dark_orange]" if result.summary.unresolved > 0 else "0")
    table.add_row("Untested Functions", f"[dim]{result.summary.untested_functions}[/dim]")
    table.add_row("Execution Time", f"{result.summary.duration_ms:.2f} ms")

    console.print(table)
    console.print()


def cmd_run(args: argparse.Namespace) -> int:
    """Executes the run command."""
    try:
        results = run_suite(
            project_root=args.project,
            tests_path_or_content=args.tests,
            filter_file=args.filter_file,
            filter_function=args.filter_function,
            filter_test_id=args.filter_test,
            include_untested=not args.no_untested,
        )
    except Exception as exc:
        console.print(f"[bold red]Execution Error:[/bold red] {exc}")
        return 2

    if args.export_md:
        md = export_suite_to_markdown(results)
        if args.output:
            Path(args.output).resolve().write_text(md, encoding="utf-8")
            console.print(f"[bold green]Exported LLM Markdown report to:[/bold green] {args.output}")
        else:
            print(md)
        return 0

    if args.json:
        console.print_json(results.model_dump_json(indent=2))
    else:
        _print_rich_results(results, verbose=args.verbose)

    if results.summary.failed > 0 or results.summary.errors > 0 or results.summary.unresolved > 0:
        return 1
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    """Exports test suite results and function code to LLM Markdown format."""
    try:
        results = run_suite(
            project_root=args.project,
            tests_path_or_content=args.tests,
            filter_file=args.filter_file,
            filter_function=args.filter_function,
            include_untested=True,
        )
    except Exception as exc:
        console.print(f"[bold red]Export Error:[/bold red] {exc}")
        return 2

    md = export_suite_to_markdown(
        suite_result=results,
        scope=args.scope,
        file_filter=args.filter_file,
        function_filter=args.filter_function,
    )

    if args.output:
        out_path = Path(args.output).resolve()
        out_path.write_text(md, encoding="utf-8")
        console.print(f"[bold green]Exported LLM Markdown report to:[/bold green] {out_path}")
    else:
        print(md)
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    """Inspects codebase functions via AST scanner."""
    root = Path(args.project).resolve()
    console.print(f"\n[bold cyan]Scanning codebase for functions:[/bold cyan] {root}\n")
    registry = discover_codebase(root)

    total_funcs = 0
    tree = Tree(f"[bold white]{root.name}[/bold white]")

    for file_p, f_meta in registry.files.items():
        file_branch = tree.add(f"[bold white]{file_p}[/bold white] ({len(f_meta.functions)} functions)")
        for fn_name, fn_meta in f_meta.functions.items():
            total_funcs += 1
            doc_snippet = f" - [italic dim]{fn_meta.docstring}[/italic dim]" if fn_meta.docstring else ""
            file_branch.add(f"[cyan]{fn_name}[/cyan][dim]{fn_meta.signature}[/dim]{doc_snippet}")

    console.print(tree)
    console.print(f"\n[bold green]Total functions discovered:[/bold green] {total_funcs}\n")
    return 0


def cmd_ui(args: argparse.Namespace) -> int:
    """Launches the API server and serves the React dashboard."""
    import uvicorn
    from ant_tester.api import create_app

    app = create_app(
        default_project=str(Path(args.project).resolve()) if args.project else None,
        default_tests=str(Path(args.tests).resolve()) if args.tests else None,
    )

    console.print(Panel(
        f"[bold green]Starting Ant Tester Server & Dashboard[/bold green]\n\n"
        f"Open your browser at: [bold cyan]http://{args.host}:{args.port}[/bold cyan]\n"
        f"Project Root: [white]{args.project or 'None'}[/white]\n"
        f"Tests File: [white]{args.tests or 'None'}[/white]",
        title="Ant Tester Dashboard",
    ))

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        prog="ant-tester",
        description="Ant Tester: Python function-level test execution and visualization platform.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Command: run
    run_parser = subparsers.add_parser("run", help="Run tests against a project")
    run_parser.add_argument("--project", "-p", required=True, help="Path to Python codebase directory")
    run_parser.add_argument("--tests", "-t", required=True, help="Path to test JSON file")
    run_parser.add_argument("--filter-file", help="Only run tests for matching file path")
    run_parser.add_argument("--filter-function", help="Only run tests for matching function name")
    run_parser.add_argument("--filter-test", help="Only run a specific test ID")
    run_parser.add_argument("--verbose", "-v", action="store_true", help="Print verbose descriptions for all tests")
    run_parser.add_argument("--json", action="store_true", help="Output results in raw JSON format")
    run_parser.add_argument("--export-md", action="store_true", help="Output results in LLM-readable Markdown")
    run_parser.add_argument("--output", "-o", help="File to write exported output to")
    run_parser.add_argument("--no-untested", action="store_true", help="Do not include untested functions in results")

    # Command: export
    export_parser = subparsers.add_parser("export", help="Export test results & code to LLM Markdown")
    export_parser.add_argument("--project", "-p", required=True, help="Path to Python codebase directory")
    export_parser.add_argument("--tests", "-t", default=None, help="Path to test JSON file")
    export_parser.add_argument("--output", "-o", default=None, help="Output markdown file path (defaults to stdout)")
    export_parser.add_argument("--scope", default="all", choices=["all", "file", "function", "failed_only"])
    export_parser.add_argument("--filter-file", help="Only export for matching file path")
    export_parser.add_argument("--filter-function", help="Only export for matching function name")

    # Command: inspect
    inspect_parser = subparsers.add_parser("inspect", help="Scan codebase functions via AST")
    inspect_parser.add_argument("--project", "-p", default=".", help="Path to Python codebase directory")

    # Command: ui / serve
    ui_parser = subparsers.add_parser("ui", aliases=["serve"], help="Start API and Web UI Dashboard")
    ui_parser.add_argument("--project", "-p", default=".", help="Default project root path")
    ui_parser.add_argument("--tests", "-t", default=None, help="Default test JSON file path")
    ui_parser.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    ui_parser.add_argument("--port", type=int, default=8000, help="Port number (default: 8000)")

    parsed_args = parser.parse_args(argv)

    if not parsed_args.command:
        parser.print_help()
        return 0

    if parsed_args.command == "run":
        return cmd_run(parsed_args)
    elif parsed_args.command == "export":
        return cmd_export(parsed_args)
    elif parsed_args.command == "inspect":
        return cmd_inspect(parsed_args)
    elif parsed_args.command in ("ui", "serve"):
        return cmd_ui(parsed_args)

    return 0


if __name__ == "__main__":
    sys.exit(main())
