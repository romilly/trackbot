"""Stands in for the Pico's machine module. Logs PWM changes to stderr."""

import sys


class Pin:
    def __init__(self, number):
        self.number = number


class PWM:
    def __init__(self, pin, freq, duty_u16):
        self._number = pin.number
        self._duty = None
        self.duty_u16(duty_u16)

    def duty_u16(self, duty):
        if duty != self._duty:
            self._duty = duty
            sys.stderr.write("{}={}\n".format(self._number, duty))


class ADC:
    def __init__(self, pin):
        pass

    def read_u16(self):
        return 44684  # 7.2 V through the 22k / 10k divider
