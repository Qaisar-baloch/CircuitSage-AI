"""Questions are matched to actual replies, never to a turn number."""
import re
from circuitsage.cloud import STOP
from circuitsage.languages import TEXT

def yesno(value):
    v=value.lower().strip()
    if re.search(r"pata|pta|unsure|unknown|not sure|maloom|yaad|معلوم",v):
        return None
    if re.search(r"\b(no|nope|not|n[ae]?h+[ia]?n*|nahi+n*|nahn|ni|نہیں|blank|dark|off)\b",v):
        return False
    if re.search(r"\b(yes|yep|ha+n+|hn|ji|jee|lit|on|ہاں)\b",v):
        return True
    return None

def choose(t,*options):
    return options[["English","Roman Urdu","اردو"].index(t.language)]

HEAT=("What got warm earlier, the food or the appliance casing? Keep it off. Do not retry.",
      "Pehle khana garam hua tha ya device ki body? Filhaal band rakhein. Dobara chala kar na dekhein.",
      "کھانا گرم ہوا تھا یا آلے کی باڈی؟ دوبارہ نہ چلائیں۔")
LEVEL=("Was the casing unusually hot compared with normal use? Keep it off.",
       "Kya body mamool se zyada garam thi? Filhaal band rakhein.",
       "کیا باڈی معمول سے زیادہ گرم تھی؟ بند رکھیں۔")
ODOR=("Was there an unusual smell earlier? Do not retry.","Kya pehle koi ajeeb boo aayi thi? Dobara na chalayein.","کیا پہلے غیر معمولی بو آئی؟ دوبارہ نہ چلائیں۔")
def safety(t):
    last=t.messages[-1].strip().lower()
    prev=t.replies[-1] if t.replies else ""
    stop=(TEXT[t.language][0] if t.language in TEXT else STOP,"Safety",True)
    if re.search(r"bo+h[oua]t gar[am]|hadd se zyada gar|jalne|jalnay|chingaari|burnt|too hot|very hot|بہت گرم",last):
        return stop
    if re.search(r"bohat|boht|bahut|bohut|bht|zyada|excessive",last) and re.search("garam|garmi|heat|hot",last) and yesno(last) is not False:
        return stop
    if prev in ODOR and re.search("garam|garma|hot|گرم",last) and not re.search("boo|smell|بو",last):
        return choose(t,*HEAT),"Safety check",False
    if prev in LEVEL or prev in ODOR:
        if yesno(last) is not False:
            return stop
        return None
    if re.search(r"\b(food|khana|khaana|کھانا)\b",last) and not re.search("body|casing|باڈی",last):
        return None
    if prev in HEAT and re.search("body|casing",last) and re.search("khana|food",last):
        return stop
    if prev in HEAT:
        if re.search("body|casing|machine|bahar|باڈی",last):
            return choose(t,*LEVEL),"Safety check",False
        return stop
    if re.search(r"garam|garmi|warm to touch|got hot|heated up|گرم",last) and not re.search(r"nahi|nhn|not hot|نہیں",last):
        return choose(t,*(LEVEL if re.search("body|casing|باڈی",last) else HEAT)),"Safety check",False
    if any(w in prev for w in ("unusual smell or","ajeeb boo ya","غیر معمولی گرمی")) and yesno(last):
        return stop

QUESTIONS={
"power":("Was the clock or display lit?","Kya clock ya display jal rahi thi?","کیا گھڑی یا ڈسپلے روشن تھا؟"),
"standby":("Was the standby LED or clock active?","Kya standby LED ya clock active thi?","کیا اسٹینڈ بائی لائٹ روشن تھی؟"),
"lock":("Was a lock symbol displayed?","Kya lock ka nishan dikha tha?","کیا لاک کا نشان تھا؟"),
"outage":("Did other devices lose power then?","Kya us waqt doosri cheezen bhi band thin?","کیا دوسرے آلات بھی بند تھے؟"),
"start":("Was there a beep after Start last time?","Pichli baar Start par beep hua tha?","کیا اسٹارٹ پر بیپ یا گنتی ہوئی؟"),
"keys":("Did other buttons respond at that time?","Kya us waqt baqi buttons kaam kar rahe thay?","کیا باقی بٹن کام کر رہے تھے؟"),
"door":("Was a door warning shown?","Kya darwazay ka koi paigham dikha tha?","کیا دروازے کا پیغام آیا؟"),
"code":("What was the exact error code, if any? An existing cropped panel photo is optional. Hide serial numbers.","Koi error code tha to kya tha? Purani panel photo bhi chalegi. Serial number chhupa dein.","کوئی کوڈ تھا؟ پرانی تصویر اختیاری ہے۔ سیریل نمبر چھپائیں۔"),
"tech":("What fault code or IC marking is in the existing service record?","Pehli service report mein kaunsa fault code ya IC marking hai?","پہلی رپورٹ میں کون سا کوڈ یا چپ کا نشان ہے؟"),
"model":("What model is listed? Unknown is fine. An existing cropped panel photo is optional. Hide serial numbers.","Model kya hai? Pata nahi bhi keh sakte hain. Purani panel photo ikhtiyari hai. Serial number chhupa dein.","ماڈل کیا ہے؟ پرانی تصویر اختیاری ہے۔ سیریل نمبر چھپائیں۔"),
"visit":("What changed since the previous service?","Pichli service ke baad kya tabdeeli aayi?","پچھلی مرمت کے بعد کیا تبدیلی آئی؟"),
"odor":ODOR,
"heat":("Was anything unexpectedly warm earlier? Do not retry.","Kya pehle kuch ghair mamooli garam laga tha? Dobara na chalayein.","کیا کچھ غیر معمولی گرم تھا؟ دوبارہ نہ چلائیں۔")
}
def microwave(t):
    facts={k:v for q,v in zip(t.replies,t.messages[1:]) for k,variants in QUESTIONS.items() if any(q.endswith(item) for item in variants)}
    from v4.memory import topic,extract
    facts={**extract(t.messages[0]),**facts}
    for q,v in zip(t.replies,t.messages[1:]):
        if topic(q) and v.casefold()!=t.messages[0].casefold():
            facts[topic(q)]=v
        facts.update(extract(v))
    # Preserve evidence when resuming an earlier local interview.
    for q,v in zip(t.replies,t.messages[1:]):
        if q.startswith(("Jab masla hua","Was the clock, screen","Fault ke waqt standby","What was the recorded standby")):
            facts["power"]=v
        if q.startswith(("Kya lock ka nishan ya","Was a lock symbol or")):
            facts["lock"]=v
        if q.startswith(("Model kya hai","What model is listed")):
            facts["model"]=v
    
    if t.replies and t.replies[-1] in QUESTIONS["heat"] and yesno(t.messages[-1]) is True:
        return choose(t,*HEAT),"Safety check",False
    power=yesno(facts.get("power",facts.get("standby","")))
    def val(k): return yesno(facts.get(k,""))
    path=["visit"] if t.prior else []
    if not ("power" in facts or "standby" in facts):
        path.append("standby" if t.pro else "power")
    path.append("outage" if power is False else "lock" if power else "code")
    if t.pro: path.append("tech")
    if power and val("lock") is not True:
        path.extend(["start","keys" if val("start") is False else "door"])
    if not t.quick:
        if not t.model and "model" not in facts: path.append("model")
        path.append("odor")
        if power and not any(q in HEAT+LEVEL for q in t.replies): path.append("heat")
        if power and val("start") is True: path.append("code")
    for k in path:
        if k not in facts:
            return choose(t,*QUESTIONS[k]),"Local interview",False
    if power is False and val("outage"):
        reason=("A shared outage fits the simultaneous loss of power better than an isolated fault.","Doosri cheezen bhi band thin. Mushtarka supply ka masla zyada mumkin hai.","مشترکہ بجلی کا مسئلہ ممکن ہے۔")
    elif power is False:
        reason=("Dark display. Supply loss and display failure remain unresolved.","Display band tha. Supply aur display ki kharabi mein farq abhi wazeh nahi.","سپلائی یا ڈسپلے کا مسئلہ ہو سکتا ہے۔")
    elif power and val("lock"):
        reason=("Lock icon reported. A control lock may inhibit startup.","Lock ka nishan tha. Control lock start rok sakta hai.","لاک کی وجہ سے آغاز رک سکتا ہے۔")
    elif power and val("start") is False and val("keys"):
        reason=("Other keys responded. Start input is more suspect than total power loss.","Baqi buttons chale. Mukammal power loss se zyada Start button ka shak hai.","باقی بٹن چلے۔ اسٹارٹ بٹن کا مسئلہ ممکن ہے۔")
    elif power and val("door"):
        reason=("Door warning supports a door detection issue. The exact part is unknown.","Darwazay ke paigham se door detection ka shak hai. Part confirm nahi.","دروازے کے سینسر کا مسئلہ ممکن ہے۔")
    elif power:
        reason=("Display activity suggests some power. Input and control faults remain possible.","Display chal raha tha. Kuch power thi. Button ya control ka masla mumkin hai.","ڈسپلے روشن تھا۔ کنٹرول کا مسئلہ ممکن ہے۔")
    else:
        reason=("Insufficient evidence to rank faults.","Wajah tay karne ke liye maloomat kam hain.","معلومات ناکافی ہیں۔")
    result=choose(t,*reason)
    if power and val("start") is False and val("keys") and not val("lock"):
        result+="\n"+choose(t,"Secondary possibility: control logic. A failed component is not confirmed.","Doosra imkaan control system hai. Koi part kharab hona sabit nahi hua.","کنٹرول کا مسئلہ بھی ممکن ہے۔")
    if t.pro and not val("outage"):
        result+="\n"+("Key matrix / control logic" if power else "Standby regulator / display path")+" · "+choose(t,"unverified candidates","sirf imkanaat","غیر مصدقہ")
    return result+"\n"+choose(t,"Keep casing closed. Request a qualified assessment and written quote before buying parts.","Cover band rakhein. Parts khareedne se pehle technician se tasdeeq aur likhi hui qeemat lein.","کور بند رکھیں۔ ماہر سے تصدیق اور قیمت لیں۔"),"Local · preliminary",True
