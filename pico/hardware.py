"""The parts that touch the Pico's pins."""

from machine import ADC, PWM, Pin

FULL_DUTY = 65535


class Motor:
    """One motor on a Cytron MDD3A. A high drives forwards, B high drives
    backwards, and both low brakes."""

    def __init__(self, pins, pwm_hz, reversed_=False):
        a, b = pins
        if reversed_:
            a, b = b, a
        self._forward = PWM(Pin(a), freq=pwm_hz, duty_u16=0)
        self._backward = PWM(Pin(b), freq=pwm_hz, duty_u16=0)

    def set_speed(self, percent):
        duty = int(min(abs(percent), 100) * FULL_DUTY / 100)
        # Turn one side off before turning the other on.
        if percent >= 0:
            self._backward.duty_u16(0)
            self._forward.duty_u16(duty)
        else:
            self._forward.duty_u16(0)
            self._backward.duty_u16(duty)

    def brake(self):
        self._forward.duty_u16(0)
        self._backward.duty_u16(0)


class Battery:
    def __init__(self, pin, top_ohms, bottom_ohms):
        self._adc = ADC(Pin(pin))
        self._full_scale_mv = 3300 * (top_ohms + bottom_ohms) / bottom_ohms

    def millivolts(self):
        return round(self._adc.read_u16() * self._full_scale_mv / 65535)
