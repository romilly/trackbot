import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from pico_link import PicoError, PicoStatus  # noqa: E402
from rover import Blocked, Rover  # noqa: E402


class FakeLink:
    def __init__(self):
        self.sent = []
        self.broken = False

    def _send(self, item):
        if self.broken:
            raise PicoError("unplugged")
        self.sent.append(item)

    def drive(self, left, right):
        self._send((left, right))

    def stop(self):
        self._send("stop")

    def status(self):
        if self.broken:
            raise PicoError("unplugged")
        return PicoStatus("stopped", 0, 0, 7234)

    def close(self):
        self._send("close")


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


@pytest.fixture
def link():
    return FakeLink()


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def rover(link, clock):
    return Rover(link, clock=clock)


def test_repeats_the_command_until_its_time_is_up(rover, link, clock):
    rover.drive(40, -40, 1)
    clock.now += 0.9
    rover.tick()
    clock.now += 0.1
    rover.tick()
    rover.tick()
    assert link.sent == [(40, -40), (40, -40), "stop"]


def test_stop_ends_the_command(rover, link):
    rover.drive(40, 40, 1)
    rover.stop()
    rover.tick()
    assert link.sent == [(40, 40), "stop"]


@pytest.mark.parametrize(
    "args",
    [(101, 0, 1), (0, -101, 1), (0, 0, 0), (0, 0, 5.1), (float("nan"), 0, 1), (0, 0, float("nan"))],
)
def test_bad_values_are_refused(rover, link, args):
    with pytest.raises(ValueError):
        rover.drive(*args)
    assert link.sent == []


def test_does_not_set_off_again_when_the_pico_returns(rover, link):
    rover.drive(40, 40, 5)
    link.broken = True
    rover.tick()
    assert rover.status()["error"] == "unplugged"
    link.broken = False
    rover.tick()
    assert link.sent == [(40, 40)]


def test_failed_drive_is_reported_and_forgotten(rover, link):
    link.broken = True
    with pytest.raises(PicoError):
        rover.drive(40, 40, 5)
    link.broken = False
    rover.tick()
    assert link.sent == []


def test_status(rover):
    rover.tick()
    assert rover.status() == {
        "connected": True, "error": None, "state": "stopped",
        "obstacle_stop": False, "blocked": None,
        "left": 0, "right": 0, "battery_volts": 7.23,
    }


def test_close_stops_the_motors(rover, link):
    rover.drive(40, 40, 5)
    rover.close()
    assert link.sent[-2:] == ["stop", "close"]


class FakeGuard:
    reason = None

    def problem(self, left, right):
        return self.reason


def test_refuses_to_drive_into_an_obstacle(link, clock):
    guard = FakeGuard()
    rover = Rover(link, guard, clock)
    guard.reason = "obstacle ahead"
    with pytest.raises(Blocked, match="obstacle ahead"):
        rover.drive(40, 40, 1)
    assert link.sent == ["stop"]


def test_stops_when_an_obstacle_appears_and_stays_stopped(link, clock):
    guard = FakeGuard()
    rover = Rover(link, guard, clock)
    rover.drive(40, 40, 5)
    guard.reason = "obstacle ahead"
    rover.tick()
    assert rover.status()["blocked"] == "obstacle ahead"
    guard.reason = None
    rover.tick()
    assert link.sent == [(40, 40), "stop"]
