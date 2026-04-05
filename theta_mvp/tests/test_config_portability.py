from __future__ import annotations

from pathlib import Path

from theta_mvp.config_loader import load_named_benchmark_yaml


def test_packaged_defaults_load() -> None:
    families = load_named_benchmark_yaml("families")
    assert "families" in families


def test_override_config_dir_is_respected(monkeypatch, tmp_path: Path) -> None:
    override = tmp_path / "override"
    override.mkdir()
    for filename in ("families.yaml", "task_model.yaml", "cost_model.yaml", "scoring.yaml"):
        payload = "root: true\n" if filename == "families.yaml" else "{}\n"
        (override / filename).write_text(payload, encoding="utf-8")
    monkeypatch.setenv("THETA_CONFIG_DIR", str(override))
    overridden = load_named_benchmark_yaml("families")
    assert overridden["root"] is True
