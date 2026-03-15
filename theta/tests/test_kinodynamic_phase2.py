import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class KinodynamicPhase2Tests(unittest.TestCase):
    def test_collision_weight_changes_selected_archetype(self) -> None:
        from theta_core.trajectory_estimator import estimate_trajectory

        candidate = {
            "family": "rod_link_grabber_array",
            "mover_count": 2,
            "chain_template": ["linear_x", "rotary", "link", "effector"],
            "parameters": {
                "carriage_travel_x_m": 1.4,
                "rod_length_m": 0.72,
                "pivot_spacing_m": 0.58,
                "z_clearance_m": 0.62,
                "stroke_angle_deg": 150.0,
                "grippers_per_rod": 1,
            },
        }
        base_task = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "diameter_mm": [72, 92],
            "mass_g": [150, 240],
            "max_effector_velocity_m_per_s": 3.0,
            "max_effector_acceleration_m_per_s2": 12.0,
            "bruising_sensitive": True,
            "handling_variability": {
                "settle_time_s": [0.02, 0.08],
                "arrival_jitter_fraction": 0.0,
                "service_time_jitter_fraction": 0.0,
                "diameter_velocity_sensitivity": 0.12,
                "mass_acceleration_sensitivity": 0.08,
                "bruising_speed_scale": 0.88,
            },
            "reachable_volume_motion": {
                "enabled_archetypes": ["direct_corridor", "vertical_first", "safe_shell", "arc_detour", "brake_and_yield"],
                "zonal_workspace": {
                    "source_local": {"radius_scale": 0.18},
                    "destination_local": {"radius_scale": 0.16},
                    "shared_corridor": {"radius_m": 0.2},
                    "high_clearance": {"clearance_bias_m": 0.02},
                    "safe_shell": {"margin_m": 0.12},
                    "congested_release_band": {"radius_scale": 0.18},
                },
            },
        }
        low_collision = {
            **base_task,
            "kinodynamic_optimization": {
                "weights": {"control_effort": 1.0, "collision_potential": 0.05, "strain_penalty": 0.01},
                "warp_scales": [1.0],
            },
        }
        high_collision = {
            **base_task,
            "kinodynamic_optimization": {
                "weights": {"control_effort": 1.0, "collision_potential": 25.0, "strain_penalty": 0.01},
                "warp_scales": [1.0],
            },
        }

        low_estimate = estimate_trajectory(candidate, low_collision)
        high_estimate = estimate_trajectory(candidate, high_collision)

        self.assertTrue(low_estimate.feasible_flag)
        self.assertTrue(high_estimate.feasible_flag)
        self.assertNotEqual(low_estimate.selected_archetype, high_estimate.selected_archetype)
        self.assertEqual(low_estimate.selected_archetype, "direct_corridor")
        self.assertIn(high_estimate.selected_archetype, {"vertical_first", "safe_shell", "arc_detour", "brake_and_yield"})

    def test_trajectory_estimator_rejects_traction_infeasible_path(self) -> None:
        from theta_core.trajectory_estimator import estimate_trajectory

        candidate = {
            "family": "cartesian_multi_arm",
            "mover_count": 3,
            "chain_template": ["linear_x", "linear_y", "linear_z", "effector"],
            "parameters": {
                "travel_x_m": 1.4,
                "travel_y_m": 0.9,
                "travel_z_m": 0.45,
                "grippers_per_arm": 2,
                "arm_spacing_m": 0.28,
                "frame_overhang_m": 0.05,
            },
        }
        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "diameter_mm": [70, 76],
            "mass_g": [150, 170],
            "max_effector_velocity_m_per_s": 3.0,
            "max_effector_acceleration_m_per_s2": 12.0,
            "bruising_sensitive": False,
            "reachable_volume_motion": {"enabled_archetypes": ["direct_corridor"]},
            "kinodynamic_optimization": {
                "warp_scales": [1.0],
                "traction_mu": 0.2,
                "normal_force_n": 15.0,
                "speed_cap_scale": 2.0,
            },
        }

        estimate = estimate_trajectory(candidate, task_model)

        self.assertFalse(estimate.feasible_flag)
        self.assertIn("exceeds limit", estimate.dynamic_infeasible_reason)

    def test_search_exposes_kinodynamic_metrics_and_rejection_reason(self) -> None:
        from theta_core.search import evaluate_seed

        proof_point = yaml.safe_load((REPO_ROOT / "benchmark" / "proof_point.yaml").read_text(encoding="utf-8"))
        families = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        scoring = yaml.safe_load((REPO_ROOT / "benchmark" / "scoring.yaml").read_text(encoding="utf-8"))
        cost_model = yaml.safe_load((REPO_ROOT / "benchmark" / "cost_model.yaml").read_text(encoding="utf-8"))
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))

        proof_point["architecture_families"] = ["cartesian_multi_arm"]
        proof_point["search"]["total_candidates"] = 4
        task_model["reachable_volume_motion"]["enabled_archetypes"] = ["direct_corridor"]
        task_model["kinodynamic_optimization"] = {
            "warp_scales": [1.0],
            "traction_mu": 0.2,
            "normal_force_n": 15.0,
            "speed_cap_scale": 2.0,
        }

        result = evaluate_seed(
            proof_point_cfg=proof_point,
            task_model_cfg=task_model,
            families_cfg=families,
            scoring_cfg=scoring,
            cost_model_cfg=cost_model,
            seed=11,
        )

        self.assertTrue(result["rejected_candidates"])
        trajectory_rejections = [
            row for row in result["rejected_candidates"] if row["rejection_reason"] == "trajectory_infeasible"
        ]
        self.assertTrue(trajectory_rejections)
        self.assertTrue(all(row.get("dynamic_infeasible_reason") for row in trajectory_rejections))


if __name__ == "__main__":
    unittest.main()
