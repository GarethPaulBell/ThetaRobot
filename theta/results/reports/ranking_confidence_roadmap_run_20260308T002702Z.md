# Ranking Confidence Roadmap

## Roadmap summary

This roadmap is based on [model_explainer_confidence_audit_run_20260308T002702Z.md](c:/Users/GGPC/Documents/ThetaRobot/theta/results/reports/model_explainer_confidence_audit_run_20260308T002702Z.md). Nine audit findings passed the filter of `confidence <= 3` and `moderate` or `high` ranking impact. The upgrades that dominate ranking-confidence improvement are: fixing the primary ranking objective so it reflects the benchmark’s stated tradeoff, replacing worker-count coordination proxies with geometry-aware coordination, and replacing mover-count trajectory proxies with family-specific region-to-region motion estimates.

## Prioritized roadmap

### 1. Primary ranking objective and sensitivity framework

- Current model(s): `Scoring model`, `Result interpretation`
- Priority score: `12`
- Why this can change architecture ranking confidence: the active benchmark is effectively ranking throughput deficit plus CapEx, so the current winner may be an artifact of the hard deficit penalty rather than a robust architecture advantage.
1. Improvement objective
   Align the primary score with the benchmark’s intended ranking question and make assumption sensitivity explicit instead of implicit.
2. Technical implementation plan
   Update [theta/benchmark/scoring.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/scoring.yaml) and [theta/theta_core/scoring.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/scoring.py) so the primary objective includes the realism terms that are currently only secondary metrics, or define a validated two-stage score where throughput feasibility, CapEx, complexity, and conflicts all have an intentional role. Implement real perturbation sweeps in [theta/evals/sensitivity_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/sensitivity_runner.py) for throughput target and cost coefficients, and update reporting so the nominal 4-cartesian baseline and the best searched cartesian candidate are shown as separate comparisons.
3. Expected confidence improvement
   `1 -> 4`
4. Expected ranking sensitivity
   `high` because even a small change in the active objective can reorder families immediately when current margins are dominated by the `1,000,000 x throughput deficit` term.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 1`

### 2. Geometry-aware coordination model

- Current model(s): `Middle-loop coordination model`
- Priority score: `12`
- Why this can change architecture ranking confidence: the current winner benefits from a queue model that treats architectures as identical parallel workers once effective worker count is high enough.
1. Improvement objective
   Replace the identical-worker queue with a coordination model that exposes blocking, shared-workspace occupancy, and family-specific parallelism limits.
2. Technical implementation plan
   Rework [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) so tasks are assigned over time-resolved worker states with explicit spatial contention rules. Use active family parameters such as `arm_spacing_m`, `pivot_spacing_m`, and `head_spacing_m` to determine whether neighboring movers or heads can operate concurrently. Model waiting from blocking separately from arrival-queue delay, and make conflict penalty reflect actual interference events rather than any positive wait.
3. Expected confidence improvement
   `1 -> 4`
4. Expected ranking sensitivity
   `high` because architectures that currently look equivalent at the same worker count may separate sharply once interference and concurrency limits are modeled.
5. Estimated development effort
   `large`
6. Recommended sprint grouping
   `Sprint 1`

### 3. Family-specific region-to-region trajectory model

- Current model(s): `Inner-loop trajectory model`
- Priority score: `12`
- Why this can change architecture ranking confidence: motion time is currently almost a function of mover count only, so the benchmark is not learning whether one geometry actually transports fruit better than another.
1. Improvement objective
   Make inner-loop motion time depend on family geometry, reachable start/end regions, and actuator layout rather than a single shared path-length proxy.
2. Technical implementation plan
   Replace the current estimator in [theta/theta_core/trajectory_estimator.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/trajectory_estimator.py) with a family-aware region-to-region travel model. Compute candidate-specific horizontal and vertical travel from the actual reachable pick/place envelopes, include per-family acceleration limits or motion penalties, and use active parameters such as `travel_x_m`, `travel_y_m`, `rod_length_m`, `stroke_angle_deg`, and `head_spacing_m` so currently dead or weak geometry terms affect travel time. Keep it fast by caching reduced signatures rather than reverting to full continuous optimization.
3. Expected confidence improvement
   `1 -> 4`
4. Expected ranking sensitivity
   `high` because once geometry-dependent travel penalties appear, the present gantry advantage may shrink, grow, or invert depending on actual transport realism.
5. Estimated development effort
   `large`
6. Recommended sprint grouping
   `Sprint 1`

### 4. Workspace feasibility and reachability upgrade

- Current model(s): `Reachability / feasibility screen`
- Priority score: `9`
- Why this can change architecture ranking confidence: the accepted candidate pool differs materially by family today, so the current ranking is partly downstream of a coarse prefilter.
1. Improvement objective
   Replace axis-threshold reachability with a family-aware workspace feasibility check that better matches actual accessible regions.
2. Technical implementation plan
   Extend [theta/theta_core/reachability.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/reachability.py) to evaluate feasible pick/place envelopes, not just axis maxima. Add checks for workspace holes, rod stroke limits, z-clearance interactions, and spacing-dependent interference. Preserve a fast reject path, but only after introducing a second-stage geometric check for borderline candidates. Record rejection reason distributions by family in the saved run outputs so feasibility-density asymmetry is visible.
3. Expected confidence improvement
   `2 -> 4`
4. Expected ranking sensitivity
   `high` because changing which candidates survive precheck changes which architectures can compete in the deeper evaluator at all.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 2`

### 5. Cost model integrity and family-aware CapEx

- Current model(s): `Cost model`
- Priority score: `9`
- Why this can change architecture ranking confidence: multi-gripper architectures are currently undercosted and several omitted cost terms can bias family ordering.
1. Improvement objective
   Make CapEx internally consistent for multi-mover architectures and add the smallest set of family-sensitive cost terms needed to avoid misleading rankings.
2. Technical implementation plan
   Fix end-effector multiplicity in [theta/theta_core/scoring.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/scoring.py) so gripper/head costs are charged per mover where appropriate. Then extend [theta/benchmark/cost_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/cost_model.yaml) with a limited BOM-style structure for frame, integration, controls, and safety overheads that scale differently by family. Keep the model inspectable by using explicit formulas and running sensitivity sweeps against each added term.
3. Expected confidence improvement
   `2 -> 4`
4. Expected ranking sensitivity
   `high` because current family ordering is partly driven by CapEx, and correcting systematic underpricing can reorder rod, cartesian, and gantry comparisons.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 2`

### 6. Baseline-truthfulness and robustness verification

- Current model(s): `Result interpretation`
- Priority score: `9`
- Why this can change architecture ranking confidence: the current report can overstate confidence by comparing against the wrong baseline and by calling robustness without implemented sensitivity evidence.
1. Improvement objective
   Make the proof-point verdict honest by separating nominal-baseline truth from best-family search results and by requiring actual robustness evidence.
2. Technical implementation plan
   Update [theta/evals/benchmark_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/benchmark_runner.py) and [theta/theta_core/experiment_log.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/experiment_log.py) so every report includes both the nominal `4`-cartesian baseline and the best searched cartesian design. Wire the real perturbation results from [theta/evals/sensitivity_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/sensitivity_runner.py) into the report and block any `robust winner` style framing unless those perturbations have been executed.
3. Expected confidence improvement
   `2 -> 4`
4. Expected ranking sensitivity
   `high` because separating nominal-baseline proof from best-family competition can change whether the current result is interpreted as robust, conditional, or merely benchmark-specific.
5. Estimated development effort
   `small`
6. Recommended sprint grouping
   `Sprint 2`

### 7. Task realism for handling variability

- Current model(s): `Benchmark task model`
- Priority score: `6`
- Why this can change architecture ranking confidence: object and handling realism terms are declared in config but currently disconnected from the evaluator, so the benchmark may be overtrusting architectures that only win under idealized fruit flow.
1. Improvement objective
   Connect the declared task descriptors to execution realism without turning the benchmark into an open-ended simulator.
2. Technical implementation plan
   Use [theta/benchmark/task_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/task_model.yaml) to introduce lightweight variability terms for fruit size, handling settle time, and bruising-sensitive speed limits. Feed those terms into [theta/theta_core/trajectory_estimator.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/trajectory_estimator.py) and [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) as bounded stochastic or scenario-based modifiers rather than full physics.
3. Expected confidence improvement
   `2 -> 3`
4. Expected ranking sensitivity
   `moderate` because architectures with thin timing margins may lose their apparent advantage once handling variability and gentler motion limits are represented.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 3`

## Excluded items

- `Architecture grammar` was not made a standalone sprint item because its main weak points are inactive parameters and family semantics that should be resolved while implementing the trajectory, coordination, and reachability upgrades. Once those models are upgraded, remove any still-dead parameters from [theta/benchmark/families.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/families.yaml) and tighten the grammar around only realism-relevant degrees of freedom.
- `Search process` was not made a standalone early item because its biggest current weakness is wasted budget on inactive or weakly modeled dimensions. After the realism upgrades above, then update [theta/theta_core/search.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/search.py) to rebalance coverage across active dimensions and feasibility density.
