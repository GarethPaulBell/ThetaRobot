from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    auth_secret: str
    access_cookie_name: str
    refresh_cookie_name: str
    access_ttl_seconds: int
    refresh_ttl_seconds: int
    bootstrap_email: str
    bootstrap_password: str
    bootstrap_display_name: str
    bootstrap_role: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        auth_secret=os.getenv("THETA_AUTH_SECRET", "change-me-in-production"),
        access_cookie_name=os.getenv("THETA_ACCESS_COOKIE_NAME", "theta_access_token"),
        refresh_cookie_name=os.getenv("THETA_REFRESH_COOKIE_NAME", "theta_refresh_token"),
        access_ttl_seconds=int(os.getenv("THETA_ACCESS_TTL_SECONDS", "900")),
        refresh_ttl_seconds=int(os.getenv("THETA_REFRESH_TTL_SECONDS", "604800")),
        bootstrap_email=os.getenv("THETA_BOOTSTRAP_EMAIL", "operator@theta.local"),
        bootstrap_password=os.getenv("THETA_BOOTSTRAP_PASSWORD", "theta-operator"),
        bootstrap_display_name=os.getenv("THETA_BOOTSTRAP_DISPLAY_NAME", "Theta Operator"),
        bootstrap_role=os.getenv("THETA_BOOTSTRAP_ROLE", "operator"),
    )


def reset_settings_cache() -> None:
    get_settings.cache_clear()
