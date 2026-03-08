from dataclasses import dataclass
from typing import Any


SUPPORTED_FAMILIES = {
    "cartesian_multi_arm",
    "rod_link_grabber_array",
    "gantry_multi_head",
}


@dataclass(frozen=True)
class FamilySpec:
    name: str
    mover_count: tuple[int, int]
    chain_templates: list[list[str]]
    parameters: dict[str, tuple[float, float] | tuple[int, int]]
    reach_model: dict[str, dict[str, Any]]
    footprint_model: dict[str, dict[str, Any]]
    complexity_model: dict[str, dict[str, Any]]


def parse_family_specs(raw: dict[str, Any], enabled_families: list[str]) -> dict[str, FamilySpec]:
    families = raw.get("families")
    if not isinstance(families, dict):
        raise ValueError("families.yaml must contain a top-level 'families' mapping")

    unknown = sorted(set(enabled_families) - set(SUPPORTED_FAMILIES))
    if unknown:
        raise ValueError(f"Unsupported families in proof_point.yaml: {unknown}")

    missing = sorted(set(enabled_families) - set(families.keys()))
    if missing:
        raise ValueError(f"Families declared in proof_point.yaml but missing from families.yaml: {missing}")

    specs: dict[str, FamilySpec] = {}
    for family_name in enabled_families:
        spec = families[family_name]
        mover_count = _validate_int_pair(spec.get("mover_count"), family_name, "mover_count")
        chain_templates = spec.get("chain_templates")
        if not isinstance(chain_templates, list) or not chain_templates:
            raise ValueError(f"{family_name}.chain_templates must be a non-empty list")
        parameters = spec.get("parameters")
        if not isinstance(parameters, dict) or not parameters:
            raise ValueError(f"{family_name}.parameters must be a non-empty mapping")
        reach_model = spec.get("reach_model")
        if not isinstance(reach_model, dict):
            raise ValueError(f"{family_name}.reach_model must be a mapping")
        footprint_model = spec.get("footprint_model")
        if not isinstance(footprint_model, dict):
            raise ValueError(f"{family_name}.footprint_model must be a mapping")
        complexity_model = spec.get("complexity_model")
        if not isinstance(complexity_model, dict):
            raise ValueError(f"{family_name}.complexity_model must be a mapping")

        parsed_params: dict[str, tuple[float, float] | tuple[int, int]] = {}
        for key, value in parameters.items():
            if not isinstance(value, list) or len(value) != 2:
                raise ValueError(f"{family_name}.parameters.{key} must be a 2-item range")
            low, high = value
            if type(low) not in (int, float) or type(high) not in (int, float):
                raise ValueError(f"{family_name}.parameters.{key} range values must be numeric")
            if low > high:
                raise ValueError(f"{family_name}.parameters.{key} has invalid range: {value}")
            if isinstance(low, int) and isinstance(high, int):
                parsed_params[key] = (int(low), int(high))
            else:
                parsed_params[key] = (float(low), float(high))

        parsed_reach_model = _validate_axis_model_group(
            reach_model=reach_model,
            family_name=family_name,
            parameter_names=set(parsed_params.keys()),
            group_name="reach_model",
        )
        parsed_footprint_model = _validate_axis_model_group(
            reach_model=footprint_model,
            family_name=family_name,
            parameter_names=set(parsed_params.keys()),
            group_name="footprint_model",
            axes=("x", "y"),
        )
        parsed_complexity_model = _validate_complexity_model(
            complexity_model=complexity_model,
            family_name=family_name,
            parameter_names=set(parsed_params.keys()),
        )

        specs[family_name] = FamilySpec(
            name=family_name,
            mover_count=(int(mover_count[0]), int(mover_count[1])),
            chain_templates=[list(x) for x in chain_templates],
            parameters=parsed_params,
            reach_model=parsed_reach_model,
            footprint_model=parsed_footprint_model,
            complexity_model=parsed_complexity_model,
        )

    return specs


def midpoint_params(spec: FamilySpec) -> dict[str, float | int]:
    midpoint: dict[str, float | int] = {}
    for key, value in spec.parameters.items():
        low, high = value
        if isinstance(low, int) and isinstance(high, int):
            midpoint[key] = int(round((low + high) / 2))
        else:
            midpoint[key] = round((float(low) + float(high)) / 2.0, 6)
    return midpoint


def _validate_int_pair(value: Any, family_name: str, field_name: str) -> tuple[int, int]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{family_name}.{field_name} must be a 2-item range")
    low, high = value
    if not isinstance(low, int) or not isinstance(high, int):
        raise ValueError(f"{family_name}.{field_name} values must be int")
    if low > high:
        raise ValueError(f"{family_name}.{field_name} has invalid range: {value}")
    return int(low), int(high)


def _validate_axis_model_group(
    reach_model: dict[str, Any],
    family_name: str,
    parameter_names: set[str],
    group_name: str,
    axes: tuple[str, ...] = ("x", "y", "z"),
) -> dict[str, dict[str, Any]]:
    parsed: dict[str, dict[str, Any]] = {}
    for axis in axes:
        axis_cfg = reach_model.get(axis)
        if not isinstance(axis_cfg, dict):
            raise ValueError(f"{family_name}.{group_name}.{axis} must be a mapping")
        parsed[axis] = _validate_numeric_model(
            model_cfg=axis_cfg,
            family_name=family_name,
            parameter_names=parameter_names,
            model_path=f"{group_name}.{axis}",
        )
    return parsed


def _validate_complexity_model(
    complexity_model: dict[str, Any], family_name: str, parameter_names: set[str]
) -> dict[str, dict[str, Any]]:
    parsed: dict[str, dict[str, Any]] = {}
    for term in ("mover_units", "joint_units", "end_effector_units", "coordination_scale"):
        term_cfg = complexity_model.get(term)
        if not isinstance(term_cfg, dict):
            raise ValueError(f"{family_name}.complexity_model.{term} must be a mapping")
        parsed[term] = _validate_numeric_model(
            model_cfg=term_cfg,
            family_name=family_name,
            parameter_names=parameter_names,
            model_path=f"complexity_model.{term}",
        )
    return parsed


def _validate_numeric_model(
    model_cfg: dict[str, Any],
    family_name: str,
    parameter_names: set[str],
    model_path: str,
) -> dict[str, Any]:
    mode = model_cfg.get("mode")
    if mode not in {
        "constant",
        "direct_parameter",
        "scaled_parameter",
        "parameter_sum",
        "mover_count_scaled",
        "chain_length_scaled",
    }:
        raise ValueError(
            f"{family_name}.{model_path}.mode must be one of "
            "'constant', 'direct_parameter', 'scaled_parameter', "
            "'parameter_sum', 'mover_count_scaled', or 'chain_length_scaled'"
        )
    if mode == "constant":
        value = model_cfg.get("value")
        if not isinstance(value, (int, float)):
            raise ValueError(f"{family_name}.{model_path}.value must be numeric")
        return {"mode": mode, "value": float(value)}
    if mode == "direct_parameter":
        parameter = model_cfg.get("parameter")
        if parameter not in parameter_names:
            raise ValueError(
                f"{family_name}.{model_path}.parameter must reference a defined parameter"
            )
        return {"mode": mode, "parameter": parameter}
    if mode == "scaled_parameter":
        parameter = model_cfg.get("parameter")
        scale = model_cfg.get("scale")
        if parameter not in parameter_names:
            raise ValueError(
                f"{family_name}.{model_path}.parameter must reference a defined parameter"
            )
        if not isinstance(scale, (int, float)):
            raise ValueError(f"{family_name}.{model_path}.scale must be numeric")
        return {"mode": mode, "parameter": parameter, "scale": float(scale)}
    if mode == "parameter_sum":
        parameters = model_cfg.get("parameters")
        if not isinstance(parameters, list) or not parameters:
            raise ValueError(f"{family_name}.{model_path}.parameters must be a non-empty list")
        unknown = [parameter for parameter in parameters if parameter not in parameter_names]
        if unknown:
            raise ValueError(
                f"{family_name}.{model_path}.parameters reference undefined parameters: {unknown}"
            )
        return {"mode": mode, "parameters": list(parameters)}

    scale = model_cfg.get("scale")
    if not isinstance(scale, (int, float)):
        raise ValueError(f"{family_name}.{model_path}.scale must be numeric")
    return {"mode": mode, "scale": float(scale)}


def evaluate_numeric_model(
    model_cfg: dict[str, Any],
    params: dict[str, Any],
    mover_count: int,
    chain_template: list[str],
) -> float:
    mode = model_cfg["mode"]
    if mode == "constant":
        return float(model_cfg["value"])
    if mode == "direct_parameter":
        return float(params.get(model_cfg["parameter"], 0.0))
    if mode == "scaled_parameter":
        return float(params.get(model_cfg["parameter"], 0.0)) * float(model_cfg["scale"])
    if mode == "parameter_sum":
        return float(sum(float(params.get(name, 0.0)) for name in model_cfg["parameters"]))
    if mode == "mover_count_scaled":
        return float(mover_count) * float(model_cfg["scale"])
    if mode == "chain_length_scaled":
        return float(len(chain_template)) * float(model_cfg["scale"])
    return 0.0
