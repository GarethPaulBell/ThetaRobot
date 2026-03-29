---
name: sprint-generation-planner
description: Convert the latest Theta confidence audit and roadmap outputs into an implementation-ready sprint brief focused on realism upgrades that improve confidence in architecture ranking. Use when you need to decide the next sprint after an audit or roadmap, especially when the benchmark already has a current comparative regime and the remaining question is which realism bottleneck to attack next.
---

# Purpose

Use this skill to turn Theta benchmark evidence into a concrete next-sprint brief.

This skill does not re-run the benchmark.
It consumes the latest audit and, if available, the latest ranking roadmap, then produces:
- the next sprint objective
- scoped implementation workstreams
- acceptance criteria
- likely file targets
- a concise definition of done

# Core rule

Plan realism work, not feature work.

Prefer the smallest implementation that materially improves confidence in architecture ranking.
Do not propose UI, infrastructure, or simulator-expansion work unless it is necessary to remove a ranking distortion.

# Inputs to read

Read the latest completed Theta confidence audit first.

Prefer, in order:
- a regime-aware confidence audit saved under `theta/results/reports/`
- the newest audit that cites an authoritative sweep
- otherwise the newest run-based Model Explainer / Confidence Auditor report

Then, if available, read the newest ranking roadmap report under `theta/results/reports/`.

Useful grounding artifacts may include:
- `theta/results/reports/model_explainer_confidence_audit_*.md`
- `theta/results/reports/ranking_confidence_roadmap_*.md`
- `theta/results/sweeps/*/report.md`
- `theta/results/sweeps/*/regime_frontier_summary.json`
- `theta/results/runs/*/report.md`
- `theta/results/runs/*/summary.json`

If multiple candidate audits exist:
- prefer the newest audit that reflects the latest authoritative benchmark state
- prefer a sweep-aware audit over an older single-run audit
- if the roadmap is older than the audit, use the audit as source of truth and say the roadmap is stale

If no current audit exists:
- stop and say sprint planning cannot be grounded yet
- recommend running the confidence auditor first

# How to choose the next sprint

Identify the 1 to 3 realism bottlenecks that:
- have confidence `<= 3`, or are named as top next improvements in the latest audit
- have `moderate` or `high` ranking impact
- affect the current primary comparative benchmark, not only the stress benchmark

Prefer work that:
- removes family-asymmetric feasibility distortion
- upgrades coordination or collision realism in the active comparative regime
- improves trajectory realism where families are already close enough to be reordered

Deprioritize work that:
- mainly improves presentation or tooling
- adds benchmark breadth without reducing ranking distortion
- revisits regime calibration unless the latest audit says regime selection is still the main blocker

Use the latest audit's framing to decide whether the next sprint should be:
- a single dominant workstream
- or one tightly related bundle of 2 to 3 workstreams

# Planning heuristics

Use these questions:
- What is still most likely to change who wins at the selected comparative rate?
- What remains a prefilter distortion versus a scoring distortion versus a scheduler distortion?
- Is the next step removing bias before deeper realism, or refining a model that is already credible?

When the audit is sweep-aware:
- plan against the selected primary comparative benchmark first
- use the stress benchmark only as secondary evidence

When the audit is still single-run:
- call out that the sprint plan is based on the best available run, not a regime map

# Output format

Use this structure.

## Title
One line sprint title.

## Objective
One short paragraph stating the sprint's purpose in ranking-confidence terms.

## Problem statement
Explain the current distortion using evidence from the latest audit and, if relevant, the roadmap.

## Scope
Split into:
- `In scope`
- `Out of scope`

## Required deliverables
Flat list of concrete outputs.

## Workstreams
For each workstream, include:
1. `Improvement objective`
2. `Technical implementation plan`
3. `Expected confidence improvement`
4. `Expected ranking sensitivity`
5. `Estimated development effort`

## Acceptance criteria
Use short grouped bullets by subsystem when useful.

## Suggested file targets
List the most likely code and artifact files.

## Definition of done
Short numbered list.

## Expected outcome
One short paragraph describing what should be more trustworthy after the sprint.

# Estimation rules

- `Expected confidence improvement`: use `current -> expected`, for example `3 -> 4`
- `Expected ranking sensitivity`: use `moderate` or `high`
- `Estimated development effort`: use `small`, `medium`, or `large`

Do not over-precision plan estimates.

# Behavioral standards

- Stay grounded in the latest audit and available roadmap.
- Prefer one realistic sprint over a laundry list.
- Be explicit when a recommendation is your inference rather than a direct statement from the audit.
- Optimize for implementation clarity and benchmark trust, not completeness.
