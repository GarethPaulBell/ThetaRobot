from __future__ import annotations

from theta_mvp.audit.schema import AuditEventRecord
from theta_mvp.db.repository import save_audit_event
from theta_mvp.db.session import create_session


def log_event(
    run_id: str | None,
    level: str,
    message: str,
    event_type: str | None = None,
    *,
    user_id: str | None = None,
    context: dict | None = None,
) -> AuditEventRecord:
    with create_session() as session:
        return save_audit_event(
            session,
            level=level,
            event_type=event_type or message,
            message=message,
            run_id=run_id,
            user_id=user_id,
            context=context,
        )
