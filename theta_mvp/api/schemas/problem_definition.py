from __future__ import annotations

from os import PathLike
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import Field, model_validator

from theta_mvp.api.schemas._base import FriendlyValidationModel

FAMILY_NAME_MAP: dict[str, str] = {
    "cartesian": "cartesian_multi_arm",
    "gantry": "gantry_multi_head",
    "rod_link": "rod_link_grabber_array",
}
SUPPORTED_USER_FAMILIES: set[str] = set(FAMILY_NAME_MAP)

NonNegativeFloat = Annotated[float, Field(ge=0)]
PositiveFloat = Annotated[float, Field(gt=0)]
FloatPair = Annotated[list[NonNegativeFloat], Field(min_length=2, max_length=2)]
FloatTriple = Annotated[list[PositiveFloat], Field(min_length=3, max_length=3)]


def _load_yaml_mapping(path: str | PathLike[str]) -> dict[str, Any]:
    yaml_path = Path(path)
    try:
        raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {yaml_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"Expected a mapping at the top level of {yaml_path}")
    return raw


class PayloadSpec(FriendlyValidationModel):
    mass_kg_range: FloatPair
    dimensions_mm_max: FloatTriple

    @model_validator(mode="after")
    def validate_mass_range(self) -> "PayloadSpec":
        min_mass, max_mass = self.mass_kg_range
        if min_mass > max_mass:
            raise ValueError("payload.mass_kg_range must be ordered [min, max]")
        return self


class WorkspaceSpec(FriendlyValidationModel):
    pick_zone_m: FloatTriple
    place_zone_m: FloatTriple

    @property
    def pick_zone_tuple(self) -> tuple[float, float, float]:
        return tuple(float(value) for value in self.pick_zone_m)

    @property
    def place_zone_tuple(self) -> tuple[float, float, float]:
        return tuple(float(value) for value in self.place_zone_m)


class TaskModelSpec(FriendlyValidationModel):
    throughput_target_pph: PositiveFloat
    payload: PayloadSpec
    workspace: WorkspaceSpec

    @property
    def throughput_target_per_s(self) -> float:
        return self.throughput_target_pph / 3600.0

    @property
    def payload_mass_g_range(self) -> tuple[float, float]:
        return tuple(float(value) * 1000.0 for value in self.payload.mass_kg_range)

    @property
    def payload_diameter_mm_range(self) -> tuple[float, float]:
        ordered = sorted(float(value) for value in self.payload.dimensions_mm_max)
        return ordered[0], ordered[-1]


class ConstraintSpec(FriendlyValidationModel):
    max_capex_usd: PositiveFloat
    max_footprint_m2: PositiveFloat
    allowed_families: list[str] | None = None

    @model_validator(mode="after")
    def validate_families(self) -> "ConstraintSpec":
        if self.allowed_families is not None:
            unknown = set(self.allowed_families) - SUPPORTED_USER_FAMILIES
            if unknown:
                raise ValueError(
                    f"Unsupported families: {sorted(unknown)}. "
                    f"Supported: {sorted(SUPPORTED_USER_FAMILIES)}"
                )
        return self

    @property
    def internal_families(self) -> list[str]:
        source = self.allowed_families or sorted(SUPPORTED_USER_FAMILIES)
        return [FAMILY_NAME_MAP[family] for family in source]


class ProblemDefinition(FriendlyValidationModel):
    schema_version: str
    project_name: str
    task_model: TaskModelSpec
    constraints: ConstraintSpec


def load_problem_definition(path: str | PathLike[str]) -> ProblemDefinition:
    """Load and validate a problem_definition.yaml file."""
    raw = _load_yaml_mapping(path)
    try:
        return ProblemDefinition.model_validate(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid problem definition in {Path(path)}: {exc}") from exc
