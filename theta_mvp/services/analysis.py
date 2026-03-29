from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from theta_mvp.api.schemas.evaluation_config import EvaluationConfig
from theta_mvp.api.schemas.executive_report import ExecutiveReport, validate_executive_report
from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.api.schemas.http_response import AnalysisResponse
from theta_mvp.api.schemas.problem_definition import ProblemDefinition, load_problem_definition
from theta_mvp.audit.logger import log_event
from theta_mvp.audit.run_registry import save_run
from theta_mvp.audit.schema import RunRecord
from theta_mvp.reporting.assumptions import build_assumptions_block, build_scope_block
from theta_mvp.reporting.decision_threshold import evaluate_decision_strength
from theta_mvp.reporting.executive_brief import build_executive_report, write_executive_report
from theta_mvp.reporting.sensitivity_mapper import identify_failure_modes
from theta_mvp.scoring_and_ranking.pareto_front import select_shortlist
from theta_mvp.scoring_and_ranking.tradeoffs import score_candidates, simulate_candidates
from theta_mvp.search_engine.constraints import (
    CandidateConstraints,
    build_constraints,
    build_constraints_from_request,
)
from theta_mvp.search_engine.generator import generate_feasible_candidates

RESULTS_ROOT = Path(__file__).resolve().parents[1] / "results"
RUNS_ROOT = RESULTS_ROOT / "runs"


@dataclass(frozen=True)
class PreviewResult:
    request: AnalysisRequest
    constraints: CandidateConstraints
    feasible_candidates: list[dict]

    @property
    def feasible_count(self) -> int:
        return len(self.feasible_candidates)


@dataclass(frozen=True)
class AnalysisExecution:
    run_id: str
    generated_at: datetime
    request: AnalysisRequest
    report: ExecutiveReport
    feasible_count: int
    problem_input_hash: str
    request_path: Path | None
    report_path: Path | None

    def to_response(self) -> AnalysisResponse:
        return AnalysisResponse(
            run_id=self.run_id,
            generated_at=self.generated_at,
            feasible_count=self.feasible_count,
            report=self.report,
        )


def normalize_request_from_yaml(
    problem_path: str | Path,
    config_path: str | Path,
    *,
    total_candidates: int,
) -> AnalysisRequest:
    problem = load_problem_definition(problem_path)
    config = load_evaluation_config(config_path)
    return AnalysisRequest.from_problem_and_config(
        problem,
        config,
        total_candidates=total_candidates,
    )


def load_evaluation_config(path: str | Path) -> EvaluationConfig:
    from theta_mvp.api.schemas.evaluation_config import load_evaluation_config as _load

    return _load(path)


def hash_analysis_request(request: AnalysisRequest) -> str:
    payload = json.dumps(request.effective_payload(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def preview_analysis(request: AnalysisRequest) -> PreviewResult:
    constraints = build_constraints_from_request(request)
    feasible = generate_feasible_candidates(constraints, total_candidates=request.total_candidates)
    return PreviewResult(request=request, constraints=constraints, feasible_candidates=feasible)


def execute_analysis(
    request: AnalysisRequest,
    *,
    run_id: str | None = None,
    operator_note: str | None = None,
    persist: bool = True,
) -> AnalysisExecution:
    run_id = run_id or str(uuid.uuid4())
    generated_at = datetime.now(timezone.utc)
    preview = preview_analysis(request)
    config = request.to_evaluation_config()
    shortlist = _build_shortlist(preview.feasible_candidates, preview.constraints, config)
    if not shortlist:
        raise ValueError("No ranked shortlist available for the supplied request.")
    failure_modes_by_id = {
        candidate.candidate_id: identify_failure_modes(
            candidate,
            shortlist,
            config.sensitivity_analysis,
            preview.constraints,
            config.scoring_weights,
        )
        for candidate in shortlist
    }
    assumptions = build_assumptions_block(shortlist, preview.constraints)
    report = build_executive_report(
        generated_at=generated_at,
        project_name=request.project_name,
        shortlist=shortlist,
        failure_modes_by_id=failure_modes_by_id,
        assumptions=assumptions,
        scope=build_scope_block(),
        recommendation_strength=evaluate_decision_strength(
            shortlist,
            request.max_capex_usd,
            assumptions.confidence_level,
        ),
        throughput_target_pph=request.throughput_target_pph,
        max_capex_usd=request.max_capex_usd,
    )
    report = validate_executive_report(report.model_dump(mode="json"))
    request_path: Path | None = None
    report_path: Path | None = None
    input_hash = hash_analysis_request(request)
    if persist:
        bundle_dir = RUNS_ROOT / run_id
        bundle_dir.mkdir(parents=True, exist_ok=True)
        request_path = bundle_dir / "request.json"
        report_path = bundle_dir / "report.json"
        request_path.write_text(
            json.dumps(request.model_dump(mode="json"), indent=2),
            encoding="utf-8",
        )
        write_executive_report(report.model_dump(mode="json"), report_path)
        save_run(
            RunRecord(
                run_id=run_id,
                project_name=request.project_name,
                created_at=generated_at.isoformat(),
                problem_input_hash=input_hash,
                request_path=str(request_path.resolve()),
                report_path=str(report_path.resolve()),
                feasible_count=preview.feasible_count,
                recommendation_strength=report.recommendation_strength,
                operator_note=operator_note,
            )
        )
    log_event(
        run_id,
        "INFO",
        "analysis_completed",
        {
            "project_name": request.project_name,
            "feasible_count": preview.feasible_count,
            "recommendation_strength": report.recommendation_strength,
        },
    )
    return AnalysisExecution(
        run_id=run_id,
        generated_at=generated_at,
        request=request,
        report=report,
        feasible_count=preview.feasible_count,
        problem_input_hash=input_hash,
        request_path=request_path,
        report_path=report_path,
    )


def _build_shortlist(
    feasible_candidates: list[dict],
    constraints: CandidateConstraints,
    config: EvaluationConfig,
):
    simulation_results = simulate_candidates(feasible_candidates, constraints)
    scored = score_candidates(
        feasible_candidates,
        constraints,
        config.scoring_weights,
        simulation_results,
    )
    return select_shortlist(scored)
