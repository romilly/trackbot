import pytest

from drive import BATTERY_EMPTY, DRIVING, STOPPED, TIMED_OUT, BatteryMonitor, Drive


class FakeMotor:
    def __init__(self):
        self.speed = None

    def set_speed(self, percent):
        self.speed = percent

    def brake(self):
        self.speed = 0


@pytest.fixture
def motors():
    return FakeMotor(), FakeMotor()


@pytest.fixture
def drive(motors):
    return Drive(*motors, timeout_ms=500, ramp_percent_per_s=200)


def run_for(drive, ms):
    for _ in range(ms // 10):
        drive.update(10)


def test_brakes_at_start(drive, motors):
    assert [m.speed for m in motors] == [0, 0]
    assert drive.state == STOPPED


def test_speed_ramps_up(drive, motors):
    drive.command(100, -100)
    run_for(drive, 100)
    assert [m.speed for m in motors] == pytest.approx([20, -20])


def test_ramp_stops_at_target(drive, motors):
    drive.command(30, 10)
    run_for(drive, 400)
    assert [m.speed for m in motors] == [30, 10]


def test_reversing_passes_through_zero(drive, motors):
    drive.command(20, 20)
    run_for(drive, 200)
    drive.command(-20, -20)
    run_for(drive, 100)
    assert motors[0].speed == pytest.approx(0)
    run_for(drive, 100)
    assert motors[0].speed == pytest.approx(-20)


def test_stops_when_commands_stop(drive, motors):
    drive.command(50, 50)
    run_for(drive, 490)
    assert motors[0].speed == 50
    run_for(drive, 10)
    assert [m.speed for m in motors] == [0, 0]
    assert drive.state == TIMED_OUT


def test_repeated_commands_keep_it_moving(drive, motors):
    for _ in range(10):
        drive.command(50, 50)
        run_for(drive, 400)
    assert motors[0].speed == 50
    assert drive.state == DRIVING


def test_stop_is_immediate_and_next_start_ramps_again(drive, motors):
    drive.command(100, 100)
    run_for(drive, 400)
    drive.stop()
    assert motors[0].speed == 0
    drive.command(100, 100)
    run_for(drive, 10)
    assert motors[0].speed == pytest.approx(2)


def test_drives_again_after_timeout(drive, motors):
    drive.command(50, 50)
    run_for(drive, 600)
    assert drive.command(50, 50)
    run_for(drive, 300)
    assert motors[0].speed == 50


def test_empty_battery_stops_and_stays_stopped(drive, motors):
    drive.command(50, 50)
    run_for(drive, 300)
    drive.battery_empty()
    assert motors[0].speed == 0
    drive.stop()
    assert not drive.command(50, 50)
    run_for(drive, 100)
    assert motors[0].speed == 0
    assert drive.state == BATTERY_EMPTY


@pytest.fixture
def monitor():
    return BatteryMonitor(empty_mv=6000, absent_mv=3000, empty_for_ms=2000)


def test_brief_dip_is_ignored(monitor):
    assert not monitor.is_empty(5500, 1990)
    assert not monitor.is_empty(7200, 10)
    assert not monitor.is_empty(5500, 1990)


def test_sustained_low_voltage_is_empty(monitor):
    assert not monitor.is_empty(5500, 1990)
    assert monitor.is_empty(5500, 10)


def test_missing_battery_is_not_empty(monitor):
    assert not monitor.is_empty(0, 5000)
