"""Observation-only interview for the React client."""
import re
from circuitsage.cloud import turn_info
from circuitsage.consult import respond,hazard,STOP,GROUPS
from circuitsage.languages import TEXT
from v4.triage import microwave, safety, yesno, ODOR, HEAT, LEVEL, QUESTIONS

CAUTION=("Keep the device off. Did you notice any sign of physical danger, such as unusual heat or a burning smell?",
         "Device band rakhein. Kya koi khatre ki nishani thi, jaise ghair mamooli garmi ya jalne ki boo?",
         "آلہ بند رکھیں۔ کیا غیر معمولی گرمی یا جلنے کی بو محسوس ہوئی؟")

def interview(t,key,photo,ref=None):
    m=t.messages
    context=(t.device+" "+" ".join(m)).lower()
    if hazard(context) or re.search("burning smell|jalne ki boo|jalnay|badboo|jalne|jalne ki bu|chingaari|jal raha|bohot garam|jalnay|burnt|jal gaya|چنگاری",context):
        return TEXT[t.language][0] if t.language in TEXT else STOP,"Safety",True
    if "gsk_" in context+t.prior:
        raise ValueError("Remove private keys.")
    if t.replies and t.replies[-1] in CAUTION and yesno(m[-1]) is not False:
        return STOP,"Safety",True
    gate=safety(t)
    if gate:
        return gate
    from v4.dialogue import chat,path,device
    social=chat(t) if not photo else None
    if social:return social
    from v4.memory import correction,detect
    if not photo and t.replies and correction(m[-1]) and device(t)==detect(m[-1]).get("device") and device(t):
        return {"English":"Thanks for clarifying. I’ll use your wording. You can answer the previous question in your own words.",
                "Roman Urdu":"Samajh gaya. Aap ke bataye hue naam se baat jari rakhte hain. Pichlay sawal ka jawab apne lafzon mein dein.",
                "اردو":"سمجھ گیا۔ آپ کا بتایا ہوا نام ہی استعمال کروں گا۔ پچھلے سوال کا جواب اپنے الفاظ میں دے سکتے ہیں۔"}[t.language],"Explanation",False
    from v4.guides50 import guided
    result=guided(t,ref) if not key and not photo else None
    if result:return result
    def say(en,ru,ur):
        return [en,ru,ur][["English","Roman Urdu","اردو"].index(t.language)]
    if len(m)==1:
        selected=t.device.split(" / ")
        devices=[d for group in GROUPS.values() for d in group]
        chosen=next((d for d in selected if d in devices),None)
        aliases={"Microwave":r"micro[ -]?wave|مائیکروویو","Refrigerator":r"refrigerator|fridge|frij|فریج"}
        mentioned=[d for d in devices if re.search(r"(?<!\w)(?:"+aliases.get(d,re.escape(d))+r")(?!\w)",m[0],re.I)]
        if chosen and len(mentioned)==1 and chosen!=mentioned[0] and (mentioned[0] in aliases or re.match(r"^(?:(?:my|mera|meri)\s+)?"+re.escape(mentioned[0])+r"\b",m[0],re.I)):
            other=mentioned[0]
            raise ValueError(say(
                f"{chosen} is selected but you mentioned {other}. Correct Device or edit the message, then send again.",
                f"{chosen} select hai, lekin aap ne {other} likha hai. Device ya message theek karke dobara Send karein.",
                f"{chosen} منتخب ہے مگر آپ نے {other} لکھا ہے۔ آلہ یا پیغام درست کر کے دوبارہ بھیجیں۔"))
    micro=bool(re.search("micro[ -]?wave|مائیکرو",context))
    board=bool(re.search("pcb|esp32|arduino|circuit board",context))
    cold=bool(re.search("fridge|refrigerator|frij|فریج",context))
    monitor=bool(re.search("monitor|television|ٹی وی",context))
    unknown=t.device=="Auto" and not (micro or board or cold or monitor or any(d.lower() in context for g in GROUPS.values() for d in g))
    start=int(t.device=="Auto" and len(m)>1 and t.replies[0].startswith(("Which device","Kaunsa device","کون سا")))
    n=len(m)-start
    observations=[v for q,v in zip(t.replies,m[1:]) if q not in HEAT+LEVEL+ODOR+QUESTIONS["visit"]]
    lit=bool(observations and yesno(observations[0]) is True)
    dark=bool(observations and yesno(observations[0]) is False)
    from v4.memory import topic,extract,brief,correction
    known=extract(m[0])
    conflict=False
    for msg in m[1:]:
        update=extract(msg)
        if "power" in update and "power" in known and update["power"]!=known["power"]:
            conflict=True
        known.update(update)
    if conflict and not any(q.startswith(("Two display","Display ke do","ڈسپلے کی دو")) for q in t.replies):
        return say("Two display states were reported. Was the display lit when the fault occurred?",
                   "Display ke do alag jawab mile. Maslay ke waqt display jal rahi thi?",
                   "ڈسپلے کی دو حالتیں درج ہوئیں۔ خرابی کے وقت ڈسپلے روشن تھا؟"),"Clarification",False
    if t.model:known["model"]=t.model
    if not board and not cold and "power" in known:
        lit=known["power"]=="Yes"
        dark=not lit
    if t.replies and topic(t.replies[-1]) in ("odor","heat") and yesno(m[-1]) is not False and t.replies[-1] not in QUESTIONS["heat"]:
        return TEXT[t.language][0] if t.language in TEXT else STOP,"Safety",True
    if micro and len(m)>1 and not photo and m[-1].strip().casefold()==m[0].strip().casefold() and topic(t.replies[-1])=="power":
        return say("I have the complaint. Was the clock visible earlier? Yes, no or unsure.","Masla note ho gaya. Sirf ye batayein ke pehle clock dikh rahi thi? Haan, nahi ya pata nahi.","کیا پہلے گھڑی نظر آئی تھی؟"),"Clarification",False
    if micro:
        plan=microwave(t)
        if not key or plan[1].startswith("Safety"):
            return plan
    qs=[]
    if unknown and len(m)==1:
        qs.append(say("Which device is affected?","Kaunsa device masla kar raha hai?","کون سا آلہ ہے؟"))
    elif board:
        qs.append(say("Was USB detection recorded before the failure?","Kya pehle computer board ko pehchanta tha?","کیا کمپیوٹر بورڈ کو پہچانتا تھا؟"))
    elif cold and re.search("cool|thand|warm|ٹھنڈ",context):
        qs.append(say("Was the freezer still cold?","Kya freezer ab bhi thanda tha?","کیا فریزر ٹھنڈا تھا؟"))
    else:
        qs.append(say("What was the recorded standby LED state?" if t.pro else "Was the power light visible when it failed?",
                      "Fault ke waqt standby LED ka status kya tha?" if t.pro else "Jab masla hua, kya power light nazar aa rahi thi?","کیا گھڑی یا روشنی نظر آئی تھی؟"))
    if cold and re.search("cool|thand|warm",context):
        second=say("Was the door closing fully?","Kya darwaza poora band hota tha?","کیا دروازہ مکمل بند ہوتا تھا؟")
    elif monitor and lit:
        second=say("Was the monitor menu or a no-signal message visible?","Kya menu ya no-signal ka paigham dikha tha?","کیا مینو یا نو سگنل دکھا؟")
    elif board:
        second=say("What did the last boot log show?","Pichlay boot log mein kya likha tha?","بوٹ لاگ میں کیا تھا؟")
    elif dark:
        second=say("Did other devices lose power at the same time?","Kya us waqt doosri cheezen bhi band hui thin?","کیا دوسرے آلات بھی بند ہوئے تھے؟")
    else:
        second=say("What changed just before the fault, including any sound or code?","Maslay se pehle koi awaaz, code ya tabdeeli yaad hai?","خرابی سے پہلے کوئی آواز یا کوڈ یاد ہے؟")
    qs.append(second)
    if t.pro:
        qs.append(say("Which subsystem, IC marking or fault code appears in existing service records?","Pehli service report mein kis stage, IC marking ya fault code ka zikr hai?","پچھلی رپورٹ میں کون سا حصہ یا کوڈ درج ہے؟"))
    if not t.quick and len(qs)<3 and t.model:
        qs.append(say("Has this happened before, or after servicing?","Kya pehle bhi aisa hua ya service ke baad hua?","کیا پہلے بھی ایسا ہوا؟"))
    if not t.model:
        qs.append(say("What model is listed? An existing cropped front-panel photo is optional. Hide serial numbers. Unknown is fine.","Model kya hai? Pehle se maujood front panel ki photo bhi bhej sakte hain. Serial number chhupa dein. Maloom na ho to 'pata nahi' likhein.","ماڈل کیا ہے؟ سامنے کی پہلے سے موجود تصویر اختیاری ہے۔ سیریل نمبر چھپا دیں۔"))
    if not t.quick and len(qs)<5:
        qs.append(say(*ODOR))
    if t.quick: qs=qs[:2]
    minimum=1 if t.quick else 2

    local=path(t) if not (key or micro or board or monitor or photo) else None
    if key:
        charge=key if callable(key) else None
        if charge:key=charge()
        try:
            memory=" | ".join(f"{k[:40]}={v[:65]}" for k,v in brief(m[:-3],t.replies[:-3]).items()) if len(m)>4 else ""
            summary=(t.device+" "+t.model[:70]+" | Observations: "+memory[:550]
                     +(" | Earlier visit only: "+t.prior[:180] if t.prior else "")
                     +(" | "+ref["scope"]+" "+ref["title"]+": "+ref["note"] if ref else ""))
            if correction(m[-1]):
                summary+=" | Latest message corrects the name only. Acknowledge it and return to the original symptom."
            history=["Any physical danger reported?" if q in CAUTION else q for q in t.replies]
            def request(secret,context):
                return respond(context,m,history,t.pro,secret,photo,len(m)>=15 or (t.quick and n>=4),t.language,interview=True)
            try:
                a,s,d=request(key,summary)
            except ValueError as rejected:
                if not charge or photo or "withheld" not in str(rejected):raise
                # A single fresh generation, never a replay of rejected text.
                info=turn_info.get()
                before=(info or {}).get("usage")
                retry_key=charge()
                if info is not None:info.pop("usage",None)
                try:
                    a,s,d=request(retry_key,summary+" | Rephrase in plain words. No numbers, part names, commands or procedures. Ask only about the timing or last visible behavior if still unclear.")
                finally:
                    if before and info is not None:
                        usage=info.get("usage")
                        if usage:
                            for field in ("prompt_tokens","completion_tokens","total_tokens"):
                                usage[field]+=before[field]
                        else:info["usage"]=before
            if s=="Safety clarification":
                if any(q in CAUTION for q in t.replies):return STOP,"Safety",True
                return say(*CAUTION),s,False
            if s.startswith("Groq") and not d and not photo and not micro:
                # The entire reply has passed safety screening. Salvage one independent question.
                candidates=[v.strip() for v in re.findall(r"[^?؟]+[?؟]",a)] or [a]
                # Acknowledging a previous symptom is not asking it again.
                def focus(q):
                    return topic(re.split(r"[.!۔]\s+",q.strip())[-1])
                seen=set(known)|set(map(focus,t.replies))
                def usable(q):
                    if re.search(r"\b(?:aur (?:kya|koi|kab|kis)|and (?:did|was|what|when|how|is|does))\b",q,re.I):return False
                    if not re.search(r"\bbeep|alarm",context) and re.search(r"beep (?:kis|kab|kitni)|when (?:did|was).*beep|beep pattern",q,re.I):return False
                    if q in t.replies or re.search(r"\bclock\b",q,re.I):return False
                    if focus(q) and focus(q) in seen:
                        # A follow-up on timing or a pattern can add evidence to the same topic.
                        if not re.search(r"\b(when|how long|pattern|interval|how often|kab|kitni|kitna|waqfa)\b|کتنی|کب",q,re.I):return False
                    if focus(q)=="alarm" and re.search(r"\bbeep",context):return False
                    return not re.match(r"^(?:and|or|aur|ya)\b",q,re.I)
                a=next((q for q in candidates if usable(q)),"")
            if s.startswith("Groq") and not d and not photo and (not a or len(re.findall("[?؟]",a))>1 or a in t.replies or (micro and (topic(a) in known or (topic(a) and topic(a) in map(topic,t.replies))))):
                if turn_info.get() is not None:turn_info.get()["fallback"]="Duplicate or multiple questions filtered"

                s="Repeated"
            if photo and s.startswith("Groq") and d and n<=minimum and not t.quick:
                return a+"\n"+say("What symptom led to this photo?","Is tasveer se mutaliq kya masla dekha tha?","کیا مسئلہ دیکھا تھا؟"),"Groq + local",False
            if d and s.startswith("Groq") and not photo and n<=minimum and turn_info.get() is not None:
                turn_info.get()["fallback"]="More observations needed"
            if s=="Safety" or (s.startswith("Groq") and (photo or not d or n>minimum)):
                return a,s,d
        except ValueError as exc:
            if photo: raise
            if "withheld" in str(exc):
                reason="AI reply withheld by screening"
            elif "Groq request failed (HTTP" in str(exc):
                reason="AI request failed. Your message is still available."
            elif "Free request limit" in str(exc) or "No complete response" in str(exc):
                reason="AI unavailable or rate limited"
            else: raise
            if turn_info.get() is not None:turn_info.get()["fallback"]=reason
        if turn_info.get() is not None and not turn_info.get().get("fallback"):
            turn_info.get()["fallback"]="No usable AI answer"
        return say("I couldn't get a reliable AI reply. Please resend your message or choose Local guide in AI settings.","AI se bharosemand jawab nahi mila. Message dobara bhejein ya AI settings mein Local guide chunein.","جواب دستیاب نہیں۔ دوبارہ بھیجیں یا مقامی رہنمائی منتخب کریں۔"),"AI unavailable",False
    if micro:
        return plan
    if local and len(m)<15 and not (t.prior and len(m)==1):return local
    if t.prior:
        qs.insert(0,say(*QUESTIONS["visit"]))
    if len(m)<15:
        for question in qs:
            if question not in t.replies and not (topic(question) and (topic(question) in known or topic(question) in map(topic,t.replies))):
                return question,"Local interview",False
    second_answer=observations[1] if len(observations)>1 else ""
    if monitor and lit:
        second_answer=next((v for q,v in zip(t.replies,m[1:]) if topic(q)=="menu"),second_answer)
    yes=yesno(second_answer) is True
    if board and "download" in second_answer.lower():
        area=say("Download mode was reported. Boot configuration is more relevant than total power loss.","Download mode report hua. Power loss se zyada boot configuration ka imkaan hai.","بوٹ کی ترتیب کا مسئلہ ممکن ہے۔")
    elif cold and re.search("cool|thand|warm",context) and not yes:
        area=say("Door closure is unconfirmed. Compare seal and cooling performance in the service record.","Darwaza poora band hona confirm nahi. Technician se seal aur cooling ka jaiza lein.","دروازے اور ٹھنڈک کی تصدیق ضروری ہے۔")
    elif dark and yes and not lit and not board:
        area=say("Other devices also lost power. A shared outage fits better than an isolated component failure.","Doosri cheezen bhi band thin. Pehle mushtarka bijli ki bandish ka imkaan dekhein.","دوسرے آلات بھی بند تھے۔ مشترکہ بجلی کا مسئلہ ممکن ہے۔")
    elif monitor and lit and yes:
        area=say("A visible menu supports a working display path. Input selection or signal source is more plausible.","Menu dikh raha tha. Input ya signal source ka masla zyada mumkin hai.","مینو نظر آیا۔ سگنل کا مسئلہ ممکن ہے۔")
    elif dark and not lit and not board:
        area=say("A dark panel alone cannot distinguish supply loss from a failed display.","Band panel se akelay bijli aur display ki kharabi mein farq tay nahi hota.","بند پینل سے بجلی اور ڈسپلے کا فرق واضح نہیں۔")
    elif cold and lit and re.search("cool|thand|warm|ٹھنڈ",context):
        area=say("A cold freezer with a warm fridge suggests uneven airflow.","Freezer thanda aur fridge garam ho to hawa ki gardish ka masla mumkin hai.","ہوا کی گردش متاثر ہو سکتی ہے۔")
    else:
        area=say("The observations do not confirm a single fault.","Abhi kisi ek kharabi ki tasdeeq nahi hui.","خرابی کی تصدیق نہیں ہوئی۔")
    if t.pro and not (dark and yes and not board):
        area+=" "+("USB bridge / boot configuration / regulator" if board else "Door interlock status / control logic" if micro and lit else "Standby regulator / controller IC / display path" if dark else "Control logic / output stage")+" · "+say("Candidates only. Match service records before ordering parts.","Sirf imkanaat hain. Parts se pehle service record se tasdeeq karein.","پرزے لینے سے پہلے تصدیق کریں۔")
    return area+" "+say("Keep the casing closed. Share this timeline with a qualified technician and request a diagnosis and quote.","Cover band rakhein. Technician ko ye record dikha kar wajah aur kharcha poochhein.","کور بند رکھیں۔ ماہر کو ریکارڈ دکھا کر خرچ پوچھیں۔"),"Local · preliminary",True
