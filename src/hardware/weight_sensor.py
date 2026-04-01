"""Weight sensor interfaces for HX711 load cells.

Three independent sensors:
1. Bowl scale — measures food remaining in the bowl
2. Platform scale — weighs the cat when it steps on the feeder
3. Hopper scale — monitors food supply level in the storage container
"""

import time


class WeightSensor:
    """Generic HX711 load cell interface. One instance per sensor."""

    def __init__(self, data_pin: int, clock_pin: int, calibration_factor: float = 1.0):
        self.data_pin = data_pin
        self.clock_pin = clock_pin
        self.calibration_factor = calibration_factor
        self.mock = False
        self._tare_offset = 0.0
        self._mock_weight = 0.0

        try:
            import RPi.GPIO as GPIO
            self.GPIO = GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(data_pin, GPIO.IN)
            GPIO.setup(clock_pin, GPIO.OUT)
        except (ImportError, RuntimeError):
            self.mock = True

    def read_raw(self) -> float:
        """Read raw value from HX711."""
        if self.mock:
            return self._mock_weight

        # HX711 24-bit read protocol
        self.GPIO.output(self.clock_pin, False)
        while self.GPIO.input(self.data_pin):
            pass

        value = 0
        for _ in range(24):
            self.GPIO.output(self.clock_pin, True)
            value = (value << 1) | self.GPIO.input(self.data_pin)
            self.GPIO.output(self.clock_pin, False)

        # 25th pulse: set gain to 128
        self.GPIO.output(self.clock_pin, True)
        self.GPIO.output(self.clock_pin, False)

        if value & 0x800000:
            value -= 0x1000000

        return value

    def read_grams(self, samples: int = 5) -> float:
        """Read weight in grams, averaged over multiple samples."""
        readings = [self.read_raw() for _ in range(samples)]
        avg = sum(readings) / len(readings)
        return (avg - self._tare_offset) * self.calibration_factor

    def tare(self, samples: int = 10):
        """Zero the scale (tare)."""
        readings = [self.read_raw() for _ in range(samples)]
        self._tare_offset = sum(readings) / len(readings)

    def set_mock_weight(self, grams: float):
        """Set simulated weight for testing without hardware."""
        self._mock_weight = grams

    def cleanup(self):
        if not self.mock:
            self.GPIO.cleanup([self.data_pin, self.clock_pin])


class BowlScale:
    """Measures food weight in the bowl."""

    def __init__(self, config):
        weight_cfg = config.get("weight_sensors")["bowl"]
        self.sensor = WeightSensor(
            data_pin=weight_cfg["data_pin"],
            clock_pin=weight_cfg["clock_pin"],
            calibration_factor=weight_cfg.get("calibration_factor", 0.001),
        )
        self.empty_bowl_weight = weight_cfg.get("empty_bowl_grams", 0)

    def get_food_weight(self) -> float:
        """Get weight of food currently in the bowl (excluding bowl weight)."""
        total = self.sensor.read_grams()
        return max(0, total - self.empty_bowl_weight)

    def get_consumed(self, dispensed: float) -> float:
        """Calculate how much food was consumed (dispensed - remaining)."""
        remaining = self.get_food_weight()
        return max(0, dispensed - remaining)

    def is_empty(self, threshold: float = 2.0) -> bool:
        """Check if bowl is effectively empty."""
        return self.get_food_weight() < threshold

    def tare(self):
        self.sensor.tare()

    def cleanup(self):
        self.sensor.cleanup()


class PlatformScale:
    """Weighs the cat when it steps on the feeder platform."""

    def __init__(self, config):
        weight_cfg = config.get("weight_sensors")["platform"]
        self.sensor = WeightSensor(
            data_pin=weight_cfg["data_pin"],
            clock_pin=weight_cfg["clock_pin"],
            calibration_factor=weight_cfg.get("calibration_factor", 0.001),
        )
        self.min_cat_weight = weight_cfg.get("min_cat_weight_kg", 1.5)
        self.max_cat_weight = weight_cfg.get("max_cat_weight_kg", 12.0)
        self.stable_readings = weight_cfg.get("stable_readings", 5)
        self.stable_tolerance = weight_cfg.get("stable_tolerance_g", 50)

    def get_weight_kg(self) -> float:
        """Get current platform weight in kilograms."""
        return self.sensor.read_grams() / 1000.0

    def is_cat_present(self) -> bool:
        """Check if a cat-sized weight is on the platform."""
        kg = self.get_weight_kg()
        return self.min_cat_weight <= kg <= self.max_cat_weight

    def get_stable_weight_kg(self) -> float | None:
        """Wait for a stable reading (cat standing still). Returns None if unstable."""
        readings = []
        for _ in range(self.stable_readings):
            readings.append(self.sensor.read_grams())
            time.sleep(0.2)

        avg = sum(readings) / len(readings)
        if all(abs(r - avg) < self.stable_tolerance for r in readings):
            return avg / 1000.0
        return None

    def tare(self):
        self.sensor.tare()

    def cleanup(self):
        self.sensor.cleanup()


class HopperScale:
    """Monitors food supply level in the storage hopper."""

    def __init__(self, config):
        weight_cfg = config.get("weight_sensors")["hopper"]
        self.sensor = WeightSensor(
            data_pin=weight_cfg["data_pin"],
            clock_pin=weight_cfg["clock_pin"],
            calibration_factor=weight_cfg.get("calibration_factor", 0.001),
        )
        self.capacity_grams = weight_cfg.get("capacity_grams", 2000)
        self.low_threshold_pct = weight_cfg.get("low_threshold_pct", 15)
        self.empty_container_grams = weight_cfg.get("empty_container_grams", 0)

    def get_food_remaining(self) -> float:
        """Get grams of food remaining in the hopper."""
        total = self.sensor.read_grams()
        return max(0, total - self.empty_container_grams)

    def get_level_pct(self) -> float:
        """Get food level as a percentage of capacity."""
        remaining = self.get_food_remaining()
        if self.capacity_grams <= 0:
            return 0
        return min(100, (remaining / self.capacity_grams) * 100)

    def is_low(self) -> bool:
        """Check if food supply is below the low threshold."""
        return self.get_level_pct() < self.low_threshold_pct

    def is_empty(self, threshold: float = 10.0) -> bool:
        """Check if hopper is effectively empty."""
        return self.get_food_remaining() < threshold

    def tare(self):
        self.sensor.tare()

    def cleanup(self):
        self.sensor.cleanup()
