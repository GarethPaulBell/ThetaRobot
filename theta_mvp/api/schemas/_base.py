from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError


class FriendlyValidationModel(BaseModel):
    """Convert Pydantic validation failures into ValueError for user-facing schema APIs."""

    model_config = ConfigDict(extra="forbid")

    def __init__(self, /, **data: Any) -> None:
        try:
            super().__init__(**data)
        except ValidationError as exc:
            raise ValueError(str(exc)) from exc

    @classmethod
    def model_validate(cls, obj: Any, *args: Any, **kwargs: Any) -> Any:
        try:
            return super().model_validate(obj, *args, **kwargs)
        except ValidationError as exc:
            raise ValueError(str(exc)) from exc
