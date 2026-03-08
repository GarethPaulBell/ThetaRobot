# Model Explainer / Confidence Auditor Report

- Audit date: `2026-03-08`
- Authoritative run: `20260308T020950Z`
- Grounding artifacts:
  - `theta/results/runs/run_20260308T020950Z/report.md`
  - `theta/results/runs/run_20260308T020950Z/summary.json`
  - `theta/results/runs/run_20260308T020950Z/seed_*/run.json`
  - `theta/benchmark/*.yaml`
  - `theta/theta_core/*.py`
  - `theta/evals/*.py`

## 1. Executive summary

Overall benchmark confidence is still low, but it is materially better than the earlier pre-Sprint-1 benchmark.

The implementation is now much more honest and much less degenerate. The active score is a real tradeoff score, trajectory time is family-aware, coordination includes spatial blocking heuristics and handling variability, cost includes family overheads and correct total end-effector counting, sensitivity sweeps are implemented, and the report now preserves the nominal baseline even when it is infeasible. The current authoritative result is also framed honestly: `gantry_multi_head` still wins all 5 seeds and all implemented mild perturbations, but the benchmark labels itself `benchmark inconclusive` because feasible coverage differs sharply by family and the nominal `4`-cartesian baseline is infeasible under the current geometric screen.

The biggest remaining ranking-distortion risks are:
- the feasibility screen is still coarse enough that family acceptance rates differ by an order of magnitude
- the coordination model is still heuristic and its conflict metric saturates to `1.0` for the current top rows, which means it is not separating strong candidates cleanly
- the scoring regime is still dominated by a throughput target of `8 fruit/s` even though the current best designs only achieve about `1.4 fruit/s`, so the benchmark is mostly ranking relative failure inside an infeasible regime

Top 3 improvements that would most increase confidence are:
- calibrate the reachability / feasibility screen so family acceptance asymmetry reflects real geometry rather than proxy prefiltering
- repair and calibrate the coordination conflict metric so blocking severity is measured, not just the presence of delay
- validate the throughput target and scoring weights for an infeasible regime, or explicitly classify the run as a regime-boundary study rather than a near-target ranking

## 2. Benchmark task model

The task model assumes fruit-like spheres with diameter range `70-100 mm`, mass range `150-300 g`, bounded pick and place regions, a footprint limit of `1.8 x 1.2 m`, a height limit of `1.8 m`, a throughput target of `8 fruit/s`, and a `30 s` evaluation horizon. Handling realism is now partially connected to evaluation through `handling_variability`: settle time range, arrival jitter fraction, service-time jitter fraction, diameter-dependent velocity sensitivity, mass-dependent acceleration sensitivity, and bruising-sensitive speed scaling.

Operationally, the evaluator now samples object size, object mass, settle time, and service jitter per task. Arrivals are still built around a nominal deterministic rate, but the inter-arrival spacing can now be jittered. The task model therefore has bounded stochastic timing variation rather than the earlier perfectly periodic flow.

What is still omitted relative to a richer physical task model is substantial. There is no object pose distribution, no grasp failure or slip model, no source-pool depletion, no place-side congestion, no compliance/contact dynamics, no transfer orientation constraints, and no explicit damage model beyond gentler speed scaling. The benchmark now reflects handling variability directionally, but it is still a timing model rather than a physics model.

Confidence: `3 / 5`

Why: the declared handling terms now affect execution, which is a real upgrade, but important realism is still missing. The largest missing realism term is source/sink disorder and failure handling. Improving that term is likely to affect ranking moderately because architectures with thin throughput margins may separate once retries and local congestion exist.

## 3. Architecture grammar

The benchmark still searches three explicit families:
- `cartesian_multi_arm`
- `rod_link_grabber_array`
- `gantry_multi_head`

The grammar remains a strength of the benchmark. Family definitions are bounded, readable, and version-controlled. Unlike the earlier implementation, the main named parameters are now actually live in the evaluator. `stroke_angle_deg`, `head_spacing_m`, spacing terms, and overhang terms now affect trajectory, coordination, reachability, packaging, or cost rather than sitting idle in the config.

The remaining issue is not dead parameters so much as practical family asymmetry. The families have different ways of expressing parallelism and footprint, and the reachability screen still makes those differences matter very early. So the grammar is no longer misleading in the sense of unused variables, but the effective design-space density is still uneven after the geometric prefilter.

Confidence: `3 / 5`

Why: the grammar is explicit and the parameters are now materially connected to the models, but family feasibility density is still highly uneven in practice. The largest missing realism term is a family-neutral feasibility interpretation of the same nominal task. Improving that term is likely to affect ranking moderately because it changes how much of each family's grammar is actually reachable in search.

## 4. Reachability / feasibility screen

The reachability screen in `theta_core/reachability.py` is now stronger than the original axis-threshold check. It computes family-specific axis reach, family-specific footprint estimates, rejects hard footprint overruns, and applies family-specific packaging checks from `theta_core/candidate_geometry.py`. Those checks include cartesian lane interference, rod lateral workspace and interference risk, gantry head packing, gantry head spacing, beam-overhang limits, and height-limit enforcement.

That is a meaningful realism improvement, but it is still a coarse prefilter rather than a geometric solver. Pick and place regions are still reduced to required extents, not explicit reachable volumes. There is no second-stage check for borderline candidates, no workspace-hole reasoning, no coverage map over source and destination volumes, and no direct test that the same architecture can serve both regions with acceptable clearance throughout the move.

The current run shows that this still matters a great deal. Feasible fractions are:
- `cartesian_multi_arm`: `0.01019`
- `rod_link_grabber_array`: `0.0888`
- `gantry_multi_head`: `0.3674`

The benchmark's own verdict is therefore `benchmark inconclusive` because effective feasible coverage differs materially across families. That is an honest conclusion, but it also means the prefilter is still one of the largest ranking bottlenecks.

Confidence: `2 / 5`

Why: the screen is now much more informative, but it is still too coarse for the weight it carries in the benchmark outcome. The largest missing realism term is an explicit family-aware workspace envelope check for borderline candidates. Improving that term is highly likely to change ranking because it changes which architectures are allowed to compete at all.

## 5. Inner-loop trajectory model

The trajectory estimator in `theta_core/trajectory_estimator.py` is no longer a mover-count proxy. It now builds family-specific motion terms from candidate geometry and chain choices. Cartesian designs use `travel_x_m`, `travel_y_m`, `travel_z_m`, `arm_spacing_m`, `frame_overhang_m`, and `grippers_per_arm`; rod designs use `carriage_travel_x_m`, `rod_length_m`, `pivot_spacing_m`, `z_clearance_m`, `stroke_angle_deg`, and `grippers_per_rod`; gantries use `gantry_span_x_m`, `gantry_span_y_m`, `z_lift_m`, `head_count`, `head_spacing_m`, and `beam_overhang_m`. It then applies a trapezoidal/triangular profile with global `vmax` and `amax`, plus family penalties, bruising-sensitive scaling, and average handling effects from object size, mass, and settle time.

This is now a useful directional proxy. Family geometry really can change travel time. However, the model is still a heuristic travel decomposition, not a trajectory optimizer. It does not optimize over start and end points within the task regions, it does not model obstacles or actuator coupling explicitly, and it still reasons in terms of reduced travel summaries rather than true constrained motion planning.

Confidence: `3 / 5`

Why: this has moved from "too crude to trust" into "directionally useful with large caveats." The largest missing realism term is envelope-derived or optimized start/end travel rather than single reduced path summaries. Improving that term is likely to affect ranking highly because geometry now matters enough that better travel calibration can still reorder families.

## 6. Middle-loop coordination model

The coordination model in `theta_core/coordination_sim.py` is also materially better than before. Workers are laid out with family-specific anchors, tasks are sampled spatially, arrivals can be jittered, service time depends on offsets from worker anchors, and blocking is resolved by checking overlapping time windows and family-specific interference gaps. Object diameter now increases required spatial gap, and sampled diameter, mass, settle time, bruising sensitivity, and service jitter all modulate execution time.

This is no longer an identical parallel-worker queue, but it is still a heuristic scheduler. The assignment rule is still "pick the worker with earliest predicted finish," not a global schedule. Blocking uses static gap rules rather than occupancy geometry. There is no deadlock logic, no coupled pathing, no explicit multi-step reservation, and no decomposition of queue delay versus physical interference severity beyond event counts.

The most important red flag in the current run is that top leaderboard rows still show `conflict_penalty = 1.0`. That comes from the current metric definition: `conflict_penalty` is based on the fraction of arrivals that encountered queueing or blocking, so it can saturate even when candidate quality is still meaningfully different. That means coordination realism improved, but the conflict scalar that feeds ranking is still weak.

Confidence: `2 / 5`

Why: the model now contains real family structure and handling variability, but the ranking-facing conflict metric is still too blunt and likely over-saturates. The largest missing realism term is severity-aware occupancy and blocking measurement. Improving that term is highly likely to affect ranking because it would restore discrimination among candidates that are all currently treated as maximally conflicted.

## 7. Cost model

CapEx in `theta_core/scoring.py` is now internally more consistent. The benchmark charges linear axes, rotary joints, grippers, controller channels, a per-joint adder, footprint-related structure cost, family-specific structure cost, integration overheads, safety base cost, footprint penalty, and maintenance multipliers. Crucially, end-effectors are now charged using total end-effector count rather than only per-mover count, which fixes a real underpricing bug in the earlier implementation.

This is still a first-order proxy rather than a BOM. There is no explicit stiffness scaling, no cabling or utility routing model, no installation labor proxy beyond a simple integration formula, no service-access penalty, no control-cabinet complexity growth, and no family-specific tooling or commissioning profile. But the model is now inspectable, symmetric at first order, and materially less misleading than the old one.

Confidence: `3 / 5`

Why: the biggest accounting bug is fixed and the family-aware overhead terms are useful, but hidden cost drivers are still compressed into coarse multipliers. The largest missing realism term is a small explicit family BOM extension for control, installation, and service overhead. Improving that term is likely to affect ranking highly because current margins are much smaller than in the pre-Sprint benchmark.

## 8. Scoring model

The scoring model is now much closer to the benchmark narrative. The active primary score in `benchmark/scoring.yaml` is:

- `throughput_weight * throughput`
- minus `throughput_deficit_weight * max(0, target - throughput)`
- minus weighted CapEx
- minus weighted complexity
- minus weighted conflict penalty
- minus weighted waiting time
- minus weighted utilisation imbalance

This is a real multi-factor ranking objective, and `evals/sensitivity_runner.py` now reranks the saved seed results under throughput-target and component-cost perturbations. That is a significant legibility and honesty upgrade over the original "deficit plus CapEx" rule.

The remaining concern is calibration, not outright absence. The target is still `8 fruit/s`, but the current best designs achieve only about `1.4 fruit/s`. So the deficit term remains very large for every candidate. The sign and ranking are still informative, but the benchmark is clearly operating in an infeasible regime rather than a near-target tradeoff regime. Also, sensitivity sweeps currently rerank saved metrics under changed scoring and cost settings; they do not rerun reachability, trajectory, or coordination under changed task assumptions.

Confidence: `3 / 5`

Why: the active objective is now aligned with the stated benchmark question, but the weight regime and throughput target are still only judgement-driven and currently far from achievable. The largest missing realism term is regime validation: either show that the target is a deliberate infeasible stress regime, or tune the benchmark into a realistically contested throughput band. Improving that term is highly likely to affect ranking because it changes how much the score is dominated by shared infeasibility.

## 9. Search process

The search process is still reproducible and family-balanced in generated count, but it is better than before in one important respect: `theta_core/architecture_generator.py` now uses stratified parameter coverage within each family instead of pure uniform random draws. Mover counts, chain templates, and parameter ranges are covered more evenly across the available family budget. That makes the search result less vulnerable to simple random under-coverage.

The deeper problem remains effective coverage after filtering. The run still generates `5000` candidates per family across the five seeds, but only `51` cartesian candidates and `444` rod candidates reach full evaluation, compared with `1837` gantry candidates. So the search process is not the main realism bottleneck anymore; it is downstream of the geometric screen.

Confidence: `3 / 5`

Why: generated search coverage is now decent, but effective search coverage is still strongly shaped by feasibility asymmetry. The largest missing realism term is not more search cleverness; it is better family-neutral feasibility modeling. Improving that upstream term is more likely to affect ranking than changing the search itself.

## 10. Result interpretation

The interpretation layer is now much more trustworthy than before. The benchmark report separates best searched baseline-family performance from the nominal `4`-cartesian baseline, preserves the nominal baseline even when it is infeasible, includes actual sensitivity output, and refuses to call the result robust when feasible coverage is highly asymmetric. That is the right framing for the current evidence.

What the current benchmark result actually proves is still limited. Under the current evaluator, `gantry_multi_head` is the most reproducible winner family across all five seeds and all implemented mild perturbations. What it does not prove is that gantry is the true real-world winner for the physical task. The benchmark is currently saying something narrower: given this task definition, scoring rule, and geometric prefilter, gantry dominates the feasible region that the benchmark is currently able to evaluate.

The nominal baseline comparison is now honest. The nominal `4`-cartesian baseline is not being silently replaced by a better searched cartesian design; it is reported as `infeasible` with rejection reason `footprint_exceeds_limit`. That is useful information, but it also means the stated proof point is not yet being answered on a like-for-like basis.

Confidence: `4 / 5`

Why: the interpretation layer is now candid about uncertainty, baseline truthfulness, and benchmark inconclusiveness. The largest remaining missing realism term is upstream model calibration rather than better prose. Improving the evaluator, not the reporting, is now the higher-value next step.

## 11. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Reachability / feasibility screen | Axis reach plus family footprint and packaging heuristics | 2 | Family acceptance rates may reflect proxy prefiltering more than real geometry | High | 5 |
| Middle-loop coordination model | Seeded worker anchors, earliest-finish assignment, blocking heuristics, sampled handling variability | 2 | Conflict metric saturates and blocking severity is compressed into a blunt scalar | High | 5 |
| Inner-loop trajectory model | Family-aware reduced travel model with handling-sensitive motion penalties | 3 | Travel is still heuristic rather than optimized over actual reachable regions | High | 4 |
| Scoring model | Weighted tradeoff score with implemented throughput/cost perturbation reranking | 3 | Throughput target is far above observed feasible performance, so shared infeasibility still dominates | High | 4 |
| Cost model | Component, structure, integration, maintenance, and footprint proxies with total effector counting | 3 | Hidden family costs are still compressed into simple terms | High | 4 |
| Benchmark task model | Bounded fruit task with sampled size/mass/jitter and bruising-sensitive timing | 3 | No grasp failure, source/sink congestion, or handling-loss model | Moderate | 3 |
| Architecture grammar | Explicit bounded family language with live parameters and stratified search coverage | 3 | Effective design-space density is still uneven after filtering | Moderate | 3 |
| Search process | Family-balanced stratified search across seeds | 3 | Effective coverage is still dominated by the prefilter | Moderate | 3 |
| Result interpretation | Explicit benchmark verdict, nominal-baseline truthfulness, and real sensitivity summary | 4 | Interpretation is now mostly limited by upstream model quality rather than reporting itself | Moderate | 2 |

## 12. Final verdict

- Overall benchmark confidence: `low`

Why: the benchmark is now substantially more legible and materially less misleading than the earlier version, but the present result is still not strong enough to trust as a real architecture ranking. The largest reason is no longer hidden scoring logic; it is model bottlenecks that are now visible in the outputs. The run is reproducible and the reporting is honest, but feasible coverage is still highly asymmetric and the coordination/scoring stack still compresses a mostly infeasible regime into a single ranking. The benchmark is therefore useful as a structured design-study tool, but not yet strong enough to claim that the current family ordering is the true physical ordering.

What to improve next:
- calibrate the reachability / feasibility screen so the accepted candidate pool is less dominated by family-specific proxy rejection
- repair the coordination conflict metric so blocking severity is measured and candidate separation is not lost to saturation
- validate whether `8 fruit/s` is intended as a deliberate infeasible stress regime or whether the benchmark should be tuned to a more realistically contested throughput band
