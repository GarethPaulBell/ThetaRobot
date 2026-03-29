from __future__ import annotations

from theta_mvp.api.schemas.trust_block import AssumptionsBlock, ScopeBlock
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics
from theta_mvp.search_engine.constraints import CandidateConstraints

_FIXED_ASSUMPTIONS = [
    "Single-shift operation (one 8-hour production window per day).",
    "No conveyor, AGV, or upstream buffer integration modelled.",
    "Payload dimensions are uniform across all picks within the scenario.",
    "Cell layout is fixed; no dynamic replanning of robot placement.",
    "CapEx estimate uses benchmark cost model v1.0; actual vendor quotes may differ by +/-20%.",
]

_IN_SCOPE = [
    "Pick-and-place with fixed payload mass and dimensions within supplied range.",
    "Single-station, bounded workspace with defined pick and place zones.",
    "Throughput targets between 600 pph and 7200 pph.",
]

_OUT_OF_SCOPE = [
    "Deformable or fragile payload handling.",
    "Multi-station or conveyor-integrated layouts.",
    "Collaborative robot (cobot) families.",
    "SCARA configurations (not modelled in v1.0).",
]


def _score_gap(shortlist: list[CandidateMetrics]) -> float:
    if len(shortlist) < 2:
        return 0.0
    return shortlist[0].weighted_score - shortlist[1].weighted_score


def build_assumptions_block(
    shortlist: list[CandidateMetrics],
    constraints: CandidateConstraints,
) -> AssumptionsBlock:
    score_gap = _score_gap(shortlist)
    capex_ratio = (
        shortlist[0].capex_estimated / constraints.max_capex_usd if shortlist else float("inf")
    )
    if shortlist and score_gap >= 0.10 and capex_ratio < 0.80:
        level = "high"
        rationale = (
            "The top-ranked architecture has a clear score lead and meaningful budget headroom "
            "under the current benchmark assumptions."
        )
    elif shortlist and (score_gap >= 0.05 or capex_ratio < 0.90):
        level = "medium"
        rationale = (
            "The recommendation is directionally stable, but the margin or budget headroom is not "
            "wide enough to treat the output as procurement-ready without review."
        )
    else:
        level = "low"
        rationale = (
            "The leading option is weakly separated or near the budget ceiling, so the result "
            "should be treated as advisory pending further validation."
        )
    advisory_conditions = [
        "Use as advisory only when the task involves conveyors, multiple stations, or fragile payloads.",
        "Review vendor quotes before commitment when the preferred option is near the budget ceiling.",
    ]
    if len(shortlist) < 2:
        advisory_conditions.append(
            "Only one shortlist candidate was available, so rank separation could not be validated."
        )
    return AssumptionsBlock(
        fixed_assumptions=_FIXED_ASSUMPTIONS,
        confidence_level=level,
        confidence_rationale=rationale,
        advisory_conditions=advisory_conditions,
    )


def build_scope_block() -> ScopeBlock:
    return ScopeBlock(
        in_scope_task_classes=_IN_SCOPE,
        out_of_scope_task_classes=_OUT_OF_SCOPE,
        out_of_scope_rationale=(
            "v1.0 benchmark covers fixed-payload pick-and-place only. Scenarios outside this class "
            "have not been validated and should not be used for procurement decisions."
        ),
    )
