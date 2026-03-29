# Theta MVP — Sprint Specifications for LLM Developer

This document translates the MVP Transition Blueprint into four self-contained, ordered sprints for an LLM developer (Codex). Each sprint is executable in isolation once its declared prerequisites exist. All paths are relative to the new `theta_mvp/` root.

---

## Conventions

- **Reuse** means: import and call directly. Do not rewrite.
- **Wrap** means: call the existing function and adapt its inputs/outputs to the MVP interface.
- **Internal names** refer to identifiers used inside `theta_core/`. User-facing names are different (see Sprint 1 translation table).
- All throughput values in user-facing schemas are `pph` (parts per hour). The simulation layer uses `per_s`. Convert at the schema boundary: `per_s = pph / 3600.0`.

---

## Sprint 1 — Schema Validation & Constraints Layer

**Phase:** 1  
**Prerequisite:** None (greenfield)  
**Milestone output:** `problem_definition.yaml` and `evaluation_config.yaml` can be parsed, validated, and rejected with clear error messages. The constraints object is instantiated and queryable.

### Files to Create

```
theta_mvp/api/schemas/problem_definition.py
theta_mvp/api/schemas/evaluation_config.py
theta_mvp/search_engine/constraints.py
```

### Family Name Translation Table

The `schemas` layer is the only place that performs this translation. Everything downstream receives internal names.

| User-facing (`allowed_families`) | Internal (`theta_core`) |
|----------------------------------|-------------------------|
| `"cartesian"` | `"cartesian_multi_arm"` |
| `"gantry"` | `"gantry_multi_head"` |
| `"rod_link"` | `"rod_link_grabber_array"` |
| `"scara"` | **Not supported in v1.0 — raise `ValueError`** |

### `api/schemas/problem_definition.py`

Implement a Pydantic v2 model that validates `problem_definition.yaml`.

```python
from pydantic import BaseModel, model_validator, Field
from typing import Annotated

FAMILY_NAME_MAP: dict[str, str] = {
    "cartesian": "cartesian_multi_arm",
    "gantry": "gantry_multi_head",
    "rod_link": "rod_link_grabber_array",
}
SUPPORTED_USER_FAMILIES: set[str] = set(FAMILY_NAME_MAP.keys())

class PayloadSpec(BaseModel):
    mass_kg_range: Annotated[list[float], Field(min_length=2, max_length=2)]
    dimensions_mm_max: Annotated[list[float], Field(min_length=3, max_length=3)]

class WorkspaceSpec(BaseModel):
    pick_zone_m: Annotated[list[float], Field(min_length=3, max_length=3)]
    place_zone_m: Annotated[list[float], Field(min_length=3, max_length=3)]

class TaskModelSpec(BaseModel):
    throughput_target_pph: float = Field(gt=0)
    payload: PayloadSpec
    workspace: WorkspaceSpec

    @property
    def throughput_target_per_s(self) -> float:
        return self.throughput_target_pph / 3600.0

class ConstraintSpec(BaseModel):
    max_capex_usd: float = Field(gt=0)
    max_footprint_m2: float = Field(gt=0)
    allowed_families: list[str] | None = None  # None = all supported families

    @model_validator(mode="after")
    def validate_families(self) -> "ConstraintSpec":
        if self.allowed_families is not None:
            unknown = set(self.allowed_families) - SUPPORTED_USER_FAMILIES
            if unknown:
                raise ValueError(f"Unsupported families: {sorted(unknown)}. "
                                 f"Supported: {sorted(SUPPORTED_USER_FAMILIES)}")
        return self

    @property
    def internal_families(self) -> list[str]:
        """Returns theta_core-compatible family names."""
        source = self.allowed_families or sorted(SUPPORTED_USER_FAMILIES)
        return [FAMILY_NAME_MAP[f] for f in source]

class ProblemDefinition(BaseModel):
    schema_version: str
    project_name: str
    task_model: TaskModelSpec
    constraints: ConstraintSpec

def load_problem_definition(path: str) -> ProblemDefinition:
    """Load and validate a problem_definition.yaml file."""
    import yaml
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    return ProblemDefinition.model_validate(raw)
```

### `api/schemas/evaluation_config.py`

```python
from pydantic import BaseModel, model_validator, Field

class SimulationSpec(BaseModel):
    time_horizon_s: float = Field(gt=0, default=3600.0)
    seed: int = Field(default=42)
    contention_model: str = Field(default="kinodynamic_replanning")

class ScoringWeights(BaseModel):
    throughput_importance: float = Field(ge=0.0, le=1.0)
    cost_importance: float = Field(ge=0.0, le=1.0)
    footprint_importance: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def weights_sum_to_one(self) -> "ScoringWeights":
        total = self.throughput_importance + self.cost_importance + self.footprint_importance
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"scoring_weights must sum to 1.0, got {total:.6f}")
        return self

class SensitivitySpec(BaseModel):
    variance_injection: bool = True
    payload_variance_pct: float = Field(ge=0.0, le=100.0, default=15.0)

class EvaluationConfig(BaseModel):
    schema_version: str
    problem_ref: str
    simulation: SimulationSpec = SimulationSpec()
    scoring_weights: ScoringWeights
    sensitivity_analysis: SensitivitySpec = SensitivitySpec()

def load_evaluation_config(path: str) -> EvaluationConfig:
    import yaml
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    return EvaluationConfig.model_validate(raw)
```

### `search_engine/constraints.py`

Wraps the validated schema objects into a pure constraint-checking interface used by `generator.py`.

```python
from dataclasses import dataclass
from theta_mvp.api.schemas.problem_definition import ProblemDefinition

@dataclass(frozen=True)
class CandidateConstraints:
    internal_families: list[str]       # theta_core family names
    max_capex_usd: float
    max_footprint_m2: float
    throughput_target_per_s: float
    seed: int

def build_constraints(problem: ProblemDefinition, seed: int) -> CandidateConstraints:
    return CandidateConstraints(
        internal_families=problem.constraints.internal_families,
        max_capex_usd=problem.constraints.max_capex_usd,
        max_footprint_m2=problem.constraints.max_footprint_m2,
        throughput_target_per_s=problem.task_model.throughput_target_per_s,
        seed=seed,
    )

def candidate_passes_hard_constraints(
    candidate: dict,
    constraints: CandidateConstraints,
) -> tuple[bool, str | None]:
    """Returns (passes, rejection_reason). Called after evaluation, before ranking."""
    capex = candidate.get("capex_estimated", float("inf"))
    footprint = candidate.get("footprint_m2", float("inf"))
    if capex > constraints.max_capex_usd:
        return False, f"capex {capex:.0f} exceeds max {constraints.max_capex_usd:.0f}"
    if footprint > constraints.max_footprint_m2:
        return False, f"footprint {footprint:.2f}m2 exceeds max {constraints.max_footprint_m2:.2f}m2"
    return True, None
```

### Acceptance Criteria

1. `load_problem_definition("examples/problem_definition.yaml")` returns a `ProblemDefinition` without error.
2. `ProblemDefinition` with `allowed_families: ["scara"]` raises `ValueError` containing `"Unsupported families"`.
3. `ScoringWeights(throughput_importance=0.5, cost_importance=0.3, footprint_importance=0.1)` raises `ValueError` containing `"sum to 1.0"`.
4. `constraints.internal_families` for `allowed_families: ["cartesian", "gantry"]` returns `["cartesian_multi_arm", "gantry_multi_head"]`.
5. `candidate_passes_hard_constraints({"capex_estimated": 200000, "footprint_m2": 4.0}, constraints)` returns `(False, "capex...")`.

---

## Sprint 2 — Search Engine Generator & CLI Entry Point

**Phase:** 1  
**Prerequisite:** Sprint 1 complete (`CandidateConstraints` importable)  
**Milestone output:** `python -m theta_mvp.api.main --problem problem_definition.yaml --config evaluation_config.yaml` prints a JSON array of feasible candidate IDs.

### Files to Create

```
theta_mvp/search_engine/generator.py
theta_mvp/api/main.py
theta_mvp/__init__.py
theta_mvp/api/__init__.py
theta_mvp/search_engine/__init__.py
```

### Existing Code to Reuse (do not rewrite)

| Function | Source path |
|----------|-------------|
| `parse_family_specs(raw, enabled_families)` | `theta/theta_core/architecture_language.py` |
| `generate_family_balanced_candidates(family_specs, total_candidates, seed, benchmark_version)` | `theta/theta_core/architecture_generator.py` |
| `precheck_reachability(candidate, task_model_cfg)` | `theta/theta_core/reachability.py` |

### `search_engine/generator.py`

```python
import yaml
from pathlib import Path
from typing import Any

from theta_core.architecture_language import parse_family_specs
from theta_core.architecture_generator import generate_family_balanced_candidates
from theta_core.reachability import precheck_reachability
from theta_mvp.search_engine.constraints import CandidateConstraints

_FAMILIES_YAML = Path(__file__).resolve().parents[2] / "theta" / "benchmark" / "families.yaml"
_TASK_MODEL_YAML = Path(__file__).resolve().parents[2] / "theta" / "benchmark" / "task_model.yaml"
_DEFAULT_TOTAL_CANDIDATES = 30

def generate_feasible_candidates(
    constraints: CandidateConstraints,
    total_candidates: int = _DEFAULT_TOTAL_CANDIDATES,
) -> list[dict[str, Any]]:
    """
    Returns candidates that pass reachability pre-check AND hard constraints.
    Does not score. Order is deterministic for a given seed.
    """
    families_raw = yaml.safe_load(_FAMILIES_YAML.read_text(encoding="utf-8"))
    task_model_raw = yaml.safe_load(_TASK_MODEL_YAML.read_text(encoding="utf-8"))

    # Override throughput target with user-supplied value
    task_model_raw["throughput_target_fruit_per_s"] = constraints.throughput_target_per_s

    family_specs = parse_family_specs(families_raw, constraints.internal_families)
    candidates = generate_family_balanced_candidates(
        family_specs=family_specs,
        total_candidates=total_candidates,
        seed=constraints.seed,
        benchmark_version="mvp_v1",
    )

    feasible = []
    for candidate in candidates:
        reach = precheck_reachability(candidate, task_model_raw)
        if reach.feasible:
            feasible.append(candidate)
    return feasible
```

### `api/main.py`

```python
"""CLI entry point. Usage: python -m theta_mvp.api.main --problem <path> --config <path>"""
import argparse
import json
import sys

from theta_mvp.api.schemas.problem_definition import load_problem_definition
from theta_mvp.api.schemas.evaluation_config import load_evaluation_config
from theta_mvp.search_engine.constraints import build_constraints
from theta_mvp.search_engine.generator import generate_feasible_candidates

def main() -> None:
    parser = argparse.ArgumentParser(description="Theta MVP — Architecture Decision Engine")
    parser.add_argument("--problem", required=True, help="Path to problem_definition.yaml")
    parser.add_argument("--config", required=True, help="Path to evaluation_config.yaml")
    parser.add_argument("--candidates", type=int, default=30, help="Candidates to generate per seed")
    args = parser.parse_args()

    problem = load_problem_definition(args.problem)
    config = load_evaluation_config(args.config)
    constraints = build_constraints(problem, seed=config.simulation.seed)
    feasible = generate_feasible_candidates(constraints, total_candidates=args.candidates)

    output = {
        "project_name": problem.project_name,
        "feasible_count": len(feasible),
        "candidates": [
            {"candidate_id": c["candidate_id"], "family": c["family"]}
            for c in feasible
        ],
    }
    print(json.dumps(output, indent=2))

if __name__ == "__main__":
    main()
```

### Acceptance Criteria

1. `python -m theta_mvp.api.main --problem examples/problem_definition.yaml --config examples/evaluation_config.yaml` exits 0 and prints valid JSON.
2. Output `feasible_count` is > 0 and ≤ `--candidates` value.
3. All `family` values in output are user-facing names (`"cartesian"`, not `"cartesian_multi_arm"`). *(Note: reverse-translate in `main.py` for output — internal names must not leak into the CLI response.)*
4. Running with a `max_capex_usd: 1` constraint that eliminates all candidates returns `feasible_count: 0` rather than an unhandled exception.
5. Output is identical across two runs with the same inputs (determinism check).

---

## Sprint 3 — Scoring, Ranking & Pareto Downselection

**Phase:** 2  
**Prerequisite:** Sprint 2 complete (`generate_feasible_candidates` callable)  
**Milestone output:** CLI extended with `--rank` flag that returns the top 2–3 candidates with capex, throughput, and utilisation metrics, ordered by user-weighted score.

### Files to Create

```
theta_mvp/scoring_and_ranking/tradeoffs.py
theta_mvp/scoring_and_ranking/pareto_front.py
theta_mvp/scoring_and_ranking/__init__.py
```

### Existing Code to Reuse

| Function | Source path |
|----------|-------------|
| `estimate_deployment_profile(candidate, cost_model_cfg)` | `theta/theta_core/scoring.py` |
| `score_candidate(candidate, task_result, scoring_cfg, cost_model_cfg)` | `theta/theta_core/scoring.py` |
| `throughput_regime_metrics(throughput, throughput_target)` | `theta/theta_core/scoring.py` |
| `run_coordination_sim(machine, task_model_cfg, ...)` | `theta/theta_core/coordination_sim.py` |

### `scoring_and_ranking/tradeoffs.py`

```python
from dataclasses import dataclass
from typing import Any

from theta_core.scoring import estimate_deployment_profile, throughput_regime_metrics
from theta_mvp.search_engine.constraints import CandidateConstraints

_COST_MODEL_YAML = ...  # same resolution pattern as generator.py

@dataclass
class CandidateMetrics:
    candidate_id: str
    family: str                  # user-facing name
    throughput_pph: float
    capex_estimated: float
    utilisation_pct: float
    footprint_m2: float
    weighted_score: float        # higher is better

def score_candidates(
    candidates: list[dict[str, Any]],
    constraints: CandidateConstraints,
    scoring_weights: "ScoringWeights",      # from api/schemas/evaluation_config.py
    simulation_result: dict[str, Any],      # output of run_coordination_sim per candidate
) -> list[CandidateMetrics]:
    """
    Wraps theta_core scoring functions and converts outputs to user-facing units.
    throughput_pph = simulation throughput_per_s * 3600.
    weighted_score = (throughput_importance * throughput_attainment)
                   - (cost_importance * capex_fraction)
                   - (footprint_importance * footprint_fraction)
    where fractions are normalised against the user-supplied constraint bounds.
    """
    ...
```

### `scoring_and_ranking/pareto_front.py`

```python
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics

def select_shortlist(
    scored: list[CandidateMetrics],
    max_candidates: int = 3,
) -> list[CandidateMetrics]:
    """
    Returns up to max_candidates from the Pareto-optimal set of (throughput, -capex).
    If the Pareto front has > max_candidates members, select by weighted_score descending.
    If the Pareto front has fewer than 2 members, backfill from next-highest weighted_score
    until min(2, len(scored)) are returned.
    Result is always sorted by weighted_score descending (rank 1 first).
    """
    ...
```

### CLI Extension in `api/main.py`

Add `--rank` flag. When set, calls `score_candidates` and `select_shortlist`, and extends the JSON output with:

```json
"shortlist": [
  {
    "rank": 1,
    "candidate_id": "...",
    "family": "cartesian",
    "metrics": {
      "throughput_pph": 3650,
      "capex_estimated": 125000,
      "utilisation_pct": 82.5,
      "footprint_m2": 4.1
    }
  }
]
```

### Acceptance Criteria

1. `--rank` flag returns 2–3 entries in `shortlist`, never 0 if `feasible_count > 0`.
2. `shortlist[0].metrics.throughput_pph` is within ±5% of the value produced by calling `throughput_regime_metrics` directly on the same candidate's simulation result.
3. A candidate with `capex_estimated` exceeding `max_capex_usd` is not present in `shortlist` (hard constraint filter precedes ranking).
4. Reversing the weights (`throughput_importance=0.1, cost_importance=0.8`) produces a different rank order than the default when candidates differ materially in cost.
5. `select_shortlist([single_candidate], max_candidates=3)` returns a list of length 1 without error.

---

## Sprint 4 — Sensitivity Mapper & Executive Report

**Phase:** 3  
**Prerequisite:** Sprint 3 complete (`select_shortlist` and `CandidateMetrics` available)  
**Milestone output:** `executive_report.json` produced end-to-end, matching the §6.3 schema, with ranked candidates, trade-off labels, and at least one identified failure mode per candidate.

### Files to Create

```
theta_mvp/reporting/sensitivity_mapper.py
theta_mvp/reporting/executive_brief.py
theta_mvp/reporting/__init__.py
theta_mvp/api/schemas/executive_report.py
```

### Existing Code to Reuse

| Function | Source path |
|----------|-------------|
| `summarize_sensitivity(run_files)` | `theta/evals/sensitivity_runner.py` |
| `classify_regime_point(point, ...)` | `theta/evals/regime_mapping.py` |

### `reporting/sensitivity_mapper.py`

```python
from dataclasses import dataclass
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics
from theta_mvp.api.schemas.evaluation_config import SensitivitySpec

@dataclass
class FailureMode:
    description: str              # Human-readable, e.g. "Rank inversion at +15% payload mass"
    inversion_condition: str      # Machine-readable trigger, e.g. "payload_variance_pct=15"
    severity: str                 # "critical" | "moderate" | "low"

def identify_failure_modes(
    candidate: CandidateMetrics,
    shortlist: list[CandidateMetrics],
    sensitivity_spec: SensitivitySpec,
    constraints: "CandidateConstraints",
) -> list[FailureMode]:
    """
    Runs lightweight perturbation checks on the candidate's metrics:

    1. Payload variance: re-score with throughput_target_per_s * (1 - payload_variance_pct/100).
       If candidate drops out of Pareto front, emit a FailureMode.
    2. Capex proximity: if capex_estimated > 0.9 * max_capex_usd, emit a proximity warning.
    3. Rank inversion: if the score margin between rank-1 and rank-2 is < 5%,
       emit an inversion risk FailureMode for the lower-ranked candidate.

    Returns [] if no failure modes are detected.
    """
    ...
```

### `reporting/executive_brief.py`

```python
import json
from datetime import datetime, timezone
from pathlib import Path
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics
from theta_mvp.reporting.sensitivity_mapper import FailureMode

def generate_tradeoff_labels(
    candidate: CandidateMetrics,
    shortlist: list[CandidateMetrics],
) -> list[str]:
    """
    Produces 1–3 plain-English trade-off labels by comparing the candidate
    against the shortlist median on throughput, capex, utilisation, and footprint.
    Examples: "Highest throughput", "Lowest capex", "Best utilisation balance".
    """
    ...

def build_executive_report(
    project_name: str,
    problem_ref: str,
    shortlist: list[CandidateMetrics],
    failure_modes_by_id: dict[str, list[FailureMode]],
) -> dict:
    """Assembles the executive_report.json structure per §6.3 of the blueprint."""
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "problem_ref": problem_ref,
        "project_name": project_name,
        "recommended_architecture": {
            "genotype_id": shortlist[0].candidate_id,
            "family": shortlist[0].family,
        },
        "viable_candidates": [
            {
                "rank": rank,
                "genotype_id": c.candidate_id,
                "metrics": {
                    "throughput_pph": round(c.throughput_pph, 1),
                    "capex_estimated": round(c.capex_estimated, 0),
                    "utilisation_pct": round(c.utilisation_pct, 1),
                },
                "tradeoffs": generate_tradeoff_labels(c, shortlist),
                "failure_modes": [fm.description for fm in failure_modes_by_id.get(c.candidate_id, [])],
            }
            for rank, c in enumerate(shortlist, start=1)
        ],
    }

def write_executive_report(report: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
```

### `api/schemas/executive_report.py`

```python
from pydantic import BaseModel

class ArchitectureRef(BaseModel):
    genotype_id: str
    family: str

class CandidateEntry(BaseModel):
    rank: int
    genotype_id: str
    metrics: dict[str, float]
    tradeoffs: list[str]
    failure_modes: list[str]

class ExecutiveReport(BaseModel):
    schema_version: str
    generated_at: str
    problem_ref: str
    project_name: str
    recommended_architecture: ArchitectureRef
    viable_candidates: list[CandidateEntry]

def validate_executive_report(report: dict) -> ExecutiveReport:
    return ExecutiveReport.model_validate(report)
```

### CLI Extension in `api/main.py`

Add `--output <path>` flag. When set alongside `--rank`, writes `executive_report.json` to the given path and prints the path to stdout. If validation of the output against `ExecutiveReport` fails, exit with code 1 and print the validation error.

### Acceptance Criteria

1. `python -m theta_mvp.api.main --problem ... --config ... --rank --output report.json` produces a valid `executive_report.json` that passes `validate_executive_report()` without error.
2. `viable_candidates` length is 2 or 3.
3. `recommended_architecture.genotype_id` equals `viable_candidates[0].genotype_id`.
4. Every candidate has at least one entry in `tradeoffs` and `failure_modes` is a list (may be empty).
5. `generated_at` is a valid ISO 8601 timestamp.
6. Re-running with identical inputs produces a report where `viable_candidates` order is unchanged (determinism).

---

## Sprint Dependencies

```
Sprint 1 ──► Sprint 2 ──► Sprint 3 ──► Sprint 4
(schemas)    (generator    (scoring +    (sensitivity +
             + CLI)        pareto)        report)
```

Sprints must be executed in order. No sprint should modify the internal files under `theta/theta_core/` or `theta/evals/`.

---

## Business Readiness Assessment

**Current status:** Technical MVP complete; business-ready MVP not yet complete.

The four sprints above are sufficient to prove the core product loop:

- structured problem intake
- bounded architecture generation
- deterministic ranking
- executive report output

That is enough for an internal demo, technical pilot, or investor narrative. It is not yet enough for a customer-facing, decision-critical product.

### What Is Ready

- The end-to-end engine exists and runs from validated input to ranked output.
- The interface contract is explicit enough to support a thin API or UI layer.
- The output report shape is stable enough to drive downstream presentation.

### Business-Ready Gaps

1. **No customer-grade interaction surface**
   The current MVP is YAML + CLI. A real buyer will need a hosted UI, guided form flow, or stable API endpoint.

2. **No packaging or deployment contract**
   The MVP currently behaves like a repo-local tool. It still needs an install, runtime, config, and versioning story that can be operated outside the development workspace.

3. **Trust and validation are not yet productized**
   The benchmark logic is substantial, but there is not yet a concise customer-facing statement of:
   - what task classes are in scope
   - what assumptions are fixed
   - what confidence level the recommendation carries
   - when the user should treat the output as advisory only

4. **No explicit commercial decision threshold**
   The current system can rank architectures, but the business product still needs a rule for when a recommendation is strong enough to support a purchase, concept downselect, or sales engagement.

5. **No operator workflow**
   There is not yet a defined path for:
   - data intake
   - scenario editing
   - reruns
   - report comparison
   - export / sharing / approval

6. **No customer-ready reporting language**
   The executive report is structured, but it is still an engineering artifact. It needs plainer business framing around ROI, trade-off narrative, assumptions, and failure boundaries.

7. **No production safeguards**
   The MVP still needs:
   - audit logging
   - input provenance
   - run metadata retention
   - error handling standards
   - basic authentication / access control if exposed outside internal use

### Recommended Next Phase

The next 2-4 weeks should focus on product hardening rather than adding more search or simulation depth.

**Priority 1: Delivery Surface**

- Build a thin UI or HTTP API on top of the existing schemas and report output.
- Replace direct YAML editing with guided problem-definition input.

**Priority 2: Trust Layer**

- Add a concise "assumptions and confidence" section to the final report.
- Define in-scope and out-of-scope plant/task conditions.
- State explicitly when the output should be treated as advisory only versus decision-ready.
- Add a small reference set of known example scenarios with expected outcomes.
- Validate each reference scenario end-to-end and record expected rank order so regressions are detectable.

**Priority 3: Operationalization**

- Package the MVP so it can run outside the repo with a repeatable command path.
- Add environment and dependency documentation for non-developer operators.
- Add a one-command smoke run for deployment verification.

**Priority 4: Commercial Readiness**

- Reframe the report around buyer questions:
  throughput attainment, CapEx envelope, footprint fit, and failure boundaries.
- Replace engineering metric labels with plain business language (e.g. "estimated ROI payback period", "budget headroom remaining", "reliability risk").
- Define what constitutes a "decision-ready" recommendation versus a "needs more study" recommendation.
- Establish a numeric confidence threshold (e.g. weighted score margin) below which the output is automatically flagged as advisory only.
- Confirm with the product owner that output language and structure are suitable for use in a real sales, design, or procurement conversation before declaring business-ready.

**Priority 5: Operator Workflow**

Addresses Gap #5 — currently there is no defined path for operators to run, iterate, or share results outside of direct repo access.

- Define a documented intake path: how an operator loads, edits, or resubmits a scenario without touching source files.
- Add a rerun capability that accepts a previous run ID and overrides specific fields (e.g. capex ceiling, target throughput).
- Implement side-by-side report comparison: given two run outputs, produce a diff summary of rank order and key metric changes.
- Provide an export path for the executive report (PDF or structured HTML) suitable for sharing outside the technical environment.
- Define an approval or sign-off step so the operator can mark a report as finalised before sharing externally.

**Priority 6: Production Safeguards**

Addresses Gap #7 — currently the MVP has no logging, provenance, or access controls. This is a hard blocker for any customer-facing or multi-user deployment.

- Add structured audit logging: record each run with timestamp, input file hashes, and output file path.
- Capture input provenance: store the exact `problem_definition.yaml` and `evaluation_config.yaml` used for each run alongside its output.
- Implement run metadata retention: keep a run registry (JSON or SQLite) so past results are queryable by run ID, project name, and date.
- Add consistent error handling standards: all unhandled exceptions must produce a structured error response (code, message, context) rather than a raw traceback.
- Add basic access control if the HTTP API surface (Priority 1) is exposed outside the local environment: at minimum, API key authentication on all endpoints.

### Exit Criteria For A Business-Ready MVP

Theta should be considered business-ready when all of the following are true:

1. A non-technical user can submit a scenario without editing repo files.
2. The system can be run in a packaged environment with repeatable setup.
3. The final report clearly states recommendation strength, assumptions, and failure boundaries.
4. A small library of representative customer scenarios has been validated end-to-end.
5. The product owner is comfortable using the output in a real sales, design, or procurement conversation.
