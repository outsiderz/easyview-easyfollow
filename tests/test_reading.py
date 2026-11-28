"""Regression tests for data interpretation without Home Assistant."""
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "custom_components/easyview/reading.py"
spec = importlib.util.spec_from_file_location("reading", path)
reading = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reading)


class ReadingTests(unittest.TestCase):
    def test_invalid_glucose_is_not_zero(self):
        for invalid in (None, "", "bad", False, -1, 0, "NaN", "inf", []):
            with self.subTest(invalid=invalid):
                self.assertIsNone(reading.glucose_value({"glucose": invalid}))
        self.assertIsNone(reading.glucose_value({}))
        self.assertEqual(reading.glucose_value({"glucose": "5.5"}), 5.5)

    def test_patient_identity_survives_reordering(self):
        a = {"username": "a", "sensor_status": {"glucose": 5.5}}
        b = {"username": "b", "sensor_status": {"glucose": 7.0}}
        self.assertEqual(reading.patient_status([b, a], "a"), a["sensor_status"])
        self.assertIsNone(reading.patient_status([b], "a"))

    def test_invalid_timestamp(self):
        for invalid in (None, "bad", 0, -1, "inf", 1e100):
            self.assertIsNone(reading.reading_time(invalid))
        self.assertEqual(reading.reading_time("1700000000").timestamp(), 1700000000)
