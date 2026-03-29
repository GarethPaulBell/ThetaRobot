from __future__ import annotations

from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics


def _is_dominated(candidate: CandidateMetrics, others: list[CandidateMetrics]) -> bool:
    for other in others:
        if other.candidate_id == candidate.candidate_id:
            continue
        if (
            other.throughput_pph >= candidate.throughput_pph
            and other.capex_estimated <= candidate.capex_estimated
            and (
                other.throughput_pph > candidate.throughput_pph
                or other.capex_estimated < candidate.capex_estimated
            )
        ):
            return True
    return False


def _rank_key(candidate: CandidateMetrics) -> tuple[float, float, float, str]:
    return (-candidate.weighted_score, candidate.capex_estimated, -candidate.throughput_pph, candidate.candidate_id)


def select_shortlist(
    scored: list[CandidateMetrics],
    max_candidates: int = 3,
) -> list[CandidateMetrics]:
    """
    Returns up to max_candidates from the Pareto-optimal set of (throughput, -capex).
    If the Pareto front has > max_candidates members, select by weighted_score descending.
    If the Pareto front has fewer than 2 members, backfill from next-highest weighted_score
    until min(2, len(scored)) are returned.
    Result is always sorted by weighted_score descending (rank 1 first).
    """
    if not scored:
        return []

    pareto_front = [candidate for candidate in scored if not _is_dominated(candidate, scored)]
    pareto_front = sorted(pareto_front, key=_rank_key)

    if len(pareto_front) > max_candidates:
        selected = pareto_front[:max_candidates]
    else:
        selected = list(pareto_front)

    minimum_count = min(2, len(scored))
    if len(selected) < minimum_count:
        selected_ids = {candidate.candidate_id for candidate in selected}
        for candidate in sorted(scored, key=_rank_key):
            if candidate.candidate_id in selected_ids:
                continue
            selected.append(candidate)
            selected_ids.add(candidate.candidate_id)
            if len(selected) >= minimum_count:
                break

    return sorted(selected, key=_rank_key)
