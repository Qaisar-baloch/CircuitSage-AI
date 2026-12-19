"""Typed, dependency-light contracts shared by the diagnostic services."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class UserMode(str, Enum):
    CONSUMER = "consumer"
    PROFESSIONAL = "professional"


class DeviceCategory(str, Enum):
    HOME_APPLIANCE = "home_appliance"
    ELECTRICAL_EQUIPMENT = "electrical_equipment"
    CONSUMER_ELECTRONICS = "consumer_electronics"
    POWER_ELECTRONICS = "power_electronics"
    EMBEDDED_SYSTEMS = "embedded_systems"


class DeviceProfile(str, Enum):
    WASHING_MACHINE = "washing_machine"
    FAN = "fan"
    LED_MONITOR = "led_monitor"
    LOW_VOLTAGE_DC_DC_CONVERTER = "low_voltage_dc_dc_converter"
    ESP32_DEVELOPMENT_BOARD = "esp32_development_board"


DEEP_PROFILES = frozenset({
    DeviceProfile.LOW_VOLTAGE_DC_DC_CONVERTER,
    DeviceProfile.ESP32_DEVELOPMENT_BOARD,
})


class DiagnosticProfile(str, Enum):
    BASIC = "basic"
    DEEP = "deep"


class Severity(str, Enum):
    INFO = "info"
    CAUTION = "caution"
    STOP = "stop"


PROFILE_CATEGORY = {
    DeviceProfile.WASHING_MACHINE: DeviceCategory.HOME_APPLIANCE,
    DeviceProfile.FAN: DeviceCategory.ELECTRICAL_EQUIPMENT,
    DeviceProfile.LED_MONITOR: DeviceCategory.CONSUMER_ELECTRONICS,
    DeviceProfile.LOW_VOLTAGE_DC_DC_CONVERTER: DeviceCategory.POWER_ELECTRONICS,
    DeviceProfile.ESP32_DEVELOPMENT_BOARD: DeviceCategory.EMBEDDED_SYSTEMS,
}


class ContractModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Symptom(ContractModel):
    code: str
    description: str
    observed: bool = True


class DiagnosticCase(ContractModel):
    mode: UserMode
    category: DeviceCategory
    profile: DiagnosticProfile
    device_profile: DeviceProfile | None = None
    model: str | None = None
    symptoms: tuple[Symptom, ...] = Field(default_factory=tuple)
    voltage_v: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    current_a: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    resistance_ohm: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    battery_swollen: bool = False
    smoke_or_burning_smell: bool = False
    unusually_hot: bool = False
    liquid_exposure: bool = False
    mains_voltage_involved: bool = False
    shock_reported: bool = False
    exposed_conductor: bool = False
    case_id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def profile_matches_category(self):
        if self.device_profile is not None:
            if PROFILE_CATEGORY[self.device_profile] != self.category:
                raise ValueError("device profile does not match the selected category")
            should_be_deep = self.device_profile in DEEP_PROFILES
            if (self.profile == DiagnosticProfile.DEEP) != should_be_deep:
                raise ValueError("diagnostic profile does not match the selected device profile")
        return self


class SafetyFinding(ContractModel):
    code: str
    severity: Severity
    message: str
    action: str


class DiagnosticHypothesis(ContractModel):
    code: str
    title: str
    rationale: str
    confidence: str = "low"
    verified: bool = False


class DiagnosticResult(ContractModel):
    case_id: str
    safety_findings: tuple[SafetyFinding, ...] = Field(default_factory=tuple)
    hypotheses: tuple[DiagnosticHypothesis, ...] = Field(default_factory=tuple)
    calculations: dict[str, float] = Field(default_factory=dict)
    sources: tuple[dict[str, Any], ...] = Field(default_factory=tuple)
    simulated: bool = False

    @property
    def blocked(self) -> bool:
        return any(item.severity == Severity.STOP for item in self.safety_findings)
