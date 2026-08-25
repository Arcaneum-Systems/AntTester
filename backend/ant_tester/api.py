"""FastAPI REST API server for Ant Tester."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional
from fastapi import FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ant_tester.discovery import discover_codebase
from ant_tester.exporter import export_suite_to_markdown
from ant_tester.loader import load_test_suite_from_file, load_test_suite_from_json
from ant_tester.models import DiscoveryRegistry, SuiteResult
from ant_tester.runner import run_discovery_only, run_suite
from ant_tester.schema import TestSuiteSchema


class ProjectLoadRequest(BaseModel):
    root_path: str = Field(..., description="Root path of the target Python codebase")


class TestsLoadRequest(BaseModel):
    tests_path: Optional[str] = Field(default=None, description="Path to the test JSON file")
    tests_json: Optional[str] = Field(default=None, description="Raw test JSON string content")
    project_path: Optional[str] = Field(default=None, description="Optional project path for resolution")


class RunRequest(BaseModel):
    project_path: Optional[str] = Field(default=None, description="Path to the target codebase")
    tests_path: Optional[str] = Field(default=None, description="Path to the test JSON file")
    tests_json: Optional[str] = Field(default=None, description="Raw test JSON string content")
    filter_file: Optional[str] = Field(default=None, description="Optional file filter")
    filter_function: Optional[str] = Field(default=None, description="Optional function filter")
    filter_test_id: Optional[str] = Field(default=None, description="Optional test ID filter")


class FunctionSourceResponse(BaseModel):
    file: str
    function: str
    signature: Optional[str] = None
    docstring: Optional[str] = None
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    source_code: Optional[str] = None


class ServerState:
    """Holds running state for the API server."""

    def __init__(self, default_project: Optional[str] = None, default_tests: Optional[str] = None):
        self.default_project: Optional[str] = default_project
        self.default_tests: Optional[str] = default_tests
        self.raw_tests_json: Optional[str] = None
        self.latest_registry: Optional[DiscoveryRegistry] = None
        self.latest_suite_schema: Optional[TestSuiteSchema] = None
        self.latest_results: Optional[SuiteResult] = None


def create_app(default_project: Optional[str] = None, default_tests: Optional[str] = None) -> FastAPI:
    """App factory for creating and configuring the FastAPI app."""
    app = FastAPI(
        title="Ant Tester API",
        description="Function-level test execution and visualization REST API",
        version="0.1.0",
    )
    state = ServerState(default_project=default_project, default_tests=default_tests)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    async def health_check() -> Dict[str, Any]:
        return {
            "status": "ok",
            "version": "0.1.0",
            "default_project": state.default_project,
            "default_tests": state.default_tests,
            "has_tests_loaded": bool(state.default_tests or state.raw_tests_json or state.latest_suite_schema),
        }

    @app.post("/api/project/load")
    async def load_project(req: ProjectLoadRequest) -> SuiteResult:
        """Discover a new project and invalidate test state from the previous project."""
        root = Path(req.root_path).resolve()
        if not root.exists() or not root.is_dir():
            raise HTTPException(status_code=404, detail=f"Project root does not exist or is not a directory: {root}")

        state.default_project = str(root)
        # A project switch is a hard context boundary. Never allow an uploaded suite from
        # project A to silently execute against project B.
        state.default_tests = None
        state.raw_tests_json = None
        state.latest_suite_schema = None
        baseline = run_discovery_only(root)
        state.latest_registry = discover_codebase(root)
        state.latest_results = baseline
        return baseline

    @app.post("/api/tests/upload")
    async def upload_tests_file(file: UploadFile = File(...)) -> Dict[str, Any]:
        """Receives a test JSON file upload directly from the browser."""
        try:
            content_bytes = await file.read()
            json_text = content_bytes.decode("utf-8")
            suite = load_test_suite_from_json(json_text)
            state.raw_tests_json = json_text
            state.latest_suite_schema = suite
            return {
                "status": "success",
                "filename": file.filename,
                "schema_version": suite.schema_version,
                "total_files": len(suite.files),
                "total_tests": sum(len(fn.tests) for f in suite.files.values() for fn in f.functions.values()),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to parse uploaded test JSON: {exc}")

    @app.post("/api/tests/load")
    async def load_tests(req: TestsLoadRequest) -> Dict[str, Any]:
        if req.tests_path:
            path = Path(req.tests_path).resolve()
            if not path.exists():
                raise HTTPException(status_code=404, detail=f"Test file does not exist: {path}")
            suite, _ = load_test_suite_from_file(path)
            state.default_tests = str(path)
            state.raw_tests_json = None
        elif req.tests_json:
            suite = load_test_suite_from_json(req.tests_json)
            state.raw_tests_json = req.tests_json
        elif state.default_tests:
            suite, _ = load_test_suite_from_file(state.default_tests)
        elif state.raw_tests_json:
            suite = load_test_suite_from_json(state.raw_tests_json)
        else:
            raise HTTPException(status_code=400, detail="Must provide 'tests_path' or 'tests_json'.")

        state.latest_suite_schema = suite
        return {
            "schema_version": suite.schema_version,
            "project": suite.project.model_dump() if suite.project else None,
            "files": {
                f_name: {
                    "functions": {fn_name: {"tests_count": len(fn_schema.tests)} for fn_name, fn_schema in f_schema.functions.items()}
                }
                for f_name, f_schema in suite.files.items()
            },
        }

    @app.post("/api/run")
    async def run_tests(req: RunRequest) -> SuiteResult:
        project_root = req.project_path or state.default_project or "."
        resolved_root = Path(project_root).resolve()
        if not resolved_root.exists() or not resolved_root.is_dir():
            raise HTTPException(status_code=404, detail=f"Project root not found or is not a directory: {resolved_root}")

        if req.tests_json:
            tests_source = req.tests_json
        elif req.tests_path:
            tests_source = req.tests_path
        elif state.raw_tests_json:
            tests_source = state.raw_tests_json
        elif state.default_tests:
            tests_source = state.default_tests
        else:
            return run_discovery_only(resolved_root)

        try:
            results = run_suite(
                project_root=resolved_root,
                tests_path_or_content=tests_source,
                filter_file=req.filter_file,
                filter_function=req.filter_function,
                filter_test_id=req.filter_test_id,
            )
            state.latest_results = results
            state.default_project = str(resolved_root)
            return results
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))

    @app.get("/api/results")
    async def get_results() -> SuiteResult:
        if state.latest_results is None:
            if state.default_project:
                state.latest_results = run_discovery_only(state.default_project)
            else:
                raise HTTPException(status_code=404, detail="No project or test results loaded yet.")
        return state.latest_results

    @app.get("/api/export/markdown")
    async def export_markdown(
        scope: str = Query("all", description="Scope: all, file, function, failed_only"),
        file: Optional[str] = Query(None, description="Optional file filter"),
        function: Optional[str] = Query(None, description="Optional function filter"),
    ):
        """Generates and downloads a self-contained Markdown report for LLM ingestion."""
        if state.latest_results is None:
            if state.default_project:
                state.latest_results = run_discovery_only(state.default_project)
            else:
                raise HTTPException(status_code=404, detail="No test results available to export.")

        md_content = export_suite_to_markdown(
            suite_result=state.latest_results,
            scope=scope,
            file_filter=file,
            function_filter=function,
        )
        project_slug = state.latest_results.project_name.lower().replace(" ", "-")
        filename = f"{project_slug}-ant-tester-export.md"
        return Response(content=md_content, media_type="text/markdown", headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    @app.get("/api/function/source")
    async def get_function_source(
        file: str = Query(..., description="File path relative to project root"),
        function: str = Query(..., description="Function or method name"),
        project_root: Optional[str] = Query(None, description="Optional override for project root"),
    ) -> FunctionSourceResponse:
        root = Path(project_root or state.default_project or ".").resolve()
        target_file = (root / file).resolve()
        try:
            target_file.relative_to(root)
        except ValueError:
            raise HTTPException(status_code=400, detail="File path must remain inside the project root.")
        if not target_file.exists() or not target_file.is_file():
            raise HTTPException(status_code=404, detail=f"File not found: {target_file}")

        normalized_file = file.replace("\\", "/").lstrip("/")
        discovered_file = discover_codebase(root).files.get(normalized_file)
        if not discovered_file or function not in discovered_file.functions:
            raise HTTPException(status_code=404, detail=f"Function '{function}' was not discovered in '{normalized_file}'.")

        func_meta = discovered_file.functions[function]
        return FunctionSourceResponse(
            file=normalized_file,
            function=function,
            signature=func_meta.signature,
            docstring=func_meta.docstring,
            line_start=func_meta.line_start,
            line_end=func_meta.line_end,
            source_code=func_meta.source_code,
        )

    static_dirs = [Path(__file__).parent.parent.parent / "frontend" / "dist", Path(__file__).parent / "static"]
    for static_dir in static_dirs:
        if static_dir.exists() and (static_dir / "index.html").exists():
            app.mount("/assets", StaticFiles(directory=str(static_dir / "assets")), name="assets")

            @app.get("/{full_path:path}")
            async def serve_spa(full_path: str):
                if full_path.startswith("api"):
                    raise HTTPException(status_code=404, detail="Not Found")
                target_path = static_dir / full_path
                if target_path.is_file():
                    return FileResponse(target_path)
                return FileResponse(static_dir / "index.html")
            break

    return app


app = create_app()
