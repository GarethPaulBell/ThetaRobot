from __future__ import annotations

METRIC_LABELS: dict[str, str] = {
    "throughput_pph": "Throughput (parts / hour)",
    "capex_estimated": "Estimated capital cost (USD)",
    "utilisation_pct": "Robot utilisation (%)",
    "footprint_m2": "Cell footprint (m^2)",
}


def format_capex(value: float) -> str:
    return f"${value:,.0f}"


def capex_headroom_label(capex: float, max_capex: float) -> str:
    headroom_pct = 100.0 * (max_capex - capex) / max(max_capex, 1e-9)
    if headroom_pct >= 20:
        return f"Well within budget ({headroom_pct:.0f}% headroom)"
    if headroom_pct >= 8:
        return f"Within budget ({headroom_pct:.0f}% headroom)"
    return f"Near budget ceiling ({headroom_pct:.0f}% headroom - review before committing)"


def throughput_attainment_label(achieved_pph: float, target_pph: float) -> str:
    pct = 100.0 * achieved_pph / max(target_pph, 1e-9)
    if pct >= 100:
        return f"Meets target ({pct:.0f}% of {target_pph:.0f} pph)"
    if pct >= 90:
        return f"Near target ({pct:.0f}% of {target_pph:.0f} pph)"
    return f"Below target ({pct:.0f}% of {target_pph:.0f} pph - may not meet throughput requirement)"
