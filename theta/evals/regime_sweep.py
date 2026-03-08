from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.benchmark_runner import load_and_validate_configs, run_benchmark
from evals.regime_report import write_regime_report
from evals.regime_selection import primary_selection_config, select_primary_benchmark_rate
from evals.regime_summary import build_cross_rate_frontier_summary, write_cross_rate_frontier_csv
from theta_core.experiment_log import save_json, utc_run_id


def run_regime_sweep(
    repo_root: Path,
    *,
    arrival_rates: list[float] | None = None,
    total_candidates: int | None = None,
    random_seeds: list[int] | None = None,
    output_root: Path | None = None,
) -> dict[str, Any]:
    cfg = load_and_validate_configs(repo_root)
    sweep_cfg = cfg["scoring"].get("regime_analysis", {})
    rates = arrival_rates or [float(rate) for rate in sweep_cfg.get("arrival_rate_sweep_fruit_per_s", [])]
    if not rates:
        raise ValueError("No arrival rates provided and scoring.regime_analysis.arrival_rate_sweep_fruit_per_s is empty")

    sweep_id = utc_run_id()
    sweep_root = output_root or (repo_root / "results" / "sweeps" / f"sweep_{sweep_id}")
    sweep_root.mkdir(parents=True, exist_ok=True)

    rate_summaries: list[dict[str, Any]] = []
    for rate in rates:
        rate_token = _rate_token(rate)
        run_root = sweep_root / f"rate_{rate_token}"
        summary = run_benchmark(
            repo_root,
            overrides={
                "arrival_rate_fruit_per_s": float(rate),
                **({"total_candidates": int(total_candidates)} if total_candidates is not None else {}),
                **({"random_seeds": list(random_seeds)} if random_seeds is not None else {}),
            },
            run_root_override=run_root,
            write_latest_pointer=False,
        )
        summary["run_dir"] = str(run_root)
        summary["summary_path"] = str(run_root / "summary.json")
        summary["report_path"] = str(run_root / "report.md")
        rate_summaries.append(summary)

    cross_rate_summary = build_cross_rate_frontier_summary(rate_summaries, cfg["scoring"])
    selection_result = select_primary_benchmark_rate(cross_rate_summary, primary_selection_config(cfg["scoring"]))
    _mark_selected_rate(cross_rate_summary, selection_result)

    summary_payload = {
        "sweep_id": sweep_id,
        "benchmark_name": cfg["proof_point"]["benchmark_name"],
        "arrival_rates_fruit_per_s": [round(float(rate), 6) for rate in rates],
        "cross_rate_summary": cross_rate_summary,
        "primary_selection": selection_result,
    }

    for rate_row in cross_rate_summary.get("rate_summaries", []):
        rate_token = _rate_token(float(rate_row["arrival_rate_fruit_per_s"]))
        save_json(
            sweep_root / f"regime_rate_{rate_token}_summary.json",
            {
                "sweep_id": sweep_id,
                "benchmark_name": cfg["proof_point"]["benchmark_name"],
                **rate_row,
            },
        )

    save_json(sweep_root / "regime_frontier_summary.json", summary_payload)
    write_cross_rate_frontier_csv(sweep_root / "regime_frontier_summary.csv", cross_rate_summary)
    write_regime_report(
        sweep_root / "report.md",
        benchmark_name=cfg["proof_point"]["benchmark_name"],
        sweep_id=sweep_id,
        cross_rate_summary=cross_rate_summary,
        selection_result=selection_result,
    )
    save_json(
        repo_root / "results" / "reports" / "latest_regime_sweep.json",
        {
            "authoritative_sweep_id": sweep_id,
            "authoritative_sweep_dir": str(sweep_root),
            "summary_path": str(sweep_root / "regime_frontier_summary.json"),
            "report_path": str(sweep_root / "report.md"),
        },
    )
    return summary_payload


def _mark_selected_rate(cross_rate_summary: dict[str, Any], selection_result: dict[str, Any]) -> None:
    selected_rate = selection_result.get("selected_rate_fruit_per_s")
    for rate_row in cross_rate_summary.get("rate_summaries", []):
        rate_row["use_for_claims"] = bool(
            selected_rate is not None
            and abs(float(rate_row["arrival_rate_fruit_per_s"]) - float(selected_rate)) <= 1e-9
        )


def _rate_token(rate: float) -> str:
    return f"{float(rate):.1f}".replace(".", "p")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Theta benchmark over a sweep of arrival rates.")
    parser.add_argument(
        "--arrival-rates",
        nargs="*",
        type=float,
        default=None,
        help="Arrival rates in fruit/s. Defaults to scoring.regime_analysis.arrival_rate_sweep_fruit_per_s.",
    )
    parser.add_argument(
        "--total-candidates",
        type=int,
        default=None,
        help="Override search.total_candidates for each swept rate.",
    )
    parser.add_argument(
        "--random-seeds",
        nargs="*",
        type=int,
        default=None,
        help="Override search.random_seeds for each swept rate.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help="Optional output directory for the sweep artifacts.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    summary = run_regime_sweep(
        ROOT,
        arrival_rates=args.arrival_rates,
        total_candidates=args.total_candidates,
        random_seeds=args.random_seeds,
        output_root=args.output_root,
    )
    print(
        json.dumps(
            {
                "sweep_id": summary["sweep_id"],
                "selected_rate_fruit_per_s": summary["primary_selection"]["selected_rate_fruit_per_s"],
                "rate_count": summary["cross_rate_summary"]["rate_count"],
            },
            indent=2,
        )
    )
