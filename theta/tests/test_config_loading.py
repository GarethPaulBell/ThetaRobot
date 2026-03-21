import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class ConfigLoadingTests(unittest.TestCase):
    def test_load_and_validate_configs_success(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        cfg = load_and_validate_configs(REPO_ROOT)
        self.assertIn("proof_point", cfg)
        self.assertIn("task_model", cfg)
        self.assertIn("scoring", cfg)
        self.assertIn("architecture_genotypes", cfg)
        self.assertIn("cost_model", cfg)
        self.assertTrue(cfg["architecture_genotypes"])
        self.assertEqual(cfg["task_model"]["architecture_genotypes"]["benchmark_mode"], "genotype_catalog")
        self.assertEqual(cfg["task_model"]["arrival_process"]["rate_fruit_per_s"], 3.0)
        self.assertEqual(cfg["scoring"]["primary_objective"]["throughput_target_fruit_per_s"], 3.0)
        self.assertIn("native_feasibility", cfg["task_model"])
        self.assertEqual(cfg["task_model"]["native_feasibility"]["min_task_feasible_fraction"], 0.6)
        self.assertEqual(cfg["task_model"]["native_motion_planner"]["refinement_offset_scales"], [1.25, 1.55])
        self.assertEqual(cfg["task_model"]["native_motion_planner"]["refinement_lift_step_m"], 0.06)
        self.assertIn("replanning_optimization", cfg["task_model"])
        self.assertTrue(cfg["task_model"]["replanning_optimization"]["enabled"])
        self.assertTrue(cfg["task_model"]["replanning_optimization"]["occupancy_aware_active"])
        self.assertEqual(cfg["task_model"]["replanning_optimization"]["iteration_cap"], 6)
        self.assertIn("execution_uncertainty", cfg["task_model"])
        self.assertTrue(cfg["task_model"]["execution_uncertainty"]["enabled"])
        self.assertEqual(cfg["task_model"]["execution_uncertainty"]["max_recovery_attempts"], 1)
        self.assertIn("production_benchmark", cfg["task_model"])
        self.assertTrue(cfg["task_model"]["production_benchmark"]["export_trajectory_debug"])
        self.assertIn("scene_realism", cfg["task_model"])
        self.assertTrue(cfg["task_model"]["scene_realism"]["enabled"])
        self.assertEqual(cfg["task_model"]["scene_realism"]["scene_variant_count"], 4)
        self.assertEqual(
            cfg["task_model"]["scene_realism"]["benchmark_scene_presets"],
            ["scene_base", "cluttered_lane", "asymmetric_lane", "stress"],
        )
        self.assertEqual(cfg["task_model"]["scene_realism"]["max_tasks_per_scene"], 4)
        self.assertTrue(cfg["task_model"]["scene_realism"]["generalized_geometry_active"])
        self.assertIn("capsule", cfg["task_model"]["scene_realism"]["supported_geometry_types"])
        self.assertEqual(len(cfg["task_model"]["scene_realism"]["source_state_offsets_m"]), 3)
        self.assertEqual(len(cfg["task_model"]["scene_realism"]["destination_state_offsets_m"]), 3)
        self.assertIn("simulation_bridge", cfg["task_model"])
        self.assertEqual(cfg["task_model"]["simulation_bridge"]["mode_label"], "scene_realistic_bridge")
        self.assertFalse(cfg["task_model"]["simulation_bridge"]["full_simulation_ready"])
        self.assertIn("controls_integration_costs", cfg["cost_model"])
        self.assertIn("sensing_instrumentation_costs", cfg["cost_model"])
        self.assertIn("deployment_labor", cfg["cost_model"])
        self.assertIn("deployment_complexity_weights", cfg["cost_model"])

    def test_load_and_validate_configs_inconsistent_throughput_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            scoring_path = tmp_root / "benchmark" / "scoring.yaml"
            scoring = yaml.safe_load(scoring_path.read_text(encoding="utf-8"))
            scoring["primary_objective"]["throughput_target_fruit_per_s"] = 99.0
            scoring_path.write_text(yaml.safe_dump(scoring, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_incomplete_cost_model_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            cost_model_path = tmp_root / "benchmark" / "cost_model.yaml"
            cost_model = yaml.safe_load(cost_model_path.read_text(encoding="utf-8"))
            cost_model.pop("deployment_labor", None)
            cost_model_path.write_text(yaml.safe_dump(cost_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_missing_benchmark_mode_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["architecture_genotypes"].pop("benchmark_mode", None)
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_unbalanced_catalog_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["architecture_genotypes"]["enabled_ids"] = task_model["architecture_genotypes"]["enabled_ids"][:-1]
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_incomplete_native_feasibility_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["native_feasibility"].pop("max_tasks", None)
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_incomplete_production_benchmark_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["production_benchmark"].pop("candidate_runtime_budget_s", None)
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_incomplete_execution_uncertainty_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["execution_uncertainty"].pop("latency_spread_s", None)
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_incomplete_scene_realism_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["scene_realism"].pop("scene_variant_count", None)
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_missing_scene_preset_list_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["scene_realism"].pop("benchmark_scene_presets", None)
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)

    def test_load_and_validate_configs_incomplete_simulation_bridge_fails(self) -> None:
        from evals.benchmark_runner import load_and_validate_configs

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(REPO_ROOT / "benchmark", tmp_root / "benchmark")

            task_model_path = tmp_root / "benchmark" / "task_model.yaml"
            task_model = yaml.safe_load(task_model_path.read_text(encoding="utf-8"))
            task_model["simulation_bridge"].pop("mode_label", None)
            task_model_path.write_text(yaml.safe_dump(task_model, sort_keys=False), encoding="utf-8")

            with self.assertRaises(ValueError):
                load_and_validate_configs(tmp_root)


if __name__ == "__main__":
    unittest.main()
