<p align="center">
  <img src="assets/logo.png" alt="Ant Tester logo" width="180" />
</p>

<h1 align="center">🐜 Ant Tester</h1>
<p align="center"><b>Give your functions the tests they deserve — write them once, run them anywhere.</b></p>

<p align="center">
  <img alt="status" src="https://img.shields.io/badge/status-MVP%20in%20progress-orange" />
  <img alt="python" src="https://img.shields.io/badge/python-3.11%2B-blue" />
  <img alt="license" src="https://img.shields.io/badge/license-MIT-lightgrey" />
</p>

---

## What is Ant Tester?

Ant Tester is a **Python function-level test execution and visualization
platform**. Point it at a codebase and a standardized JSON test file, and
it will run every test case against the matching function, compare the
actual output to the expected ("golden") output, and give you a clean
dashboard — organized **file → function → test case** — to see exactly
what passed, what failed, and why.

It does **not** require an LLM. The JSON is a plain, stable contract. You
can write it by hand today; a pluggable LLM-based generator that produces
the same JSON is planned as an optional add-on, never a requirement.

## Why?

If you've ever asked an LLM to generate test cases for a function, you've
seen output like:

> *"Tests the function with an empty input to verify it correctly handles
> the edge case."*

...followed by an input and an expected output. That's genuinely useful —
but there's usually no lightweight way to actually **run** it, track it,
and see pass/fail without hand-wiring it into `pytest` and losing the
explanation along the way. Ant Tester keeps the input, the expected
output, and the explanation together, executes it for real, and shows you
the result — whether the JSON came from an LLM or from you.

## How it works

```mermaid
flowchart TD
    A[Python Codebase] --> C[Ant Tester Core]
    B[Test JSON] --> C
    C --> D[Execute Test Cases]
    D --> E[Compare Actual vs Golden Output]
    E --> F[PASS / FAIL / ERROR]
    F --> G[Dashboard]

    H[LLM Test Generator — optional, future] -.-> B
```

Both of these paths work identically, because Ant Tester only ever sees
the JSON:

```
LLM        → tests.json → Ant Tester
Human      → tests.json → Ant Tester
```

## Features

- 📂 **File → function → test navigation** — browse your whole project's
  tests hierarchically, not as a flat list.
- ✅ **Real execution, real comparison** — actual output vs. golden output,
  including expected-exception tests and float tolerance matching.
- 📝 **Descriptions preserved** — the short natural-language explanation
  that comes with a test case is shown alongside it, not thrown away.
- 🔢 **No hardcoded test counts** — a function can have 1 test or 20; the
  JSON decides.
- 🔍 **Open Function, on demand** — full source is one click away, kept out
  of the main test view so the dashboard stays readable.
- 🚫 **Zero LLM dependency in the core** — no API keys, no network calls,
  no vendor lock-in to run your tests.

## Test JSON format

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

The full schema — including optional float tolerance, timeouts, and
resolution states — is documented in [`docs/ANT_TESTER_SPEC.md`](docs/ANT_TESTER_SPEC.md).

## Quick start

```bash
# Install backend dependencies
cd backend
pip install -e .

# Run CLI tests
ant-tester run --project ../examples/sample_project --tests ../examples/sample_tests.json

# Start Web UI Dashboard
ant-tester ui --project ../examples/sample_project --tests ../examples/sample_tests.json
```

---

<p align="center"><sub>Built one test case at a time. 🐜</sub></p>
