"""Model-family guidance from manufacturer support. No network or AI needed."""
import re
from v4.fieldguide import CODES,SAMSUNG

LG="https://www.lg.com/us/support/help-library/lg-top-load-washer-led-blinking-error-codes--20154392606264"
BOSCH="https://www.bosch-home.com/us/owner-support/get-support/e18-in-display"
GUIDES={"Samsung":(SAMSUNG,CODES),"LG":(LG,{
    "PE":CODES["1C 1E"],
    "FE":("High water level","Pani ki satah zyada","Was the water level unusually high?","Kya pani mamool se zyada tha?"),
    "LE1":("Motor rotation blocked","Motor ki gardish ruk gayi","Had the drum stopped moving?","Kya drum ghoomna band ho gaya tha?"),
    "EE":("Control memory","Control ki memory","Was the code visible at startup?","Kya shuru mein hi code aa gaya tha?"),
    "DE":("Drawer locking","Drawer lock ka ishara","Was there a drawer warning?","Kya drawer ki warning dikhi thi?"),
}),"Bosch":(BOSCH,{"E18":("Possible blockage","Pani ke raste mein rukawat ka imkaan",*CODES["5C 5E"][2:])})}

def rows(brand):
    url,table=GUIDES[brand]
    return [dict(codes=k.split(),name=v[0],roman=v[1],question=v[2],url=url) for k,v in table.items()]

def match(t):
    issue=" ".join(t.messages)
    context=t.device+" "+t.model+" "+issue
    if (t.device.split(" / ")[1] if " / " in t.device else t.device) not in ("Auto","Washing machine","Home appliances"):return
    if not re.search(r"\b(?:washer|washing machine)\b",context,re.I):return
    brands=set(re.findall(r"\b(samsung|lg|haier|dawlance|bosch|whirlpool|pel|kenwood)\b",context.lower()))
    if len(brands)!=1:return
    brand=next((k for k in GUIDES if k.lower() in brands),None)
    if not brand or re.search(r"\b(?:no error|no code|not code|code nahi|galat code|wrong code)\b",issue,re.I):return
    allcodes={k for _,table in GUIDES.values() for group in table for k in group.split()}
    found=set()
    for word in re.findall(r"(?<![\w-])[A-Za-z0-9]{2,3}(?![\w-])",issue):
        c=word.upper()
        if c not in allcodes:continue
        if c.isalpha() and word not in ("dE","dC","Ub","UE","UB","PE","FE","EE","DE","DC") and not re.search(r"(?:error|code)\s*[:#-]?\s*"+c+r"\b",issue,re.I):continue
        found.add(c)
    if len(found)!=1:return
    code=found.pop()
    url,table=GUIDES[brand]
    row=next((v for group,v in table.items() if code in group.split()),None)
    if not row:return
    ru=t.language=="Roman Urdu"
    return dict(brand=brand,scope=brand+(" · top load" if brand=="LG" else "")+" · family guide · confirm model",
        title="Washing machine · "+code,url=url,note=row[int(ru)]+(" · Purzay ki kharabi ki tasdeeq nahi hui." if ru else " · No failed part confirmed."),question=row[3 if ru else 2])

def guided(t,ref):
    if not ref or "brand" not in ref or t.language=="اردو":return
    ru=t.language=="Roman Urdu"
    src=ref["brand"]+" · local guide"
    drainage=ref["title"].split()[-1] in ("5C","5E","E18")
    seen=bool(re.search(r"\b(?:pani|paani|water)\b.{0,30}\b(?:reh gaya|khara|remained|left|still|jama|standing)\b",t.messages[0],re.I))
    if len(t.messages)==1 and not (drainage and seen):
        return ref["note"]+" "+ref["question"],src,False
    if len(t.messages)==1 or (len(t.messages)==2 and ref["question"] in t.replies[-1]):
        return ("Kya pehle bhi yehi code aaya tha?" if ru else "Had the same code appeared before?"),src,False
    if t.replies and t.replies[-1] in ("Kya pehle bhi yehi code aaya tha?","Had the same code appeared before?"):
        from v4.triage import yesno
        recurring=yesno(t.messages[-1])
        area=ref["note"]
        detail=""
        if drainage:
            water=True if seen else yesno(t.messages[1])
            detail=({True:"Drum mein pani rehna is ishare se milta hai.",False:"Drum khaali tha, is liye rukawat ki tasdeeq nahi hui.",None:"Drum mein pani rehna maloom nahi."} if ru else
                    {True:"Water remaining supports the drainage concern.",False:"An empty drum does not confirm a blockage.",None:"Residual water is unknown."})[water]
        action=("Code dobara aaya. " if ru else "Code recurred. ") if recurring is True else ""
        return " ".join([ref["title"],area,detail,action+("Technician ko code aur cycle ki tafseel dein. Purza badalne se pehle model aur kharcha confirm karein." if ru else "Share the code and cycle history with a technician. Confirm model and quote before ordering parts.")]),src,True
