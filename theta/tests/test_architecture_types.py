import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class ArchitectureTypesTests(unittest.TestCase):
    def test_task_model_genotype_catalog_loads_and_instantiates_candidates(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes

        task_model = {
            "mass_g": [150, 300],
            "footprint_limit_m": [1.8, 1.2],
            "height_limit_m": 1.8,
            "architecture_genotypes": {
                "benchmark_mode": "genotype_catalog",
                "directory": "benchmark/genotypes",
                "min_enabled_per_family": 1,
                "min_feasible_unique_per_family": 1,
                "enabled_ids": [
                    "cartesian_baseline_nominal",
                    "rod_dual_longstroke",
                    "gantry_dense_heads",
                ],
                "outer_loop_objective": {
                    "throughput_weight": 1.0,
                    "collision_risk_weight": 0.9,
                    "complexity_weight": 0.16,
                    "footprint_weight": 0.12,
                    "robustness_weight": 0.25,
                },
            },
        }
        families_cfg = {
            "families": {
                "cartesian_multi_arm": {},
                "rod_link_grabber_array": {},
                "gantry_multi_head": {},
            }
        }

        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        self.assertEqual([record["genotype_id"] for record in records], task_model["architecture_genotypes"]["enabled_ids"])
        self.assertTrue(any(record["source"] == "baseline_nominal" for record in records))

        full_families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        candidates = instantiate_machine_candidates(records, full_families_cfg, seed=11, benchmark_version="test")
        self.assertEqual(len(candidates), 3)
        self.assertEqual(candidates[0]["source"], "baseline_nominal")
        self.assertIn("architecture_diagnostics", candidates[0])
        self.assertIn("architecture_objective_weights", candidates[0])
        self.assertIn("machine_geometry", candidates[0])
        self.assertGreater(candidates[0]["architecture_diagnostics"]["architecture_complexity_score"], 0.0)

    def test_richer_geometry_file_normalizes_into_gantry_candidate(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes

        task_model = {
            "mass_g": [150, 300],
            "footprint_limit_m": [12.0, 4.0],
            "height_limit_m": 3.0,
            "architecture_genotypes": {
                "benchmark_mode": "genotype_catalog",
                "directory": "benchmark/genotypes",
                "min_enabled_per_family": 1,
                "min_feasible_unique_per_family": 1,
                "enabled_ids": ["baseline_gantry_multi_head"],
                "outer_loop_objective": {
                    "throughput_weight": 1.0,
                    "collision_risk_weight": 0.9,
                    "complexity_weight": 0.16,
                    "footprint_weight": 0.12,
                    "robustness_weight": 0.25,
                },
            },
        }
        full_families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))

        records = load_machine_genotypes(REPO_ROOT, task_model, full_families_cfg)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["family"], "gantry_multi_head")

        candidates = instantiate_machine_candidates(records, full_families_cfg, seed=11, benchmark_version="test")
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["mover_count"], 1)
        self.assertEqual(candidate["parameters"]["gantry_span_x_m"], 10.0)
        self.assertEqual(candidate["parameters"]["z_lift_m"], 1.5)
        self.assertEqual(candidate["parameters"]["head_count"], 2)
        self.assertEqual(candidate["source"], "search")
        self.assertEqual(candidate["machine_geometry"]["workspace_bounds"]["x_max"], 10.0)

    def test_richer_geometry_file_normalizes_into_fixed_point_rod_candidate(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes

        task_model = {
            "mass_g": [150, 300],
            "footprint_limit_m": [12.0, 4.0],
            "height_limit_m": 3.0,
            "architecture_genotypes": {
                "benchmark_mode": "genotype_catalog",
                "directory": "benchmark/genotypes",
                "min_enabled_per_family": 1,
                "min_feasible_unique_per_family": 1,
                "enabled_ids": ["baseline_rod_link_array"],
                "outer_loop_objective": {
                    "throughput_weight": 1.0,
                    "collision_risk_weight": 0.9,
                    "complexity_weight": 0.16,
                    "footprint_weight": 0.12,
                    "robustness_weight": 0.25,
                },
            },
        }
        full_families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))

        records = load_machine_genotypes(REPO_ROOT, task_model, full_families_cfg)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["family"], "rod_link_grabber_array")

        candidates = instantiate_machine_candidates(records, full_families_cfg, seed=11, benchmark_version="test")
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate["mover_count"], 2)
        self.assertEqual(candidate["parameters"]["carriage_travel_x_m"], 5.0)
        self.assertEqual(candidate["parameters"]["rod_length_m"], 4.0)
        self.assertEqual(candidate["parameters"]["pivot_spacing_m"], 2.0)
        self.assertEqual(candidate["parameters"]["stroke_angle_deg"], 180.0)
        self.assertEqual(candidate["machine_geometry"]["source_regions"][0]["radius_m"], 0.3)

    def test_candidates_instantiate_native_machine_runtime(self) -> None:
        from benchmark.architecture_types import (
            instantiate_candidate_machine_runtime,
            instantiate_machine_candidates,
            load_machine_genotypes,
        )
        from theta_core.runtime_types import MachineRuntime

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = [
            "cartesian_baseline_nominal",
            "gantry_dense_heads",
            "rod_rail_assist_dual",
        ]
        full_families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))

        records = load_machine_genotypes(REPO_ROOT, task_model, full_families_cfg)
        candidates = instantiate_machine_candidates(records, full_families_cfg, seed=11, benchmark_version="test")

        runtimes = [instantiate_candidate_machine_runtime(candidate) for candidate in candidates]
        self.assertTrue(all(isinstance(runtime, MachineRuntime) for runtime in runtimes))
        self.assertEqual([runtime.family for runtime in runtimes], [candidate["family"] for candidate in candidates])
        self.assertTrue(all(runtime.actuators for runtime in runtimes))
        self.assertEqual(runtimes[0].workspace.discretization.occupancy_mode, "benchmark")

    def test_motion_geometry_accepts_runtime_actuator(self) -> None:
        from benchmark.architecture_types import instantiate_candidate_machine_runtime
        from theta_core.motion_archetypes import build_motion_actuator_geometry

        candidate = {
            "candidate_id": "test_candidate",
            "genotype_id": "gantry_dense_heads",
            "family": "gantry_multi_head",
            "runtime_contract": "native_machine_runtime_v1",
            "machine_genotype": yaml.safe_load(
                (REPO_ROOT / "benchmark" / "genotypes" / "gantry_dense_heads.yaml").read_text(encoding="utf-8")
            )["machine"],
        }

        runtime = instantiate_candidate_machine_runtime(candidate)
        motion_geometry = build_motion_actuator_geometry(runtime.primary_actuator())
        bbox_min, bbox_max = motion_geometry.swept_volume().bounding_box()

        self.assertLess(bbox_min[0], bbox_max[0])
        self.assertGreater(motion_geometry.morphology.mass_kg, 0.0)


if __name__ == "__main__":
    unittest.main()
