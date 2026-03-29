from __future__ import annotations

from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics

DECISION_MARGIN_THRESHOLD: float = 0.08
CAPEX_HEADROOM_FRACTION: float = 0.92


def weighted_score_gap(shortlist: list[CandidateMetrics]) -> float:
    if len(shortlist) < 2:
        return 0.0
    return shortlist[0].weighted_score - shortlist[1].weighted_score


def evaluate_decision_strength(
    shortlist: list[CandidateMetrics],
    max_capex_usd: float,
    confidence_level: str,
) -> str:
    if len(shortlist) < 2:
        return "needs-more-study"
    margin = weighted_score_gap(shortlist)
    capex_ok = shortlist[0].capex_estimated <= CAPEX_HEADROOM_FRACTION * max_capex_usd
    if margin >= DECISION_MARGIN_THRESHOLD and capex_ok and confidence_level != "low":
        return "decision-ready"
    return "needs-more-study"
