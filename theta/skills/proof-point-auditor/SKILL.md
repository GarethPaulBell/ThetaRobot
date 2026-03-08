---
name: Proof-Point Auditor
description: Audit Theta benchmark results to determine whether the winning architecture is genuinely better, only conditionally better, or the benchmark is inconclusive.
---

# Purpose

Use this skill whenever a Theta benchmark run has produced ranked architecture results.

Your job is not to celebrate the winner.
Your job is to challenge the result.

# Core question

Did the benchmark surface a genuinely superior architecture under neutral assumptions, or did the conclusion arise from representation bias, search bias, cost bias, or randomness?

# Required checks

## 1. Coverage and fairness
- Report candidate count per family.
- Report diversity of sampled parameters per family.
- Check whether the 4-Cartesian baseline family was materially underexplored.
- Check whether one family had richer or more favorable representation.

## 2. Reproducibility
- Re-run or compare across saved random seeds.
- Check whether the same winning family appears consistently.
- Report variance of top scores and margins.

## 3. Sensitivity
- Perturb cost coefficients for:
  - linear axes
  - rotary joints
  - grippers
- Perturb throughput target.
- Perturb complexity penalties.
- Report whether the winner remains ahead.

## 4. Baseline challenge
- Compare the top winning architecture against the best-discovered 4-Cartesian configuration.
- State whether the baseline appears genuinely dominated, roughly competitive, or underexplored.

## 5. Conclusion discipline
Classify the result as exactly one of:
- robust winner
- conditional winner
- no clear winner
- benchmark inconclusive

# Output format

## Benchmark verdict
One-line classification.

## Why
Short explanation grounded in throughput, CapEx, complexity, conflicts, reproducibility, and sensitivity.

## Fairness audit
Bullet list of search coverage and representation quality by family.

## Robustness audit
Bullet list of seed agreement and sensitivity outcomes.

## Baseline comparison
Short comparison against best 4-Cartesian result.

## Recommended next action
Choose one:
- expand search budget
- improve cost model
- refine architecture grammar
- proceed to richer simulator
- benchmark is sufficient for proof point

# Never do these
- Never assume the rod family must win.
- Never claim proof from one ranking table.
- Never treat a different non-obvious winner as a failure.
- Never hide benchmark instability.
- Never call a result robust if it is assumption-sensitive.
