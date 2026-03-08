# Ranking Confidence Roadmap

## Roadmap summary

This roadmap is based on [model_explainer_confidence_audit_run_20260308T020950Z.md](c:/Users/GGPC/Documents/ThetaRobot/theta/results/reports/model_explainer_confidence_audit_run_20260308T020950Z.md). Eight audit findings passed the filter of `confidence <= 3` and `moderate` or `high` ranking impact. The upgrades that now dominate ranking-confidence improvement are: calibrating the workspace feasibility screen so family acceptance rates are more trustworthy, fixing the coordination conflict metric so blocking severity is not flattened to `1.0`, and validating the throughput/scoring regime so the benchmark is not mainly ranking shared infeasibility.

## Prioritized roadmap

### 1. Workspace feasibility and family-neutral reachability calibration

- Current model(s): `Reachability / feasibility screen`, `Architecture grammar`
- Priority score: `9`
- Why this can change architecture ranking confidence: the current verdict is already `benchmark inconclusive` because feasible coverage differs materially by family, so the prefilter is still shaping the ranking before the deeper evaluator can do its job.
1. Improvement objective
   Replace the current coarse reject rules with a family-aware but more family-neutral feasibility check that better reflects actual reachable pick/place envelopes.
2. Technical implementation plan
   Extend [theta/theta_core/reachability.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/reachability.py) and [theta/theta_core/candidate_geometry.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/candidate_geometry.py) with a second-stage geometric check for borderline candidates. Keep the fast axis/footprint reject path, but add an envelope-overlap test that samples or deterministically bounds accessible source and destination regions, clearance, and family-specific workspace holes. Record second-stage pass/fail counts separately in run outputs so family feasibility asymmetry can be audited explicitly.
3. Expected confidence improvement
   `2 -> 4`
4. Expected ranking sensitivity
   `high` because changing which families survive the prefilter changes which architectures are available to win at all.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 4`

### 2. Coordination occupancy and conflict-metric calibration

- Current model(s): `Middle-loop coordination model`
- Priority score: `9`
- Why this can change architecture ranking confidence: the current top rows still report `conflict_penalty = 1.0`, so the coordination layer is generating realism but then collapsing candidate differences into a saturated scalar.
1. Improvement objective
   Make queueing, blocking, and interference severity measurable enough that the ranking can distinguish heavily conflicted designs from merely busy ones.
2. Technical implementation plan
   Rework [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) so it tracks separate queue delay, blocking delay, overlap count, and interference duration instead of treating any delayed arrival as equivalent conflict. Replace the current binary-style conflict aggregation with a severity-weighted metric tied to blocking time or occupancy violations. Emit conflict diagnostics into seed outputs so the scorer can be calibrated against actual coordination behavior rather than raw event counts.
3. Expected confidence improvement
   `2 -> 4`
4. Expected ranking sensitivity
   `high` because the current ranking is losing discrimination among top candidates once conflicts saturate.
5. Estimated development effort
   `large`
6. Recommended sprint grouping
   `Sprint 4`

### 3. Throughput-regime and scoring-weight validation

- Current model(s): `Scoring model`, `Benchmark task model`
- Priority score: `6`
- Why this can change architecture ranking confidence: with a target of `8 fruit/s` and current winners at about `1.4 fruit/s`, the benchmark is still ranking designs inside a broadly infeasible regime.
1. Improvement objective
   Validate whether the current target and weights are intentionally stress-testing infeasible designs or accidentally making the score mainly rank relative shortfall.
2. Technical implementation plan
   Extend [theta/evals/sensitivity_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/sensitivity_runner.py), [theta/benchmark/scoring.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/scoring.yaml), and [theta/evals/benchmark_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/benchmark_runner.py) to support regime sweeps over throughput targets plus conflict/complexity/wait weights. Add reporting that distinguishes "near-target ranking" from "infeasible-regime ranking" and surface normalized shortfall metrics so candidate comparisons remain interpretable even when no family is close to target.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because a score that is calibrated for a realistically contested regime can reorder families that are currently separated mostly by how they fail.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 5`

### 4. Trajectory calibration against reachable envelopes

- Current model(s): `Inner-loop trajectory model`
- Priority score: `6`
- Why this can change architecture ranking confidence: geometry now matters, but travel is still derived from reduced transfer summaries rather than actual envelope-specific start/end choices.
1. Improvement objective
   Calibrate the family-aware travel model so its geometry penalties correspond more closely to candidate-specific reachable motion.
2. Technical implementation plan
   Extend [theta/theta_core/trajectory_estimator.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/trajectory_estimator.py) to derive travel components from candidate envelopes rather than only task-region extents. Use output from the reachability layer to estimate plausible start and end corridors, add per-family travel decomposition to saved metrics, and calibrate the reduced model against a small deterministic reference set instead of only hand-tuned penalties.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because once the prefilter is less dominant, better envelope-based travel penalties can still reshuffle family ordering materially.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 5`

### 5. Family BOM calibration for hidden cost drivers

- Current model(s): `Cost model`
- Priority score: `6`
- Why this can change architecture ranking confidence: the cost model is now directionally useful, but residual hidden costs can still reorder families once score margins narrow.
1. Improvement objective
   Keep the cost model inspectable while reducing the largest remaining family-specific proxy errors.
2. Technical implementation plan
   Expand [theta/benchmark/cost_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/cost_model.yaml) and [theta/theta_core/scoring.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/scoring.py) with a small explicit set of missing cost drivers: control-cabinet scaling, installation/commissioning proxy terms, cabling or utility distribution, and service-access penalties by family. Wire those terms into [theta/evals/sensitivity_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/sensitivity_runner.py) so their ranking effect is visible rather than hidden.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because the remaining family cost errors are now a larger share of the margin than before the Sprint 2 cost fixes.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 5`

### 6. Source/sink realism and handling-loss extension

- Current model(s): `Benchmark task model`
- Priority score: `4`
- Why this can change architecture ranking confidence: the task model now captures timing variability, but still assumes ideal supply and placement apart from lightweight jitter.
1. Improvement objective
   Add the smallest extra realism layer that captures disorder, retries, and downstream congestion without turning the benchmark into an open-ended simulator.
2. Technical implementation plan
   Extend [theta/benchmark/task_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/task_model.yaml) and [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) with bounded source burstiness, place-side congestion delay, and simple grasp-failure retry or skip probabilities. Keep the implementation scenario-based and inspectable so the benchmark remains fast and transparent.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `moderate` because architectures that only win under ideal flow may lose that advantage once retries and downstream congestion appear.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 6`

## Excluded items

- `Architecture grammar` passed the confidence filter, but it is not a standalone roadmap item because the main remaining issue is family feasibility asymmetry, which should be fixed inside the reachability and trajectory upgrades rather than by broadening the grammar itself.
- `Search process` passed the confidence filter, but it is intentionally excluded as a standalone next sprint because the current search generator is already stratified across active dimensions. The larger ranking-confidence gain now comes from fixing the upstream feasibility model before adding adaptive or coverage-corrective search logic.
