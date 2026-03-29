from __future__ import annotations

from fastapi import FastAPI, HTTPException

from theta_mvp.api.middleware.auth import APIKeyMiddleware
from theta_mvp.api.middleware.error_handler import structured_error_handler
from theta_mvp.api.routes.compare import router as compare_router
from theta_mvp.api.routes.rerun import router as rerun_router
from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.api.schemas.http_response import AnalysisResponse
from theta_mvp.services.analysis import execute_analysis

app = FastAPI(title="Theta Architecture Decision Engine", version="1.0")
app.add_middleware(APIKeyMiddleware)
app.add_exception_handler(Exception, structured_error_handler)
app.include_router(rerun_router)
app.include_router(compare_router)


@app.post("/analyse", response_model=AnalysisResponse)
def analyse(request: AnalysisRequest) -> AnalysisResponse:
    try:
        execution = execute_analysis(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return execution.to_response()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
