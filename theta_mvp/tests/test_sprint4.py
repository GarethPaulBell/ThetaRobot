import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from theta_mvp.api.schemas.executive_report import validate_executive_report  # noqa: E402


class Sprint4ReportingTests(unittest.TestCase):
    def test_cli_writes_valid_executive_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "report.json"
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
                    "18",
                    "--rank",
                    "--output",
                    str(report_path),
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=True,
            )

            self.assertEqual(result.stdout.strip(), str(report_path))
            report = json.loads(report_path.read_text(encoding="utf-8"))

        validated = validate_executive_report(report)
        self.assertEqual(validated.recommended_architecture.genotype_id, validated.viable_candidates[0].genotype_id)
        self.assertGreaterEqual(len(validated.viable_candidates), 2)
        self.assertLessEqual(len(validated.viable_candidates), 3)
        self.assertTrue(all(entry.tradeoffs for entry in validated.viable_candidates))
        self.assertTrue(all(isinstance(entry.failure_modes, list) for entry in validated.viable_candidates))

    def test_report_order_is_deterministic_across_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first_path = Path(tmp) / "first.json"
            second_path = Path(tmp) / "second.json"
            command_base = [
                sys.executable,
                "-m",
                "theta_mvp.api.main",
                "--problem",
                str(REPO_ROOT / "examples" / "problem_definition.yaml"),
                "--config",
                str(REPO_ROOT / "examples" / "evaluation_config.yaml"),
                "--candidates",
                "18",
                "--rank",
            ]
            subprocess.run(
                command_base + ["--output", str(first_path)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            subprocess.run(
                command_base + ["--output", str(second_path)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            first = json.loads(first_path.read_text(encoding="utf-8"))
            second = json.loads(second_path.read_text(encoding="utf-8"))

        first_order = [entry["genotype_id"] for entry in first["viable_candidates"]]
        second_order = [entry["genotype_id"] for entry in second["viable_candidates"]]
        self.assertEqual(first_order, second_order)

    def test_executive_report_schema_rejects_invalid_timestamp(self) -> None:
        with self.assertRaises(ValueError):
            validate_executive_report(
                {
                    "schema_version": "1.0",
                    "generated_at": "not-a-timestamp",
                    "problem_ref": "problem_definition.yaml",
                    "project_name": "x",
                    "recommended_architecture": {"genotype_id": "a", "family": "cartesian"},
                    "viable_candidates": [
                        {
                            "rank": 1,
                            "genotype_id": "a",
                            "metrics": {
                                "throughput_pph": 1.0,
                                "capex_estimated": 2.0,
                                "utilisation_pct": 3.0,
                            },
                            "tradeoffs": ["Highest throughput"],
                            "failure_modes": [],
                        }
                    ],
                }
            )


if __name__ == "__main__":
    unittest.main()
