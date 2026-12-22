"""Decides whether a movement is safe, from recent Lidar readings.

The Lidar only sees things at its own height. It can't see low objects,
table edges or stairs, and may miss glass and very dark surfaces.
"""

import math
import threading
import time
from collections import deque

import robot_config

WINDOW_S = 0.3  # the Lidar turns about 10 times a second
MIN_POINTS = 2  # ignore a single stray reading
SECTOR_DEG = 10
SECTORS = 360 // SECTOR_DEG


class ObstacleGuard:
    def __init__(self, config=robot_config, clock=time.monotonic):
        self._config = config
        self._clock = clock
        self._lock = threading.Lock()
        self._readings = deque()  # (time, sector, position or None)
        self._half_length = config.LENGTH_MM / 2
        self._half_width = config.WIDTH_MM / 2

    def add_points(self, points):
        """Takes (degrees clockwise, millimetres) pairs from the Lidar."""
        now = self._clock()
        readings = [
            (now, int(angle // SECTOR_DEG) % SECTORS, self._position(angle, distance))
            for angle, distance in points
        ]
        with self._lock:
            self._readings.extend(readings)
            self._forget_old(now)

    def problem(self, left, right):
        """Why the robot can't move at these speeds, or None if it can."""
        if left == right == 0:
            return None
        with self._lock:
            self._forget_old(self._clock())
            if len({sector for _, sector, _ in self._readings}) < SECTORS:
                return "no Lidar data"
            positions = [p for _, _, p in self._readings if p]
        if left + right > 0 and self._any(positions, self._is_ahead):
            return "obstacle ahead"
        if left + right < 0 and self._any(positions, self._is_behind):
            return "obstacle behind"
        if left != right and self._any(positions, self._is_in_turning_circle):
            return "no room to turn"
        return None

    def _forget_old(self, now):
        while self._readings and now - self._readings[0][0] > WINDOW_S:
            self._readings.popleft()

    def _position(self, angle, distance):
        """Millimetres (forwards, right) from the centre of the robot. None if
        nothing was seen, or if the reading is of the robot itself."""
        if distance == 0:
            return None
        radians = math.radians(angle + self._config.LIDAR_ANGLE_DEG)
        forward = self._config.LIDAR_FORWARD_MM + distance * math.cos(radians)
        right = self._config.LIDAR_RIGHT_MM + distance * math.sin(radians)
        if abs(forward) <= self._half_length and abs(right) <= self._half_width:
            return None
        return forward, right

    @staticmethod
    def _any(positions, test):
        return sum(1 for position in positions if test(*position)) >= MIN_POINTS

    def _is_ahead(self, forward, right):
        return (
            abs(right) <= self._half_width + self._config.SIDE_MARGIN_MM
            and 0 < forward <= self._half_length + self._config.STOP_DISTANCE_MM
        )

    def _is_behind(self, forward, right):
        return self._is_ahead(-forward, right)

    def _is_in_turning_circle(self, forward, right):
        corner = math.hypot(self._half_length, self._half_width)
        return math.hypot(forward, right) <= corner + self._config.SIDE_MARGIN_MM
