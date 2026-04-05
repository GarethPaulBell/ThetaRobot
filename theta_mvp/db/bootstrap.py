from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config

from theta_mvp.auth import hash_password
from theta_mvp.db.repository import count_users, get_user_by_email, save_user
from theta_mvp.db.session import create_session, get_database_url

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def run_migrations() -> None:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    config.set_main_option("sqlalchemy.url", get_database_url())
    command.upgrade(config, "head")


def bootstrap_default_user() -> None:
    from theta_mvp.settings import get_settings

    settings = get_settings()
    if not settings.bootstrap_email or not settings.bootstrap_password:
        return
    with create_session() as session:
        if count_users(session) and get_user_by_email(session, settings.bootstrap_email):
            return
        if get_user_by_email(session, settings.bootstrap_email):
            return
        save_user(
            session,
            email=settings.bootstrap_email,
            display_name=settings.bootstrap_display_name,
            password_hash=hash_password(settings.bootstrap_password),
            role=settings.bootstrap_role,
        )
