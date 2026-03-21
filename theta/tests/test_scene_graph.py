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


if __name__ == "__main__":
    unittest.main()
