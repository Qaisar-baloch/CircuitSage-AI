import unittest

from pydantic import ValidationError

from circuitsage.contracts import (
    DEEP_PROFILES, DeviceCategory, DeviceProfile, DiagnosticCase,
    DiagnosticProfile, Symptom, UserMode,
)
from circuitsage.engine.diagnostics import diagnose
from circuitsage.engine.safety import assess_safety


def make_case(**kwargs):
    values = {
        "mode": UserMode.CONSUMER,
        "category": DeviceCategory.CONSUMER_ELECTRONICS,
        "profile": DiagnosticProfile.BASIC,
    }
    values.update(kwargs)
    return DiagnosticCase(**values)


class SafetyTests(unittest.TestCase):
    def test_swollen_battery_stops_and_suppresses_hypotheses(self):
        result = diagnose(make_case(battery_swollen=True))
        self.assertTrue(result.blocked)
        self.assertEqual(result.safety_findings[0].code, "swollen_battery")
        self.assertFalse(result.hypotheses)

    def test_all_safety_triggers_are_reported(self):
        findings = assess_safety(make_case(
            battery_swollen=True, smoke_or_burning_smell=True, unusually_hot=True,
            liquid_exposure=True, mains_voltage_involved=True,
            shock_reported=True, exposed_conductor=True,
        ))
        self.assertEqual({item.code for item in findings}, {
            "swollen_battery", "smoke_or_burning", "unusual_heat", "liquid_exposure",
            "mains_voltage", "shock_reported", "exposed_conductor",
        })

    def test_normal_case_routes_symptom_as_unverified_hypothesis(self):
        result = diagnose(make_case(symptoms=(Symptom(code="no_power", description="Does not turn on"),)))
        self.assertFalse(result.blocked)
        self.assertEqual(result.hypotheses[0].code, "power_path")
        self.assertFalse(result.hypotheses[0].verified)

    def test_gprd_device_categories_and_deep_profiles(self):
        self.assertEqual(len(DeviceCategory), 5)
        self.assertEqual(DEEP_PROFILES, {
            DeviceProfile.LOW_VOLTAGE_DC_DC_CONVERTER,
            DeviceProfile.ESP32_DEVELOPMENT_BOARD,
        })

    def test_device_profile_must_match_category_and_depth(self):
        with self.assertRaises(ValidationError):
            make_case(
                category=DeviceCategory.POWER_ELECTRONICS,
                device_profile=DeviceProfile.ESP32_DEVELOPMENT_BOARD,
                profile=DiagnosticProfile.DEEP,
            )

    def test_case_rejects_negative_or_nonfinite_measurements(self):
        for value in [-1, float("nan"), float("inf")]:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                make_case(voltage_v=value)


if __name__ == "__main__":
    unittest.main()
