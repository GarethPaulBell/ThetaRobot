import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class OccupancyIndexTests(unittest.TestCase):
    def test_index_returns_overlapping_reservations(self) -> None:
        from theta_core.occupancy_index import ReservationOccupancyIndex

        first = {
            "reservation_id": "r1",
            "pick_start": 0.0,
            "pick_end": 0.2,
            "transfer_start": 0.2,
            "transfer_end": 0.8,
            "place_start": 0.8,
            "place_end": 1.0,
            "release_time": 1.0,
            "pick_point": (0.2, 0.2, 0.1),
            "transfer_mid": (0.5, 0.2, 0.1),
            "place_point": (0.8, 0.2, 0.1),
            "buffer_radius_m": 0.16,
            "buffer_forward_extension_m": 0.08,
            "archetype": "direct_corridor",
        }
        second = {
            **first,
            "reservation_id": "r2",
            "pick_start": 0.1,
            "pick_end": 0.3,
            "transfer_start": 0.3,
            "transfer_end": 0.9,
            "place_start": 0.9,
            "place_end": 1.1,
            "release_time": 1.1,
            "pick_point": (0.21, 0.2, 0.1),
            "transfer_mid": (0.51, 0.2, 0.1),
            "place_point": (0.81, 0.2, 0.1),
        }

        index = ReservationOccupancyIndex()
        index.insert(first)
        related = index.query_related_plans(second)

        self.assertEqual(len(related), 1)
        self.assertEqual(related[0]["reservation_id"], "r1")

    def test_index_prunes_expired_reservations(self) -> None:
        from theta_core.occupancy_index import ReservationOccupancyIndex

        plan = {
            "reservation_id": "r1",
            "pick_start": 0.0,
            "pick_end": 0.2,
            "transfer_start": 0.2,
            "transfer_end": 0.8,
            "place_start": 0.8,
            "place_end": 1.0,
            "release_time": 1.0,
            "pick_point": (0.2, 0.2, 0.1),
            "transfer_mid": (0.5, 0.2, 0.1),
            "place_point": (0.8, 0.2, 0.1),
            "buffer_radius_m": 0.16,
            "buffer_forward_extension_m": 0.08,
            "archetype": "direct_corridor",
        }

        index = ReservationOccupancyIndex()
        index.insert(plan)
        index.prune(1.0)

        self.assertFalse(index.active_plans())


if __name__ == "__main__":
    unittest.main()
