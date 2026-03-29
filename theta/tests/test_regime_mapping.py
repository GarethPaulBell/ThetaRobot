import json
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class RegimeMappingTests(unittest.TestCase):
    def test_build_regime_mapping_summary_tracks_boundaries(self) -> None:
        from evals.regime_mapping import (
            build_regime_boundary_artifacts,
            build_regime_mapping_summary,
            classify_regime_point,
        )

        baseline_point = {
            "point_id": "baseline:current",
            "axis_id": "baseline",
            "axis_label": "Baseline",
            "level_id": "current",
            "level_label": "Current",
            "order": 0,
            "is_baseline_level": True,
            "winner": {"candidate_id": "winner_a", "genotype_id": "winner_a", "family": "rod"},
            "winner_metrics": {"score": 100.0, "throughput": 3.0},
            "baseline_candidate": _baseline_candidate_status(score=100.0, throughput=3.0),
            "production_debug_artifacts": {"winner_replay_manifest": "baseline_manifest.json"},
            "production_benchmark_summary": {"benchmark_runtime_budget_pass": True},
            "summary_path": "baseline_summary.json",
            "report_path": "baseline_report.md",
            "run_dir": "baseline_run",
        }
        baseline_point["comparison"] = {
            "stable": True,
            "degraded": False,
            "failed": False,
            "inverted": False,
            "failure_mode": None,
            "degradation_signals": [],
        }
        baseline_identity = dict(baseline_point["winner"])

        throughput_point = _point(
            axis_id="throughput_pressure",
            axis_label="Throughput Pressure",
            level_id="above_target",
            level_label="Above target",
            order=1,
            winner_genotype_id="winner_a",
            winner_family="rod",
            baseline_candidate=_baseline_candidate_status(score=84.0, throughput=2.4),
        )
        throughput_point["comparison"] = classify_regime_point(
            point=throughput_point,
            baseline_point=baseline_point,
            baseline_identity=baseline_identity,
        )

        geometry_point = _point(
            axis_id="geometry_complexity",
            axis_label="Geometry Complexity",
            level_id="moderate",
            level_label="Moderately richer",
            order=1,
            winner_genotype_id="winner_a",
            winner_family="rod",
            baseline_candidate=_baseline_candidate_status(score=98.0, throughput=2.95),
        )
        geometry_point["comparison"] = classify_regime_point(
            point=geometry_point,
            baseline_point=baseline_point,
            baseline_identity=baseline_identity,
        )

        stressed_coordination_point = _point(
            axis_id="coordination_density",
            axis_label="Coordination Density",
            level_id="stressed",
            level_label="Stressed congestion",
            order=2,
            winner_genotype_id="winner_b",
            winner_family="cartesian",
            baseline_candidate={
                "candidate_id": "winner_a",
                "genotype_id": "winner_a",
                "family": "rod",
                "seed_count": 1,
                "feasible_seed_fraction": 0.0,
                "rejection_reason_counts": {"insufficient_source_access": 1},
                "dynamic_infeasible_reason_counts": {},
            },
        )
        stressed_coordination_point["comparison"] = classify_regime_point(
            point=stressed_coordination_point,
            baseline_point=baseline_point,
            baseline_identity=baseline_identity,
        )

        axis_results = [
            {
                "axis_id": "throughput_pressure",
                "axis_label": "Throughput Pressure",
                "levels": [_baseline_axis_copy(baseline_point, "throughput_pressure", "Throughput Pressure"), throughput_point],
            },
            {
                "axis_id": "geometry_complexity",
                "axis_label": "Geometry Complexity",
                "levels": [_baseline_axis_copy(baseline_point, "geometry_complexity", "Geometry Complexity"), geometry_point],
            },
            {
                "axis_id": "coordination_density",
                "axis_label": "Coordination Density",
                "levels": [_baseline_axis_copy(baseline_point, "coordination_density", "Coordination Density"), stressed_coordination_point],
            },
        ]

        summary = build_regime_mapping_summary(
            baseline_point=baseline_point,
            axis_results=axis_results,
        )
        artifacts = build_regime_boundary_artifacts(
            baseline_point=baseline_point,
            axis_results=axis_results,
            regime_mapping_summary=summary,
        )

        self.assertEqual(summary["winner_basin_class"], "mixed_basin")
        self.assertAlmostEqual(summary["winner_stability_fraction"], 0.666667, places=6)
        self.assertEqual(
            summary["winner_first_degradation_point"]["throughput_pressure"]["level_id"],
            "above_target",
        )
        self.assertEqual(
            summary["winner_first_failure_point"]["coordination_density"]["level_id"],
            "stressed",
        )
        self.assertEqual(
            summary["winner_first_inversion_point"]["coordination_density"]["winner_genotype_id"],
            "winner_b",
        )
        self.assertEqual(
            summary["dominant_failure_modes"][0]["failure_mode"],
            "reachability / access failure",
        )
        self.assertTrue(artifacts["stable_case"]["available"])
        self.assertEqual(artifacts["stable_case"]["axis_id"], "geometry_complexity")
        self.assertTrue(artifacts["degraded_case"]["available"])
        self.assertEqual(artifacts["degraded_case"]["axis_id"], "throughput_pressure")
        self.assertTrue(artifacts["failed_case"]["available"])
        self.assertTrue(artifacts["inversion_case"]["available"])

    def test_run_regime_mapping_writes_summary_and_pointer(self) -> None:
        from evals.regime_mapping import run_regime_mapping

        axis_specs = [
            {
                "id": "throughput_pressure",
                "label": "Throughput Pressure",
                "levels": [
                    {"id": "current", "label": "Current", "order": 0, "is_baseline": True},
                    {"id": "degraded", "label": "Degraded", "order": 1, "benchmark_overrides": {"benchmark_name": "degraded"}},
                ],
            },
            {
                "id": "geometry_complexity",
                "label": "Geometry Complexity",
                "levels": [
                    {"id": "current", "label": "Current", "order": 0, "is_baseline": True},
                    {"id": "stable", "label": "Stable", "order": 1, "benchmark_overrides": {"benchmark_name": "stable"}},
                ],
            },
            {
                "id": "coordination_density",
                "label": "Coordination Density",
                "levels": [
                    {"id": "current", "label": "Current", "order": 0, "is_baseline": True},
                    {"id": "failed", "label": "Failed", "order": 1, "benchmark_overrides": {"benchmark_name": "failed"}},
                ],
            },
        ]

        with tempfile.TemporaryDirectory() as tmp:
            output_root = Path(tmp) / "mapping_output"
            payload = run_regime_mapping(
                REPO_ROOT,
                output_root=output_root,
                axis_specs=axis_specs,
                benchmark_runner_fn=_fake_benchmark_runner,
            )

            summary_path = output_root / "summary.json"
            report_path = output_root / "report.md"
            latest_pointer = REPO_ROOT / "results" / "reports" / "latest_regime_mapping.json"
            self.assertTrue(summary_path.exists())
            self.assertTrue(report_path.exists())
            self.assertTrue(latest_pointer.exists())

            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            self.assertIn("regime_mapping_summary", summary)
            self.assertIn("regime_boundary_artifacts", summary)
            self.assertEqual(summary["regime_mapping_summary"]["winner_basin_class"], "sharp_peak")
            self.assertEqual(payload["regime_mapping_summary"]["recommended_decision"], "choose a broader-basin architecture")


def _baseline_candidate_status(
    *,
    score: float,
    throughput: float,
    conflict: float = 0.12,
    wait: float = 0.1,
) -> dict[str, object]:
    return {
        "candidate_id": "winner_a",
        "genotype_id": "winner_a",
        "family": "rod",
        "seed_count": 1,
        "feasible_seed_fraction": 1.0,
        "score_mean": score,
        "throughput_mean": throughput,
        "attainment_ratio_mean": throughput / 3.0,
        "waiting_time_s_mean": wait,
        "conflict_penalty_mean": conflict,
        "execution_failure_event_fraction_mean": 0.0,
        "rejection_reason_counts": {},
        "dynamic_infeasible_reason_counts": {},
    }


def _point(
    *,
    axis_id: str,
    axis_label: str,
    level_id: str,
    level_label: str,
    order: int,
    winner_genotype_id: str,
    winner_family: str,
    baseline_candidate: dict[str, object],
) -> dict[str, object]:
    return {
        "point_id": f"{axis_id}:{level_id}",
        "axis_id": axis_id,
        "axis_label": axis_label,
        "level_id": level_id,
        "level_label": level_label,
        "order": order,
        "is_baseline_level": False,
        "winner": {
            "candidate_id": winner_genotype_id,
            "genotype_id": winner_genotype_id,
            "family": winner_family,
        },
        "winner_metrics": {
            "score": baseline_candidate.get("score_mean", 0.0),
            "throughput": baseline_candidate.get("throughput_mean", 0.0),
        },
        "baseline_candidate": baseline_candidate,
        "production_debug_artifacts": {"winner_replay_manifest": f"{axis_id}_{level_id}_manifest.json"},
        "production_benchmark_summary": {"benchmark_runtime_budget_pass": True},
        "summary_path": f"{axis_id}_{level_id}_summary.json",
        "report_path": f"{axis_id}_{level_id}_report.md",
        "run_dir": f"{axis_id}_{level_id}_run",
    }


def _baseline_axis_copy(baseline_point: dict[str, object], axis_id: str, axis_label: str) -> dict[str, object]:
    copied = json.loads(json.dumps(baseline_point))
    copied["point_id"] = f"{axis_id}:current"
    copied["axis_id"] = axis_id
    copied["axis_label"] = axis_label
    copied["level_id"] = "current"
    copied["level_label"] = "Current"
    copied["is_baseline_level"] = True
    return copied


def _fake_benchmark_runner(
    repo_root: Path,
    *,
    overrides: dict[str, object] | None = None,
    run_root_override: Path | None = None,
    write_latest_pointer: bool = True,
) -> dict[str, object]:
    mode = str((overrides or {}).get("benchmark_name", "baseline"))
    run_root = run_root_override or (repo_root / "tmp" / mode)
    summary_path = run_root / "summary.json"
    report_path = run_root / "report.md"
    baseline_candidate = {
        "candidate_id": "winner_a",
        "genotype_id": "winner_a",
        "family": "rod",
    }
    winner_candidate = dict(baseline_candidate)
    baseline_metrics = {
        "score": 100.0,
        "throughput": 3.0,
        "waiting_time_s": 0.1,
        "conflict_penalty": 0.12,
        "trajectory_scene_obstacle_pressure_mean": 0.2,
        "coordination_execution_failure_event_fraction": 0.0,
    }
    ranked_results = [{"candidate": winner_candidate, "metrics": dict(baseline_metrics)}]
    rejected_candidates: list[dict[str, object]] = []
    if mode == "degraded":
        ranked_results[0]["metrics"]["score"] = 84.0
        ranked_results[0]["metrics"]["throughput"] = 2.4
    elif mode == "stable":
        ranked_results[0]["metrics"]["score"] = 98.0
        ranked_results[0]["metrics"]["throughput"] = 2.95
    elif mode == "failed":
        winner_candidate = {"candidate_id": "winner_b", "genotype_id": "winner_b", "family": "cartesian"}
        ranked_results = [
            {
                "candidate": winner_candidate,
                "metrics": {
                    "score": 93.0,
                    "throughput": 3.05,
                    "waiting_time_s": 0.14,
                    "conflict_penalty": 0.15,
                    "trajectory_scene_obstacle_pressure_mean": 0.22,
                    "coordination_execution_failure_event_fraction": 0.0,
                },
            }
        ]
        rejected_candidates = [
            {
                "candidate_id": "winner_a",
                "rejection_reason": "insufficient_source_access",
                "dynamic_infeasible_reason": None,
            }
        ]

    return {
        "benchmark_name": "test-benchmark",
        "run_dir": str(run_root),
        "summary_path": str(summary_path),
        "report_path": str(report_path),
        "effective_target_fruit_per_s": 3.0,
        "global_leaderboard": ranked_results,
        "production_debug_artifacts": {"winner_replay_manifest": str(run_root / "winner_manifest.json")},
        "production_benchmark_summary": {"benchmark_runtime_budget_pass": True},
        "seed_results": [
            {
                "ranked_results": ranked_results,
                "generated_candidates": [baseline_candidate, winner_candidate],
                "rejected_candidates": rejected_candidates,
            }
        ],
    }


if __name__ == "__main__":
    unittest.main()
