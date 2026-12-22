"""Serves the driving page and a small JSON interface on the local network.

    python3 server.py [--port 8000] [--host 0.0.0.0] [--pico /dev/ttyACM0]
                       [--lidar /dev/ttyAMA0]
"""

import argparse
import json
import signal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from lidar import Lidar
from obstacles import ObstacleGuard
from pico_link import PicoError, PicoLink
from rover import Blocked, Rover

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 1000


class Handler(BaseHTTPRequestHandler):
    rover = None  # set by make_server
    timeout = 10

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/status":
            self._send_json(200, self.rover.status())
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        # Browsers won't send this type to another site without permission, so
        # insisting on it stops other web pages from driving the robot.
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "send application/json"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 <= length <= MAX_BODY:
                raise ValueError("request too large")
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("expected a JSON object")
            if self.path == "/api/drive":
                self.rover.drive(
                    number(body, "left"), number(body, "right"), number(body, "seconds")
                )
            elif self.path == "/api/stop":
                self.rover.stop()
            else:
                self._send_json(404, {"error": "not found"})
                return
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except Blocked as error:
            self._send_json(409, {"error": str(error)})
        except PicoError as error:
            self._send_json(503, {"error": str(error)})
        else:
            self._send_json(200, {"ok": True})

    def _send_json(self, code, value):
        self._send(code, json.dumps(value).encode(), "application/json")

    def _send(self, code, content, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        try:
            self.end_headers()
            self.wfile.write(content)
        except ConnectionError:
            pass  # the page was closed before the reply

    def log_request(self, code="-", size="-"):
        pass  # driving sends several requests a second


def number(body, name):
    value = body.get(name)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + " must be a number")
    return value


def make_server(rover, host, port):
    handler = type("RoverHandler", (Handler,), {"rover": rover})
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server


def main():
    parser = argparse.ArgumentParser(description="Drive Trackbot over the network")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--pico", help="serial port; found automatically if omitted")
    parser.add_argument(
        "--lidar", help="serial port of the LD06; without it, obstacles are ignored"
    )
    args = parser.parse_args()

    guard = lidar = None
    if args.lidar:
        guard = ObstacleGuard()
        lidar = Lidar(args.lidar, guard.add_points)
        lidar.start()
    rover = Rover(PicoLink(args.pico), guard)
    server = make_server(rover, args.host, args.port)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    rover.start()
    print("Trackbot is on port {}".format(server.server_port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        rover.close()
        if lidar:
            lidar.close()
        server.server_close()


if __name__ == "__main__":
    main()
