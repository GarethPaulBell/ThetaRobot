import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class RegimeClassificationTests(unittest.TestCase):
    def test_classify_regime_contested(self) -> None:
        from evals.regime_summary import classify_regime

        label = classify_regime(
            {
                "gantry": {"best_attainment_ratio": 0.82},
                "cartesian": {"best_attainment_ratio": 0.74},
                "rod": {"best_attainment_ratio": 0.39},
            },
            {
                "contested_min_attainment_ratio": 0.7,
                "contested_max_attainment_ratio": 1.1,
                "edge_min_attainment_ratio": 0.4,
            },
        )
        self.assertEqual(label, "contested")

    def test_classify_regime_edge(self) -> None:
        from evals.regime_summary import classify_regime

        label = classify_regime(
            {
                "gantry": {"best_attainment_ratio": 0.68},
                "cartesian": {"best_attainment_ratio": 0.31},
                "rod": {"best_attainment_ratio": 0.22},
            },
            {
                "contested_min_attainment_ratio": 0.7,
                "contested_max_attainment_ratio": 1.1,
                "edge_min_attainment_ratio": 0.4,
            },
        )
        self.assertEqual(label, "edge")

    def test_classify_regime_stress(self) -> None:
        from evals.regime_summary import classify_regime

        label = classify_regime(
            {
                "gantry": {"best_attainment_ratio": 0.39},
                "cartesian": {"best_attainment_ratio": 0.22},
                "rod": {"best_attainment_ratio": 0.11},
            },
            {
                "contested_min_attainment_ratio": 0.7,
                "contested_max_attainment_ratio": 1.1,
                "edge_min_attainment_ratio": 0.4,
            },
        )
        self.assertEqual(label, "stress")

    def test_classify_regime_threshold_boundaries_are_inclusive(self) -> None:
        from evals.regime_summary import classify_regime

        label = classify_regime(
            {
                "gantry": {"best_attainment_ratio": 0.7},
                "cartesian": {"best_attainment_ratio": 1.1},
                "rod": {"best_attainment_ratio": 0.39},
            },
            {
                "contested_min_attainment_ratio": 0.7,
                "contested_max_attainment_ratio": 1.1,
                "edge_min_attainment_ratio": 0.4,
            },
        )
        self.assertEqual(label, "contested")

    def test_score_component_summary_preserves_signs_and_normalizes(self) -> None:
        from evals.regime_summary import score_component_summary

        summary = score_component_summary(
            {
                "throughput_reward": 10.0,
                "throughput_deficit_penalty": -20.0,
                "capex_penalty": -5.0,
                "complexity_penalty": -5.0,
                "conflict_penalty_component": -5.0,
                "waiting_penalty": -5.0,
                "utilisation_imbalance_penalty": -0.0,
            }
        )
        self.assertEqual(summary["throughput_reward"], 10.0)
        self.assertEqual(summary["throughput_deficit_penalty"], -20.0)
        self.assertAlmostEqual(
            summary["throughput_reward_fraction"]
            + summary["throughput_deficit_penalty_fraction"]
            + summary["capex_penalty_fraction"]
            + summary["complexity_penalty_fraction"]
            + summary["conflict_penalty_component_fraction"]
            + summary["waiting_penalty_fraction"]
            + summary["utilisation_imbalance_penalty_fraction"],
            1.0,
            places=6,
        )


if __name__ == "__main__":
    unittest.main()
