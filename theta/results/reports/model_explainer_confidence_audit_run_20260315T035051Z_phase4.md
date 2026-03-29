# Theta Model-Explainer Confidence Audit

Audit date: `2026-03-15`
Authoritative benchmark run: `20260315T035051Z`
Scope: current code in `theta_core/*.py`, `evals/*.py`, benchmark configs, and the latest saved run artifacts.

## 1. Executive summary

Overall benchmark confidence is low. The code is now more legible than earlier versions and it does include useful separation between reachability, trajectory, coordination, cost, scoring, and sensitivity analysis, but the current benchmark is not yet strong evidence about true architecture superiority. The latest run is explicitly labeled `benchmark inconclusive`, and that label is justified by the implementation.

The biggest ranking-distortion risks are: the active search has been replaced by a tiny explicit genotype catalog rather than a broad family-balanced search; the rod family is eliminated entirely by the reachability screen for all enabled genotypes; and the main score is being evaluated at a throughput target of `8.0 fruit/s` while the winner only reaches about `2.13 fruit/s` and the top-10 mean attainment is about `0.228`. That means the benchmark is mostly ranking subtarget failure modes, not comparing architectures near the intended operating point.

Top 3 improvements that would most increase confidence:
- Re-expand the outer loop from 6 fixed genotypes to a genuinely balanced feasible search over each family, or make the proof point explicitly a fixed-catalog comparison instead of a search benchmark.
- Repair the rod family representation so it can produce feasible candidates in the current task envelope; right now the conclusion is dominated by one family being screened out.
- Replace the current heuristic trajectory and coordination proxies with task-conditioned occupancy-aware evaluation at a realistic comparative throughput regime, not an `8.0 fruit/s` regime where every candidate fails badly.

## 2. Benchmark task model

The task model assumes fruit-like spheres with diameter `70-100 mm` and mass `150-300 g`. The workspace is a rectangular pick region of `[1.2, 0.8, 0.3] m`, a place region of `[0.4, 0.8, 0.2] m`, a footprint limit of `[1.8, 1.2] m`, and a height limit of `1.8 m`. Tasks are generated stochastically in the coordination layer by sampling pick and place points uniformly inside those regions, plus sampled heights, object size, mass, settle time, and service-time jitter.

Operationally, the throughput target means "fruit per second completed within a `30 s` evaluation horizon." Arrivals are nominally deterministic at `8.0 fruit/s`, but then the coordination simulator adds arrival jitter, burst/recovery flow behavior, retry logic, skip-after-failure behavior, and place-lane congestion. So the code does include some stochastic flow realism, but it is still a coarse queueing model rather than a physically grounded production process.

Handling constraints exist as scalar modifiers, not contact mechanics. Bruising sensitivity reduces effective speed. Diameter and mass perturb speed and acceleration heuristically. Grasp failures are probabilistic and retries add a fraction of service time plus settle time. What is omitted relative to a richer model is substantial: no object orientation, no compliance, no suction/contact model, no occlusion, no sensor uncertainty, no deformability, no ripening variation, no bin-packing behavior, and no task correlation beyond burst arrivals.

Confidence: `3/5`. This is a useful directional task proxy because it does at least model stochastic arrivals, congestion, and retries instead of only deterministic cycle time. The largest missing realism term is object-handling physics and task-conditioned failure mechanics. Improving that term could change rankings materially if one family depends on gentler handling or more delicate grasp envelopes.

## 3. Architecture grammar

There are still three legacy machine families in the architecture language: `cartesian_multi_arm`, `rod_link_grabber_array`, and `gantry_multi_head`. Each family is defined by parameter ranges, chain templates, reach models, footprint models, and complexity models in `families.yaml`. In that older representation, the design space is broad and reasonably inspectable.

However, the current benchmark run does not actually search that broad grammar. `benchmark_runner.py` now loads explicit machine genotypes from `task_model.yaml` and `benchmark/genotypes/*.yaml`, then `search.py` evaluates those explicit candidates directly. In practice the active design space for the latest run is a fixed catalog of 6 named machines: 2 Cartesian entries including the nominal baseline, 2 rod entries, and 2 gantry entries. That is not the same thing as the proof-point claim of a large family-balanced search.

The grammar is therefore only partially balanced. The legacy family language is roughly symmetric at a coarse level, but the active genotype catalog is not neutral in practical search terms. Cartesian has one searched non-baseline variant per seed, gantry has two, rod has two but both are infeasible under the current screen. That makes one family easier to "win" simply by surviving the screen and having more viable catalog coverage.

Confidence: `2/5`. The largest missing realism term is a genuinely balanced outer-loop architecture search over feasible designs, rather than a small hand-authored catalog. Improving that would very likely change the ranking materially because the current result is mostly a comparison among the few surviving catalog entries.

## 4. Reachability / feasibility screen

Candidates are rejected in `reachability.py` by a two-stage geometric screen. First, the code computes axis reach directly from parameter formulas and rejects on insufficient `x`, `y`, or `z` reach, oversized footprint, or family-specific packaging rules. Second, borderline cases go through `workspace_envelope_assessment`, which computes a family-specific envelope score and may reject on heuristic shortfall conditions.

The geometric simplifications are strong. Reach is axis-aligned parameter arithmetic. Footprint is a family-specific proxy from a few parameters. Packaging rules are family-specific heuristics such as Cartesian lane interference, rod lateral sweep, or gantry head spacing checks. This is much richer than a single scalar reach number, but it is still not explicit kinematics or swept-geometry collision reasoning.

Feasibility density differs sharply by family in the latest run. Both Cartesian and gantry are `10/10` feasible across the five seeds, while rod is `0/10` feasible, all rejected for `insufficient_y_reach`. That is a major signal: the reachability screen is not just filtering edge cases, it is deleting an entire family from competition under the current genotype set. That can absolutely bias search outcomes.

Confidence: `2/5`. The screen is useful as a fast reject layer, but it is too heuristic and too family-sensitive to support strong architecture claims on its own. The largest missing realism term is explicit kinematic workspace and packaging evaluation using actual actuator geometry rather than family-specific scalar rules. Improving that is very likely to change ranking materially because the rod family currently disappears before deeper evaluation.

## 5. Inner-loop trajectory model

The trajectory model in `trajectory_estimator.py` is more sophisticated than a simple distance-over-speed estimate, but it is still a proxy model. For direct-corridor-only runs like the current one, it builds a single representative transfer task from mean task regions rather than optimizing each sampled task individually. It then estimates a family-shaped path length, acceleration scale, settle time, and energy proxy. On top of that, it runs a kinodynamic warp loop with traction checks, centripetal checks, internal reaction checks, manipulability penalties, and spatiotemporal buffer inflation.

What the code literally does is choose among a small set of warp scales and score a trajectory with three terms: control effort, collision potential, and strain penalty. Start and end are treated as representative sampled points for the direct corridor estimate, not as optimized regions in a full constrained planner. Family-specific dynamics are handled through hand-built formulas and morphology-derived limits, not through family-specific dynamic simulation or inverse dynamics.

Compared with a true constrained trajectory optimizer, the gaps are large. The current model does not solve obstacle-aware path planning over the actual sampled task stream. In this run it uses only the `direct_corridor` archetype, so the richer motion-archetype machinery is present but disabled by config. There are also no warp events in the current winning runs, so the morphological fallback machinery is effectively dormant.

Confidence: `2/5`. This is a useful directional proxy and better than the earlier pure heuristic time model, but it still does not behave like an engineering-grade trajectory optimizer. The largest missing realism term is task-conditioned, geometry-aware, constrained trajectory optimization across the actual sampled motion intents. Improving that could change ranking materially, especially if one family benefits from clearance detours or pays a bigger penalty for non-direct motion.

## 6. Middle-loop coordination model

Tasks are assigned to workers built from family parameters in `coordination_sim.py`. Cartesian workers are laid out by arm spacing and grippers, rod workers by pivot spacing and rod reach, and gantry workers by head count and head spacing. The simulator samples arrivals, assigns the next task to the worker with the best predicted finish or reservation objective, then adds queueing, reservation delay, place congestion, retry delay, and skipped tasks.

Sequencing is handled by worker availability plus a reservation-table heuristic. Conflicts, waiting, and utilization are estimated through pick-zone, place-zone, shared-zone, and corridor overlaps. Collision handling is not explicit rigid-body simulation. It is heuristic conflict detection based on 2D/3D segment distance, polyline gap, time overlap, zone overlap, and family-specific corridor gap formulas. When conflicts occur, the code can negotiate delays and some warp-based path adjustments, but in the current run the motion setting is direct-corridor-only and the reported warp event count is zero.

Relative to an ideal multi-agent scheduling model, this is still a coarse approximation. It does include stochastic arrivals, reservation logic, and some notion of reciprocal adjustment, which is useful. But it does not model full time-resolved occupancy of real swept bodies under all task realizations, deadlock structure, controller policies, or actual multi-agent execution uncertainty.

Confidence: `2/5`. The largest missing realism term is explicit spatiotemporal occupancy scheduling over sampled tasks with real geometry and actuator state, not family-tuned distance heuristics. Improving that could change ranking materially because waiting time, queueing, and conflict penalties are large contributors to the score in the current run.

## 7. Cost model

CapEx is estimated in `scoring.py` from component counts plus a few family-specific adders. Included terms are linear axes, rotary joints, grippers, controller channels, frame cost, integration cost, control cabinet cost, installation cost, utility routing cost, maintenance multipliers, service-access multipliers, and some family-specific structure and calibration terms. That is meaningfully richer than a bare axis-count model.

Operational complexity is represented separately, not inside CapEx. It is computed from mover count, chain length, end-effectors, and a coordination term multiplied by `mover_utilisation + waiting_time_s`. That means waiting time directly inflates complexity, which is more like an operational burden proxy than intrinsic mechanical complexity.

What is omitted is still substantial: no actuator sizing from loads, no stiffness-driven frame cost, no BOM decomposition, no cable chain complexity, no vacuum plumbing, no sensor and controls architecture, no safety perimeter design, no commissioning learning curve, no spare-parts burden, and no family-specific hidden maintenance failure modes beyond simple multipliers. The families most likely to be mispriced are rod and gantry, because those usually have hidden structure, calibration, and maintenance peculiarities that are hard to capture with a few multipliers.

Confidence: `3/5`. The cost model is crude, but it is at least explicit, inspectable, and sensitivity-tested. The largest missing realism term is family-specific BOM and integration labor scaling from actual architecture geometry and loads. Improving that could change ranking materially, especially when comparing gantry against rod concepts with different structural overhead.

## 8. Scoring model

The primary objective is `ranking_tradeoff`, not the new architecture Pareto score. The live score is a weighted sum of throughput reward, throughput deficit penalty, CapEx penalty, complexity penalty, conflict penalty, waiting penalty, and utilization-balance penalty. A utility score is also computed, but it is not the ranking driver in this run. The new Phase 4 architecture Pareto score is reported as a diagnostic only.

The throughput target plays an outsized role because the deficit penalty is large. At the configured target of `8.0 fruit/s`, every architecture in the latest run is deeply subtarget. The winner only attains about `26.7%` of target in its best seed, and the top-10 mean attainment is about `22.8%`. That means the score is mostly comparing how architectures fail under a regime the current candidate set cannot reach.

Complexity and conflict penalties matter, but the throughput deficit dominates the score scale. Sensitivity analysis is implemented well enough to be informative, and the winner does not change across the mild scoring and cost perturbations that were tested. But because the candidate set is tiny and one family is screened out, that stability should not be read as strong evidence of true architecture robustness.

Confidence: `2/5`. The largest missing realism term is calibration of the primary comparative target to a feasible contested regime, or else a scoring rule that is less dominated by universal shortfall. Improving that is likely to change interpretation materially because the current benchmark is ranking subtarget regimes rather than realistic contenders near the target.

## 9. Search process

What the code literally does now is not a broad search. `benchmark_runner.py` instantiates explicit genotype candidates from `benchmark/genotypes` for every seed, and `search.py` evaluates exactly those candidates. The old family-balanced random generation path still exists in the codebase, but the current runner bypasses it. `search.total_candidates: 3000` in `proof_point.yaml` is therefore not the active search behavior for the current benchmark path.

Search is only balanced in a superficial sense. Across the five seeds, total generated coverage is even by family because the same tiny catalog is replayed each time, but practical searched coverage is not. The report shows `5` searched Cartesian entries, `10` searched rod entries, and `10` searched gantry entries, with Cartesian also carrying the nominal baseline separately. One family, rod, has a denser rejected region than a feasible region: all rod candidates are screened out before trajectory and coordination.

Random seeds matter mainly for stochastic task flow and run-to-run queueing variation, not for architecture generation in the current explicit-catalog setup. That means reproducibility is partly easier than in a true search benchmark, because the architecture set is fixed and only execution randomness changes.

Confidence: `1/5`. The largest missing realism term is an actual outer-loop search over a balanced feasible design space rather than replaying a tiny hand-authored catalog. Improving that is almost certain to change ranking materially because the current result is not evidence that the search process explored the design space fairly.

## 10. Result interpretation

The current benchmark result proves something narrow: within the currently enabled explicit genotype catalog, with the current reachability screen and scoring target, the `gantry_tall_clearance` genotype consistently beats the surviving Cartesian candidates and the rod candidates never reach deeper evaluation. It also proves that this conclusion is reproducible across the sampled stochastic seeds and stable under the implemented mild sensitivity perturbations.

It does not prove that gantry is the best architecture family for the underlying machine-design problem. It does not prove that rod concepts are worse in reality, because the current rod implementations are filtered out at the reachability stage. It does not prove that the naive 4-Cartesian baseline is globally dominated, only that this nominal baseline and one nearby Cartesian variant lose badly under the present proxy stack and target regime.

The winner is best interpreted as a conditional catalog winner inside an inconclusive benchmark. The saved verdict is `benchmark inconclusive`, and that is the right conclusion. The benchmark is starting to reveal regime boundaries rather than a single trustworthy universal winner: the "observed contested regime" target of about `1.78325 fruit/s` is much closer to what the current architectures can actually do, and the same gantry still wins there, but the whole comparison remains limited by the tiny catalog and the screened-out rod family.

Confidence: `2/5`. The largest missing realism term is fair competitive coverage of all families in a realistic comparative regime. Improving that is very likely to change the interpretation materially, even if the current gantry winner eventually survives.

## 11. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Benchmark task model | Rectangular workspace, sampled task points, stochastic arrivals/retries/congestion, scalar handling modifiers | 3 | Handling physics reduced to simple scalars | Medium | 3 |
| Architecture grammar | Legacy family grammar exists, but active benchmark uses 6 fixed genotypes | 2 | Catalog asymmetry replaces broad search | High | 5 |
| Reachability / feasibility | Axis reach plus family heuristics and envelope score | 2 | Whole families can be screened out by proxy rules | High | 5 |
| Inner-loop trajectory | Family-shaped path estimate plus warp/traction proxy loop on representative task | 2 | Direct-corridor proxy misses true pathing differences | High | 4 |
| Middle-loop coordination | Worker assignment, reservation delays, heuristic zone/corridor conflicts | 2 | Conflict/waiting penalties driven by family-tuned heuristics | High | 4 |
| Cost model | Component-count CapEx with structure/integration multipliers | 3 | Hidden family-specific costs omitted | Medium | 3 |
| Scoring model | Throughput-deficit-heavy ranking tradeoff with sensitivity sweeps | 2 | Severe subtarget regime dominates score | High | 5 |
| Search process | Fixed genotype replay per seed, not active broad search | 1 | Apparent robustness from tiny architecture set | Very high | 5 |
| Result interpretation | Correctly labeled inconclusive, but easy to overread as family proof | 2 | Catalog winner mistaken for design-space winner | High | 4 |

## 12. Final verdict

Overall benchmark confidence: `low`

Why: the benchmark is legible and reasonably well-instrumented, but the current result sits on three major weaknesses at once: the active search is a tiny fixed catalog rather than a balanced exploration, the rod family is eliminated by the feasibility screen, and the main score is being evaluated in a regime where every candidate is far below the target. That makes the latest gantry win real inside the implemented benchmark, but not strong evidence about the broader architecture question.

What to improve next:
- Restore a genuinely balanced outer-loop search, or explicitly reframe the benchmark as a fixed-catalog comparison.
- Make rod candidates feasible in the represented task envelope, then re-run the benchmark before drawing any family-level conclusions.
- Evaluate at a comparative target near the empirically contested regime and upgrade trajectory/coordination from heuristic proxies toward explicit occupancy-aware task-conditioned simulation.
