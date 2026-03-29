from __future__ import annotations

import sqlite3
from pathlib import Path

from theta_mvp.audit.schema import RunRecord

DB_PATH = Path(__file__).resolve().parents[1] / "results" / "run_registry.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            project_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            problem_input_hash TEXT NOT NULL,
            request_path TEXT NOT NULL,
            report_path TEXT NOT NULL,
            feasible_count INTEGER NOT NULL,
            recommendation_strength TEXT NOT NULL,
            finalised INTEGER NOT NULL DEFAULT 0,
            finalised_by TEXT,
            finalised_at TEXT,
            operator_note TEXT
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs(created_at DESC)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_runs_project_name ON runs(project_name)"
    )
    return connection


def save_run(record: RunRecord) -> None:
    with _connect() as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO runs (
                run_id, project_name, created_at, problem_input_hash, request_path, report_path,
                feasible_count, recommendation_strength, finalised, finalised_by, finalised_at,
                operator_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.run_id,
                record.project_name,
                record.created_at,
                record.problem_input_hash,
                record.request_path,
                record.report_path,
                record.feasible_count,
                record.recommendation_strength,
                int(record.finalised),
                record.finalised_by,
                record.finalised_at,
                record.operator_note,
            ),
        )


def get_run(run_id: str) -> RunRecord | None:
    with _connect() as connection:
        row = connection.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    return _row_to_record(row) if row else None


def list_runs(limit: int = 50, project_filter: str | None = None) -> list[RunRecord]:
    query = "SELECT * FROM runs"
    params: list[object] = []
    if project_filter:
        query += " WHERE project_name = ?"
        params.append(project_filter)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    with _connect() as connection:
        rows = connection.execute(query, params).fetchall()
    return [_row_to_record(row) for row in rows]


def mark_finalised(run_id: str, operator_name: str) -> None:
    from datetime import datetime, timezone

    with _connect() as connection:
        connection.execute(
            """
            UPDATE runs
            SET finalised = 1, finalised_by = ?, finalised_at = ?
            WHERE run_id = ?
            """,
            (operator_name, datetime.now(timezone.utc).isoformat(), run_id),
        )


def _row_to_record(row: sqlite3.Row) -> RunRecord:
    return RunRecord(
        run_id=row["run_id"],
        project_name=row["project_name"],
        created_at=row["created_at"],
        problem_input_hash=row["problem_input_hash"],
        request_path=row["request_path"],
        report_path=row["report_path"],
        feasible_count=row["feasible_count"],
        recommendation_strength=row["recommendation_strength"],
        finalised=bool(row["finalised"]),
        finalised_by=row["finalised_by"],
        finalised_at=row["finalised_at"],
        operator_note=row["operator_note"],
    )
