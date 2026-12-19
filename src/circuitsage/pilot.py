from dataclasses import dataclass
from datetime import date
from circuitsage.contracts import DeviceProfile as D


@dataclass(frozen=True)
class Reference:
    model: str
    section: str
    url: str
    note: str


SOURCES = {
    D.WASHING_MACHINE: Reference("WA10CK4545BYRT", "Samsung Pakistan • Manuals & Downloads",
        "https://www.samsung.com/pk/support/model/WA10CK4545BYRT/",
        "For drainage issues, record the displayed code and whether the cycle ended. See the Samsung drainage FAQ and manual DC68-04442K-02."),
    D.FAN: Reference("CX5535", "Philips • Controls, p. 8",
        "https://www.documents.philips.com/assets/20240119/c0cb588226e546bf8692b0fc00720669.pdf#page=8",
        "The tower fan has separate speed and mode controls. Record the last displayed setting."),
    D.LED_MONITOR: Reference("P2422H", "Dell • Self-test, p. 69",
        "https://dl.dell.com/manuals/all-products/esuprt_electronics_accessories/esuprt_electronics_accessories_monitor/esuprt_monitor_p_series/dell-p2422h-monitor_user%27s-guide_en-us.pdf#page=69",
        "A no-cable dialog can appear without a video signal. Record whether a message was visible."),
    D.LOW_VOLTAGE_DC_DC_CONVERTER: Reference("TPS62160EVM-627", "Texas Instruments • SLVU483A, p. 2",
        "https://www.ti.com/lit/ug/slvu483a/slvu483a.pdf#page=2",
        "The PWM output range in the guide is 3.227–3.427 V under the specified conditions."),
    D.ESP32_DEVELOPMENT_BOARD: Reference("ESP32-DevKitC V4", "Espressif • Functional Description",
        "https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html",
        "The board uses a Micro-B USB cable. Confirm the module marking separately from the board revision."),
}


def reference(device, model):
    source = SOURCES[device]
    return source if model.strip().casefold() == source.model.casefold() else None


@dataclass(frozen=True)
class Quote:
    observed: date
    parts: int | None
    quantity: int
    labour: int | None
    fees: int | None
    replacement: int | None
    currency: str = "PKR"

    def compare(self):
        amounts = self.parts, self.labour, self.fees, self.replacement
        if self.currency != "PKR" or type(self.quantity) is not int or self.quantity < 1:
            raise ValueError("Use PKR and a positive whole quantity")
        if any(x is not None and (type(x) is not int or x < 0) for x in amounts):
            raise ValueError("Enter nonnegative whole rupees")
        if None in amounts[:3]:
            return None, None
        total = self.parts * self.quantity + self.labour + self.fees
        return total, None if self.replacement is None else self.replacement - total
