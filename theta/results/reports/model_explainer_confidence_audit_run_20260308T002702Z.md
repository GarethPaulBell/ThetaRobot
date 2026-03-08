# Model Explainer / Confidence Auditor Report

- Audit date: `2026-03-08`
- Authoritative run: `20260308T002702Z`
- Grounding artifacts:
  - `theta/results/runs/run_20260308T002702Z/report.md`
  - `theta/results/runs/run_20260308T002702Z/summary.json`
  - `theta/results/runs/run_20260308T002702Z/seed_*/run.json`
  - `theta/benchmark/*.yaml`
  - `theta/theta_core/*.py`
  - `theta/evals/benchmark_runner.py`

## 1. Executive summary

Overall benchmark confidence is low.

The codebase is clean and inspectable, and the latest run is reproducible inside the current benchmark implementation: `gantry_multi_head` wins all 5 seeds, with a reported mean score margin of about `45.4k` versus the best cartesian-family result. But the current ranking is driven by a very narrow proxy stack. The active primary score ignores complexity and conflicts, the trajectory model collapses to a fixed path-length estimate plus mover-count overhead, the coordination model collapses to a deterministic parallel-server queue, and several task and family parameters do not affect the ranking at all after the reachability screen.

The biggest ranking-distortion risks are:
- the active score is effectively throughput-deficit plus CapEx, not a balanced architecture score
- the inner and middle loops mostly reward effective worker count rather than realistic geometry or coordination
- the reported "baseline comparison" is not actually the nominal 4-arm baseline from `proof_point.yaml`; it is the best searched cartesian candidate, which is usually a 3-arm design

Top 3 improvements that would most increase confidence are:
- make the primary ranking actually reflect the intended tradeoff by integrating complexity and coordination penalties, or by replacing the hard deficit rule with a validated utility/objective formulation
- upgrade the coordination and trajectory models so family geometry, spacing, blocking, and region-to-region motion affect throughput and conflicts materially
- repair the cost model and baseline comparison logic so the 4-cartesian proof point is evaluated honestly and multi-gripper architectures are not mis-costed

## 2. Benchmark task model

The task model defines fruit-like spherical objects with diameter and mass ranges, a pick region of `1.2 x 0.8 x 0.3 m`, a place region of `0.4 x 0.8 x 0.2 m`, a footprint limit of `1.8 x 1.2 m`, a height limit of `1.8 m`, a throughput target of `8 fruit/s`, and a `30 s` evaluation horizon. Arrivals are deterministic at exactly `8 fruit/s`.

Operationally, throughput means completed pick-transport-place cycles per second over the `30 s` horizon. In the current implementation, arrivals happen at fixed times `i / rate`, so there is no burstiness, stochastic travel variability, or object-level disorder.

What is omitted relative to a richer physical task model is substantial. The object diameter, mass, bruising sensitivity, and task type are declared in `task_model.yaml` but are not used in the actual inner or middle loop implementations. The height limit is validated as present but is not enforced in the evaluator. There is no object pose distribution, no grasp failure risk, no transfer orientation, no compliance/bruise penalty, and no source or destination congestion model beyond queue waiting.

Confidence: `2 / 5`

Why: the task is bounded and readable, but many supposedly important physical descriptors are not connected to the evaluator. The largest missing realism term is object- and handling-dependent execution variability. Improving that term is likely to affect ranking moderately because it can change which architectures keep throughput under less idealized conditions.

## 3. Architecture grammar

The benchmark searches three families:
- `cartesian_multi_arm`
- `rod_link_grabber_array`
- `gantry_multi_head`

Each family has bounded mover-count ranges, bounded parameter ranges, and one or two chain templates. This is good from a search-control perspective: the design space is explicit, finite, and easy to inspect.

The grammar is not fully symmetric in practical expressiveness. `gantry_multi_head` is allowed `1-2` movers with up to `8` heads on a mover. `cartesian_multi_arm` uses `2-5` movers with up to `3` grippers per arm. `rod_link_grabber_array` uses `2-6` movers with up to `4` grippers per rod. Those are not automatically unfair, but once the coordination model reduces to worker count, the family that can cheaply realize high parallel head count is strongly advantaged.

There are also dead parameters in the current implementation. `stroke_angle_deg` and `head_spacing_m` appear in `benchmark/families.yaml` but are not referenced anywhere in the evaluator. That means the search space looks richer than the model is. Other parameters, such as spacing and overhang terms, mostly matter only through reach/footprint or simple cost penalties, not through collision or scheduling behavior.

Confidence: `3 / 5`

Why: the grammar is bounded and explicit, which is useful, but some parameters are inactive and the effective expressiveness differs by family once passed into the simplified evaluator. The largest missing realism term is geometry-aware family execution semantics. Improving that term is likely to affect ranking moderately to highly because it would stop worker-count equivalence from dominating.

## 4. Reachability / feasibility screen

Candidates are rejected before deeper evaluation by a simple axis-reach precheck in `theta_core/reachability.py`. The evaluator computes required reach as the max of pick and place region extents on each axis, computes family reach from simple parameter models, and rejects if `reach_x`, `reach_y`, or `reach_z` are below those required extents. It also rejects when computed `reach_x` or `reach_y` exceed `1.25 x` the footprint limit.

This is a very coarse screen. It does not model actual reachable volumes, workspace holes, rod stroke geometry, head spacing, arm interference, or access constraints across pick and place regions. Start and end regions are effectively collapsed to required bounding extents.

Effective feasible density differs by family in the authoritative run:
- `rod_link_grabber_array`: mean feasible fraction about `0.648`
- `cartesian_multi_arm`: mean feasible fraction about `0.600`
- `gantry_multi_head`: mean feasible fraction about `0.589`

So search is family-balanced in generated count, but not in accepted count. That does not invalidate the result, but it does mean the screen can bias effective search coverage.

Confidence: `2 / 5`

Why: the screen is fast and consistent, but it is a weak proxy for real feasibility and it treats family geometry asymmetrically through very simple formulas. The largest missing realism term is explicit family-specific workspace feasibility. Improving that term is likely to change ranking materially because it changes which candidates even enter the deeper evaluation.

## 5. Inner-loop trajectory model

The inner loop in `theta_core/trajectory_estimator.py` does not perform trajectory optimization. It computes a single path length from task-region extents:

- `transport_dx = |pick_x - place_x| + 0.5 * (pick_y + place_y)`
- `transport_dz = |pick_z - place_z|`
- `path_length = transport_dx + transport_dz`

It then applies a trapezoidal/triangular velocity profile using the global task-level `vmax` and `amax`, adds fixed settle times (`0.08 s` pick and `0.08 s` place), and adds a `0.02 s` overhead per mover. There are no obstacles, no joint limits, no jerk terms, no family-specific dynamics, no optimization over start/end regions, and no dependence on most family parameters after the reachability pass.

In practice this collapses heavily:
- all 1-mover gantries share trajectory time `0.996667 s`
- all 3-mover rod and cartesian candidates share `1.036667 s`
- all 4-mover rod and cartesian candidates share `1.056667 s`

So the benchmark is not learning whether one geometry moves better than another. It is mostly learning whether a candidate passed reachability and how many movers it has.

Confidence: `1 / 5`

Why: this is too crude to trust for architecture conclusions. The largest missing realism term is family-specific constrained region-to-region motion. Improving that term is highly likely to affect ranking because the current winner benefits from the fact that geometry-dependent travel difficulty is almost absent.

## 6. Middle-loop coordination model

The coordination model in `theta_core/coordination_sim.py` is a deterministic event simulation, but it is essentially an identical-parallel-worker queue. The seed is accepted and then ignored. Effective worker count is:

- `mover_count x grippers_per_arm`
- or `mover_count x grippers_per_rod`
- or `mover_count x head_count`

Each arrival is assigned to the earliest available worker. If the service completes within the horizon, it counts as completed throughput. Waiting time is average queue delay. "Conflict penalty" is just the fraction of arrivals that had to wait.

What this means operationally:
- no explicit collision checks
- no workspace occupancy
- no blocking between neighbors
- no deadlock or sequencing complexity
- no head spacing or arm spacing interactions
- no family-specific coordination semantics

Once a design has enough effective workers, both waiting and conflict penalty collapse to zero. For the current top candidates, that is exactly what happens.

Confidence: `1 / 5`

Why: this is too weak to support strong architecture ranking claims. The largest missing realism term is geometry-aware multi-agent scheduling and blocking. Improving that term is highly likely to change ranking because the current benchmark mostly rewards parallel worker count, not coordinated motion realism.

## 7. Cost model

CapEx in `theta_core/scoring.py` is estimated from:
- linear axes
- rotary joints
- grippers
- controller channels
- a small per-joint adder (`100`)
- optional footprint penalty

This is a readable first-order proxy, but it omits frame/stiffness scaling, structural mass, controls complexity beyond mover count, integration labor, commissioning, maintenance, service access, cabling, safety systems, and family-specific hidden costs.

There is also an important accounting weakness: gripper count is read from `grippers_per_arm`, `grippers_per_rod`, or `head_count`, but it is not multiplied by `mover_count`. So a `3`-arm cartesian with `3` grippers per arm pays for `3` grippers, not `9`. The same undercounting affects rod designs with multiple rods. That makes the cost proxy directionally useful in some cases but not engineering-grade, and it does so asymmetrically across families with more movers.

The winning gantry is still cheap even under this bias, but the broader ranking among rod and cartesian variants is likely distorted.

Confidence: `2 / 5`

Why: the model is useful as a first pass, but the missing cost terms and gripper-count underpricing create meaningful distortion risk. The largest missing realism term is family-aware BOM-style costing with correct end-effector multiplicity. Improving that term is likely to affect ranking materially.

## 8. Scoring model

This is the single biggest ranking-legibility issue.

The benchmark is configured with `scoring_mode: constrained_cost_minimisation`. In this mode, the primary score is:

- `score = -capex - 1,000,000 x max(0, throughput_target - throughput)`

Complexity, conflicts, utilisation balance, and footprint margin are reported as metrics, and a utility score is also computed, but they do not affect the actual primary ranking in the active mode.

This matters a lot. No top candidate reaches the `8.0 fruit/s` target. The best candidates reach `7.766667`, while the best rod and cartesian results reach `7.733333`. That `0.033334` throughput gap is worth roughly `33,334` score points because of the hard deficit penalty. After that, CapEx decides the ordering. Complexity and conflict values are irrelevant to the ranking unless the benchmark is switched to utility mode.

So the benchmark is not currently ranking "throughput vs CapEx vs complexity vs conflicts." It is ranking "throughput deficit vs CapEx."

Confidence: `1 / 5`

Why: this is too crude to trust for architecture conclusions under the stated benchmark narrative. The largest missing realism term is a validated primary objective aligned with the intended proof point. Improving that term is highly likely to change ranking, because it would immediately change what the benchmark rewards.

## 9. Search process

The search process is bounded, reproducible, and easy to inspect. `benchmark_runner.py` loads fixed configs, `search.py` samples parameters uniformly at random per family, and each seed generates a family-balanced budget. With `3000` total candidates and `3` families, that becomes roughly `1000` search candidates per family per seed, plus one nominal baseline candidate.

That is the good news.

The main limitations are:
- the search is uniform random, not adaptive
- effective coverage differs after reachability filtering
- dead parameters consume search entropy without affecting downstream ranking
- reported baseline comparison uses the best candidate from the baseline family, not necessarily the nominal baseline candidate from `proof_point.yaml`

Reproducibility is strong within this simplified benchmark. `gantry_multi_head` wins all 5 seeds, and top-score standard deviation is only about `9.3`. That means the implementation is stable. It does not mean the implementation is realistic.

Confidence: `3 / 5`

Why: the search is reproducible and family-balanced in generated count, but the effective search space is distorted by feasibility density and inactive parameters. The largest missing realism term is a search procedure that better respects effective feasible coverage and benchmark intent. Improving that term is likely to affect ranking moderately.

## 10. Result interpretation

What the current benchmark result actually proves is narrow but real:

Under the current proxy stack, a `gantry_multi_head` design with `1` mover and `8` heads is the cheapest reproducible way found to get very close to the `8 fruit/s` target. In the authoritative run, the global winner and all top 15 entries are gantries with `7.766667` throughput, `0` reported conflicts, and CapEx around `7022-7046`.

What it does not prove:
- that gantry is the truly best physical architecture for the real task
- that the winner survives mild cost perturbations
- that the winner survives a richer coordination model
- that the winner beats the nominal 4-cartesian baseline on a like-for-like proof-point comparison

The last point is important. `proof_point.yaml` defines the baseline as a nominal `4`-arm cartesian configuration. That nominal baseline is evaluated in each seed as `s##_baseline`, and it scores about `-691470.09375` with throughput `7.333333`. But the summary and report compare the winner against the best searched cartesian-family candidate instead, which is typically a `3`-arm search candidate with score around `-285770`. That is a useful family comparison, but it is not the same as the stated proof-point baseline.

Sensitivity evidence is also missing. `proof_point.yaml` requires sensitivity checks, but `evals/sensitivity_runner.py` is currently only a stub that returns a note to implement perturbation sweeps. So the current result should not be called robust.

My interpretation is:
- current benchmark winner status: conditional within the present proxy benchmark
- real-world architecture confidence: not yet established
- regime boundary hint: the benchmark is currently discovering that "high parallel effective worker count plus low proxy CapEx" wins under the simplified objective

Confidence: `2 / 5`

Why: the run is reproducible, but the interpretation layer overstates what has been tested. The largest missing realism term is honest proof-point alignment between nominal baseline, primary score, and sensitivity evidence. Improving that term is highly likely to change how the result should be read.

## 11. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Scoring model | Hard throughput-deficit penalty plus CapEx; complexity/conflicts only in secondary utility | 1 | Benchmark narrative says multi-factor ranking, but actual ranking ignores complexity and conflicts | High | 5 |
| Middle-loop coordination model | Deterministic parallel-worker queue using effective worker count | 1 | Family geometry and blocking are almost absent, so parallel head count dominates | High | 5 |
| Inner-loop trajectory model | Fixed path-length proxy with trapezoidal profile and mover-count overhead | 1 | Motion realism is nearly family-blind after reachability | High | 5 |
| Cost model | First-order component counting with footprint penalty | 2 | Missing family-specific costs and undercounted multi-gripper cost | High | 4 |
| Result interpretation | Reproducibility summary plus best-family comparison | 2 | Best searched cartesian is treated as the proof-point baseline; no implemented sensitivity evidence | High | 4 |
| Reachability / feasibility screen | Axis reach plus simple footprint bound | 2 | Feasibility density differs by family and ignores actual reachable geometry | High | 4 |
| Benchmark task model | Deterministic-rate fruit handling with region extents | 2 | Declared object/handling realism is mostly disconnected from evaluation | Moderate | 3 |
| Architecture grammar | Explicit bounded family language with some dead parameters | 3 | Search space looks richer than executed model; expressiveness is uneven in practice | Moderate | 3 |
| Search process | Family-balanced uniform random sampling across seeds | 3 | Effective coverage differs after filtering and inactive parameters waste budget | Moderate | 3 |

## 12. Final verdict

- Overall benchmark confidence: `low`

Why: the benchmark is reproducible and inspectable, which is valuable, but the present implementation is still too proxy-heavy to support strong architecture claims. The winner is probably real inside the current scoring and queueing abstraction, but that abstraction is not yet rich enough to say the architecture ranking itself is trustworthy. Right now the benchmark mostly tells you that under a hard throughput threshold and simple cost proxy, the cheapest way to realize enough parallel workers wins.

What to improve next:
- align the primary ranking with the intended proof point by deciding whether complexity/conflicts belong in the primary objective and then implementing that directly
- replace the worker-count queue with a geometry-aware coordination model and upgrade the trajectory estimator so family parameters matter beyond reachability
- repair cost and reporting integrity by costing end-effectors correctly, separating nominal-baseline comparison from best-family comparison, and implementing actual sensitivity sweeps
