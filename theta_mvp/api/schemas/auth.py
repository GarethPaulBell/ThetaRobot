from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictModel):
    email: str
    password: str


class AuthUserResponse(StrictModel):
    id: str
    email: str
    display_name: str
    role: str
