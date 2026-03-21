import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class TrajectorySolverTests(unittest.TestCase):
    def test_native_solver_emits_explicit_segments_for_genotype_runtime(self) -> None:
        from benchmark.architecture_types import instantiate_candidate_machine_runtime
        from theta_core.motion_archetypes import representative_task_instance
        from theta_core.trajectory_solver import plan_machine_task_trajectory

        candidate = {
            "candidate_id": "test_candidate",
            "genotype_id": "gantry_dense_heads",
            "family": "gantry_multi_head",
            "runtime_contract": "native_machine_runtime_v1",
            "machine_genotype": yaml.safe_load(
                (REPO_ROOT / "benchmark" / "genotypes" / "gantry_dense_heads.yaml").read_text(encoding="utf-8")
            )["machine"],
        }
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))

        runtime = instantiate_candidate_machine_runtime(candidate)
        task = representative_task_instance(task_model)
        bundle = plan_machine_task_trajectory(runtime, task, task_model)

        self.assertEqual(bundle.planner_mode, "task_native")
        self.assertTrue(bundle.candidates)
        self.assertIn("brake_and_yield", bundle.enabled_archetypes)
        self.assertIsNotNone(bundle.selected)
        assert bundle.selected is not None
        self.assertTrue(bundle.selected.feasible)
        self.assertTrue(bundle.selected.segments)
        self.assertEqual(bundle.selected.planner_mode, "task_native")

    def test_estimator_uses_task_native_planner_for_genotype_candidates(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.reachability import precheck_reachability
        from theta_core.trajectory_estimator import estimate_trajectory

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = ["gantry_dense_heads"]
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidate = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")[0]
        reach = precheck_reachability(candidate, task_model)

        estimate = estimate_trajectory(candidate, task_model, reach)

        self.assertTrue(estimate.feasible_flag)
        self.assertEqual(estimate.planner_mode, "task_native")
        self.assertGreaterEqual(estimate.planned_task_count, 1)
        self.assertGreaterEqual(estimate.trajectory_segment_count, 1)
        self.assertGreaterEqual(estimate.planner_iteration_count, estimate.planned_task_count)
        self.assertIn(
            estimate.selected_archetype,
            {"direct_corridor", "vertical_first", "safe_shell", "arc_detour", "brake_and_yield"},
        )

    def test_native_solver_avoids_direct_corridor_when_scene_obstacle_blocks_path(self) -> None:
        from benchmark.architecture_types import instantiate_candidate_machine_runtime
        from theta_core.runtime_types import TaskInstance
        from theta_core.trajectory_solver import plan_machine_task_trajectory

        candidate = {
            "candidate_id": "test_candidate",
            "genotype_id": "gantry_dense_heads",
            "family": "gantry_multi_head",
            "runtime_contract": "native_machine_runtime_v1",
            "machine_genotype": yaml.safe_load(
                (REPO_ROOT / "benchmark" / "genotypes" / "gantry_dense_heads.yaml").read_text(encoding="utf-8")
            )["machine"],
        }
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        runtime = instantiate_candidate_machine_runtime(candidate)
        task = TaskInstance(
            task_id="scene_obstacle_task",
            pick_point=(0.18, 0.18, 0.14),
            place_point=(1.12, 0.78, 0.14),
            scene_id="scene_obstacle",
            scene_obstacles=(
                {
                    "id": "mid_blocker",
                    "type": "sphere",
                    "center": [0.65, 0.48, 0.14],
                    "radius_m": 0.16,
                },
            ),
            object_mass_kg=0.225,
            object_diameter_m=0.085,
        )

        bundle = plan_machine_task_trajectory(runtime, task, task_model)

        self.assertIsNotNone(bundle.selected)
        assert bundle.selected is not None
        self.assertTrue(bundle.selected.feasible)
        self.assertNotEqual(bundle.selected.archetype, "direct_corridor")
        self.assertGreater(bundle.selected.scene_obstacle_count, 0)
        self.assertEqual(bundle.selected.constraining_geometry_id, "mid_blocker")
        self.assertEqual(bundle.selected.constraining_geometry_type, "sphere")
        self.assertGreaterEqual(bundle.selected.scene_obstacle_pressure, 0.0)
        self.assertIn(bundle.selected.refinement_tier, {"topology_only", "clearance_refined"})

    def test_estimator_reports_multiple_scene_count_for_native_catalog_tasks(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.reachability import precheck_reachability
        from theta_core.trajectory_estimator import estimate_trajectory

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = ["rod_fixedpoint_widearc"]
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidate = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")[0]
        reach = precheck_reachability(candidate, task_model)

        estimate = estimate_trajectory(candidate, task_model, reach)

        self.assertGreaterEqual(estimate.planned_scene_count, 2)
        self.assertGreaterEqual(estimate.scene_obstacle_task_count, 1)
        self.assertGreaterEqual(estimate.scene_generalized_geometry_task_count, 1)
        self.assertGreaterEqual(estimate.scene_detour_task_count, 1)
        self.assertGreaterEqual(estimate.scene_obstacle_pressure_mean, 0.0)
        self.assertGreaterEqual(estimate.refinement_task_count, 0)
        self.assertIn(estimate.refinement_selected_tier, {"topology_only", "clearance_refined"})

    def test_native_solver_reports_constraining_box_geometry(self) -> None:
        from benchmark.architecture_types import instantiate_candidate_machine_runtime
        from theta_core.runtime_types import TaskInstance
        from theta_core.trajectory_solver import plan_machine_task_trajectory

        candidate = {
            "candidate_id": "test_candidate",
            "genotype_id": "gantry_dense_heads",
            "family": "gantry_multi_head",
            "runtime_contract": "native_machine_runtime_v1",
            "machine_genotype": yaml.safe_load(
                (REPO_ROOT / "benchmark" / "genotypes" / "gantry_dense_heads.yaml").read_text(encoding="utf-8")
            )["machine"],
        }
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        runtime = instantiate_candidate_machine_runtime(candidate)
        task = TaskInstance(
            task_id="box_scene_task",
            pick_point=(0.18, 0.18, 0.14),
            place_point=(1.12, 0.78, 0.14),
            scene_id="box_scene",
            scene_obstacles=(
                {
                    "id": "mid_box",
                    "type": "box",
                    "bounds": {
                        "x_center": 0.65,
                        "y_center": 0.48,
                        "z_center": 0.14,
                        "x_size_m": 0.22,
                        "y_size_m": 0.22,
                        "z_size_m": 0.14,
                    },
                },
            ),
            object_mass_kg=0.225,
            object_diameter_m=0.085,
        )

        bundle = plan_machine_task_trajectory(runtime, task, task_model)

        self.assertIsNotNone(bundle.selected)
        assert bundle.selected is not None
        self.assertTrue(bundle.selected.feasible)
        self.assertEqual(bundle.selected.constraining_geometry_id, "mid_box")
        self.assertEqual(bundle.selected.constraining_geometry_type, "box")
        self.assertIn(bundle.selected.refinement_tier, {"topology_only", "clearance_refined"})

    def test_replan_solver_emits_local_optimization_plan(self) -> None:
        from benchmark.architecture_types import instantiate_candidate_machine_runtime
        from theta_core.runtime_types import TaskInstance
        from theta_core.trajectory_solver import plan_machine_task_trajectory, replan_machine_task_trajectory

        candidate = {
            "candidate_id": "test_candidate",
            "genotype_id": "gantry_dense_heads",
            "family": "gantry_multi_head",
            "runtime_contract": "native_machine_runtime_v1",
            "machine_genotype": yaml.safe_load(
                (REPO_ROOT / "benchmark" / "genotypes" / "gantry_dense_heads.yaml").read_text(encoding="utf-8")
            )["machine"],
        }
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        runtime = instantiate_candidate_machine_runtime(candidate)
        task = TaskInstance(
            task_id="optimization_task",
            pick_point=(0.18, 0.18, 0.14),
            place_point=(1.12, 0.78, 0.14),
            scene_id="scene_obstacle",
            scene_obstacles=(
                {
                    "id": "mid_blocker",
                    "type": "sphere",
                    "center": [0.7, 0.46, 0.16],
                    "radius_m": 0.18,
                },
            ),
            object_mass_kg=0.225,
            object_diameter_m=0.085,
        )

        nominal = plan_machine_task_trajectory(runtime, task, task_model).selected
        self.assertIsNotNone(nominal)
        assert nominal is not None
        replanned = replan_machine_task_trajectory(
            runtime,
            task,
            task_model,
            nominal,
            avoid_polylines=(
                ((0.18, 0.22, 0.14), (0.66, 0.48, 0.14), (1.12, 0.82, 0.14)),
            ),
            trigger="occupancy_conflict",
        ).selected

        self.assertIsNotNone(replanned)
        assert replanned is not None
        self.assertTrue(replanned.feasible)
        self.assertEqual(replanned.optimization_tier, "local_optimization")
        self.assertGreater(replanned.optimization_iteration, 0)
        self.assertEqual(replanned.optimization_trigger, "occupancy_conflict")
        self.assertGreater(abs(replanned.clearance_margin - nominal.clearance_margin), 1e-6)


if __name__ == "__main__":
    unittest.main()
