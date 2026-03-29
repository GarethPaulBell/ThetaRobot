from __future__ import annotations

from dataclasses import dataclass

from evals.regime_mapping import classify_regime_point
from evals.sensitivity_runner import summarize_sensitivity

from theta_mvp.api.schemas.evaluation_config import ScoringWeights, SensitivitySpec
from theta_mvp.scoring_and_ranking.pareto_front import select_shortlist
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics
from theta_mvp.search_engine.constraints import CandidateConstraints


@dataclass
class FailureMode:
    description: str
    inversion_condition: str
    severity: str


def _severity_from_regime(classification: dict) -> str:
    if classification.get("failed") or classification.get("inverted"):
        return "critical"
    if classification.get("degraded"):
        return "moderate"
    return "low"


def _reweighted_candidate(
    candidate: CandidateMetrics,
    *,
    scoring_weights: ScoringWeights,
    throughput_target_per_s: float,
    constraints: CandidateConstraints,
) -> CandidateMetrics:
    throughput_attainment = candidate.throughput_pph / max(1e-9, throughput_target_per_s * 3600.0)
    capex_fraction = candidate.capex_estimated / max(constraints.max_capex_usd, 1e-9)
    footprint_fraction = candidate.footprint_m2 / max(constraints.max_footprint_m2, 1e-9)
    weighted_score = (
        scoring_weights.throughput_importance * throughput_attainment
        - scoring_weights.cost_importance * capex_fraction
        - scoring_weights.footprint_importance * footprint_fraction
    )
    return CandidateMetrics(
        candidate_id=candidate.candidate_id,
        genotype_id=candidate.genotype_id,
        family=candidate.family,
        throughput_pph=candidate.throughput_pph,
        capex_estimated=candidate.capex_estimated,
        utilisation_pct=candidate.utilisation_pct,
        footprint_m2=candidate.footprint_m2,
        weighted_score=weighted_score,
    )


def identify_failure_modes(
    candidate: CandidateMetrics,
    shortlist: list[CandidateMetrics],
    sensitivity_spec: SensitivitySpec,
    constraints: CandidateConstraints,
    scoring_weights: ScoringWeights,
) -> list[FailureMode]:
    """
    Runs lightweight perturbation checks on the candidate's metrics.
    """
    failure_modes: list[FailureMode] = []
    summarize_sensitivity([])

    candidate_ids_on_front = {item.candidate_id for item in shortlist}
    perturbed_target_per_s = constraints.throughput_target_per_s * (
        1.0 - sensitivity_spec.payload_variance_pct / 100.0
    )
    perturbed_pool = [
        _reweighted_candidate(
            item,
            scoring_weights=scoring_weights,
            throughput_target_per_s=perturbed_target_per_s,
            constraints=constraints,
        )
        for item in shortlist
    ]
    perturbed_shortlist = select_shortlist(perturbed_pool, max_candidates=max(3, len(shortlist)))
    perturbed_front_ids = {item.candidate_id for item in perturbed_shortlist}
    if candidate.candidate_id in candidate_ids_on_front and candidate.candidate_id not in perturbed_front_ids:
        winner = perturbed_shortlist[0] if perturbed_shortlist else perturbed_pool[0]
        baseline_identity = {
            "candidate_id": candidate.candidate_id,
            "genotype_id": candidate.genotype_id,
            "family": candidate.family,
        }
        baseline_point = {
            "winner": baseline_identity,
            "baseline_candidate": {
                "feasible_seed_fraction": 1.0,
                "score_mean": candidate.weighted_score,
                "attainment_ratio_mean": candidate.throughput_pph / max(1e-9, constraints.throughput_target_per_s * 3600.0),
                "waiting_time_s_mean": 0.0,
                "conflict_penalty_mean": 0.0,
                "execution_failure_event_fraction_mean": 0.0,
            },
        }
        perturbed_candidate = next(item for item in perturbed_pool if item.candidate_id == candidate.candidate_id)
        point = {
            "winner": {
                "candidate_id": winner.candidate_id,
                "genotype_id": winner.genotype_id,
                "family": winner.family,
            },
            "baseline_candidate": {
                "feasible_seed_fraction": 1.0 if perturbed_candidate.throughput_pph > 0.0 else 0.0,
                "score_mean": perturbed_candidate.weighted_score,
                "attainment_ratio_mean": perturbed_candidate.throughput_pph
                / max(1e-9, constraints.throughput_target_per_s * 3600.0),
                "waiting_time_s_mean": 0.0,
                "conflict_penalty_mean": 0.0,
                "execution_failure_event_fraction_mean": 0.0,
            },
        }
        classification = classify_regime_point(
            point=point,
            baseline_point=baseline_point,
            baseline_identity=baseline_identity,
        )
        failure_modes.append(
            FailureMode(
                description=f"Rank inversion at +{sensitivity_spec.payload_variance_pct:.0f}% payload mass",
                inversion_condition=f"payload_variance_pct={sensitivity_spec.payload_variance_pct:.0f}",
                severity=_severity_from_regime(classification),
            )
        )

    if candidate.capex_estimated > 0.9 * constraints.max_capex_usd:
        failure_modes.append(
            FailureMode(
                description="CapEx within 10% of maximum constraint",
                inversion_condition="capex_proximity>0.9",
                severity="moderate",
            )
        )

    ranked = sorted(shortlist, key=lambda item: (-item.weighted_score, item.candidate_id))
    if len(ranked) >= 2:
        top = ranked[0]
        second = ranked[1]
        score_margin = abs(top.weighted_score - second.weighted_score) / max(abs(top.weighted_score), 1e-9)
        if score_margin < 0.05 and candidate.candidate_id == second.candidate_id:
            failure_modes.append(
                FailureMode(
                    description="Rank inversion risk due to <5% score margin versus rank 1",
                    inversion_condition=f"score_margin={score_margin:.4f}",
                    severity="moderate",
                )
            )

    return failure_modes
