import math
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class GeometryBufferTests(unittest.TestCase):
    def test_static_volume_buffer_matches_base_volume(self) -> None:
        from theta_core.geometry import generate_spatiotemporal_buffer, spherical_volume

        volume = spherical_volume((0.0, 0.0, 0.0), 0.1)
        buffer = generate_spatiotemporal_buffer(
            volume,
            velocity=(0.0, 0.0, 0.0),
            max_deceleration_m_per_s2=4.0,
            control_latency_s=0.05,
        )

        self.assertEqual(buffer.bounding_box(), volume.bounding_box())
        self.assertEqual(buffer.forward_extension_m, 0.0)

    def test_one_dimensional_buffer_adds_braking_and_latency_tail(self) -> None:
        from theta_core.geometry import generate_spatiotemporal_buffer, spherical_volume

        volume = spherical_volume((0.0, 0.0, 0.0), 0.1)
        buffer = generate_spatiotemporal_buffer(
            volume,
            velocity=(2.0, 0.0, 0.0),
            max_deceleration_m_per_s2=4.0,
            control_latency_s=0.05,
        )
        bbox_min, bbox_max = buffer.bounding_box()

        self.assertAlmostEqual(buffer.braking_distance_m, 0.5)
        self.assertAlmostEqual(buffer.latency_distance_m, 0.1)
        self.assertAlmostEqual(bbox_max[0], 0.7)
        self.assertAlmostEqual(bbox_min[0], -0.1)
        self.assertAlmostEqual(bbox_max[1], 0.1)
        self.assertAlmostEqual(bbox_min[1], -0.1)

    def test_off_axis_buffer_stays_tight_normal_to_velocity(self) -> None:
        from theta_core.geometry import generate_spatiotemporal_buffer, spherical_volume

        volume = spherical_volume((0.0, 0.0, 0.0), 0.1)
        velocity = (1.0, 1.0, 0.0)
        buffer = generate_spatiotemporal_buffer(
            volume,
            velocity=velocity,
            max_deceleration_m_per_s2=4.0,
            control_latency_s=0.05,
        )
        axis = tuple(value / math.sqrt(2.0) for value in velocity)
        normal = (-axis[1], axis[0], 0.0)

        self.assertGreater(buffer.support_radius(axis), 0.1)
        self.assertAlmostEqual(buffer.support_radius(normal), 0.1, places=6)

    def test_sweep_operator_generates_explicit_telescoping_volume(self) -> None:
        from theta_core.geometry import ActuatorMorphology, ActuatorState, generate_swept_volume

        morphology = ActuatorMorphology(
            family="telescoping",
            spine_length_m=1.0,
            base_radius_m=0.08,
            tip_radius_m=0.04,
        )
        state = ActuatorState(q=(0.5,), rib_scale=1.0)
        volume = generate_swept_volume(morphology, state, sample_count=9)
        bbox_min, bbox_max = volume.bounding_box()

        self.assertEqual(len(volume.sections), 10)
        self.assertLessEqual(bbox_min[0], 0.0)
        self.assertGreater(bbox_max[0], 0.45)
        self.assertLess(volume.reference_radius_m, 0.081)


if __name__ == "__main__":
    unittest.main()
