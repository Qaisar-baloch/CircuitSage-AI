import streamlit as st
from html import escape
from .cloud import chat, complete, test_vision, STOP


def disconnect():
    for k in list(st.session_state):
        if k.startswith(("groq_", "dialog_")):
            del st.session_state[k]


def connect():
    state=st.session_state
    with st.sidebar:
        st.subheader("Groq AI")
        if state.get("groq_connected"):
            st.success("Chat connected · GPT-OSS 20B")
            st.caption("Test vision sends a generated blue square to Groq. No personal photo is used.")
            if st.button("Test vision"):
                state.groq_vision=False
                try:
                    test_vision(state.groq_session)
                    state.groq_vision=True
                except ValueError as exc:
                    st.error(str(exc))
            if state.get("groq_vision"):
                st.success("Vision passed · Blue square identified")
            st.button("Disconnect and clear chat",on_click=disconnect)
            return True
        st.caption("Optional · Local questions work without a key.")
        with st.expander("Connect Groq"):
            st.markdown("[Organization limits](https://console.groq.com/settings/limits) · [Project limits](https://console.groq.com/settings/project/limits)")
            st.caption("Test connection sends a greeting to GPT-OSS 20B. Test vision separately after connecting.")
            key=st.text_input("Groq API key",type="password",key="groq_key")
            free=st.checkbox("I verified this organization uses the Free Plan with billing disabled.",key="groq_free")
            if st.button("Test connection", disabled=not (free and key.strip())):
                try:
                    with st.spinner("Checking Groq with a sample greeting…"):
                        complete(key.strip(),[dict(role="user",content="Reply with just OK.")])
                    state.groq_session=key.strip()
                    state.groq_connected=True
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
    return False


def conversation(case):
    state=st.session_state
    cid=case["case_id"]
    turns=state.setdefault("dialog_"+cid,[])
    with st.container(border=True):
        st.subheader("Chat with Groq")
        st.caption("AI suggestions are unverified. Use existing observations. Chat stays out of saved passports.")
        for question, answer in turns:
            with st.chat_message("user"):
                st.markdown('<div class="record">'+escape(question)+'</div>',unsafe_allow_html=True)
            if answer.endswith(STOP):
                st.error(answer)
                st.caption("Review paused. This message does not establish a fault. For an immediate hazard, stay clear and seek qualified help.")
                st.stop()
            with st.chat_message("assistant"):
                st.markdown('<div class="record">'+escape(answer)+'</div>',unsafe_allow_html=True)
        st.caption("Send shares the model, device type, mode, submitted symptoms, recent chat and any attached photo with Groq. Crop out names and serial numbers.")
        with st.form("cloud_"+cid,clear_on_submit=True):
            message=st.text_input("Message",max_chars=600,placeholder="The light was on but the screen was blank. Why?")
            photo=st.file_uploader("Optional photo for Groq • 5 MB",type=["jpg","jpeg","png"])
            agree=st.checkbox("I agree to send this photo to Groq if attached.")
            send=st.form_submit_button("Send to Groq")
        if send:
            if photo and not agree:
                st.warning("Attach the photo again and tick consent to send it.")
                return
            if not message.strip() and not photo:
                st.warning("Enter a question or attach a photo.")
                return
            context=" | ".join([case["device_profile"],case["model"] or "Unknown",case["mode"],case["symptoms"][0]["description"]])
            try:
                with st.spinner("Reviewing your case…"):
                    answer=chat(state.groq_session,context,turns,message,photo.getvalue() if photo else None)
                turns.append((message+(" [Photo]" if photo else ""),answer))
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
