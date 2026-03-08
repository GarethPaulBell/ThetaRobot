# Model Explainer / Confidence Auditor Report

- Audit date: `2026-03-08`
- Authoritative run: `20260308T030012Z`
- Grounding artifacts:
  - `theta/results/runs/run_20260308T030012Z/report.md`
  - `theta/results/runs/run_20260308T030012Z/summary.json`
  - `theta/results/runs/run_20260308T030012Z/seed_*/run.json`
  - `theta/benchmark/*.yaml`
  - `theta/theta_core/*.py`
  - `theta/evals/*.py`

## 1. Executive summary

Overall benchmark confidence is still low, but it is materially better than the earlier post-Sprint-6 state. The benchmark is no longer failing the most basic like-for-like comparison: the nominal `4`-cartesian baseline is now feasible and explicitly scored, cartesian feasible coverage is no longer near zero, and the largest family-feasibility gap dropped from `0.355012` to `0.1814`. That is a real improvement in legibility and fairness.

The biggest remaining ranking-distortion risks are now narrower and more explicit. First, the benchmark is still operating in a strongly subtarget regime: the winner reaches only `15.8333%` of the `8 fruit/s` target, so the score is still mainly ranking different ways of missing the target. Second, family feasibility is improved but not neutral yet, with rod still much harder to instantiate feasibly than gantry or cartesian. Third, the coordination layer is richer than before, but it still produces extremely large queueing terms and remains a heuristic scheduler rather than a true shared-workspace planner.

Top 3 improvements that would most increase confidence are:
- calibrate the throughput target and scoring regime so the benchmark can rank architectures in a realistically contested operating band rather than deep shared infeasibility
- continue family-neutral reachability and packaging calibration, especially for rod feasibility density
- upgrade coordination from earliest-finish heuristic plus blocking rules toward occupancy-aware scheduling with stronger queue/throughput calibration

## 2. Benchmark task model

The task model assumes fruit-like spheres with diameter range `70-100 mm` and mass range `150-300 g`. The workspace is defined by bounded pick and place regions, a footprint limit of `1.8 x 1.2 m`, a height limit of `1.8 m`, and a `30 s` evaluation horizon. Tasks are generated from a nominal deterministic arrival rate of `8 fruit/s`, then perturbed by arrival jitter, source bursts, and recovery intervals. Handling realism now includes sampled object size, mass, settle time, service-time jitter, bruising-sensitive speed scaling, place-side congestion, and grasp-failure retry or skip behavior.

Operationally, the throughput target means the benchmark is asking whether an architecture can sustain an arrival stream of roughly `240` tasks over the horizon. The evaluator does not treat that as a soft aspiration; the deficit term makes it a central ranking driver. That is useful if the target is intentionally a stress regime, but the current outputs show that none of the leading designs are remotely close.

What is still omitted relative to a richer physical task model is substantial: no object pose distribution, no grasp-quality or slip geometry, no compliance/contact model, no orientation constraints, no source depletion, no downstream buffer model beyond lane-style congestion, and no explicit damage/failure consequence beyond retries and speed scaling. The task model is now a bounded stochastic operations proxy, not a physics or controls model.

Confidence: `3 / 5`

Why: the task model now drives real execution variability rather than decorative config fields, and Sprint 6 added meaningful source/sink and failure realism. The largest missing realism term is explicit object-pose and grasp-state modeling. Improving that term is likely to change ranking moderately because architectures with thin timing margins may separate further once grasp geometry matters.

## 3. Architecture grammar

The benchmark still searches three explicit families:
- `cartesian_multi_arm`
- `rod_link_grabber_array`
- `gantry_multi_head`

The grammar is now in reasonably good shape for benchmark purposes. Parameter bounds are explicit, live in the evaluator, and the nominal baseline is no longer a midpoint placeholder. Parameters such as `arm_spacing_m`, `stroke_angle_deg`, `head_spacing_m`, and `beam_overhang_m` now affect reachability, packaging, trajectory, coordination, and cost in visible ways.

The remaining issue is not dead parameters but effective density. Search is family-balanced in generated count, yet the practical feasible region is still uneven after filtering: `0.312288` cartesian, `0.3672` gantry, and `0.1858` rod. That is much better than before, especially for cartesian, but it still means the grammar is not equally easy to realize across families under the current task and packaging models.

Confidence: `4 / 5`

Why: the grammar is explicit, connected, and no longer misleading about the nominal baseline. The largest missing realism term is still family-neutral feasible-density calibration rather than broader syntax. Improving that term is likely to affect ranking moderately because it changes how much of each family's declared space is actually reachable in search.

## 4. Reachability / feasibility screen

The reachability screen in `theta_core/reachability.py` still works in two layers. It computes family-specific axis reach, footprint, and packaging checks, then sends borderline candidates through `workspace_envelope_assessment` in `theta_core/candidate_geometry.py`. That second stage now provides explicit envelope scores and separate pass/reject accounting.

This is now much better grounded than the earlier screen. The current run shows that clearly: the nominal `4`-cartesian baseline is feasible, cartesian feasible coverage is no longer effectively zero, and second-stage diagnostics are visible in the report. Sprint 7 fixed a real modeling issue by treating cartesian lane spacing as shared rail packaging rather than effectively double-counting it in footprint.

But this is still a heuristic prefilter, not a geometric solver. Pick and place regions are reduced to extents, family workspace holes are modeled by family-specific formulas rather than explicit coverage maps, and rod remains much more strongly filtered than the other two families. The benchmark verdict is still `benchmark inconclusive` partly because the remaining feasible-fraction gap of `0.1814` is still considered material.

Confidence: `3 / 5`

Why: the screen has moved from weak proxy to useful but still approximate. The largest missing realism term is explicit region-to-region coverage geometry for each family rather than extent-based heuristics. Improving that term is likely to change ranking highly because it still changes who gets to compete at all.

## 5. Inner-loop trajectory model

The trajectory estimator in `theta_core/trajectory_estimator.py` remains a reduced family-aware travel model. It builds motion terms from family geometry, applies trapezoidal or triangular motion timing with shared `vmax` and `amax`, then adjusts travel by handling variability and reachability-envelope calibration. Candidate-specific envelope measures now influence path-length and calibration factors, which is a real improvement over pure task-region summaries.

What it still does not do is optimize motion through actual reachable start/end volumes. There is no obstacle-aware planning, no coupled actuator dynamics, no jerk limit, no reservation-aware pathing, and no family-specific servo or structural dynamic model. It is still estimating transfer effort from compressed corridor terms.

That means the model is directionally useful, especially now that geometry and envelope scores both matter, but it is not close to a true constrained motion planner. Once families become closer on feasibility, those remaining travel approximations can still reorder candidates materially.

Confidence: `3 / 5`

Why: this is now a decent reduced model for relative benchmarking, but it is still a heuristic travel proxy. The largest missing realism term is optimized start/end corridor selection over actual reachable volumes. Improving that term is likely to affect ranking highly because the top families are now much closer than before on the search side.

## 6. Middle-loop coordination model

The coordination model in `theta_core/coordination_sim.py` has improved substantially. Workers are laid out from family geometry, tasks are sampled spatially, assignment uses earliest predicted finish, blocking is modeled with overlap windows and family-specific interference gaps, and execution now includes arrival bursts, place congestion, retry delay, skip-after-failure behavior, and object-dependent timing effects. The saved metrics distinguish queue delay, blocking delay, interference events, burst arrival fraction, place congestion delay, retry rate, and skipped-task fraction.

This is no longer an identical parallel-worker queue. However, it is still a heuristic scheduler. There is no global optimization across tasks, no explicit reservation graph, no deadlock or recirculation logic, no true workspace occupancy map, and no path-coupled conflict model. The current winner still shows extremely large average waiting times, which means the simulator is spending most of its time ranking queue buildup inside an infeasible regime rather than resolving a realistically loaded schedule near target.

The model is therefore more informative than before, but still not strong enough to say the ranking is an engineering-grade coordination result. It now tells you more honestly how and where congestion arises; it does not yet prove that the congestion numbers are physically calibrated.

Confidence: `3 / 5`

Why: the coordination layer now has meaningful realism and useful diagnostics, and the earlier conflict saturation problem is materially reduced. The largest missing realism term is occupancy-aware multi-agent scheduling rather than event-based blocking heuristics. Improving that term is likely to affect ranking highly because queueing and interference still dominate the measured operating point.

## 7. Cost model

CapEx in `theta_core/scoring.py` now includes component costs, structure, integration, total end-effector count, control-cabinet scaling, installation terms, utility routing, maintenance multipliers, service-access penalties, and family-specific structure/install adders. This is inspectable and materially more symmetric than the original cost proxy.

What is still missing is BOM depth. There is no stiffness-based frame scaling, no actuator sizing from load cycle, no cable-chain or energy-delivery detail, no tooling/EOAT differentiation beyond simple gripper count, no commissioning duration model, and no explicit spares or maintainability model beyond coarse multipliers. The current mispricing risk is therefore not hidden bugs so much as compressed second-order effects.

Families most likely to still be mispriced are the ones whose true cost depends heavily on structural stiffness, wiring complexity, and maintenance access in ways not captured by the current simple terms. Gantry and cartesian likely still benefit from simplification here in different ways; rod likely still compresses linkage-specific mechanical detail into too few proxy terms.

Confidence: `3 / 5`

Why: the cost model is now directionally useful and less misleading, but it is still a proxy stack rather than a real costing model. The largest missing realism term is load- and stiffness-driven structural plus integration scaling. Improving that term is likely to affect ranking moderately to highly because the best-family margins are now smaller than they were before Sprint 7.

## 8. Scoring model

The active primary objective is a weighted ranking tradeoff:
- reward throughput
- penalize throughput deficit from the `8 fruit/s` target
- penalize CapEx
- penalize complexity
- penalize conflict
- penalize waiting time
- penalize utilisation imbalance

There is also an optional backup utility score, but the benchmark result is driven by the ranking-tradeoff objective. Sensitivity analysis now reranks saved results under throughput-target changes, cost perturbations, and weight perturbations, and the report explicitly labels whether the run is in a near-target or infeasible regime.

That is a strong legibility improvement. The remaining weakness is calibration, not missing mechanics. The current run is still explicitly labeled `infeasible_regime_ranking`, and even the winner attains only `0.158333` of target. So the score is still dominated by relative failure rather than ranking architectures in a realistically contested throughput band. Sensitivity does show that mild perturbations do not change the winner, but it does not change the fact that the benchmark is still far from its stated operating target.

Confidence: `3 / 5`

Why: the scoring model is now transparent and honest about regime classification, but the active target is still far above demonstrated performance. The largest missing realism term is target/regime calibration to a band where multiple families can meaningfully contest the objective. Improving that term is highly likely to affect ranking because it changes whether the benchmark is comparing winners or comparing failure modes.

## 9. Search process

The search process is reproducible, family-balanced in generated count, and stratified across parameter ranges rather than purely uniform random. Seeds provide repeated draws of the same search/evaluation process and are now useful for reproducibility rather than hiding obvious search starvation.

The practical effective coverage is much better than before, especially for cartesian. In the current run, evaluated candidates are `1563` cartesian, `1836` gantry, and `929` rod. That is still uneven, but it is no longer the earlier situation where one family was effectively being filtered out before the benchmark could compare it honestly.

The main interpretation point is that search itself is no longer the dominant weakness. The remaining asymmetry is mostly downstream of family-specific feasibility and operating-regime effects, not simple random undercoverage.

Confidence: `4 / 5`

Why: the search process is now good enough that its main weakness is inherited from upstream modeling, not from search design itself. The largest missing realism term is not more search cleverness but better family-neutral feasibility calibration. Improving that upstream term is more likely to change ranking than changing the search algorithm again.

## 10. Result interpretation

The interpretation layer is now one of the stronger parts of the benchmark. The report distinguishes searched-best cartesian from the nominal `4`-cartesian baseline, preserves the nominal baseline as an actual scored design, reports sensitivity outcomes, reports regime classification, and calls the run `benchmark inconclusive` when the evidence does not justify a stronger claim.

What the current result actually proves is narrower than "gantry is the true best real machine." It shows that under the current evaluator, `gantry_multi_head` remains the winner across all `5` seeds and all implemented mild perturbations, while searched cartesian has moved materially closer after Sprint 7. The best searched cartesian now reaches `1.1667 fruit/s` versus gantry's `1.2667 fruit/s`, which means the benchmark is increasingly revealing an architecture contest inside a low-throughput regime rather than a simple one-family blowout.

What it does not prove is that gantry is the real-world winner, or that the nominal `4`-cartesian baseline is inherently dominated by family. The nominal baseline is now feasible, but it still performs poorly under the current proxy stack. The benchmark is therefore starting to reveal regime boundaries and family tradeoffs more honestly, but it is still not strong enough to treat the winner as a real engineering verdict.

Confidence: `4 / 5`

Why: the reporting is candid, aligned with the evidence, and no longer hides the nominal baseline or regime problem. The largest remaining missing realism term is upstream model calibration rather than better interpretation prose. Improving that term is likely to change ranking less directly than fixing reachability, coordination, and target regime.

## 11. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Reachability / feasibility screen | Family-aware axis, footprint, packaging, and second-stage envelope heuristics | 3 | Feasible density still differs by family, especially for rod | High | 5 |
| Middle-loop coordination model | Earliest-finish assignment, blocking heuristics, burst/congestion/retry realism, saved diagnostics | 3 | Queueing and interference are still heuristic and may overstate or mis-shape congestion | High | 5 |
| Inner-loop trajectory model | Family-aware reduced travel with envelope calibration and handling-sensitive penalties | 3 | Travel is still heuristic rather than optimized over actual reachable motion | High | 4 |
| Scoring model | Transparent ranking tradeoff with regime classification and sensitivity reranking | 3 | Target remains far above observed performance, so subtarget ranking still dominates | High | 5 |
| Cost model | Component, structure, controls, installation, routing, maintenance, and access proxies | 3 | Hidden structural and integration drivers remain compressed into simple terms | Moderate | 3 |
| Benchmark task model | Bounded stochastic fruit-flow model with handling variability, bursts, congestion, and retries | 3 | No explicit pose/grasp-state geometry or physical failure mechanics | Moderate | 3 |
| Architecture grammar | Explicit bounded family language with live parameters and realistic nominal baseline | 4 | Effective density still depends on feasibility modeling | Moderate | 2 |
| Search process | Family-balanced stratified search with reproducible seeds | 4 | Residual effective coverage asymmetry is inherited from upstream filters | Moderate | 2 |
| Result interpretation | Explicit inconclusive verdict, nominal baseline truthfulness, and regime-aware reporting | 4 | Interpretation is mostly limited by upstream model quality now | Moderate | 2 |

## 12. Final verdict

- Overall benchmark confidence: `low`

Why: the benchmark is now much more honest and materially fairer than before. It no longer silently loses the nominal baseline, no longer effectively excludes cartesian from feasibility, and now exposes source/sink and coordination realism explicitly. But the benchmark is still not operating in a realistically contested throughput regime, and residual family-feasibility asymmetry plus heuristic congestion modeling are still strong enough to distort architecture ranking. It is therefore useful as a structured comparative design-study tool, but not yet strong enough to treat the current family ordering as a reliable real-world conclusion.

What to improve next:
- calibrate the benchmark into a realistically contested throughput regime, or explicitly split stress-regime ranking from near-target ranking
- continue family-neutral reachability and packaging calibration, especially for rod feasible density
- upgrade coordination toward occupancy-aware scheduling so queue and interference metrics are less heuristic and more physically interpretable
