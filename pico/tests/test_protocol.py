import pytest

from protocol import LineReader, handle


class FakeDrive:
    state = "driving"
    speeds = (30, -30)

    def __init__(self, accepts=True):
        self.accepts = accepts
        self.calls = []

    def command(self, left, right):
        self.calls.append((left, right))
        return self.accepts

    def stop(self):
        self.calls.append("stop")


def read_all(text):
    reader = LineReader()
    return [line for line in map(reader.feed, text) if line]


def test_reads_lines_with_any_ending():
    assert read_all("D 1 2\r\nS\n\n?\r") == ["D 1 2", "S", "?"]


def test_overlong_line_is_dropped_whole():
    assert read_all("D 10 10" + " " * 50 + "\nS\n") == ["S"]


def test_drive():
    drive = FakeDrive()
    assert handle("D 50 -100", drive, 7200) == "OK"
    assert drive.calls == [(50, -100)]


def test_stop():
    drive = FakeDrive()
    assert handle("S", drive, 7200) == "OK"
    assert drive.calls == ["stop"]


def test_status():
    assert handle("?", FakeDrive(), 7200) == "STATUS driving 30 -30 7200"


@pytest.mark.parametrize(
    "line", ["D", "D 10", "D 10 20 30", "D x 10", "D 1.5 0", "D 101 0", "D 0 -101", "X", "S 1"]
)
def test_bad_commands_do_nothing(line):
    drive = FakeDrive()
    assert handle(line, drive, 7200).startswith("ERR ")
    assert drive.calls == []


def test_drive_refused_when_battery_empty():
    assert handle("D 10 10", FakeDrive(accepts=False), 5500) == "ERR battery empty"
