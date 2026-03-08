from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def reproducibility_report(root: Path) -> dict[str, Any]:
    summary = _load_latest_summary(root)
    value = summary.get("reproducibility_summary", {})
    if isinstance(value, dict):
        return value
    return {}


def _load_latest_summary(root: Path) -> dict[str, Any]:
    latest = root / "results" / "reports" / "latest_run.json"
    if not latest.exists():
        raise FileNotFoundError("No latest_run.json found. Run benchmark_runner.py first.")
    payload = json.loads(latest.read_text(encoding="utf-8"))
    summary_path = Path(payload["summary_path"])
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if not isinstance(summary, dict):
        raise ValueError(f"Invalid summary payload at {summary_path}")
    return summary


if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    print(json.dumps(reproducibility_report(repo), indent=2))
