---
name: ranking-confidence-roadmap
description: Read the latest Theta Model Explainer / Confidence Auditor report and turn its low-confidence, ranking-sensitive findings into a prioritized realism-improvement roadmap. Use when you need to decide which benchmark submodels to improve next to increase confidence in architecture ranking, especially after a confidence audit has identified weak proxies or ranking-distorting simplifications.
---

# Purpose

Use this skill to convert the latest confidence audit into a concrete implementation roadmap.

This skill does not re-audit the benchmark from scratch.
It consumes the latest completed Model Explainer / Confidence Auditor report and answers:
- which weak models are most dangerous to the ranking
- which realism improvements should be done first
- how to group that work into practical sprints

# Core rule

Optimize for ranking trust, not feature breadth.

Do not propose work just because it would make the simulator richer.
Only propose improvements that materially increase confidence that the architecture ordering is real.

# Inputs to read

Read the latest completed Model Explainer / Confidence Auditor report first.

Look for it in likely locations such as:
- `theta/results/runs/*/report.md`
- the latest benchmark run folder
- any saved markdown auditor output produced from `$model-explainer-confidence-auditor`

If multiple candidate reports exist:
- prefer the newest report that includes a confidence table or equivalent model-by-model confidence assessment
- prefer a completed auditor report over raw benchmark output
- if the newest run has no confidence audit, use the newest available confidence audit and say so explicitly

If no audit report exists yet:
- stop and say the roadmap cannot be grounded yet
- recommend running `$model-explainer-confidence-auditor` first
- do not invent confidence scores from raw code inspection unless the user explicitly asks for a fresh audit

# Selection filter

From the report, extract every model or submodel with:
- confidence `<= 3`
- ranking impact of `moderate` or `high`

Ignore:
- confidence `4` or `5`
- low-impact gaps
- feature requests unrelated to realism or ranking trust
- generic tooling, visualization, or UX improvements unless they directly reduce model distortion

If several report lines point to the same missing realism term, merge them into one roadmap item only when the implementation work is genuinely shared.

# Priority calculation

Rank candidate improvements with:

`priority = ranking_impact x (5 - confidence)`

Use this impact mapping unless the report already provides a numeric impact score:
- `high = 3`
- `moderate = 2`

Sort by:
1. highest priority
2. lower confidence
3. higher ranking impact
4. broader cross-model realism benefit

Do not inflate priority for work that is merely interesting.

# How to translate findings into work

For each selected item:
- identify the main missing realism term
- explain how that gap could distort architecture ranking
- propose the smallest implementation that materially improves realism
- prefer inspectable model upgrades over heavy infrastructure
- keep improvements benchmark-oriented rather than open-ended simulator expansion

Good roadmap items usually look like:
- adding a more realistic coordination blocking model
- replacing family-asymmetric feasibility heuristics
- upgrading trajectory timing from crude distance proxies to constrained region-to-region estimates
- adding omitted cost terms that systematically favor one family
- modeling utilization, waiting, or conflict effects that can reorder architectures

Avoid roadmap items like:
- dashboard improvements
- broader search space expansion unrelated to realism
- new benchmark features with no clear ranking-confidence benefit
- code cleanup with no model-quality effect
- performance work unless it is necessary to enable a realism upgrade

# Output format

Use this structure.

## Roadmap summary
One short paragraph stating:
- which report was used
- how many candidate models passed the filter
- which 1 to 3 upgrades dominate ranking-confidence improvement

## Prioritized roadmap
Present items in descending priority.

For each item, include exactly:
1. `Improvement objective`
2. `Technical implementation plan`
3. `Expected confidence improvement`
4. `Expected ranking sensitivity`
5. `Estimated development effort`
6. `Recommended sprint grouping`

Also include:
- `Current model(s)` affected
- `Priority score`
- one short explanation of why this item can change architecture ranking confidence

## Excluded items
List any low-confidence findings you intentionally did not include because they were low impact or not tied to model realism.

# Estimation rules

Use concise, decision-oriented estimates.

- `Expected confidence improvement`: express as `current -> expected`, for example `2 -> 4`
- `Expected ranking sensitivity`: use `moderate` or `high`, with one sentence on what ranking mechanism could change
- `Estimated development effort`: use `small`, `medium`, or `large`
- `Recommended sprint grouping`: use practical batches such as `Sprint 1`, `Sprint 2`, `Sprint 3`

Front-load items that:
- remove family-asymmetric simplifications
- fix weak proxies in the inner or middle loop
- add realism to cost terms that can reorder rankings

Push later items that:
- mainly refine already-credible models
- improve realism but are unlikely to move ordering
- depend on earlier infrastructure

# Behavioral standards

- Stay grounded in the audit report's stated confidence and ranking impact.
- Be explicit when a recommendation is an inference from the report rather than directly stated.
- Prefer the minimum upgrade that can materially improve ranking trust.
- Focus on architecture-ranking realism, not benchmark prestige.
- If the report is too vague to define implementation work, say that and identify the missing detail.
