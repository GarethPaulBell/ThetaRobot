import json
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from theta_mvp.api.schemas.evaluation_config import (  # noqa: E402
    ScoringWeights,
    load_evaluation_config,
)
from theta_mvp.api.schemas.problem_definition import load_problem_definition  # noqa: E402
from theta_mvp.scoring_and_ranking.pareto_front import select_shortlist  # noqa: E402
from theta_mvp.scoring_and_ranking.tradeoffs import (  # noqa: E402
    CandidateMetrics,
    score_candidates,
    simulate_candidates,
)
from theta_mvp.search_engine.constraints import build_constraints  # noqa: E402
from theta_mvp.search_engine.generator import generate_feasible_candidates  # noqa: E402
from theta_core.scoring import throughput_regime_metrics  # noqa: E402


class Sprint3RankingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.problem = load_problem_definition(REPO_ROOT / "examples" / "problem_definition.yaml")
        cls.config = load_evaluation_config(REPO_ROOT / "examples" / "evaluation_config.yaml")
        cls.constraints = build_constraints(cls.problem, seed=cls.config.simulation.seed)

    def test_cli_rank_returns_shortlist_when_feasible_candidates_exist(self) -> None:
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
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )

        output = json.loads(result.stdout)
        self.assertGreater(output["feasible_count"], 0)
        self.assertIn("shortlist", output)
        self.assertGreaterEqual(len(output["shortlist"]), 2)
        self.assertLessEqual(len(output["shortlist"]), 3)

    def test_ranked_throughput_matches_simulation_regime_metrics(self) -> None:
        feasible = generate_feasible_candidates(self.constraints, total_candidates=18)
        simulations = simulate_candidates(feasible, self.constraints)
        scored = score_candidates(feasible, self.constraints, self.config.scoring_weights, simulations)
        shortlist = select_shortlist(scored)

        top_candidate = shortlist[0]
        simulation = simulations[top_candidate.candidate_id]
        regime = throughput_regime_metrics(
            simulation.coordination.throughput,
            self.constraints.throughput_target_per_s,
        )
        expected_pph = (
            float(regime["throughput_attainment_fraction"])
            * self.constraints.throughput_target_per_s
            * 3600.0
        )

        self.assertAlmostEqual(top_candidate.throughput_pph, expected_pph, delta=max(1.0, expected_pph * 0.05))

    def test_candidates_over_capex_limit_do_not_survive_shortlist(self) -> None:
        relaxed_constraints = replace(self.constraints, max_capex_usd=1_000_000.0)
        feasible = generate_feasible_candidates(relaxed_constraints, total_candidates=18)
        simulations = simulate_candidates(feasible, relaxed_constraints)
        broadly_scored = score_candidates(feasible, relaxed_constraints, self.config.scoring_weights, simulations)
        self.assertGreaterEqual(len(broadly_scored), 2)

        capex_values = sorted(candidate.capex_estimated for candidate in broadly_scored)
        tighter_limit = (capex_values[0] + capex_values[-1]) / 2.0
        tight_constraints = replace(relaxed_constraints, max_capex_usd=tighter_limit)
        rescored = score_candidates(feasible, tight_constraints, self.config.scoring_weights, simulations)
        shortlist = select_shortlist(rescored)

        self.assertTrue(shortlist)
        self.assertTrue(all(candidate.capex_estimated <= tighter_limit for candidate in shortlist))

    def test_reversing_weights_changes_rank_order(self) -> None:
        feasible = generate_feasible_candidates(self.constraints, total_candidates=30)
        simulations = simulate_candidates(feasible, self.constraints)

        default_scored = score_candidates(feasible, self.constraints, self.config.scoring_weights, simulations)
        reversed_weights = ScoringWeights(
            throughput_importance=0.1,
            cost_importance=0.8,
            footprint_importance=0.1,
        )
        reversed_scored = score_candidates(feasible, self.constraints, reversed_weights, simulations)

        default_order = [candidate.candidate_id for candidate in default_scored[:3]]
        reversed_order = [candidate.candidate_id for candidate in reversed_scored[:3]]
        self.assertNotEqual(default_order, reversed_order)

    def test_select_shortlist_handles_single_candidate(self) -> None:
        single = CandidateMetrics(
            candidate_id="single",
            genotype_id="single",
            family="cartesian",
            throughput_pph=3600.0,
            capex_estimated=100000.0,
            utilisation_pct=82.5,
            footprint_m2=4.1,
            weighted_score=0.4,
        )

        shortlist = select_shortlist([single], max_candidates=3)

        self.assertEqual(len(shortlist), 1)
        self.assertEqual(shortlist[0].candidate_id, "single")

    def test_ranked_cli_output_is_deterministic(self) -> None:
        command = [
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
