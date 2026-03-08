import random
from typing import Any

from .architecture_language import FamilySpec, midpoint_params


def generate_family_balanced_candidates(
    family_specs: dict[str, FamilySpec],
    total_candidates: int,
    seed: int,
    benchmark_version: str,
) -> list[dict[str, Any]]:
    if total_candidates < len(family_specs):
        raise ValueError(
            f"search.total_candidates={total_candidates} is too small for "
            f"{len(family_specs)} enabled families"
        )
    rng = random.Random(seed)
    families = sorted(family_specs.keys())
    counts = _balanced_counts(total_candidates, families)

    candidates: list[dict[str, Any]] = []
    for family_name in families:
        spec = family_specs[family_name]
        family_count = counts[family_name]
        param_slots = {
            key: _shuffled_slots(rng, family_count)
            for key in sorted(spec.parameters.keys())
        }
        mover_slots = _shuffled_slots(rng, family_count)
        chain_slots = _shuffled_slots(rng, family_count)
        for family_idx in range(family_count):
            params = {
                key: _sample_param(rng, bounds, param_slots[key][family_idx], family_count)
                for key, bounds in sorted(spec.parameters.items())
            }
            idx = len(candidates)
            candidates.append(
                {
                    "candidate_id": f"s{seed}_c{idx:06d}",
                    "family": family_name,
                    "mover_count": int(
                        _sample_param(rng, spec.mover_count, mover_slots[family_idx], family_count)
                    ),
                    "chain_template": list(
                        spec.chain_templates[chain_slots[family_idx] % len(spec.chain_templates)]
                    ),
                    "reach_model": spec.reach_model,
                    "footprint_model": spec.footprint_model,
                    "complexity_model": spec.complexity_model,
                    "parameters": params,
                    "seed": seed,
                    "benchmark_version": benchmark_version,
                    "source": "search",
                }
            )
    return candidates


def build_baseline_candidate(
    baseline_cfg: dict[str, Any], family_specs: dict[str, FamilySpec], seed: int, benchmark_version: str
) -> dict[str, Any]:
    baseline_family = baseline_cfg.get("family")
    if baseline_family not in family_specs:
        raise ValueError(f"Baseline family '{baseline_family}' is not in enabled families")
    spec = family_specs[baseline_family]
    nominal = baseline_cfg.get("nominal_configuration", {})
    params = midpoint_params(spec)
    for param_name, value in nominal.get("parameters", {}).items():
        if param_name in params:
            params[param_name] = value
    mover_count = int(nominal.get("num_arms", sum(spec.mover_count) / 2))
    mover_count = max(spec.mover_count[0], min(spec.mover_count[1], mover_count))

    return {
        "candidate_id": f"s{seed}_baseline",
        "family": baseline_family,
        "mover_count": mover_count,
        "chain_template": list(spec.chain_templates[0]),
        "reach_model": spec.reach_model,
        "footprint_model": spec.footprint_model,
        "complexity_model": spec.complexity_model,
        "parameters": params,
        "seed": seed,
        "benchmark_version": benchmark_version,
        "source": "baseline_nominal",
    }


def _balanced_counts(total_candidates: int, families: list[str]) -> dict[str, int]:
    base = total_candidates // len(families)
    remainder = total_candidates % len(families)
    counts = {}
    for idx, family in enumerate(families):
        counts[family] = base + (1 if idx < remainder else 0)
    return counts


def _sample_param(
    rng: random.Random,
    bounds: tuple[float, float] | tuple[int, int],
    slot: int,
    total_slots: int,
) -> int | float:
    low, high = bounds
    if isinstance(low, int) and isinstance(high, int):
        values = list(range(int(low), int(high) + 1))
        return int(values[slot % len(values)])
    if total_slots <= 1:
        return round(rng.uniform(float(low), float(high)), 6)
    bucket_width = (float(high) - float(low)) / float(total_slots)
    bucket_low = float(low) + (bucket_width * float(slot))
    bucket_high = float(high) if slot == total_slots - 1 else bucket_low + bucket_width
    return round(rng.uniform(bucket_low, bucket_high), 6)


def _shuffled_slots(rng: random.Random, count: int) -> list[int]:
    slots = list(range(max(1, count)))
    rng.shuffle(slots)
    return slots
