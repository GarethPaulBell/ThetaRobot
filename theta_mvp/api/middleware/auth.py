from __future__ import annotations

import os

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class APIKeyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path == "/health" or os.getenv("THETA_REQUIRE_AUTH") != "1":
            return await call_next(request)
        expected_key = os.getenv("THETA_API_KEY", "")
        provided_key = request.headers.get("X-API-Key", "")
        if not expected_key or provided_key != expected_key:
            return JSONResponse(
                status_code=401,
                content={"error": "unauthorized", "message": "Missing or invalid API key."},
            )
        return await call_next(request)
