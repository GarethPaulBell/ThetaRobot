# Model Explainer / Confidence Auditor Report

- Audit date: `2026-03-08`
- Authoritative regime sweep: `20260308T044012Z`
- Authoritative stress run: `20260308T043720Z`
- Grounding artifacts:
  - `theta/results/sweeps/sweep_20260308T044012Z/report.md`
  - `theta/results/sweeps/sweep_20260308T044012Z/regime_frontier_summary.json`
  - `theta/results/sweeps/sweep_20260308T044012Z/regime_rate_*_summary.json`
  - `theta/results/runs/run_20260308T043720Z/report.md`
  - `theta/results/runs/run_20260308T043720Z/summary.json`
  - `theta/results/runs/run_20260308T043720Z/seed_*/run.json`
  - `theta/benchmark/*.yaml`
  - `theta/theta_core/*.py`
  - `theta/evals/*.py`

## 1. Executive summary

Overall benchmark confidence is still low, but Sprint 9 fixed one of the largest interpretation problems. Theta is now a regime-aware framework instead of a single overloaded benchmark. The latest sweep shows `4` contested rates (`0.5`, `1.0`, `1.5`, `2.0 fruit/s`), `3` edge rates (`3.0`, `4.0`, `5.0 fruit/s`), and `2` stress rates (`6.0`, `8.0 fruit/s`). The primary comparative benchmark is now selected explicitly at `2.0 fruit/s`, while `8.0 fruit/s` is correctly retained as a stress benchmark.

That materially improves confidence in interpretation and scoring legibility. At `2.0 fruit/s`, all three families are meaningfully in the contest band: best gantry attains `0.933334`, best cartesian `0.866667`, and best rod `0.8` of target. The global-best score at that rate is not dominated by overload penalties: deficit plus waiting contributes only `0.082989` of absolute score magnitude. By contrast, at `8.0 fruit/s` the winner attains only `0.270833` of target and deficit plus waiting contributes `0.730023`, so that result is still mostly overload ranking.

The biggest remaining ranking-distortion risks are now clearer. First, family feasibility is still not neutral, with feasible fractions `0.312288` cartesian, `0.3672` gantry, and `0.1858` rod. Second, coordination remains heuristic rather than a real shared-workspace scheduler. Third, the trajectory model is still a reduced corridor proxy rather than a reachable-volume motion model. Regime calibration is no longer the main blocker; geometry, scheduling, and 3D conflict realism now dominate the remaining confidence gap.

Top 3 improvements that would most increase confidence are:
- upgrade coordination from heuristic assignment plus blocking rules toward occupancy-aware multi-agent scheduling with explicit 3D conflict structure
- continue family-neutral reachability and packaging calibration, especially explicit region-to-region coverage geometry and rod feasible-density calibration
- replace corridor-style transfer estimation with stronger reachable-volume trajectory selection and family-specific motion calibration

## 2. Benchmark task model

The task model is now evaluated more honestly because arrival rate is explicit rather than hidden behind a single `8 fruit/s` assumption. The sweep shows that the same stochastic task model spans multiple operating regimes without code changes, which is a meaningful improvement in legibility. The model still assumes fruit-like spheres with bounded diameter and mass, bounded pick and place regions, a `30 s` horizon, arrival jitter, source bursts, place congestion, and retry or skip behavior.

What remains missing is still substantial relative to a richer physical task model: no object pose distribution, no grasp-state geometry, no compliance or contact model, no source depletion, no downstream buffering beyond local congestion, and no explicit damage consequences beyond retries and speed scaling. The task model is therefore a bounded operations proxy, not a physics task environment.

Confidence: `3 / 5`

Why: the task model is no longer being asked to support only a single overloaded operating point, which improves interpretability. The largest missing realism term is still explicit pose and grasp-state modeling. Improving that term is likely to affect ranking moderately because the selected `2.0 fruit/s` comparative band is close enough that thin-margin candidates may separate more once grasp geometry matters.

## 3. Architecture grammar

The architecture grammar remains one of the stronger parts of the benchmark. The three families are explicit, the nominal `4`-cartesian baseline is realistic and feasible, and the main parameters now visibly affect reachability, packaging, trajectory, coordination, and cost. Search counts remain family-balanced at generation time.

The remaining issue is still effective feasible density, not dead parameters. Even after the Sprint 7 packaging fixes and Sprint 9 regime split, rod still occupies a materially smaller feasible region than gantry or cartesian. That means grammar expressiveness is acceptable, but family neutrality is still limited by upstream geometry and screening heuristics.

Confidence: `4 / 5`

Why: the grammar is explicit, connected, and no longer misleading about the nominal baseline. The largest missing realism term is still family-neutral feasible-density calibration rather than new syntax. Improving that term is likely to affect ranking moderately because it governs how much of each declared family space can actually compete.

## 4. Reachability / feasibility screen

The reachability screen is now good enough to support comparative sweeps, but it is still a heuristic prefilter rather than a geometric solver. The current stress run still reports a maximum feasible-fraction gap of `0.1814`, and rod remains the hardest family to instantiate feasibly. That matters because reachability still decides who gets to compete at all.

The positive change is that regime calibration no longer hides this issue behind a single overloaded headline. At the selected `2.0 fruit/s` comparative benchmark, all three families are contesting throughput, but they are not arriving there from equally neutral feasible regions. That means the feasibility bias is easier to see and isolate than it was before Sprint 9, even though it is not solved.

Confidence: `3 / 5`

Why: the screen has moved from weak proxy to useful comparative instrumentation, but it still reduces family workspaces to heuristic envelopes and family-specific formulas. The largest missing realism term is explicit region-to-region coverage geometry for each family. Improving that term is likely to change ranking highly because it still changes both feasible density and the best candidates that survive into scoring.

## 5. Inner-loop trajectory model

The trajectory model benefits indirectly from the new sweep because it is now being judged in a contested comparative band rather than only deep overload. At `2.0 fruit/s`, families are close enough that travel estimation actually matters to the contest instead of being drowned entirely by deficit penalties. That is an improvement in interpretability.

But the model itself remains reduced. It still compresses transfer effort into family-aware corridor terms with trapezoidal or triangular motion timing, shared `vmax` and `amax`, and reachability-envelope calibration. It still lacks optimized start and end selection over actual reachable volumes, obstacle-aware planning, jerk limits, coupled actuator dynamics, and reservation-aware pathing. The contested regime makes that missing realism more visible, not less important.

Confidence: `3 / 5`

Why: this is a directionally useful reduced model, but it is still a heuristic motion proxy. The largest missing realism term is optimized motion over actual reachable start and end volumes. Improving that term is likely to affect ranking highly because the selected comparative regime is close enough that motion estimates can now reorder families materially.

## 6. Middle-loop coordination model

The coordination model is now the clearest remaining realism bottleneck. Sprint 8 made conflicts more visible, and Sprint 9 now separates comparative and stress interpretations, but the scheduler is still heuristic. At `8.0 fruit/s`, the winner still shows `waiting_time_s 41.676508`, `reservation_delay_s 2.077722`, `shared_zone_delay_s 0.841377`, `corridor_delay_s 2.000146`, `383` shared-zone conflicts, and `523` corridor conflicts. Those are useful diagnostics, but they are not the output of a real occupancy-aware planner.

At the selected `2.0 fruit/s` comparative benchmark, the same weakness is smaller but still visible. The winning gantry candidate reaches `1.866667 fruit/s` with `waiting_time_s 1.148531` and `conflict_penalty 0.288177`, while rod and cartesian remain close enough that better scheduling realism could plausibly change the margins. That is exactly the regime where scheduler quality matters most.

Confidence: `3 / 5`

Why: the coordination layer now exposes meaningful congestion structure and no longer saturates every strong candidate at maximum conflict. But it is still a heuristic scheduler rather than a shared-workspace planner with explicit occupancy state. The largest missing realism term is occupancy-aware multi-agent scheduling in 3D space. Improving that term is highly likely to affect ranking because queueing and interference remain major score drivers in both the contested and stress bands.

## 7. Cost model

The cost model is mostly unchanged by Sprint 9, which is appropriate because this sprint was about regime calibration rather than new costing mechanics. It still includes component, structure, controls, installation, routing, maintenance, and access proxies, and it remains inspectable and directionally useful.

What remains missing is still BOM depth and structural sizing realism. There is no actuator sizing from duty cycle, no frame stiffness scaling, no detailed wiring or cable management, no tooling differentiation beyond simple effectors, and no detailed commissioning or spares model. Now that the score is no longer anchored to one overloaded regime, those simplifications are easier to interpret, but they are still simplifications.

Confidence: `3 / 5`

Why: the model is directionally useful and no longer one of the most misleading components, but it is still a compressed proxy stack. The largest missing realism term is load- and stiffness-driven structure plus integration scaling. Improving that term is likely to affect ranking moderately because the comparative regime at `2.0 fruit/s` is closer and the top-family gaps are smaller than they appeared under the old single-rate framing.

## 8. Scoring model

This is the area that improved the most in Sprint 9. Theta no longer treats `8 fruit/s` as the default truth. Arrival rate is explicit, the sweep maps rates into `contested`, `edge`, and `stress`, score components are decomposed by rate, and the system selects a primary comparative benchmark by rule. The current policy selects `2.0 fruit/s` because it is the highest contested rate that satisfies the feasible-family and dominance thresholds.

The remaining weakness is that the selection rule is still heuristic. The thresholds are explicit and reasonable for v1, but they are still policy choices rather than experimentally calibrated ground truth. That is a manageable limitation, and it is far narrower than the old problem where the benchmark silently treated deep overload as its primary conclusion.

Confidence: `4 / 5`

Why: scoring is now transparent, regime-aware, and much less likely to overstate the meaning of overload results. The largest remaining bias risk is threshold choice in primary-rate selection rather than hidden score mechanics. Improving that term is likely to affect ranking moderately because the regime split now changes interpretation more than it changes raw candidate ordering.

## 9. Search process

The search process remains reproducible, family-balanced in generated count, and stratified across parameter ranges. Sprint 9 did not need to redesign it, and that is the right outcome. The sweep now proves that the same search process can support a regime map without special-casing one operating point.

The main limitation is still inherited from upstream feasibility. The sweep makes that more legible by showing the same feasible-density skew across rates rather than letting it hide in a single benchmark headline. Search itself is therefore not the dominant source of distortion now.

Confidence: `4 / 5`

Why: the search process is good enough that its main remaining weakness is inherited from reachability and packaging filters. Improving the search algorithm again is less likely to change ranking than improving family-neutral feasibility and coordination realism.

## 10. Result interpretation

Result interpretation is now materially stronger. The latest report answers the right questions near the top: what regimes exist, which rate is the primary comparative benchmark, whether `8 fruit/s` is still stress, and whether family ordering is stable across rates. That is a major improvement over the earlier state where a winner in overload could too easily be read as the main engineering verdict.

What the current results actually support is narrower and better framed. They show that `gantry_multi_head` remains the top family across the current sweep, including the selected `2.0 fruit/s` comparative rate, while cartesian and rod remain in real contention at that rate rather than being eliminated by deep overload semantics. They do not prove that gantry is the real-world winner. The remaining geometry and scheduling approximations are still strong enough that the current ordering should be treated as a structured model conclusion, not a final machine conclusion.

Confidence: `4 / 5`

Why: the interpretation layer is now aligned with the evidence and no longer overclaims from the stress regime. The largest remaining limitation is upstream model realism rather than interpretation prose or artifact structure.

## 11. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Reachability / feasibility screen | Family-aware reach, packaging, and second-stage envelope heuristics | 3 | Feasible density still differs materially by family, especially for rod | High | 5 |
| Middle-loop coordination model | Heuristic assignment and blocking with reservation, corridor, burst, congestion, and retry diagnostics | 3 | Queueing and interference are still heuristic rather than occupancy-aware | High | 5 |
| Inner-loop trajectory model | Family-aware reduced travel with envelope calibration and handling-sensitive penalties | 3 | Travel is still estimated over proxies rather than optimized over reachable volumes | High | 4 |
| Scoring / regime selection model | Multi-rate sweep, regime labels, score decomposition, and explicit primary benchmark selection | 4 | Comparative-rate thresholds are explicit but still heuristic | Moderate | 2 |
| Cost model | Component, structure, controls, installation, routing, maintenance, and access proxies | 3 | Structural and integration drivers remain compressed into simple terms | Moderate | 3 |
| Benchmark task model | Bounded stochastic fruit-flow model with handling variability, bursts, congestion, and retries | 3 | No explicit pose/grasp-state geometry or physical failure mechanics | Moderate | 3 |
| Architecture grammar | Explicit bounded family language with live parameters and realistic nominal baseline | 4 | Effective density still depends on upstream feasibility modeling | Moderate | 2 |
| Search process | Family-balanced stratified search with reproducible seeds | 4 | Residual effective coverage asymmetry is inherited from upstream filters | Moderate | 2 |
| Result interpretation | Regime-first reporting with explicit comparative benchmark and stress benchmark separation | 4 | Interpretation is still limited by upstream geometry and scheduling realism | Moderate | 1 |

## 12. Final verdict

- Overall benchmark confidence: `low`

Why: the benchmark is now much more honest about what it is claiming. Sprint 9 resolved the single biggest interpretation flaw by separating contested comparative rates from stress rates and by selecting `2.0 fruit/s` as the primary comparative benchmark instead of treating `8.0 fruit/s` overload as the default truth. That is a real confidence improvement.

But the benchmark is still not strong enough to treat the current family ordering as a reliable real-world engineering conclusion. The remaining realism bottlenecks are now concentrated in the places that matter most to architecture ranking: family-neutral feasibility, trajectory over actual reachable geometry, and especially shared-workspace coordination and collision handling. Theta is now a better comparative framework than it was before Sprint 9, but it is still a realism-limited comparative framework.

What to improve next:
- upgrade coordination toward occupancy-aware 3D scheduling and conflict resolution
- continue family-neutral reachability and packaging calibration, especially explicit coverage geometry and rod feasible-density calibration
- improve trajectory realism by selecting and calibrating motion over actual reachable volumes instead of compressed corridor proxies
