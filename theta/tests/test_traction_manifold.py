import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class TractionManifoldTests(unittest.TestCase):
    def test_coulomb_friction_limit_rejects_excess_tangential_force(self) -> None:
        from theta_core.geometry import AnchorState, DynamicallyInfeasible, enforce_traction_limit

        anchor = AnchorState(normal_force=(0.0, 0.0, -100.0), traction_mu=0.5)

        with self.assertRaises(DynamicallyInfeasible):
            enforce_traction_limit(
                anchor=anchor,
                applied_force=(60.0, 0.0, 0.0),
                reason="static_grip_limit",
            )

    def test_centripetal_slip_can_request_more_clamping_force(self) -> None:
        from theta_core.geometry import AnchorState, enforce_centripetal_limit

        anchor = AnchorState(normal_force=(0.0, 0.0, -40.0), traction_mu=0.5)
        check = enforce_centripetal_limit(
            anchor=anchor,
            mass_kg=5.0,
            speed_m_per_s=3.0,
            curvature_m_inv=2.0,
            dynamic_limits={
                "increase_clamping_force": True,
                "max_clamping_force_n": 250.0,
            },
        )

        self.assertTrue(check.feasible)
        self.assertTrue(check.clamp_force_increase_required)
        self.assertAlmostEqual(check.tangential_force_n, 90.0)
        self.assertAlmostEqual(check.required_normal_force_n, 180.0)

    def test_internal_rib_warp_reaction_maps_back_to_anchor(self) -> None:
        from theta_core.geometry import (
            AnchorState,
            DynamicallyInfeasible,
            enforce_internal_reaction_limit,
            internal_reaction_force,
        )

        anchor = AnchorState(normal_force=(0.0, 0.0, -100.0), traction_mu=0.5)
        reaction = internal_reaction_force(5.0, (0.0, -14.0, 0.0))

        self.assertEqual(reaction, (-0.0, 70.0, -0.0))
        with self.assertRaises(DynamicallyInfeasible):
            enforce_internal_reaction_limit(
                anchor=anchor,
                mass_kg=5.0,
                internal_acceleration=(0.0, -14.0, 0.0),
            )

    def test_manipulability_penalty_exposes_near_singular_arm(self) -> None:
        from theta_core.geometry import (
            DynamicallyInfeasible,
            enforce_manipulability_threshold,
            inverse_manipulability_penalty,
            manipulability_index,
        )

        nominal = manipulability_index((1.0, 1.0), (0.6, -1.2))
        near_singular = manipulability_index((1.0, 1.0), (0.0, 0.2823715436))
        penalty = inverse_manipulability_penalty(near_singular)

        self.assertLess(near_singular, nominal)
        self.assertGreater(penalty, 10.0)
        with self.assertRaises(DynamicallyInfeasible):
            enforce_manipulability_threshold(
                link_lengths_m=(1.0, 1.0),
                joint_angles_rad=(0.0, 0.2823715436),
                threshold=0.3,
            )


if __name__ == "__main__":
    unittest.main()
