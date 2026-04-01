"""Servo motor controller for food dispensing gate."""

import time
import sys


class ServoController:
    """Controls a servo motor to open/close the food dispensing gate.

    Uses RPi.GPIO on Raspberry Pi, falls back to mock on other platforms.
    """

    def __init__(self, config):
        hw_cfg = config.get("hardware")
        self.servo_pin = hw_cfg["servo_pin"]
        self.mock = False

        try:
            import RPi.GPIO as GPIO
            self.GPIO = GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.servo_pin, GPIO.OUT)
            self.pwm = GPIO.PWM(self.servo_pin, 50)  # 50Hz
            self.pwm.start(0)
        except (ImportError, RuntimeError):
            self.mock = True
            print("[Hardware] Running in mock mode (no GPIO available)")

    def open_gate(self, duration: float):
        """Open the food gate for the specified duration in seconds."""
        if self.mock:
            print(f"[Mock] Dispensing for {duration:.1f}s")
            time.sleep(min(duration, 1.0))  # Shortened sleep in mock
            return

        self._set_angle(90)   # Open
        time.sleep(duration)
        self._set_angle(0)    # Close
        time.sleep(0.5)

    def _set_angle(self, angle: int):
        """Set servo to a specific angle (0-180)."""
        duty = 2 + (angle / 18)
        self.pwm.ChangeDutyCycle(duty)
        time.sleep(0.3)
        self.pwm.ChangeDutyCycle(0)

    def cleanup(self):
        if not self.mock:
            self.pwm.stop()
            self.GPIO.cleanup(self.servo_pin)
