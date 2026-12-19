"""Small offline reference cards. No network lookups during a turn."""
import re

SAMSUNG = "https://www.samsung.com/africa_en/support/home-appliances/check-out-the-information-codes-on-my-washing-machine/"
CODES = {
    "4C 4E": ("Water supply", "Pani bharne ka masla", "Did the cycle pause during filling?", "Kya pani bharte waqt cycle ruki thi?"),
    "5C 5E": ("Drainage", "Pani nikalne ka masla", "Was water left in the drum?", "Kya drum mein pani reh gaya tha?"),
    "DC DE": ("Door closure", "Darwaza band hone ka signal", "Was the door warning visible before the cycle?", "Kya cycle se pehle darwazay ki warning thi?"),
    "UB UE": ("Load imbalance", "Kapron ka wazan aik taraf", "Was the load uneven during spin?", "Kya spin ke waqt kapray aik taraf thay?"),
    "1C 1E": ("Water level sensing", "Pani ki satah ka signal", "At what stage did the code appear?", "Code kis marhalay par aaya tha?"),
}
def washer(t):
    issue=" ".join(t.messages)
    context=t.device+" "+t.model+" "+issue
    if not re.search(r"\bsamsung\b",context,re.I) or re.search(r"\b(?:lg|haier|dawlance|bosch)\b",context,re.I):
        return
    if t.device.split(" / ")[-1] not in ("Auto","Washing machine","Home appliances"):
        return
    if not re.search(r"\b(?:washer|washing machine)\b",context,re.I):
        return
    codes=set(re.findall(r"(?<![\w-])(?:4C|4E|5C|5E|dC|dE|Ub|UE|1C|1E)(?![\w-])",issue,re.I))
    matches={c.upper() for c in codes if c.upper() not in ("DE","DC","UB","UE") or
             c in ("dE","dC","Ub","UE","UB") or re.search(r"(?:error|code)\s*[:#-]?\s*"+c+r"\b",issue,re.I)}
    if len(matches)!=1 or re.search(r"\b(?:no error|no code|not code|code nahi)\b",issue,re.I):
        return
    code=matches.pop()
    row=next(row for group,row in CODES.items() if code in group.split())
    ru=t.language=="Roman Urdu"
    return dict(scope="Samsung · family guide · confirm model",title="Washing machine · "+code,
                url=SAMSUNG,note=row[int(ru)]+(" · Purzay ki kharabi ki tasdeeq nahi hui." if ru else " · No failed part confirmed."),
                question=row[3 if ru else 2])

def regions(info,answer):
    # A coarse grid is intentional. Never infer exact pins or bounding boxes.
    output=[]
    entries=info.get("regions")
    if not isinstance(entries,list):return []
    for item in entries[:6]:
        if not isinstance(item,dict):continue
        label,cell=item.get("label"),item.get("cell")
        if type(cell)!=int or not 1<=cell<=9 or not isinstance(label,str):continue
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,16}\d[A-Za-z0-9-]{0,8}",label):continue
        if not re.search(r"(?<![\w-])"+re.escape(label)+r"(?![\w-])",answer,re.I):continue
        if not any(x["label"]==label.upper() for x in output):
            output.append(dict(label=label.upper(),cell=cell))
    return output[:4]

