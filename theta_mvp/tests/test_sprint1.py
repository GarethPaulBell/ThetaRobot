import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from theta_mvp.api.schemas.evaluation_config import (  # noqa: E402
    ScoringWeights,
    load_evaluation_config,
)
from theta_mvp.api.schemas.problem_definition import (  # noqa: E402
    ConstraintSpec,
    ProblemDefinition,
    load_problem_definition,
)
from theta_mvp.search_engine.constraints import (  # noqa: E402
    build_constraints,
    candidate_passes_hard_constraints,
)


class Sprint1SchemaTests(unittest.TestCase):
    def test_load_problem_definition_example(self) -> None:
        problem = load_problem_definition(REPO_ROOT / "examples" / "problem_definition.yaml")

        self.assertEqual(problem.project_name, "High-Throughput Sortation Cell")
        self.assertEqual(problem.task_model.throughput_target_per_s, 1.0)

    def test_load_evaluation_config_example(self) -> None:
        config = load_evaluation_config(REPO_ROOT / "examples" / "evaluation_config.yaml")

        self.assertEqual(config.simulation.seed, 42)
        self.assertAlmostEqual(config.scoring_weights.footprint_importance, 0.2)

    def test_problem_definition_rejects_unsupported_family(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            ProblemDefinition.model_validate(
                {
                    "schema_version": "1.0",
                    "project_name": "Unsupported Family Check",
                    "task_model": {
                        "throughput_target_pph": 1000,
                        "payload": {
                            "mass_kg_range": [0.1, 1.0],
                            "dimensions_mm_max": [100, 100, 100],
                        },
                        "workspace": {
                            "pick_zone_m": [1.0, 1.0, 1.0],
                            "place_zone_m": [1.0, 1.0, 1.0],
                        },
                    },
                    "constraints": {
                        "max_capex_usd": 100000,
                        "max_footprint_m2": 5.0,
                        "allowed_families": ["scara"],
                    },
                }
            )

        self.assertIn("Unsupported families", str(ctx.exception))

    def test_scoring_weights_must_sum_to_one(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            ScoringWeights(
                throughput_importance=0.5,
                cost_importance=0.3,
                footprint_importance=0.1,
            )

        self.assertIn("sum to 1.0", str(ctx.exception))

    def test_internal_family_translation_uses_theta_core_names(self) -> None:
        constraints = ConstraintSpec(
            max_capex_usd=100000,
            max_footprint_m2=5.0,
            allowed_families=["cartesian", "gantry"],
        )

        self.assertEqual(
            constraints.internal_families,
            ["cartesian_multi_arm", "gantry_multi_head"],
        )

    def test_candidate_rejected_when_capex_exceeds_limit(self) -> None:
        problem = load_problem_definition(REPO_ROOT / "examples" / "problem_definition.yaml")
        constraints = build_constraints(problem, seed=42)

        passes, reason = candidate_passes_hard_constraints(
            {"capex_estimated": 200000, "footprint_m2": 4.0},
            constraints,
        )

        self.assertFalse(passes)
        self.assertEqual(reason, "capex 200000 exceeds max 150000")


if __name__ == "__main__":
    unittest.main()
