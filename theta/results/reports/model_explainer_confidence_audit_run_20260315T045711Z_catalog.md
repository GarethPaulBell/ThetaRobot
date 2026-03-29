# Theta Model-Explainer Confidence Audit

Audit date: `2026-03-15`
Authoritative benchmark run: `20260315T045711Z`
Scope: current code in `theta_core/*.py`, `evals/*.py`, benchmark configs, active genotype files, and the latest saved run artifacts.

## 1. Executive summary

Overall benchmark confidence is now `medium` for the narrower question the code is actually answering: ranking the enabled genotype catalog under the current proxy motion and coordination stack. The biggest audit blockers from the earlier Phase 4 state have been reduced materially. The benchmark now declares itself as a `genotype_catalog` benchmark, runs at `3.0 fruit/s` demand and target, and the rod family is no longer screened out before deeper evaluation.

The remaining caveat is scope. This is not medium confidence in the full machine design space. It is medium confidence in the current 15-machine catalog comparison. The benchmark still uses direct-corridor trajectory estimates and heuristic coordination, so it should not yet be read as a final architecture-proof result beyond the enabled catalog.

Top 3 remaining improvements:
- replace direct-corridor-only motion with richer occupied-space trajectory alternatives
- deepen coordination from heuristic reservations toward explicit 4D occupancy
- make geometry-backed cost and footprint modeling less dependent on family-level proxy simplifications

## 2. What changed from the prior low-confidence state

- The benchmark is now explicitly framed as a catalog benchmark in config and reports, which removes the previous ambiguity between a sampled search and a curated replay.
- The active catalog is balanced at `5` genotypes per family, and the runner validates that balance.
- The reachability screen now uses geometry-backed feasibility for genotype-backed machines before falling back to the legacy proxy path.
- The rod family now has feasible representation in the authoritative run: `5` unique feasible rod genotypes across the enabled set.
- The main benchmark target is now `3.0 fruit/s`, with higher-rate scenarios treated as stress tests rather than the base claim.

## 3. Current benchmark confidence

Confidence is `medium` for the enabled genotype catalog.

Why:
- the benchmark claim now matches the implementation
- all three families are represented feasibly in the active run
- the main comparison is no longer centered on the previously unreachable `8.0 fruit/s`
- winner stability is strong across seeds and mild perturbations inside this catalog

Why not higher:
- the base regime is still `contested_but_subtarget`, with top-10 mean attainment around `0.59`
- motion remains `direct_corridor` only
- coordination is still heuristic rather than fully occupancy-resolved
- cost and physical burden are still partly family-proxy models

## 4. Result interpretation

The current result supports a bounded conclusion: inside the active 15-machine genotype catalog, gantry variants are the strongest performers, with `gantry_dense_heads` finishing first in the authoritative run and `gantry_multi_head` remaining stable across all five seeds.

The benchmark does not prove that gantry is globally best across the full design space. It does show that, under the current catalog and proxy stack, gantry beats both the nominal Cartesian baseline and the currently enabled rod catalog while rods remain genuinely competitive enough to be observed rather than screened out.

## 5. Remaining model weaknesses

- Inner loop: still a kinodynamic proxy around representative transfers, not a true task-conditioned trajectory optimizer.
- Middle loop: still uses reservation and conflict heuristics, not explicit 4D occupancy of literal swept geometry.
- Cost model: still uses transparent but simplified component-count pricing rather than geometry- and load-driven sizing.
- Geometry-backed feasibility: materially improved, but some physical burden terms are still compressed into simplified footprint and envelope rules.

## 6. Final verdict

Overall benchmark confidence: `medium`

Why: the benchmark is now honest about being a genotype-catalog comparison, the active catalog is balanced, the rod family now survives feasibility, and the main target is materially closer to the achieved operating regime. That is enough to move the audit out of `low`, but not enough yet to claim high-confidence design-space conclusions.
