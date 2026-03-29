from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from theta_mvp.api.schemas.executive_report import ExecutiveReport
from theta_mvp.api.schemas.trust_block import AssumptionsBlock, ScopeBlock
from theta_mvp.reporting.business_language import capex_headroom_label, throughput_attainment_label
from theta_mvp.reporting.sensitivity_mapper import FailureMode
from theta_mvp.scoring_and_ranking.tradeoffs import CandidateMetrics


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def generate_tradeoff_labels(
    candidate: CandidateMetrics,
    shortlist: list[CandidateMetrics],
    *,
    throughput_target_pph: float,
    max_capex_usd: float,
) -> list[str]:
    """
    Produces 1–3 plain-English trade-off labels by comparing the candidate
    against the shortlist median on throughput, capex, utilisation, and footprint.
    """
    labels: list[str] = []
    throughput_values = [item.throughput_pph for item in shortlist]
    capex_values = [item.capex_estimated for item in shortlist]
    utilisation_values = [item.utilisation_pct for item in shortlist]
    footprint_values = [item.footprint_m2 for item in shortlist]

    if candidate.throughput_pph >= max(throughput_values):
        labels.append("Highest throughput")
    elif candidate.throughput_pph >= _median(throughput_values):
        labels.append("Above-median throughput")

    if candidate.capex_estimated <= min(capex_values):
        labels.append("Lowest capex")
    elif candidate.capex_estimated <= _median(capex_values):
        labels.append("Cost-efficient option")

    utilisation_gap = abs(candidate.utilisation_pct - 80.0)
    if utilisation_gap == min(abs(item.utilisation_pct - 80.0) for item in shortlist):
        labels.append("Best utilisation balance")

    if candidate.footprint_m2 <= min(footprint_values):
        labels.append("Smallest footprint")
    elif candidate.footprint_m2 <= _median(footprint_values):
        labels.append("Compact layout")

    if not labels:
        labels.append("Balanced trade-off")
    labels.append(throughput_attainment_label(candidate.throughput_pph, throughput_target_pph))
    if candidate.capex_estimated >= 0.80 * max_capex_usd:
        labels.append(capex_headroom_label(candidate.capex_estimated, max_capex_usd))
    return labels[:3]


def build_executive_report(
    *,
    generated_at: datetime,
    project_name: str,
    shortlist: list[CandidateMetrics],
    failure_modes_by_id: dict[str, list[FailureMode]],
    assumptions: AssumptionsBlock,
    scope: ScopeBlock,
    recommendation_strength: str,
    throughput_target_pph: float,
    max_capex_usd: float,
) -> ExecutiveReport:
    """Assembles the canonical ExecutiveReport business artifact."""
    return ExecutiveReport.model_validate(
        {
            "schema_version": "1.0",
            "generated_at": generated_at.isoformat(),
            "project_name": project_name,
            "recommended_architecture": {
                "genotype_id": shortlist[0].genotype_id,
                "family": shortlist[0].family,
            },
            "viable_candidates": [
                {
                    "rank": rank,
                    "genotype_id": candidate.genotype_id,
                    "family": candidate.family,
                    "metrics": {
                        "throughput_pph": round(candidate.throughput_pph, 1),
                        "capex_estimated": round(candidate.capex_estimated, 0),
                        "utilisation_pct": round(candidate.utilisation_pct, 1),
                        "footprint_m2": round(candidate.footprint_m2, 2),
                    },
                    "tradeoffs": generate_tradeoff_labels(
                        candidate,
                        shortlist,
                        throughput_target_pph=throughput_target_pph,
                        max_capex_usd=max_capex_usd,
                    ),
                    "failure_modes": [
                        failure_mode.description
                        for failure_mode in failure_modes_by_id.get(candidate.candidate_id, [])
                    ],
                }
                for rank, candidate in enumerate(shortlist, start=1)
            ],
            "assumptions": assumptions.model_dump(mode="json"),
            "scope": scope.model_dump(mode="json"),
            "recommendation_strength": recommendation_strength,
        }
    )


def write_executive_report(report: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
