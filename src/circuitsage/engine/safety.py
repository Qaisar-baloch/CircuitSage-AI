"""Conservative safety gate. It runs before any diagnostic interpretation."""

from circuitsage.contracts import DiagnosticCase, SafetyFinding, Severity


def assess_safety(case: DiagnosticCase) -> tuple[SafetyFinding, ...]:
    findings: list[SafetyFinding] = []
    if case.battery_swollen:
        findings.append(SafetyFinding(
            code="swollen_battery", severity=Severity.STOP,
            message="A swollen battery can ignite or rupture.",
            action="Stop using or charging the device. Do not press, puncture, or remove the battery; seek qualified service.",
        ))
    if case.smoke_or_burning_smell:
        findings.append(SafetyFinding(
            code="smoke_or_burning", severity=Severity.STOP,
            message="Smoke or a burning smell may indicate an active electrical fault.",
            action="Stop work and keep clear. Disconnect power only if it is safe to do so; contact emergency services if there is a fire.",
        ))
    if case.unusually_hot:
        findings.append(SafetyFinding(
            code="unusual_heat", severity=Severity.STOP,
            message="Unusual heat can precede battery failure or burns.",
            action="Stop use and charging. Allow the device to cool in a clear, nonflammable area; do not handle a damaged battery.",
        ))
    if case.liquid_exposure:
        findings.append(SafetyFinding(
            code="liquid_exposure", severity=Severity.STOP,
            message="Energized wet electronics can cause shock, short circuits, or further damage.",
            action="Do not power or charge it. Do not open it if that requires handling energized equipment; seek qualified service.",
        ))
    if case.mains_voltage_involved:
        findings.append(SafetyFinding(
            code="mains_voltage", severity=Severity.STOP,
            message="Mains voltage can cause fatal electric shock.",
            action="Do not perform live measurements or open energized equipment. Refer work to a qualified professional.",
        ))
    if case.shock_reported:
        findings.append(SafetyFinding(
            code="shock_reported", severity=Severity.STOP,
            message="An electric shock has been reported.",
            action="Stop handling the equipment and seek qualified service. If anyone is injured, contact emergency services.",
        ))
    if case.exposed_conductor:
        findings.append(SafetyFinding(
            code="exposed_conductor", severity=Severity.STOP,
            message="Exposed conductors may be energized.",
            action="Keep clear and do not touch the equipment. Have a qualified professional make it safe.",
        ))
    return tuple(findings)
