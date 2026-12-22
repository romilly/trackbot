"""Runs each motor slowly in turn, to check the wiring. Needs pyserial.

Lift the tracks off the ground first, then:

    python3 tools/bench_test.py /dev/ttyACM0
"""

import sys
import time

import serial

STEPS = [
    ("left forwards", 30, 0),
    ("left backwards", -30, 0),
    ("right forwards", 0, 30),
    ("right backwards", 0, -30),
]


def ask(port, line):
    port.write(line.encode() + b"\n")
    reply = port.readline().decode().strip()
    if not reply:
        sys.exit("No reply. Is main.py running on the Pico?")
    if reply.startswith("ERR"):
        sys.exit(reply)
    return reply


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with serial.Serial(sys.argv[1], 115200, timeout=1) as port:
        port.reset_input_buffer()
        try:
            for name, left, right in STEPS:
                print(name)
                for _ in range(10):
                    ask(port, "D {} {}".format(left, right))
                    time.sleep(0.2)
                ask(port, "S")
                time.sleep(0.5)
            print("Now checking the automatic stop: the left track should stop by itself")
            ask(port, "D 30 0")
            time.sleep(1)
            print(ask(port, "?"))
        finally:
            port.write(b"S\n")


if __name__ == "__main__":
    main()
