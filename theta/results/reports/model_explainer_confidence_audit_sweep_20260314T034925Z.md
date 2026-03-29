# Model Explainer / Confidence Auditor Report

- Audit date: `2026-03-14`
- Authoritative regime sweep: `20260314T034925Z`
- Authoritative stress run: `20260314T023532Z`
- Grounding artifacts:
  - `theta/results/sweeps/sweep_20260314T034925Z/report.md`
  - `theta/results/sweeps/sweep_20260314T034925Z/regime_frontier_summary.json`
  - `theta/results/sweeps/sweep_20260314T034925Z/regime_rate_*_summary.json`
  - `theta/results/runs/run_20260314T023532Z/report.md`
  - `theta/results/runs/run_20260314T023532Z/summary.json`
  - `theta/results/runs/run_20260314T023532Z/seed_*/run.json`
  - `theta/benchmark/*.yaml`
  - `theta/theta_core/*.py`
  - `theta/evals/*.py`

## 1. Executive summary

Overall benchmark confidence is still `low`, but the benchmark is now materially clearer and better framed than it was before the Sprint 9 and Sprint 10 changes. The latest durable sweep keeps the same regime map shape as before, with `4` contested rates (`0.5`, `1.0`, `1.5`, `2.0 fruit/s`), `3` edge rates (`3.0`, `4.0`, `5.0 fruit/s`), and `2` stress rates (`6.0`, `8.0 fruit/s`). The important change is that the target framing is now explicit and aligned with the evidence: `2.0 fruit/s` is the primary comparative benchmark, `3.0 fruit/s` is the engineering stretch target, and `8.0 fruit/s` is a stress benchmark only.

That framing materially improves interpretation. At `2.0 fruit/s`, best gantry attains `0.933334`, best cartesian `0.866667`, and best rod `0.8` of target, while deficit plus waiting contributes only `0.082684` of absolute score magnitude for the global best. At `3.0 fruit/s`, the system is still physically plausible but no longer fully contested under the current rule set: best gantry attains `0.688889`, best cartesian `0.611111`, and best rod `0.533333`, with deficit plus waiting rising to `0.340846`. At `8.0 fruit/s`, the winner still attains only `0.270833` of target and deficit plus waiting reaches `0.728231`, so that result remains overload behavior rather than a primary comparative engineering conclusion.

The main ranking-distortion risks are now more specific. First, family feasibility is still not neutral, with feasible fractions `0.312288` cartesian, `0.3672` gantry, and `0.1858` rod. Second, coordination remains heuristic even though Sprint 10 made its structure much more visible. Third, trajectory remains a reduced corridor proxy rather than a reachable-volume motion model. Scoring legibility is now in relatively good shape. The dominant remaining confidence gap is geometry and scheduler realism.

Top 3 improvements that would most increase confidence are:
- upgrade coordination from heuristic reservation and blocking rules toward occupancy-aware multi-agent scheduling with explicit 3D conflict structure
- continue family-neutral reachability and packaging calibration, especially rod packaging/interference neutrality and explicit region-to-region coverage geometry
- replace corridor-style travel summaries with stronger reachable-volume trajectory selection tied to actual transfer geometry

## 2. Benchmark task model

The task model is now in a better interpretive position because it is no longer forced to support a single overloaded benchmark claim. The same bounded stochastic fruit-flow model spans the comparative, stretch, and stress regimes without changing code, which is useful evidence that the task layer is operating as an explicit load model rather than a hidden assumption.

What remains missing is unchanged in the larger sense: no explicit object pose distribution, no grasp-state geometry, no compliance or contact model, no depletion model, and no downstream buffering beyond local congestion. The task model remains a bounded operations proxy, not a physics task environment.

Confidence: `3 / 5`

Why: the task model is operationally useful and now sits inside a regime-aware benchmark instead of a single overloaded claim. The largest missing realism term is still pose and grasp-state geometry. Improving that term is likely to affect ranking moderately because the selected `2.0 fruit/s` comparative band is now close enough that thin-margin candidates may separate further once handling geometry is non-uniform.

## 3. Architecture grammar

The architecture grammar remains one of the stronger parts of Theta. The three family spaces are explicit, live, and still connected to reachability, coordination, trajectory, and cost. The nominal cartesian baseline remains feasible and the main family parameters are still not decorative.

The remaining weakness is still effective feasible density rather than grammar coverage. Rod still occupies a materially smaller feasible region than the other two families even after the earlier cartesian packaging fixes and the new diagnostics from Sprint 10.

Confidence: `4 / 5`

Why: the grammar is explicit and connected. The main missing realism term is still family-neutral feasible-density calibration rather than broader syntax or more family variants. Improving that term is likely to affect ranking moderately because it controls how much of each family’s declared design space can meaningfully compete.

## 4. Reachability / feasibility screen

This is one of the main remaining bias sources. The screen is good enough to support comparative sweeps, but it is still a heuristic prefilter rather than a geometric solver. The max feasible-fraction gap remains `0.1814`, which is still material for ranking confidence.

Sprint 10 improved the diagnosis significantly. The latest stress-run diagnostics show that rod’s remaining disadvantage is not merely lack of gross access reach. Rod now shows high source and destination access ratios but the highest packaging loss and corridor overlap, which points more specifically to packaging and interference geometry as the residual filtering bottleneck. That is better than simply knowing that rod is “less feasible.”

Confidence: `3 / 5`

Why: the screen has become more interpretable, but it is still based on family-specific heuristic envelopes and packaging proxies. The largest missing realism term is explicit region-to-region coverage geometry and interference-aware packaging geometry for each family. Improving that term is likely to change ranking highly because it still changes which candidates survive to full evaluation.

## 5. Inner-loop trajectory model

The trajectory model is now being judged in a more useful regime. At `2.0 fruit/s`, travel estimation actually matters to the contest rather than being washed out by deficit penalties, and at `3.0 fruit/s` it matters even more because the system is still in the edge band rather than full overload collapse.

But the model itself remains reduced. It still builds family-aware travel from compressed corridor terms with trapezoidal or triangular timing and envelope calibration. Sprint 10 improved decomposition by exposing lateral path, vertical path, and envelope penalty, but it did not yet promote the model into reachable-volume planning.

Confidence: `3 / 5`

Why: this is still a heuristic motion proxy rather than an optimizer over actual reachable start and end volumes. The largest missing realism term is motion selection over reachable geometry with stronger coupling to transfer corridors and coordination timing. Improving that term is likely to affect ranking highly because the comparative and stretch regimes are now close enough that travel estimates can still reorder top families.

## 6. Middle-loop coordination model

This remains the clearest realism bottleneck. Sprint 10 made the current scheduler much more inspectable by exposing pick-zone conflicts, place-zone conflicts, blocked-release events, and shared occupancy fractions. That is a real improvement in diagnosis, not just more logging.

The remaining limitation is still structural. The current winner in the stress run still operates with `151` pick-zone conflicts, `397` place-zone conflicts, `913` blocked-release events, `0.983859` shared-zone occupied fraction, and `0.773032` corridor occupied fraction. Those are useful diagnostics, but they are still generated by a heuristic scheduler rather than an occupancy-aware planner. In the comparative band, the same weakness is less extreme but still ranking-relevant because family margins are narrow enough that better scheduler realism could change the order.

Confidence: `3 / 5`

Why: the coordination layer is no longer blind, but it is still not an engineering-grade shared-workspace planner. The largest missing realism term is occupancy-aware multi-agent scheduling in 3D space with explicit temporal-spatial reservation logic. Improving that term is highly likely to affect ranking because queueing and interference remain major score drivers in both the comparative and stretch bands.

## 7. Cost model

The cost model is mostly unchanged in relative importance. It remains inspectable and broad enough for benchmark use, but still compresses structural sizing, actuator sizing, cable management, tooling variation, commissioning, and spares into coarse terms.

This is no longer one of the top ranking-confidence bottlenecks, especially now that scoring and regime framing are more honest. It still matters, but it is not the current first-order problem.

Confidence: `3 / 5`

Why: the model is still a compressed proxy stack rather than a real BOM estimator. Improving it would likely affect ranking moderately, but less than improving feasibility neutrality or scheduler realism.

## 8. Scoring model

This is now one of the stronger parts of the benchmark. The sweep is durable, the regime split is explicit, the target framing is now declared in config, and the report explicitly distinguishes the comparative benchmark (`2.0 fruit/s`), the engineering stretch target (`3.0 fruit/s`), and the stress benchmark (`8.0 fruit/s`).

The remaining weakness is narrow and manageable: the selection thresholds are still heuristic policy choices rather than experimentally calibrated ground truth. But this is no longer the main reason confidence is low.

Confidence: `4 / 5`

Why: scoring and regime selection are now transparent and materially less misleading than before. The main remaining bias risk is threshold choice in comparative-rate selection rather than hidden score mechanics.

## 9. Search process

The search process remains reproducible, family-balanced at generation time, and no longer appears to be the dominant source of distortion. The current sweep strengthens that conclusion because the same feasible-density skew appears consistently across rates, which points to upstream geometry and feasibility effects rather than simple search starvation.

Confidence: `4 / 5`

Why: search is now good enough that further search redesign is less likely to move ranking than improvements to feasibility neutrality, trajectory realism, or coordination realism.

## 10. Result interpretation

Result interpretation is materially stronger now. The latest durable sweep makes the benchmark say the right things in the right order: `2.0 fruit/s` is the comparative benchmark, `3.0 fruit/s` is the engineering stretch target, and `8.0 fruit/s` is stress only. That is a much better statement of what the benchmark can currently support.

What the current results do support is still narrower than a real-world architecture verdict. They support the claim that `gantry_multi_head` remains the top family under the current evaluator across the sweep, including the selected comparative rate. They do not yet support the stronger claim that gantry is the true real-world winner. The remaining geometry and scheduling approximations are still strong enough that the current ordering should be treated as a structured model conclusion, not a final machine conclusion.

Confidence: `4 / 5`

Why: interpretation is now aligned with the evidence and no longer overclaims from overload behavior. The main remaining limitation is upstream model realism, not interpretation structure.

## 11. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Reachability / feasibility screen | Family-aware reach, packaging, second-stage envelopes, and family geometry diagnostics | 3 | Feasible density still differs materially by family, especially rod packaging/interference loss | High | 5 |
| Middle-loop coordination model | Heuristic assignment and reservation/blocking with zone, corridor, occupancy, and blocked-release diagnostics | 3 | Congestion structure is visible but still heuristic rather than occupancy-aware scheduling | High | 5 |
| Inner-loop trajectory model | Family-aware reduced travel with path decomposition and envelope calibration | 3 | Motion is still estimated over proxies rather than selected over reachable volumes | High | 4 |
| Scoring / regime selection model | Durable multi-rate sweep, explicit benchmark targets, score decomposition, and explicit rate selection | 4 | Comparative-rate thresholds are explicit but still heuristic | Moderate | 2 |
| Cost model | Component, structure, controls, installation, routing, maintenance, and access proxies | 3 | Structural and integration drivers remain compressed into simple terms | Moderate | 3 |
| Benchmark task model | Bounded stochastic fruit-flow model with handling variability, bursts, congestion, and retries | 3 | No explicit pose/grasp-state geometry or physical failure mechanics | Moderate | 3 |
| Architecture grammar | Explicit bounded family language with live parameters and realistic nominal baseline | 4 | Effective density still depends on upstream feasibility modeling | Moderate | 2 |
| Search process | Family-balanced stratified search with reproducible seeds | 4 | Residual effective coverage asymmetry is inherited from upstream filters | Moderate | 2 |
| Result interpretation | Regime-first reporting with explicit comparative, stretch, and stress separation | 4 | Interpretation is still limited by upstream geometry and scheduling realism | Moderate | 1 |

## 12. Final verdict

- Overall benchmark confidence: `low`

Why: Theta is now much more honest about what it is claiming. The benchmark no longer treats overload as the default truth, and the new target framing is aligned with the actual operating evidence: `2.0 fruit/s` for primary comparative claims, `3.0 fruit/s` as an engineering stretch target, and `8.0 fruit/s` as stress only. That is a real confidence improvement.

But the benchmark is still not strong enough to treat the current family ordering as a reliable real-world engineering conclusion. The dominant remaining realism bottlenecks are still the ones most likely to change ranking: occupancy-aware 3D scheduling, family-neutral feasibility and packaging geometry, and motion over actual reachable volumes. Theta is now a much better comparative framework than it was before Sprint 9, but it is still a realism-limited comparative framework.

What to improve next:
- upgrade coordination toward occupancy-aware 3D scheduling and conflict resolution
- continue family-neutral feasibility and packaging calibration, especially rod packaging/interference neutrality and explicit coverage geometry
- improve trajectory realism over actual reachable volumes instead of corridor-style proxies
