from html import escape
from datetime import datetime, timezone
from uuid import uuid4
import secrets
import streamlit as st
from .consult import GROUPS, respond, STOP, hazard
from .history import History, pdf, passport
from .cloud_ui import connect


def bubble(text, user=False):
    with st.chat_message("user" if user else "assistant"):
        st.markdown('<div dir="auto" class="reply">'+escape(text)+'</div>',unsafe_allow_html=True)


def studio():
    s=st.session_state
    s.setdefault("vault",secrets.token_urlsafe(32))
    s.setdefault("consult_id",str(uuid4()))
    cid=s.consult_id
    log=s.setdefault("consult_log",[])
    locked=bool(log)
    from .identity import identity
    from .pilot_ui import DEMO, quote_panel
    sample=s.get("sample")
    with st.sidebar:
        language=st.selectbox("Response language",["English","Roman Urdu","اردو"],key="language"+cid,disabled=locked)
    cloud=connect()
    with st.sidebar:
        if st.button("＋ New conversation",use_container_width=True):
            for name in ("consult_log","consult_id","summary_report","consult_photo","sample","demo_start"):
                s.pop(name,None)
            st.rerun()
        st.caption("Save your private recovery key before leaving to reopen saved passports.")
        if st.checkbox("Reveal recovery key"):
            st.code(s.vault,language=None)
        st.caption("Open History for saved reports or Workshop for model-specific manuals.")
    status="SIMULATED CASE" if sample else "GROQ CONNECTED" if cloud else "LOCAL GUIDE"
    headings={"English":("What needs fixing?","Start with a symptom. Leave the technical details to us."),
        "Roman Urdu":("Kis cheez mein masla hai?","Apni device aur us ka masla apne alfaaz mein likhein."),
        "اردو":("کیا مسئلہ پیش آ رہا ہے؟","اپنی ڈیوائس اور اس کا مسئلہ اپنے الفاظ میں بیان کریں۔")}
    identity(status,*headings[language])
    if not locked and not sample:
        st.markdown('<div class="step">TRY A CASE &nbsp; / &nbsp; SIMULATED DEMOS</div>',unsafe_allow_html=True)
        for col,name in zip(st.columns(3),DEMO):
            if col.button(name,use_container_width=True):
                s.sample=name
                s.demo_start=True
                st.rerun()
    if sample:
        st.caption("Simulated case · Local only · Choose New conversation to leave the demo.")
    mode=st.radio("Guidance",["Consumer","Professional"],horizontal=True,disabled=locked,key="role"+cid)
    pro=mode=="Professional"
    st.caption("Technical assessment · fault isolation and evidence gaps" if pro else "Plain language · safe checks and when to call a technician")
    with st.expander("Device details · optional",expanded=False):
        col1,col2=st.columns(2)
    group=col1.selectbox("Category (optional)",["Auto"]+list(GROUPS),disabled=locked,key="group"+cid)
    device=col2.selectbox("Device",["Auto"]+GROUPS.get(group,[])+["Other / custom"],disabled=locked,key="item"+cid+group)
    custom=st.text_input("Device name and model",disabled=locked,key="custom"+cid) if device=="Other / custom" else ""
    target=custom.strip() or (group if device in ("Auto","Other / custom") else device)
    if sample:
        target=DEMO[sample][0]
    if not log and not sample:
        st.caption("Try “Mera fridge chal raha hai lekin cooling nahi ho rahi” or “My laptop screen goes black after startup.”")
    if log:
        st.progress(1.0 if log[-1][3] else min(.85,len(log)*.25),text="Assessment ready" if log[-1][3] else f"Gathering evidence · {len(log)} of 8 turns used")
        if log[-1][1]!=STOP and not s.get("saved_"+cid) and st.button("Undo last answer"):
            log.pop()
            s.pop("summary_report",None)
            st.rerun()
    for question,answer,source,done in log:
        bubble(question,True)
        if source=="Safety":
            from .languages import TEXT
            st.error(TEXT[language][0] if language in TEXT else STOP)
        else:
            bubble(answer)
        st.caption(source)
    finished=locked and log[-1][3]
    if finished:
        st.subheader("Technician handoff")
        st.caption("Reported observations · No independently verified fault")
        notes="\n".join(f"{i+1}. {row[0]}" for i,row in enumerate(log))
        st.markdown('<div dir="auto" class="reply">'+escape(notes)+'</div>',unsafe_allow_html=True)
        report=s.setdefault("summary_report",{"Case":cid,"Generated UTC":datetime.now(timezone.utc).isoformat(),
            "Model":target if target!="Auto" else "Device described below","Device":group if group!="Auto" else "General intake",
            "Mode":mode,"Symptoms":log[0][0],"Safety":STOP if log[-1][1]==STOP else "No physical work authorised.",
            "Assessment":log[-1][1],"Recorded observations":"\n".join(f"{row[1]}\nReported: {log[i+1][0]}" for i,row in enumerate(log[:-1])) or "No follow-up observations",
            "Reported outcome":"Unconfirmed","Limitations":"Preliminary guidance only. "+log[-1][2]})
        if sample:
            report["Limitations"]="SIMULATED DEMO · No physical fault verified."
        if log[-1][1]!=STOP and not s.get("saved_"+cid):
            report["Quote"]=quote_panel(cid,bool(sample))
            report["Reported outcome"]=st.selectbox("Case outcome",["Unresolved","Referred to technician","Resolved by user","Repair completed"],key=cid+"out")
        st.download_button("Download handoff · HTML",passport(report).encode(),"handoff.html","text/html")
        if not any('\u0600' <= c <= '\u06ff' for c in str(report)):
            st.download_button("Download passport · PDF",pdf(report),"passport.pdf","application/pdf")
        st.caption("Saving includes the conversation text. Photos are excluded.")
        db=History()
        if not any(r["Case"]==cid for r in db.list(s.vault)) and st.button("Save to history"):
            db.save(s.vault,report)
            s["saved_"+cid]=True
            st.rerun()
        if s.get("saved_"+cid):
            st.success("Saved · Open History to find this passport.")
        return
    online=not sample and cloud and st.toggle("Use Groq for this conversation",value=True,key="online"+cid)
    upload=None
    consent=False
    if online:
        st.caption("Sending shares your device, mode and this conversation with Groq. Avoid personal details.")
        with st.expander("＋ Attach a device photo"):
            upload=st.file_uploader("JPEG or PNG · 5 MB",type=["jpg","jpeg","png"],key=cid+str(len(log)))
            consent=st.checkbox("Send this photo to Groq with my message",key="ok"+cid+str(len(log)))
    else:
        st.caption("Basic local rules · For conversational AI and photos, connect Groq in the sidebar.")
    quick=None
    if log and not online:
        options={"English":["Yes","No","Unsure"],"Roman Urdu":["Haan","Nahi","Pata nahi"],"اردو":["ہاں","نہیں","معلوم نہیں"]}[language]
        for col,option in zip(st.columns(3),options):
            if col.button(option,use_container_width=True):
                quick=option
    message=st.chat_input("Describe your device and issue…" if not log else "Reply here…",max_chars=600,key="input"+cid)
    if sample and s.pop("demo_start",False):
        message=DEMO[sample][1]
    message=quick or message
    if message and message.strip():
        if upload and not consent:
            st.warning("Confirm photo sharing or remove the attachment, then send again.")
            return
        if "gsk_" in message+target:
            st.error("Remove the API key from the conversation.")
            return
        try:
            with st.spinner("Reviewing your observations…"):
                answer,source,done=respond(target,[x[0] for x in log]+[message],[x[1] for x in log],pro,
                    s.groq_session if online else "",upload.getvalue() if upload else None,language=language)
            log.append((message,answer,source,done))
            st.rerun()
        except ValueError as exc:
            st.warning(str(exc))
