"""Sends commands to the Pico over USB serial and reads its replies."""

from collections import namedtuple

import serial
from serial.tools import list_ports

RASPBERRY_PI_USB_VENDOR = 0x2E8A

PicoStatus = namedtuple("PicoStatus", "state left right battery_mv")


class PicoError(Exception):
    """The Pico is missing, silent, or refused a command."""


def find_port():
    for port in list_ports.comports():
        if port.vid == RASPBERRY_PI_USB_VENDOR:
            return port.device
    raise PicoError("no Pico found on USB")


class PicoLink:
    """Reopens the port by itself if the Pico is unplugged and returns."""

    def __init__(self, port=None, timeout_s=0.3):
        self._port = port
        self._timeout_s = timeout_s
        self._serial = None

    def drive(self, left, right):
        self._ask("D {} {}".format(left, right))

    def stop(self):
        self._ask("S")

    def status(self):
        words = self._ask("?").split()
        try:
            name, state, left, right, battery_mv = words
            if name == "STATUS":
                return PicoStatus(state, int(left), int(right), int(battery_mv))
        except ValueError:
            pass
        raise PicoError("unexpected reply from the Pico: " + " ".join(words))

    def close(self):
        if self._serial:
            self._serial.close()
            self._serial = None

    def _ask(self, line):
        try:
            if not self._serial:
                self._serial = serial.Serial(
                    self._port or find_port(),
                    115200,
                    timeout=self._timeout_s,
                    write_timeout=self._timeout_s,
                )
            self._serial.reset_input_buffer()  # drop any late reply
            self._serial.write(line.encode() + b"\n")
            reply = self._serial.readline().decode(errors="replace").strip()
        except (OSError, serial.SerialException) as error:
            self.close()
            raise PicoError("lost the Pico: {}".format(error)) from error
        if not reply:
            self.close()
            raise PicoError("no reply from the Pico")
        if reply.startswith("ERR"):
            raise PicoError(reply[4:])
        return reply
