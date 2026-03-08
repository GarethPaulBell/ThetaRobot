import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


class BenchmarkSmokeTests(unittest.TestCase):
    def test_benchmark_runner_emits_authoritative_outputs(self) -> None:
        proc = subprocess.run(
            [sys.executable, "evals/benchmark_runner.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("run_id", proc.stdout)

        latest = REPO_ROOT / "results" / "reports" / "latest_run.json"
        self.assertTrue(latest.exists(), "latest_run.json was not created")
        payload = json.loads(latest.read_text(encoding="utf-8"))
        summary = Path(payload["summary_path"])
        self.assertTrue(summary.exists(), "summary.json path from latest_run.json does not exist")
        summary_payload = json.loads(summary.read_text(encoding="utf-8"))
        self.assertIn("baseline_nominal", summary_payload)
        self.assertIn("sensitivity_summary", summary_payload)
        self.assertIn("feasibility_summary", summary_payload)
        self.assertIn("regime_summary", summary_payload)
        self.assertIn("flow_realism_summary", summary_payload)
        self.assertIn("contested_regime_summary", summary_payload)
        self.assertIn("coordination_summary", summary_payload)
        self.assertIn("verdict_summary", summary_payload)
        self.assertIn("second_stage_pass_count_per_family", summary_payload["feasibility_summary"])
        self.assertIn("second_stage_reject_count_per_family", summary_payload["feasibility_summary"])
        self.assertTrue(summary_payload["baseline_nominal"]["feasible"])

        run_root = summary.parent
        self.assertTrue((run_root / "global_leaderboard.csv").exists())
        self.assertTrue((run_root / "top_per_family.csv").exists())
        self.assertTrue((run_root / "report.md").exists())
        self.assertTrue((run_root / "sensitivity_summary.json").exists())


if __name__ == "__main__":
    unittest.main()
