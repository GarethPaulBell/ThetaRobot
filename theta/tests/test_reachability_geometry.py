import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class ReachabilityGeometryTests(unittest.TestCase):
    def test_task_native_rod_candidates_pass_feasibility(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.reachability import precheck_reachability

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = [
            "baseline_rod_link_array",
            "rod_fixedpoint_widearc",
            "rod_rail_assist_dual",
        ]
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidates = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")

        results = {
            candidate["genotype_id"]: precheck_reachability(candidate, task_model) for candidate in candidates
        }
        self.assertTrue(results["baseline_rod_link_array"].feasible)
        self.assertTrue(results["rod_fixedpoint_widearc"].feasible)
        self.assertEqual(results["baseline_rod_link_array"].model_kind, "task_native")
        self.assertEqual(results["rod_fixedpoint_widearc"].model_kind, "task_native")
        self.assertGreaterEqual(results["baseline_rod_link_array"].source_access_ratio or 0.0, 0.75)
        self.assertGreaterEqual(results["rod_fixedpoint_widearc"].destination_access_ratio or 0.0, 0.75)
        self.assertEqual(results["baseline_rod_link_array"].evaluation_stage, "task_native_pass")

    def test_task_native_gantry_candidate_passes_feasibility(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.reachability import precheck_reachability

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = [
            "gantry_dense_heads",
        ]
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidate = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")[0]

        result = precheck_reachability(candidate, task_model)
        self.assertTrue(result.feasible)
        self.assertEqual(result.model_kind, "task_native")
        self.assertEqual(result.evaluation_stage, "task_native_pass")

    def test_baseline_gantry_multi_head_is_not_rejected_on_legacy_footprint_gate(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.reachability import precheck_reachability

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = ["baseline_gantry_multi_head"]
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidate = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")[0]

        result = precheck_reachability(candidate, task_model)

        self.assertNotEqual(result.reason, "footprint_exceeds_limit")
        self.assertEqual(result.model_kind, "task_native")

    def test_proxy_backed_candidate_still_uses_legacy_fallback(self) -> None:
        from theta_core.reachability import precheck_reachability

        candidate = {
            "family": "cartesian_multi_arm",
            "mover_count": 2,
            "parameters": {
                "travel_x_m": 1.3,
                "travel_y_m": 0.9,
                "travel_z_m": 0.5,
                "grippers_per_arm": 1,
                "arm_spacing_m": 0.2,
                "frame_overhang_m": 0.04,
            },
            "reach_model": {
                "x": {"mode": "direct_parameter", "parameter": "travel_x_m"},
                "y": {"mode": "direct_parameter", "parameter": "travel_y_m"},
                "z": {"mode": "direct_parameter", "parameter": "travel_z_m"},
            },
            "footprint_model": {
                "x": {"mode": "constant", "value": 1.2},
                "y": {"mode": "constant", "value": 0.9},
            },
            "chain_template": ["rail", "arm", "effector"],
        }
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))

        result = precheck_reachability(candidate, task_model)
        self.assertEqual(result.model_kind, "proxy_backed")


if __name__ == "__main__":
    unittest.main()
