import math
import unittest

from circuitsage.engine.electrical import (
    electrical_power, ohms_law_current, ohms_law_voltage, series_resistance,
)


class ElectricalTests(unittest.TestCase):
    def test_ohms_law_and_power(self):
        self.assertTrue(math.isclose(ohms_law_voltage(0.02, 100), 2))
        self.assertTrue(math.isclose(ohms_law_current(5, 250), 0.02))
        self.assertTrue(math.isclose(electrical_power(12, 0.5), 6))

    def test_invalid_measurements_rejected(self):
        for value in [0, -1, float("inf"), float("nan")]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                ohms_law_voltage(value, 10)

    def test_series_resistance_requires_at_least_one_value(self):
        with self.assertRaises(ValueError):
            series_resistance()
        self.assertEqual(series_resistance(10, 22, 68), 100)


if __name__ == "__main__":
    unittest.main()
