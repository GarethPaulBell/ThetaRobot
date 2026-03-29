# Model Explainer / Confidence Auditor Report

- Audit date: `2026-03-14`
- Authoritative run: `20260314T023532Z`
- Comparative sweep status: `stale / transient`
- Grounding artifacts:
  - `theta/results/runs/run_20260314T023532Z/report.md`
  - `theta/results/runs/run_20260314T023532Z/summary.json`
  - `theta/results/runs/run_20260314T023532Z/seed_*/run.json`
  - `theta/results/reports/model_explainer_confidence_audit_sweep_20260308T044012Z.md`
  - `theta/benchmark/*.yaml`
  - `theta/theta_core/*.py`
  - `theta/evals/*.py`

## 1. Executive summary

Overall benchmark confidence is still low, but Sprint 10 materially improved observability in the two places that matter most now: coordination structure and family-feasibility structure. The latest run still ends in `benchmark inconclusive`, and it is still clearly a stress-style result under the nominal `8.0 fruit/s` target. The winner attains only `0.270833` of target, and the run is still classified as `infeasible_regime_ranking`.

What changed is not the headline winner but the visibility of the remaining realism gap. The benchmark can now show that the current stress-run winner is not just “high conflict” in the abstract. It is operating with `151` pick-zone conflicts, `397` place-zone conflicts, `913` blocked-release events, `0.983859` shared-zone occupied fraction, and `0.773032` corridor occupied fraction. The feasibility side is similarly more legible: rod still has the weakest feasible fraction at `0.1858`, but the new diagnostics show that its remaining disadvantage is not simple source or destination access alone. Rod now shows the highest packaging loss (`0.568884`) and corridor overlap (`0.935641`) alongside high access ratios, which points more specifically to packaging and interference geometry as the main residual screening issue.

The main caveat is that the latest `latest_regime_sweep.json` pointer is not currently a durable authoritative artifact. It points to a temporary directory rather than a stable results location, so this audit is grounded primarily in the latest single Sprint 10 run, with the March 8 sweep-aware audit used only as prior comparative context. That means Sprint 9's regime split still stands conceptually, but post-Sprint-10 comparative-regime conclusions should be treated as provisional until the sweep is rerun on durable outputs.

Top 3 improvements that would most increase confidence are:
- upgrade coordination toward occupancy-aware 3D scheduling and conflict resolution
- continue family-neutral reachability and packaging calibration, especially rod packaging/interference neutrality
- improve trajectory realism over actual reachable volumes rather than corridor-style transfer proxies

## 2. Benchmark task model

The task model itself is unchanged in its core semantics. It still represents fruit-like objects with bounded size and mass, bounded pick and place regions, a `30 s` horizon, and stochastic operational variability including bursts, congestion, retries, and skip behavior. That remains a bounded operations proxy rather than a physics or controls environment.

The main interpretation point after Sprint 10 is not that the task model became more realistic, but that it is now easier to see how the existing task load couples into scheduling structure. The new coordination diagnostics make it clearer that overload is manifesting through contested shared zones, blocked releases, and corridor occupancy, not just through one aggregate wait scalar.

Confidence: `3 / 5`

Why: the task model is operationally useful and now couples into better diagnostics, but it still omits pose, grasp-state geometry, compliance, contact, depletion, and downstream buffering realism. Improving those terms would likely affect ranking moderately, especially once contested-regime benchmarking is rerun on the Sprint 10 stack.

## 3. Architecture grammar

The architecture grammar remains one of the stronger parts of the benchmark. The family set is explicit, the nominal cartesian baseline remains feasible, and the main family parameters are still live in reachability, coordination, trajectory, and cost.

The remaining weakness is still effective feasible density rather than parameter deadness. In the latest run the feasible fractions remain `0.312288` cartesian, `0.3672` gantry, and `0.1858` rod. Sprint 10 did not fix that asymmetry, but it did make it more diagnosable.

Confidence: `4 / 5`

Why: the grammar is explicit and connected. The main missing realism term remains family-neutral feasible-density calibration rather than new family syntax. Improving that term is likely to affect ranking moderately because it still controls how much of each family's declared space can actually compete.

## 4. Reachability / feasibility screen

This is one of the two areas Sprint 10 improved most. The reachability screen is still heuristic, but it now emits family-level geometry diagnostics that make the remaining bias more interpretable. The max feasible-fraction gap remains `0.1814`, so the screen still materially affects who gets to compete at all.

The new diagnostics sharpen the residual rod issue. Rod now shows `mean_source_access_ratio 1.211434`, `mean_destination_access_ratio 1.220966`, `mean_corridor_overlap_ratio 0.935641`, and `mean_packaging_loss_ratio 0.568884`. That pattern matters: rod is not primarily losing on simple gross access reach. It appears to be losing more on dense packaging and interference geometry, consistent with its rejection mix of `footprint_exceeds_limit`, `insufficient_y_reach`, and `rod_packaging_interference_risk`.

Confidence: `3 / 5`

Why: the screen is still a heuristic prefilter rather than an explicit geometric solver, but it is now much more useful for diagnosing family skew. The largest missing realism term remains explicit region-to-region coverage geometry and interference-aware packaging geometry for each family. Improving that term is likely to change ranking highly because it still changes who survives into scoring.

## 5. Inner-loop trajectory model

Sprint 10 also improved observability here rather than fidelity itself. The trajectory model still reduces motion into family-aware transfer proxies, but it now exposes lateral path, vertical path, and envelope penalty decomposition instead of hiding those effects behind one compressed estimate.

For the current winner, the run reports `trajectory_lateral_path_m 2.194153`, `trajectory_vertical_path_m 0.296615`, and `trajectory_envelope_penalty 0.0`. That is useful because it separates “long but clean path” from “envelope-compromised path,” but it still does not amount to true reachable-volume planning.

Confidence: `3 / 5`

Why: this remains a heuristic motion proxy rather than an optimizer over reachable start and end volumes. The largest missing realism term is still motion selection over actual reachable geometry with stronger coupling to shared-workspace constraints. Improving that term is likely to affect ranking highly because the top-family gaps are now small enough that transfer estimates can still reorder candidates.

## 6. Middle-loop coordination model

This remains the clearest realism bottleneck, and Sprint 10 made that easier to prove. The current stress-run winner still shows `waiting_time_s 41.676508`, `reservation_delay_s 2.077722`, `shared_zone_delay_s 0.841377`, and `corridor_delay_s 2.000146`, but the more important improvement is structural decomposition: the run now shows pick-zone conflicts, place-zone conflicts, blocked-release events, and occupied fractions for contested areas.

That matters because the benchmark can now distinguish several different congestion mechanisms instead of flattening them into one conflict scalar. The current winner is not merely “busy.” It is near-saturated in shared occupancy and repeatedly paying blocked-release penalties. This is much closer to the right abstraction for shared-workspace coordination, even though it is still generated by a heuristic scheduler rather than an occupancy-aware planner.

Confidence: `3 / 5`

Why: the coordination layer now produces meaningful and physically interpretable diagnostics, but it is still not an engineering-grade shared-workspace scheduler. The largest missing realism term remains occupancy-aware multi-agent scheduling in 3D space with explicit temporal-spatial reservation logic. Improving that term is highly likely to affect ranking because coordination remains a major driver of both stress and near-target outcomes.

## 7. Cost model

The cost model is unchanged in essence by Sprint 10. It remains inspectable, symmetric enough for benchmark use, and still built from coarse component, structure, integration, controls, installation, routing, maintenance, and access proxies.

Its limitations remain the same: structural sizing, actuator sizing, cable management, tooling realism, commissioning, and spares are still compressed into proxy terms. Sprint 10 did not materially change the current confidence level here.

Confidence: `3 / 5`

Why: the model is still directionally useful rather than deeply realistic. It is no longer the main confidence bottleneck, but it remains a compressed proxy stack whose second-order effects can still matter once the kinematic and scheduling stack becomes tighter.

## 8. Scoring model

Sprint 9 remains the major improvement here, not Sprint 10. The score is still legible, decomposed, and regime-aware in concept. However, the latest durable authoritative artifact is a single run under the nominal `8.0 fruit/s` target, and that run remains clearly stress-like. The winner attains only `0.270833` of target, so the benchmark still cannot use this one run alone as a primary comparative engineering conclusion.

The important nuance is that this is now an interpretation problem only if the regime split is ignored. The scoring framework itself is in better shape than before; the missing piece is rerunning the durable comparative sweep on the Sprint 10 stack so the improved observability can be assessed in the proper contested regime.

Confidence: `4 / 5`

Why: the scoring and interpretation policy is now explicit and much less misleading than before Sprint 9. The main current limitation is not opaque score mechanics but the absence of a fresh durable regime sweep after the Sprint 10 instrumentation changes.

## 9. Search process

The search process remains reproducible, family-balanced at generation time, and no longer appears to be the dominant source of distortion. The main remaining asymmetry is still inherited from upstream reachability and packaging filters, not from search starvation.

Sprint 10 strengthens this conclusion because the new feasibility diagnostics make it easier to attribute rod underrepresentation to geometry and packaging effects rather than to the search process itself.

Confidence: `4 / 5`

Why: search is now good enough that further search redesign is unlikely to move ranking as much as improvements to feasibility neutrality and coordination realism.

## 10. Result interpretation

Result interpretation remains materially stronger than in the pre-Sprint-9 state, but there is one temporary procedural weakness: the latest sweep pointer is not durable. So the current authoritative evidence for Sprint 10 is strongest on stress-run diagnosis, not on post-Sprint-10 comparative-rate stability.

What the latest run does support is narrower and useful. It supports the claim that `gantry_multi_head` still leads on the current evaluator under the nominal stress target, and that the remaining ranking-risk now lives in inspectable scheduling and geometry structure rather than in hidden scalar collapse. What it does not yet support is a strong updated claim about how the Sprint 10 changes affect family ordering at the selected comparative rate. That requires a fresh durable regime sweep.

Confidence: `4 / 5`

Why: interpretation is candid and now closely aligned to the evidence. The main remaining limitation is not reporting quality but missing refreshed comparative artifacts on the newest stack.

## 11. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Reachability / feasibility screen | Family-aware reach, packaging, second-stage envelope heuristics, and new family geometry diagnostics | 3 | Feasible density still differs materially by family, especially rod packaging/interference loss | High | 5 |
| Middle-loop coordination model | Heuristic assignment and blocking with reservation, corridor, zone, occupancy, and blocked-release diagnostics | 3 | Congestion structure is now visible but still heuristic rather than occupancy-aware scheduling | High | 5 |
| Inner-loop trajectory model | Family-aware reduced travel with path decomposition and envelope calibration | 3 | Motion is still estimated over proxies rather than selected over reachable volumes | High | 4 |
| Scoring / regime interpretation model | Explicit regime-aware scoring and comparative-rate selection, but latest durable evidence is stress-run heavy | 4 | Post-Sprint-10 comparative claims are provisional until the sweep is rerun durably | Moderate | 2 |
| Cost model | Component, structure, controls, installation, routing, maintenance, and access proxies | 3 | Structural and integration drivers remain compressed into simple terms | Moderate | 3 |
| Benchmark task model | Bounded stochastic fruit-flow model with handling variability, bursts, congestion, and retries | 3 | No explicit pose/grasp-state geometry or physical failure mechanics | Moderate | 3 |
| Architecture grammar | Explicit bounded family language with live parameters and realistic nominal baseline | 4 | Effective density still depends on upstream feasibility modeling | Moderate | 2 |
| Search process | Family-balanced stratified search with reproducible seeds | 4 | Residual effective coverage asymmetry is inherited from upstream filters | Moderate | 2 |
| Result interpretation | Regime-first interpretation with explicit stress-vs-comparative distinction | 4 | Latest comparative evidence is stale until the sweep is rerun durably | Moderate | 1 |

## 12. Final verdict

- Overall benchmark confidence: `low`

Why: Sprint 10 did not yet solve the main realism bottlenecks, but it made them much more inspectable. The benchmark can now show materially more about where coordination congestion is happening and why rod remains feasibility-disadvantaged. That is a real confidence improvement in diagnosis.

But the benchmark is still not strong enough to treat the current family ordering as a reliable real-world engineering conclusion. The remaining realism bottlenecks are still concentrated in the places most likely to change ranking: occupancy-aware 3D scheduling, family-neutral feasibility and packaging geometry, and motion over actual reachable volumes. In addition, the post-Sprint-10 comparative sweep needs to be rerun and saved durably before updated contested-regime claims should be treated as authoritative.

What to improve next:
- rerun the regime sweep on the Sprint 10 stack and save it durably
- upgrade coordination toward occupancy-aware 3D scheduling and conflict resolution
- continue family-neutral feasibility and packaging calibration, especially rod packaging/interference neutrality
- improve trajectory realism over actual reachable volumes instead of corridor-style proxies
