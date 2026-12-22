# Trackbot motor controller

MicroPython for a Raspberry Pi Pico that drives Trackbot's two motors through a
Cytron MDD3A. A Raspberry Pi sends it commands over USB. It has been tested on a
computer with simulated pins, but not yet on a real Pico or robot.

## Wiring

| Pico | Connects to |
| --- | --- |
| GP2, GP3 | MDD3A M1A, M1B (left motor) |
| GP4, GP5 | MDD3A M2A, M2B (right motor) |
| GP26 | Motor battery + through 22 kΩ, and 10 kΩ to ground |
| GND | MDD3A GND |

Fit a 10 kΩ resistor from each of GP2 to GP5 to ground, so the motors stay off
while the Pico starts. Pins and limits are in `config.py`.

## Install

Put MicroPython on the Pico, then from this directory:

    pip install mpremote
    mpremote cp config.py drive.py protocol.py hardware.py main.py :
    mpremote reset

## Commands

One per line.

| Command | Meaning |
| --- | --- |
| `D 40 -40` | Drive: left and right speeds, from -100 to 100 percent |
| `S` | Stop now |
| `?` | Status: state, left speed, right speed, battery in millivolts |

Send `D` at least twice a second, and preferably five times. The motors stop
500 ms after the last one.

The motors also stop if the battery stays below 6.0 V for 2 seconds. They then
stay off until the Pico is restarted.

## First test

With the tracks off the ground, close any other program using the port and run
this from the top of the repository on the Pi or your computer:

    pip install pyserial
    python3 tools/bench_test.py /dev/ttyACM0

If a track runs the wrong way, change `LEFT_REVERSED` or `RIGHT_REVERSED` in
`config.py`. If the wrong track moves, swap `LEFT_PINS` and `RIGHT_PINS`.

Before driving on the floor, set `USE_WATCHDOG = True` in `config.py`, so that
the Pico resets if the program ever hangs.

## Tests

    pip install pytest
    pytest pico/tests

Run this from the top of the repository. The tests in `test_main.py` also need
desktop MicroPython, and are skipped without it.
