import re

def normalize(text):
    for pattern,value in [
        (r"frij|freej|frige|fridg","fridge"),(r"microwav|maikrowave|microwve","microwave"),
        (r"esp[ -]32","ESP32"),(r"washing mach(?:in|ene)|washin[g]? machin[e]?|kapr(?:ay|e|on) dhon(?:e|ay) (?:wali|ki) machine|washer","washing machine"),
        (r"naha|nhn|nhi|nai|nahn|ni|nh|nhe|naheen","nahi"),(r"pta","pata"),
        (r"rhi","rahi"),(r"rha","raha"),(r"kr","kar"),(r"thora","thoda")]:
        text=re.sub(r"\b(?:"+pattern+r")\b",value,text,flags=re.I)
    text=re.sub(r"\bpaani\b","pani",text,flags=re.I)
    return text
from circuitsage.consult import GROUPS
from v4.triage import yesno, QUESTIONS

def detect(message):
    message=normalize(message)
    found=[(g,d) for g,ds in GROUPS.items() for d in ds if re.search(r"(?<!\w)(?:"+{"Air conditioner":"ac|air conditioner","Smartphone":"smartphone|mobile phone","Microwave":"micro[ -]?wave|مائیکروویو","Refrigerator":"fridge|frij|refrigerator|فریج"}.get(d,re.escape(d))+r")(?!\w)",message,re.I)]
    return dict(group=found[0][0],device=found[0][1]) if len(found)==1 else {}

def topic(q):
    for k,variants in QUESTIONS.items():
        if q in variants:return "power" if k=="standby" else k
    if re.search(r"which model|kaunsa model",q,re.I):return "model"
    if re.search(r"beep|alarm",q,re.I) and not re.search("code",q,re.I):
        return "pattern" if re.search("waqf|continuous|interval|kitni|pattern|how many|lagata",q,re.I) else "alarm"
    if re.search("backup|on battery",q,re.I):return "backup"
    if re.search("load history",q,re.I):return "load history"
    if re.search("error ke saath|error message|kya code|which code",q,re.I):return "code"
    if re.search(r"\bled(?! monitor)\b|indicator lights?",q,re.I) and not re.search("code|pattern|blink",q,re.I):return "power"
    if re.search("internal light|inside light|cavity light|andar ki light|andar wali light",q,re.I):return "lamp"
    if re.search("freezer|فریزر",q,re.I):return "freezer"
    if re.search("boot log|بوٹ لاگ",q,re.I):return "bootlog"
    if re.search("usb detection|computer board|کمپیوٹر بورڈ",q,re.I):return "usb"
    if re.search("no.signal|monitor menu|مینو",q,re.I):return "menu"
    if re.search("door.*clos|darwaza.*band|latch.*engage",q,re.I):return "closed"
    if re.search("surge|outlet|outage",q,re.I):return "supply"
    for k,words in [("odor","smell|odour|odor|boo(?![a-z])|بو"),("heat","unusual heat|zyada garam|overheat"),("lock","lock icon|lock ka|padlock"),("code","error code|fault code"),("model","model"),("door","door warning|darwaz"),("keys","other buttons|baqi buttons"),("start","start button|start dab"),("power","clock|display|indicator light|power light")]:
        if re.search(words,q,re.I):return k
    return ""

def correction(value):
    # Short name corrections are useful context, not answers to diagnostic questions.
    v=normalize(value).strip(" .!,").lower()
    parts=re.fullmatch(r"([\w -]{1,35}?)\s+(?:nahi|nahin|not|نہیں)[, ]+([\w -]{1,45})",v)
    if parts and detect(parts[2]) and detect(parts[2])["device"].lower()==parts[2]:return True
    return bool(re.match(r"^(?:i meant|i mean|mera matlab|میرا مطلب)\s+",v) and detect(v))

def brief(messages,replies):
    names={"lamp":"Interior light","closed":"Door appeared closed","supply":"Supply history","cycle":"Cycle started","brand":"Brand","power":"Display / indicator","lock":"Lock icon","code":"Error code","model":"Model","keys":"Other keys","start":"Start response","odor":"Unusual smell","heat":"Heat concern","door":"Door warning","outage":"Shared outage"}
    names.update(pattern="Alarm pattern",alarm="Audible alarm",backup="Backup status",freezer="Freezer cold",bootlog="Boot log",usb="USB detection",menu="Menu or no signal")
    facts={names[k]:v for k,v in extract(messages[0]).items()}
    for q,v in zip(replies,messages[1:]):
        if correction(v):continue
        if v.strip().casefold()==messages[0].strip().casefold():continue
        k=topic(q)
        if k=="power" and re.search(r"\bbeep|alarm",v,re.I) and not re.search(r"\bled\b|display|light",v,re.I):
            k="alarm"
        label=names.get(k,q[:110])
        if k in {"power","closed","lamp","lock","keys","odor","door","start","outage"} and len(v.split())<=3:
            v={True:"Yes",False:"No",None:"Unknown"}.get(yesno(v)) if yesno(v)!=None or "pata" in v.lower() else v
        if k=="code" and yesno(v) is False:v="None reported"
        facts[label]=("Unknown" if k=="model" and re.search("pata|unknown|maloom",v,re.I) else v[:160])
        for field,value in extract(v).items():
            facts[names[field]]=value
    return facts

def extract(text):
    text=normalize(text)
    facts={}
    for k,pattern in {
        "power":r"(?:display|clock|screen|power light|power led)\s+(?:is\s+)?(nahi (?:chal|jal)|off|blank|dark|on\b|lit|working|chal rahi|chal raha|jal rahi|jal raha)",
        "cycle":r"(?:start nahi|start nhn|won.t start|not starting|does not start)",
        "brand":r"\b(Samsung|LG|Haier|Dawlance|Panasonic|Sharp|Kenwood|Whirlpool|Dell|HP|Lenovo|Sony)\b",
        "model":r"\b(?:model\s*[:#-]?\s*|Samsung |Haier |Dell |LG |Dawlance )([a-z][a-z0-9-]*\d[a-z0-9-]{2,24})\b"
    }.items():
        m=re.search(pattern,text,re.I)
        if m:
            facts[k]=("No" if k=="cycle" or m[1].lower().startswith(("off","blank","dark","nahi","nhn")) else "Yes") if k in ("power","cycle") else m[1]
    if re.search(r"\b(?:smell|boo) (?:bilkul )?nahi (?:ayi|aayi|thi)\b",text,re.I):
        facts["odor"]="No"
    if re.search(r"\b(?:lock (?:icon|ka nishan)|error code) (?:nahi|nhn) (?:tha|dikha)\b",text,re.I):
        facts["lock" if re.search("lock (icon|ka nishan) nahi",text,re.I) else "code"]="No"
    model=re.search(r"\binverex\s+\d+(?:\.\d+)?(?:\s*kw)?\b",text,re.I)
    if model:facts["model"]=model[0]
    return facts

def evidence(f):
    if f.get("Display / indicator")!="Yes":return []
    rows=["Display active · total power loss less likely"]
    if f.get("Start response")=="No" and f.get("Other keys")=="Yes":
        rows.append("Start input · other keys responded, Start did not")
    if f.get("Door warning")=="Yes":rows.append("Door detection · warning reported")
    if f.get("Lock icon")=="Yes":rows.append("Control lock · symbol reported")
    if "Interior light" in f and "Start response" not in f:rows.append("Start response unknown · interior light alone is inconclusive")
    return rows
