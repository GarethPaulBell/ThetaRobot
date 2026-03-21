import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class CoordinationPhase3Tests(unittest.TestCase):
    def test_stiffness_proxy_ranks_rod_more_flexible_than_gantry(self) -> None:
        from theta_core.coordination_sim import _compute_manifold_stiffness

        rod = _compute_manifold_stiffness(
            packaging_risk=0.1,
            clearance_margin=0.2,
            traction_ratio=0.25,
            family="rod_link_grabber_array",
        )
        gantry = _compute_manifold_stiffness(
            packaging_risk=0.1,
            clearance_margin=0.2,
            traction_ratio=0.25,
            family="gantry_multi_head",
        )

        self.assertLess(rod, gantry)

    def test_conflict_negotiation_uses_shape_warp_before_braking(self) -> None:
        from theta_core.coordination_sim import _negotiate_reservation_conflict

        plan = {
            "pick_start": 0.0,
            "pick_end": 0.2,
            "transfer_start": 0.2,
            "transfer_end": 0.8,
            "place_start": 0.8,
            "place_end": 1.0,
            "release_time": 1.0,
            "pick_point": (0.2, 0.2, 0.1),
            "place_point": (0.8, 0.2, 0.1),
            "transfer_mid": (0.5, 0.2, 0.1),
            "transfer_polyline": ((0.2, 0.2, 0.1), (0.5, 0.2, 0.1), (0.8, 0.2, 0.1)),
            "shared_volume_exposure": 1.0,
            "local_zone_exposure": 0.2,
            "blocked_release_risk": 0.25,
            "packaging_violation_risk": 0.1,
            "clearance_margin": 0.0,
            "zone_exposure_map": {"shared_corridor": 0.5},
            "buffer_radius_m": 0.16,
            "manifold_stiffness": 0.8,
            "traction_ratio": 0.6,
            "warp_compression": 0.0,
        }
        other = {
            **plan,
            "pick_point": (0.2, 0.21, 0.1),
            "place_point": (0.8, 0.21, 0.1),
            "transfer_mid": (0.5, 0.21, 0.1),
            "transfer_polyline": ((0.2, 0.21, 0.1), (0.5, 0.21, 0.1), (0.8, 0.21, 0.1)),
            "manifold_stiffness": 1.4,
        }
        conflict = {
            "other_plan": other,
            "buffer_gap": 0.32,
            "path_distance": 0.01,
            "delay_to_release": 0.3,
            "shared_zone_delay": 0.0,
            "corridor_delay": 0.3,
            "pick_zone_delay": 0.0,
            "place_zone_delay": 0.0,
            "blocked_release": False,
            "severity": 0.61,
        }

        updated, negotiation = _negotiate_reservation_conflict(
            plan=plan,
            other_plan=other,
            conflict=conflict,
            task_model={"diameter_mm": [70, 90]},
        )

        self.assertGreaterEqual(int(negotiation["warp_events"]), 1)
        self.assertTrue(updated["shape_warped"])
        self.assertLess(updated["buffer_radius_m"], plan["buffer_radius_m"])

    def test_coordination_sim_reports_phase3_metrics(self) -> None:
        from theta_core.coordination_sim import run_coordination_sim

        candidate = {
            "family": "gantry_multi_head",
            "mover_count": 1,
            "parameters": {
                "gantry_span_x_m": 1.4,
                "gantry_span_y_m": 0.9,
                "z_lift_m": 0.5,
                "head_count": 6,
                "head_spacing_m": 0.06,
                "beam_overhang_m": 0.05,
            },
        }
        task_model = {
            "evaluation_horizon_s": 30.0,
            "arrival_process": {"rate_fruit_per_s": 8.0},
            "throughput_target_fruit_per_s": 8.0,
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "diameter_mm": [70, 100],
            "mass_g": [150, 300],
            "max_effector_velocity_m_per_s": 3.0,
            "max_effector_acceleration_m_per_s2": 12.0,
            "bruising_sensitive": True,
        }

        result = run_coordination_sim(candidate, task_model, trajectory_time_s=1.0, seed=23)

        self.assertGreater(result.motion_manifold_stiffness_mean, 0.0)
        self.assertGreaterEqual(result.coordination_warp_events_count, 0)
        self.assertGreaterEqual(result.shared_zone_conflicts + result.corridor_conflicts, 0)

    def test_search_exposes_phase3_coordination_metrics(self) -> None:
        from theta_core.search import evaluate_seed

        proof_point = yaml.safe_load((REPO_ROOT / "benchmark" / "proof_point.yaml").read_text(encoding="utf-8"))
        families = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        scoring = yaml.safe_load((REPO_ROOT / "benchmark" / "scoring.yaml").read_text(encoding="utf-8"))
        cost_model = yaml.safe_load((REPO_ROOT / "benchmark" / "cost_model.yaml").read_text(encoding="utf-8"))
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))

        proof_point["search"]["total_candidates"] = 6
        result = evaluate_seed(
            proof_point_cfg=proof_point,
            task_model_cfg=task_model,
            families_cfg=families,
            scoring_cfg=scoring,
            cost_model_cfg=cost_model,
            seed=11,
        )

        self.assertTrue(result["ranked_results"])
        metrics = result["ranked_results"][0]["metrics"]
        self.assertIn("motion_manifold_stiffness_mean", metrics)
        self.assertIn("coordination_warp_events_count", metrics)

    def test_native_coordination_mode_is_used_for_genotype_candidates(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.reachability import precheck_reachability
        from theta_core.trajectory_estimator import estimate_trajectory
        from theta_core.coordination_sim import run_coordination_sim

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = ["gantry_dense_heads"]
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidate = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")[0]
        reach = precheck_reachability(candidate, task_model)
        traj = estimate_trajectory(candidate, task_model, reach)

        result = run_coordination_sim(candidate, task_model, traj, seed=17)

        self.assertEqual(traj.planner_mode, "task_native")
        self.assertEqual(result.evaluation_mode, "native_mode")
        self.assertGreaterEqual(result.completed_tasks, 0)
        self.assertGreaterEqual(result.evaluated_task_count, 1)
        self.assertGreaterEqual(result.scene_conditioned_conflicts, 0)
        self.assertGreaterEqual(result.scene_detour_reservations, 0)
        self.assertGreaterEqual(result.occupancy_query_count, 0)
        self.assertGreaterEqual(result.conflict_resolution_count, 0)
        self.assertIsInstance(result.occupancy_conflict_trace, tuple)
        self.assertGreaterEqual(result.execution_perturbed_task_fraction, 0.0)
        self.assertGreaterEqual(result.execution_latency_mean_s, 0.0)
        self.assertIsInstance(result.execution_trace, tuple)
        self.assertGreaterEqual(result.replanning_optimization_event_fraction, 0.0)

    def test_native_coordination_reports_execution_recovery_metrics(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.reachability import precheck_reachability
        from theta_core.trajectory_estimator import estimate_trajectory
        from theta_core.coordination_sim import run_coordination_sim

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = ["cartesian_tall_clearance"]
        task_model["execution_uncertainty"]["state_estimation_error_m"] = [0.03, 0.03, 0.015]
        task_model["execution_uncertainty"]["grasp_execution_error_m"] = [0.03, 0.03, 0.015]
        task_model["execution_uncertainty"]["recovery_state_error_trigger_m"] = 0.01
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidate = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")[0]
        reach = precheck_reachability(candidate, task_model)
        traj = estimate_trajectory(candidate, task_model, reach)

        result = run_coordination_sim(candidate, task_model, traj, seed=17)

        self.assertEqual(result.evaluation_mode, "native_mode")
        self.assertGreater(result.execution_perturbed_task_fraction, 0.0)
        self.assertGreaterEqual(result.execution_recovery_event_fraction, 0.0)
        self.assertGreaterEqual(result.execution_replan_event_fraction, 0.0)
        self.assertGreaterEqual(result.execution_state_error_mean_m, 0.0)
        self.assertTrue(result.execution_trace)
        self.assertIn("nominal_plan", result.execution_trace[0])
        self.assertIn("executed_plan", result.execution_trace[0])
        self.assertIn("execution", result.execution_trace[0])
        self.assertGreaterEqual(result.replanning_optimization_event_fraction, 0.0)
        self.assertIn("optimization_tier", result.execution_trace[0]["executed_plan"])


if __name__ == "__main__":
    unittest.main()
