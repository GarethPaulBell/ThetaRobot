import json
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class AblationRunnerTests(unittest.TestCase):
    def test_architecture_genotype_ablation_emits_summary(self) -> None:
        from evals.ablation_runner import run_architecture_genotype_ablation

        with tempfile.TemporaryDirectory() as tmp:
            output_root = Path(tmp) / "architecture_ablation"
            summary = run_architecture_genotype_ablation(
                REPO_ROOT,
                arrival_rates=[2.0],
                random_seeds=[101],
                output_root=output_root,
            )

            self.assertTrue((output_root / "summary.json").exists())
            self.assertTrue((output_root / "report.md").exists())
            payload = json.loads((output_root / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["ablation_id"], payload["ablation_id"])
            self.assertIn("scenario_names", payload)
            self.assertEqual(len(payload["comparisons"]), 1)

    def test_reachable_volume_motion_ablation_emits_summary(self) -> None:
        from evals.ablation_runner import run_reachable_volume_motion_ablation

        with tempfile.TemporaryDirectory() as tmp:
            output_root = Path(tmp) / "ablation"
            summary = run_reachable_volume_motion_ablation(
                REPO_ROOT,
                arrival_rates=[2.0],
                random_seeds=[101],
                total_candidates=18,
                output_root=output_root,
            )

            self.assertTrue((output_root / "summary.json").exists())
            self.assertTrue((output_root / "report.md").exists())
            payload = json.loads((output_root / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["ablation_id"], payload["ablation_id"])
            self.assertEqual(len(payload["comparisons"]), 1)
            comparison = payload["comparisons"][0]
            self.assertIn("global_deltas", comparison)
            self.assertIn("family_deltas", comparison)


if __name__ == "__main__":
    unittest.main()
