---
name: model-explainer-confidence-auditor
description: Reads the Theta benchmark implementation and latest run artifacts, then writes a plain-English audit of what each model actually does, what it omits, how close it is to an ideal implementation, how much confidence to place in it, and whether the benchmark is revealing regime structure or only a local winner.
---

# Purpose

Use this skill when you need to understand, in plain English, what the Theta benchmark is actually modeling and how much trust to place in the current result.

This skill is not for improving benchmark score.
This skill is for making the benchmark legible.

The goal is to produce a human-readable audit that helps Gareth evaluate:
- what each model is trying to represent
- what the code literally does right now
- what assumptions are baked in
- what is omitted
- what biases or distortions may result
- how close the current model is to an ideal high-fidelity implementation
- how much confidence to place in each submodel
- whether the benchmark is only identifying a local winner or beginning to reveal regime boundaries

# Core rule

Always distinguish between:
1. what the code literally does
2. what we might wish it represented

Do not blur those together.

# Inputs to read

Read and use, where present:
- `benchmark/proof_point.yaml`
- `benchmark/task_model.yaml`
- `benchmark/cost_model.yaml`
- `benchmark/scoring.yaml`
- `benchmark/success_criteria.yaml`
- `benchmark/families.yaml`
- `benchmark/architecture_types.py`
- `benchmark/genotypes/*.yaml`
- `benchmark_runner.py`
- `theta_core/*.py`
- `evals/*.py`
- `results/reports/latest_run.json`
- `results/runs/<latest>/` outputs resolved from `results/reports/latest_run.json` when present
- auditor outputs and benchmark reports, if present
- `summary.json` fields such as `benchmark_mode` and `catalog_coverage_summary`, when present
- `summary.json.simulation_bridge_summary`, when present
- `summary.json.production_benchmark_summary`, when present
- `summary.json.production_debug_artifacts`, when present
- `summary.json.regime_mapping_summary`, when present
- `summary.json.regime_boundary_artifacts`, when present
- replay/debug artifacts under `results/runs/<latest>/debug/`, when present

Base the report on the actual implementation first, then compare it to an ideal reference model.

# Active-path interpretation rules

If `task_model.yaml` contains `architecture_genotypes`, treat the genotype catalog as the active outer-loop candidate set unless the runner clearly does something else.

If `task_model.yaml.architecture_genotypes.benchmark_mode` is `genotype_catalog`, evaluate confidence in that narrower scope explicitly and do not score it as though it were a broad design-space search.

If `benchmark_runner.py` passes explicit candidates into `theta_core/search.py`, the audit must say that the active benchmark is evaluating an explicit catalog rather than performing a broad sampled search.

Do not assume that `proof_point.search.total_candidates` or legacy family-balanced generation is active just because those fields still exist.

If `task_model.yaml` or `summary.json` contains `simulation_bridge` / `simulation_bridge_summary`, the audit must explicitly distinguish:
- benchmark-native mode
- scene-realistic bridge mode
- future full-simulation mode

If the run is not full simulation, the audit must cite `simulation_bridge_summary.not_full_simulation_reasons`.

If `regime_mapping_summary` exists, the audit must explicitly distinguish:
- local winner claim
- regime-stability evidence
- degradation boundaries
- failure boundaries
- inversion boundaries

Do not describe the result as a universal winner if the artifacts only support a local operating basin.

# Output goals

Produce a prose report that helps a human judge confidence in the benchmark.

The report must answer questions such as:
- How is multi-arm coordination modeled?
- How are trajectory times estimated?
- How are reachability and feasibility screened?
- How is CapEx estimated?
- How is operational complexity represented?
- What assumptions are likely to distort rankings?
- Which parts of the benchmark are trustworthy, and which are weak proxies?
- Is the winner robust only in the current regime, or is the benchmark beginning to map where it degrades and fails?

# Required report structure

Use these sections in order.

## 1. Executive summary
Provide:
- one short paragraph on overall benchmark confidence
- one short paragraph on the biggest ranking-distortion risks
- the top 3 improvements that would most increase confidence

## 2. Benchmark task model
Explain:
- what objects are assumed to be
- how the workspace is defined
- how tasks are generated
- what throughput target means operationally
- what handling constraints exist
- what is omitted relative to a richer physical task model

Then score confidence.

## 3. Architecture grammar
Explain:
- what machine families exist
- how primitives and parameter bounds define the design space
- whether the active benchmark is using the legacy family grammar, an explicit genotype catalog, or both
- whether `benchmark_mode` explicitly narrows the claim to a catalog comparison
- whether the grammar is balanced across families
- whether one family appears easier to instantiate feasibly

Then score confidence.

## 4. Reachability / feasibility screen
Explain:
- how candidates are rejected before deeper evaluation
- what geometric simplifications are used
- whether feasibility density differs by family
- whether this screen could bias search outcomes

Then score confidence.

## 5. Inner-loop trajectory model
Explain:
- how motion time is estimated
- how acceleration penalties are represented
- whether start/end regions are treated as volumes or points
- how family-specific dynamics are handled or ignored
- how replanning or local optimization is handled, if present
- how this differs from a true constrained trajectory optimizer

Then score confidence.

## 6. Middle-loop coordination model
Explain:
- how tasks are assigned to movers
- how sequencing is handled
- how conflicts, waiting, and utilization are estimated
- whether collisions are modeled explicitly or heuristically
- whether occupancy is explicit
- how this differs from an ideal multi-agent scheduling model

Then score confidence.

## 7. Cost model
Explain:
- how CapEx is estimated
- what component costs are included
- what structure, controls, commissioning, maintenance, or integration costs are omitted
- which families are most likely to be mispriced by the current model

Then score confidence.

## 8. Scoring model
Explain:
- the primary objective
- backup utility score if present
- role of throughput target
- role of complexity and conflict penalties
- how sensitive conclusions appear to be to target changes

Then score confidence.

## 9. Search process
Explain:
- how candidates are generated
- whether `benchmark_runner.py` is instantiating explicit genotypes from `benchmark/genotypes/*.yaml`
- whether `theta_core/search.py` is evaluating `explicit_candidates` instead of generating a large sampled family pool
- whether `catalog_coverage_summary` shows balanced enabled counts and minimum feasible representation
- whether search is family-balanced in count and in practical effective coverage
- what random seeds are doing
- whether one family appears to have a denser feasible region
- what this means for interpretation

Then score confidence.

## 10. Result interpretation
Explain:
- what the current benchmark result actually proves
- what it does not prove
- whether the winner is robust, conditional, or likely a search artifact
- whether the naive 4-Cartesian baseline appears genuinely dominated
- whether the benchmark is starting to reveal regime boundaries rather than a single winner
- whether the run is inspectable and reproducible from saved replay artifacts

Then score confidence.

## 11. Regime mapping interpretation
If `regime_mapping_summary` exists, explain:
- which axes were swept
- whether the current winner remains stable across those sweeps
- the first degradation point
- the first failure point
- the first inversion point, if any
- whether the winner behaves like a sharp peak, broad plateau, or mixed basin
- whether results support “design around the winner”, “choose a broader-basin alternative”, or “use control strategy to stay in the winner basin”

If `regime_mapping_summary` does not exist, explicitly say that regime mapping evidence is not yet present and that conclusions remain local.

Then score confidence.

## 12. Production hardening
Explain:
- whether runtime budgets were met for candidate / benchmark / sensitivity paths
- whether the run used native or proxy evaluation in practice
- what fraction of scoring still depends on simplified surrogate terms
- which realism terms remain omitted
- whether replay artifacts and occupancy conflict traces are present and informative
- whether runtime budgets forced any approximation downgrade

Then score confidence.

## 13. Confidence table
Finish with a compact table:

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|

## 14. Final verdict
End with:
- Overall benchmark confidence: low / medium / medium-high / high
- Why: one short paragraph
- What to improve next: top 3 upgrades

# Confidence scoring rubric

Score each model against an ideal reference implementation.

Use this scale:
- 5 / 5 = close to engineering-grade for the benchmark purpose
- 4 / 5 = good simplified model, unlikely to mislead on the main ranking question
- 3 / 5 = useful directional proxy, but large caveats
- 2 / 5 = weak proxy, meaningful risk of ranking distortion
- 1 / 5 = too crude to trust for architecture conclusions

For each score, also state:
- why it got that score
- the largest missing realism term
- whether improving that term is likely to change ranking materially

# Ideal-reference comparison rule

For every section, compare the current implementation against an ideal but expensive version.

Examples:

## Coordination model
Current might be:
- heuristic scheduler
- approximate conflicts
- simple utilization metrics

Ideal would be:
- time-resolved multi-agent scheduler
- explicit shared-workspace occupancy
- deadlock analysis
- stochastic arrivals and execution variability
- richer collision and blocking model

## Cost model
Current might be:
- structured heuristic component proxies

Ideal would be:
- BOM-style costing
- frame/stiffness scaling
- controls and integration labor
- commissioning cost
- maintenance and access penalties
- family-specific hidden costs

## Trajectory model
Current might be:
- explicit topology generation
- bounded refinement
- local replanning optimization

Ideal would be:
- constrained trajectory optimization over continuous state/control space
- start/end region optimization
- actuator limits and jerk penalties
- obstacle-aware global pathing
- family-specific dynamics with stronger fidelity

State clearly:
- what the ideal would do differently
- whether that difference is likely to affect architecture ranking

# Production emphasis

When `production_benchmark_summary` exists, the audit must explicitly cite:
- `candidate_runtime_budget_pass`
- `benchmark_runtime_budget_pass`
- `sensitivity_runtime_budget_pass`
- `simplified_surrogate_term_fraction`
- `remaining_surrogate_terms`
- `omitted_realism_terms`
- `runtime_budget_downgrade_applied`

When `production_debug_artifacts` exists, the audit must say whether:
- deterministic replay is actually available
- serialized trajectory outputs are present
- occupancy conflict traces are present
- a failure-case replay is present
- optimization/replanning replay is present, if applicable

# Regime-mapping emphasis

When `regime_mapping_summary` exists, the audit must explicitly say:
- whether the benchmark is still only answering a local comparison question
- whether it is beginning to reveal regime transitions
- whether the current winner has a narrow basin or broad basin
- whether another family becomes preferable outside the current regime
- whether the likely next decision is architecture choice, environment shaping, or control-strategy design

Do not overclaim manifold coverage from a small set of bounded sweeps.

# Tone and standards

The report must be:
- plain English
- technically precise
- skeptical but fair
- explicit about uncertainty
- willing to say "this part is too weak to trust yet"

Do not:
- cheerlead
- hide weak spots
- imply the model is richer than it is
- collapse useful into accurate

# Required behavioral rules

- Always begin from the actual implementation.
- Always distinguish the active benchmark path from legacy code that still exists but may no longer be exercised.
- Quote formulas or heuristics in prose where helpful.
- Call out asymmetries across families explicitly.
- Treat conditional winner as a legitimate and important outcome.
- If a model is too weak to support the current conclusion, say so directly.
- If the benchmark seems to be discovering regime transitions, say that explicitly.
- If genotype files or `benchmark/architecture_types.py` change the active run set, the audit must reflect that and must not describe the benchmark as a broad family search unless the runner still does that in practice.

# Preferred final framing

The best report should leave Gareth able to answer:
- Which parts of this benchmark do I trust?
- Which parts are crude but directionally useful?
- Which parts could still be fooling me?
- Is this a local winner or a broader regime result?
- What should I improve next if I want stronger design conclusions?