from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from theta_mvp.audit.logger import log_event


async def structured_error_handler(request: Request, exc: Exception) -> JSONResponse:
    run_id = getattr(exc, "run_id", None) or request.headers.get("X-Theta-Run-Id", "unknown")
    log_event(
        None if run_id == "unknown" else run_id,
        "ERROR",
        "unhandled_exception",
        context={"path": str(request.url.path), "error": str(exc)},
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "An unexpected error occurred. Contact the operator with the run_id if provided.",
            "run_id": None if run_id == "unknown" else run_id,
        },
    )
