# Theta System MVP Transition Blueprint

This document outlines the roadmap for developing the Minimum Viable Product (MVP) of the Theta System, aligning with the core value proposition of reducing architectural uncertainty before capital commitment.

## 1. MVP Objective
To deliver a functional decision engine capable of taking a standard input-output transformation problem and returning 2–3 viable machine architectures, ranked by explicit trade-offs.

## 2. Core Functional Requirements
*   **Input Definition:** Interface for users to define transformation problems, constraints, and admissible configurations.
*   **Search Engine:** Algorithm to generate a subset of feasible system architectures.
*   **Evaluation Engine:** Simulation model to assess timing, contention, cost, throughput, and utilization.
*   **Reporting:** Output generation detailing the ranked alternatives, quantified trade-offs, and sensitivity analysis.

## 3. Phased Implementation Plan

### Phase 1: Engine Foundation
*   Define the formal schema for inputting physical system constraints and transformation required.
*   Develop the core search algorithm to identify feasible architectures based on input parameters.
*   *Milestone:* Command-line tool that outputs an unranked list of feasible configurations.

### Phase 2: Evaluation & Ranking
*   Implement the evaluation module focusing on three primary pillars: Cost, Throughput, and Utilization.
*   Develop the contention and timing simulation models.
*   Implement the ranking algorithm based on explicit, user-defined weighting.
*   *Milestone:* Engine outputs ranked architectures with basic trade-off metrics.

### Phase 3: Sensitivity & Failure Mode Analysis
*   Build the sensitivity analysis module to test key uncertainties.
*   Identify and report explicit failure modes and ranking-reversal risks.
*   *Milestone:* `executive_report.json` produced end-to-end — a ranked shortlist of 2–3 candidates with quantified trade-offs, sensitivity bounds, and identified inversion conditions for each.

### Phase 4: User Experience & MVP Launch
*   Develop a basic, intuitive user interface replacing the CLI.
*   Standardize the export format for the final recommendation report.
*   Deploy MVP to initial beta users (engineers and equipment buyers) for validation.
*   *Milestone:* MVP Release.

### Phase-to-Module Delivery Map

| Phase | Modules / Files Delivered |
|-------|---------------------------|
| 1 | `api/schemas/problem_definition.py`, `api/schemas/evaluation_config.py`, `api/main.py` (CLI skeleton), `search_engine/constraints.py`, `search_engine/generator.py` |
| 2 | `scoring_and_ranking/tradeoffs.py`, `scoring_and_ranking/pareto_front.py` |
| 3 | `reporting/sensitivity_mapper.py`, `reporting/executive_brief.py`, `api/schemas/executive_report.py` |
| 4 | Full UI layer replacing CLI; finalized `executive_report.json` export contract |

## 4. Success Criteria for MVP
*   Successfully generates 2–3 viable architectures for standard test cases.
*   Provides clear, quantifiable metrics comparing architectures.
*   Demonstrates a reduction in concept design time compared to intuition-led processes.

## 5. Proposed File Structure & Module Boundaries

The MVP transition will restructure the existing repository to establish a clear boundary between the core simulation engine and the new user-facing product components. 

```text
theta_mvp/
├── api/                     # NEW: External interfaces and CLI
│   ├── main.py              # Main entry point; accepts problem_definition.yaml + evaluation_config.yaml
│   └── schemas/             # Pydantic schemas for input/output definitions
│       ├── problem_definition.py  # Validates and parses problem_definition.yaml (§6.1)
│       ├── evaluation_config.py   # Validates and parses evaluation_config.yaml (§6.2)
│       └── executive_report.py    # Defines the output contract for executive_report.json (§6.3)
├── search_engine/           # NEW/REFACTORED: Guided architecture generation
│   ├── constraints.py       # User-defined constraint enforcement (capex, footprint, family allow-list)
│   └── generator.py         # Derives valid genotypes to evaluate from validated constraints
├── theta_core/              # EXISTING: The evaluation engine (migrated from theta/theta_core/)
│   ├── coordination_sim.py  # Spatial-temporal state and collision handling
│   ├── trajectory_solver.py # Physics and routing limits
│   └── architecture_language.py # Geometric rule parsing
├── scoring_and_ranking/     # NEW/REFACTORED: Metric aggregations
│   ├── tradeoffs.py         # Cost, throughput, and utilization scoring
│   └── pareto_front.py      # Downselects candidates to 2–3 viable options
└── reporting/               # NEW: Distilling simulation telemetry to business output
    ├── executive_brief.py   # Generates the human-readable ranked recommendation
    └── sensitivity_mapper.py# Inversion risk and failure mode classification
```

> **Migration Note**: `theta_core/` is migrated as-is from the existing `theta/theta_core/`. No refactoring of its internals is required for Phases 1–3. The `theta/benchmark/` and `theta/evals/` directories remain as developer benchmarking tooling and are not part of the MVP product surface.

### Key Architectural Boundaries
1. **Core Sandbox**: The `theta_core` modules will not accept raw user input or print reports. They operate strictly as a pure simulation environment that takes an architecture state and task model, returning objective telemetry.
2. **Search vs. Evaluation**: The `search_engine` defines *what to test*, the `theta_core` runs *how it performs*, and the `scoring_and_ranking` decides *which is best*. They must be decoupled.
3. **Data Translation**: Inputs (Task, Constraints) must be decoupled from the internal data representations of `theta_core`. The `schemas` layer translates user business logic into simulation variables, including normalization of user-facing family names (e.g., `"cartesian"`) to their internal `theta_core` equivalents (e.g., `"cartesian_multi_arm"`). Throughput units are also converted here: user-supplied `pph` (parts per hour) is converted to `per_s` for the simulation layer.

## 6. Data Schemas (JSON/YAML)

Defining strict, versioned schemas is crucial for the LLM implementation plan.

### 6.1 Input Schema: `problem_definition.yaml`
This schema defines the user's operational requirements and bounds for the search engine.
```yaml
schema_version: "1.0"
project_name: "High-Throughput Sortation Cell"
task_model:
  throughput_target_pph: 3600  # Parts per hour
  payload:
    mass_kg_range: [0.1, 2.5]
    dimensions_mm_max: [200, 150, 100]
  workspace:
    pick_zone_m: [2.0, 1.0, 0.5]
    place_zone_m: [2.0, 1.0, 0.5]
constraints:
  max_capex_usd: 150000
  max_footprint_m2: 6.0
  allowed_families: ["cartesian", "gantry", "scara"] # Optional; "scara" is a v1.1 planned family
```

### 6.2 Configuration Schema: `evaluation_config.yaml`
Parameters controlling how the internal simulation evaluates the candidates. This file is paired with a specific `problem_definition.yaml` via `problem_ref`; scoring weights must sum to 1.0.
```yaml
schema_version: "1.0"
problem_ref: "problem_definition.yaml"  # Links evaluation config to its input definition
simulation:
  time_horizon_s: 3600
  seed: 42
  contention_model: "kinodynamic_replanning"
scoring_weights:                         # Must sum to 1.0
  throughput_importance: 0.5
  cost_importance: 0.3
  footprint_importance: 0.2
sensitivity_analysis:
  variance_injection: true
  payload_variance_pct: 15
```

### 6.3 Output Schema: `executive_report.json`
The final "decision-ready set" generated by the reporting module, ready to be consumed by a UI or BI tool. `recommended_architecture` is always the rank-1 candidate from `viable_candidates` and is provided as a convenience field.
```json
{
  "schema_version": "1.0",
  "generated_at": "2026-03-29T14:30:00Z",
  "problem_ref": "problem_definition.yaml",
  "project_name": "High-Throughput Sortation Cell",
  "recommended_architecture": {
    "genotype_id": "cartesian_dense_dual_grip",
    "family": "cartesian"
  },
  "viable_candidates": [
    {
      "rank": 1,
      "genotype_id": "cartesian_dense_dual_grip",
      "metrics": {
        "throughput_pph": 3650,
        "capex_estimated": 125000,
        "utilisation_pct": 82.5
      },
      "tradeoffs": ["Highest throughput", "Moderate complexity overhead"],
      "failure_modes": ["Grasp failure inversion at +12% payload mass"]
    },
    {
      "rank": 2,
      "genotype_id": "baseline_gantry_multi_head",
      "metrics": {
        "throughput_pph": 3400,
        "capex_estimated": 95000,
        "utilisation_pct": 91.0
      },
      "tradeoffs": ["Lowest capex", "Throughput bottleneck under burst loads"],
      "failure_modes": ["Lane contention inversion at >3400 pph"]
    }
  ]
}
```