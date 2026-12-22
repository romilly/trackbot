"""Pins and limits for the Trackbot motor controller. Change them here."""

# GPIO numbers of the two MDD3A inputs for each motor: (A, B).
LEFT_PINS = (2, 3)
RIGHT_PINS = (4, 5)

# Set to True if that track runs backwards when told to go forwards.
LEFT_REVERSED = False
RIGHT_REVERSED = False

PWM_HZ = 20_000  # the MDD3A accepts up to 20 kHz

# Stop if the Pi sends no drive command for this long.
COMMAND_TIMEOUT_MS = 500

# Fastest change of speed, in percent per second.
RAMP_PERCENT_PER_S = 200

# Motor battery (6 NiMH cells), measured through a 22k / 10k divider.
BATTERY_PIN = 26
DIVIDER_TOP_OHMS = 22_000
DIVIDER_BOTTOM_OHMS = 10_000
BATTERY_EMPTY_MV = 6000  # 1.0 V per cell
BATTERY_ABSENT_MV = 3000  # below this, assume it is switched off or not wired
BATTERY_EMPTY_FOR_MS = 2000  # ignore brief dips when the motors start

# Resets the Pico if the program hangs. Leave False while developing, because
# it also resets the Pico a few seconds after you stop the program to use the
# REPL. Set to True before driving on the floor.
USE_WATCHDOG = False
WATCHDOG_MS = 2000

LOOP_MS = 10
