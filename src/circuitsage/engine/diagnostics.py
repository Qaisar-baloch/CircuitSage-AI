"""Rule-based symptom routing. Outputs are explicitly unverified hypotheses."""

from math import isfinite

from circuitsage.contracts import DiagnosticCase, DiagnosticHypothesis, DiagnosticResult
from circuitsage.engine.safety import assess_safety


RULES: dict[str, tuple[str, str]] = {
    "no_video": ("video_signal", "Record whether the monitor showed a message or its own menu."),
    "no_power": ("power_path", "Check the external power source and connector path."),
    "boot_failure": ("startup_or_connection", "The board may have a startup or USB connection issue. Was it previously detected by the computer? Record any existing boot messages."),
    "usb_missing": ("usb_detection", "A cable, driver or board interface issue is possible. Was a serial port previously listed?"),
    "overheating": ("thermal_path", "Inspect for blocked ventilation or abnormal load after safety review."),
    "intermittent_power": ("connection_path", "Inspect accessible, de-energized connectors for looseness or damage."),
    "rapid_battery_drain": ("battery_or_load", "Compare battery condition and idle current against device specifications."),
}


def diagnose(case: DiagnosticCase) -> DiagnosticResult:
    safety = assess_safety(case)
    # A stop condition suppresses all repair hypotheses and measurements.
    if any(item.severity.value == "stop" for item in safety):
        return DiagnosticResult(case_id=case.case_id, safety_findings=safety, hypotheses=())

    hypotheses = tuple(
        DiagnosticHypothesis(code=code, title=code.replace("_", " ").title(), rationale=rationale)
        for symptom in case.symptoms
        if symptom.observed and (rule := RULES.get(symptom.code))
        for code, rationale in (rule,)
    )
    calculations: dict[str, float] = {}
    if case.voltage_v is not None and case.current_a is not None:
        if not isfinite(case.voltage_v) or not isfinite(case.current_a):
            raise ValueError("voltage and current measurements must be finite")
        if case.voltage_v < 0 or case.current_a < 0:
            raise ValueError("voltage and current measurements cannot be negative")
        calculations["power_w"] = case.voltage_v * case.current_a
    return DiagnosticResult(
        case_id=case.case_id,
        safety_findings=safety,
        hypotheses=hypotheses,
        calculations=calculations,
    )
