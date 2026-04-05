from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from theta_mvp.api.dependencies import get_current_user
from theta_mvp.api.schemas.comparison_response import CandidateDiff, ComparisonResponse, MetricDelta
from theta_mvp.api.schemas.executive_report import ExecutiveReport
from theta_mvp.auth import AuthenticatedUser
from theta_mvp.audit.run_registry import get_run

router = APIRouter()


@router.post("/compare", response_model=ComparisonResponse)
def compare(
    run_a: str,
    run_b: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ComparisonResponse:
    record_a = get_run(run_a)
    record_b = get_run(run_b)
    if record_a is None or record_b is None:
        raise HTTPException(status_code=404, detail="One or both run IDs were not found.")
    report_a = ExecutiveReport.model_validate(record_a.report_payload)
    report_b = ExecutiveReport.model_validate(record_b.report_payload)
    diffs = _candidate_diffs(report_a, report_b)
    rank_order_a = [item.genotype_id for item in report_a.viable_candidates]
    rank_order_b = [item.genotype_id for item in report_b.viable_candidates]
    top_changed = report_a.recommended_architecture.genotype_id != report_b.recommended_architecture.genotype_id
    summary = (
        "Top candidate changed between runs."
        if top_changed
        else "Top candidate stayed the same; compare metric deltas for trade-off changes."
    )
    return ComparisonResponse(
        run_a_id=run_a,
        run_b_id=run_b,
        rank_order_identical=rank_order_a == rank_order_b,
        top_candidate_changed=top_changed,
        candidate_diffs=diffs,
        summary=summary,
    )


def _candidate_diffs(report_a: ExecutiveReport, report_b: ExecutiveReport) -> list[CandidateDiff]:
    by_id_a = {entry.genotype_id: entry for entry in report_a.viable_candidates}
    by_id_b = {entry.genotype_id: entry for entry in report_b.viable_candidates}
    diffs: list[CandidateDiff] = []
    for genotype_id in sorted(set(by_id_a) | set(by_id_b)):
        entry_a = by_id_a.get(genotype_id)
        entry_b = by_id_b.get(genotype_id)
        metric_names = {"throughput_pph", "capex_estimated", "utilisation_pct", "footprint_m2"}
        metric_deltas: list[MetricDelta] = []
        for metric in sorted(metric_names):
            value_a = getattr(entry_a.metrics, metric) if entry_a else 0.0
            value_b = getattr(entry_b.metrics, metric) if entry_b else 0.0
            denominator = abs(value_a) if abs(value_a) > 1e-9 else 1.0
            metric_deltas.append(
                MetricDelta(
                    metric=metric,
                    run_a_value=float(value_a),
                    run_b_value=float(value_b),
                    delta_pct=((float(value_b) - float(value_a)) / denominator) * 100.0,
                )
            )
        diffs.append(
            CandidateDiff(
                genotype_id=genotype_id,
                family=(entry_a or entry_b).family,
                rank_in_a=entry_a.rank if entry_a else None,
                rank_in_b=entry_b.rank if entry_b else None,
                rank_changed=(entry_a.rank if entry_a else None) != (entry_b.rank if entry_b else None),
                metric_deltas=metric_deltas,
            )
        )
    return diffs
