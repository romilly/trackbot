"""Makes LD06 packets for the tests."""

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from lidar import crc8  # noqa: E402

STEP = 0.8  # degrees between points


def packet(start, distances):
    end = (start + STEP * 11) % 360
    points = b"".join(struct.pack("<HB", round(d), 200) for d in distances)
    data = (
        struct.pack("<2BHH", 0x54, 0x2C, 3600, round(start * 100))
        + points
        + struct.pack("<HH", round(end * 100) % 36000, 0)
    )
    return data + bytes([crc8(data)])


def rotation(distance_at):
    """One full turn, with distance_at(degrees) giving each distance."""
    data = b""
    for i in range(38):
        start = i * 12 * STEP % 360
        data += packet(start, [distance_at((start + j * STEP) % 360) for j in range(12)])
    return data
