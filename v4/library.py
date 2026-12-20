"""Curated manufacturer summaries. No network or model calls at lookup time."""
import re
from circuitsage.pilot import SOURCES
from v4.memory import detect, extract

PARTS = [
    ("INA219","Sensor","Current and power monitor","I²C interface","Shunt value and calibration"),
    ("LM1117","Power","Low-dropout regulator","800 mA family","Fixed or adjustable variant and package"),
    ("DRV8833","Driver","Dual H-bridge driver","Two bridges","Load type and protection status"),
    ("ADS1115","Signal","Analog-to-digital converter","16 bit · I²C","Gain, input range and address"),
    ("LM339","Signal","Voltage comparator","4 channels","Output pull-up and reference threshold"),
    ("TPIC6B595","Logic","Power shift register","8 bit · low-side outputs","Load current and enable state"),
    ("LM2904","Signal","Operational amplifier","2 channels","Input range and package suffix"),
    ("TL072","Signal","JFET-input amplifier","2 channels","Supply range and input bias"),
    ("LM2596","Power","Step-down regulator","150 kHz · 3 A family","Feedback network, inductor and thermal limits"),
    ("LM7805","Power","Fixed linear regulator","5 V nominal","Headroom, package and heat dissipation"),
    ("LM317","Power","Adjustable linear regulator","Adjustable output","Feedback ratio and dropout"),
    ("TL431","Power","Shunt reference","Adjustable reference","Reference accuracy and cathode current"),
    ("LM358","Signal","Operational amplifier","2 channels","Input common-mode range and output swing"),
    ("LM324","Signal","Operational amplifier","4 channels","Supply range and channel pin mapping"),
    ("LM393","Signal","Voltage comparator","Dual · open collector","Pull-up and threshold network"),
    ("LM386","Audio","Audio power amplifier","Low voltage","Gain network and load impedance"),
    ("NE555","Timing","Precision timer","Monostable / astable","Timing network and reset state"),
    ("ULN2003A","Driver","Darlington array","7 channels","Load current and clamp configuration"),
    ("SN74HC595","Logic","Serial shift register","8 bit · output latch","Clock, latch and output enable"),
    ("LM35","Sensor","Temperature sensor","10 mV per °C","Package orientation and sensor range"),
]
def components():
    return [dict(id=p,family=f,role=r,spec=s,review=c,url="https://www.ti.com/product/"+("LM340" if p=="LM7805" else p))
            for p,f,r,s,c in PARTS]

def key(text):
    return re.sub(r"[\s-]", "", text.upper())

profiles = {"WA10CK4545BYRT":"Washing machine","CX5535":"Fan","P2422H":"LED monitor","TPS62160EVM-627":"DC-DC converter","ESP32-DevKitC V4":"ESP32"}
devices = list(profiles.values())
DOCS = {key(s.model):(profiles[s.model],s.model,s.section,s.url,s.note) for s in SOURCES.values() if s.model in profiles}
DOCS["UNOR3"]=("Arduino","UNO R3","Arduino · Hardware","https://docs.arduino.cc/hardware/uno-rev3/","UNO R3 uses the ATmega328P. Confirm the board revision before comparing logs.")
DOCS["ARDUINOUNOR3"]=DOCS["UNOR3"]
for name,slug,note in [
    ("Mega 2560 Rev3","mega-2560","ATmega2560 board. Distinguish the USB interface from the main controller."),
    ("Nano","nano","Classic Nano documentation only. Confirm the variant before using a pinout.")]:
    label="Arduino "+name
    DOCS[key(label)]=("Arduino",label,"Arduino · Hardware","https://docs.arduino.cc/hardware/"+slug+"/",note)

def photo_parts(markings,answer):
    """Only show exact catalog candidates also present in the screened answer."""
    if not isinstance(markings,list):
        return []
    labels={m.upper() for m in markings[:8] if isinstance(m,str)}
    return [p for p in components() if p["id"] in labels and
            re.search(r"(?<![\w-])"+p["id"]+r"(?![\w-])",answer,re.I)][:4]

def lookup(t):
    issue=t.messages[0]
    selected=t.device.split(" / ")
    device=next((x for x in selected if x in devices+["Microwave","Arduino","Raspberry Pi"]),None)
    found=detect(issue).get("device")
    model=t.model.strip() or extract(issue).get("model","")
    if key(model)=="ESP32" and "devkitc" in issue.lower() and not t.model:model=""
    device=device or found
    if not t.model and re.search(r"\bArduino Nano\s+(?:33|Every|ESP32|RP2040|R4|Matter|BLE)\b",issue,re.I):
        return None
    if not t.model and "arduino mega 2560 rev3" in issue.lower():
        model="Arduino Mega 2560 Rev3"
    if not model:
        for q,a in zip(t.replies,t.messages[1:]):
            if "model" in q.lower() and key(a) in DOCS:
                model=a.strip()
    if not model:
        model=next((row[1] for row in DOCS.values() if re.search(r"(?<![\w-])"+re.escape(row[1])+r"(?![\w-])",issue,re.I)),"")
    def ref(scope,title,url,note):
        return dict(scope=scope,title=title,url=url,note=note)
    doc=DOCS.get(key(model))
    if doc and (not device or device==doc[0]) and (not found or found==doc[0]) and (selected[0]=="Auto" or doc[0] in selected or not selected[0]):
        return ref("Model match",doc[1]+" · "+doc[2],doc[3],doc[4])
    if device=="Microwave" and re.search(r"\bsamsung\b",issue+" "+t.device+" "+model,re.I):
        return ref("General · Samsung US","Microwave controls · Control lock","https://www.samsung.com/us/support/troubleshoot/TSG10007191/","On supported models a control lock can prevent button input. Exact settings depend on the model.")
    if device=="ESP32":
        return ref("Family guide","Espressif · ESP32 troubleshooting","https://docs.espressif.com/projects/esptool/en/latest/esp32/troubleshooting.html","Serial connection and boot mode are separate observations. Board revision is unconfirmed.")
    if device=="Raspberry Pi":
        return ref("Family guide","Raspberry Pi · Hardware","https://www.raspberrypi.com/documentation/computers/raspberry-pi.html","Match the board generation before interpreting indicators.")
    if (device in ("DC-DC converter",None) and not found) or "Custom PCB" in selected or "DC-DC converter" in selected:
        parts=[p for p in components() if re.search(r"(?<![\w-])"+p["id"]+r"(?![\w-])",issue+" "+model,re.I)]
        if len(parts)==1:
            p=parts[0]
            return ref("Part reference · not a board match","TI · "+p["id"],p["url"],p["role"]+" · "+p["spec"]+". Verify package and ratings.")
    return None

def technical(t,facts):
    device=detect(t.messages[0]).get("device") or t.device
    if "UPS" in device or "Solar inverter" in device:
        return ["Backup transfer / output protection","Correlate the alarm sequence with transfer events, recorded load and model-specific fault codes before attributing a battery fault."]
    if "Printer" in device:
        return ["Queue / paper transport / imaging","Separate a pending job from a feed failure or blank output using queue and printer status records."]
    if "Microwave" in device:
        if facts.get("Lock icon")=="Yes":return ["Control lock","Lock icon reported. Confirm the model-specific setting before attributing a fault to hardware."]
        if facts.get("Display / indicator")=="Yes":
            return ["Start input → door sensing → controller","Display active. Standby power is present. Compare recorded keypad response and door warnings. Latch appearance alone cannot confirm interlock operation."]
        return ["Standby supply / display","Separate a blank panel from loss of supply using existing service notes. Internal assessment requires a qualified microwave technician."]
    if "ESP32" in device or "Arduino" in device:
        return ["USB interface → boot mode → firmware","Power indication alone does not establish a successful boot. Compare USB enumeration, reset reason and existing boot log."]
    if "Refrigerator" in device:return ["Airflow / cooling control","Compare freezer and cabinet temperature history, door closure and prior error codes."]
    if "monitor" in device.lower():return ["Input signal / display path","A visible on-screen menu would support a working display path. Compare prior input and menu observations."]
    return ["Service evidence","Match part markings and board revision to existing logs. Ratings alone do not establish compatibility."]
