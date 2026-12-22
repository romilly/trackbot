"""Driving logic. No hardware access, so it runs in Python and MicroPython."""

STOPPED = "stopped"
DRIVING = "driving"
TIMED_OUT = "timeout"
BATTERY_EMPTY = "battery"


def step_towards(current, target, max_step):
    if target > current:
        return min(current + max_step, target)
    return max(current - max_step, target)


class Drive:
    """Ramps two motors towards their target speeds, and stops them if
    commands stop arriving or the motor battery is empty.

    Motors need set_speed(percent) and brake(). Call update() regularly.
    """

    def __init__(self, left, right, timeout_ms, ramp_percent_per_s):
        self._motors = (left, right)
        self._timeout_ms = timeout_ms
        self._ramp = ramp_percent_per_s
        self._speeds = [0, 0]
        self._targets = [0, 0]
        self._since_command_ms = 0
        self.state = STOPPED
        self._brake()

    @property
    def speeds(self):
        return tuple(round(speed) for speed in self._speeds)

    def command(self, left, right):
        """Set target speeds in percent. Returns False if driving is refused."""
        if self.state == BATTERY_EMPTY:
            return False
        self._targets = [left, right]
        self._since_command_ms = 0
        self.state = DRIVING
        return True

    def stop(self):
        if self.state != BATTERY_EMPTY:
            self.state = STOPPED
        self._brake()

    def battery_empty(self):
        """Stop, and refuse to drive again until the Pico is restarted."""
        self.state = BATTERY_EMPTY
        self._brake()

    def update(self, elapsed_ms):
        if self.state != DRIVING:
            return
        self._since_command_ms += elapsed_ms
        if self._since_command_ms >= self._timeout_ms:
            self.state = TIMED_OUT
            self._brake()
            return
        max_step = self._ramp * elapsed_ms / 1000
        for i, motor in enumerate(self._motors):
            self._speeds[i] = step_towards(
                self._speeds[i], self._targets[i], max_step
            )
            motor.set_speed(self._speeds[i])

    def _brake(self):
        self._speeds = [0, 0]
        self._targets = [0, 0]
        for motor in self._motors:
            motor.brake()


class BatteryMonitor:
    """Reports an empty battery only after a sustained low voltage."""

    def __init__(self, empty_mv, absent_mv, empty_for_ms):
        self._empty_mv = empty_mv
        self._absent_mv = absent_mv
        self._empty_for_ms = empty_for_ms
        self._low_ms = 0

    def is_empty(self, millivolts, elapsed_ms):
        if self._absent_mv <= millivolts < self._empty_mv:
            self._low_ms += elapsed_ms
        else:
            self._low_ms = 0
        return self._low_ms >= self._empty_for_ms
