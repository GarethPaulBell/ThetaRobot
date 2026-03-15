from __future__ import annotations

import math
from pathlib import Path
import statistics
from typing import Any

import yaml

from theta_core.architecture_language import parse_family_specs
from theta_core.geometry import (
    ActuatorMorphology as GeometryActuatorMorphology,
    generate_spatiotemporal_buffer,
    generate_swept_volume,
)
from theta_core.runtime_types import (
    ActuatorGeometry,
    ActuatorRuntime,
    ActuatorState,
    BufferedOccupancy,
    GeometryDiscretization,
    MachineRuntime,
    WorkspaceRegion,
    WorkspaceState,
)


SUPPORTED_WORKSPACE_TYPES = {"linear_lane"}
SUPPORTED_ANCHOR_TYPES = {"fixed_point", "linear_rail"}
SUPPORTED_MORPHOLOGY_FAMILIES = {"rigid_serial", "spine_sweep", "telescoping"}
SUPPORTED_COORDINATION_MODES = {"independent", "shared_zone"}
SUPPORTED_SOURCES = {"search", "baseline_nominal"}
RUNTIME_CONTRACT_VERSION = "native_machine_runtime_v1"


def load_machine_genotypes(
    repo_root: Path,
    task_model: dict[str, Any],
    families_cfg: dict[str, Any],
) -> list[dict[str, Any]]:
    genotype_cfg = task_model.get("architecture_genotypes")
    if not isinstance(genotype_cfg, dict):
        return []

    directory = repo_root / str(genotype_cfg["directory"])
    if not directory.exists():
        raise ValueError(f"architecture genotype directory does not exist: {directory}")

    records: dict[str, dict[str, Any]] = {}
    weights = _outer_loop_weights(genotype_cfg)
    for path in sorted(directory.glob("*.yaml")):
        payload = _load_yaml_mapping(path)
        record = _parse_genotype_record(path, payload, task_model, families_cfg, weights)
        genotype_id = str(record["genotype_id"])
        if genotype_id in records:
            raise ValueError(f"Duplicate genotype_id '{genotype_id}' in {directory}")
        records[genotype_id] = record

    enabled_ids = [str(item) for item in genotype_cfg.get("enabled_ids", [])]
    if not enabled_ids:
        raise ValueError("task_model.architecture_genotypes.enabled_ids must be a non-empty list")

    missing = [genotype_id for genotype_id in enabled_ids if genotype_id not in records]
    if missing:
        raise ValueError(f"Missing enabled genotype definitions: {missing}")

    return [records[genotype_id] for genotype_id in enabled_ids]


def instantiate_machine_candidates(
    machine_genotypes: list[dict[str, Any]],
    families_cfg: dict[str, Any],
    *,
    seed: int,
    benchmark_version: str,
) -> list[dict[str, Any]]:
    if not machine_genotypes:
        return []

    enabled_families = sorted({str(record["family"]) for record in machine_genotypes})
    family_specs = parse_family_specs(families_cfg, enabled_families)
    candidates: list[dict[str, Any]] = []
    for idx, record in enumerate(machine_genotypes):
        family = str(record["family"])
        spec = family_specs[family]
        machine = dict(record["machine"])
        candidates.append(
            {
                "candidate_id": f"s{seed}_g{idx:03d}_{record['genotype_id']}",
                "genotype_id": record["genotype_id"],
                "genotype_name": record["display_name"],
                "family": family,
                "mover_count": _candidate_mover_count(machine, family),
                "chain_template": _select_chain_template(machine, family, spec.chain_templates),
                "reach_model": spec.reach_model,
                "footprint_model": spec.footprint_model,
                "complexity_model": spec.complexity_model,
                "parameters": _candidate_parameters(machine, family),
                "seed": seed,
                "benchmark_version": benchmark_version,
                "source": record["source"],
                "runtime_contract": RUNTIME_CONTRACT_VERSION,
                "machine_genotype": machine,
                "machine_geometry": dict(record["machine_geometry"]),
                "architecture_diagnostics": dict(record["architecture_diagnostics"]),
                "architecture_objective_weights": dict(record["architecture_objective_weights"]),
            }
        )
    return candidates


def instantiate_candidate_machine_runtime(
    candidate: dict[str, Any],
    *,
    discretization: GeometryDiscretization | None = None,
) -> MachineRuntime:
    machine = candidate.get("machine_genotype")
    if not isinstance(machine, dict):
        raise ValueError("candidate does not contain machine_genotype")
    normalized_machine = _normalize_machine_mapping({"machine": machine})
    return build_machine_runtime(
        machine=normalized_machine,
        machine_id=str(candidate.get("genotype_id", candidate.get("candidate_id", "machine_runtime"))),
        family=str(candidate.get("family", "")),
        metadata={
            "candidate_id": str(candidate.get("candidate_id", "")),
            "genotype_name": str(candidate.get("genotype_name", "")),
            "runtime_contract": str(candidate.get("runtime_contract", RUNTIME_CONTRACT_VERSION)),
        },
        discretization=discretization,
    )


def build_machine_runtime(
    *,
    machine: dict[str, Any],
    machine_id: str,
    family: str,
    metadata: dict[str, Any] | None = None,
    discretization: GeometryDiscretization | None = None,
) -> MachineRuntime:
    runtime_discretization = discretization or GeometryDiscretization()
    workspace = _build_workspace_runtime(machine, machine_id, runtime_discretization)
    actuators = tuple(
        _build_actuator_runtime(
            family=family,
            actuator=actuator,
            actuator_idx=idx,
            discretization=runtime_discretization,
        )
        for idx, actuator in enumerate(machine.get("actuators", []))
    )
    coordination = machine.get("coordination", {})
    return MachineRuntime(
        machine_id=machine_id,
        family=family,
        workspace=workspace,
        actuators=actuators,
        coordination_mode=str(coordination.get("mode", "independent")),
        overlap_graph=tuple(
            tuple(str(item) for item in edge[:2])
            for edge in coordination.get("overlap_graph", [])
            if isinstance(edge, list) and len(edge) >= 2
        ),
        metadata=dict(metadata or {}),
    )


def architecture_pareto_score(
    *,
    throughput: float,
    collision_risk: float,
    architecture_complexity_score: float,
    architecture_footprint_m3: float,
    architecture_robustness_margin_min: float,
    weights: dict[str, Any] | None,
) -> float | None:
    if not isinstance(weights, dict):
        return None
    robustness_margin = max(0.0, min(1.0, float(architecture_robustness_margin_min)))
    robustness_penalty = 1.0 - robustness_margin
    score = (
        float(weights.get("throughput_weight", 1.0)) * float(throughput)
        - float(weights.get("collision_risk_weight", 1.0)) * float(collision_risk)
        - float(weights.get("complexity_weight", 1.0)) * float(architecture_complexity_score)
        - float(weights.get("footprint_weight", 1.0)) * float(architecture_footprint_m3)
        - float(weights.get("robustness_weight", 1.0)) * robustness_penalty
    )
    return round(score, 6)


def _parse_genotype_record(
    path: Path,
    payload: dict[str, Any],
    task_model: dict[str, Any],
    families_cfg: dict[str, Any],
    weights: dict[str, float],
) -> dict[str, Any]:
    genotype_id = str(payload.get("genotype_id", payload.get("machine_id", ""))).strip()
    if not genotype_id:
        raise ValueError(f"{path} missing genotype_id")
    machine = _normalize_machine_mapping(payload)
    _validate_machine_genotype(machine, path)

    family_hint = payload.get("family_hint")
    family = str(family_hint) if family_hint else _infer_payload_family(payload, machine)
    available_families = families_cfg.get("families", {})
    if family not in available_families:
        raise ValueError(f"{path} maps to unknown family '{family}'")

    source = str(payload.get("source", "search"))
    if source not in SUPPORTED_SOURCES:
        raise ValueError(f"{path} has unsupported source '{source}'")

    diagnostics = _architecture_diagnostics(machine, task_model)
    machine_geometry = _machine_geometry_facts(machine)
    display_name = str(payload.get("display_name", genotype_id.replace("_", " ")))
    return {
        "genotype_id": genotype_id,
        "display_name": display_name,
        "family": family,
        "source": source,
        "machine": machine,
        "machine_geometry": machine_geometry,
        "architecture_diagnostics": diagnostics,
        "architecture_objective_weights": dict(weights),
    }


def _validate_machine_genotype(machine: dict[str, Any], path: Path) -> None:
    workspace = machine.get("workspace")
    if not isinstance(workspace, dict):
        raise ValueError(f"{path} machine.workspace must be a mapping")
    workspace_type = str(workspace.get("type", ""))
    if workspace_type not in SUPPORTED_WORKSPACE_TYPES:
        raise ValueError(f"{path} machine.workspace.type must be one of {sorted(SUPPORTED_WORKSPACE_TYPES)}")
    dims = workspace.get("dims")
    if not isinstance(dims, dict):
        raise ValueError(f"{path} machine.workspace.dims must be a mapping")
    for key in ("x_m", "y_m", "z_m"):
        value = dims.get(key)
        if not isinstance(value, (int, float)) or float(value) <= 0.0:
            raise ValueError(f"{path} machine.workspace.dims.{key} must be a positive number")
    for key in ("sources", "destinations", "obstacles"):
        value = workspace.get(key)
        if not isinstance(value, list):
            raise ValueError(f"{path} machine.workspace.{key} must be a list")
    if not workspace["sources"] or not workspace["destinations"]:
        raise ValueError(f"{path} machine.workspace.sources and destinations must be non-empty")

    actuators = machine.get("actuators")
    if not isinstance(actuators, list) or not actuators:
        raise ValueError(f"{path} machine.actuators must be a non-empty list")
    if len(actuators) > 4:
        raise ValueError(f"{path} machine.actuators supports at most 4 entries in the current MVP")

    for idx, actuator in enumerate(actuators):
        label = f"{path} machine.actuators[{idx}]"
        if not isinstance(actuator, dict):
            raise ValueError(f"{label} must be a mapping")
        anchor = actuator.get("anchor")
        morphology = actuator.get("morphology")
        end_effector = actuator.get("end_effector")
        if not isinstance(anchor, dict) or not isinstance(morphology, dict) or not isinstance(end_effector, dict):
            raise ValueError(f"{label} must contain anchor, morphology, and end_effector mappings")
        if str(anchor.get("type", "")) not in SUPPORTED_ANCHOR_TYPES:
            raise ValueError(f"{label}.anchor.type is unsupported")
        if not isinstance(anchor.get("params"), dict):
            raise ValueError(f"{label}.anchor.params must be a mapping")
        traction_mu = anchor.get("traction_mu")
        if not isinstance(traction_mu, (int, float)) or float(traction_mu) <= 0.0:
            raise ValueError(f"{label}.anchor.traction_mu must be positive")

        family = str(morphology.get("family", ""))
        if family not in SUPPORTED_MORPHOLOGY_FAMILIES:
            raise ValueError(f"{label}.morphology.family is unsupported")
        if not isinstance(morphology.get("params"), dict):
            raise ValueError(f"{label}.morphology.params must be a mapping")
        if not isinstance(morphology.get("dynamic_limits"), dict):
            raise ValueError(f"{label}.morphology.dynamic_limits must be a mapping")

        if not isinstance(end_effector.get("pickup_envelope"), dict):
            raise ValueError(f"{label}.end_effector.pickup_envelope must be a mapping")
        payload_max = end_effector.get("payload_max")
        if not isinstance(payload_max, (int, float)) or float(payload_max) <= 0.0:
            raise ValueError(f"{label}.end_effector.payload_max must be positive")

    coordination = machine.get("coordination")
    if not isinstance(coordination, dict):
        raise ValueError(f"{path} machine.coordination must be a mapping")
    mode = str(coordination.get("mode", ""))
    if mode not in SUPPORTED_COORDINATION_MODES:
        raise ValueError(f"{path} machine.coordination.mode is unsupported")
    if not isinstance(coordination.get("overlap_graph", []), list):
        raise ValueError(f"{path} machine.coordination.overlap_graph must be a list")


def _infer_legacy_family(machine: dict[str, Any]) -> str:
    actuators = machine.get("actuators", [])
    morphologies = {str(actuator.get("morphology", {}).get("family", "")) for actuator in actuators}
    if morphologies == {"rigid_serial"}:
        return "rod_link_grabber_array"
    if len(actuators) == 1:
        return "gantry_multi_head"
    if morphologies <= {"telescoping"}:
        return "cartesian_multi_arm"
    return "rod_link_grabber_array"


def _infer_payload_family(payload: dict[str, Any], machine: dict[str, Any]) -> str:
    name = str(payload.get("machine_id", payload.get("genotype_id", ""))).lower()
    if "gantry" in name:
        return "gantry_multi_head"
    if "cartesian" in name:
        return "cartesian_multi_arm"
    if "rod" in name:
        return "rod_link_grabber_array"
    return _infer_legacy_family(machine)


def _candidate_mover_count(machine: dict[str, Any], family: str) -> int:
    actuators = machine.get("actuators", [])
    if family == "gantry_multi_head":
        if _shared_rail_heads(actuators):
            return 1
        return max(1, min(2, len(actuators)))
    return max(1, len(actuators))


def _select_chain_template(
    machine: dict[str, Any],
    family: str,
    chain_templates: list[list[str]],
) -> list[str]:
    if not chain_templates:
        return ["effector"]
    if family == "rod_link_grabber_array":
        if any(str(actuator.get("anchor", {}).get("type", "")) == "linear_rail" for actuator in machine.get("actuators", [])):
            return list(chain_templates[min(1, len(chain_templates) - 1)])
        return list(chain_templates[0])
    if family == "gantry_multi_head":
        z_height = float(machine.get("workspace", {}).get("dims", {}).get("z_m", 0.0))
        if z_height >= 0.35 and len(chain_templates) > 1:
            return list(chain_templates[1])
        return list(chain_templates[0])
    return list(chain_templates[0])


def _candidate_parameters(machine: dict[str, Any], family: str) -> dict[str, float | int]:
    workspace = machine["workspace"]
    dims = workspace["dims"]
    actuators = list(machine["actuators"])
    if family == "cartesian_multi_arm":
        anchor_ys = [float(actuator["anchor"]["params"].get("anchor_y_m", 0.0)) for actuator in actuators]
        return {
            "travel_x_m": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "travel_x_m")
                or _average_named_value(actuators, ("anchor", "params"), "rail_travel_x_m")
                or float(dims["x_m"])
            ),
            "travel_y_m": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "travel_y_m") or float(dims["y_m"])
            ),
            "travel_z_m": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "travel_z_m") or float(dims["z_m"])
            ),
            "grippers_per_arm": _slot_count(actuators),
            "arm_spacing_m": _round_float(_mean_spacing(anchor_ys, float(dims["y_m"]) / max(1, len(actuators)))),
            "frame_overhang_m": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "frame_overhang_m") or 0.0
            ),
        }
    if family == "rod_link_grabber_array":
        anchor_ys = [_actuator_anchor_y(actuator) for actuator in actuators]
        total_link_reach = max(_rigid_serial_total_length(actuator) for actuator in actuators) if actuators else 0.0
        return {
            "carriage_travel_x_m": _round_float(
                _average_named_value(actuators, ("anchor", "params"), "rail_travel_x_m")
                or _fixed_point_travel_proxy(actuators, dims)
                or float(dims["x_m"])
            ),
            "rod_length_m": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "rod_length_m")
                or total_link_reach
                or 0.6
            ),
            "pivot_spacing_m": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "pivot_spacing_m")
                or _fixed_point_lateral_proxy(actuators, total_link_reach, dims)
                or _mean_spacing(anchor_ys, float(dims["y_m"]) / max(1, len(actuators)))
            ),
            "z_clearance_m": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "z_clearance_m")
                or _average_mount_height(actuators)
                or float(dims["z_m"])
            ),
            "stroke_angle_deg": _round_float(
                _average_named_value(actuators, ("morphology", "params"), "stroke_angle_deg")
                or _rigid_serial_stroke_proxy(actuators)
                or 90.0
            ),
            "grippers_per_rod": _slot_count(actuators),
        }
    primary = actuators[0]
    pickup = primary["end_effector"]["pickup_envelope"]
    gantry_span_x = _gantry_span_x(primary, dims)
    default_head_spacing = max(
        0.05,
        float(primary["anchor"]["params"].get("head_spacing_m", 0.0))
        or 3.0 * float(pickup.get("radius", pickup.get("radius_m", 0.05))),
    )
    return {
        "gantry_span_x_m": _round_float(gantry_span_x),
        "gantry_span_y_m": _round_float(float(dims["y_m"])),
        "z_lift_m": _round_float(
            float(
                primary["morphology"]["params"].get(
                    "travel_z_m",
                    primary["morphology"]["params"].get(
                        "z_lift_m",
                        primary["morphology"]["params"].get(
                            "extended_length",
                            dims["z_m"],
                        ),
                    ),
                )
            )
        ),
        "head_count": max(1, int(pickup.get("head_count", pickup.get("slots", len(actuators))))),
        "head_spacing_m": _round_float(default_head_spacing),
        "beam_overhang_m": _round_float(
            float(primary["anchor"]["params"].get("overhang_m", primary["morphology"]["params"].get("beam_overhang_m", 0.0)))
        ),
    }


def _architecture_diagnostics(machine: dict[str, Any], task_model: dict[str, Any]) -> dict[str, float]:
    workspace = machine["workspace"]
    dims = workspace["dims"]
    actuators = list(machine["actuators"])
    coordination = machine["coordination"]

    actuator_count = len(actuators)
    linear_rail_count = sum(1 for actuator in actuators if str(actuator["anchor"]["type"]) == "linear_rail")
    morphology_complexity = sum(
        {
            "rigid_serial": 1.0,
            "spine_sweep": 1.2,
            "telescoping": 0.9,
        }.get(str(actuator["morphology"]["family"]), 1.0)
        for actuator in actuators
    )
    total_effectors = sum(
        max(1, int(actuator["end_effector"]["pickup_envelope"].get("head_count", actuator["end_effector"]["pickup_envelope"].get("slots", 1))))
        for actuator in actuators
    )
    overlap_edges = len(coordination.get("overlap_graph", []))
    obstacle_count = len(workspace.get("obstacles", []))
    complexity_score = (
        0.9 * actuator_count
        + 0.45 * linear_rail_count
        + 0.6 * morphology_complexity
        + 0.3 * total_effectors
        + 0.2 * overlap_edges
        + 0.15 * obstacle_count
        + (0.85 if str(coordination.get("mode", "independent")) == "shared_zone" else 0.35)
    )

    footprint_m3 = float(dims["x_m"]) * float(dims["y_m"]) * float(dims["z_m"])
    task_mass_range = task_model.get("mass_g", [0.0, 0.0])
    required_payload_kg = max(float(task_mass_range[0]), float(task_mass_range[1])) / 1000.0 if isinstance(task_mass_range, list) and len(task_mass_range) == 2 else float(task_mass_range) / 1000.0
    footprint_limit = task_model.get("footprint_limit_m", [float(dims["x_m"]), float(dims["y_m"])])
    height_limit = float(task_model.get("height_limit_m", float(dims["z_m"])))

    margins = [
        (float(footprint_limit[0]) - float(dims["x_m"])) / max(0.1, float(footprint_limit[0])),
        (float(footprint_limit[1]) - float(dims["y_m"])) / max(0.1, float(footprint_limit[1])),
        (height_limit - float(dims["z_m"])) / max(0.1, height_limit),
    ]
    for actuator in actuators:
        payload_max = float(actuator["end_effector"]["payload_max"])
        margins.append((payload_max - required_payload_kg) / max(0.05, required_payload_kg or 0.05))
        margins.append((float(actuator["anchor"]["traction_mu"]) - 0.35) / 0.35)

    return {
        "architecture_complexity_score": round(complexity_score, 6),
        "architecture_footprint_m3": round(footprint_m3, 6),
        "architecture_robustness_margin_min": round(min(margins), 6),
    }


def _outer_loop_weights(genotype_cfg: dict[str, Any]) -> dict[str, float]:
    raw = genotype_cfg.get("outer_loop_objective", {})
    if not isinstance(raw, dict):
        raw = {}
    return {
        "throughput_weight": float(raw.get("throughput_weight", 1.0)),
        "collision_risk_weight": float(raw.get("collision_risk_weight", 1.0)),
        "complexity_weight": float(raw.get("complexity_weight", 0.15)),
        "footprint_weight": float(raw.get("footprint_weight", 0.1)),
        "robustness_weight": float(raw.get("robustness_weight", 0.25)),
    }


def _load_yaml_mapping(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return payload


def _average_named_value(
    actuators: list[dict[str, Any]],
    path: tuple[str, str],
    key: str,
) -> float | None:
    values: list[float] = []
    for actuator in actuators:
        node = actuator.get(path[0], {})
        if not isinstance(node, dict):
            continue
        params = node.get(path[1], {})
        if not isinstance(params, dict):
            continue
        value = params.get(key)
        if isinstance(value, (int, float)):
            values.append(float(value))
    if not values:
        return None
    return sum(values) / len(values)


def _slot_count(actuators: list[dict[str, Any]]) -> int:
    counts = [
        max(
            1,
            int(
                actuator["end_effector"]["pickup_envelope"].get(
                    "slots",
                    actuator["end_effector"]["pickup_envelope"].get("head_count", 1),
                )
            ),
        )
        for actuator in actuators
    ]
    return max(1, int(round(statistics.mean(counts))))


def _mean_spacing(values: list[float], fallback: float) -> float:
    if len(values) < 2:
        return max(0.05, fallback)
    ordered = sorted(values)
    diffs = [ordered[idx] - ordered[idx - 1] for idx in range(1, len(ordered))]
    return max(0.05, sum(diffs) / len(diffs))


def _round_float(value: float) -> float:
    return round(float(value), 6)


def _actuator_anchor_y(actuator: dict[str, Any]) -> float:
    params = actuator.get("anchor", {}).get("params", {})
    if "anchor_y_m" in params:
        return float(params["anchor_y_m"])
    mount = params.get("mount_pt")
    if isinstance(mount, list) and len(mount) == 3:
        return float(mount[1])
    start = params.get("start_pt")
    end = params.get("end_pt")
    if isinstance(start, list) and len(start) == 3 and isinstance(end, list) and len(end) == 3:
        return 0.5 * (float(start[1]) + float(end[1]))
    return 0.0


def _average_mount_height(actuators: list[dict[str, Any]]) -> float | None:
    values: list[float] = []
    for actuator in actuators:
        params = actuator.get("anchor", {}).get("params", {})
        mount = params.get("mount_pt")
        if isinstance(mount, list) and len(mount) == 3:
            values.append(float(mount[2]))
    if not values:
        return None
    return sum(values) / len(values)


def _rigid_serial_total_length(actuator: dict[str, Any]) -> float:
    params = actuator.get("morphology", {}).get("params", {})
    link_lengths = params.get("link_lengths")
    if isinstance(link_lengths, list) and link_lengths:
        return sum(float(item) for item in link_lengths)
    rod_length = params.get("rod_length_m")
    if isinstance(rod_length, (int, float)):
        return float(rod_length)
    return 0.0


def _fixed_point_travel_proxy(actuators: list[dict[str, Any]], dims: dict[str, Any]) -> float | None:
    mount_xs: list[float] = []
    for actuator in actuators:
        params = actuator.get("anchor", {}).get("params", {})
        mount = params.get("mount_pt")
        if isinstance(mount, list) and len(mount) == 3:
            mount_xs.append(float(mount[0]))
    if not mount_xs:
        return None
    spread = max(mount_xs) - min(mount_xs)
    return max(0.1, spread if spread > 0.0 else 0.2 * float(dims["x_m"]))


def _fixed_point_lateral_proxy(
    actuators: list[dict[str, Any]],
    total_link_reach: float,
    dims: dict[str, Any],
) -> float | None:
    has_fixed_point = any(str(actuator.get("anchor", {}).get("type", "")) == "fixed_point" for actuator in actuators)
    if not has_fixed_point:
        return None
    if total_link_reach > 0.0:
        return max(0.35, 0.5 * total_link_reach)
    return max(0.35, 0.5 * float(dims["y_m"]))


def _rigid_serial_stroke_proxy(actuators: list[dict[str, Any]]) -> float | None:
    for actuator in actuators:
        params = actuator.get("morphology", {}).get("params", {})
        joint_types = params.get("joint_types")
        if isinstance(joint_types, list) and any(str(item).lower() == "revolute" for item in joint_types):
            return 180.0
    return None


def _normalize_machine_mapping(payload: dict[str, Any]) -> dict[str, Any]:
    machine = payload.get("machine")
    if isinstance(machine, dict):
        raw_machine = machine
    elif all(key in payload for key in ("workspace", "actuators", "coordination")):
        raw_machine = {
            "workspace": payload["workspace"],
            "actuators": payload["actuators"],
            "coordination": payload["coordination"],
        }
    else:
        raise ValueError("genotype payload must contain either 'machine' or top-level workspace/actuators/coordination")

    workspace = dict(raw_machine["workspace"])
    dims = dict(workspace.get("dims", {}))
    if "x_m" not in dims and "x_min" in dims and "x_max" in dims:
        dims["x_m"] = float(dims["x_max"]) - float(dims["x_min"])
    if "y_m" not in dims and "y_min" in dims and "y_max" in dims:
        dims["y_m"] = float(dims["y_max"]) - float(dims["y_min"])
    if "z_m" not in dims and "z_min" in dims and "z_max" in dims:
        dims["z_m"] = float(dims["z_max"]) - float(dims["z_min"])
    dims["x_min"] = float(dims.get("x_min", 0.0))
    dims["x_max"] = float(dims.get("x_max", dims["x_min"] + float(dims["x_m"])))
    dims["y_min"] = float(dims.get("y_min", 0.0))
    dims["y_max"] = float(dims.get("y_max", dims["y_min"] + float(dims["y_m"])))
    dims["z_min"] = float(dims.get("z_min", 0.0))
    dims["z_max"] = float(dims.get("z_max", dims["z_min"] + float(dims["z_m"])))
    workspace["dims"] = dims
    workspace["sources"] = [_normalize_workspace_region(item, idx) for idx, item in enumerate(workspace.get("sources", []))]
    workspace["destinations"] = [
        _normalize_workspace_region(item, idx) for idx, item in enumerate(workspace.get("destinations", []))
    ]
    workspace["obstacles"] = list(workspace.get("obstacles", []))

    raw_actuators = list(raw_machine.get("actuators", []))
    inherited_effector = next(
        (dict(actuator["end_effector"]) for actuator in raw_actuators if isinstance(actuator.get("end_effector"), dict)),
        None,
    )
    actuators: list[dict[str, Any]] = []
    for actuator in raw_actuators:
        normalized = dict(actuator)
        if not isinstance(normalized.get("end_effector"), dict):
            normalized["end_effector"] = dict(inherited_effector or _default_end_effector())
        actuators.append(normalized)

    return {
        "workspace": workspace,
        "actuators": actuators,
        "coordination": dict(raw_machine.get("coordination", {})),
    }


def _default_end_effector() -> dict[str, Any]:
    return {
        "type": "generic_proxy",
        "pickup_envelope": {"slots": 1},
        "payload_max": 1.0,
    }


def _shared_rail_heads(actuators: list[dict[str, Any]]) -> bool:
    if len(actuators) <= 1:
        return False
    signatures = {_anchor_signature(actuator) for actuator in actuators}
    return len(signatures) == 1 and None not in signatures


def _anchor_signature(actuator: dict[str, Any]) -> tuple[Any, ...] | None:
    anchor = actuator.get("anchor", {})
    params = anchor.get("params", {})
    start = params.get("start_pt")
    end = params.get("end_pt")
    if isinstance(start, list) and isinstance(end, list):
        return tuple(start + end)
    if "rail_travel_x_m" in params:
        return (
            params.get("anchor_x_m"),
            params.get("anchor_y_m"),
            params.get("rail_travel_x_m"),
        )
    return None


def _gantry_span_x(primary_actuator: dict[str, Any], dims: dict[str, Any]) -> float:
    params = primary_actuator.get("anchor", {}).get("params", {})
    start = params.get("start_pt")
    end = params.get("end_pt")
    if isinstance(start, list) and isinstance(end, list) and len(start) == 3 and len(end) == 3:
        dx = float(end[0]) - float(start[0])
        dy = float(end[1]) - float(start[1])
        dz = float(end[2]) - float(start[2])
        return max(0.1, (dx * dx + dy * dy + dz * dz) ** 0.5)
    return float(dims["x_m"])


def _normalize_workspace_region(item: Any, idx: int) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise ValueError("workspace region entries must be mappings")
    bounds = item.get("bounds")
    if isinstance(bounds, dict):
        center = [
            float(bounds.get("x_center", bounds.get("x_m", 0.0))),
            float(bounds.get("y_center", bounds.get("y_m", 0.0))),
            float(bounds.get("z_center", bounds.get("z_m", 0.0))),
        ]
        radius_m = float(bounds.get("radius", bounds.get("radius_m", 0.0)))
    elif isinstance(item.get("center"), list) and len(item.get("center", [])) == 3:
        center = [
            float(item["center"][0]),
            float(item["center"][1]),
            float(item["center"][2]),
        ]
        radius_m = float(item.get("radius_m", item.get("radius", 0.0)))
    else:
        center = [
            float(item.get("x_center", item.get("x_m", 0.0))),
            float(item.get("y_center", item.get("y_m", 0.0))),
            float(item.get("z_center", item.get("z_m", 0.0))),
        ]
        radius_m = float(item.get("radius", item.get("radius_m", 0.0)))
    return {
        "id": str(item.get("id", f"region_{idx}")),
        "center": center,
        "radius_m": radius_m,
    }


def _machine_geometry_facts(machine: dict[str, Any]) -> dict[str, Any]:
    workspace = machine["workspace"]
    dims = workspace["dims"]
    return {
        "workspace_bounds": {
            "x_min": float(dims["x_min"]),
            "x_max": float(dims["x_max"]),
            "y_min": float(dims["y_min"]),
            "y_max": float(dims["y_max"]),
            "z_min": float(dims["z_min"]),
            "z_max": float(dims["z_max"]),
        },
        "literal_footprint": {
            "x_m": float(dims["x_m"]),
            "y_m": float(dims["y_m"]),
            "z_m": float(dims["z_m"]),
        },
        "source_regions": [dict(item) for item in workspace.get("sources", [])],
        "destination_regions": [dict(item) for item in workspace.get("destinations", [])],
        "actuators": [_machine_actuator_geometry(actuator) for actuator in machine.get("actuators", [])],
    }


def _build_workspace_runtime(
    machine: dict[str, Any],
    machine_id: str,
    discretization: GeometryDiscretization,
) -> WorkspaceState:
    workspace = machine["workspace"]
    dims = workspace["dims"]
    return WorkspaceState(
        workspace_id=f"{machine_id}:workspace",
        workspace_type=str(workspace.get("type", "linear_lane")),
        bounds_min=(float(dims["x_min"]), float(dims["y_min"]), float(dims["z_min"])),
        bounds_max=(float(dims["x_max"]), float(dims["y_max"]), float(dims["z_max"])),
        sources=tuple(_workspace_region_runtime(item) for item in workspace.get("sources", [])),
        destinations=tuple(_workspace_region_runtime(item) for item in workspace.get("destinations", [])),
        obstacles=tuple(dict(item) for item in workspace.get("obstacles", [])),
        discretization=discretization,
    )


def _workspace_region_runtime(region: dict[str, Any]) -> WorkspaceRegion:
    center = region.get("center", [0.0, 0.0, 0.0])
    return WorkspaceRegion(
        region_id=str(region.get("id", "region")),
        center=(float(center[0]), float(center[1]), float(center[2])),
        radius_m=float(region.get("radius_m", 0.0)),
    )


def _build_actuator_runtime(
    *,
    family: str,
    actuator: dict[str, Any],
    actuator_idx: int,
    discretization: GeometryDiscretization,
) -> ActuatorRuntime:
    actuator_id = str(actuator.get("id", f"actuator_{actuator_idx}"))
    geometry_state = _build_runtime_actuator_state(actuator)
    morphology_family = str(actuator.get("morphology", {}).get("family", ""))
    morphology = _build_runtime_morphology(actuator)
    swept_volume = generate_swept_volume(
        morphology,
        geometry_state.to_geometry_state(),
        sample_count=discretization.spine_sample_count,
    )
    actuator_geometry = ActuatorGeometry(
        actuator_id=actuator_id,
        family=family,
        morphology_family=morphology_family,
        anchor_type=str(actuator.get("anchor", {}).get("type", "")),
        morphology=morphology,
        swept_volume=swept_volume,
        metadata={
            "dynamic_limits": dict(actuator.get("morphology", {}).get("dynamic_limits", {})),
            "end_effector": dict(actuator.get("end_effector", {})),
        },
    )
    buffer = generate_spatiotemporal_buffer(
        swept_volume,
        velocity=geometry_state.anchor_velocity,
        max_deceleration_m_per_s2=max(1e-6, geometry_state.max_deceleration_m_per_s2),
        control_latency_s=geometry_state.control_latency_s,
    )
    end_effector = actuator.get("end_effector", {})
    return ActuatorRuntime(
        actuator_id=actuator_id,
        anchor_type=str(actuator.get("anchor", {}).get("type", "")),
        end_effector_type=str(end_effector.get("type", "generic_proxy")),
        payload_max_kg=float(end_effector.get("payload_max", 0.0)),
        state=geometry_state,
        geometry=actuator_geometry,
        buffered_occupancy=BufferedOccupancy(
            actuator_id=actuator_id,
            base_volume=swept_volume,
            buffer=buffer,
            timestamp_s=geometry_state.timestamp_s,
        ),
        dynamic_limits=dict(actuator.get("morphology", {}).get("dynamic_limits", {})),
        metadata={
            "family": family,
            # Stage 6 native reachability reads literal anchor and morphology
            # parameters from the runtime object rather than round-tripping
            # back through family-level proxy scalars.
            "anchor_params": dict(actuator.get("anchor", {}).get("params", {})),
            "morphology_params": dict(actuator.get("morphology", {}).get("params", {})),
            "end_effector": dict(end_effector),
        },
    )


def _build_runtime_actuator_state(actuator: dict[str, Any]) -> ActuatorState:
    anchor = actuator.get("anchor", {})
    params = anchor.get("params", {})
    dynamic_limits = actuator.get("morphology", {}).get("dynamic_limits", {})
    return ActuatorState(
        internal_state=_runtime_internal_state(actuator),
        anchor_position=_runtime_anchor_position(params),
        anchor_velocity=(0.0, 0.0, 0.0),
        normal_force=(0.0, 0.0, -_runtime_normal_force_n(actuator)),
        traction_mu=float(anchor.get("traction_mu", 0.5)),
        max_deceleration_m_per_s2=float(
            dynamic_limits.get(
                "max_deceleration_m_per_s2",
                dynamic_limits.get("max_acceleration", dynamic_limits.get("max_acceleration_m_per_s2", 4.0)),
            )
        ),
        control_latency_s=float(dynamic_limits.get("control_latency_s", 0.02)),
        twist_rad=0.0,
        rib_scale=1.0,
        timestamp_s=0.0,
    )


def _build_runtime_morphology(actuator: dict[str, Any]) -> GeometryActuatorMorphology:
    morphology = actuator.get("morphology", {})
    params = morphology.get("params", {})
    family = str(morphology.get("family", ""))
    spine_length, link_lengths = _runtime_spine_and_links(family, params)
    base_radius = float(params.get("base_radius", params.get("base_radius_m", 0.05)))
    tip_radius = max(0.02, float(params.get("tip_radius_m", 0.7 * base_radius)))
    dynamic_limits = dict(morphology.get("dynamic_limits", {}))
    return GeometryActuatorMorphology(
        family=family,
        spine_length_m=spine_length,
        base_radius_m=base_radius,
        tip_radius_m=tip_radius,
        link_lengths_m=link_lengths,
        dynamic_limits=dynamic_limits,
        mass_kg=float(dynamic_limits.get("mass_kg", _runtime_mass_kg(family, spine_length, link_lengths))),
    )


def _runtime_internal_state(actuator: dict[str, Any]) -> tuple[float, ...]:
    morphology = actuator.get("morphology", {})
    family = str(morphology.get("family", ""))
    params = morphology.get("params", {})
    if family == "rigid_serial":
        link_lengths = params.get("link_lengths")
        if isinstance(link_lengths, list) and link_lengths:
            return tuple(0.0 for _ in link_lengths)
        return (0.0,)
    if family == "spine_sweep":
        spine_length, _ = _runtime_spine_and_links(family, params)
        stroke_angle = float(params.get("stroke_angle_deg", 0.0))
        curvature = math.radians(stroke_angle) / max(0.25, spine_length) if stroke_angle > 0.0 else 0.0
        return (1.0, curvature)
    return (1.0,)


def _runtime_anchor_position(params: dict[str, Any]) -> tuple[float, float, float]:
    mount = params.get("mount_pt")
    if isinstance(mount, list) and len(mount) == 3:
        return (float(mount[0]), float(mount[1]), float(mount[2]))
    start = params.get("start_pt")
    if isinstance(start, list) and len(start) == 3:
        return (float(start[0]), float(start[1]), float(start[2]))
    return (
        float(params.get("anchor_x_m", 0.0)),
        float(params.get("anchor_y_m", 0.0)),
        0.0,
    )


def _runtime_normal_force_n(actuator: dict[str, Any]) -> float:
    dynamic_limits = actuator.get("morphology", {}).get("dynamic_limits", {})
    mass_kg = float(dynamic_limits.get("mass_kg", 4.0))
    return max(90.0, 2.4 * mass_kg * 9.81)


def _runtime_spine_and_links(family: str, params: dict[str, Any]) -> tuple[float, tuple[float, ...]]:
    if family == "rigid_serial":
        link_lengths = params.get("link_lengths")
        if isinstance(link_lengths, list) and link_lengths:
            links = tuple(float(item) for item in link_lengths)
            return (sum(links), links)
        rod_length = float(params.get("rod_length_m", params.get("extended_length", 0.5)))
        return (rod_length, (rod_length,))
    if family == "spine_sweep":
        spine_length = float(
            params.get(
                "spine_length_m",
                params.get("travel_x_m", params.get("extended_length", params.get("rod_length_m", 0.8))),
            )
        )
        return (spine_length, tuple())
    telescoping_length = float(
        params.get(
            "extended_length",
            params.get("travel_z_m", params.get("travel_x_m", params.get("travel_y_m", 1.0))),
        )
    )
    return (telescoping_length, tuple())


def _runtime_mass_kg(family: str, spine_length: float, link_lengths: tuple[float, ...]) -> float:
    if family == "rigid_serial":
        return 1.4 + 0.9 * max(1, len(link_lengths)) + 0.6 * spine_length
    if family == "spine_sweep":
        return 2.0 + 0.8 * spine_length
    return 2.2 + 0.7 * spine_length


def _machine_actuator_geometry(actuator: dict[str, Any]) -> dict[str, Any]:
    anchor = actuator.get("anchor", {})
    params = anchor.get("params", {})
    morphology = actuator.get("morphology", {})
    morphology_params = morphology.get("params", {})
    pickup = actuator.get("end_effector", {}).get("pickup_envelope", {})
    start = _vector3_or_none(params.get("start_pt"))
    end = _vector3_or_none(params.get("end_pt"))
    mount = _vector3_or_none(params.get("mount_pt"))
    return {
        "id": str(actuator.get("id", "")),
        "anchor_type": str(anchor.get("type", "")),
        "morphology_family": str(morphology.get("family", "")),
        "start_pt": start,
        "end_pt": end,
        "mount_pt": mount,
        "anchor_x_m": _optional_number(params.get("anchor_x_m")),
        "anchor_y_m": _optional_number(params.get("anchor_y_m")),
        "rail_travel_x_m": _optional_number(params.get("rail_travel_x_m")),
        "traction_mu": float(anchor.get("traction_mu", 0.0)),
        "reach_length_m": _actuator_reach_length(morphology_params),
        "travel_x_m": _optional_number(morphology_params.get("travel_x_m")),
        "travel_y_m": _optional_number(morphology_params.get("travel_y_m")),
        "travel_z_m": _optional_number(
            morphology_params.get("travel_z_m", morphology_params.get("z_lift_m"))
        ),
        "stroke_angle_deg": _optional_number(morphology_params.get("stroke_angle_deg")),
        "pickup_radius_m": _optional_number(
            pickup.get("radius", pickup.get("radius_m", pickup.get("z_depth", 0.0)))
        ),
    }


def _actuator_reach_length(morphology_params: dict[str, Any]) -> float:
    link_lengths = morphology_params.get("link_lengths")
    if isinstance(link_lengths, list) and link_lengths:
        return round(sum(float(item) for item in link_lengths), 6)
    for key in ("rod_length_m", "extended_length", "travel_y_m", "travel_z_m"):
        value = morphology_params.get(key)
        if isinstance(value, (int, float)):
            return float(value)
    return 0.0


def _vector3_or_none(value: Any) -> list[float] | None:
    if isinstance(value, list) and len(value) == 3:
        return [float(value[0]), float(value[1]), float(value[2])]
    return None


def _optional_number(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    return None
