"""CLI entry point. Usage: python -m theta_mvp.api.main --problem <path> --config <path>"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from theta_mvp.api.schemas.problem_definition import FAMILY_NAME_MAP
from theta_mvp.reporting.executive_brief import write_executive_report
from theta_mvp.services.analysis import execute_analysis, normalize_request_from_yaml, preview_analysis

INTERNAL_TO_USER_FAMILY_MAP = {internal: user for user, internal in FAMILY_NAME_MAP.items()}


def _to_user_family_name(internal_family: str) -> str:
    return INTERNAL_TO_USER_FAMILY_MAP.get(internal_family, internal_family)


def main() -> None:
    parser = argparse.ArgumentParser(description="Theta MVP - Architecture Decision Engine")
    parser.add_argument("--problem", help="Path to problem_definition.yaml")
    parser.add_argument("--config", help="Path to evaluation_config.yaml")
    parser.add_argument("--candidates", type=int, default=30, help="Candidates to generate per seed")
    parser.add_argument("--rank", action="store_true", help="Rank feasible candidates and return a shortlist")
    parser.add_argument("--output", help="Write executive_report.json to this path when used with --rank")
    parser.add_argument("--serve", action="store_true", help="Start the FastAPI service instead of the CLI flow")
    parser.add_argument("--host", default="127.0.0.1", help="Host for --serve")
    parser.add_argument("--port", type=int, default=8000, help="Port for --serve")
    args = parser.parse_args()

    if args.output and not args.rank:
        parser.error("--output requires --rank")
    if args.serve:
        import uvicorn

        uvicorn.run("theta_mvp.api.server:app", host=args.host, port=args.port)
        return
    if not args.problem or not args.config:
        parser.error("--problem and --config are required unless --serve is used")

    request = normalize_request_from_yaml(
        args.problem,
        args.config,
        total_candidates=args.candidates,
    )
    preview = preview_analysis(request)

    output = {
        "project_name": request.project_name,
        "feasible_count": preview.feasible_count,
        "candidates": [
            {
                "candidate_id": candidate["candidate_id"],
                "family": _to_user_family_name(str(candidate["family"])),
            }
            for candidate in preview.feasible_candidates
        ],
    }
    if args.rank:
        try:
            execution = execute_analysis(request)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc
        if args.output:
            output_path = Path(args.output)
            write_executive_report(execution.report.model_dump(mode="json"), output_path)
            print(str(output_path))
            return
        print(json.dumps(execution.to_response().model_dump(mode="json"), indent=2))
        return
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
