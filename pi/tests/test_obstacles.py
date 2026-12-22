import math
from types import SimpleNamespace

import pytest
import lidar_packets  # noqa: F401  (sets the import path)

from obstacles import ObstacleGuard

CONFIG = dict(
    LENGTH_MM=200, WIDTH_MM=160, LIDAR_FORWARD_MM=0, LIDAR_RIGHT_MM=0,
    LIDAR_ANGLE_DEG=0, STOP_DISTANCE_MM=200, SIDE_MARGIN_MM=20,
)
FORWARD, BACK, LEFT, RIGHT = (40, 40), (-40, -40), (-40, 40), (40, -40)


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


def guard_seeing(*objects, clock=None, **changes):
    """Objects are (forwards, right) positions relative to the Lidar."""
    guard = ObstacleGuard(SimpleNamespace(**{**CONFIG, **changes}), clock or Clock())
    guard.add_points([(angle, 3000) for angle in range(360)])
    for forward, right in objects:
        angle = math.degrees(math.atan2(right, forward)) % 360
        distance = math.hypot(forward, right)
        guard.add_points([(angle, distance), (angle, distance)])
    return guard


def test_open_space_is_clear():
    guard = guard_seeing()
    assert [guard.problem(*m) for m in (FORWARD, BACK, LEFT, RIGHT)] == [None] * 4


def test_object_ahead_only_blocks_forwards():
    guard = guard_seeing((250, 0))
    assert guard.problem(*FORWARD) == "obstacle ahead"
    assert guard.problem(*BACK) is None
    assert guard.problem(*LEFT) is None


def test_object_behind_only_blocks_backwards():
    guard = guard_seeing((-250, 0))
    assert guard.problem(*BACK) == "obstacle behind"
    assert guard.problem(*FORWARD) is None


@pytest.mark.parametrize(
    "place, expected",
    [((299, 0), "obstacle ahead"), ((301, 0), None),
     ((250, 99), "obstacle ahead"), ((250, 101), None), ((250, -101), None)],
)
def test_edges_of_the_forward_zone(place, expected):
    assert guard_seeing(place).problem(*FORWARD) == expected


def test_object_beside_it_blocks_turning_but_not_driving_past():
    guard = guard_seeing((0, 110))
    assert guard.problem(*LEFT) == guard.problem(*RIGHT) == "no room to turn"
    assert guard.problem(*BACK) is None


def test_turning_on_one_track_checks_ahead_too():
    assert guard_seeing((250, 0)).problem(40, 0) == "obstacle ahead"


def test_the_robot_itself_is_ignored():
    guard = guard_seeing((90, 70), (-90, 0))
    assert guard.problem(*FORWARD) is None
    assert guard.problem(*LEFT) is None


def test_a_single_stray_reading_is_ignored():
    guard = guard_seeing()
    guard.add_points([(0, 250)])
    assert guard.problem(*FORWARD) is None


def test_angles_increase_clockwise():
    guard = guard_seeing(LIDAR_ANGLE_DEG=270)  # Lidar faces left
    guard.add_points([(90, 250), (90, 250)])  # its right is the robot's front
    assert guard.problem(*FORWARD) == "obstacle ahead"


def test_lidar_position_is_allowed_for():
    guard = guard_seeing((250, 0), LIDAR_FORWARD_MM=60)
    assert guard.problem(*FORWARD) is None


def test_no_movement_without_recent_data():
    clock = Clock()
    guard = guard_seeing(clock=clock)
    clock.now += 0.4
    assert guard.problem(*FORWARD) == "no Lidar data"
    assert guard.problem(0, 0) is None


def test_no_movement_if_part_of_the_circle_is_missing():
    guard = ObstacleGuard(SimpleNamespace(**CONFIG), Clock())
    guard.add_points([(angle, 3000) for angle in range(0, 340)])
    assert guard.problem(*FORWARD) == "no Lidar data"


def test_directions_with_nothing_in_range_count_as_clear():
    guard = ObstacleGuard(SimpleNamespace(**CONFIG), Clock())
    guard.add_points([(angle, 0) for angle in range(360)])
    assert guard.problem(*FORWARD) is None
