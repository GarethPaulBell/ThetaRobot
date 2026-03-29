import json
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class RegimeSweepIntegrationTests(unittest.TestCase):
    def test_regime_sweep_emits_cross_rate_artifacts(self) -> None:
        from evals.regime_sweep import run_regime_sweep

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            output_root = tmp_root / "sweep_output"
            summary = run_regime_sweep(
                REPO_ROOT,
                arrival_rates=[1.0, 4.0, 8.0],
                total_candidates=30,
                random_seeds=[101],
                output_root=output_root,
            )

            self.assertTrue((output_root / "regime_frontier_summary.json").exists())
            self.assertTrue((output_root / "regime_frontier_summary.csv").exists())
            self.assertTrue((output_root / "report.md").exists())
            self.assertTrue((output_root / "regime_rate_1p0_summary.json").exists())
            self.assertTrue((output_root / "regime_rate_4p0_summary.json").exists())
            self.assertTrue((output_root / "regime_rate_8p0_summary.json").exists())

            payload = json.loads((output_root / "regime_frontier_summary.json").read_text(encoding="utf-8"))
            self.assertIn("cross_rate_summary", payload)
            self.assertIn("primary_selection", payload)
            self.assertEqual(len(payload["cross_rate_summary"]["rate_summaries"]), 3)
            self.assertIn("benchmark_targets", payload["cross_rate_summary"])
            for row in payload["cross_rate_summary"]["rate_summaries"]:
                self.assertIn(row["regime_label"], {"contested", "edge", "stress"})
                self.assertIn("global_best", row)
                self.assertIn("score_components", row["global_best"])
            self.assertIn("selected_rate_fruit_per_s", payload["primary_selection"])
            self.assertEqual(summary["sweep_id"], payload["sweep_id"])


if __name__ == "__main__":
    unittest.main()
