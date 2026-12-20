"""Keep conversational turns out of evidence and choose questions from reported symptoms."""
import re
from v4.memory import detect, GROUPS, topic, yesno

def intent(msg):
    s=msg.strip(" .!?؟,").lower()
    if re.fullmatch(r"h+i+|hey+|he+l+o+|helo+|hallo|hy|good (?:morning|evening|afternoon)|sala+m|aoa|ass?ala+m[ou ]*ala+i?kum|سلام|how are you|kaise ho",s):
        return "Greeting"
    if re.fullmatch(r"what( do you mean)?|sorry|why|matlab|kia|kya( matlab)?|samajh nahi (aya|aaya|ayi)|(?:k[ao]n ?s[ai]|which) (clock|screen|light|code|beep|button)|کیا",s):
        return "Explanation"

def device(t):
    parts=t.device.split(" / ")
    return next((d for ds in GROUPS.values() for d in ds if d in parts),None) or next((match["device"] for x in t.messages if (match:=detect(x))),"")

def chat(t):
    kind=intent(t.messages[-1])
    if not kind:return
    name=device(t)
    ru=t.language=="Roman Urdu"
    if t.language=="اردو":
        a="سلام! آپ کس بارے میں بات کرنا چاہتے ہیں؟" if kind=="Greeting" else "صرف پہلے سے دیکھی ہوئی بات بتائیں۔ یاد نہ ہو تو کوئی بات نہیں۔"
    elif kind=="Greeting":
        name=""
        a=("Salam! "+(f"{name} ke baare mein kya jaanna chahte hain?" if name else "Aapko kis cheez mein madad chahiye?")) if ru else ("Hi! "+(f"What would you like to know about your {name}?" if name else "How can I help?"))
    elif not t.replies:
        a="Bas apne lafzon mein batayein ke aap kya jaanna chahte hain." if ru else "Tell me in your own words what you'd like help with."
    else:
        q=t.replies[-1]
        if "clock" in (q+" "+t.messages[-1]).lower() and name in ("UPS","Solar inverter","Printer"):
            a=f"Ghadi ki baat nahi thi. {name} par koi light nazar aayi thi?" if ru else f"I meant a status light on the {name}. Was one visible?"
        elif topic(q)=="code":
            a="Code se murad error ke saath likha number ya lafz hai. Yaad nahi to 'pata nahi' likhein." if ru else "I mean the number or words beside the error. ‘Not sure’ is fine."
        elif "beep" in q.lower():
            a="Beeps ke darmiyan waqfa yaad hai? Dobara chalane ki zaroorat nahi." if ru else "Do you remember pauses between sounds? No need to run it again."
        else:
            a=("Sirf jo pehle dekha tha woh batayein. Yaad na ho to 'pata nahi' keh sakte hain. " if ru else "Just go by what you remember. ‘Not sure’ is fine. ")+q[:240]
    return a,kind,False

# The choices distinguish failures of different functions, even when the complaint is vague.
FOCUS={
"Fan":("no movement, slow rotation or noise","pankhay ka rukna, dheema chalna ya awaaz"),
"Water pump":("a silent motor or no water flow","motor khamosh thi ya pani nahi aa raha tha"),
"Air conditioner":("airflow or cooling","hawa nahi aa rahi thi ya thandi nahi thi"),
"Water dispenser":("flow, cooling or heating","pani ke bahaao, cooling ya heating"),
"Washing machine":("filling, washing, draining or spinning","pani bharne, dhulai, pani nikalne ya spin"),
"Router":("missing Wi-Fi or connected without internet","Wi-Fi gayab tha ya connect hone par internet nahi tha"),
"Network switch":("one port or the entire network","ek port ya poore network"),
"Smartphone":("charging, startup or touch","charging, phone start hone ya touch"),
"Tablet":("charging, screen or apps","charging, screen ya apps"),
"Smartwatch":("charging, pairing or tracking","charging, pairing ya tracking"),
"Smart speaker":("voice recognition, connection or sound","awaaz pehchanne, connection ya sound"),
"Camera":("focus, capture or storage","focus, tasveer lene ya save karne"),
"Laptop":("charging, startup or a blank panel","charging, startup ya khaali screen"),
"Desktop":("startup, video or loading the operating system","startup, video ya Windows load hone"),
"Headphones":("pairing, one side silent or both","pairing, ek taraf ya dono taraf ki awaaz"),
"Soundbar":("the audio input or all sound","ek input ya har source ki awaaz"),
"Projector":("the projected picture, focus or input","tasveer, focus ya input"),
"Charger":("no charging or intermittent charging","charging ruk gayi thi ya baar baar toot rahi thi"),
"DC-DC converter":("missing output or unstable output","output gayab tha ya badal raha tha"),
"Multimeter":("one range or all readings","ek range ya tamam readings"),
"Oscilloscope":("one channel, triggering or the entire trace","channel, trigger ya poori waveform"),
"Raspberry Pi":("boot activity or video output","boot ya video output"),
"Refrigerator":("cooling, noise or water leakage","cooling, awaaz ya pani ke leak"),
}

def path(t):
    name=device(t)
    ru=t.language=="Roman Urdu"
    if t.language=="اردو":return
    text=" ".join(t.messages).lower()
    asked={topic(q) for q in t.replies}
    def ask(en,roman):
        a=roman if ru else en
        if a not in t.replies:return a,"Local interview",False
    def review(en,roman):
        return (roman if ru else en),"Local · preliminary",True
    def has(pattern):return bool(re.search(pattern,text))
    if name in ("UPS","Solar inverter"):
        alarm=bool(has(r"\b(?:beep|alarm|bip)\w*\b") and not has(r"no (?:beep|alarm)|(?:beep|alarm) nahi")) or any(topic(q)=="alarm" and yesno(v) is True for q,v in zip(t.replies,t.messages[1:]))
        code=has(r"\b(?:[efw]-?\d{1,4}|(?:fault|error|code) *[:#-]? *\d+)\b")
        if has("error|fault|warning|code") and not has("code (?:ka )?(?:yaad nahi|pata nahi|unknown|nahi)|no (?:error|code)") and not code and "code" not in asked:
            return ask(f"What exact error code or message did the {name} show?",f"{name} par error ke saath kya number ya paigham likha tha?")
        if alarm and not has("continuous|constant|waqf|lagata|ruk ruk|interval|every|musalsal|seconds?") and "pattern" not in asked:
            return ask("Was the beep continuous or spaced out?","Aap ne beep ka zikr kiya. Awaaz lagataar thi ya waqfay se aa rahi thi?")
        if not alarm and "alarm" not in asked and not code and not has("no beep|beep nahi|no alarm"):
            return ask(f"Did the {name} sound an alarm?",f"{name} se koi beep sunai di thi?")
        if "backup" not in asked and not has("on battery|on utility power|bijli (?:gayi|thi)|backup par"):
            prefix=("Koi baat nahi. " if ru else "That's fine. ") if "pata nahi" in t.messages[-1].lower() else ""
            return ask(prefix+"Was this on utility power or battery backup?",prefix+"Us waqt bijli aa rahi thi ya backup par tha?")
        if not t.quick and not t.model and "model" not in asked and not has(r"inverex\s+\d"):
            return ask("Alarm meanings depend on the model. Which model do you remember?","Alarm ka matlab model par depend karta hai. Kaunsa model yaad hai?")
        if t.pro and "load history" not in asked:
            return ask("What load history was logged at the fault?","Fault ke waqt load history mein kya record hua tha?")
        if code and not alarm:
            return review("The error code needs the exact model's fault table. Record whether backup failed at the same time. It does not by itself identify a bad battery.","Error ka matlab exact model ke manual se milega. Technician ko code aur backup ki halat batayein. Sirf code dekh kar battery kharab kehna theek nahi.")
        if alarm and has("backup par|on battery") and has("waqf|interval|every|ruk ruk"):
            return review("Intermittent beeps during backup can be a status alert. If output also dropped, a low battery or excess load is possible. Confirm the alarm pattern in the exact model manual before buying parts.","Waqfay se beep is baat ka signal bhi ho sakta hai ke UPS backup par tha. Agar saath output bhi ruk gaya tha to kam charge ya zyada load mumkin hai. Nayi battery khareedne se pehle technician se isi model ke manual mein alarm ki tasdeeq karwayein.")
        if alarm:
            return review(f"{name} alarm meanings vary by model. Compare the recorded warning with its manual to distinguish backup operation, overload and low battery. A battery fault is unconfirmed. Keep the case closed.",f"{name} ka alarm akela battery ki kharabi sabit nahi karta. Backup mode, zyada load aur kam charge ke alerts alag ho sakte hain. Technician ko alarm ki timing aur model batayein taake manual se tasdeeq ho. Cover band rakhein.")
        return review(f"For this {name}, the key distinction is whether output failed only during backup or also on utility power. Ask for a service assessment before buying a battery.",f"{name} mein sirf backup ka masla ho to battery aur charging ka jaiza zaroori hai. Bijli ke saath bhi output na ho to wajah aur ho sakti hai. Battery khareedne se pehle service ki rai lein.")
    if name=="Printer":
        branches=[
        ("jam|phans|atak|feed", "Where did the paper stop?","Kaghaz kis jagah atka tha?","Paper feed or alignment may be involved. The stopping point helps locate the obstruction.","Kaghaz rukne ki jagah se feed ya alignment ka masla samajh aa sakta hai."),
        ("offline|queue|wi-?fi|usb|pending","Was the printer unavailable on all devices?","Kya printer sab devices par offline tha?","One affected computer points to its print queue. All devices losing access suggests a connection issue.","Sirf ek computer mutasir ho to uski print queue, sab mutasir hon to printer ka connection zyada aham hai."),
        ("blank|khaali|khali|faded|pheek","Was the page completely blank or streaked?","Safha bilkul khaali tha ya lakeerain thin?","Paper is feeding. Ink or toner delivery is more relevant than connectivity. Compare the cartridge status in the printer software.","Kaghaz nikal raha hai. Printer software mein ink ya toner ka status dekhein. Khaali print ki wajah cartridge bhi ho sakti hai."),
        ("no power|on nahi|light nahi|bilkul band","Did the printer shut down during a job?","Kya printer print ke darmiyan band hua tha?","If the panel stayed dark, ask for a power assessment before replacing cartridges.","Agar panel bhi band tha to cartridge badalne se pehle technician se power ka jaiza lein.")]
        for pattern,en,r,final,fr in branches:
            if has(pattern):return ask(en,r) or review(final,fr)
        if has("error|code") and "code" not in asked:
            return ask("What error code appeared on the printer?","Printer par kya error code tha?")
        if has("on hai|on tha|powered on|light on|print nahi nikal"):
            return ask("Did the printer take any paper?","Kya printer ne kaghaz andar kheencha tha?") or review("If the paper never moved, compare the queue status and paper feed warning. A cartridge fault is unconfirmed.","Agar kaghaz nahi chala to print queue aur paper feed ka paigham aham hai. Cartridge ka masla sabit nahi hua.")
        return (ask("Was the printer off, or on but not printing?","Printer bilkul band tha ya on tha magar print nahi nikal raha tha?") or
                ask("What happened to the last print job in the queue?","Aakhri print bhejne par computer par kya paigham aaya tha?") or
                review("The print job status is unclear. Look at the saved queue for an offline message or a paper warning before ordering parts.","Print rukne ki wajah abhi wazeh nahi. Computer ki print queue mein offline ya paper ka paigham dekhein. Abhi parts badalne ka saboot nahi."))
    if name in FOCUS and not (name=="Refrigerator" and has("cool|thand|warm")):
        en,r=FOCUS[name]
        # Prefer specific observations to a category prompt when the symptom is known.
        branches=[
            ("Router Network switch",r"internet|offline|wi-?fi","Did other devices lose internet at the same time?","Kya us waqt baqi devices ka internet bhi band tha?","One device suggests a client issue. A shared loss points to the router or provider.","Ek device par masla ho to uski settings, sab par ho to router ya provider ka imkaan hai."),
            ("Smartphone Tablet Laptop Smartwatch Charger",r"charg","Was a charging symbol visible earlier?","Kya pehle charging ka nishan dikh raha tha?","A charging icon without increasing charge suggests a different fault from no charger detection. Battery failure is unconfirmed.","Nishan aane ke bawajood charge na barhna aur charger detect na hona alag maslay hain. Battery ki kharabi abhi sabit nahi."),
            ("Air conditioner",r"cool|thand|warm","Was airflow still strong?","Hawa pehle jitni tez aa rahi thi?","Weak airflow points toward air circulation. Strong but warm air warrants a cooling assessment.","Kam hawa ho to airflow aur tez magar garam hawa ho to cooling system ka jaiza zaroori hai."),
            ("Washing machine",r"spin|drain|pani","Was water left in the drum?","Kya drum mein pani reh gaya tha?","Retained water points to drainage before spin. An empty drum shifts attention to balance or cycle settings.","Pani reh gaya tha to drainage ka imkaan hai. Drum khaali tha to load balance ya cycle setting aham hai."),
            ("Fan Water pump",r"slow|dheema|hum|awaaz|ruk|band|nahi chal","Was a humming sound audible?","Kya halki bhinbhinaahat sunai di thi?","A hum with no motion warrants motor or drive inspection. Silence alone does not confirm motor failure.","Awaaz ke saath harkat na ho to motor ya drive ka jaiza lein. Khamoshi se motor ki kharabi sabit nahi hoti."),
            ("Laptop Desktop Raspberry Pi Projector",r"blank|black|screen|video|boot","Was the startup logo ever visible?","Kya shuru mein logo nazar aaya tha?","A visible logo helps separate a later startup failure from no video at all.","Logo nazar aana baad ke startup maslay ko bilkul video na aane se alag karta hai.")]
        for devices,pattern,q,qr,final,fr in branches:
            if name in devices and has(pattern):
                return ask(q,qr) or review(final,fr)
        return (ask(f"Which best describes the {name} issue — {en}?",f"{name} mein kya masla tha — {r}?") or
                ask(f"At what point did the {name} last work normally?",f"{name} aakhri baar kis marhalay tak theek chala tha?") or
                (ask("What fault code is in the service log?","Service log mein kya fault code tha?") if t.pro else None) or
                review(f"The {name} fault is still uncertain. A service note should identify the affected function ({en}) and when it stopped. No part is confirmed faulty.",f"{name} ka koi part abhi kharab sabit nahi hua. Technician ko batayein ke masla kis kaam mein tha ({r}) aur kab shuru hua."))
