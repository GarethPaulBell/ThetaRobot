from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from theta_core.scoring import estimate_capex, score_candidate, throughput_regime_metrics


def _authoritative_run_files(root: Path) -> list[Path]:
    latest = root / "results" / "reports" / "latest_run.json"
    if latest.exists():
        payload = json.loads(latest.read_text(encoding="utf-8"))
        return [Path(p) for p in payload.get("run_files", []) if Path(p).exists()]
    return sorted((root / "results" / "runs").glob("run_*/seed_*/run.json"))


def summarize_sensitivity(run_files: list[Path]) -> dict[str, Any]:
    seed_payloads = [_load_seed_payload(path) for path in run_files]
    if not seed_payloads:
        return {"run_count": 0, "scenarios": []}

    base_cfg = seed_payloads[0]["config_snapshot"]
    proof_cfg = base_cfg["proof_point"]
    baseline_family = str(proof_cfg["baseline"]["family"])
    throughput_target = float(base_cfg["scoring"]["primary_objective"]["throughput_target_fruit_per_s"])
    mild_cost_fraction = float(base_cfg["scoring"]["classification_rules"].get("mild_cost_perturbation_fraction", 0.15))
    regime_cfg = base_cfg["scoring"].get("regime_analysis", {})
    weight_fraction = float(regime_cfg.get("weight_perturbation_fraction", 0.2))
    target_fractions = [
        float(value)
        for value in regime_cfg.get("sensitivity_target_fractions", [0.25, 0.5, 0.75, 1.0])
    ]
    calibrated_target = _derive_calibrated_target(seed_payloads, base_cfg["scoring"])

    scenarios = [
        {
            "name": "base",
            "description": "Current scoring and cost coefficients",
            "scoring": base_cfg["scoring"],
            "cost_model": base_cfg["cost_model"],
        },
    ]
    for fraction in target_fractions:
        if abs(fraction - 1.0) < 1e-9:
            continue
        scenarios.append(
            {
                "name": f"throughput_target_x{int(round(fraction * 100)):03d}",
                "description": f"Set throughput target to {fraction:.0%} of base target",
                "scoring": _with_throughput_target(base_cfg["scoring"], throughput_target * fraction),
                "cost_model": base_cfg["cost_model"],
            }
        )
    scenarios.append(
        {
            "name": "observed_contested_regime",
            "description": "Reweight scoring around an empirically contested throughput band",
            "scoring": _with_calibrated_contested_regime(base_cfg["scoring"], calibrated_target),
            "cost_model": base_cfg["cost_model"],
            "derived_target_fruit_per_s": calibrated_target,
        }
    )
    for weight_name in ("complexity_weight", "conflict_weight", "waiting_time_weight"):
        scenarios.append(
            {
                "name": f"{weight_name}_up",
                "description": f"Increase {weight_name} by {weight_fraction:.0%}",
                "scoring": _with_primary_weight(base_cfg["scoring"], weight_name, 1.0 + weight_fraction),
                "cost_model": base_cfg["cost_model"],
            }
        )
        scenarios.append(
            {
                "name": f"{weight_name}_down",
                "description": f"Decrease {weight_name} by {weight_fraction:.0%}",
                "scoring": _with_primary_weight(base_cfg["scoring"], weight_name, 1.0 - weight_fraction),
                "cost_model": base_cfg["cost_model"],
            }
        )
    for component in ("linear_axis", "rotary_joint", "gripper", "controller_channel"):
        scenarios.append(
            {
                "name": f"{component}_cost_up",
                "description": f"Increase {component} cost by {mild_cost_fraction:.0%}",
                "scoring": base_cfg["scoring"],
                "cost_model": _with_component_cost(base_cfg["cost_model"], component, 1.0 + mild_cost_fraction),
            }
        )
        scenarios.append(
            {
                "name": f"{component}_cost_down",
                "description": f"Decrease {component} cost by {mild_cost_fraction:.0%}",
                "scoring": base_cfg["scoring"],
                "cost_model": _with_component_cost(base_cfg["cost_model"], component, 1.0 - mild_cost_fraction),
            }
        )
    for group in (
        "control_cabinet_costs",
        "installation_costs",
        "utility_routing_costs",
        "service_access_penalties",
    ):
        scenarios.append(
            {
                "name": f"{group}_up",
                "description": f"Increase {group} by {mild_cost_fraction:.0%}",
                "scoring": base_cfg["scoring"],
                "cost_model": _with_cost_group_scale(base_cfg["cost_model"], group, 1.0 + mild_cost_fraction),
            }
        )
        scenarios.append(
            {
                "name": f"{group}_down",
                "description": f"Decrease {group} by {mild_cost_fraction:.0%}",
                "scoring": base_cfg["scoring"],
                "cost_model": _with_cost_group_scale(base_cfg["cost_model"], group, 1.0 - mild_cost_fraction),
            }
        )

    base_winner = None
    out_scenarios: list[dict[str, Any]] = []
    for scenario in scenarios:
        scenario_result = _evaluate_scenario(
            seed_payloads=seed_payloads,
            scoring_cfg=scenario["scoring"],
            cost_model_cfg=scenario["cost_model"],
            baseline_family=baseline_family,
        )
        if scenario["name"] == "base":
            base_winner = scenario_result.get("dominant_winner_family")
        if "derived_target_fruit_per_s" in scenario:
            scenario_result["derived_target_fruit_per_s"] = scenario["derived_target_fruit_per_s"]
        scenario_result["name"] = scenario["name"]
        scenario_result["description"] = scenario["description"]
        out_scenarios.append(scenario_result)

    winner_changed = [
        scenario["name"]
        for scenario in out_scenarios
        if scenario["name"] != "base" and scenario.get("dominant_winner_family") != base_winner
    ]
    return {
        "run_count": len(run_files),
        "baseline_family": baseline_family,
        "base_winner_family": base_winner,
        "base_regime_label": next(
            (scenario.get("regime_label") for scenario in out_scenarios if scenario["name"] == "base"),
            None,
        ),
        "winner_changed_scenarios": winner_changed,
        "scenario_count": len(out_scenarios),
        "scenarios": out_scenarios,
    }


def _evaluate_scenario(
    seed_payloads: list[dict[str, Any]],
    scoring_cfg: dict[str, Any],
    cost_model_cfg: dict[str, Any],
    baseline_family: str,
) -> dict[str, Any]:
    winners: list[str] = []
    best_margin_values: list[float] = []
    nominal_margin_values: list[float] = []
    per_seed: list[dict[str, Any]] = []
    for payload in seed_payloads:
        reranked = _rerank_seed(payload["seed_result"]["ranked_results"], scoring_cfg, cost_model_cfg)
        if not reranked:
            continue
        winner = reranked[0]
        winners.append(str(winner["candidate"]["family"]))
        best_baseline = _best_from_family(reranked, baseline_family)
        nominal_baseline = _nominal_baseline(reranked)
        best_margin = _margin(winner, best_baseline)
        nominal_margin = _margin(winner, nominal_baseline)
        if best_margin is not None:
            best_margin_values.append(best_margin)
        if nominal_margin is not None:
            nominal_margin_values.append(nominal_margin)
        per_seed.append(
            {
                "seed": payload["seed"],
                "winner_family": winner["candidate"]["family"],
                "winner_candidate_id": winner["candidate"]["candidate_id"],
                "winner_score": winner["metrics"]["score"],
                "winner_capex": winner["metrics"]["capex"],
                "winner_target_attainment_fraction": winner["metrics"].get("throughput_attainment_fraction"),
                "winner_shortfall_fraction": winner["metrics"].get("throughput_shortfall_fraction"),
                "score_margin_vs_best_baseline": best_margin,
                "score_margin_vs_nominal_baseline": nominal_margin,
            }
        )

    dominant = None
    agreement = 0.0
    if winners:
        dominant = max(set(winners), key=winners.count)
        agreement = winners.count(dominant) / len(winners)
    target_attainments = [
        float(seed["winner_target_attainment_fraction"])
        for seed in per_seed
        if seed.get("winner_target_attainment_fraction") is not None
    ]
    attainment_mean = _mean(target_attainments)
    regime_label = _regime_label(attainment_mean, scoring_cfg)
    return {
        "dominant_winner_family": dominant,
        "winner_family_agreement_fraction": round(agreement, 6),
        "score_margin_vs_best_baseline_mean": _mean(best_margin_values),
        "score_margin_vs_nominal_baseline_mean": _mean(nominal_margin_values),
        "winner_target_attainment_fraction_mean": attainment_mean,
        "regime_label": regime_label,
        "per_seed": per_seed,
    }


def _rerank_seed(
    ranked_rows: list[dict[str, Any]],
    scoring_cfg: dict[str, Any],
    cost_model_cfg: dict[str, Any],
) -> list[dict[str, Any]]:
    throughput_target = float(scoring_cfg["primary_objective"]["throughput_target_fruit_per_s"])
    rescored_rows: list[dict[str, Any]] = []
    for row in ranked_rows:
        candidate = row["candidate"]
        metrics = row["metrics"]
        capex = estimate_capex(candidate, cost_model_cfg)
        breakdown = score_candidate(
            throughput=float(metrics["throughput"]),
            throughput_target=throughput_target,
            capex=capex,
            complexity=float(metrics["complexity"]),
            conflicts=float(metrics["conflict_penalty"]),
            waiting_time_s=float(metrics["waiting_time_s"]),
            mover_utilisation=float(metrics["mover_utilisation"]),
            scoring_cfg=scoring_cfg,
        )
        updated_metrics = dict(metrics)
        updated_metrics["capex"] = breakdown.capex
        updated_metrics["score"] = breakdown.score
        updated_metrics["score_mode"] = breakdown.score_mode
        updated_metrics["utility_score"] = breakdown.utility_score
        updated_metrics.update(throughput_regime_metrics(float(metrics["throughput"]), throughput_target))
        rescored_rows.append({"candidate": candidate, "metrics": updated_metrics})
    return sorted(rescored_rows, key=lambda row: row["metrics"]["score"], reverse=True)


def _with_throughput_target(scoring_cfg: dict[str, Any], target: float) -> dict[str, Any]:
    updated = copy.deepcopy(scoring_cfg)
    updated["primary_objective"]["throughput_target_fruit_per_s"] = round(target, 6)
    return updated


def _with_component_cost(cost_model_cfg: dict[str, Any], component: str, scale: float) -> dict[str, Any]:
    updated = copy.deepcopy(cost_model_cfg)
    updated["component_costs"][component] = round(float(updated["component_costs"][component]) * scale, 6)
    return updated


def _with_primary_weight(scoring_cfg: dict[str, Any], weight_name: str, scale: float) -> dict[str, Any]:
    updated = copy.deepcopy(scoring_cfg)
    current = float(updated["primary_objective"][weight_name])
    updated["primary_objective"][weight_name] = round(current * scale, 6)
    return updated


def _with_calibrated_contested_regime(scoring_cfg: dict[str, Any], target: float) -> dict[str, Any]:
    updated = copy.deepcopy(scoring_cfg)
    regime_cfg = updated.get("regime_analysis", {})
    deficit_scale = float(regime_cfg.get("contested_deficit_weight_scale", 0.35))
    throughput_scale = float(regime_cfg.get("contested_throughput_weight_scale", 1.1))
    updated["primary_objective"]["throughput_target_fruit_per_s"] = round(target, 6)
    updated["primary_objective"]["throughput_deficit_weight"] = round(
        float(updated["primary_objective"]["throughput_deficit_weight"]) * deficit_scale,
        6,
    )
    updated["primary_objective"]["throughput_weight"] = round(
        float(updated["primary_objective"]["throughput_weight"]) * throughput_scale,
        6,
    )
    return updated


def _with_cost_group_scale(cost_model_cfg: dict[str, Any], group_name: str, scale: float) -> dict[str, Any]:
    updated = copy.deepcopy(cost_model_cfg)
    group = updated.get(group_name, {})
    updated[group_name] = _scale_numeric_tree(group, scale)
    return updated


def _load_seed_payload(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "seed": payload["seed"],
        "seed_result": payload["seed_result"],
        "config_snapshot": payload["config_snapshot"],
    }


def _derive_calibrated_target(seed_payloads: list[dict[str, Any]], scoring_cfg: dict[str, Any]) -> float:
    regime_cfg = scoring_cfg.get("regime_analysis", {})
    source = str(regime_cfg.get("calibrated_target_source", "top10_mean_throughput"))
    multiplier = float(regime_cfg.get("calibrated_target_multiplier", 1.05))
    throughputs: list[float] = []
    if source == "winner_mean_throughput":
        for payload in seed_payloads:
            ranked = payload["seed_result"]["ranked_results"]
            if ranked:
                throughputs.append(float(ranked[0]["metrics"]["throughput"]))
    else:
        for payload in seed_payloads:
            ranked = payload["seed_result"]["ranked_results"][:10]
            throughputs.extend(float(row["metrics"]["throughput"]) for row in ranked)
    if not throughputs:
        return float(scoring_cfg["primary_objective"]["throughput_target_fruit_per_s"])
    return round(max(0.1, _mean(throughputs) or 0.1) * multiplier, 6)


def _best_from_family(rows: list[dict[str, Any]], family: str) -> dict[str, Any] | None:
    for row in rows:
        if row["candidate"]["family"] == family:
            return row
    return None


def _nominal_baseline(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    for row in rows:
        if row["candidate"].get("source") == "baseline_nominal":
            return row
    return None


def _margin(winner: dict[str, Any] | None, baseline: dict[str, Any] | None) -> float | None:
    if not winner or not baseline:
        return None
    return round(float(winner["metrics"]["score"]) - float(baseline["metrics"]["score"]), 6)


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 6)


def _scale_numeric_tree(value: Any, scale: float) -> Any:
    if isinstance(value, dict):
        return {key: _scale_numeric_tree(inner, scale) for key, inner in value.items()}
    if isinstance(value, (int, float)):
        return round(float(value) * scale, 6)
    return value


def _regime_label(attainment_mean: float | None, scoring_cfg: dict[str, Any]) -> str:
    if attainment_mean is None:
        return "unknown"
    regime_cfg = scoring_cfg.get("regime_analysis", {})
    contested_fraction = float(regime_cfg.get("contested_attainment_fraction", 0.75))
    near_target_fraction = float(regime_cfg.get("near_target_attainment_fraction", 0.9))
    if attainment_mean >= near_target_fraction:
        return "near_target_ranking"
    if attainment_mean >= contested_fraction:
        return "contested_but_subtarget"
    return "infeasible_regime_ranking"


if __name__ == "__main__":
    run_files = _authoritative_run_files(ROOT)
    out = summarize_sensitivity(run_files)
    report_path = ROOT / "results" / "reports" / "sensitivity_summary.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(report_path)
