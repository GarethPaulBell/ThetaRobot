# Theta project instructions

Purpose
Build a neutral benchmark to test whether Theta can rank machine architectures for a pick-and-place task without human steering.

Canonical Theta definition
Theta is a three-loop optimisation system for automated manipulation machines:
1. Inner loop: trajectory optimisation between admissible start and end volumes.
2. Middle loop: coordination of movers and effectors to produce non-conflicting trajectories.
3. Outer loop: architecture optimisation for the best throughput vs capital cost trade-off.

Primary proof point
Given a bounded architecture language and neutral benchmark assumptions, can Theta rank a rod-based concept above the naive 4-Cartesian-arm baseline if the rod concept is genuinely better?

Critical invariants
- Do not hard-code preference for any architecture family.
- Treat "rod wins", "Cartesian wins", or "some other family wins" as equally valid outcomes.
- Never claim proof from a single run.
- Every benchmark result must be accompanied by:
  - search coverage by family
  - reproducibility across seeds
  - sensitivity to cost and throughput assumptions
  - explicit result classification
- Keep representation fidelity roughly symmetric across families.
- Keep cost abstractions roughly symmetric across families unless a sensitivity test is intentionally varying them.
- Save benchmark version, config, and random seed for every run.
- If assumptions change, bump benchmark version and report the delta.

Allowed benchmark result labels
- robust winner
- conditional winner
- no clear winner
- benchmark inconclusive

Engineering rules
- Prefer simple, inspectable models over high-fidelity black boxes.
- Keep the trajectory estimator fast enough for large architecture sweeps.
- Cache repeated trajectory evaluations.
- Keep architecture search bounded by the defined grammar.
- Store all evaluated architectures and their metrics.

Reporting rules
- Distinguish raw metrics from scalar score.
- Report top candidates per family, not only the global winner.
- Always include why the winner won:
  throughput, CapEx, complexity, and conflicts.
- Explicitly report whether the 4-Cartesian baseline appears underexplored.
