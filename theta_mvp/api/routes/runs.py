from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse

from theta_mvp.api.dependencies import get_current_user, require_role
from theta_mvp.api.schemas.run import RunDetailResponse, RunListResponse, RunSummaryResponse
from theta_mvp.auth import AuthenticatedUser
from theta_mvp.audit.logger import log_event
from theta_mvp.audit.run_registry import get_run, list_runs, mark_finalised
from theta_mvp.reporting.exporter import render_html

router = APIRouter(tags=["runs"])


def _to_summary(record) -> RunSummaryResponse:
    return RunSummaryResponse(
        run_id=record.run_id,
        project_name=record.project_name,
        created_at=datetime.fromisoformat(record.created_at),
        created_by_id=record.created_by_id,
        feasible_count=record.feasible_count,
        recommendation_strength=record.recommendation_strength,
        finalised=record.finalised,
        finalised_at=datetime.fromisoformat(record.finalised_at) if record.finalised_at else None,
        operator_note=record.operator_note,
    )


@router.get("/runs", response_model=RunListResponse)
def run_history(
    project_name: str | None = None,
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    finalised: bool | None = None,
    limit: int = 50,
    user: AuthenticatedUser = Depends(get_current_user),
) -> RunListResponse:
    records = list_runs(
        limit=limit,
        project_filter=project_name,
        created_after=created_after,
        created_before=created_before,
        finalised=finalised,
    )
    log_event(None, "INFO", "run_list_viewed", user_id=user.id, context={"count": len(records)})
    return RunListResponse(items=[_to_summary(record) for record in records])


@router.get("/runs/{run_id}", response_model=RunDetailResponse)
def run_detail(run_id: str, user: AuthenticatedUser = Depends(get_current_user)) -> RunDetailResponse:
    record = get_run(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Unknown run_id: {run_id}")
    log_event(run_id, "INFO", "run_viewed", user_id=user.id)
    summary = _to_summary(record)
    return RunDetailResponse(
        **summary.model_dump(),
        request=record.request_payload,
        report=record.report_payload,
    )


@router.post("/runs/{run_id}/finalise", response_model=RunSummaryResponse)
def finalise(
    run_id: str,
    user: AuthenticatedUser = Depends(require_role("operator")),
) -> RunSummaryResponse:
    record = mark_finalised(run_id, user.id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Unknown run_id: {run_id}")
    log_event(run_id, "INFO", "run_finalised", user_id=user.id)
    return _to_summary(record)


@router.get("/runs/{run_id}/export/html")
def export_html(run_id: str, user: AuthenticatedUser = Depends(get_current_user)) -> HTMLResponse:
    record = get_run(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Unknown run_id: {run_id}")
    html = render_html(record.report_payload)
    log_event(run_id, "INFO", "run_exported_html", user_id=user.id)
    return HTMLResponse(content=html)
