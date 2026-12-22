"""Runs the whole program in desktop MicroPython with a fake machine module."""

import os
import pty
import re
import select
import shutil
import signal
import subprocess
import time
import tty
from pathlib import Path

import pytest

PICO = Path(__file__).parent.parent
MICROPYTHON = shutil.which("micropython")

pytestmark = pytest.mark.skipif(not MICROPYTHON, reason="micropython not installed")


class Robot:
    def __init__(self, log_path):
        self._log_path = log_path
        self._ours, theirs = pty.openpty()
        tty.setraw(theirs)
        env = dict(os.environ, MICROPYPATH="{}:{}".format(PICO, PICO / "tests/fakes"))
        with open(log_path, "w") as log:
            self.process = subprocess.Popen(
                [MICROPYTHON, str(PICO / "main.py")],
                stdin=theirs, stdout=theirs, stderr=log, env=env,
            )
        os.close(theirs)

    def ask(self, line):
        os.write(self._ours, line.encode() + b"\n")
        reply = b""
        while not reply.endswith(b"\n"):
            ready, _, _ = select.select([self._ours], [], [], 5)
            assert ready, "no reply to " + line
            reply += os.read(self._ours, 100)
        return reply.decode().strip()

    def duties(self):
        """The last duty set on each pin."""
        found = re.findall(r"^(\d+)=(\d+)$", self._log_path.read_text(), re.M)
        return {int(pin): int(duty) for pin, duty in found}

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        os.close(self._ours)


@pytest.fixture
def robot(tmp_path):
    robot = Robot(tmp_path / "pwm.log")
    yield robot
    robot.close()


def test_drives_then_stops_by_itself(robot):
    assert robot.ask("D 50 -50") == "OK"
    time.sleep(0.2)
    duties = robot.duties()
    assert duties[2] > 0 and duties[3] == 0
    assert duties[4] == 0 and duties[5] > 0
    time.sleep(0.6)
    assert robot.ask("?") == "STATUS timeout 0 0 7200"
    assert set(robot.duties().values()) == {0}


def test_motors_stop_when_program_is_interrupted(robot):
    assert robot.ask("D 50 50") == "OK"
    time.sleep(0.2)
    assert robot.duties()[2] > 0
    robot.process.send_signal(signal.SIGINT)
    robot.process.wait(5)
    assert robot.duties() == {2: 0, 3: 0, 4: 0, 5: 0}
