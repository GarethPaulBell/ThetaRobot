import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from theta_mvp.api.schemas.evaluation_config import load_evaluation_config  # noqa: E402
from theta_mvp.api.schemas.problem_definition import load_problem_definition  # noqa: E402
from theta_mvp.search_engine.constraints import build_constraints  # noqa: E402
from theta_mvp.search_engine.generator import generate_feasible_candidates, load_task_model_config  # noqa: E402


class Sprint2GeneratorTests(unittest.TestCase):
    def test_generate_feasible_candidates_returns_non_empty_result(self) -> None:
        problem = load_problem_definition(REPO_ROOT / "examples" / "problem_definition.yaml")
        config = load_evaluation_config(REPO_ROOT / "examples" / "evaluation_config.yaml")
        constraints = build_constraints(problem, seed=config.simulation.seed)

        feasible = generate_feasible_candidates(constraints, total_candidates=12)

        self.assertGreater(len(feasible), 0)
        self.assertLessEqual(len(feasible), 12)
        self.assertTrue(all("capex_estimated" in candidate for candidate in feasible))
        self.assertTrue(all("footprint_m2" in candidate for candidate in feasible))

    def test_task_model_config_uses_payload_and_workspace_from_problem_definition(self) -> None:
        problem = load_problem_definition(REPO_ROOT / "examples" / "problem_definition.yaml")
        constraints = build_constraints(problem, seed=42)

        task_model = load_task_model_config(constraints)

        self.assertEqual(task_model["pick_region_m"], [1.2, 0.8, 0.3])
        self.assertEqual(task_model["place_region_m"], [0.4, 0.8, 0.2])
        self.assertEqual(task_model["mass_g"], [150.0, 300.0])
        self.assertEqual(task_model["diameter_mm"], [70.0, 100.0])

    def test_cli_outputs_user_facing_family_names(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "theta_mvp.api.main",
                "--problem",
                str(REPO_ROOT / "examples" / "problem_definition.yaml"),
                "--config",
                str(REPO_ROOT / "examples" / "evaluation_config.yaml"),
                "--candidates",
                "12",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )

        output = json.loads(result.stdout)
        self.assertGreater(output["feasible_count"], 0)
        self.assertLessEqual(output["feasible_count"], 12)
        families = {item["family"] for item in output["candidates"]}
        self.assertTrue(families)
        self.assertTrue(families.issubset({"cartesian", "gantry", "rod_link"}))

    def test_cli_returns_zero_when_hard_constraints_eliminate_all_candidates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            problem = yaml.safe_load(
                (REPO_ROOT / "examples" / "problem_definition.yaml").read_text(encoding="utf-8")
            )
            problem["constraints"]["max_capex_usd"] = 1
            problem_path = tmp_path / "problem_definition.yaml"
            problem_path.write_text(yaml.safe_dump(problem, sort_keys=False), encoding="utf-8")

            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "theta_mvp.api.main",
                    "--problem",
                    str(problem_path),
                    "--config",
                    str(REPO_ROOT / "examples" / "evaluation_config.yaml"),
                    "--candidates",
                    "12",
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=True,
            )

        output = json.loads(result.stdout)
        self.assertEqual(output["feasible_count"], 0)
        self.assertEqual(output["candidates"], [])

    def test_cli_is_deterministic_for_identical_inputs(self) -> None:
        command = [
            sys.executable,
            "-m",
            "theta_mvp.api.main",
            "--problem",
            str(REPO_ROOT / "examples" / "problem_definition.yaml"),
            "--config",
            str(REPO_ROOT / "examples" / "evaluation_config.yaml"),
            "--candidates",
            "12",
        ]

        first = subprocess.run(
            command,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        second = subprocess.run(
            command,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )

        self.assertEqual(json.loads(first.stdout), json.loads(second.stdout))


if __name__ == "__main__":
    unittest.main()
