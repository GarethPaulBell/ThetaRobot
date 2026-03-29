"""CLI entry point. Usage: python -m theta_mvp.api.main --problem <path> --config <path>"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from theta_mvp.api.schemas.problem_definition import (
    FAMILY_NAME_MAP,
    load_problem_definition,
)
from theta_mvp.api.schemas.evaluation_config import load_evaluation_config
from theta_mvp.api.schemas.executive_report import validate_executive_report
from theta_mvp.reporting.executive_brief import build_executive_report, write_executive_report
from theta_mvp.reporting.sensitivity_mapper import identify_failure_modes
from theta_mvp.scoring_and_ranking.pareto_front import select_shortlist
from theta_mvp.scoring_and_ranking.tradeoffs import score_candidates, simulate_candidates
from theta_mvp.search_engine.constraints import build_constraints
from theta_mvp.search_engine.generator import generate_feasible_candidates

INTERNAL_TO_USER_FAMILY_MAP = {internal: user for user, internal in FAMILY_NAME_MAP.items()}


def _to_user_family_name(internal_family: str) -> str:
    return INTERNAL_TO_USER_FAMILY_MAP.get(internal_family, internal_family)


def main() -> None:
    parser = argparse.ArgumentParser(description="Theta MVP - Architecture Decision Engine")
    parser.add_argument("--problem", required=True, help="Path to problem_definition.yaml")
    parser.add_argument("--config", required=True, help="Path to evaluation_config.yaml")
    parser.add_argument("--candidates", type=int, default=30, help="Candidates to generate per seed")
    parser.add_argument("--rank", action="store_true", help="Rank feasible candidates and return a shortlist")
    parser.add_argument("--output", help="Write executive_report.json to this path when used with --rank")
    args = parser.parse_args()

    if args.output and not args.rank:
        parser.error("--output requires --rank")

    problem = load_problem_definition(args.problem)
    config = load_evaluation_config(args.config)
    constraints = build_constraints(problem, seed=config.simulation.seed)
    feasible = generate_feasible_candidates(constraints, total_candidates=args.candidates)

    output = {
        "project_name": problem.project_name,
        "feasible_count": len(feasible),
        "candidates": [
            {
                "candidate_id": candidate["candidate_id"],
                "family": _to_user_family_name(str(candidate["family"])),
            }
            for candidate in feasible
        ],
    }
    if args.rank:
        simulation_results = simulate_candidates(feasible, constraints)
        scored = score_candidates(
            feasible,
            constraints,
            config.scoring_weights,
            simulation_results,
        )
        shortlist = select_shortlist(scored)
        failure_modes_by_id = {
            candidate.candidate_id: identify_failure_modes(
                candidate,
                shortlist,
                config.sensitivity_analysis,
                constraints,
                config.scoring_weights,
            )
            for candidate in shortlist
        }
        output["shortlist"] = [
            {
                "rank": rank,
                "candidate_id": candidate.candidate_id,
                "family": candidate.family,
                "metrics": {
                    "throughput_pph": round(candidate.throughput_pph, 1),
                    "capex_estimated": round(candidate.capex_estimated, 0),
                    "utilisation_pct": round(candidate.utilisation_pct, 1),
                    "footprint_m2": round(candidate.footprint_m2, 1),
                },
            }
            for rank, candidate in enumerate(shortlist, start=1)
        ]
        if args.output:
            if not shortlist:
                print("No ranked shortlist available for executive report generation.", file=sys.stderr)
                raise SystemExit(1)
            report = build_executive_report(
                project_name=problem.project_name,
                problem_ref=config.problem_ref,
                shortlist=shortlist,
                failure_modes_by_id=failure_modes_by_id,
            )
            try:
                validate_executive_report(report)
            except Exception as exc:
                print(str(exc), file=sys.stderr)
                raise SystemExit(1) from exc
            output_path = Path(args.output)
            write_executive_report(report, output_path)
            print(str(output_path))
            return
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
