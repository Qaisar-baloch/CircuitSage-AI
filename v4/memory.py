import re
from circuitsage.consult import GROUPS
from v4.triage import yesno, QUESTIONS

def detect(message):
    found=[(g,d) for g,ds in GROUPS.items() for d in ds if re.search(r"(?<!\\w)(?:"+{"Microwave":"micro[ -]?wave|مائیکروویو","Refrigerator":"fridge|frij|refrigerator|فریج"}.get(d,re.escape(d))+r")(?!\\w)",message,re.I)]
    return dict(group=found[0][0],device=found[0][1]) if len(found)==1 else {}

def topic(q):
    for k,variants in QUESTIONS.items():
        if q in variants:return "power" if k=="standby" else k
    if re.search("internal light|inside light|cavity light|andar ki light|andar wali light",q,re.I):return "lamp"
    if re.search("door.*clos|darwaza.*band|latch.*engage",q,re.I):return "closed"
    if re.search("surge|outlet|outage",q,re.I):return "supply"
    for k,words in [("odor","smell|odour|odor|boo(?![a-z])|بو"),("heat","unusual heat|zyada garam|overheat"),("lock","lock icon|lock ka|padlock"),("code","error code|fault code"),("model","model"),("door","door warning|darwaz"),("keys","other buttons|baqi buttons"),("start","start button|start dab"),("power","clock|display|indicator light|power light")]:
        if re.search(words,q,re.I):return k
    return ""

def brief(messages,replies):
    names={"lamp":"Interior light","closed":"Door appeared closed","supply":"Supply history","cycle":"Cycle started","brand":"Brand","power":"Display / indicator","lock":"Lock icon","code":"Error code","model":"Model","keys":"Other keys","start":"Start response","odor":"Unusual smell","heat":"Heat concern","door":"Door warning","outage":"Shared outage"}
    facts={names[k]:v for k,v in extract(messages[0]).items()}
    for q,v in zip(replies,messages[1:]):
        if v.strip().casefold()==messages[0].strip().casefold():continue
        k=topic(q)
        label=names.get(k,q[:110])
        if k in {"power","closed","lamp","lock","keys","odor","door","start","outage"} and len(v.split())<=3:
            v={True:"Yes",False:"No",None:"Unknown"}.get(yesno(v)) if yesno(v)!=None or "pata" in v.lower() else v
        if k=="code" and yesno(v) is False:v="None reported"
        facts[label]=("Unknown" if k=="model" and re.search("pata|unknown|maloom",v,re.I) else v[:160])
    return facts

def extract(text):
    facts={}
    for k,pattern in {
        "power":r"(?:display|clock|screen)\s+(?:is\s+)?(nahi chal|nhn chal|off|blank|dark|on\b|lit|working|chal rahi|chal raha|jal rahi)",
        "cycle":r"(?:start nahi|start nhn|won.t start|not starting|does not start)",
        "brand":r"\b(Samsung|LG|Haier|Dawlance|Panasonic|Sharp|Kenwood|Whirlpool|Dell|HP|Lenovo|Sony)\b",
        "model":r"\b(?:model\s*[:#-]?\s*|Samsung |Haier |Dell |LG |Dawlance )([a-z][a-z0-9-]*\d[a-z0-9-]{2,24})\b"
    }.items():
        m=re.search(pattern,text,re.I)
        if m:
            facts[k]=("No" if k=="cycle" or m[1].lower().startswith(("off","blank","dark","nahi","nhn")) else "Yes") if k in ("power","cycle") else m[1]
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
