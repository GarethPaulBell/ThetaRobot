from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from theta_mvp.api.schemas.executive_report import ExecutiveReport
from theta_mvp.api.schemas.http_request import AnalysisRequest
from theta_mvp.audit.schema import AuditEventRecord, RunRecord, UserRecord
from theta_mvp.db.models import AuditEvent, Run, User


@dataclass(frozen=True)
class RunFilters:
    project_name: str | None = None
    created_after: datetime | None = None
    created_before: datetime | None = None
    finalised: bool | None = None
    limit: int = 50


def save_user(
    session: Session,
    *,
    email: str,
    display_name: str,
    password_hash: str,
    role: str,
) -> UserRecord:
    user = User(email=email.lower(), display_name=display_name, password_hash=password_hash, role=role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return _user_record(user)


def get_user_by_email(session: Session, email: str) -> UserRecord | None:
    user = session.scalar(select(User).where(User.email == email.lower()))
    return _user_record(user) if user else None


def get_user_by_id(session: Session, user_id: str) -> UserRecord | None:
    user = session.get(User, user_id)
    return _user_record(user) if user else None


def count_users(session: Session) -> int:
    return len(session.scalars(select(User.id)).all())


def save_run(
    session: Session,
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
    run = Run(
        run_id=run_id,
        project_name=project_name,
        created_by_id=created_by_id,
        created_at=created_at,
        problem_input_hash=problem_input_hash,
        request_payload=request_payload.model_dump(mode="json"),
        report_payload=report_payload.model_dump(mode="json"),
        feasible_count=feasible_count,
        recommendation_strength=recommendation_strength,
        operator_note=operator_note,
    )
    session.add(run)
    session.commit()
    session.refresh(run)
    return _run_record(run)


def get_run(session: Session, run_id: str) -> RunRecord | None:
    run = session.get(Run, run_id)
    return _run_record(run) if run else None


def list_runs(session: Session, filters: RunFilters) -> list[RunRecord]:
    stmt: Select[tuple[Run]] = select(Run).order_by(Run.created_at.desc()).limit(filters.limit)
    if filters.project_name:
        stmt = stmt.where(Run.project_name.ilike(f"%{filters.project_name}%"))
    if filters.created_after:
        stmt = stmt.where(Run.created_at >= filters.created_after)
    if filters.created_before:
        stmt = stmt.where(Run.created_at <= filters.created_before)
    if filters.finalised is not None:
        stmt = stmt.where(Run.finalised == filters.finalised)
    runs = session.scalars(stmt).all()
    return [_run_record(run) for run in runs]


def finalise_run(session: Session, run_id: str, operator_id: str) -> RunRecord | None:
    run = session.get(Run, run_id)
    if run is None:
        return None
    run.finalised = True
    run.finalised_by_id = operator_id
    run.finalised_at = datetime.now(timezone.utc)
    session.add(run)
    session.commit()
    session.refresh(run)
    return _run_record(run)


def save_audit_event(
    session: Session,
    *,
    level: str,
    event_type: str,
    message: str,
    user_id: str | None = None,
    run_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> AuditEventRecord:
    event = AuditEvent(
        level=level,
        event_type=event_type,
        message=message,
        user_id=user_id,
        run_id=run_id,
        context=context or {},
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return AuditEventRecord(
        id=event.id,
        created_at=event.created_at.isoformat(),
        user_id=event.user_id,
        run_id=event.run_id,
        level=event.level,
        event_type=event.event_type,
        message=event.message,
        context=event.context,
    )


def _run_record(run: Run) -> RunRecord:
    return RunRecord(
        run_id=run.run_id,
        project_name=run.project_name,
        created_at=run.created_at.isoformat(),
        created_by_id=run.created_by_id,
        request_payload=run.request_payload,
        report_payload=run.report_payload,
        problem_input_hash=run.problem_input_hash,
        feasible_count=run.feasible_count,
        recommendation_strength=run.recommendation_strength,
        finalised=run.finalised,
        finalised_by_id=run.finalised_by_id,
        finalised_at=run.finalised_at.isoformat() if run.finalised_at else None,
        operator_note=run.operator_note,
    )


def _user_record(user: User) -> UserRecord:
    return UserRecord(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        password_hash=user.password_hash,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at.isoformat(),
    )
