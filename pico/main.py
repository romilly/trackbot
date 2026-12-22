"""Trackbot motor controller. Runs on a Pico and takes commands over USB."""

import select
import sys
import time

import config
from drive import BatteryMonitor, Drive
from hardware import Battery, Motor
from protocol import LineReader, handle

MAX_CHARS_PER_LOOP = 64  # so a flood of input can't delay the automatic stop


def run():
    left = Motor(config.LEFT_PINS, config.PWM_HZ, config.LEFT_REVERSED)
    right = Motor(config.RIGHT_PINS, config.PWM_HZ, config.RIGHT_REVERSED)
    drive = Drive(
        left, right, config.COMMAND_TIMEOUT_MS, config.RAMP_PERCENT_PER_S
    )
    battery = Battery(
        config.BATTERY_PIN, config.DIVIDER_TOP_OHMS, config.DIVIDER_BOTTOM_OHMS
    )
    monitor = BatteryMonitor(
        config.BATTERY_EMPTY_MV,
        config.BATTERY_ABSENT_MV,
        config.BATTERY_EMPTY_FOR_MS,
    )
    reader = LineReader()
    poll = select.poll()
    poll.register(sys.stdin, select.POLLIN)
    watchdog = None
    if config.USE_WATCHDOG:
        from machine import WDT

        watchdog = WDT(timeout=config.WATCHDOG_MS)

    last = time.ticks_ms()
    try:
        while True:
            now = time.ticks_ms()
            elapsed = time.ticks_diff(now, last)
            last = now

            battery_mv = battery.millivolts()
            if monitor.is_empty(battery_mv, elapsed):
                drive.battery_empty()
            drive.update(elapsed)

            for _ in range(MAX_CHARS_PER_LOOP):
                if not poll.poll(0):
                    break
                line = reader.feed(sys.stdin.read(1))
                if line:
                    print(handle(line, drive, battery_mv))

            if watchdog:
                watchdog.feed()
            time.sleep_ms(config.LOOP_MS)
    finally:
        # PWM keeps running after a program ends, so always stop the motors.
        left.brake()
        right.brake()


if __name__ == "__main__":
    run()
