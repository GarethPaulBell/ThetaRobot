from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@pytest.fixture()
def isolated_results(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    from theta_mvp.audit import logger, run_registry
    from theta_mvp.services import analysis

    results_root = tmp_path / "results"
    monkeypatch.setattr(logger, "LOG_PATH", results_root / "logs" / "audit.jsonl")
    monkeypatch.setattr(run_registry, "DB_PATH", results_root / "run_registry.db")
    monkeypatch.setattr(analysis, "RESULTS_ROOT", results_root)
    monkeypatch.setattr(analysis, "RUNS_ROOT", results_root / "runs")
    return results_root
