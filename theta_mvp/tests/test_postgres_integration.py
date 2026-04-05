from __future__ import annotations

import pytest
from docker.errors import DockerException

testcontainers = pytest.importorskip("testcontainers.postgres")

from theta_mvp.db.bootstrap import bootstrap_default_user, run_migrations
from theta_mvp.db.repository import get_user_by_email
from theta_mvp.db.session import create_session, reset_database_state
from theta_mvp.settings import reset_settings_cache


def test_postgres_migrations_and_bootstrap(monkeypatch) -> None:
    try:
        with testcontainers.PostgresContainer("postgres:16-alpine") as postgres:
            monkeypatch.setenv("THETA_DATABASE_URL", postgres.get_connection_url())
            monkeypatch.setenv("THETA_BOOTSTRAP_EMAIL", "operator@theta.local")
            monkeypatch.setenv("THETA_BOOTSTRAP_PASSWORD", "theta-operator")
            monkeypatch.setenv("THETA_AUTH_SECRET", "integration-secret-with-sufficient-length-123456")
            reset_settings_cache()
            reset_database_state()
            run_migrations()
            bootstrap_default_user()
            with create_session() as session:
                user = get_user_by_email(session, "operator@theta.local")
            assert user is not None
    except DockerException:
        pytest.skip("Docker is not available for Postgres integration tests.")
