from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.benchmark_runner import load_and_validate_configs, run_benchmark
from theta_core.experiment_log import save_json, utc_run_id


def run_architecture_genotype_ablation(
    repo_root: Path,
    *,
    genotype_sets: dict[str, list[str]] | None = None,
    arrival_rates: list[float] | None = None,
    random_seeds: list[int] | None = None,
    total_candidates: int | None = None,
    output_root: Path | None = None,
) -> dict[str, Any]:
    cfg = load_and_validate_configs(repo_root)
    rates = arrival_rates or [2.0, 3.0]
    seeds = list(random_seeds or cfg["proof_point"]["search"]["random_seeds"])
    available_ids = [str(item["genotype_id"]) for item in cfg.get("architecture_genotypes", [])]
    baseline_ids = [
        str(item["genotype_id"])
        for item in cfg.get("architecture_genotypes", [])
        if str(item.get("source", "")) == "baseline_nominal"
    ]
    scenarios = genotype_sets or {
        "baseline_nominal_only": baseline_ids or available_ids[:1],
        "full_catalog": available_ids,
    }
    ablation_id = utc_run_id()
    ablation_root = output_root or (repo_root / "results" / "ablations" / f"architecture_genotypes_{ablation_id}")
    ablation_root.mkdir(parents=True, exist_ok=True)

    comparisons: list[dict[str, Any]] = []
    for rate in rates:
        scenario_results: dict[str, Any] = {}
        for name, enabled_ids in scenarios.items():
            run_root = ablation_root / f"rate_{_rate_token(rate)}" / name
            scenario_results[name] = run_benchmark(
                repo_root,
                overrides={
                    "arrival_rate_fruit_per_s": float(rate),
                    "random_seeds": seeds,
                    "enabled_genotype_ids": [str(item) for item in enabled_ids],
                    "allow_partial_catalog_validation": True,
                    **({"total_candidates": int(total_candidates)} if total_candidates is not None else {}),
                    "benchmark_name": f"{cfg['proof_point']['benchmark_name']}_{name}",
                },
                run_root_override=run_root,
                write_latest_pointer=False,
            )
        scenario_names = list(scenarios.keys())
        if len(scenario_names) >= 2:
            baseline_name = scenario_names[0]
            comparison_name = scenario_names[1]
            comparisons.append(
                _compare_genotype_scenarios(
                    float(rate),
                    baseline_name,
                    scenario_results[baseline_name],
                    comparison_name,
                    scenario_results[comparison_name],
                )
            )

    payload = {
        "ablation_id": ablation_id,
        "benchmark_name": cfg["proof_point"]["benchmark_name"],
        "rates_fruit_per_s": [round(float(rate), 6) for rate in rates],
        "random_seeds": [int(seed) for seed in seeds],
        "scenario_names": list(scenarios.keys()),
        "comparisons": comparisons,
    }
    save_json(ablation_root / "summary.json", payload)
    _write_architecture_ablation_report(ablation_root / "report.md", payload)
    return payload


def run_reachable_volume_motion_ablation(
    repo_root: Path,
    *,
    arrival_rates: list[float] | None = None,
    random_seeds: list[int] | None = None,
    total_candidates: int | None = None,
    output_root: Path | None = None,
) -> dict[str, Any]:
    cfg = load_and_validate_configs(repo_root)
    rates = arrival_rates or [2.0, 3.0]
    seeds = list(random_seeds or cfg["proof_point"]["search"]["random_seeds"])
    ablation_id = utc_run_id()
    ablation_root = output_root or (repo_root / "results" / "ablations" / f"reachable_volume_motion_{ablation_id}")
    ablation_root.mkdir(parents=True, exist_ok=True)

    scenarios = {
        "baseline_direct_only": ["direct_corridor"],
        "expanded_all_archetypes": ["direct_corridor", "vertical_first", "safe_shell", "arc_detour"],
    }
    comparisons: list[dict[str, Any]] = []
    for rate in rates:
        scenario_results: dict[str, Any] = {}
        for name, enabled_archetypes in scenarios.items():
            run_root = ablation_root / f"rate_{_rate_token(rate)}" / name
            scenario_results[name] = run_benchmark(
                repo_root,
                overrides={
                    "arrival_rate_fruit_per_s": float(rate),
                    "random_seeds": seeds,
                    "enabled_motion_archetypes": enabled_archetypes,
                    **({"total_candidates": int(total_candidates)} if total_candidates is not None else {}),
                    "benchmark_name": f"{cfg['proof_point']['benchmark_name']}_{name}",
                },
                run_root_override=run_root,
                write_latest_pointer=False,
            )
        comparisons.append(_compare_scenarios(float(rate), scenario_results["baseline_direct_only"], scenario_results["expanded_all_archetypes"]))

    payload = {
        "ablation_id": ablation_id,
        "benchmark_name": cfg["proof_point"]["benchmark_name"],
        "rates_fruit_per_s": [round(float(rate), 6) for rate in rates],
        "random_seeds": [int(seed) for seed in seeds],
        "comparisons": comparisons,
    }
    save_json(ablation_root / "summary.json", payload)
    _write_ablation_report(ablation_root / "report.md", payload)
    return payload


def _compare_scenarios(rate: float, baseline: dict[str, Any], expanded: dict[str, Any]) -> dict[str, Any]:
    baseline_top = baseline["global_leaderboard"][0]["metrics"] if baseline.get("global_leaderboard") else {}
    expanded_top = expanded["global_leaderboard"][0]["metrics"] if expanded.get("global_leaderboard") else {}
    families = sorted(
        set(baseline.get("feasibility_summary", {}).get("feasible_fraction_per_family", {}))
        | set(expanded.get("feasibility_summary", {}).get("feasible_fraction_per_family", {}))
        | set(baseline.get("motion_archetype_summary", {}).get("selected_frequency_by_family", {}))
        | set(expanded.get("motion_archetype_summary", {}).get("selected_frequency_by_family", {}))
    )
    family_deltas: dict[str, Any] = {}
    for family in families:
        baseline_freq = baseline.get("motion_archetype_summary", {}).get("selected_frequency_by_family", {}).get(family, {})
        expanded_freq = expanded.get("motion_archetype_summary", {}).get("selected_frequency_by_family", {}).get(family, {})
        family_deltas[family] = {
            "feasible_fraction_delta": _delta(
                baseline.get("feasibility_summary", {}).get("feasible_fraction_per_family", {}).get(family),
                expanded.get("feasibility_summary", {}).get("feasible_fraction_per_family", {}).get(family),
            ),
            "non_direct_selection_rate_delta": _delta(
                baseline.get("motion_archetype_summary", {}).get("non_direct_selection_rate_mean_per_family", {}).get(family),
                expanded.get("motion_archetype_summary", {}).get("non_direct_selection_rate_mean_per_family", {}).get(family),
            ),
            "baseline_selected_frequency": baseline_freq,
            "expanded_selected_frequency": expanded_freq,
        }
    return {
        "arrival_rate_fruit_per_s": round(rate, 6),
        "baseline_run_dir": baseline.get("run_dir"),
        "expanded_run_dir": expanded.get("run_dir"),
        "winner_family_baseline": baseline.get("global_leaderboard", [{}])[0].get("candidate", {}).get("family") if baseline.get("global_leaderboard") else None,
        "winner_family_expanded": expanded.get("global_leaderboard", [{}])[0].get("candidate", {}).get("family") if expanded.get("global_leaderboard") else None,
        "winner_selected_archetype_expanded": expanded.get("motion_archetype_summary", {}).get("winner_selected_archetype"),
        "family_deltas": family_deltas,
        "global_deltas": {
            "waiting_time_s_delta": _delta(baseline_top.get("waiting_time_s"), expanded_top.get("waiting_time_s")),
            "blocked_release_events_delta": _delta(baseline_top.get("blocked_release_events"), expanded_top.get("blocked_release_events")),
            "shared_occupancy_delta": _delta(
                baseline_top.get("shared_zone_occupied_fraction"),
                expanded_top.get("shared_zone_occupied_fraction"),
            ),
            "attained_fraction_delta": _delta(
                baseline_top.get("throughput_attainment_fraction"),
                expanded_top.get("throughput_attainment_fraction"),
            ),
            "feasible_fraction_gap_delta": _delta(
                baseline.get("feasibility_summary", {}).get("max_feasible_fraction_gap"),
                expanded.get("feasibility_summary", {}).get("max_feasible_fraction_gap"),
            ),
        },
    }


def _compare_genotype_scenarios(
    rate: float,
    baseline_name: str,
    baseline: dict[str, Any],
    comparison_name: str,
    comparison: dict[str, Any],
) -> dict[str, Any]:
    baseline_top = baseline["global_leaderboard"][0] if baseline.get("global_leaderboard") else {}
    comparison_top = comparison["global_leaderboard"][0] if comparison.get("global_leaderboard") else {}
    baseline_metrics = baseline_top.get("metrics", {})
    comparison_metrics = comparison_top.get("metrics", {})
    baseline_candidate = baseline_top.get("candidate", {})
    comparison_candidate = comparison_top.get("candidate", {})
    return {
        "arrival_rate_fruit_per_s": round(rate, 6),
        "baseline_scenario": baseline_name,
        "comparison_scenario": comparison_name,
        "baseline_run_dir": baseline.get("run_dir"),
        "comparison_run_dir": comparison.get("run_dir"),
        "winner_family_baseline": baseline_candidate.get("family"),
        "winner_family_comparison": comparison_candidate.get("family"),
        "winner_genotype_id_baseline": baseline_candidate.get("genotype_id"),
        "winner_genotype_id_comparison": comparison_candidate.get("genotype_id"),
        "global_deltas": {
            "throughput_delta": _delta(baseline_metrics.get("throughput"), comparison_metrics.get("throughput")),
            "conflict_penalty_delta": _delta(
                baseline_metrics.get("conflict_penalty"),
                comparison_metrics.get("conflict_penalty"),
            ),
            "architecture_pareto_score_delta": _delta(
                baseline_metrics.get("architecture_pareto_score"),
                comparison_metrics.get("architecture_pareto_score"),
            ),
            "architecture_complexity_score_delta": _delta(
                baseline_metrics.get("architecture_complexity_score"),
                comparison_metrics.get("architecture_complexity_score"),
            ),
            "architecture_footprint_m3_delta": _delta(
                baseline_metrics.get("architecture_footprint_m3"),
                comparison_metrics.get("architecture_footprint_m3"),
            ),
            "architecture_robustness_margin_min_delta": _delta(
                baseline_metrics.get("architecture_robustness_margin_min"),
                comparison_metrics.get("architecture_robustness_margin_min"),
            ),
        },
    }


def _write_ablation_report(path: Path, payload: dict[str, Any]) -> None:
    lines = [
        "# Reachable-Volume Motion Archetype Ablation",
        "",
        f"- Ablation ID: `{payload['ablation_id']}`",
        f"- Rates: `{payload['rates_fruit_per_s']}`",
        f"- Seeds: `{payload['random_seeds']}`",
        "",
    ]
    for comparison in payload.get("comparisons", []):
        lines.append(f"## Rate `{comparison['arrival_rate_fruit_per_s']}` fruit/s")
        lines.append("")
        lines.append(f"- Baseline winner family: `{comparison.get('winner_family_baseline')}`")
        lines.append(f"- Expanded winner family: `{comparison.get('winner_family_expanded')}`")
        lines.append(f"- Expanded winner selected archetype: `{comparison.get('winner_selected_archetype_expanded')}`")
        for key, value in comparison.get("global_deltas", {}).items():
            lines.append(f"- {key}: `{value}`")
        for family, delta_row in sorted(comparison.get("family_deltas", {}).items()):
            lines.append(f"- `{family}` feasible_fraction_delta: `{delta_row.get('feasible_fraction_delta')}`")
            lines.append(f"- `{family}` non_direct_selection_rate_delta: `{delta_row.get('non_direct_selection_rate_delta')}`")
            lines.append(f"- `{family}` expanded_selected_frequency: `{delta_row.get('expanded_selected_frequency')}`")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_architecture_ablation_report(path: Path, payload: dict[str, Any]) -> None:
    lines = [
        "# Architecture Genotype Ablation",
        "",
        f"- Ablation ID: `{payload['ablation_id']}`",
        f"- Rates: `{payload['rates_fruit_per_s']}`",
        f"- Seeds: `{payload['random_seeds']}`",
        f"- Scenarios: `{payload.get('scenario_names', [])}`",
        "",
    ]
    for comparison in payload.get("comparisons", []):
        lines.append(f"## Rate `{comparison['arrival_rate_fruit_per_s']}` fruit/s")
        lines.append("")
        lines.append(f"- Baseline scenario: `{comparison.get('baseline_scenario')}`")
        lines.append(f"- Comparison scenario: `{comparison.get('comparison_scenario')}`")
        lines.append(f"- Baseline winner genotype: `{comparison.get('winner_genotype_id_baseline')}`")
        lines.append(f"- Comparison winner genotype: `{comparison.get('winner_genotype_id_comparison')}`")
        for key, value in comparison.get("global_deltas", {}).items():
            lines.append(f"- {key}: `{value}`")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _delta(baseline: Any, expanded: Any) -> float | None:
    if baseline is None or expanded is None:
        return None
    return round(float(expanded) - float(baseline), 6)


def _rate_token(rate: float) -> str:
    return f"{float(rate):.1f}".replace(".", "p")


if __name__ == "__main__":
    summary = run_reachable_volume_motion_ablation(ROOT)
    print(
        json.dumps(
            {
                "ablation_id": summary["ablation_id"],
                "rate_count": len(summary["comparisons"]),
                "report_path": str(ROOT / "results" / "ablations" / f"reachable_volume_motion_{summary['ablation_id']}" / "report.md"),
            },
            indent=2,
        )
    )
