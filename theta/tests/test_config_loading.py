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
        self.assertTrue(cfg["architecture_genotypes"])
        self.assertEqual(cfg["task_model"]["architecture_genotypes"]["benchmark_mode"], "genotype_catalog")
        self.assertEqual(cfg["task_model"]["arrival_process"]["rate_fruit_per_s"], 3.0)
        self.assertEqual(cfg["scoring"]["primary_objective"]["throughput_target_fruit_per_s"], 3.0)
        self.assertIn("native_feasibility", cfg["task_model"])
        self.assertEqual(cfg["task_model"]["native_feasibility"]["min_task_feasible_fraction"], 0.6)
        self.assertIn("production_benchmark", cfg["task_model"])
        self.assertTrue(cfg["task_model"]["production_benchmark"]["export_trajectory_debug"])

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


if __name__ == "__main__":
    unittest.main()
