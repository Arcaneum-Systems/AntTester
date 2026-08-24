# Ant Tester — Technical Build Specification

> This document is the build spec for Ant Tester. It expands the product definition into concrete architecture, schema, module boundaries, API surface, and execution contracts.

---

## 1. What we're building

**Ant Tester** is a Python function-level test execution and visualization platform. It is deliberately **not** an LLM product. It consumes:

1. A Python codebase (a directory of `.py` files).
2. A standardized JSON test file describing test cases for functions in that codebase — input, expected ("golden") output, and a short natural-language description of what the test checks.

It then discovers the functions, executes the tests against them, compares actual output to golden output, and presents everything in a dashboard organized **file → function → test case**, with an "Open Function" action to view full source separately from the test view.

The JSON can be handwritten by a human today. An LLM-based generator that produces the same JSON is an explicit **future, optional** add-on — it must never become a hard dependency of the core system.

---

## 2. Design principles

- **No LLM in the core.** Nothing in discovery, loading, execution, comparison, or the dashboard requires an API key or network call to an LLM provider.
- **The JSON is the contract.** Whether a human or an LLM produced it, Ant Tester treats it identically.
- **No hardcoded test counts.** A function may have 0, 1, or N tests. The JSON — not the code — determines this.
- **The dashboard shows results, not source.** Full function source is reachable via "Open Function," never inlined into the test list.
- **Robust error resilience.** Unresolvable functions, syntax errors in user files, or unhandled exceptions in tested functions are cleanly captured and reported as distinct states (`UNRESOLVED`, `FAIL`, `ERROR`).

---

## 3. System architecture

```mermaid
flowchart TD
    A[Python Codebase] --> C[Ant Tester Core]
    B[Test JSON] --> C
    C --> D[Discovery: scan functions via AST]
    C --> E[Loader: validate JSON against schema]
    D --> F[Resolver: map JSON entries to callables]
    E --> F
    F --> G[Executor: run each test case]
    G --> H[Comparator: actual vs golden]
    H --> I[Result: PASS / FAIL / ERROR]
    I --> J[REST API]
    J --> K[Dashboard UI]

    L[LLM Test Generator — optional, future, out-of-core] -.produces.-> B
```

---

## 4. Test JSON schema (v1)

```json
{
  "schema_version": "1.0",
  "project": {
    "name": "my-project",
    "root": "."
  },
  "files": {
    "calculator.py": {
      "functions": {
        "add": {
          "tests": [
            {
              "id": "add_basic",
              "description": "Adds two positive integers.",
              "input": { "args": [2, 3], "kwargs": {} },
              "golden_output": { "type": "value", "value": 5 }
            },
            {
              "id": "add_negative",
              "description": "Adds a positive and a negative number to check sign handling.",
              "input": { "args": [10, -4], "kwargs": {} },
              "golden_output": { "type": "value", "value": 6 }
            }
          ]
        },
        "divide": {
          "tests": [
            {
              "id": "divide_by_zero",
              "description": "Divides by zero to verify the function raises the expected error.",
              "input": { "args": [10, 0], "kwargs": {} },
              "golden_output": {
                "type": "exception",
                "exception_type": "ZeroDivisionError"
              }
            }
          ]
        }
      }
    }
  }
}
```

### Field reference

| Field | Required | Notes |
|---|---|---|
| `schema_version` | yes | Version of the schema format (e.g. `"1.0"`) |
| `project.name` | no | Name of the project |
| `project.root` | no | Root directory of the codebase relative to test JSON or absolute |
| `files.<path>.functions.<name>.tests` | yes | Array of test cases |
| `test.id` | yes | Unique within the function |
| `test.description` | yes | Short natural-language explanation |
| `test.input.args` | yes | Positional arguments list |
| `test.input.kwargs` | no (default `{}`) | Keyword arguments map |
| `test.golden_output.type` | yes | `"value"` or `"exception"` |
| `test.golden_output.value` | if type=value | Expected return value (supports primitives, lists, dicts) |
| `test.golden_output.exception_type` | if type=exception | Exception class name (e.g. `"ValueError"`) |
| `test.golden_output.exception_message_contains` | no | Substring match against `str(exception)` |
| `test.float_tolerance` | no | Numeric tolerance (`abs_tol` and `rel_tol` or scalar) |
| `test.timeout_seconds` | no (default `5.0`) | Timeout in seconds |
| `test.tags` | no | Array of string tags |

---

## 5. REST API surface

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/project/load` | Scans codebase via AST and returns file/function metadata |
| `POST` | `/api/tests/load` | Validates test JSON and returns test structure |
| `POST` | `/api/run` | Runs full suite or filtered subset and returns `SuiteResult` |
| `GET` | `/api/results` | Returns last run's `SuiteResult` |
| `GET` | `/api/function/source` | Query params: `file`, `function` -> Returns source code snippet & metadata |
| `GET` | `/api/health` | Service health status |
