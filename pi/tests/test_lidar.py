import pytest
from lidar_packets import packet

from lidar import PacketReader, crc8

# The example in LDRobot's LD19 manual, which uses the same format.
EXAMPLE = bytes.fromhex(
    "542C6808AB7EE000E4DC00E2D900E5D500E3D300E4D000E9CD"
    "00E4CA00E2C700E9C500E5C200E5C000E5BE823A1A50"
)


def test_manufacturers_example():
    assert crc8(EXAMPLE[:-1]) == EXAMPLE[-1]
    points = PacketReader().feed(EXAMPLE)
    assert [mm for _, mm in points] == [
        224, 220, 217, 213, 211, 208, 205, 202, 199, 197, 194, 192
    ]
    assert points[0][0] == pytest.approx(324.27)
    assert points[-1][0] == pytest.approx(334.70)


def test_packet_split_into_single_bytes():
    reader = PacketReader()
    points = [p for byte in EXAMPLE for p in reader.feed(bytes([byte]))]
    assert len(points) == 12


def test_recovers_from_rubbish_and_damage():
    damaged = bytearray(EXAMPLE)
    damaged[10] ^= 1
    data = b"\x54\x2c\x00\x54" + EXAMPLE + bytes(damaged) + EXAMPLE
    assert len(PacketReader().feed(data)) == 24


def test_angles_wrap_past_360():
    angles = [a for a, _ in PacketReader().feed(packet(356, [500] * 12))]
    assert angles[0] == pytest.approx(356)
    assert angles[-1] == pytest.approx(4.8)
