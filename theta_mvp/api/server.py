from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from theta_mvp.api.dependencies import require_role
from theta_mvp.api.middleware.error_handler import structured_error_handler
from theta_mvp.api.routes.auth import router as auth_router
from theta_mvp.api.routes.compare import router as compare_router
from theta_mvp.api.routes.rerun import router as rerun_router
from theta_mvp.api.routes.runs import router as runs_router
from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.api.schemas.http_response import AnalysisResponse
from theta_mvp.auth import AuthenticatedUser
from theta_mvp.db.bootstrap import bootstrap_default_user, run_migrations
from theta_mvp.services.analysis import execute_analysis


@asynccontextmanager
async def lifespan(_app: FastAPI):
    run_migrations()
    bootstrap_default_user()
    yield


app = FastAPI(title="Theta Architecture Decision Engine", version="1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(Exception, structured_error_handler)
app.include_router(auth_router)
app.include_router(rerun_router)
app.include_router(compare_router)
app.include_router(runs_router)


@app.post("/analyse", response_model=AnalysisResponse)
def analyse(
    request: AnalysisRequest,
    user: AuthenticatedUser = Depends(require_role("operator")),
) -> AnalysisResponse:
    try:
        execution = execute_analysis(request, actor=user)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return execution.to_response()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
