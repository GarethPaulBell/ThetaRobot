from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def classification_thresholds(scoring_cfg: dict[str, Any]) -> dict[str, float]:
    cfg = scoring_cfg.get("regime_analysis", {}).get("classification", {})
    return {
        "contested_min_attainment_ratio": float(cfg.get("contested_min_attainment_ratio", 0.7)),
        "contested_max_attainment_ratio": float(cfg.get("contested_max_attainment_ratio", 1.1)),
        "edge_min_attainment_ratio": float(cfg.get("edge_min_attainment_ratio", 0.4)),
    }


def benchmark_targets(scoring_cfg: dict[str, Any]) -> dict[str, float | None]:
    cfg = scoring_cfg.get("regime_analysis", {}).get("benchmark_targets", {})
    return {
        "primary_comparative_target_fruit_per_s": _optional_float(
            cfg.get("primary_comparative_target_fruit_per_s")
        ),
        "engineering_stretch_target_fruit_per_s": _optional_float(
            cfg.get("engineering_stretch_target_fruit_per_s")
        ),
        "stress_target_fruit_per_s": _optional_float(cfg.get("stress_target_fruit_per_s")),
    }


def classify_regime(
    family_best_metrics: dict[str, dict[str, Any]],
    thresholds: dict[str, float],
) -> str:
    contested_min = float(thresholds["contested_min_attainment_ratio"])
    contested_max = float(thresholds["contested_max_attainment_ratio"])
    edge_min = float(thresholds["edge_min_attainment_ratio"])
    contested_count = 0
    edge_count = 0
    for metrics in family_best_metrics.values():
        attainment = float(metrics.get("best_attainment_ratio", 0.0) or 0.0)
        if contested_min <= attainment <= contested_max:
            contested_count += 1
        elif edge_min <= attainment < contested_min:
            edge_count += 1
    if contested_count >= 2:
        return "contested"
    if edge_count >= 1:
        return "edge"
    return "stress"


def score_component_summary(metrics: dict[str, Any]) -> dict[str, float]:
    components = {
        "throughput_reward": float(metrics.get("throughput_reward", 0.0)),
        "throughput_deficit_penalty": float(metrics.get("throughput_deficit_penalty", 0.0)),
        "capex_penalty": float(metrics.get("capex_penalty", 0.0)),
        "complexity_penalty": float(metrics.get("complexity_penalty", 0.0)),
        "conflict_penalty_component": float(metrics.get("conflict_penalty_component", 0.0)),
        "waiting_penalty": float(metrics.get("waiting_penalty", 0.0)),
        "utilisation_imbalance_penalty": float(metrics.get("utilisation_imbalance_penalty", 0.0)),
    }
    total_abs = sum(abs(value) for value in components.values())
    total_abs = max(total_abs, 1.0)
    normalized = {
        f"{name}_fraction": round(abs(value) / total_abs, 6)
        for name, value in components.items()
    }
    normalized["total_absolute_contribution"] = round(total_abs, 6)
    normalized["cost_plus_complexity_fraction"] = round(
        normalized["capex_penalty_fraction"] + normalized["complexity_penalty_fraction"],
        6,
    )
    normalized["deficit_plus_waiting_fraction"] = round(
        normalized["throughput_deficit_penalty_fraction"] + normalized["waiting_penalty_fraction"],
        6,
    )
    return {**components, **normalized}


def build_cross_rate_frontier_summary(
    rate_summaries: list[dict[str, Any]],
    scoring_cfg: dict[str, Any],
) -> dict[str, Any]:
    thresholds = classification_thresholds(scoring_cfg)
    targets = benchmark_targets(scoring_cfg)
    per_rate: list[dict[str, Any]] = []
    score_dominance_rows: list[dict[str, Any]] = []
    for summary in sorted(rate_summaries, key=lambda item: float(item["effective_arrival_rate_fruit_per_s"])):
        rate = float(summary["effective_arrival_rate_fruit_per_s"])
        target = float(summary["effective_target_fruit_per_s"])
        family_frontiers = _family_frontiers(summary, target)
        family_best = {
            row["family"]: {
                "best_attainment_ratio": row["best_attainment_ratio"],
                "feasible_candidate_count": row["feasible_candidate_count"],
            }
            for row in family_frontiers
        }
        regime_label = classify_regime(family_best, thresholds)
        sorted_frontiers = sorted(family_frontiers, key=lambda row: row["best_score"], reverse=True)
        top_family = sorted_frontiers[0]["family"] if sorted_frontiers else None
        second_gap = None
        if len(sorted_frontiers) > 1:
            second_gap = round(sorted_frontiers[0]["best_score"] - sorted_frontiers[1]["best_score"], 6)
        global_best = summary["global_leaderboard"][0] if summary["global_leaderboard"] else None
        dominance = score_component_summary(global_best["metrics"]) if global_best else {}
        rate_row = {
            "run_id": summary.get("run_id"),
            "run_dir": summary.get("run_dir"),
            "summary_path": summary.get("summary_path"),
            "report_path": summary.get("report_path"),
            "arrival_rate_fruit_per_s": round(rate, 6),
            "target_throughput_fruit_per_s": round(target, 6),
            "regime_label": regime_label,
            "top_family": top_family,
            "second_family_gap": second_gap,
            "families_near_target": sum(
                1
                for row in family_frontiers
                if thresholds["contested_min_attainment_ratio"]
                <= float(row["best_attainment_ratio"])
                <= thresholds["contested_max_attainment_ratio"]
            ),
            "family_frontier": family_frontiers,
            "global_best": {
                "candidate_id": global_best["candidate"]["candidate_id"] if global_best else None,
                "family": global_best["candidate"]["family"] if global_best else None,
                "throughput": global_best["metrics"]["throughput"] if global_best else None,
                "score": global_best["metrics"]["score"] if global_best else None,
                "score_components": dominance,
            },
            "use_for_claims": False,
        }
        per_rate.append(rate_row)
        score_dominance_rows.append(
            {
                "arrival_rate_fruit_per_s": round(rate, 6),
                "target_throughput_fruit_per_s": round(target, 6),
                "regime_label": regime_label,
                "throughput_reward_fraction": dominance.get("throughput_reward_fraction"),
                "throughput_deficit_penalty_fraction": dominance.get("throughput_deficit_penalty_fraction"),
                "waiting_penalty_fraction": dominance.get("waiting_penalty_fraction"),
                "conflict_penalty_component_fraction": dominance.get("conflict_penalty_component_fraction"),
                "cost_plus_complexity_fraction": dominance.get("cost_plus_complexity_fraction"),
                "utilisation_imbalance_penalty_fraction": dominance.get("utilisation_imbalance_penalty_fraction"),
                "deficit_plus_waiting_fraction": dominance.get("deficit_plus_waiting_fraction"),
            }
        )
    return {
        "rate_count": len(per_rate),
        "rate_summaries": per_rate,
        "score_dominance_by_rate": score_dominance_rows,
        "classification_thresholds": thresholds,
        "benchmark_targets": targets,
    }


def write_cross_rate_frontier_csv(path: Path, cross_rate_summary: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "arrival_rate_fruit_per_s",
                "target_throughput_fruit_per_s",
                "family",
                "generated_candidate_count",
                "evaluated_candidate_count",
                "feasible_candidate_count",
                "feasible_fraction",
                "best_score",
                "best_throughput",
                "best_attainment_ratio",
                "best_cost",
                "best_waiting_delay",
                "best_conflict_metric",
                "best_complexity_metric",
                "winner_candidate_id",
                "regime_label",
                "use_for_claims",
            ],
        )
        writer.writeheader()
        for rate_row in cross_rate_summary.get("rate_summaries", []):
            for family_row in rate_row.get("family_frontier", []):
                writer.writerow(
                    {
                        "arrival_rate_fruit_per_s": rate_row["arrival_rate_fruit_per_s"],
                        "target_throughput_fruit_per_s": rate_row["target_throughput_fruit_per_s"],
                        "family": family_row["family"],
                        "generated_candidate_count": family_row["generated_candidate_count"],
                        "evaluated_candidate_count": family_row["evaluated_candidate_count"],
                        "feasible_candidate_count": family_row["feasible_candidate_count"],
                        "feasible_fraction": family_row["feasible_fraction"],
                        "best_score": family_row["best_score"],
                        "best_throughput": family_row["best_throughput"],
                        "best_attainment_ratio": family_row["best_attainment_ratio"],
                        "best_cost": family_row["best_cost"],
                        "best_waiting_delay": family_row["best_waiting_delay"],
                        "best_conflict_metric": family_row["best_conflict_metric"],
                        "best_complexity_metric": family_row["best_complexity_metric"],
                        "winner_candidate_id": family_row["winner_candidate_id"],
                        "regime_label": rate_row["regime_label"],
                        "use_for_claims": rate_row["use_for_claims"],
                    }
                )


def _family_frontiers(summary: dict[str, Any], target: float) -> list[dict[str, Any]]:
    generated = summary.get("auditor_inputs", {}).get("candidate_count_per_family", {})
    feasible_counts = summary.get("feasibility_summary", {}).get("feasible_count_per_family", {})
    feasible_fractions = summary.get("feasibility_summary", {}).get("feasible_fraction_per_family", {})
    evaluated_counts = _evaluated_counts(summary.get("global_leaderboard", []))
    top_per_family = summary.get("top_per_family", {})
    rows: list[dict[str, Any]] = []
    families = set(generated) | set(feasible_counts) | set(evaluated_counts) | set(top_per_family)
    for family in sorted(families):
        top = top_per_family.get(family)
        metrics = top["metrics"] if top else {}
        throughput = float(metrics.get("throughput", 0.0) or 0.0)
        score_components = score_component_summary(metrics) if top else {}
        rows.append(
            {
                "family": family,
                "generated_candidate_count": int(generated.get(family, 0)),
                "evaluated_candidate_count": int(evaluated_counts.get(family, 0)),
                "feasible_candidate_count": int(feasible_counts.get(family, 0)),
                "feasible_fraction": round(float(feasible_fractions.get(family, 0.0) or 0.0), 6),
                "best_score": round(float(metrics.get("score", 0.0) or 0.0), 6) if top else None,
                "best_throughput": round(throughput, 6) if top else None,
                "best_attainment_ratio": round(throughput / max(1e-9, target), 6) if top else 0.0,
                "best_cost": round(float(metrics.get("capex", 0.0) or 0.0), 6) if top else None,
                "best_waiting_delay": round(float(metrics.get("waiting_time_s", 0.0) or 0.0), 6) if top else None,
                "best_conflict_metric": round(float(metrics.get("conflict_penalty", 0.0) or 0.0), 6) if top else None,
                "best_complexity_metric": round(float(metrics.get("complexity", 0.0) or 0.0), 6) if top else None,
                "winner_candidate_id": top["candidate"]["candidate_id"] if top else None,
                "score_components": score_components,
            }
        )
    return rows


def _evaluated_counts(global_leaderboard: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in global_leaderboard:
        family = row["candidate"]["family"]
        counts[family] = counts.get(family, 0) + 1
    return counts


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    return round(float(value), 6)
