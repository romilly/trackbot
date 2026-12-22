"""Driving, independent of who is asking. The web page uses this, and so can
anything added later, such as a Device Connect driver.

Every drive command has a time limit, so the robot always stops by itself.
"""

import threading
import time

from pico_link import PicoError

MAX_SECONDS = 5
REPEAT_S = 0.1  # the Pico stops if it hears nothing for 0.5 s
STATUS_EVERY_S = 0.5


class Blocked(Exception):
    """Moving that way isn't safe."""


class Rover:
    def __init__(self, link, guard=None, clock=time.monotonic):
        self._link = link
        self._guard = guard  # an ObstacleGuard, or None to drive without one
        self._clock = clock
        self._lock = threading.Lock()
        self._speeds = None  # the speeds being asked for, or None
        self._deadline = 0
        self._next_status = 0
        self._pico = None
        self._error = "starting"
        self._blocked = None  # why the last drive command was refused or ended
        self._closing = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def close(self):
        self._closing.set()
        if self._thread:
            self._thread.join()
        with self._lock:
            self._speeds = None
            self._try(self._link.stop)
            self._link.close()

    def drive(self, left, right, seconds):
        """Drive for a limited time. Speeds are percentages, -100 to 100.

        Replaces any earlier command. Raises ValueError for bad values,
        Blocked if it isn't safe, and PicoError if the Pico can't do it.
        """
        for speed in (left, right):
            if not -100 <= speed <= 100:
                raise ValueError("speeds must be from -100 to 100")
        if not 0 < seconds <= MAX_SECONDS:
            raise ValueError(
                "seconds must be more than 0 and at most {}".format(MAX_SECONDS)
            )
        with self._lock:
            self._speeds = (round(left), round(right))
            if self._stop_if_blocked():
                raise Blocked(self._blocked)
            self._deadline = self._clock() + seconds
            try:
                self._link.drive(*self._speeds)
            except PicoError as error:
                self._speeds = None
                self._error = str(error)
                raise

    def stop(self):
        with self._lock:
            self._speeds = None
            self._link.stop()

    def _stop_if_blocked(self):
        self._blocked = self._guard and self._guard.problem(*self._speeds)
        if self._blocked:
            self._speeds = None
            self._try(self._link.stop)
        return bool(self._blocked)

    def status(self):
        with self._lock:
            pico = self._pico
            return {
                "connected": self._error is None,
                "error": self._error,
                "obstacle_stop": self._guard is not None,
                "blocked": self._blocked,
                "state": pico.state if pico else None,
                "left": pico.left if pico else None,
                "right": pico.right if pico else None,
                "battery_volts": round(pico.battery_mv / 1000, 2) if pico else None,
            }

    def tick(self):
        """Repeat or end the current command, and refresh the status."""
        with self._lock:
            if self._speeds:
                if self._clock() >= self._deadline:
                    self._speeds = None
                    self._try(self._link.stop)
                elif not self._stop_if_blocked():
                    if not self._try(self._link.drive, *self._speeds):
                        self._speeds = None  # don't lurch off on reconnecting
            if self._clock() >= self._next_status:
                self._next_status = self._clock() + STATUS_EVERY_S
                self._pico = None
                if self._try(self._refresh):
                    self._error = None

    def _refresh(self):
        self._pico = self._link.status()

    def _try(self, action, *args):
        try:
            action(*args)
            return True
        except PicoError as error:
            self._error = str(error)
            return False

    def _run(self):
        while not self._closing.wait(REPEAT_S):
            self.tick()
