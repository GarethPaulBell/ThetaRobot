from __future__ import annotations

from typing import Any


def primary_selection_config(scoring_cfg: dict[str, Any]) -> dict[str, float | int]:
    cfg = scoring_cfg.get("regime_analysis", {}).get("primary_selection", {})
    return {
        "minimum_nontrivial_family_count": int(cfg.get("minimum_nontrivial_family_count", 2)),
        "minimum_feasible_candidates_per_family": int(cfg.get("minimum_feasible_candidates_per_family", 10)),
        "dominance_threshold": float(cfg.get("dominance_threshold", 0.7)),
    }


def select_primary_benchmark_rate(
    cross_rate_summary: dict[str, Any],
    policy_config: dict[str, float | int],
) -> dict[str, Any]:
    qualifying_contested: list[dict[str, Any]] = []
    qualifying_edge: list[dict[str, Any]] = []
    rejected_rates: list[dict[str, Any]] = []

    for rate_row in cross_rate_summary.get("rate_summaries", []):
        reasons = _disqualifying_reasons(rate_row, policy_config)
        if reasons:
            rejected_rates.append(
                {
                    "arrival_rate_fruit_per_s": rate_row.get("arrival_rate_fruit_per_s"),
                    "regime_label": rate_row.get("regime_label"),
                    "reasons": reasons,
                }
            )
            continue
        label = str(rate_row.get("regime_label", ""))
        if label == "contested":
            qualifying_contested.append(rate_row)
        elif label == "edge":
            qualifying_edge.append(rate_row)

    selected = None
    selection_basis = None
    if qualifying_contested:
        selected = max(qualifying_contested, key=lambda row: float(row["arrival_rate_fruit_per_s"]))
        selection_basis = "highest_contested"
    elif qualifying_edge:
        selected = max(qualifying_edge, key=lambda row: float(row["arrival_rate_fruit_per_s"]))
        selection_basis = "highest_edge_fallback"

    if selected is None:
        return {
            "selected_rate_fruit_per_s": None,
            "selected_regime_label": None,
            "selection_basis": "no_qualifying_rate",
            "qualified_rates": [],
            "rejected_rates": rejected_rates,
            "rationale": (
                "No contested or edge rate satisfied the non-trivial family count and "
                "score-dominance policy thresholds."
            ),
        }

    qualified_rates = qualifying_contested + qualifying_edge
    return {
        "selected_rate_fruit_per_s": round(float(selected["arrival_rate_fruit_per_s"]), 6),
        "selected_regime_label": selected.get("regime_label"),
        "selection_basis": selection_basis,
        "qualified_rates": [
            {
                "arrival_rate_fruit_per_s": row.get("arrival_rate_fruit_per_s"),
                "regime_label": row.get("regime_label"),
            }
            for row in sorted(qualified_rates, key=lambda item: float(item["arrival_rate_fruit_per_s"]))
        ],
        "rejected_rates": rejected_rates,
        "rationale": _selection_rationale(selected, policy_config, selection_basis),
    }


def _disqualifying_reasons(rate_row: dict[str, Any], policy_config: dict[str, float | int]) -> list[str]:
    minimum_family_count = int(policy_config["minimum_nontrivial_family_count"])
    minimum_feasible = int(policy_config["minimum_feasible_candidates_per_family"])
    dominance_threshold = float(policy_config["dominance_threshold"])

    label = str(rate_row.get("regime_label", ""))
    reasons: list[str] = []
    if label not in {"contested", "edge"}:
        reasons.append("regime is stress-classified")

    family_frontier = rate_row.get("family_frontier", [])
    nontrivial_family_count = sum(
        1
        for row in family_frontier
        if int(row.get("feasible_candidate_count", 0) or 0) >= minimum_feasible
    )
    if nontrivial_family_count < minimum_family_count:
        reasons.append(
            f"only {nontrivial_family_count} families met the feasible-candidate floor of {minimum_feasible}"
        )

    dominance = (
        rate_row.get("global_best", {})
        .get("score_components", {})
        .get("deficit_plus_waiting_fraction")
    )
    if dominance is None:
        reasons.append("score-dominance summary is missing")
    elif float(dominance) >= dominance_threshold:
        reasons.append(
            f"deficit_plus_waiting_fraction {float(dominance):.6f} exceeds threshold {dominance_threshold:.6f}"
        )
    return reasons


def _selection_rationale(
    selected_row: dict[str, Any],
    policy_config: dict[str, float | int],
    selection_basis: str | None,
) -> str:
    dominance = (
        selected_row.get("global_best", {})
        .get("score_components", {})
        .get("deficit_plus_waiting_fraction")
    )
    minimum_feasible = int(policy_config["minimum_feasible_candidates_per_family"])
    regime_label = selected_row.get("regime_label")
    arrival_rate = selected_row.get("arrival_rate_fruit_per_s")
    if selection_basis == "highest_contested":
        basis_text = "the highest contested rate"
    else:
        basis_text = "the highest edge-rate fallback because no contested rate qualified"
    return (
        f"Selected {arrival_rate} fruit/s as {basis_text}. "
        f"The rate is labeled {regime_label}, at least two families clear the feasible-candidate "
        f"floor of {minimum_feasible}, and deficit-plus-waiting dominance is {float(dominance or 0.0):.6f}."
    )
