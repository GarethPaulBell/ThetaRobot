from dataclasses import dataclass
from typing import Any

from .architecture_language import evaluate_numeric_model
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


def estimate_capex(candidate: dict[str, Any], cost_model_cfg: dict[str, Any]) -> float:
    costs = cost_model_cfg["component_costs"]
    structure_costs = cost_model_cfg.get("structure_costs", {})
    integration_costs = cost_model_cfg.get("integration_costs", {})
    control_cabinet_costs = cost_model_cfg.get("control_cabinet_costs", {})
    installation_costs = cost_model_cfg.get("installation_costs", {})
    utility_routing_costs = cost_model_cfg.get("utility_routing_costs", {})
    maintenance_penalties = cost_model_cfg.get("maintenance_penalties", {})
    service_access_penalties = cost_model_cfg.get("service_access_penalties", {})
    params = candidate.get("parameters", {})
    movers = int(candidate["mover_count"])
    family = str(candidate.get("family", ""))
    grippers_per_mover = max(1, per_mover_end_effectors(candidate))
    grippers = max(1, total_end_effectors(candidate))
    joints_per_mover = max(1, len(candidate.get("chain_template", [])) - 1)

    linear_axes = 0
    rotary_joints = 0
    for item in candidate.get("chain_template", []):
        if str(item).startswith("linear_"):
            linear_axes += 1
        if str(item) == "rotary":
            rotary_joints += 1
    linear_axes *= movers
    rotary_joints *= movers

    total = (
        linear_axes * float(costs["linear_axis"])
        + rotary_joints * float(costs["rotary_joint"])
        + grippers * float(costs["gripper"])
        + movers * float(costs["controller_channel"])
        + joints_per_mover * movers * 100.0
    )
    footprint_x, footprint_y = estimate_family_footprint(candidate)
    footprint_m2 = max(0.1, footprint_x * footprint_y)
    total += float(structure_costs.get("frame_base", 0.0))
    total += footprint_m2 * float(structure_costs.get("frame_per_m2", 0.0))
    total += float(integration_costs.get("controller_base", 0.0))
    total += movers * float(integration_costs.get("per_mover", 0.0))
    total += grippers * float(integration_costs.get("per_effector", 0.0))
    total += float(integration_costs.get("safety_base", 0.0))
    total += float(control_cabinet_costs.get("base", 0.0))
    total += (linear_axes + rotary_joints) * float(control_cabinet_costs.get("per_motion_axis", 0.0))
    total += max(1, grippers_per_mover) * float(control_cabinet_costs.get("per_effector_bank", 0.0))
    total += float(installation_costs.get("base", 0.0))
    total += footprint_m2 * float(installation_costs.get("per_m2", 0.0))
    total += movers * float(installation_costs.get("per_mover", 0.0))
    total += float(utility_routing_costs.get("base", 0.0))
    total += movers * float(utility_routing_costs.get("per_mover", 0.0))
    total += grippers * float(utility_routing_costs.get("per_effector", 0.0))
    if family == "gantry_multi_head":
        total += footprint_x * float(structure_costs.get("gantry_beam_per_m", 0.0))
        total += footprint_x * float(installation_costs.get("gantry_alignment_per_m", 0.0))
    elif family == "cartesian_multi_arm":
        total += movers * float(structure_costs.get("cartesian_arm_mount", 0.0))
        total += movers * float(installation_costs.get("cartesian_square_up_per_mover", 0.0))
    elif family == "rod_link_grabber_array":
        total += movers * float(structure_costs.get("rod_support_per_mover", 0.0))
        total += movers * float(installation_costs.get("rod_calibration_per_mover", 0.0))
    footprint_cfg = cost_model_cfg.get("footprint_penalty", {})
    if footprint_cfg.get("enabled", False):
        total += footprint_m2 * float(footprint_cfg.get("per_m2", 0.0))
    if grippers_per_mover > 1:
        total += movers * max(0, grippers_per_mover - 1) * 90.0
    total *= float(maintenance_penalties.get(family, 1.0))
    total *= float(service_access_penalties.get(family, 1.0))
    return round(total, 6)


def estimate_complexity(
    candidate: dict[str, Any],
    mover_utilisation: float,
    waiting_time_s: float,
    cost_model_cfg: dict[str, Any],
) -> float:
    w = cost_model_cfg.get("complexity_weights", {})
    complexity_model = candidate.get("complexity_model", {})
    movers = int(candidate["mover_count"])
    chain_template = list(candidate.get("chain_template", []))
    params = candidate.get("parameters", {})
    mover_units = evaluate_numeric_model(
        complexity_model.get("mover_units", {"mode": "mover_count_scaled", "scale": 1.0}),
        params,
        movers,
        chain_template,
    )
    joint_units = evaluate_numeric_model(
        complexity_model.get("joint_units", {"mode": "chain_length_scaled", "scale": 1.0}),
        params,
        movers,
        chain_template,
    )
    end_effector_units = evaluate_numeric_model(
        complexity_model.get("end_effector_units", {"mode": "constant", "value": 1.0}),
        params,
        movers,
        chain_template,
    )
    coordination_scale = evaluate_numeric_model(
        complexity_model.get("coordination_scale", {"mode": "constant", "value": 1.0}),
        params,
        movers,
        chain_template,
    )
    complexity = (
        mover_units * float(w.get("mover", 1.0))
        + joint_units * float(w.get("joint", 0.8))
        + end_effector_units * float(w.get("end_effector", 0.6))
        + coordination_scale * (mover_utilisation + waiting_time_s) * float(w.get("coordination_link", 0.5))
    )
    return round(complexity, 6)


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
