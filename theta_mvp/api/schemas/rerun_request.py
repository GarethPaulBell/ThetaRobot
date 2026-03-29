from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class RerunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_run_id: str
    overrides: dict[str, Any]
    note: str | None = None
