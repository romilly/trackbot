"""Runs the real server against the real Pico program, which runs in desktop
MicroPython with simulated pins."""

import json
import os
import pty
import re
import shutil
import signal
import subprocess
import sys
import time
import tty
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

ROOT = Path(__file__).parent.parent.parent
MICROPYTHON = shutil.which("micropython")

pytestmark = pytest.mark.skipif(not MICROPYTHON, reason="micropython not installed")


class Robot:
    def __init__(self, log_path):
        self.log_path = log_path
        ours, theirs = pty.openpty()
        tty.setraw(theirs)
        paths = "{0}/pico:{0}/pico/tests/fakes".format(ROOT)
        with open(log_path, "w") as log:
            self.pico = subprocess.Popen(
                [MICROPYTHON, str(ROOT / "pico/main.py")],
                stdin=ours, stdout=ours, stderr=log,
                env=dict(os.environ, MICROPYPATH=paths),
            )
        self.server = subprocess.Popen(
            [sys.executable, str(ROOT / "pi/server.py"), "--host", "127.0.0.1",
             "--port", "0", "--pico", os.ttyname(theirs)],
            stdout=subprocess.PIPE, text=True,
        )
        port = self.server.stdout.readline().split()[-1]
        self.url = "http://127.0.0.1:" + port
        self._fds = (ours, theirs)

    def get(self, path):
        with urlopen(self.url + path, timeout=5) as response:
            return response.read().decode()

    def post(self, path, body, content_type="application/json"):
        request = Request(
            self.url + path, json.dumps(body).encode(), {"Content-Type": content_type}
        )
        try:
            with urlopen(request, timeout=5) as response:
                return response.status
        except HTTPError as error:
            return error.code

    def duties(self):
        found = re.findall(r"^(\d+)=(\d+)$", self.log_path.read_text(), re.M)
        return {int(pin): int(duty) for pin, duty in found}

    def moving(self):
        return any(self.duties().values())

    def close(self):
        for process in (self.server, self.pico):
            if process.poll() is None:
                process.kill()
            process.wait()
        self.server.stdout.close()
        for fd in self._fds:
            os.close(fd)


@pytest.fixture
def robot(tmp_path):
    robot = Robot(tmp_path / "pwm.log")
    yield robot
    robot.close()


def test_serves_the_page(robot):
    assert "<title>Trackbot</title>" in robot.get("/")


def test_drives_past_the_picos_limit_then_stops(robot):
    assert robot.post("/api/drive", {"left": 50, "right": -50, "seconds": 1}) == 200
    time.sleep(0.8)  # longer than the Pico would go without repeats
    duties = robot.duties()
    assert duties[2] > 0 and duties[3] == 0
    assert duties[4] == 0 and duties[5] > 0
    time.sleep(0.5)
    assert not robot.moving()


def test_stop(robot):
    robot.post("/api/drive", {"left": 50, "right": 50, "seconds": 5})
    time.sleep(0.3)
    assert robot.moving()
    assert robot.post("/api/stop", {}) == 200
    time.sleep(0.1)
    assert not robot.moving()


def test_status(robot):
    time.sleep(0.4)
    status = json.loads(robot.get("/api/status"))
    assert status["connected"] and status["battery_volts"] == 7.2


def test_motors_stop_when_the_server_is_killed(robot):
    robot.post("/api/drive", {"left": 50, "right": 50, "seconds": 5})
    time.sleep(0.3)
    robot.server.kill()
    time.sleep(0.8)
    assert not robot.moving()


def test_motors_stop_when_the_server_is_asked_to_exit(robot):
    robot.post("/api/drive", {"left": 50, "right": 50, "seconds": 5})
    time.sleep(0.3)
    robot.server.send_signal(signal.SIGTERM)
    assert robot.server.wait(3) == 0
    time.sleep(0.1)
    assert not robot.moving()


def test_reports_a_missing_pico(robot):
    robot.pico.kill()
    robot.pico.wait()
    assert robot.post("/api/drive", {"left": 50, "right": 50, "seconds": 1}) == 503


@pytest.mark.parametrize(
    "body",
    [{}, {"left": "50", "right": 50, "seconds": 1}, {"left": True, "right": 0, "seconds": 1},
     {"left": 500, "right": 0, "seconds": 1}, {"left": 50, "right": 50, "seconds": 60}, []],
)
def test_bad_requests_do_not_move_it(robot, body):
    assert robot.post("/api/drive", body) == 400
    assert not robot.moving()


def test_other_websites_cannot_drive_it(robot):
    body = {"left": 50, "right": 50, "seconds": 1}
    assert robot.post("/api/drive", body, "text/plain") == 415
    assert not robot.moving()
