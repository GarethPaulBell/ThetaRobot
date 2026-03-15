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


if __name__ == "__main__":
    unittest.main()
