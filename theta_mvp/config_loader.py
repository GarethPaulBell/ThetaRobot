from __future__ import annotations

import os
from importlib.resources import files
from pathlib import Path
from typing import Any

import yaml

DEFAULTS_PACKAGE = "theta_mvp.config.defaults"
BENCHMARK_FILES = {
    "families": "families.yaml",
    "task_model": "task_model.yaml",
    "cost_model": "cost_model.yaml",
    "scoring": "scoring.yaml",
}


def get_override_config_dir() -> Path | None:
    raw = os.getenv("THETA_CONFIG_DIR", "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser().resolve()
    if not path.exists():
        raise ValueError(f"THETA_CONFIG_DIR does not exist: {path}")
    return path


def read_benchmark_asset(filename: str) -> str:
    override = get_override_config_dir()
    if override is not None:
        target = override / filename
        if not target.exists():
            raise ValueError(f"Missing config asset in THETA_CONFIG_DIR: {target}")
        return target.read_text(encoding="utf-8")
    return files(DEFAULTS_PACKAGE).joinpath(filename).read_text(encoding="utf-8")


def load_benchmark_yaml(filename: str) -> dict[str, Any]:
    raw = yaml.safe_load(read_benchmark_asset(filename))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected a mapping in benchmark asset {filename}")
    return raw


def load_named_benchmark_yaml(name: str) -> dict[str, Any]:
    try:
        filename = BENCHMARK_FILES[name]
    except KeyError as exc:
        raise ValueError(f"Unknown benchmark config: {name}") from exc
    return load_benchmark_yaml(filename)
