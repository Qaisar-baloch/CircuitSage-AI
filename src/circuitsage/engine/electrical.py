"""Small, validated electrical calculations used by deterministic workflows."""

from math import isfinite


def _positive_finite(name: str, value: float) -> float:
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    return value


def ohms_law_voltage(current_a: float, resistance_ohm: float) -> float:
    return _positive_finite("current_a", current_a) * _positive_finite("resistance_ohm", resistance_ohm)


def ohms_law_current(voltage_v: float, resistance_ohm: float) -> float:
    return _positive_finite("voltage_v", voltage_v) / _positive_finite("resistance_ohm", resistance_ohm)


def electrical_power(voltage_v: float, current_a: float) -> float:
    return _positive_finite("voltage_v", voltage_v) * _positive_finite("current_a", current_a)


def series_resistance(*resistances_ohm: float) -> float:
    if not resistances_ohm:
        raise ValueError("at least one resistance is required")
    return sum(_positive_finite("resistance_ohm", item) for item in resistances_ohm)
