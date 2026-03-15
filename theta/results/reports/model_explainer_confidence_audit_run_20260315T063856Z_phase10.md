# Theta Benchmark Confidence Audit

## 1. Executive summary

Overall benchmark confidence is **medium-high** for the narrow claim Theta now makes: a balanced, explicit **genotype catalog benchmark** over the enabled 15-machine set. The active ranking path is now native end-to-end in practice: the March 15, 2026 run `20260315T063856Z` reports `native_mode_fraction_all = 1.0`, all Phase 10 runtime budgets passed, and deterministic replay, trajectory replay, occupancy conflict trace, and failure-case replay artifacts were all exported.

The biggest remaining ranking-distortion risks are no longer family-level proxy bias. They are: a residual mismatch between native reachability gating and inner-loop trajectory feasibility, a very small deterministic task bank that can underrepresent scene diversity, and a still-simplified CapEx / complexity model. The strongest evidence of the first issue is the exported failure replay for `baseline_gantry_multi_head`, which is rejected at reachability on `footprint_exceeds_limit` even though the same replay artifact shows native task trajectories can still be planned for its sampled tasks.

Top 3 improvements:
- align the native reachability / footprint gate with the native planner so candidates are not screened out by a stricter precheck than the downstream planner
- expand the native task bank beyond the current tiny deterministic sample so coordination and throughput are tested on richer pick/place variation
- replace the remaining surrogate score terms, especially CapEx and operational complexity, with more architecture-specific models

## 2. Benchmark task model

Theta models fruit-like spheres over an explicit linear-lane workspace with defined pick/place regions, handling variability, bursty arrivals, place congestion, and retry/skip behavior. The operative benchmark regime is now explicit and consistent: arrival rate is `3.0 fruit/s`, throughput target is `3.0 fruit/s`, and the current run is classified as `contested_but_subtarget` rather than an unreachable stretch target.

What is omitted relative to a richer physical task model is still substantial: no full scene mesh, no explicit obstacle field in the active benchmark task, no closed-loop sensing uncertainty, and only a small deterministic task sample for native planning. The task model is now honest and much more inspectable than before, but it is still benchmark-grade rather than plant-grade.

Confidence: **4 / 5**. The represented task is coherent and internally legible, but task diversity is still thin.

## 3. Architecture grammar

The active architecture set is no longer pretending to be a broad search. `task_model.yaml` explicitly sets `benchmark_mode: genotype_catalog`, and the enabled catalog is balanced at `5` cartesian, `5` gantry, and `5` rod genotypes. The benchmark claim is therefore appropriately narrowed to "which enabled genotype wins this catalog benchmark" rather than "which family is globally best."

This is a major confidence gain. The audit no longer has to compensate for ambiguous outer-loop framing. The only remaining caveat is that the catalog itself is still hand-authored and modest in size, so conclusions do not generalize automatically outside the enabled set.

Confidence: **4 / 5**. Good benchmark grammar for a catalog benchmark, not a full design-space grammar.

## 4. Reachability / feasibility screen

Reachability is now native-task-conditioned for genotype-backed candidates, which is a substantial improvement over the older family proxy gate. The screen uses literal machine geometry, sampled pick/place tasks, and native access ratios before deeper evaluation. This removed the earlier "zero-feasible rod family" failure mode.

The remaining weakness is consistency. The exported failure replay for `s11_g007_baseline_gantry_multi_head` shows the reachability gate rejecting the machine for `footprint_exceeds_limit`, while the same replay artifact includes feasible native trajectory plans for the sampled tasks. That means the precheck can still be stricter than the inner loop it is supposed to protect. This is a real ranking-risk term, because a candidate can lose before the richer native path gets a chance to score it.

Confidence: **3 / 5**. Much better than before, but the gate/planner mismatch keeps this below high confidence.

## 5. Inner-loop trajectory model

The inner loop is now genuinely native for genotype candidates. Theta instantiates a machine runtime, samples tasks, generates explicit path topologies, time-parameterizes them, enforces kinodynamic limits, and saves serialized trajectory segments in the debug replay. The winner replay shows explicit `arc_detour` segments for `rod_fixedpoint_widearc`, and the failure replay shows explicit `brake_and_yield` segments for the gantry candidate.

This is still not a full optimal-control planner. There is no global obstacle-aware mesh planning, no replanning under execution uncertainty, and no industrial solver stack. But it has crossed the important boundary from scalar transfer proxy to explicit candidate trajectories.

Confidence: **4 / 5**. Strong benchmark-grade planner, not yet production motion planning.

## 6. Middle-loop coordination model

Coordination is now occupancy-backed rather than purely heuristic. The benchmark uses indexed reservation windows, conflict queries, resolution counts, and exported occupancy conflict traces. The March 15 run exposes `occupancy_query_count_mean = 92.6` and `conflict_resolution_count_mean = 100.685714`, and the winner trace shows concrete corridor-blocking events with release delays.

This is a meaningful upgrade. The remaining limitations are that tasks are still drawn from a tiny deterministic bank, conflict resolution remains a benchmark heuristic rather than a full scheduler, and there is no deadlock-proof multi-agent optimizer. Still, this is no longer a hidden proxy layer.

Confidence: **4 / 5**. Credible benchmark coordination, but not a full scheduling system.

## 7. Cost model

CapEx and complexity are still the weakest submodels. Phase 10 is explicit about that: `remaining_surrogate_terms = ['capex_weight', 'complexity_weight']`, and the benchmark now reports a `simplified_surrogate_term_fraction = 0.285714`. The cost model still uses component proxies and aggregate complexity weights rather than full BOM, controls, commissioning, serviceability, maintenance, and integration economics.

This matters because the active winner margins are large enough to be meaningful, but a truly production-grade deployment decision would still need much richer economics. The good news is that these are now isolated surrogate terms rather than hidden family-wide ranking machinery.

Confidence: **2 / 5**. Honest proxy, but still a proxy.

## 8. Scoring model

The scoring model is now much healthier. The primary target is `3.0 fruit/s`, the active run is in a contested regime instead of a wildly unreachable one, and the current winner achieves about `0.756` of target. That is still subtarget, but it is close enough that the benchmark is comparing materially different operating behavior rather than different ways of failing catastrophically.

The remaining scoring caveat is that two score terms are still surrogate-based, and the target is still not fully met. Even so, this section has improved from a major blocker to a manageable caveat.

Confidence: **4 / 5**. The target regime is now plausible enough for comparative benchmarking.

## 9. Search process

The search process is now explicit, balanced, and truthful. `benchmark_runner.py` instantiates explicit genotypes, `theta_core/search.py` evaluates those explicit candidates, and the catalog coverage summary shows balanced enabled counts with minimum feasible representation satisfied. The active benchmark is therefore a catalog evaluation, not an underspecified search.

The winner is now robust in the benchmark's own terms. In run `20260315T063856Z`, the dominant winner is `rod_link_grabber_array`, specifically `rod_fixedpoint_widearc`, with `winner_family_agreement_fraction = 1.0` and no winner flips under the mild sensitivity scenarios that are currently implemented.

Confidence: **4 / 5**. Strong for a catalog benchmark, not intended to support design-space claims beyond the enabled set.

## 10. Result interpretation

The current result proves that, within the enabled 15-machine genotype catalog and this represented task regime, the rod candidate `rod_fixedpoint_widearc` is the most credible winner. This is a meaningful change from the earlier audit state, where whole families could be excluded by the screening logic and the benchmark target itself was badly chosen.

It does **not** prove that rod-link arrays are globally superior across the full architecture design space or across production deployment conditions. The benchmark is now strong enough to support a narrower engineering statement: "in this balanced, end-to-end native catalog benchmark, rod_fixedpoint_widearc wins robustly."

Confidence: **4 / 5**. The interpretation is now appropriately scoped and mostly supported by the implementation.

## 11. Production hardening

Phase 10 materially improved benchmark legibility. All declared runtime budgets passed in the authoritative run: max candidate runtime `0.214899 s` against a `1.0 s` budget, benchmark runtime `10.504973 s` against a `60.0 s` budget, and sensitivity runtime `0.105537 s` against a `5.0 s` budget. No runtime-budget downgrade was applied. Replay artifacts are real, not just promised: winner replay manifest, winner trajectory replay, occupancy conflict trace, and failure-case replay all exist in the run debug directory.

The audit can now truthfully say the run is reproducible and inspectable. The one caution is that inspectability exposed a real modeling inconsistency in the reachability gate, which is exactly what these artifacts are supposed to surface.

Confidence: **4 / 5**. Phase 10 achieved its main goal.

## 12. Confidence table

| Model | Current approach | Confidence (1-5) | Main bias risk | Likely ranking impact | Upgrade priority |
|---|---|---:|---|---|---:|
| Task model | Explicit catalog benchmark task with native sampled tasks and flow effects | 4 | task bank is small and deterministic | medium | 3 |
| Architecture grammar | Balanced 15-genotype catalog with explicit scope narrowing | 4 | catalog may not represent wider design space | medium | 3 |
| Reachability | Native task-conditioned geometry screen | 3 | precheck can reject machines that the planner can still route | high | 1 |
| Trajectory model | Native topology planner with kinodynamic checks and serialized segments | 4 | no full obstacle-aware optimal control or replanning | medium | 2 |
| Coordination | Occupancy-backed indexed reservations with exported conflict trace | 4 | heuristic conflict negotiation over small task bank | medium | 2 |
| Cost model | Component and complexity surrogates | 2 | family-specific hidden costs still omitted | medium-high | 1 |
| Scoring model | Contested `3.0 fruit/s` target with explicit surrogate disclosure | 4 | still partially subtarget and partly surrogate-based | medium | 2 |
| Search process | Explicit candidate catalog evaluation, fully native in active run | 4 | no inference beyond enabled catalog | medium | 3 |
| Production hardening | Budget reporting, replay manifests, conflict trace, failure replay | 4 | artifacts expose but do not fix residual model mismatch | low | 2 |

## 13. Final verdict

Overall benchmark confidence: **medium-high**

Why: the active benchmark path is now end-to-end native in the authoritative run, balanced across families, reproducible from saved artifacts, and explicit about its remaining surrogate terms. The earlier low-confidence blockers, especially ambiguous search framing and family-level screening asymmetry, have been removed. The benchmark is now good enough to support a robust winner claim for the enabled genotype catalog.

What to improve next:
- make reachability and inner-loop planning use the same effective footprint / access contract so precheck cannot veto a machine that the planner can actually service
- enlarge the native task bank and scene variability so coordination and throughput are tested against broader operating conditions
- replace the remaining CapEx and complexity surrogates with more architecture-specific deployment economics
