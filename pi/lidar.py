"""Reads distances from an LDRobot LD06 Lidar."""

import struct
import threading

import serial

BAUD = 230400
HEADER = b"\x54\x2c"
PACKET_SIZE = 47
POINTS = 12
RETRY_S = 1


def _crc_table():
    table = []
    for value in range(256):
        for _ in range(8):
            value = (value << 1) ^ (0x14D if value & 0x80 else 0)
        table.append(value)
    return table


_CRC = _crc_table()


def crc8(data):
    crc = 0
    for byte in data:
        crc = _CRC[crc ^ byte]
    return crc


def decode(packet):
    """Returns [(degrees clockwise from the front, millimetres)].

    A distance of 0 means the Lidar saw nothing in that direction.
    """
    fields = struct.unpack("<2xHH" + "HB" * POINTS + "HHB", packet)
    start, distances, end = fields[1], fields[2:26:2], fields[26]
    step = ((end - start) % 36000) / (POINTS - 1)
    return [
        (((start + i * step) / 100) % 360, distance)
        for i, distance in enumerate(distances)
    ]


class PacketReader:
    """Finds valid packets in a stream of bytes."""

    def __init__(self):
        self._buffer = bytearray()

    def feed(self, data):
        """Returns the points from any packets completed by this data."""
        self._buffer += data
        points = []
        while True:
            start = self._buffer.find(HEADER)
            if start < 0:
                # Keep a last byte that might be the start of a header.
                del self._buffer[: max(0, len(self._buffer) - 1)]
                return points
            del self._buffer[:start]
            if len(self._buffer) < PACKET_SIZE:
                return points
            packet = bytes(self._buffer[:PACKET_SIZE])
            if crc8(packet[:-1]) == packet[-1]:
                points += decode(packet)
                del self._buffer[:PACKET_SIZE]
            else:
                del self._buffer[:1]  # not really a header; look again


class Lidar:
    """Reads the Lidar in the background and passes on each batch of points."""

    def __init__(self, port, on_points):
        self._port = port
        self._on_points = on_points
        self._closing = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def close(self):
        self._closing.set()
        self._thread.join()

    def _run(self):
        while not self._closing.is_set():
            try:
                with serial.Serial(self._port, BAUD, timeout=0.1) as port:
                    self._read(port)
            except (OSError, serial.SerialException):
                self._closing.wait(RETRY_S)

    def _read(self, port):
        reader = PacketReader()
        while not self._closing.is_set():
            points = reader.feed(port.read(max(PACKET_SIZE, port.in_waiting)))
            if points:
                self._on_points(points)
