# Driving Trackbot over the network

A small server for the Raspberry Pi 5. It serves a page with driving buttons to
any phone or computer on the local network, and passes commands to the
[Pico](../pico/README.md) over USB. With an LD06 Lidar, it also stops for
obstacles. It has been tested with a simulated Pico and Lidar, but not yet on a
real Pi or robot.

## Run

On the Pi, from this directory:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python server.py

Then open `http://<name of the Pi>.local:8000`. The Pico is found automatically.
Use `--pico /dev/ttyACM0` to choose the port.

There is no password, so anyone on the same network can drive the robot. Only
run it on a network you trust, and never forward the port to the internet.

## How it stops

| If this happens | The robot stops within |
| --- | --- |
| You let go of the button | One network round trip |
| The page closes or the Wi-Fi drops | About half a second |
| The server or the Pi crashes | Half a second, because the Pico stops by itself |

## Stopping for obstacles

1. Wire the LD06 to the Pi's serial pins, add `dtparam=uart0=on` to
   `/boot/firmware/config.txt`, turn off the serial login shell in
   `raspi-config`, and restart the Pi.
2. Measure the robot and set the values in `robot_config.py`. The ones there now
   are guesses.
3. Start the server with the Lidar:

       .venv/bin/python server.py --lidar /dev/ttyAMA0

The robot then refuses to move towards anything within 20 cm, in front or
behind, or to turn where its corners might hit something. You can still drive it
away from an obstacle. If the Lidar stops sending data, the robot won't move at
all. Without `--lidar`, obstacles are ignored, and the page says so.

Before relying on it, hold a box in front of the robot with its tracks off the
ground. Check that forwards is refused and back is allowed, then try behind it.

**What it can't see:** the Lidar only sees things at its own height. It misses
low objects, table edges and stairs, and may miss glass and very dark surfaces.
Don't rely on it on a table.

## JSON interface

| Request | Body |
| --- | --- |
| `POST /api/drive` | `{"left": 40, "right": 40, "seconds": 1}` |
| `POST /api/stop` | `{}` |
| `GET /api/status` | |

Speeds are percentages from -100 to 100. `seconds` can be up to 5. Every drive
command has a time limit, so a slow or forgetful client can't leave the robot
running. A move that is blocked by an obstacle returns status 409. Set the content type to `application/json`:

    curl -H 'Content-Type: application/json' \
         -d '{"left": 40, "right": 40, "seconds": 1}' \
         http://trackbot.local:8000/api/drive

## Adding other ways to drive

`rover.py` knows nothing about web pages. A
[Device Connect](https://github.com/arm/device-connect) driver could offer the
same `drive`, `stop` and `status` calls to an AI agent. Run it in the same
process, because only one program at a time should use the Pico's serial port.

## Tests

From the top of the repository:

    pip install pytest pyserial
    pytest pi/tests pico/tests

The tests in `test_server.py` need desktop MicroPython, and are skipped without
it.
