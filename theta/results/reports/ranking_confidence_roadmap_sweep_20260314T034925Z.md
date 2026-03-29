# Ranking Confidence Roadmap

## Roadmap summary

This roadmap is based on [model_explainer_confidence_audit_sweep_20260314T034925Z.md](c:/Users/GGPC/Documents/ThetaRobot/theta/results/reports/model_explainer_confidence_audit_sweep_20260314T034925Z.md). Five audit findings passed the filter of `confidence <= 3` and `moderate` or `high` ranking impact. The upgrades that now dominate ranking-confidence improvement are: replacing heuristic coordination with occupancy-aware scheduling and 3D conflict realism, continuing family-neutral feasibility calibration with emphasis on rod packaging/interference neutrality, and replacing corridor-style travel summaries with reachable-volume trajectory logic. Throughput and scoring regime calibration no longer dominate because the benchmark now has a durable comparative/stress split and explicit target framing.

## Prioritized roadmap

### 1. Occupancy-aware coordination and 3D conflict scheduling

- Current model(s): `Middle-loop coordination model`
- Priority score: `6`
- Why this can change architecture ranking confidence: the comparative benchmark at `2.0 fruit/s` is now credible enough that scheduler realism, not regime ambiguity, is the clearest remaining reason the current family ordering might still be wrong.
1. Improvement objective
   Replace the current heuristic blocking and reservation proxy with a coordination model that reasons more directly about shared workspace occupancy, release timing, and collision-causing geometry.
2. Technical implementation plan
   Rework [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) around lightweight temporal-spatial occupancy reservations for pick zones, transfer corridors, and place zones. Use the new Sprint 10 diagnostics as the starting interface, but evolve them from observability into decision logic by tracking zone occupancy state, blocked-release dependencies, and coordinated release order. Wire the resulting metrics through [theta/theta_core/search.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/search.py) and [theta/evals/benchmark_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/benchmark_runner.py) so ranking can distinguish occupancy saturation from pure queue backlog.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because coordination remains a major score driver in both the comparative and stretch regimes, and the current winner still operates with heavy shared occupancy and blocked-release behavior.
5. Estimated development effort
   `large`
6. Recommended sprint grouping
   `Sprint 11`

### 2. Rod-focused packaging/interference neutrality and region-to-region feasibility calibration

- Current model(s): `Reachability / feasibility screen`
- Priority score: `6`
- Why this can change architecture ranking confidence: rod still has materially lower feasible density, and Sprint 10's new diagnostics suggest the residual bias is now more specifically packaging/interference geometry than simple gross reach.
1. Improvement objective
   Reduce family skew by making rod screening depend on more explicit region-to-region coverage and transfer geometry rather than conservative packaging/interference proxies.
2. Technical implementation plan
   Extend [theta/theta_core/reachability.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/reachability.py) and [theta/theta_core/candidate_geometry.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/candidate_geometry.py) with explicit source-to-destination coverage checks, transfer-corridor packing checks, and clearer decomposition of packaging loss versus corridor clash versus reach shortfall. Preserve the fast reject path, but tighten the second-stage logic so `rod_packaging_interference_risk` and related rejections are tied to more interpretable geometry.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because changing rod feasible density changes whether rod is losing on true evaluation or being filtered out before full comparison.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 11`

### 3. Reachable-volume trajectory and reservation-consistent motion calibration

- Current model(s): `Inner-loop trajectory model`
- Priority score: `6`
- Why this can change architecture ranking confidence: once comparative-rate scoring is no longer the main issue, the next distortion is likely to come from reduced travel summaries that still ignore actual reachable start/end geometry and scheduler-coupled motion choices.
1. Improvement objective
   Upgrade travel timing from compressed corridor estimates to candidate-specific motion summaries tied to reachable transfer geometry and coordination reservations.
2. Technical implementation plan
   Extend [theta/theta_core/trajectory_estimator.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/trajectory_estimator.py) so travel estimates use explicit pick, transfer, and place geometry informed by reachability outputs rather than one compressed span model. Feed those components consistently into coordination timing so the scheduler and trajectory layers reason about the same corridor structure. Preserve determinism and evaluator speed, but improve geometry linkage.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `high` because the `2.0` and `3.0 fruit/s` bands are close enough that better travel estimation can still reorder top families materially.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 12`

### 4. Pose and grasp-state handling realism

- Current model(s): `Benchmark task model`
- Priority score: `4`
- Why this can change architecture ranking confidence: the task model now spans the right operating regimes, but it still treats work items as position-dominant rather than pose- and grasp-conditioned tasks.
1. Improvement objective
   Add a small realism layer that makes handling difficulty depend on object pose and graspability rather than only timing variability.
2. Technical implementation plan
   Extend [theta/benchmark/task_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/task_model.yaml) and [theta/theta_core/coordination_sim.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/coordination_sim.py) with bounded pose classes or grasp-difficulty classes that affect retry probability, settle time, and handling delay. Keep the model explicit and scenario-based rather than moving into full perception simulation.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `moderate` because architectures with thin handling slack may separate further once grasp difficulty is not uniform.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 12`

### 5. Load- and stiffness-aware family cost calibration

- Current model(s): `Cost model`
- Priority score: `4`
- Why this can change architecture ranking confidence: cost is no longer the main bottleneck, but remaining structural and integration proxies can still move ranking once kinematic and coordination realism tighten further.
1. Improvement objective
   Reduce the largest remaining family cost compression without turning Theta into a full BOM estimator.
2. Technical implementation plan
   Expand [theta/benchmark/cost_model.yaml](c:/Users/GGPC/Documents/ThetaRobot/theta/benchmark/cost_model.yaml) and [theta/theta_core/scoring.py](c:/Users/GGPC/Documents/ThetaRobot/theta/theta_core/scoring.py) with a small set of load- and stiffness-aware structural multipliers plus one or two family-specific integration terms tied to span, structure size, or linkage burden. Keep the changes visible in [theta/evals/sensitivity_runner.py](c:/Users/GGPC/Documents/ThetaRobot/theta/evals/sensitivity_runner.py) so the effect remains inspectable.
3. Expected confidence improvement
   `3 -> 4`
4. Expected ranking sensitivity
   `moderate` because the benchmark is now less deficit-dominated in the comparative band, but cost is still a secondary driver relative to coordination and geometry.
5. Estimated development effort
   `medium`
6. Recommended sprint grouping
   `Sprint 13`

## Excluded items

- `Scoring / regime selection model` is excluded because its confidence is now `4 / 5`, the sweep is durable, and the benchmark target framing is now explicit in config and reports.
- `Architecture grammar` is excluded because its confidence is now `4 / 5`, and the remaining issue is downstream feasible-density calibration rather than grammar expansion.
- `Search process` is excluded because its confidence is now `4 / 5`, and the remaining imbalance is still inherited from reachability and coordination realism rather than from search generation itself.
- `Result interpretation` is excluded because its confidence is now `4 / 5`, and reporting is no longer the main limiter on ranking trust.
