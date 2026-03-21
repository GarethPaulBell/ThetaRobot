import sys
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class DeploymentModelTests(unittest.TestCase):
    def test_deployment_profile_exposes_explicit_cost_and_burden_factors(self) -> None:
        from benchmark.architecture_types import instantiate_machine_candidates, load_machine_genotypes
        from theta_core.scoring import estimate_deployment_profile

        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))
        families_cfg = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        cost_model = yaml.safe_load((REPO_ROOT / "benchmark" / "cost_model.yaml").read_text(encoding="utf-8"))
        task_model["architecture_genotypes"]["enabled_ids"] = ["gantry_dense_heads"]
        records = load_machine_genotypes(REPO_ROOT, task_model, families_cfg)
        candidate = instantiate_machine_candidates(records, families_cfg, seed=11, benchmark_version="test")[0]

        profile = estimate_deployment_profile(
            candidate,
            cost_model,
            mover_utilisation=0.62,
            waiting_time_s=0.18,
        )

        self.assertGreater(profile.capex, 0.0)
        self.assertGreater(profile.complexity, 0.0)
        self.assertGreater(profile.controls_capex_cost, 0.0)
        self.assertGreater(profile.sensing_capex_cost, 0.0)
        self.assertGreater(profile.commissioning_capex_cost, 0.0)
        self.assertGreater(profile.maintenance_burden, 0.0)
        self.assertIn(
            profile.dominant_capex_driver,
            {
                "mechanical_capex_cost",
                "controls_capex_cost",
                "sensing_capex_cost",
                "commissioning_capex_cost",
            },
        )
        self.assertIn(
            profile.dominant_complexity_driver,
            {
                "controls_architecture_burden",
                "sensing_instrumentation_burden",
                "commissioning_burden",
                "maintenance_burden",
                "integration_burden",
            },
        )

    def test_search_exposes_deployment_realism_metrics(self) -> None:
        from theta_core.search import evaluate_seed

        proof_point = yaml.safe_load((REPO_ROOT / "benchmark" / "proof_point.yaml").read_text(encoding="utf-8"))
        families = yaml.safe_load((REPO_ROOT / "benchmark" / "families.yaml").read_text(encoding="utf-8"))
        scoring = yaml.safe_load((REPO_ROOT / "benchmark" / "scoring.yaml").read_text(encoding="utf-8"))
        cost_model = yaml.safe_load((REPO_ROOT / "benchmark" / "cost_model.yaml").read_text(encoding="utf-8"))
        task_model = yaml.safe_load((REPO_ROOT / "benchmark" / "task_model.yaml").read_text(encoding="utf-8"))

        proof_point["search"]["random_seeds"] = [11]
        proof_point["search"]["total_candidates"] = 6
        task_model["architecture_genotypes"]["enabled_ids"] = ["gantry_dense_heads", "rod_fixedpoint_widearc"]
        result = evaluate_seed(
            proof_point_cfg=proof_point,
            task_model_cfg=task_model,
            families_cfg=families,
            scoring_cfg=scoring,
            cost_model_cfg=cost_model,
            seed=11,
        )

        self.assertTrue(result["ranked_results"])
        metrics = result["ranked_results"][0]["metrics"]
        self.assertIn("deployment_controls_capex_cost", metrics)
        self.assertIn("deployment_commissioning_capex_cost", metrics)
        self.assertIn("deployment_maintenance_burden", metrics)
        self.assertIn("deployment_dominant_capex_driver", metrics)
        self.assertIn("deployment_dominant_complexity_driver", metrics)


if __name__ == "__main__":
    unittest.main()
