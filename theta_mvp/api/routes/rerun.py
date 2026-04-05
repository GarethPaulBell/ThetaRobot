from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from theta_mvp.api.dependencies import require_role
from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.api.schemas.http_response import AnalysisResponse
from theta_mvp.api.schemas.rerun_request import RerunRequest
from theta_mvp.auth import AuthenticatedUser
from theta_mvp.audit.run_registry import get_run
from theta_mvp.services.analysis import execute_analysis

router = APIRouter()


@router.post("/rerun", response_model=AnalysisResponse)
def rerun(
    request: RerunRequest,
    user: AuthenticatedUser = Depends(require_role("operator")),
) -> AnalysisResponse:
    record = get_run(request.base_run_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Unknown run_id: {request.base_run_id}")
    if record.finalised:
        raise HTTPException(
            status_code=409,
            detail=f"Run {request.base_run_id} is finalised and cannot be rerun in place.",
        )
    merged = dict(record.request_payload)
    merged.update(request.overrides)
    try:
        rerun_request = AnalysisRequest.model_validate(merged)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    execution = execute_analysis(rerun_request, actor=user, operator_note=request.note)
    return execution.to_response()
