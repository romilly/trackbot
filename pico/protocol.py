"""Text commands from the Pi, one per line:

D <left> <right>   drive; speeds are whole percentages from -100 to 100
S                  stop now
?                  report status

Replies are "OK", "ERR <reason>" or
"STATUS <state> <left> <right> <battery millivolts>".
"""

MAX_LINE = 32


class LineReader:
    """Builds lines from single characters. Overlong lines are dropped whole."""

    def __init__(self):
        self._chars = []
        self._too_long = False

    def feed(self, char):
        """Returns a complete line, or None."""
        if char in "\r\n":
            line = "" if self._too_long else "".join(self._chars).strip()
            self._chars = []
            self._too_long = False
            return line or None
        if len(self._chars) >= MAX_LINE:
            self._too_long = True
        else:
            self._chars.append(char)
        return None


def handle(line, drive, battery_mv):
    """Carry out one command and return the reply."""
    words = line.split()
    if words == ["S"]:
        drive.stop()
        return "OK"
    if words == ["?"]:
        left, right = drive.speeds
        return "STATUS {} {} {} {}".format(drive.state, left, right, battery_mv)
    if len(words) == 3 and words[0] == "D":
        try:
            left, right = int(words[1]), int(words[2])
        except ValueError:
            return "ERR speeds must be whole numbers"
        if not (-100 <= left <= 100 and -100 <= right <= 100):
            return "ERR speeds must be from -100 to 100"
        if not drive.command(left, right):
            return "ERR battery empty"
        return "OK"
    return "ERR unknown command"
