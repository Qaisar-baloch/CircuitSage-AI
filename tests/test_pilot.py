import unittest
from datetime import date
from circuitsage.pilot import *


class Pilot(unittest.TestCase):
    def test_exact(self):
        for device in D:
            self.assertIsNotNone(reference(device, SOURCES[device].model))
            self.assertIsNone(reference(device, SOURCES[device].model + "-other"))

    def test_quote(self):
        self.assertEqual(Quote(date.today(), 800, 2, 500, 0, 3000).compare(), (2100, 900))

    def test_partial(self):
        self.assertEqual(Quote(date.today(), 800, 2, 500, None, 3000).compare(), (None, None))

    def test_currency(self):
        with self.assertRaises(ValueError):
            Quote(date.today(), 1, 1, 1, 1, 1, "USD").compare()
