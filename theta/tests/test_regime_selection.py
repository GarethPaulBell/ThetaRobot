import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class RegimeSelectionTests(unittest.TestCase):
    def test_selects_highest_qualifying_contested_rate(self) -> None:
        from evals.regime_selection import select_primary_benchmark_rate

        summary = {
            "rate_summaries": [
                _rate_row(2.0, "edge", feasible=20, dominance=0.45),
                _rate_row(3.0, "contested", feasible=20, dominance=0.55),
                _rate_row(4.0, "contested", feasible=24, dominance=0.65),
            ]
        }
        result = select_primary_benchmark_rate(
            summary,
            {
                "minimum_nontrivial_family_count": 2,
                "minimum_feasible_candidates_per_family": 10,
                "dominance_threshold": 0.7,
            },
        )
        self.assertEqual(result["selected_rate_fruit_per_s"], 4.0)
        self.assertEqual(result["selected_regime_label"], "contested")

    def test_falls_back_to_highest_edge_when_no_contested_rate_qualifies(self) -> None:
        from evals.regime_selection import select_primary_benchmark_rate

        summary = {
            "rate_summaries": [
                _rate_row(2.0, "edge", feasible=20, dominance=0.55),
                _rate_row(3.0, "contested", feasible=20, dominance=0.92),
                _rate_row(4.0, "edge", feasible=16, dominance=0.61),
            ]
        }
        result = select_primary_benchmark_rate(
            summary,
            {
                "minimum_nontrivial_family_count": 2,
                "minimum_feasible_candidates_per_family": 10,
                "dominance_threshold": 0.7,
            },
        )
        self.assertEqual(result["selected_rate_fruit_per_s"], 4.0)
        self.assertEqual(result["selected_regime_label"], "edge")

    def test_returns_none_when_no_rate_qualifies(self) -> None:
        from evals.regime_selection import select_primary_benchmark_rate

        summary = {
            "rate_summaries": [
                _rate_row(2.0, "stress", feasible=20, dominance=0.55),
                _rate_row(3.0, "edge", feasible=4, dominance=0.55),
                _rate_row(4.0, "contested", feasible=20, dominance=0.82),
            ]
        }
        result = select_primary_benchmark_rate(
            summary,
            {
                "minimum_nontrivial_family_count": 2,
                "minimum_feasible_candidates_per_family": 10,
                "dominance_threshold": 0.7,
            },
        )
        self.assertIsNone(result["selected_rate_fruit_per_s"])
        self.assertEqual(result["selection_basis"], "no_qualifying_rate")

    def test_uses_highest_of_multiple_edge_qualifiers(self) -> None:
        from evals.regime_selection import select_primary_benchmark_rate

        summary = {
            "rate_summaries": [
                _rate_row(1.0, "edge", feasible=12, dominance=0.45),
                _rate_row(2.0, "edge", feasible=18, dominance=0.50),
                _rate_row(5.0, "stress", feasible=18, dominance=0.50),
            ]
        }
        result = select_primary_benchmark_rate(
            summary,
            {
                "minimum_nontrivial_family_count": 2,
                "minimum_feasible_candidates_per_family": 10,
                "dominance_threshold": 0.7,
            },
        )
        self.assertEqual(result["selected_rate_fruit_per_s"], 2.0)
        self.assertEqual(result["selection_basis"], "highest_edge_fallback")


def _rate_row(arrival_rate: float, label: str, feasible: int, dominance: float) -> dict[str, object]:
    return {
        "arrival_rate_fruit_per_s": arrival_rate,
        "regime_label": label,
        "family_frontier": [
            {"family": "gantry", "feasible_candidate_count": feasible},
            {"family": "cartesian", "feasible_candidate_count": feasible},
            {"family": "rod", "feasible_candidate_count": feasible // 2},
        ],
        "global_best": {
            "score_components": {
                "deficit_plus_waiting_fraction": dominance,
            }
        },
    }


if __name__ == "__main__":
    unittest.main()
