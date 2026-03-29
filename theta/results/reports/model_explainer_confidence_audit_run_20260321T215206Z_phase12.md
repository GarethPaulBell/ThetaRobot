# Theta Benchmark Confidence Audit

Run audited: `20260321T215206Z`

## 1. Executive summary
Overall benchmark confidence is `medium-high` for the question Theta is now actually answering: comparative ranking inside the enabled genotype catalog under the current deterministic multi-scene native benchmark. The active path is fully native in this run, the catalog is balanced at `5/5/5`, feasible representation passes, richer scene geometry is exercised, and bounded replanning-grade optimization is used in the authoritative winner path.

The main remaining ranking-distortion risks are narrower now. The benchmark still evaluates a small hand-authored catalog rather than a broad design-space search, the scene set is still a deterministic lane ensemble rather than imported plant-scale geometry, and production hardening is mixed because both `candidate_runtime_budget_pass` and `benchmark_runtime_budget_pass` are `false` even though `runtime_budget_downgrade_applied` is `false`. That means realism is stronger, but scaling headroom is weaker than the bridge summary alone suggests.

Top 3 improvements that would most increase confidence:
- Expand beyond the current deterministic four-scene lane ensemble into larger imported or procedurally generated scene families with the same native path.
- Bring runtime back under budget without reducing fidelity, especially the `117.21832 s` benchmark runtime against a `60.0 s` budget.
- Stress the winner against broader catalog and scenario variation so the result is not only a robust catalog winner but also a stronger regime-boundary result.

## 2. Benchmark task model
Theta still models `fruit_like_spheres` with `diameter_mm: [70, 100]` and `mass_g: [150, 300]`. The workspace is a lane-style pick-transport-place task with `pick_region_m: [1.2, 0.8, 0.3]`, `place_region_m: [0.4, 0.8, 0.2]`, `throughput_target_fruit_per_s: 3.0`, and `arrival_process.rate_fruit_per_s: 3.0`. Handling constraints are explicit enough to matter: bruise sensitivity, settle time, source bursts, place congestion, grasp failure, and execution uncertainty are all active in the authoritative run.

Tasks are now generated against literal workspace sources/destinations plus deterministic scene presets from `scene_realism`, then sampled into native feasibility, trajectory, and coordination passes. Operationally, the throughput target means the benchmark is judging whether the machines can sustain about `3 fruit/s` in this represented task envelope, not whether they dominate at arbitrary higher demand. The run’s own regime summary labels the result `contested_but_subtarget`, with winner attainment fraction `0.666667`, so the comparison is meaningful but still below target.

Relative to a richer physical task model, what is still omitted is large-scale scene diversity, richer object classes, and closed-loop plant interaction beyond the benchmark’s bounded execution perturbation model. This is a good benchmark task model now, but still not an operations twin.

Confidence: `4/5`
Why: the task now materially drives ranking through native scenes, native execution perturbations, and deterministic scene variation.
Largest missing realism term: broader real-scene diversity.
Likely ranking impact: moderate, especially if family strengths invert in denser or less lane-like environments.

## 3. Architecture grammar
The repo still contains the legacy family grammar, but the active benchmark is not using it as a broad sampled search. `task_model.yaml.architecture_genotypes.benchmark_mode` is `genotype_catalog`, `benchmark_runner.py` instantiates explicit genotypes from `benchmark/genotypes/*.yaml`, and `theta_core/search.py` evaluates those explicit candidates. So this run is a catalog benchmark, not a full architecture-space search.

The active machine families are `cartesian_multi_arm`, `gantry_multi_head`, and `rod_link_grabber_array`. The catalog is balanced in enabled count: `5` per family. It is also balanced enough in feasible representation for this run: cartesian `5`, gantry `4`, rod `5`. That is a major improvement over earlier audits where rod or gantry feasibility collapsed before deeper evaluation.

The remaining asymmetry is that gantry is still the least feasible family in the active envelope, with a `0.8` feasible fraction and `insufficient_source_access` as the only recorded reject reason. So the grammar is balanced in catalog count, but not perfectly symmetric in feasible density.

Confidence: `4/5`
Why: the benchmark now states its scope honestly and the active grammar is explicit, balanced, and inspectable.
Largest missing realism term: broader genotype coverage within each family and beyond the current `15` machines.
Likely ranking impact: moderate if the current catalog underrepresents a strong subregion of gantry or cartesian designs.

## 4. Reachability / feasibility screen
Precheck now starts with the native task-conditioned path for genotype-backed candidates. It instantiates runtime machines, samples deterministic feasibility tasks from literal source/destination regions, applies shared scene constraints, and rejects on native access failure rather than family proxy envelopes. In this run, reachability stages are almost entirely `task_native_pass`, with no second-stage proxy pass in the authoritative path.

The generalized scene geometry work is real: the scene layer now supports `sphere`, `box`, `capsule`, `polygon_prism`, and `compound`, and those shapes flow into native clearance queries. The rejections visible in this run are not random artifacts; gantry failures are all `insufficient_source_access`. That is easier to trust than the older footprint-driven reject logic.

Bias risk remains because the feasibility task bank is still tiny and deterministic. That means an unlucky family-specific access edge can still matter more than it would in a larger sample. But this screen is now much closer to what it claims to represent.

Confidence: `4/5`
Why: literal geometry and task-conditioned native access now dominate the active path.
Largest missing realism term: larger and more varied feasibility task banks.
Likely ranking impact: moderate; the remaining gap mainly affects edge cases and family coverage density.

## 5. Inner-loop trajectory model
Trajectory estimation is now native for the active path. `trajectory_solver.py` builds explicit path topologies, evaluates them against kinodynamic and scene-clearance constraints, supports topology refinement, and now also supports bounded local replanning optimization. The winner’s run metrics show this path is active: `trajectory_planner_mode = task_native`, `trajectory_planner_iteration_count = 132`, `trajectory_candidate_archetype_count = 39`, and `trajectory_scene_generalized_geometry_task_count = 2`.

Start and end are treated as literal sampled task points, not abstract region centers. Family-specific geometry and dynamic limits matter through runtime instantiation and plan evaluation. Compared with a true globally optimal constrained trajectory optimizer, this is still benchmark-bounded: candidate topologies are generated deterministically, then refined or locally re-optimized, rather than solved by a full nonlinear optimal-control or search-based planner over a large continuous action space.

Still, 12.5b materially changes the credibility of the planner story. The benchmark can now distinguish `topology_only`, deterministic refinement, and `local_optimization`. The winner uses `arc_detour` nominally and uses local optimization in occupancy-conflict situations, with replay evidence.

Confidence: `4/5`
Why: the active path is no longer a scalar travel-time proxy and now includes bounded replanning.
Largest missing realism term: globally optimal or more exhaustive replanning under broader geometry.
Likely ranking impact: moderate, especially if a future broader optimizer favors machines that need more complex path adaptation.

## 6. Middle-loop coordination model
Coordination is now native and occupancy-backed in practice. The run is `native_mode` across the top 10, `occupancy_precision_mode` is `indexed_polyline_windows`, and the winner shows real coordination load: `winner_corridor_conflicts = 79`, `winner_scene_conditioned_conflicts = 79`, `winner_scene_detour_reservations = 45`, `winner_shared_zone_occupied_fraction = 0.283995`.

Task assignment is still pragmatic rather than globally optimal. Workers are selected greedily, reservations are checked against an occupancy index, and conflicts can be resolved by delay, warp, or now by bounded path replanning. Execution perturbation can also trigger replanning. That is a large step up from heuristic conflict penalties alone, but it is still not a full multi-agent optimal scheduler with deadlock search or long-horizon joint planning.

This is now a useful and reasonably trustworthy coordination benchmark model. The biggest difference from an ideal model is that it remains local and bounded. It resolves the next conflict intelligently; it does not solve the whole mission jointly.

Confidence: `4/5`
Why: explicit indexed occupancy, scene-conditioned conflicts, and real replanning are active in the authoritative path.
Largest missing realism term: globally coordinated multi-agent replanning over longer horizons.
Likely ranking impact: moderate; could matter if one family benefits from coordinated batch scheduling rather than local conflict resolution.

## 7. Cost model
CapEx is no longer just a black-box family proxy. The model now decomposes costs into mechanical, controls, sensing, and commissioning terms, and also exposes maintenance and integration burdens. For the winner, the dominant CapEx driver is `mechanical_capex_cost`, while the dominant complexity driver is `controls_architecture_burden`. That is much more legible than earlier versions.

The current cost model still uses structured heuristics, not a true BOM or deployment estimate. It does not model vendor-specific parts, labor-market variation, or plant-specific installation constraints in detail. But it now includes enough of the hidden deployment stack that family mispricing risk is materially lower than before.

The most likely remaining mispricing risk is for architectures whose real controls burden or maintenance access burden grows faster than the current heuristic weights imply. Rod and gantry systems can both hide that in different ways.

Confidence: `4/5`
Why: explicit deployment profile terms now exist and affect ranking transparently.
Largest missing realism term: BOM- and deployment-specific cost calibration.
Likely ranking impact: low to moderate; could reorder close contenders, less likely to overturn a large score gap by itself.

## 8. Scoring model
The primary score still centers on throughput against a target, with CapEx, complexity, conflicts, waiting, and utilization shaping the final objective. The important improvement is that the target is no longer obviously unreachable in the represented regime, and the result is now interpreted through regime metrics instead of pretending every run is a direct target-hit contest.

Sensitivity evidence is stronger now. The winner family stays rod across the listed target perturbations, and the report explicitly distinguishes the observed contested regime from stress-style interpretations. That means the scoring model is now doing what a benchmark score should do: not hiding target dependence, but exposing it.

The main caveat is that the winner is still subtarget in the base scenario, so some of the score is still ranking “best under pressure” rather than “clear target achiever.” That is acceptable, but it should be read as a contested benchmark result, not an operational guarantee.

Confidence: `4/5`
Why: scoring is now aligned with a reachable regime and exposed through sensitivity summaries.
Largest missing realism term: richer task-regime sweeps and more workload families.
Likely ranking impact: moderate if another family dominates outside the current contested regime.

## 9. Search process
The active search process is explicit catalog evaluation. `benchmark_runner.py` loads explicit genotype candidates from `benchmark/genotypes`, and `theta_core/search.py` evaluates those explicit candidates per seed. Seeds now drive repeated evaluation of a fixed catalog, not broad family sampling over a large generative space.

Coverage is strong for the benchmark’s stated scope. `catalog_coverage_summary` shows balanced enabled counts and feasible representation pass. Search is therefore fair enough as a catalog comparison. It is not fair to interpret it as a broad statement about the whole design space of the three families.

Because the run is catalog-based, the main search bias risk is catalog design rather than sampler bias. If a strong gantry or cartesian genotype is missing, the benchmark will not discover it. Within the given catalog, though, the result is no longer obviously driven by an outer-loop asymmetry.

Confidence: `4/5`
Why: the active process is explicit, balanced, and reproducible.
Largest missing realism term: wider genotype coverage or a stronger outer-loop search over native machines.
Likely ranking impact: moderate if important genotype regions are currently absent.

## 10. Result interpretation
This run proves something narrower but stronger than earlier runs: inside the enabled `15`-machine genotype catalog, under the current deterministic multi-scene native benchmark, `rod_triple_fastlane` is the robust winner. Seed agreement is `1.0`, the top winner family is stable across sensitivity scenarios, and the run is deeply inspectable through saved trajectory, execution, occupancy, failure, refinement, and optimization replays.

It does not prove that rods dominate the full architecture design space, or that the winner would remain best under arbitrary plant layouts, workload distributions, or cost assumptions. It also does not prove production runtime practicality, because budgets are currently exceeded.

The naive 4-Cartesian-style baseline appears genuinely dominated in this benchmark, not merely tied and broken by noise. The score margins versus the nominal cartesian baseline are large. More importantly, the benchmark is now starting to reveal a regime story: rod variants dominate this catalog under the current contested lane regime, while gantry remains feasible but much weaker in throughput.

Confidence: `4/5`
Why: the current result is robust within the stated scope and supported by replay artifacts.
Largest missing realism term: broader scene and catalog generalization.
Likely ranking impact: moderate if the deployment context changes materially.

## 11. Production hardening
This is the weakest section relative to the rest. The run is fully native in practice and the saved artifacts are strong: deterministic replay is available, trajectory outputs exist, occupancy conflict traces exist, a failure-case replay exists, and there is an explicit optimization replan replay. `simplified_surrogate_term_fraction` is `0.0` and `remaining_surrogate_terms` is empty, which is excellent.

But production hardening is not yet “engineering-grade done” because runtime budgets are failing. `candidate_runtime_budget_pass = false`, `benchmark_runtime_budget_pass = false`, and `benchmark_runtime_s = 117.21832` against a `60.0 s` budget. No runtime downgrade was applied, so fidelity won, but scalability did not. That matters if Theta is meant to run larger catalogs or scenario ensembles routinely.

Confidence: `3/5`
Why: the benchmark is legible and replayable, but not yet runtime-disciplined.
Largest missing realism term: performance/scaling discipline under production budgets.
Likely ranking impact: low on current scores, high on deployability of the benchmark process itself.

## 12. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Benchmark task model | Native deterministic multi-scene lane tasks with handling, congestion, failure, and execution uncertainty | 4 | Scene/task ensemble is still narrow | Moderate | 3 |
| Architecture grammar | Explicit `genotype_catalog` with balanced `5/5/5` family coverage | 4 | Missing strong unseen genotypes | Moderate | 3 |
| Reachability / feasibility | Native task-conditioned literal geometry screen | 4 | Small deterministic feasibility bank | Moderate | 3 |
| Inner-loop trajectory | Native topology planning plus refinement and bounded local optimization | 4 | No global optimal-control planner | Moderate | 2 |
| Middle-loop coordination | Indexed occupancy, scene-conditioned conflicts, local replan recovery | 4 | Local rather than joint global scheduling | Moderate | 2 |
| Cost model | Structured deployment profile with explicit controls/sensing/commissioning burdens | 4 | Heuristic rather than BOM-calibrated costs | Low-Moderate | 4 |
| Scoring model | Reachable contested target with sensitivity summaries | 4 | Still somewhat subtarget in base regime | Moderate | 4 |
| Search process | Explicit seeded catalog evaluation, not broad design search | 4 | Catalog design bias | Moderate | 3 |
| Result interpretation | Robust catalog winner with replay-backed evidence | 4 | Overgeneralizing beyond catalog/scope | Moderate | 2 |
| Production hardening | Full replayability, zero surrogate score terms, but runtime budgets fail | 3 | Scaling/runtime shortfall | Low on ranking, high on workflow quality | 1 |

## 13. Final verdict
Overall benchmark confidence: `medium-high`

Why: Theta now has a credible native benchmark for this catalog-comparison question. The authoritative run is fully native, exercises generalized scene geometry and local replanning optimization, clears both previous bridge blockers, and produces replayable evidence for the winner. The remaining reasons not to call it `high` are mostly about breadth and operational scale: the benchmark still covers a narrow deterministic scene family, a fixed catalog, and it currently misses its own runtime budgets.

What to improve next:
- Reduce runtime enough to satisfy candidate and benchmark budgets without turning realism back off.
- Expand the scene ensemble beyond the current deterministic lane family while keeping the same native path and replay quality.
- Broaden the genotype catalog or add a stronger native outer-loop search so the result becomes less catalog-contingent.
