"""Proximity sensor interface to detect cat approach."""

import time


class ProximitySensor:
    """IR/Ultrasonic proximity sensor to trigger cat detection.

    Uses RPi.GPIO on Raspberry Pi, falls back to mock mode.
    """

    def __init__(self, config):
        hw_cfg = config.get("hardware")
        self.sensor_pin = hw_cfg["sensor_pin"]
        self.trigger_distance = hw_cfg["sensor_trigger_distance"]
        self.mock = False

        try:
            import RPi.GPIO as GPIO
            self.GPIO = GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.sensor_pin, GPIO.IN)
        except (ImportError, RuntimeError):
            self.mock = True

    def is_triggered(self) -> bool:
        """Check if something is within trigger distance."""
        if self.mock:
            return True  # Always triggered in mock mode for testing

        return self.GPIO.input(self.sensor_pin) == self.GPIO.HIGH

    def wait_for_trigger(self, timeout: float = None) -> bool:
        """Block until sensor is triggered or timeout."""
        start = time.time()
        while True:
            if self.is_triggered():
                return True
            if timeout and (time.time() - start) > timeout:
                return False
            time.sleep(0.1)

    def cleanup(self):
        if not self.mock:
            self.GPIO.cleanup(self.sensor_pin)
