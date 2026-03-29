from __future__ import annotations

from pathlib import Path
from typing import Any


def write_regime_report(
    path: Path,
    *,
    benchmark_name: str,
    sweep_id: str,
    cross_rate_summary: dict[str, Any],
    selection_result: dict[str, Any],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rate_rows = list(cross_rate_summary.get("rate_summaries", []))
    dominance_rows = list(cross_rate_summary.get("score_dominance_by_rate", []))
    selected_rate = selection_result.get("selected_rate_fruit_per_s")
    benchmark_targets = cross_rate_summary.get("benchmark_targets", {})
    declared_primary = benchmark_targets.get("primary_comparative_target_fruit_per_s")
    declared_stretch = benchmark_targets.get("engineering_stretch_target_fruit_per_s")
    declared_stress = benchmark_targets.get("stress_target_fruit_per_s")
    regimes = [row.get("regime_label") for row in rate_rows]
    regime_counts = {
        label: regimes.count(label)
        for label in ["contested", "edge", "stress"]
        if label in regimes
    }
    stress_eight = next(
        (row for row in rate_rows if abs(float(row.get("arrival_rate_fruit_per_s", -1.0)) - 8.0) <= 1e-9),
        None,
    )
    top_families = [row.get("top_family") for row in rate_rows if row.get("top_family")]
    family_order_stable = len(set(top_families)) <= 1 if top_families else False

    lines: list[str] = []
    lines.append(f"# Theta Regime Sweep Report ({benchmark_name})")
    lines.append("")
    lines.append(f"- Sweep ID: `{sweep_id}`")
    lines.append(
        "- Evaluated arrival rates: "
        + ", ".join(f"`{row['arrival_rate_fruit_per_s']}`" for row in rate_rows)
    )
    if declared_primary is not None:
        lines.append(f"- Declared primary comparative target: `{declared_primary}` fruit/s")
    if declared_stretch is not None:
        lines.append(f"- Declared engineering stretch target: `{declared_stretch}` fruit/s")
    if declared_stress is not None:
        lines.append(f"- Declared stress target: `{declared_stress}` fruit/s")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    if selected_rate is not None:
        selected_label = selection_result.get("selected_regime_label")
        lines.append(
            f"- Primary comparative benchmark selected at `{selected_rate}` fruit/s (`{selected_label}`)."
        )
        if declared_primary is not None and abs(float(selected_rate) - float(declared_primary)) <= 1e-9:
            lines.append("- The selected comparative benchmark matches the declared primary comparative target.")
        elif declared_primary is not None:
            lines.append(
                f"- The selected comparative benchmark differs from the declared primary comparative target "
                f"of `{declared_primary}` fruit/s."
            )
        lines.append(f"- Selection rationale: `{selection_result.get('rationale')}`")
    else:
        lines.append("- No primary comparative benchmark rate qualified.")
        lines.append(f"- Selection rationale: `{selection_result.get('rationale')}`")
    lines.append(f"- Observed regimes across sweep: `{regime_counts}`")
    if stress_eight:
        lines.append(
            f"- `8.0 fruit/s` is classified as `{stress_eight.get('regime_label')}` "
            f"with top family `{stress_eight.get('top_family')}`."
        )
    lines.append(
        f"- Top-family ordering stable across rates: `{family_order_stable}`."
    )
    lines.append("")
    lines.append("## Comparative vs Stress Interpretation")
    lines.append("")
    if selected_rate is not None:
        comparative_row = next(
            (
                row
                for row in rate_rows
                if abs(float(row.get("arrival_rate_fruit_per_s", -1.0)) - float(selected_rate)) <= 1e-9
            ),
            None,
        )
        if comparative_row:
            lines.append(
                f"- Comparative benchmark: `{selected_rate}` fruit/s, top family "
                f"`{comparative_row.get('top_family')}`, regime `{comparative_row.get('regime_label')}`."
            )
    if declared_stretch is not None:
        stretch_row = next(
            (
                row
                for row in rate_rows
                if abs(float(row.get("arrival_rate_fruit_per_s", -1.0)) - float(declared_stretch)) <= 1e-9
            ),
            None,
        )
        if stretch_row:
            lines.append(
                f"- Engineering stretch target: `{declared_stretch}` fruit/s, top family "
                f"`{stretch_row.get('top_family')}`, regime `{stretch_row.get('regime_label')}`."
            )
    if stress_eight:
        lines.append(
            f"- Stress benchmark: `8.0 fruit/s`, top family `{stress_eight.get('top_family')}`, "
            f"regime `{stress_eight.get('regime_label')}`."
        )
    lines.append(
        "- Interpret stress-regime winners as overload behavior unless the primary comparative rate agrees."
    )
    lines.append("")
    lines.append("## Table A: Family Frontier By Rate")
    lines.append("")
    lines.append(
        "| Arrival Rate | Family | Best Throughput | Attainment | Feasible Count | Feasible Fraction | Best Score | Regime |"
    )
    lines.append("|---:|---|---:|---:|---:|---:|---:|---|")
    for rate_row in rate_rows:
        for family_row in rate_row.get("family_frontier", []):
            lines.append(
                f"| {rate_row['arrival_rate_fruit_per_s']:.1f} | {family_row['family']} | "
                f"{_fmt(family_row.get('best_throughput'))} | {_fmt(family_row.get('best_attainment_ratio'))} | "
                f"{family_row.get('feasible_candidate_count')} | {_fmt(family_row.get('feasible_fraction'))} | "
                f"{_fmt(family_row.get('best_score'))} | {rate_row.get('regime_label')} |"
            )
    lines.append("")
    lines.append("## Table B: Score Dominance By Rate")
    lines.append("")
    lines.append(
        "| Arrival Rate | Throughput Reward % | Deficit Penalty % | Waiting Penalty % | Conflict Penalty % | Cost + Complexity % | Regime |"
    )
    lines.append("|---:|---:|---:|---:|---:|---:|---|")
    for row in dominance_rows:
        lines.append(
            f"| {row['arrival_rate_fruit_per_s']:.1f} | "
            f"{_pct(row.get('throughput_reward_fraction'))} | "
            f"{_pct(row.get('throughput_deficit_penalty_fraction'))} | "
            f"{_pct(row.get('waiting_penalty_fraction'))} | "
            f"{_pct(row.get('conflict_penalty_component_fraction'))} | "
            f"{_pct(row.get('cost_plus_complexity_fraction'))} | "
            f"{row.get('regime_label')} |"
        )
    lines.append("")
    lines.append("## Table C: Regime Summary")
    lines.append("")
    lines.append(
        "| Arrival Rate | Top Family | Second Family Gap | Families Near Target | Regime | Use For Claims |"
    )
    lines.append("|---:|---|---:|---:|---|---|")
    for row in rate_rows:
        lines.append(
            f"| {row['arrival_rate_fruit_per_s']:.1f} | {row.get('top_family')} | "
            f"{_fmt(row.get('second_family_gap'))} | {row.get('families_near_target')} | "
            f"{row.get('regime_label')} | {row.get('use_for_claims')} |"
        )
    lines.append("")
    lines.append("## Selection Diagnostics")
    lines.append("")
    lines.append(f"- policy result: `{selection_result.get('selection_basis')}`")
    qualified = selection_result.get("qualified_rates", [])
    rejected = selection_result.get("rejected_rates", [])
    lines.append(f"- qualified rates: `{qualified}`")
    lines.append(f"- rejected rates: `{rejected}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _fmt(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.4f}"


def _pct(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{float(value) * 100.0:.1f}%"
