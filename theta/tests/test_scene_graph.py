import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class SceneGraphTests(unittest.TestCase):
    def test_scene_variants_are_deterministic_and_include_named_presets(self) -> None:
        from benchmark.architecture_types import instantiate_candidate_machine_runtime
        from theta_core.scene_graph import sample_scene_variants

        candidate = {
            "candidate_id": "test_candidate",
            "genotype_id": "rod_fixedpoint_widearc",
            "family": "rod_link_grabber_array",
            "runtime_contract": "native_machine_runtime_v1",
            "machine_genotype": yaml.safe_load(
                (REPO_ROOT / "benchmark" / "genotypes" / "rod_fixedpoint_widearc.yaml").read_text(encoding="utf-8")
            )["machine"],
        }
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        runtime = instantiate_candidate_machine_runtime(candidate)

        variants_a = sample_scene_variants(task_model, runtime.workspace)
        variants_b = sample_scene_variants(task_model, runtime.workspace)

        self.assertEqual(variants_a, variants_b)
        self.assertEqual(len(variants_a), 4)
        self.assertEqual(variants_a[0].scene_id, "scene_base")
        self.assertEqual(variants_a[0].preset_name, "scene_base")
        self.assertEqual(variants_a[0].state_label, "steady")
        self.assertFalse(variants_a[0].obstacles)
        self.assertIn("cluttered_lane", {variant.preset_name for variant in variants_a})
        self.assertIn("asymmetric_lane", {variant.preset_name for variant in variants_a})
        self.assertIn("stress", {variant.preset_name for variant in variants_a})
        self.assertGreaterEqual(len(variants_a[1].obstacles), 1)
        self.assertTrue(
            any(
                obstacle.get("type") in {"capsule", "polygon_prism", "compound"}
                for variant in variants_a[1:]
                for obstacle in variant.obstacles
            )
        )
        self.assertTrue(any(variant.state_label != "steady" for variant in variants_a[1:]))
        self.assertTrue(any(variant.source_offset_m != (0.0, 0.0, 0.0) for variant in variants_a[1:]))
        self.assertTrue(any(variant.destination_offset_m != (0.0, 0.0, 0.0) for variant in variants_a[1:]))

    def test_polyline_scene_clearance_details_detects_box_obstacle(self) -> None:
        from theta_core.scene_graph import SceneObstacle, SimulationConstraintSet, polyline_scene_clearance_details

        constraints = SimulationConstraintSet(
            scene_id="box_scene",
            workspace_bounds_min=(0.0, 0.0, 0.0),
            workspace_bounds_max=(2.0, 2.0, 2.0),
            clearance_margin_m=0.02,
            corridor_margin_m=0.02,
            carried_object_radius_m=0.04,
            obstacles=(
                SceneObstacle(
                    obstacle_id="mid_box",
                    obstacle_type="box",
                    center=(1.0, 1.0, 0.5),
                    radius_m=0.34641,
                    half_extents_m=(0.15, 0.2, 0.1),
                ),
            ),
        )

        result = polyline_scene_clearance_details(
            ((0.4, 1.0, 0.5), (1.6, 1.0, 0.5)),
            constraints,
        )

        self.assertLess(result.margin_m, 0.0)
        self.assertEqual(result.blocking_obstacle_id, "mid_box")
        self.assertEqual(result.blocking_obstacle_type, "box")

    def test_polyline_scene_clearance_details_detects_capsule_obstacle(self) -> None:
        from theta_core.scene_graph import SceneObstacle, SimulationConstraintSet, polyline_scene_clearance_details

        constraints = SimulationConstraintSet(
            scene_id="capsule_scene",
            workspace_bounds_min=(0.0, 0.0, 0.0),
            workspace_bounds_max=(2.0, 2.0, 2.0),
            clearance_margin_m=0.02,
            corridor_margin_m=0.02,
            carried_object_radius_m=0.04,
            obstacles=(
                SceneObstacle(
                    obstacle_id="mid_capsule",
                    obstacle_type="capsule",
                    center=(1.0, 1.0, 0.5),
                    radius_m=0.08,
                    start_point=(0.75, 0.85, 0.5),
                    end_point=(1.25, 1.15, 0.5),
                ),
            ),
            generalized_geometry_active=True,
            generalized_object_count=1,
        )

        result = polyline_scene_clearance_details(((0.4, 1.0, 0.5), (1.6, 1.0, 0.5)), constraints)

        self.assertLess(result.margin_m, 0.0)
        self.assertEqual(result.blocking_obstacle_id, "mid_capsule")
        self.assertEqual(result.blocking_obstacle_type, "capsule")

    def test_polyline_scene_clearance_details_detects_polygon_prism_obstacle(self) -> None:
        from theta_core.scene_graph import SceneObstacle, SimulationConstraintSet, polyline_scene_clearance_details

        constraints = SimulationConstraintSet(
            scene_id="prism_scene",
            workspace_bounds_min=(0.0, 0.0, 0.0),
            workspace_bounds_max=(2.0, 2.0, 2.0),
            clearance_margin_m=0.02,
            corridor_margin_m=0.02,
            carried_object_radius_m=0.04,
            obstacles=(
                SceneObstacle(
                    obstacle_id="mid_prism",
                    obstacle_type="polygon_prism",
                    center=(1.0, 1.0, 0.5),
                    radius_m=0.2,
                    polygon_vertices_xy=((0.85, 0.9), (1.15, 0.9), (1.2, 1.1), (0.9, 1.15)),
                    z_min_m=0.35,
                    z_max_m=0.65,
                ),
            ),
            generalized_geometry_active=True,
            generalized_object_count=1,
        )

        result = polyline_scene_clearance_details(((0.4, 1.0, 0.5), (1.6, 1.0, 0.5)), constraints)

        self.assertLess(result.margin_m, 0.0)
        self.assertEqual(result.blocking_obstacle_id, "mid_prism")
        self.assertEqual(result.blocking_obstacle_type, "polygon_prism")

    def test_build_constraints_preserves_serialized_generalized_and_box_geometry(self) -> None:
        from benchmark.architecture_types import instantiate_candidate_machine_runtime
        from theta_core.runtime_types import TaskInstance
        from theta_core.scene_graph import build_simulation_constraints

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
            task_id="geometry_scene_task",
            pick_point=(0.18, 0.18, 0.14),
            place_point=(1.12, 0.78, 0.14),
            scene_id="geometry_scene",
            scene_obstacles=(
                {
                    "id": "serialized_sphere",
                    "type": "sphere",
                    "center": [0.65, 0.48, 0.14],
                    "radius_m": 0.16,
                },
                {
                    "id": "serialized_box",
                    "type": "box",
                    "center": [0.82, 0.36, 0.18],
                    "half_extents_m": [0.12, 0.08, 0.06],
                },
                {
                    "id": "serialized_capsule",
                    "type": "capsule",
                    "start_pt": [0.55, 0.32, 0.18],
                    "end_pt": [0.92, 0.48, 0.18],
                    "radius_m": 0.04,
                },
            ),
            object_mass_kg=0.225,
            object_diameter_m=0.085,
        )

        constraints = build_simulation_constraints(runtime, task, task_model)

        self.assertEqual(len(constraints.obstacles), 3)
        sphere = next(obstacle for obstacle in constraints.obstacles if obstacle.obstacle_id == "serialized_sphere")
        box = next(obstacle for obstacle in constraints.obstacles if obstacle.obstacle_id == "serialized_box")
        capsule = next(obstacle for obstacle in constraints.obstacles if obstacle.obstacle_id == "serialized_capsule")
        self.assertEqual(sphere.center, (0.65, 0.48, 0.14))
        self.assertAlmostEqual(sphere.radius_m, 0.16)
        self.assertEqual(box.center, (0.82, 0.36, 0.18))
        self.assertEqual(box.half_extents_m, (0.12, 0.08, 0.06))
        self.assertEqual(capsule.start_point, (0.55, 0.32, 0.18))
        self.assertTrue(constraints.generalized_geometry_active)
        self.assertEqual(constraints.generalized_object_count, 1)


if __name__ == "__main__":
    unittest.main()
