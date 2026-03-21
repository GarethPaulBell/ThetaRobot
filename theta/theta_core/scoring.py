from dataclasses import dataclass
from typing import Any

from .candidate_geometry import estimate_family_footprint, per_mover_end_effectors, total_end_effectors


@dataclass(frozen=True)
class ScoreBreakdown:
    capex: float
    complexity: float
    score: float
    utility_score: float | None
    score_mode: str
    throughput_reward: float
    throughput_deficit_penalty: float
    capex_penalty: float
    complexity_penalty: float
    conflict_penalty_component: float
    waiting_penalty: float
    utilisation_imbalance_penalty: float


@dataclass(frozen=True)
class DeploymentProfile:
    capex: float
    complexity: float
    mechanical_capex_cost: float
    controls_capex_cost: float
    sensing_capex_cost: float
    commissioning_capex_cost: float
    controls_architecture_burden: float
    sensing_instrumentation_burden: float
    commissioning_burden: float
    maintenance_burden: float
    integration_burden: float
    dominant_capex_driver: str
    dominant_complexity_driver: str


def throughput_regime_metrics(throughput: float, throughput_target: float) -> dict[str, float | bool]:
    attainment = 0.0
    shortfall = 0.0
    if throughput_target > 0.0:
        attainment = throughput / throughput_target
        shortfall = max(0.0, throughput_target - throughput) / throughput_target
    return {
        "throughput_attainment_fraction": round(attainment, 6),
        "throughput_shortfall_fraction": round(shortfall, 6),
        "meets_throughput_target": throughput >= throughput_target,
    }


def estimate_deployment_profile(
    candidate: dict[str, Any],
    cost_model_cfg: dict[str, Any],
    *,
    mover_utilisation: float = 0.0,
    waiting_time_s: float = 0.0,
) -> DeploymentProfile:
    context = _deployment_context(candidate)
    mechanical_capex = _mechanical_capex_cost(candidate, cost_model_cfg, context)
    controls_capex = _controls_capex_cost(cost_model_cfg, context)
    sensing_capex = _sensing_capex_cost(cost_model_cfg, context)
    commissioning_capex = _commissioning_capex_cost(cost_model_cfg, context)
    capex = mechanical_capex + controls_capex + sensing_capex + commissioning_capex

    controls_burden = round(
        0.35 * context["motion_axis_count"]
        + 0.28 * context["actuator_count"]
        + 0.24 * context["shared_zone_links"]
        + 0.2 * context["coordination_scale"],
        6,
    )
    sensing_burden = round(
        0.3 * context["end_effector_count"]
        + 0.2 * context["actuator_count"]
        + 0.18 * context["dense_array_penalty"]
        + 0.14 * context["shared_zone_links"],
        6,
    )
    commissioning_burden = round(
        0.22 * context["motion_axis_count"]
        + 0.18 * context["end_effector_count"]
        + 0.22 * context["shared_zone_links"]
        + 0.16 * context["family_calibration_factor"]
        + 0.12 * context["footprint_m2"],
        6,
    )
    maintenance_burden = round(
        0.18 * context["motion_axis_count"]
        + 0.15 * context["end_effector_count"]
        + 0.15 * context["linear_rail_count"]
        + 0.18 * context["rotary_joint_count"]
        + 0.2 * context["dense_array_penalty"]
        + 0.18 * float(mover_utilisation),
        6,
    )
    integration_burden = round(
        0.24 * context["actuator_count"]
        + 0.25 * context["shared_zone_links"]
        + 0.2 * context["coordination_scale"]
        + 0.18 * context["dense_array_penalty"]
        + 0.12 * float(mover_utilisation)
        + 0.08 * max(0.0, float(waiting_time_s)),
        6,
    )
    burden_weights = cost_model_cfg.get("deployment_complexity_weights", {})
    complexity = (
        controls_burden * float(burden_weights.get("controls_architecture", 1.0))
        + sensing_burden * float(burden_weights.get("sensing_instrumentation", 0.8))
        + commissioning_burden * float(burden_weights.get("commissioning", 0.9))
        + maintenance_burden * float(burden_weights.get("maintenance", 0.85))
        + integration_burden * float(burden_weights.get("integration", 1.0))
    )
    capex_components = {
        "mechanical_capex_cost": mechanical_capex,
        "controls_capex_cost": controls_capex,
        "sensing_capex_cost": sensing_capex,
        "commissioning_capex_cost": commissioning_capex,
    }
    complexity_components = {
        "controls_architecture_burden": controls_burden,
        "sensing_instrumentation_burden": sensing_burden,
        "commissioning_burden": commissioning_burden,
        "maintenance_burden": maintenance_burden,
        "integration_burden": integration_burden,
    }
    return DeploymentProfile(
        capex=round(capex, 6),
        complexity=round(complexity, 6),
        mechanical_capex_cost=round(mechanical_capex, 6),
        controls_capex_cost=round(controls_capex, 6),
        sensing_capex_cost=round(sensing_capex, 6),
        commissioning_capex_cost=round(commissioning_capex, 6),
        controls_architecture_burden=controls_burden,
        sensing_instrumentation_burden=sensing_burden,
        commissioning_burden=commissioning_burden,
        maintenance_burden=maintenance_burden,
        integration_burden=integration_burden,
        dominant_capex_driver=max(capex_components, key=capex_components.get),
        dominant_complexity_driver=max(complexity_components, key=complexity_components.get),
    )


def estimate_capex(candidate: dict[str, Any], cost_model_cfg: dict[str, Any]) -> float:
    return estimate_deployment_profile(candidate, cost_model_cfg).capex


def estimate_complexity(
    candidate: dict[str, Any],
    mover_utilisation: float,
    waiting_time_s: float,
    cost_model_cfg: dict[str, Any],
) -> float:
    return estimate_deployment_profile(
        candidate,
        cost_model_cfg,
        mover_utilisation=mover_utilisation,
        waiting_time_s=waiting_time_s,
    ).complexity


def _deployment_context(candidate: dict[str, Any]) -> dict[str, float | int | str]:
    machine = candidate.get("machine_genotype")
    family = str(candidate.get("family", ""))
    movers = int(candidate.get("mover_count", 1))
    params = candidate.get("parameters", {})
    chain_template = list(candidate.get("chain_template", []))
    footprint_x, footprint_y = estimate_family_footprint(candidate)
    footprint_m2 = max(0.1, footprint_x * footprint_y)
    if isinstance(machine, dict):
        actuators = [item for item in machine.get("actuators", []) if isinstance(item, dict)]
        coordination = machine.get("coordination", {}) if isinstance(machine.get("coordination", {}), dict) else {}
        actuator_count = max(1, len(actuators))
        end_effector_count = sum(_actuator_effector_slots(actuator) for actuator in actuators)
        linear_rail_count = sum(1 for actuator in actuators if str(actuator.get("anchor", {}).get("type", "")) == "linear_rail")
        rotary_joint_count = 0
        linear_motion_axes = linear_rail_count
        for actuator in actuators:
            morphology = actuator.get("morphology", {})
            morph_family = str(morphology.get("family", ""))
            morph_params = morphology.get("params", {}) if isinstance(morphology.get("params", {}), dict) else {}
            joint_types = morph_params.get("joint_types", [])
            if isinstance(joint_types, (list, tuple)) and joint_types:
                rotary_joint_count += sum(1 for item in joint_types if str(item) == "revolute")
                linear_motion_axes += sum(1 for item in joint_types if str(item).startswith("linear"))
            elif morph_family == "rigid_serial":
                rotary_joint_count += max(1, int(morph_params.get("links", 1)))
            elif morph_family == "telescoping":
                linear_motion_axes += max(1, int(morph_params.get("stages", 1)))
            else:
                linear_motion_axes += 1
        shared_zone_links = len(coordination.get("overlap_graph", []))
        coordination_mode = str(coordination.get("mode", "independent"))
    else:
        actuator_count = max(1, movers)
        end_effector_count = max(1, total_end_effectors(candidate))
        linear_motion_axes = sum(1 for item in chain_template if str(item).startswith("linear_")) * max(1, movers)
        rotary_joint_count = sum(1 for item in chain_template if str(item) == "rotary") * max(1, movers)
        linear_rail_count = linear_motion_axes
        shared_zone_links = max(0, movers - 1)
        coordination_mode = "shared_zone" if movers > 1 else "independent"
    motion_axis_count = max(1, int(linear_motion_axes + rotary_joint_count))
    dense_array_penalty = _dense_array_penalty(family, params)
    family_calibration_factor = {
        "cartesian_multi_arm": 1.0,
        "gantry_multi_head": 1.1,
        "rod_link_grabber_array": 1.2,
    }.get(family, 1.0)
    coordination_scale = 1.0 if coordination_mode == "shared_zone" else 0.55
    return {
        "family": family,
        "movers": max(1, movers),
        "actuator_count": actuator_count,
        "end_effector_count": max(1, int(end_effector_count)),
        "linear_rail_count": max(0, int(linear_rail_count)),
        "rotary_joint_count": max(0, int(rotary_joint_count)),
        "motion_axis_count": motion_axis_count,
        "shared_zone_links": max(0, int(shared_zone_links)),
        "coordination_mode": coordination_mode,
        "coordination_scale": coordination_scale,
        "dense_array_penalty": dense_array_penalty,
        "family_calibration_factor": family_calibration_factor,
        "footprint_m2": footprint_m2,
        "footprint_x_m": max(0.1, float(footprint_x)),
    }


def _mechanical_capex_cost(
    candidate: dict[str, Any],
    cost_model_cfg: dict[str, Any],
    context: dict[str, float | int | str],
) -> float:
    costs = cost_model_cfg["component_costs"]
    structure_costs = cost_model_cfg.get("structure_costs", {})
    control_cabinet_costs = cost_model_cfg.get("control_cabinet_costs", {})
    installation_costs = cost_model_cfg.get("installation_costs", {})
    utility_routing_costs = cost_model_cfg.get("utility_routing_costs", {})
    footprint_cfg = cost_model_cfg.get("footprint_penalty", {})
    family = str(context["family"])
    movers = int(context["movers"])
    end_effectors = int(context["end_effector_count"])
    linear_axes = int(context["linear_rail_count"])
    rotary_joints = int(context["rotary_joint_count"])
    motion_axes = int(context["motion_axis_count"])
    total = (
        linear_axes * float(costs["linear_axis"])
        + rotary_joints * float(costs["rotary_joint"])
        + end_effectors * float(costs["gripper"])
        + movers * float(costs["controller_channel"])
    )
    footprint_m2 = float(context["footprint_m2"])
    total += float(structure_costs.get("frame_base", 0.0))
    total += footprint_m2 * float(structure_costs.get("frame_per_m2", 0.0))
    total += float(control_cabinet_costs.get("base", 0.0))
    total += motion_axes * float(control_cabinet_costs.get("per_motion_axis", 0.0))
    total += max(1, per_mover_end_effectors(candidate)) * float(control_cabinet_costs.get("per_effector_bank", 0.0))
    total += float(installation_costs.get("base", 0.0))
    total += footprint_m2 * float(installation_costs.get("per_m2", 0.0))
    total += movers * float(installation_costs.get("per_mover", 0.0))
    total += float(utility_routing_costs.get("base", 0.0))
    total += movers * float(utility_routing_costs.get("per_mover", 0.0))
    total += end_effectors * float(utility_routing_costs.get("per_effector", 0.0))
    if family == "gantry_multi_head":
        total += float(context["footprint_x_m"]) * float(structure_costs.get("gantry_beam_per_m", 0.0))
        total += float(context["footprint_x_m"]) * float(installation_costs.get("gantry_alignment_per_m", 0.0))
    elif family == "cartesian_multi_arm":
        total += movers * float(structure_costs.get("cartesian_arm_mount", 0.0))
        total += movers * float(installation_costs.get("cartesian_square_up_per_mover", 0.0))
    elif family == "rod_link_grabber_array":
        total += movers * float(structure_costs.get("rod_support_per_mover", 0.0))
        total += movers * float(installation_costs.get("rod_calibration_per_mover", 0.0))
    if footprint_cfg.get("enabled", False):
        total += footprint_m2 * float(footprint_cfg.get("per_m2", 0.0))
    return round(total, 6)


def _controls_capex_cost(cost_model_cfg: dict[str, Any], context: dict[str, float | int | str]) -> float:
    cfg = cost_model_cfg.get("controls_integration_costs", {})
    total = float(cfg.get("base", 0.0))
    total += int(context["motion_axis_count"]) * float(cfg.get("per_motion_axis", 0.0))
    total += int(context["actuator_count"]) * float(cfg.get("per_actuator", 0.0))
    total += int(context["movers"]) * float(cfg.get("per_mover", 0.0))
    total += int(context["shared_zone_links"]) * float(cfg.get("per_shared_zone_link", 0.0))
    if str(context["coordination_mode"]) == "shared_zone":
        total += float(cfg.get("shared_zone_supervisor", 0.0))
    return round(total, 6)


def _sensing_capex_cost(cost_model_cfg: dict[str, Any], context: dict[str, float | int | str]) -> float:
    cfg = cost_model_cfg.get("sensing_instrumentation_costs", {})
    total = float(cfg.get("base", 0.0))
    total += int(context["actuator_count"]) * float(cfg.get("per_actuator", 0.0))
    total += int(context["end_effector_count"]) * float(cfg.get("per_effector", 0.0))
    total += int(context["shared_zone_links"]) * float(cfg.get("per_shared_zone_link", 0.0))
    total += float(context["dense_array_penalty"]) * float(cfg.get("dense_array_monitoring", 0.0))
    return round(total, 6)


def _commissioning_capex_cost(cost_model_cfg: dict[str, Any], context: dict[str, float | int | str]) -> float:
    cfg = cost_model_cfg.get("deployment_labor", {})
    family_hours = cfg.get("family_calibration_hours", {})
    hours = float(cfg.get("commissioning_base_hours", 0.0))
    hours += int(context["motion_axis_count"]) * float(cfg.get("per_motion_axis_hours", 0.0))
    hours += int(context["end_effector_count"]) * float(cfg.get("per_effector_hours", 0.0))
    hours += int(context["shared_zone_links"]) * float(cfg.get("shared_zone_coordination_hours", 0.0))
    hours += float(family_hours.get(str(context["family"]), 0.0))
    hours += float(context["footprint_m2"]) * float(cfg.get("per_m2_hours", 0.0))
    return round(hours * float(cfg.get("engineering_rate_per_hour", 0.0)), 6)


def _actuator_effector_slots(actuator: dict[str, Any]) -> int:
    end_effector = actuator.get("end_effector", {})
    if not isinstance(end_effector, dict):
        return 1
    envelope = end_effector.get("pickup_envelope", {})
    if not isinstance(envelope, dict):
        return 1
    return max(1, int(envelope.get("slots", envelope.get("head_count", 1))))


def _dense_array_penalty(family: str, params: dict[str, Any]) -> float:
    if family == "gantry_multi_head":
        return max(0.0, 0.18 - float(params.get("head_spacing_m", 0.18))) / 0.18
    if family == "cartesian_multi_arm":
        return max(0.0, 0.24 - float(params.get("arm_spacing_m", 0.24))) / 0.24
    if family == "rod_link_grabber_array":
        return max(0.0, 0.5 - float(params.get("pivot_spacing_m", 0.5))) / 0.5
    return 0.0


def score_candidate(
    throughput: float,
    throughput_target: float,
    capex: float,
    complexity: float,
    conflicts: float,
    waiting_time_s: float,
    mover_utilisation: float,
    scoring_cfg: dict[str, Any],
) -> ScoreBreakdown:
    mode = str(scoring_cfg.get("scoring_mode", "ranking_tradeoff"))
    utility_cfg = scoring_cfg.get("utility_score", {})
    utility = None
    if utility_cfg.get("enabled", False):
        alpha = float(utility_cfg.get("alpha", 0.000001))
        beta = float(utility_cfg.get("beta", 0.25))
        gamma = float(utility_cfg.get("gamma", 2.0))
        utility = round(throughput - alpha * capex - beta * complexity - gamma * conflicts, 6)

    if mode == "constrained_cost_minimisation":
        deficit = max(0.0, throughput_target - throughput)
        large_penalty = 1_000_000.0 * deficit
        primary = -capex - large_penalty
        throughput_reward = 0.0
        throughput_deficit_penalty = -large_penalty
        capex_penalty = -capex
        complexity_penalty = 0.0
        conflict_penalty_component = 0.0
        waiting_penalty = 0.0
        utilisation_penalty = 0.0
    elif mode == "ranking_tradeoff":
        objective = scoring_cfg.get("primary_objective", {})
        throughput_weight = float(objective.get("throughput_weight", 40000.0))
        deficit_weight = float(objective.get("throughput_deficit_weight", 60000.0))
        capex_weight = float(objective.get("capex_weight", 1.0))
        complexity_weight = float(objective.get("complexity_weight", 1200.0))
        conflict_weight = float(objective.get("conflict_weight", 9000.0))
        waiting_weight = float(objective.get("waiting_time_weight", 1500.0))
        utilisation_target = float(objective.get("utilisation_target", 0.82))
        utilisation_balance_weight = float(objective.get("utilisation_balance_weight", 1200.0))
        deficit = max(0.0, throughput_target - throughput)
        utilisation_gap = abs(utilisation_target - mover_utilisation)
        throughput_reward = throughput_weight * throughput
        throughput_deficit_penalty = -deficit_weight * deficit
        capex_penalty = -capex_weight * capex
        complexity_penalty = -complexity_weight * complexity
        conflict_penalty_component = -conflict_weight * conflicts
        waiting_penalty = -waiting_weight * waiting_time_s
        utilisation_penalty = -utilisation_balance_weight * utilisation_gap
        primary = (
            throughput_reward
            + throughput_deficit_penalty
            + capex_penalty
            + complexity_penalty
            + conflict_penalty_component
            + waiting_penalty
            + utilisation_penalty
        )
    else:
        if utility is None:
            raise ValueError(f"Unsupported scoring mode without utility: {mode}")
        primary = utility
        throughput_reward = utility
        throughput_deficit_penalty = 0.0
        capex_penalty = 0.0
        complexity_penalty = 0.0
        conflict_penalty_component = 0.0
        waiting_penalty = 0.0
        utilisation_penalty = 0.0

    return ScoreBreakdown(
        capex=capex,
        complexity=complexity,
        score=round(primary, 6),
        utility_score=utility,
        score_mode=mode,
        throughput_reward=round(throughput_reward, 6),
        throughput_deficit_penalty=round(throughput_deficit_penalty, 6),
        capex_penalty=round(capex_penalty, 6),
        complexity_penalty=round(complexity_penalty, 6),
        conflict_penalty_component=round(conflict_penalty_component, 6),
        waiting_penalty=round(waiting_penalty, 6),
        utilisation_imbalance_penalty=round(utilisation_penalty, 6),
    )


def estimate_footprint_m2(candidate: dict[str, Any]) -> float:
    x, y = estimate_family_footprint(candidate)
    return max(0.1, x * y)
