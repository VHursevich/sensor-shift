import unittest
from cusum import alarms


class Shifts(unittest.TestCase):
    def test_change(self):
        self.assertEqual(
            list(alarms([1] * 4 + [-1] * 4, center=0, slack=0.25, limit=3)),
            [(3, "high"), (7, "low")],
        )

    def test_noise(self):
        self.assertEqual(list(alarms([1, -1] * 200, center=0, slack=0.2, limit=2)), [])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            list(alarms([float("nan")], center=1, slack=0, limit=1))
