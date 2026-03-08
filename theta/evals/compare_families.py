from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def compare_families(root: Path) -> dict[str, dict[str, Any]]:
    summary = _load_latest_summary(root)
    out: dict[str, dict[str, Any]] = {}
    top_per_family = summary.get("top_per_family", {})
    if not isinstance(top_per_family, dict):
        return out
    for family, row in top_per_family.items():
        if not isinstance(row, dict):
            continue
        metrics = row["metrics"]
        out[family] = {
            "candidate_id": row["candidate"]["candidate_id"],
            "throughput": metrics["throughput"],
            "capex": metrics["capex"],
            "complexity": metrics["complexity"],
            "score": metrics["score"],
        }
    return out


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
    print(json.dumps(compare_families(repo), indent=2))
