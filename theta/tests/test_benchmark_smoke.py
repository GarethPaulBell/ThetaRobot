import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


class BenchmarkSmokeTests(unittest.TestCase):
    def test_benchmark_runner_emits_authoritative_outputs(self) -> None:
        proc = subprocess.run(
            [sys.executable, "evals/benchmark_runner.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("run_id", proc.stdout)

        latest = REPO_ROOT / "results" / "reports" / "latest_run.json"
        self.assertTrue(latest.exists(), "latest_run.json was not created")
        payload = json.loads(latest.read_text(encoding="utf-8"))
        summary = Path(payload["summary_path"])
        self.assertTrue(summary.exists(), "summary.json path from latest_run.json does not exist")
        summary_payload = json.loads(summary.read_text(encoding="utf-8"))
        self.assertEqual(summary_payload["benchmark_mode"], "genotype_catalog")
        self.assertEqual(summary_payload["effective_arrival_rate_fruit_per_s"], 3.0)
        self.assertEqual(summary_payload["effective_target_fruit_per_s"], 3.0)
        self.assertIn("baseline_nominal", summary_payload)
        self.assertIn("sensitivity_summary", summary_payload)
        self.assertIn("feasibility_summary", summary_payload)
        self.assertIn("catalog_coverage_summary", summary_payload)
        self.assertIn("regime_summary", summary_payload)
        self.assertIn("flow_realism_summary", summary_payload)
        self.assertIn("contested_regime_summary", summary_payload)
        self.assertIn("coordination_summary", summary_payload)
        self.assertIn("motion_archetype_summary", summary_payload)
        self.assertIn("evaluation_mode_summary", summary_payload)
        self.assertIn("scene_coverage_summary", summary_payload)
        self.assertIn("execution_uncertainty_summary", summary_payload)
        self.assertIn("simulation_bridge_summary", summary_payload)
        self.assertIn("architecture_summary", summary_payload)
        self.assertIn("deployment_realism_summary", summary_payload)
        self.assertIn("production_benchmark_summary", summary_payload)
        self.assertIn("production_debug_artifacts", summary_payload)
        self.assertIn("verdict_summary", summary_payload)
        self.assertIn("task_native_feasible_count_per_family", summary_payload["catalog_coverage_summary"])
        self.assertIn("second_stage_pass_count_per_family", summary_payload["feasibility_summary"])
        self.assertIn("second_stage_reject_count_per_family", summary_payload["feasibility_summary"])
        self.assertIn("source_access_ratio_mean_per_family", summary_payload["feasibility_summary"])
        self.assertIn("destination_access_ratio_mean_per_family", summary_payload["feasibility_summary"])
        self.assertIn("winner_pick_zone_conflicts", summary_payload["coordination_summary"])
        self.assertIn("winner_place_zone_conflicts", summary_payload["coordination_summary"])
        self.assertIn("winner_shared_zone_occupied_fraction", summary_payload["coordination_summary"])
        self.assertIn("winner_scene_conditioned_conflicts", summary_payload["coordination_summary"])
        self.assertIn("winner_scene_detour_reservations", summary_payload["coordination_summary"])
        self.assertIn("winner_selected_archetype", summary_payload["motion_archetype_summary"])
        self.assertIn("winner_evaluation_mode", summary_payload["evaluation_mode_summary"])
        self.assertIn("winner_scene_count", summary_payload["scene_coverage_summary"])
        self.assertEqual(summary_payload["scene_coverage_summary"]["configured_scene_variant_count"], 4)
        self.assertEqual(
            summary_payload["scene_coverage_summary"]["configured_scene_presets"],
            ["scene_base", "cluttered_lane", "asymmetric_lane", "stress"],
        )
        self.assertEqual(summary_payload["scene_coverage_summary"]["max_tasks_per_scene"], 4)
        self.assertTrue(summary_payload["scene_coverage_summary"]["generalized_geometry_configured"])
        self.assertGreaterEqual(summary_payload["scene_coverage_summary"]["winner_scene_count"], 2)
        self.assertGreaterEqual(
            summary_payload["scene_coverage_summary"]["winner_coordination_scene_count"],
            2,
        )
        self.assertGreaterEqual(
            summary_payload["scene_coverage_summary"]["winner_generalized_scene_task_fraction"],
            0.25,
        )
        self.assertIn("winner_scene_detour_task_fraction", summary_payload["scene_coverage_summary"])
        self.assertIn("winner_scene_obstacle_pressure_mean", summary_payload["scene_coverage_summary"])
        self.assertIn("winner_refinement_task_fraction", summary_payload["scene_coverage_summary"])
        self.assertIn("winner_refinement_selected_tier", summary_payload["scene_coverage_summary"])
        self.assertTrue(summary_payload["execution_uncertainty_summary"]["execution_uncertainty_enabled"])
        self.assertIn(
            "winner_execution_perturbed_task_fraction",
            summary_payload["execution_uncertainty_summary"],
        )
        self.assertIn(
            "winner_execution_recovery_event_fraction",
            summary_payload["execution_uncertainty_summary"],
        )
        self.assertIn(
            "winner_execution_failure_event_fraction",
            summary_payload["execution_uncertainty_summary"],
        )
        self.assertIn(
            "winner_replanning_optimization_event_fraction",
            summary_payload["execution_uncertainty_summary"],
        )
        self.assertEqual(summary_payload["simulation_bridge_summary"]["mode_label"], "scene_realistic_bridge")
        self.assertTrue(summary_payload["simulation_bridge_summary"]["obstacle_aware_planning_active"])
        self.assertTrue(summary_payload["simulation_bridge_summary"]["execution_uncertainty_active"])
        self.assertTrue(summary_payload["simulation_bridge_summary"]["generalized_scene_geometry_active"])
        self.assertTrue(summary_payload["simulation_bridge_summary"]["replanning_optimization_active"])
        self.assertNotIn(
            "no arbitrary scene-mesh collision geometry",
            summary_payload["simulation_bridge_summary"]["not_full_simulation_reasons"],
        )
        self.assertNotIn(
            "no globally optimal replanning-grade trajectory optimization",
            summary_payload["simulation_bridge_summary"]["not_full_simulation_reasons"],
        )
        self.assertTrue(summary_payload["simulation_bridge_summary"]["full_simulation_ready"])
        self.assertIn("winner_architecture_pareto_score", summary_payload["architecture_summary"])
        self.assertIn("winner_dominant_capex_driver", summary_payload["deployment_realism_summary"])
        self.assertIn("winner_dominant_complexity_driver", summary_payload["deployment_realism_summary"])
        self.assertIn("winner_controls_capex_cost", summary_payload["deployment_realism_summary"])
        self.assertIn("winner_maintenance_burden", summary_payload["deployment_realism_summary"])
        self.assertIn("benchmark_runtime_budget_pass", summary_payload["production_benchmark_summary"])
        self.assertIn("simplified_surrogate_term_fraction", summary_payload["production_benchmark_summary"])
        self.assertIn("omitted_realism_terms", summary_payload["production_benchmark_summary"])
        self.assertTrue(summary_payload["catalog_coverage_summary"]["catalog_balance_pass"])
        self.assertTrue(summary_payload["catalog_coverage_summary"]["feasible_representation_pass"])
        for family, count in summary_payload["catalog_coverage_summary"]["unique_feasible_genotype_count_per_family"].items():
            self.assertGreaterEqual(count, 2, family)
        self.assertTrue(summary_payload["baseline_nominal"]["feasible"])
        self.assertIn("trajectory_planner_mode", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_evaluation_mode", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("evaluation_mode", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_planner_iteration_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_planned_scene_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_scene_obstacle_task_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_scene_generalized_geometry_task_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_scene_detour_task_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_scene_obstacle_pressure_mean", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_refinement_task_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_refinement_iteration_mean", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("trajectory_refinement_selected_tier", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_evaluated_scene_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_scene_conditioned_conflicts", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_scene_detour_reservations", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_execution_perturbed_task_fraction", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_execution_recovery_event_fraction", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_execution_replan_event_fraction", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_execution_failure_event_fraction", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_replanning_optimization_event_fraction", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_replanning_optimization_selected_tier", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("deployment_controls_capex_cost", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("deployment_commissioning_capex_cost", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("deployment_maintenance_burden", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("deployment_dominant_complexity_driver", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("coordination_occupancy_query_count", summary_payload["global_leaderboard"][0]["metrics"])
        self.assertIn("candidate_runtime_s", summary_payload["global_leaderboard"][0]["metrics"])

        run_root = summary.parent
        self.assertTrue((run_root / "global_leaderboard.csv").exists())
        self.assertTrue((run_root / "top_per_family.csv").exists())
        self.assertTrue((run_root / "report.md").exists())
        self.assertTrue((run_root / "sensitivity_summary.json").exists())
        self.assertTrue((run_root / "debug" / "winner_replay_manifest.json").exists())
        self.assertTrue((run_root / "debug" / "winner_trajectory_replay.json").exists())
        self.assertTrue((run_root / "debug" / "winner_execution_replay.json").exists())
        self.assertTrue((run_root / "debug" / "refinement_case_replay.json").exists())
        self.assertTrue((run_root / "debug" / "optimization_replan_replay.json").exists())
        self.assertTrue((run_root / "debug" / "winner_occupancy_conflict_trace.json").exists())
        self.assertTrue((run_root / "debug" / "failure_case_replay.json").exists())
        self.assertTrue((run_root / "debug" / "execution_failure_replay.json").exists())


if __name__ == "__main__":
    unittest.main()
