import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class ArchitectureGrammarTests(unittest.TestCase):
    def test_parse_family_specs_loads_reach_model(self) -> None:
        from theta_core.architecture_language import parse_family_specs

        families = yaml.safe_load(
            (REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8")
        )
        specs = parse_family_specs(
            families,
            [
                "cartesian_multi_arm",
                "rod_link_grabber_array",
                "gantry_multi_head",
            ],
        )

        self.assertEqual(specs["cartesian_multi_arm"].reach_model["x"]["mode"], "direct_parameter")
        self.assertEqual(specs["rod_link_grabber_array"].reach_model["x"]["mode"], "parameter_sum")
        self.assertEqual(specs["gantry_multi_head"].reach_model["z"]["parameter"], "z_lift_m")
        self.assertEqual(specs["cartesian_multi_arm"].footprint_model["x"]["mode"], "parameter_sum")
        self.assertEqual(specs["rod_link_grabber_array"].complexity_model["joint_units"]["scale"], 1.2)

    def test_parse_family_specs_rejects_undefined_reach_parameter(self) -> None:
        from theta_core.architecture_language import parse_family_specs

        bad_families = {
            "families": {
                "cartesian_multi_arm": {
                    "mover_count": [2, 4],
                    "chain_templates": [["linear_x", "effector"]],
                    "parameters": {"travel_x_m": [1.0, 2.0]},
                    "reach_model": {
                        "x": {"mode": "direct_parameter", "parameter": "missing_param"},
                        "y": {"mode": "scaled_parameter", "parameter": "travel_x_m", "scale": 1.0},
                        "z": {"mode": "scaled_parameter", "parameter": "travel_x_m", "scale": 1.0},
                    },
                }
            }
        }

        with self.assertRaises(ValueError):
            parse_family_specs(bad_families, ["cartesian_multi_arm"])

    def test_reachability_uses_family_reach_model(self) -> None:
        from theta_core.reachability import precheck_reachability

        candidate = {
            "family": "rod_link_grabber_array",
            "parameters": {
                "carriage_travel_x_m": 1.0,
                "rod_length_m": 0.5,
                "pivot_spacing_m": 0.4,
                "z_clearance_m": 0.35,
            },
            "reach_model": {
                "x": {"mode": "parameter_sum", "parameters": ["carriage_travel_x_m", "rod_length_m"]},
                "y": {"mode": "scaled_parameter", "parameter": "pivot_spacing_m", "scale": 2.0},
                "z": {"mode": "direct_parameter", "parameter": "z_clearance_m"},
            },
        }
        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "footprint_limit_m": [1.8, 1.2],
            "height_limit_m": 1.8,
        }

        result = precheck_reachability(candidate, task_model)
        self.assertTrue(result.feasible)
        self.assertAlmostEqual(result.reach_x_m, 1.5)
        self.assertAlmostEqual(result.reach_y_m, 0.8)
        self.assertAlmostEqual(result.reach_z_m, 0.35)

    def test_reachability_rejects_family_packaging_conflicts(self) -> None:
        from theta_core.reachability import precheck_reachability

        candidate = {
            "family": "gantry_multi_head",
            "mover_count": 1,
            "parameters": {
                "gantry_span_x_m": 1.2,
                "gantry_span_y_m": 0.8,
                "z_lift_m": 0.4,
                "head_count": 8,
                "head_spacing_m": 0.28,
                "beam_overhang_m": 0.0,
            },
            "reach_model": {
                "x": {"mode": "direct_parameter", "parameter": "gantry_span_x_m"},
                "y": {"mode": "direct_parameter", "parameter": "gantry_span_y_m"},
                "z": {"mode": "direct_parameter", "parameter": "z_lift_m"},
            },
            "footprint_model": {
                "x": {"mode": "parameter_sum", "parameters": ["gantry_span_x_m", "beam_overhang_m"]},
                "y": {"mode": "direct_parameter", "parameter": "gantry_span_y_m"},
            },
        }
        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "footprint_limit_m": [2.5, 1.2],
            "height_limit_m": 1.8,
        }

        result = precheck_reachability(candidate, task_model)
        self.assertFalse(result.feasible)
        self.assertEqual(result.reason, "gantry_head_packing_conflict")
        self.assertEqual(result.evaluation_stage, "fast_reject")

    def test_reachability_runs_second_stage_for_borderline_candidates(self) -> None:
        from theta_core.reachability import precheck_reachability

        candidate = {
            "family": "cartesian_multi_arm",
            "mover_count": 2,
            "parameters": {
                "travel_x_m": 1.22,
                "travel_y_m": 0.83,
                "travel_z_m": 0.35,
                "grippers_per_arm": 1,
                "arm_spacing_m": 0.16,
                "frame_overhang_m": 0.0,
            },
            "reach_model": {
                "x": {"mode": "direct_parameter", "parameter": "travel_x_m"},
                "y": {"mode": "direct_parameter", "parameter": "travel_y_m"},
                "z": {"mode": "direct_parameter", "parameter": "travel_z_m"},
            },
            "footprint_model": {
                "x": {"mode": "direct_parameter", "parameter": "travel_x_m"},
                "y": {"mode": "parameter_sum", "parameters": ["travel_y_m", "arm_spacing_m"]},
            },
        }
        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "footprint_limit_m": [1.8, 1.2],
            "height_limit_m": 1.8,
        }

        result = precheck_reachability(candidate, task_model)
        self.assertTrue(result.feasible)
        self.assertEqual(result.evaluation_stage, "second_stage_pass")
        self.assertIsNotNone(result.envelope_score)

    def test_scoring_uses_grammar_defined_footprint_and_complexity_models(self) -> None:
        from theta_core.scoring import estimate_complexity, estimate_footprint_m2

        candidate = {
            "mover_count": 2,
            "chain_template": ["linear_x", "linear_y", "effector"],
            "parameters": {
                "travel_x_m": 1.2,
                "travel_y_m": 0.8,
                "arm_spacing_m": 0.3,
                "frame_overhang_m": 0.1,
                "grippers_per_arm": 3,
            },
            "footprint_model": {
                "x": {"mode": "parameter_sum", "parameters": ["travel_x_m", "frame_overhang_m"]},
                "y": {"mode": "parameter_sum", "parameters": ["travel_y_m", "arm_spacing_m"]},
            },
            "complexity_model": {
                "mover_units": {"mode": "mover_count_scaled", "scale": 1.0},
                "joint_units": {"mode": "chain_length_scaled", "scale": 0.5},
                "end_effector_units": {"mode": "direct_parameter", "parameter": "grippers_per_arm"},
                "coordination_scale": {"mode": "constant", "value": 1.25},
            },
        }
        cost_model_cfg = {
            "complexity_weights": {
                "mover": 1.0,
                "joint": 0.8,
                "end_effector": 0.6,
                "coordination_link": 0.5,
            }
        }

        self.assertAlmostEqual(estimate_footprint_m2(candidate), 1.586)
        complexity = estimate_complexity(
            candidate=candidate,
            mover_utilisation=0.5,
            waiting_time_s=0.2,
            cost_model_cfg=cost_model_cfg,
        )
        self.assertAlmostEqual(complexity, 5.4375)

    def test_capex_counts_total_end_effectors_and_family_overheads(self) -> None:
        from theta_core.scoring import estimate_capex

        candidate = {
            "family": "cartesian_multi_arm",
            "mover_count": 3,
            "chain_template": ["linear_x", "linear_y", "linear_z", "effector"],
            "parameters": {
                "travel_x_m": 1.2,
                "travel_y_m": 0.8,
                "travel_z_m": 0.5,
                "arm_spacing_m": 0.25,
                "frame_overhang_m": 0.1,
                "grippers_per_arm": 3,
            },
            "footprint_model": {
                "x": {"mode": "parameter_sum", "parameters": ["travel_x_m", "frame_overhang_m"]},
                "y": {"mode": "parameter_sum", "parameters": ["travel_y_m", "arm_spacing_m"]},
            },
        }
        cost_model_cfg = {
            "component_costs": {
                "linear_axis": 1800,
                "rotary_joint": 1200,
                "gripper": 350,
                "controller_channel": 250,
            },
            "structure_costs": {
                "frame_base": 800,
                "frame_per_m2": 550,
                "gantry_beam_per_m": 700,
                "cartesian_arm_mount": 450,
                "rod_support_per_mover": 500,
            },
            "integration_costs": {
                "controller_base": 1200,
                "per_mover": 350,
                "per_effector": 120,
                "safety_base": 900,
            },
            "maintenance_penalties": {
                "cartesian_multi_arm": 1.12,
                "rod_link_grabber_array": 1.08,
                "gantry_multi_head": 1.15,
            },
            "footprint_penalty": {"enabled": True, "per_m2": 150.0},
        }

        capex = estimate_capex(candidate, cost_model_cfg)
        self.assertGreater(capex, 20000.0)
        self.assertGreater(capex, 9 * 350)

    def test_capex_includes_hidden_cost_groups(self) -> None:
        from theta_core.scoring import estimate_capex

        candidate = {
            "family": "gantry_multi_head",
            "mover_count": 2,
            "chain_template": ["linear_x", "linear_y", "linear_z", "effector"],
            "parameters": {
                "gantry_span_x_m": 1.5,
                "gantry_span_y_m": 0.95,
                "z_lift_m": 0.55,
                "head_count": 4,
                "head_spacing_m": 0.18,
                "beam_overhang_m": 0.1,
            },
            "footprint_model": {
                "x": {"mode": "parameter_sum", "parameters": ["gantry_span_x_m", "beam_overhang_m"]},
                "y": {"mode": "direct_parameter", "parameter": "gantry_span_y_m"},
            },
        }
        base_cost_model = {
            "component_costs": {
                "linear_axis": 1800,
                "rotary_joint": 1200,
                "gripper": 350,
                "controller_channel": 250,
            },
            "structure_costs": {
                "frame_base": 800,
                "frame_per_m2": 550,
                "gantry_beam_per_m": 700,
            },
            "integration_costs": {
                "controller_base": 1200,
                "per_mover": 350,
                "per_effector": 120,
                "safety_base": 900,
            },
            "maintenance_penalties": {"gantry_multi_head": 1.15},
        }
        enriched_cost_model = {
            **base_cost_model,
            "control_cabinet_costs": {"base": 1800, "per_motion_axis": 180, "per_effector_bank": 90},
            "installation_costs": {
                "base": 1000,
                "per_m2": 120,
                "per_mover": 180,
                "gantry_alignment_per_m": 110,
            },
            "utility_routing_costs": {"base": 300, "per_mover": 90, "per_effector": 35},
            "service_access_penalties": {"gantry_multi_head": 1.1},
        }

        base_capex = estimate_capex(candidate, base_cost_model)
        enriched_capex = estimate_capex(candidate, enriched_cost_model)

        self.assertGreater(enriched_capex, base_capex)

    def test_trajectory_estimator_responds_to_family_parameters(self) -> None:
        from theta_core.trajectory_estimator import estimate_trajectory

        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "max_effector_velocity_m_per_s": 3.0,
            "max_effector_acceleration_m_per_s2": 12.0,
            "bruising_sensitive": True,
        }
        slower = {
            "family": "rod_link_grabber_array",
            "mover_count": 3,
            "chain_template": ["rotary", "link", "effector"],
            "parameters": {
                "carriage_travel_x_m": 0.95,
                "rod_length_m": 0.5,
                "pivot_spacing_m": 0.36,
                "z_clearance_m": 0.35,
                "stroke_angle_deg": 60,
                "grippers_per_rod": 2,
            },
        }
        faster = {
            "family": "rod_link_grabber_array",
            "mover_count": 3,
            "chain_template": ["linear_x", "rotary", "link", "effector"],
            "parameters": {
                "carriage_travel_x_m": 1.55,
                "rod_length_m": 0.7,
                "pivot_spacing_m": 0.7,
                "z_clearance_m": 0.55,
                "stroke_angle_deg": 165,
                "grippers_per_rod": 2,
            },
        }

        slow_estimate = estimate_trajectory(slower, task_model)
        fast_estimate = estimate_trajectory(faster, task_model)

        self.assertTrue(slow_estimate.feasible_flag)
        self.assertTrue(fast_estimate.feasible_flag)
        self.assertGreater(slow_estimate.trajectory_time_s, fast_estimate.trajectory_time_s)
        self.assertNotEqual(slow_estimate.energy_proxy, fast_estimate.energy_proxy)

    def test_trajectory_estimator_responds_to_handling_variability(self) -> None:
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
        light_task = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "diameter_mm": [70, 76],
            "mass_g": [150, 170],
            "max_effector_velocity_m_per_s": 3.0,
            "max_effector_acceleration_m_per_s2": 12.0,
            "bruising_sensitive": False,
            "handling_variability": {
                "settle_time_s": [0.0, 0.02],
                "arrival_jitter_fraction": 0.0,
                "service_time_jitter_fraction": 0.0,
                "diameter_velocity_sensitivity": 0.02,
                "mass_acceleration_sensitivity": 0.02,
                "bruising_speed_scale": 1.0,
            },
        }
        heavy_task = {
            **light_task,
            "diameter_mm": [90, 110],
            "mass_g": [260, 340],
            "bruising_sensitive": True,
            "handling_variability": {
                "settle_time_s": [0.16, 0.24],
                "arrival_jitter_fraction": 0.08,
                "service_time_jitter_fraction": 0.1,
                "diameter_velocity_sensitivity": 0.22,
                "mass_acceleration_sensitivity": 0.16,
                "bruising_speed_scale": 0.82,
            },
        }

        light_estimate = estimate_trajectory(candidate, light_task)
        heavy_estimate = estimate_trajectory(candidate, heavy_task)

        self.assertGreater(heavy_estimate.trajectory_time_s, light_estimate.trajectory_time_s)
        self.assertGreater(heavy_estimate.energy_proxy, light_estimate.energy_proxy)

    def test_trajectory_estimator_uses_reachability_envelope_calibration(self) -> None:
        from theta_core.trajectory_estimator import estimate_trajectory

        candidate = {
            "family": "gantry_multi_head",
            "mover_count": 1,
            "chain_template": ["linear_x", "linear_y", "linear_z", "effector"],
            "parameters": {
                "gantry_span_x_m": 1.4,
                "gantry_span_y_m": 0.9,
                "z_lift_m": 0.45,
                "head_count": 4,
                "head_spacing_m": 0.18,
                "beam_overhang_m": 0.08,
            },
        }
        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "max_effector_velocity_m_per_s": 3.0,
            "max_effector_acceleration_m_per_s2": 12.0,
            "bruising_sensitive": False,
        }
        tight_envelope = {
            "reach_x_m": 1.25,
            "reach_y_m": 0.82,
            "reach_z_m": 0.35,
            "footprint_x_m": 1.7,
            "footprint_y_m": 1.1,
            "envelope_score": 0.98,
        }
        open_envelope = {
            "reach_x_m": 1.6,
            "reach_y_m": 1.0,
            "reach_z_m": 0.5,
            "footprint_x_m": 1.55,
            "footprint_y_m": 0.95,
            "envelope_score": 1.28,
        }

        tight_estimate = estimate_trajectory(candidate, task_model, tight_envelope)
        open_estimate = estimate_trajectory(candidate, task_model, open_envelope)

        self.assertGreater(tight_estimate.trajectory_time_s, open_estimate.trajectory_time_s)
        self.assertGreater(tight_estimate.calibration_factor, open_estimate.calibration_factor)
        self.assertGreater(tight_estimate.envelope_penalty_m, open_estimate.envelope_penalty_m)
        self.assertGreater(tight_estimate.lateral_path_m, 0.0)
        self.assertGreater(tight_estimate.vertical_path_m, 0.0)

    def test_trajectory_estimator_exposes_reachable_volume_archetypes(self) -> None:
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
        task_model = {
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

        estimate = estimate_trajectory(candidate, task_model)

        self.assertTrue(estimate.feasible_flag)
        self.assertEqual(estimate.candidate_archetype_count, 5)
        self.assertGreaterEqual(estimate.admissible_archetype_count, 1)
        self.assertIn(estimate.selected_archetype, {"direct_corridor", "vertical_first", "safe_shell", "arc_detour", "brake_and_yield"})

    def test_coordination_sim_tracks_motion_archetype_usage(self) -> None:
        from theta_core.coordination_sim import run_coordination_sim
        from theta_core.trajectory_estimator import estimate_trajectory

        candidate = {
            "family": "rod_link_grabber_array",
            "mover_count": 2,
            "chain_template": ["linear_x", "rotary", "link", "effector"],
            "parameters": {
                "carriage_travel_x_m": 1.35,
                "rod_length_m": 0.7,
                "pivot_spacing_m": 0.62,
                "z_clearance_m": 0.64,
                "stroke_angle_deg": 155.0,
                "grippers_per_rod": 1,
            },
        }
        task_model = {
            "evaluation_horizon_s": 30.0,
            "arrival_process": {"rate_fruit_per_s": 3.0},
            "throughput_target_fruit_per_s": 3.0,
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
                "service_time_jitter_fraction": 0.02,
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

        traj = estimate_trajectory(candidate, task_model)
        result = run_coordination_sim(candidate, task_model, traj, seed=17)

        self.assertGreater(sum(result.motion_archetype_selection_counts.values()), 0)
        self.assertIn(result.motion_selected_archetype, result.motion_archetype_selection_counts)
        self.assertGreaterEqual(result.motion_non_direct_selection_rate, 0.0)

    def test_coordination_sim_uses_spacing_to_change_conflicts(self) -> None:
        from theta_core.coordination_sim import run_coordination_sim

        task_model = {
            "evaluation_horizon_s": 30.0,
            "arrival_process": {"rate_fruit_per_s": 8.0},
            "throughput_target_fruit_per_s": 8.0,
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
        }
        tight = {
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
        wide = {
            "family": "gantry_multi_head",
            "mover_count": 1,
            "parameters": {
                "gantry_span_x_m": 1.4,
                "gantry_span_y_m": 0.9,
                "z_lift_m": 0.5,
                "head_count": 6,
                "head_spacing_m": 0.24,
                "beam_overhang_m": 0.05,
            },
        }

        tight_result = run_coordination_sim(tight, task_model, trajectory_time_s=1.0, seed=23)
        wide_result = run_coordination_sim(wide, task_model, trajectory_time_s=1.0, seed=23)

        self.assertGreaterEqual(tight_result.conflict_penalty, wide_result.conflict_penalty)
        self.assertLessEqual(tight_result.throughput, wide_result.throughput)
        self.assertGreaterEqual(tight_result.blocking_delay_s, wide_result.blocking_delay_s)
        self.assertGreaterEqual(tight_result.interference_events, wide_result.interference_events)
        self.assertGreaterEqual(tight_result.pick_zone_conflicts + tight_result.place_zone_conflicts, wide_result.pick_zone_conflicts + wide_result.place_zone_conflicts)
        self.assertGreaterEqual(tight_result.corridor_conflicts, wide_result.corridor_conflicts)

    def test_coordination_sim_responds_to_handling_variability(self) -> None:
        from theta_core.coordination_sim import run_coordination_sim

        candidate = {
            "family": "gantry_multi_head",
            "mover_count": 1,
            "parameters": {
                "gantry_span_x_m": 1.3,
                "gantry_span_y_m": 0.8,
                "z_lift_m": 0.45,
                "head_count": 1,
                "head_spacing_m": 0.12,
                "beam_overhang_m": 0.05,
            },
        }
        calm_task = {
            "evaluation_horizon_s": 30.0,
            "arrival_process": {"rate_fruit_per_s": 2.8},
            "throughput_target_fruit_per_s": 2.8,
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "diameter_mm": [72, 76],
            "mass_g": [150, 170],
            "bruising_sensitive": False,
            "handling_variability": {
                "settle_time_s": [0.0, 0.02],
                "arrival_jitter_fraction": 0.0,
                "service_time_jitter_fraction": 0.0,
                "diameter_velocity_sensitivity": 0.02,
                "mass_acceleration_sensitivity": 0.02,
                "bruising_speed_scale": 1.0,
            },
        }
        variable_task = {
            **calm_task,
            "diameter_mm": [85, 110],
            "mass_g": [220, 340],
            "bruising_sensitive": True,
            "handling_variability": {
                "settle_time_s": [0.18, 0.3],
                "arrival_jitter_fraction": 0.18,
                "service_time_jitter_fraction": 0.18,
                "diameter_velocity_sensitivity": 0.24,
                "mass_acceleration_sensitivity": 0.18,
                "bruising_speed_scale": 0.8,
            },
        }

        calm_result = run_coordination_sim(candidate, calm_task, trajectory_time_s=0.32, seed=11)
        variable_result = run_coordination_sim(candidate, variable_task, trajectory_time_s=0.32, seed=11)

        self.assertGreater(variable_result.waiting_time_s, calm_result.waiting_time_s)
        self.assertLess(variable_result.throughput, calm_result.throughput)
        self.assertGreaterEqual(variable_result.queue_delay_s, calm_result.queue_delay_s)
        self.assertGreaterEqual(variable_result.blocking_event_fraction, calm_result.blocking_event_fraction)
        self.assertGreaterEqual(variable_result.pick_zone_conflicts, calm_result.pick_zone_conflicts)

    def test_coordination_sim_models_source_sink_and_retry_realism(self) -> None:
        from theta_core.coordination_sim import run_coordination_sim

        candidate = {
            "family": "gantry_multi_head",
            "mover_count": 1,
            "parameters": {
                "gantry_span_x_m": 1.3,
                "gantry_span_y_m": 0.8,
                "z_lift_m": 0.45,
                "head_count": 2,
                "head_spacing_m": 0.08,
                "beam_overhang_m": 0.05,
            },
        }
        calm_task = {
            "evaluation_horizon_s": 30.0,
            "arrival_process": {"rate_fruit_per_s": 2.4},
            "throughput_target_fruit_per_s": 2.4,
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "diameter_mm": [72, 76],
            "mass_g": [150, 170],
            "bruising_sensitive": False,
            "handling_variability": {
                "settle_time_s": [0.0, 0.02],
                "arrival_jitter_fraction": 0.0,
                "service_time_jitter_fraction": 0.0,
                "diameter_velocity_sensitivity": 0.02,
                "mass_acceleration_sensitivity": 0.02,
                "bruising_speed_scale": 1.0,
            },
        }
        stressed_task = {
            **calm_task,
            "source_flow": {
                "burst_probability": 0.35,
                "burst_length_tasks": [2, 2],
                "burst_interval_scale": [0.4, 0.4],
                "recovery_interval_scale": [1.6, 1.6],
            },
            "place_congestion": {
                "enabled": True,
                "lane_count": 1,
                "local_delay_s": [0.2, 0.2],
                "occupancy_window_s": 0.5,
                "same_lane_penalty_s": [0.2, 0.2],
                "cross_lane_spill_probability": 0.0,
            },
            "failure_handling": {
                "grasp_failure_probability": 0.28,
                "diameter_failure_sensitivity": 0.0,
                "mass_failure_sensitivity": 0.0,
                "retry_service_fraction": 0.6,
                "max_retries": 1,
                "skip_after_failure_probability": 0.8,
                "regrasp_settle_time_s": [0.05, 0.05],
            },
        }

        calm_result = run_coordination_sim(candidate, calm_task, trajectory_time_s=0.34, seed=19)
        stressed_result = run_coordination_sim(candidate, stressed_task, trajectory_time_s=0.34, seed=19)

        self.assertGreater(stressed_result.burst_arrival_fraction, calm_result.burst_arrival_fraction)
        self.assertGreater(stressed_result.place_congestion_delay_s, calm_result.place_congestion_delay_s)
        self.assertGreater(stressed_result.retry_event_fraction, calm_result.retry_event_fraction)
        self.assertGreater(stressed_result.skipped_task_fraction, calm_result.skipped_task_fraction)
        self.assertLess(stressed_result.throughput, calm_result.throughput)
        self.assertGreaterEqual(stressed_result.blocked_release_events, calm_result.blocked_release_events)

    def test_reachability_second_stage_exposes_geometry_diagnostics(self) -> None:
        from theta_core.reachability import precheck_reachability

        candidate = {
            "family": "rod_link_grabber_array",
            "mover_count": 3,
            "parameters": {
                "carriage_travel_x_m": 1.05,
                "rod_length_m": 0.62,
                "pivot_spacing_m": 0.42,
                "z_clearance_m": 0.38,
                "stroke_angle_deg": 78.0,
                "grippers_per_rod": 2,
            },
            "reach_model": {
                "x": {"mode": "parameter_sum", "parameters": ["carriage_travel_x_m", "rod_length_m"]},
                "y": {"mode": "scaled_parameter", "parameter": "pivot_spacing_m", "scale": 2.0},
                "z": {"mode": "direct_parameter", "parameter": "z_clearance_m"},
            },
            "footprint_model": {
                "x": {"mode": "parameter_sum", "parameters": ["carriage_travel_x_m", "rod_length_m"]},
                "y": {"mode": "scaled_parameter", "parameter": "pivot_spacing_m", "scale": 2.0},
            },
        }
        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "footprint_limit_m": [1.8, 1.2],
            "height_limit_m": 1.8,
        }

        result = precheck_reachability(candidate, task_model)

        self.assertIn(result.evaluation_stage, {"second_stage_pass", "second_stage_reject", "fast_reject"})
        if result.evaluation_stage.startswith("second_stage"):
            self.assertIsNotNone(result.source_access_ratio)
            self.assertIsNotNone(result.destination_access_ratio)
            self.assertIsNotNone(result.corridor_overlap_ratio)
            self.assertIsNotNone(result.packaging_loss_ratio)

    def test_candidate_generation_stratifies_active_parameter_ranges(self) -> None:
        from theta_core.architecture_generator import generate_family_balanced_candidates
        from theta_core.architecture_language import FamilySpec

        family_specs = {
            "cartesian_multi_arm": FamilySpec(
                name="cartesian_multi_arm",
                mover_count=(2, 4),
                chain_templates=[["linear_x", "effector"], ["linear_x", "linear_y", "effector"]],
                parameters={
                    "travel_x_m": (1.0, 1.6),
                    "grippers_per_arm": (1, 3),
                },
                reach_model={
                    "x": {"mode": "direct_parameter", "parameter": "travel_x_m"},
                    "y": {"mode": "constant", "value": 0.8},
                    "z": {"mode": "constant", "value": 0.4},
                },
                footprint_model={
                    "x": {"mode": "direct_parameter", "parameter": "travel_x_m"},
                    "y": {"mode": "constant", "value": 0.8},
                },
                complexity_model={
                    "mover_units": {"mode": "mover_count_scaled", "scale": 1.0},
                    "joint_units": {"mode": "chain_length_scaled", "scale": 1.0},
                    "end_effector_units": {"mode": "direct_parameter", "parameter": "grippers_per_arm"},
                    "coordination_scale": {"mode": "constant", "value": 1.0},
                },
            )
        }

        candidates = generate_family_balanced_candidates(
            family_specs=family_specs,
            total_candidates=6,
            seed=7,
            benchmark_version="test",
        )

        travel_values = sorted(c["parameters"]["travel_x_m"] for c in candidates)
        gripper_values = {c["parameters"]["grippers_per_arm"] for c in candidates}
        mover_values = {c["mover_count"] for c in candidates}
        chain_templates = {tuple(c["chain_template"]) for c in candidates}

        self.assertLess(travel_values[0], 1.15)
        self.assertGreater(travel_values[-1], 1.5)
        self.assertEqual(gripper_values, {1, 2, 3})
        self.assertEqual(mover_values, {2, 3, 4})
        self.assertEqual(len(chain_templates), 2)

    def test_build_baseline_candidate_applies_nominal_parameter_overrides(self) -> None:
        from theta_core.architecture_generator import build_baseline_candidate
        from theta_core.architecture_language import FamilySpec

        family_specs = {
            "cartesian_multi_arm": FamilySpec(
                name="cartesian_multi_arm",
                mover_count=(2, 5),
                chain_templates=[["linear_x", "linear_y", "linear_z", "effector"]],
                parameters={
                    "travel_x_m": (1.0, 1.8),
                    "travel_y_m": (0.7, 1.2),
                    "travel_z_m": (0.3, 0.6),
                    "grippers_per_arm": (1, 3),
                    "arm_spacing_m": (0.15, 0.6),
                    "frame_overhang_m": (0.0, 0.25),
                },
                reach_model={
                    "x": {"mode": "direct_parameter", "parameter": "travel_x_m"},
                    "y": {"mode": "direct_parameter", "parameter": "travel_y_m"},
                    "z": {"mode": "direct_parameter", "parameter": "travel_z_m"},
                },
                footprint_model={
                    "x": {"mode": "parameter_sum", "parameters": ["travel_x_m", "frame_overhang_m"]},
                    "y": {"mode": "direct_parameter", "parameter": "travel_y_m"},
                },
                complexity_model={
                    "mover_units": {"mode": "mover_count_scaled", "scale": 1.0},
                    "joint_units": {"mode": "chain_length_scaled", "scale": 1.0},
                    "end_effector_units": {"mode": "direct_parameter", "parameter": "grippers_per_arm"},
                    "coordination_scale": {"mode": "constant", "value": 1.0},
                },
            )
        }

        baseline = build_baseline_candidate(
            baseline_cfg={
                "family": "cartesian_multi_arm",
                "nominal_configuration": {
                    "num_arms": 4,
                    "parameters": {
                        "travel_x_m": 1.25,
                        "travel_y_m": 0.82,
                        "grippers_per_arm": 1,
                    },
                },
            },
            family_specs=family_specs,
            seed=11,
            benchmark_version="test",
        )

        self.assertEqual(baseline["mover_count"], 4)
        self.assertEqual(baseline["parameters"]["travel_x_m"], 1.25)
        self.assertEqual(baseline["parameters"]["travel_y_m"], 0.82)
        self.assertEqual(baseline["parameters"]["grippers_per_arm"], 1)

    def test_cartesian_reachability_uses_shared_rail_packaging(self) -> None:
        from theta_core.reachability import precheck_reachability

        candidate = {
            "family": "cartesian_multi_arm",
            "mover_count": 4,
            "parameters": {
                "travel_x_m": 1.25,
                "travel_y_m": 0.82,
                "travel_z_m": 0.38,
                "grippers_per_arm": 1,
                "arm_spacing_m": 0.16,
                "frame_overhang_m": 0.04,
            },
            "reach_model": {
                "x": {"mode": "direct_parameter", "parameter": "travel_x_m"},
                "y": {"mode": "direct_parameter", "parameter": "travel_y_m"},
                "z": {"mode": "direct_parameter", "parameter": "travel_z_m"},
            },
            "footprint_model": {
                "x": {"mode": "parameter_sum", "parameters": ["travel_x_m", "frame_overhang_m"]},
                "y": {"mode": "direct_parameter", "parameter": "travel_y_m"},
            },
        }
        task_model = {
            "pick_region_m": [1.2, 0.8, 0.3],
            "place_region_m": [0.4, 0.8, 0.2],
            "footprint_limit_m": [1.8, 1.2],
            "height_limit_m": 1.8,
        }

        result = precheck_reachability(candidate, task_model)

        self.assertTrue(result.feasible)
        self.assertLess(result.footprint_y_m, 1.2)

    def test_ranking_tradeoff_score_penalizes_complexity_conflicts_and_wait(self) -> None:
        from theta_core.scoring import score_candidate

        scoring_cfg = {
            "scoring_mode": "ranking_tradeoff",
            "primary_objective": {
                "throughput_target_fruit_per_s": 8.0,
                "throughput_weight": 40000.0,
                "throughput_deficit_weight": 60000.0,
                "capex_weight": 1.0,
                "complexity_weight": 1200.0,
                "conflict_weight": 9000.0,
                "waiting_time_weight": 1500.0,
                "utilisation_target": 0.82,
                "utilisation_balance_weight": 1200.0,
            },
            "utility_score": {"enabled": False},
        }

        cleaner = score_candidate(
            throughput=7.9,
            throughput_target=8.0,
            capex=9000.0,
            complexity=8.0,
            conflicts=0.05,
            waiting_time_s=0.1,
            mover_utilisation=0.82,
            scoring_cfg=scoring_cfg,
        )
        noisier = score_candidate(
            throughput=7.9,
            throughput_target=8.0,
            capex=9000.0,
            complexity=10.0,
            conflicts=0.25,
            waiting_time_s=0.7,
            mover_utilisation=0.58,
            scoring_cfg=scoring_cfg,
        )

        self.assertGreater(cleaner.score, noisier.score)

    def test_throughput_regime_metrics_capture_attainment_and_shortfall(self) -> None:
        from theta_core.scoring import throughput_regime_metrics

        metrics = throughput_regime_metrics(throughput=6.0, throughput_target=8.0)

        self.assertEqual(metrics["throughput_attainment_fraction"], 0.75)
        self.assertEqual(metrics["throughput_shortfall_fraction"], 0.25)
        self.assertFalse(metrics["meets_throughput_target"])


if __name__ == "__main__":
    unittest.main()
