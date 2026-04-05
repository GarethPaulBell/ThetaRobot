from __future__ import annotations

from datetime import datetime

from theta_mvp.api.schemas.executive_report import ExecutiveReport
from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.audit.schema import RunRecord
from theta_mvp.db.repository import RunFilters, finalise_run, get_run as repo_get_run, list_runs as repo_list_runs
from theta_mvp.db.repository import save_run as repo_save_run
from theta_mvp.db.session import create_session


def save_run(
    *,
    run_id: str,
    project_name: str,
    created_by_id: str,
    created_at: datetime,
    problem_input_hash: str,
    request_payload: AnalysisRequest,
    report_payload: ExecutiveReport,
    feasible_count: int,
    recommendation_strength: str,
    operator_note: str | None = None,
) -> RunRecord:
    with create_session() as session:
        return repo_save_run(
            session,
            run_id=run_id,
            project_name=project_name,
            created_by_id=created_by_id,
            created_at=created_at,
            problem_input_hash=problem_input_hash,
            request_payload=request_payload,
            report_payload=report_payload,
            feasible_count=feasible_count,
            recommendation_strength=recommendation_strength,
            operator_note=operator_note,
        )


def get_run(run_id: str) -> RunRecord | None:
    with create_session() as session:
        return repo_get_run(session, run_id)


def list_runs(
    limit: int = 50,
    project_filter: str | None = None,
    *,
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    finalised: bool | None = None,
) -> list[RunRecord]:
    with create_session() as session:
        return repo_list_runs(
            session,
            RunFilters(
                project_name=project_filter,
                created_after=created_after,
                created_before=created_before,
                finalised=finalised,
                limit=limit,
            ),
        )


def mark_finalised(run_id: str, operator_id: str) -> RunRecord | None:
    with create_session() as session:
        return finalise_run(session, run_id, operator_id)
