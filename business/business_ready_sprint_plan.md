# Theta — Business-Ready Sprint Plan

This document translates the six priorities from the **Recommended Next Phase** section of `mvp_sprint_specs.md` into self-contained, ordered sprints. Each sprint is executable in isolation once its declared prerequisites exist. All paths are relative to the repo root unless stated otherwise.

**Scope:** Product hardening only. No changes to `theta/theta_core/` or `theta/evals/` internal simulation code.

**Starting point:** All four technical MVP sprints (Sprints 1–4) are complete and `executive_report.json` can be produced end-to-end.

---

## Conventions

- **Extend** means: add to an existing file without rewriting what is already there.
- **Create** means: new file; no equivalent exists in `theta_mvp/` yet.
- **Gate** means: a human review or sign-off step that must be completed before the sprint is considered done.
- All new modules live under `theta_mvp/` unless explicitly noted.

---

## Sprint Dependencies

```
Sprint 5 ──► Sprint 6 ──► Sprint 7
(Delivery    (Trust         (Packaging)
 Surface)     Layer)
    │
    ▼
Sprint 8 ──► Sprint 9 ──► Sprint 10
(Commercial  (Operator      (Production
 Readiness)   Workflow)      Safeguards)
```

Sprints 5 and 8 can begin in parallel. Sprint 9 requires Sprint 5 (the API surface must exist before operator workflow tools are built on top of it). Sprint 10 requires Sprint 5 for the same reason.

---

## Sprint 5 — Delivery Surface

**Phase:** 4
**Prerequisite:** Sprints 1–4 complete (`executive_report.json` producible from CLI)
**Milestone output:** A running FastAPI HTTP service accepts a JSON problem definition, runs the full engine, and returns a validated executive report. Direct YAML editing is no longer required for basic operation.

### Files to Create

```
theta_mvp/api/server.py
theta_mvp/api/schemas/http_request.py
theta_mvp/api/schemas/http_response.py
```

### Files to Extend

```
theta_mvp/api/main.py          — add --serve flag that starts the HTTP server
```

### `api/schemas/http_request.py`

Mirror `ProblemDefinition` and `EvaluationConfig` as a single flattened HTTP request body so callers do not need to supply two separate YAML files.

```python
from pydantic import BaseModel, Field
from typing import Annotated

class PayloadInput(BaseModel):
    mass_kg_range: Annotated[list[float], Field(min_length=2, max_length=2)]
    dimensions_mm_max: Annotated[list[float], Field(min_length=3, max_length=3)]

class WorkspaceInput(BaseModel):
    pick_zone_m: Annotated[list[float], Field(min_length=3, max_length=3)]
    place_zone_m: Annotated[list[float], Field(min_length=3, max_length=3)]

class AnalysisRequest(BaseModel):
    project_name: str
    throughput_target_pph: float = Field(gt=0)
    payload: PayloadInput
    workspace: WorkspaceInput
    max_capex_usd: float = Field(gt=0)
    max_footprint_m2: float = Field(gt=0)
    allowed_families: list[str] | None = None   # None = all supported families
    throughput_importance: float = Field(ge=0.0, le=1.0, default=0.5)
    cost_importance: float = Field(ge=0.0, le=1.0, default=0.3)
    footprint_importance: float = Field(ge=0.0, le=1.0, default=0.2)
    seed: int = Field(default=42)
    total_candidates: int = Field(ge=1, le=200, default=30)
```

### `api/schemas/http_response.py`

```python
from pydantic import BaseModel

class MetricsSummary(BaseModel):
    throughput_pph: float
    capex_estimated: float
    utilisation_pct: float
    footprint_m2: float

class ShortlistEntry(BaseModel):
    rank: int
    candidate_id: str
    family: str
    metrics: MetricsSummary
    tradeoffs: list[str]
    failure_modes: list[str]
    decision_ready: bool        # True if weighted_score margin vs next rank >= threshold

class AnalysisResponse(BaseModel):
    project_name: str
    run_id: str                 # UUID assigned at request time; used for rerun and audit
    feasible_count: int
    shortlist: list[ShortlistEntry]
    recommendation_strength: str  # "decision-ready" | "needs-more-study"
    generated_at: str
```

### `api/server.py`

```python
"""FastAPI server. Start with: uvicorn theta_mvp.api.server:app --reload"""
import uuid
from fastapi import FastAPI, HTTPException
from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.api.schemas.http_response import AnalysisResponse

app = FastAPI(title="Theta Architecture Decision Engine", version="1.0")

@app.post("/analyse", response_model=AnalysisResponse)
def analyse(request: AnalysisRequest) -> AnalysisResponse:
    """
    Full pipeline: validate → generate → score → rank → report.
    Internally delegates to the same functions used by the CLI.
    run_id is assigned here and threaded through to the audit log (Sprint 10).
    """
    run_id = str(uuid.uuid4())
    # ... delegate to existing engine functions ...
    ...

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
```

### Acceptance Criteria

1. `POST /analyse` with a valid JSON body returns HTTP 200 and an `AnalysisResponse` that passes Pydantic validation.
2. `POST /analyse` with an invalid body (e.g. negative `max_capex_usd`) returns HTTP 422 with a field-level error message — no stack trace exposed.
3. `POST /analyse` with `allowed_families: ["scara"]` returns HTTP 422 with `"Unsupported families"` in the error detail.
4. `GET /health` returns HTTP 200 `{"status": "ok"}`.
5. The response `run_id` is a valid UUID and is unique across two identical consecutive requests.
6. `recommendation_strength` equals `"decision-ready"` when the top candidate's weighted score margin over rank-2 meets or exceeds the threshold defined in Sprint 8; otherwise `"needs-more-study"`.

---

## Sprint 6 — Trust Layer

**Phase:** 4
**Prerequisite:** Sprint 5 complete (HTTP response schema exists)
**Milestone output:** Every executive report contains an `assumptions` block and a `scope` block. A reference scenario library of at least 3 validated scenarios exists and passes a regression check.

### Files to Create

```
theta_mvp/api/schemas/trust_block.py
theta_mvp/reporting/assumptions.py
examples/reference_scenarios/scenario_01_standard_packing.yaml
examples/reference_scenarios/scenario_02_high_throughput.yaml
examples/reference_scenarios/scenario_03_tight_budget.yaml
examples/reference_scenarios/expected_outcomes.yaml
theta_mvp/tests/test_reference_scenarios.py
```

### Files to Extend

```
theta_mvp/api/schemas/executive_report.py   — add assumptions and scope fields
theta_mvp/reporting/executive_brief.py      — populate assumptions and scope in build_executive_report
```

### `api/schemas/trust_block.py`

```python
from pydantic import BaseModel
from typing import Literal

class AssumptionsBlock(BaseModel):
    fixed_assumptions: list[str]      # e.g. ["Single-shift operation assumed", "No conveyor integration"]
    confidence_level: Literal["high", "medium", "low"]
    confidence_rationale: str         # 1–2 sentences explaining the confidence rating
    advisory_conditions: list[str]    # Conditions under which output should be treated as advisory only

class ScopeBlock(BaseModel):
    in_scope_task_classes: list[str]
    out_of_scope_task_classes: list[str]
    out_of_scope_rationale: str
```

### `reporting/assumptions.py`

```python
from theta_mvp.api.schemas.trust_block import AssumptionsBlock, ScopeBlock
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics
from theta_mvp.search_engine.constraints import CandidateConstraints

# Fixed assumptions that apply to all v1.0 analyses — maintained here, not generated dynamically
_FIXED_ASSUMPTIONS = [
    "Single-shift operation (one 8-hour production window per day).",
    "No conveyor, AGV, or upstream buffer integration modelled.",
    "Payload dimensions are uniform across all picks within the scenario.",
    "Cell layout is fixed; no dynamic replanning of robot placement.",
    "CapEx estimate uses benchmark cost model v1.0; actual vendor quotes may differ by ±20%.",
]

_IN_SCOPE = [
    "Pick-and-place with fixed payload mass and dimensions within supplied range.",
    "Single-station, bounded workspace with defined pick and place zones.",
    "Throughput targets between 600 pph and 7200 pph.",
]

_OUT_OF_SCOPE = [
    "Deformable or fragile payload handling.",
    "Multi-station or conveyor-integrated layouts.",
    "Collaborative robot (cobot) families.",
    "SCARA configurations (not modelled in v1.0).",
]

def build_assumptions_block(
    shortlist: list[CandidateMetrics],
    constraints: CandidateConstraints,
) -> AssumptionsBlock:
    """
    Derives confidence level from score margin and capex proximity:
    - high: top candidate margin >= 10% AND capex < 0.8 * max_capex_usd
    - medium: top candidate margin >= 5% OR capex < 0.9 * max_capex_usd
    - low: otherwise
    """
    ...

def build_scope_block() -> ScopeBlock:
    return ScopeBlock(
        in_scope_task_classes=_IN_SCOPE,
        out_of_scope_task_classes=_OUT_OF_SCOPE,
        out_of_scope_rationale=(
            "v1.0 benchmark covers fixed-payload pick-and-place only. "
            "Scenarios outside this class have not been validated and should not be used for procurement decisions."
        ),
    )
```

### Reference Scenario Format (`expected_outcomes.yaml`)

```yaml
# Maps scenario filename to its expected top-ranked family and minimum feasible_count.
# Used by test_reference_scenarios.py to detect regressions.
scenario_01_standard_packing:
  expected_rank_1_family: "cartesian"
  min_feasible_count: 5
scenario_02_high_throughput:
  expected_rank_1_family: "gantry"
  min_feasible_count: 3
scenario_03_tight_budget:
  expected_rank_1_family: "rod_link"
  min_feasible_count: 1
```

### `tests/test_reference_scenarios.py`

```python
"""
Regression test: run each reference scenario through the full engine and
assert that rank-1 family and minimum feasible count match expected_outcomes.yaml.
"""
import yaml
import pytest
from pathlib import Path

SCENARIOS_DIR = Path("examples/reference_scenarios")
EXPECTED = yaml.safe_load((SCENARIOS_DIR / "expected_outcomes.yaml").read_text())

@pytest.mark.parametrize("scenario_name", list(EXPECTED.keys()))
def test_reference_scenario(scenario_name: str) -> None:
    ...  # load scenario YAML, run engine, assert family and feasible count
```

### Acceptance Criteria

1. `build_executive_report(...)` returns a dict that includes `assumptions` and `scope` keys and passes `validate_executive_report()` after the schema extension.
2. `AssumptionsBlock.confidence_level` is `"high"` when the score margin between rank-1 and rank-2 is ≥ 10% and capex is < 80% of the cap.
3. `AssumptionsBlock.confidence_level` is `"low"` when margin < 5% and capex > 90% of the cap.
4. `pytest theta_mvp/tests/test_reference_scenarios.py` passes for all three reference scenarios.
5. Changing the seed on a reference scenario does not break the test (rank-1 family is seed-stable for well-separated scenarios).
6. The `scope` block always lists at least two in-scope and two out-of-scope task classes.

---

## Sprint 7 — Operationalization

**Phase:** 4
**Prerequisite:** Sprint 6 complete (engine runs reliably through all reference scenarios)
**Milestone output:** The system can be installed and run outside the repo by a non-developer using a single documented command sequence. A one-command smoke run passes in a clean environment.

### Files to Create

```
theta_mvp/smoke_test.py
INSTALL.md
pyproject_business_ready.toml    (or extend existing theta_mvp pyproject.toml)
```

### Files to Extend

```
theta/pyproject.toml             — ensure theta_mvp is declared as an installable package with pinned deps
```

### `smoke_test.py`

```python
"""
One-command deployment verification.
Usage: python -m theta_mvp.smoke_test
Exit 0 = healthy. Exit 1 = failure with printed diagnosis.
"""
import sys
import json
import subprocess

_SMOKE_PROBLEM = "examples/reference_scenarios/scenario_01_standard_packing.yaml"
_SMOKE_CONFIG  = "examples/evaluation_config.yaml"

def run_smoke() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "theta_mvp.api.main",
         "--problem", _SMOKE_PROBLEM,
         "--config",  _SMOKE_CONFIG,
         "--rank"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print(f"[SMOKE FAIL] CLI exited {result.returncode}")
        print(result.stderr)
        sys.exit(1)
    try:
        output = json.loads(result.stdout)
        assert output["feasible_count"] > 0, "No feasible candidates returned"
        assert len(output.get("shortlist", [])) >= 1, "Shortlist is empty"
    except (json.JSONDecodeError, AssertionError, KeyError) as exc:
        print(f"[SMOKE FAIL] Output validation error: {exc}")
        sys.exit(1)
    print("[SMOKE PASS] Theta engine is operational.")

if __name__ == "__main__":
    run_smoke()
```

### `INSTALL.md`

Document the following steps for a non-developer operator:

1. Python version requirement (3.11+).
2. `pip install -e theta/` to install `theta_benchmark` and its deps.
3. `pip install -e theta_mvp/` to install the MVP package.
4. `python -m theta_mvp.smoke_test` to verify the installation.
5. `uvicorn theta_mvp.api.server:app` to start the HTTP service.
6. How to supply a custom `problem_definition.yaml` via the CLI or API.
7. Where results and run logs are stored.

### Acceptance Criteria

1. `python -m theta_mvp.smoke_test` exits 0 in a fresh virtual environment after following `INSTALL.md` steps exactly.
2. `python -m theta_mvp.smoke_test` exits 1 with a human-readable diagnosis when the engine is misconfigured (e.g. missing dependency).
3. `pip install -e theta/ && pip install -e theta_mvp/` resolves without dependency conflicts on Python 3.11.
4. `INSTALL.md` contains no steps that require editing source files or repo configuration.
5. The HTTP service starts with `uvicorn theta_mvp.api.server:app` and passes `GET /health` within 10 seconds of startup.

---

## Sprint 8 — Commercial Readiness

**Phase:** 4
**Prerequisite:** Sprint 5 complete (`AnalysisResponse` schema exists)
**Milestone output:** Executive report output uses plain business language. A numeric decision-threshold is defined and applied. The report explicitly distinguishes decision-ready from needs-more-study recommendations. Product owner has signed off on report language.

### Files to Create

```
theta_mvp/reporting/decision_threshold.py
theta_mvp/reporting/business_language.py
```

### Files to Extend

```
theta_mvp/reporting/executive_brief.py   — apply business language relabelling
theta_mvp/api/schemas/executive_report.py — add recommendation_strength and confidence fields
```

### `reporting/decision_threshold.py`

```python
"""
Defines when a recommendation is strong enough to support a procurement decision.

decision-ready:   weighted_score_margin >= DECISION_MARGIN_THRESHOLD
                  AND top candidate capex <= CAPEX_HEADROOM_FRACTION * max_capex_usd
                  AND confidence_level != "low"

needs-more-study: anything else
"""
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics

DECISION_MARGIN_THRESHOLD: float = 0.08   # 8% score gap between rank-1 and rank-2
CAPEX_HEADROOM_FRACTION: float = 0.92     # rank-1 capex must be <= 92% of the cap

def evaluate_decision_strength(
    shortlist: list[CandidateMetrics],
    max_capex_usd: float,
    confidence_level: str,       # "high" | "medium" | "low"  from AssumptionsBlock
) -> str:
    """Returns "decision-ready" or "needs-more-study"."""
    if len(shortlist) < 2:
        return "needs-more-study"
    margin = (shortlist[0].weighted_score - shortlist[1].weighted_score) / max(abs(shortlist[1].weighted_score), 1e-9)
    capex_ok = shortlist[0].capex_estimated <= CAPEX_HEADROOM_FRACTION * max_capex_usd
    if margin >= DECISION_MARGIN_THRESHOLD and capex_ok and confidence_level != "low":
        return "decision-ready"
    return "needs-more-study"
```

### `reporting/business_language.py`

```python
"""
Maps internal metric field names and values to plain business language
for use in the executive report narrative.
"""

METRIC_LABELS: dict[str, str] = {
    "throughput_pph":    "Throughput (parts / hour)",
    "capex_estimated":   "Estimated capital cost (USD)",
    "utilisation_pct":   "Robot utilisation (%)",
    "footprint_m2":      "Cell footprint (m²)",
}

def format_capex(value: float) -> str:
    """Returns e.g. '$125,000' — no engineering notation."""
    return f"${value:,.0f}"

def capex_headroom_label(capex: float, max_capex: float) -> str:
    """Returns a plain phrase describing budget headroom."""
    headroom_pct = 100.0 * (max_capex - capex) / max_capex
    if headroom_pct >= 20:
        return f"Well within budget ({headroom_pct:.0f}% headroom)"
    if headroom_pct >= 8:
        return f"Within budget ({headroom_pct:.0f}% headroom)"
    return f"Near budget ceiling ({headroom_pct:.0f}% headroom — review before committing)"

def throughput_attainment_label(achieved_pph: float, target_pph: float) -> str:
    """Returns a plain phrase describing throughput attainment."""
    pct = 100.0 * achieved_pph / target_pph
    if pct >= 100:
        return f"Meets target ({pct:.0f}% of {target_pph:.0f} pph)"
    if pct >= 90:
        return f"Near target ({pct:.0f}% of {target_pph:.0f} pph)"
    return f"Below target ({pct:.0f}% of {target_pph:.0f} pph — may not meet throughput requirement)"
```

### Acceptance Criteria

1. The executive report JSON includes a `recommendation_strength` field set to either `"decision-ready"` or `"needs-more-study"`.
2. A scenario where rank-1 score margin < 8% produces `recommendation_strength: "needs-more-study"`.
3. A scenario where rank-1 score margin >= 8%, capex <= 92% of cap, and confidence = "high" produces `recommendation_strength: "decision-ready"`.
4. `capex_estimated` in the report is accompanied by a `capex_headroom_label` string in the `tradeoffs` list when headroom < 20%.
5. **Gate:** Product owner reviews the report output from at least one reference scenario and confirms the language is suitable for use in a sales or procurement conversation. This sign-off is recorded in `examples/reference_scenarios/expected_outcomes.yaml` as `product_owner_approved: true`.

---

## Sprint 9 — Operator Workflow

**Phase:** 5
**Prerequisite:** Sprint 5 complete (HTTP API exists and `run_id` is assigned per request)
**Milestone output:** An operator can resubmit a previous run with field overrides, compare two run outputs side-by-side, and export a finalised report to a shareable format — all without editing source files.

### Files to Create

```
theta_mvp/api/schemas/rerun_request.py
theta_mvp/api/routes/rerun.py
theta_mvp/api/routes/compare.py
theta_mvp/reporting/exporter.py
theta_mvp/api/schemas/comparison_response.py
```

### Files to Extend

```
theta_mvp/api/server.py   — mount rerun and compare routers
```

### `api/schemas/rerun_request.py`

```python
from pydantic import BaseModel

class RerunRequest(BaseModel):
    base_run_id: str             # UUID of a previous run stored in the run registry (Sprint 10)
    overrides: dict              # Partial field overrides, e.g. {"max_capex_usd": 100000}
    note: str | None = None      # Optional operator note logged alongside the run
```

### `api/routes/rerun.py`

```python
"""POST /rerun — load a previous run's inputs, apply overrides, re-execute."""
from fastapi import APIRouter, HTTPException
from theta_mvp.api.schemas.rerun_request import RerunRequest
from theta_mvp.api.schemas.http_response import AnalysisResponse

router = APIRouter()

@router.post("/rerun", response_model=AnalysisResponse)
def rerun(request: RerunRequest) -> AnalysisResponse:
    """
    1. Load the original AnalysisRequest for base_run_id from the run registry.
    2. Apply request.overrides as a shallow merge.
    3. Execute the full analysis pipeline.
    4. Return a new AnalysisResponse with a new run_id.
    """
    ...
```

### `api/schemas/comparison_response.py`

```python
from pydantic import BaseModel

class MetricDelta(BaseModel):
    metric: str
    run_a_value: float
    run_b_value: float
    delta_pct: float

class CandidateDiff(BaseModel):
    candidate_id: str
    family: str
    rank_in_a: int | None
    rank_in_b: int | None
    rank_changed: bool
    metric_deltas: list[MetricDelta]

class ComparisonResponse(BaseModel):
    run_a_id: str
    run_b_id: str
    rank_order_identical: bool
    top_candidate_changed: bool
    candidate_diffs: list[CandidateDiff]
    summary: str    # One plain-English sentence describing the most significant difference
```

### `reporting/exporter.py`

```python
"""
Exports an executive report dict to a shareable format.
v1.0 supports structured HTML only. PDF conversion is delegated to the operator's browser.
"""
from pathlib import Path
from theta_mvp.api.schemas.executive_report import ExecutiveReport

_HTML_TEMPLATE = Path(__file__).parent / "templates" / "executive_report.html.jinja2"

def export_to_html(report: ExecutiveReport, output_path: Path) -> None:
    """Renders the report to a self-contained HTML file using the Jinja2 template."""
    ...

def mark_finalised(run_id: str, operator_name: str) -> None:
    """
    Sets finalised=True and records operator_name and finalised_at timestamp
    in the run registry entry for run_id. Finalised runs are read-only.
    """
    ...
```

### Acceptance Criteria

1. `POST /rerun` with a valid `base_run_id` and `{"max_capex_usd": 80000}` override returns a new `AnalysisResponse` with a different `run_id` that reflects the lower cap.
2. `POST /rerun` with an unknown `base_run_id` returns HTTP 404.
3. `POST /compare?run_a=<id>&run_b=<id>` returns a `ComparisonResponse` with `rank_order_identical: true` when both run IDs are the same.
4. `POST /compare` with genuinely different runs returns `rank_order_identical: false` when rank-1 family differs between runs.
5. `export_to_html(report, path)` produces a valid HTML file that renders the shortlist table, recommendation strength, and assumptions block without requiring a network connection.
6. `mark_finalised(run_id, operator_name)` prevents a subsequent `/rerun` call on that `run_id` from overwriting the registry entry (returns HTTP 409 Conflict).

---

## Sprint 10 — Production Safeguards

**Phase:** 5
**Prerequisite:** Sprint 5 complete (`run_id` is assigned per request)
**Milestone output:** Every run is durably logged with inputs, outputs, and a content hash. All unhandled exceptions return a structured error response. The API requires a key for non-local access.

### Files to Create

```
theta_mvp/audit/run_registry.py
theta_mvp/audit/logger.py
theta_mvp/api/middleware/error_handler.py
theta_mvp/api/middleware/auth.py
theta_mvp/audit/schema.py
```

### Files to Extend

```
theta_mvp/api/server.py   — register error handler middleware and auth middleware
theta_mvp/api/routes/rerun.py   — call run_registry on each execution
```

### `audit/schema.py`

```python
from pydantic import BaseModel
from typing import Any

class RunRecord(BaseModel):
    run_id: str
    created_at: str                  # ISO 8601 UTC
    problem_input_hash: str          # SHA-256 of the serialised AnalysisRequest
    config_snapshot: dict[str, Any]  # Full AnalysisRequest dict stored verbatim
    output_path: str | None          # Absolute path to written executive_report.json, if any
    feasible_count: int
    recommendation_strength: str
    finalised: bool = False
    finalised_by: str | None = None
    finalised_at: str | None = None
    operator_note: str | None = None
```

### `audit/run_registry.py`

```python
"""
Persists RunRecord entries to a local SQLite database at:
  theta_mvp/results/run_registry.db
Exposes get, save, list, and mark_finalised operations.
"""
import sqlite3
from pathlib import Path
from theta_mvp.audit.schema import RunRecord

_DB_PATH = Path(__file__).resolve().parents[1] / "results" / "run_registry.db"

def save_run(record: RunRecord) -> None: ...
def get_run(run_id: str) -> RunRecord | None: ...
def list_runs(limit: int = 50, project_filter: str | None = None) -> list[RunRecord]: ...
def mark_finalised(run_id: str, operator_name: str) -> None: ...
```

### `audit/logger.py`

```python
"""
Structured JSON logger. Each log entry includes:
  timestamp, run_id, level, message, context dict.
Writes to: theta_mvp/results/logs/audit.jsonl (append-only).
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

_LOG_PATH = Path(__file__).resolve().parents[1] / "results" / "logs" / "audit.jsonl"

def log_event(
    run_id: str,
    level: str,          # "INFO" | "WARNING" | "ERROR"
    message: str,
    context: dict | None = None,
) -> None:
    ...
```

### `api/middleware/error_handler.py`

```python
"""
Global exception handler for FastAPI.
Maps all unhandled exceptions to a structured JSON error response.
Never exposes a raw Python traceback to the caller.
"""
from fastapi import Request
from fastapi.responses import JSONResponse

async def structured_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "An unexpected error occurred. Contact the operator with the run_id if provided.",
            "run_id": getattr(exc, "run_id", None),
        },
    )
```

### `api/middleware/auth.py`

```python
"""
API key authentication middleware.
Enabled when environment variable THETA_REQUIRE_AUTH=1.
Key is read from THETA_API_KEY environment variable.
Requests without a matching X-API-Key header receive HTTP 401.
/health is exempt from authentication.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import os

class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        ...
```

### Acceptance Criteria

1. Every successful `POST /analyse` call produces a `RunRecord` in the SQLite registry with the correct `problem_input_hash`, `feasible_count`, and `recommendation_strength`.
2. The `problem_input_hash` for two identical requests is identical; any single field change produces a different hash.
3. A deliberate `raise RuntimeError("test")` injected into the analysis pipeline returns HTTP 500 with a JSON body matching the `structured_error_handler` format — no Python traceback in the response.
4. With `THETA_REQUIRE_AUTH=1` set, a request without `X-API-Key` returns HTTP 401. A request with the correct key returns HTTP 200.
5. `GET /health` returns HTTP 200 regardless of `THETA_REQUIRE_AUTH` setting.
6. The audit log file `results/logs/audit.jsonl` gains one line per request, each parseable as a JSON object with `timestamp`, `run_id`, `level`, and `message` fields.
7. `mark_finalised(run_id, operator_name)` sets `finalised=True` in the registry; subsequent `get_run(run_id).finalised` returns `True`.

---

## Business-Ready Exit Checklist

All items below must be true before Theta is considered business-ready.

| # | Criterion | Sprint | Verified by |
|---|-----------|--------|-------------|
| 1 | A non-technical user can submit a scenario without editing repo files | 5 | Demo with non-developer operator |
| 2 | The system installs and runs in a packaged environment with repeatable setup | 7 | Smoke test in clean venv |
| 3 | The final report clearly states recommendation strength, assumptions, and failure boundaries | 6, 8 | Reference scenario regression test |
| 4 | A library of ≥ 3 reference scenarios has been validated end-to-end | 6 | `pytest test_reference_scenarios.py` |
| 5 | Product owner has signed off on report language for at least one scenario | 8 | `product_owner_approved: true` in expected_outcomes.yaml |
| 6 | Operator can rerun and compare scenarios without source-file access | 9 | API acceptance tests |
| 7 | Every run is durably logged with content hash and structured error handling | 10 | Audit log inspection |
| 8 | API requires authentication when exposed outside localhost | 10 | Auth middleware test |
