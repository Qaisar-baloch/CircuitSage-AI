from html import escape
import streamlit as st
from .guide import choose, QUESTIONS

def banner():
    st.markdown("""<style>
    .block-container{padding-top:3.8rem;max-width:1120px}
    [data-testid=stSidebar]{background:#edf4f5}
    h1,h2,h3{color:#102f43;letter-spacing:-.025em}
    .hero{border-radius:18px;background:linear-gradient(115deg,#102d43,#075e60);padding:26px 30px;color:white;margin-bottom:20px}
    .hero small{color:#91ead3;letter-spacing:2px;font-weight:700}
    .hero strong{display:block;font-size:32px;letter-spacing:-1px;margin:6px 0}
    [data-testid=stMetric]{background:#e5f6ef;color:#114839;padding:16px;border-radius:12px}
    button[kind=primary],button[kind=primaryFormSubmit]{background:#087567;border-color:#087567}
    .record{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.55;margin-bottom:12px}
    </style><div class="hero"><small>CIRCUITSAGE AI &nbsp; / &nbsp; PAKISTAN</small><strong>Device diagnostics</strong>Describe the issue, compare costs and keep a repair record.</div>""",unsafe_allow_html=True)


def interview(case):
    state = st.session_state
    cid = case["case_id"]
    answers = state.setdefault("answers_"+cid,{})
    slot = "pending_"+cid
    history = []
    with st.container(border=True):
        st.subheader("Diagnostic assistant")
        st.caption("Use observations you already have. No new physical tests are needed.")
        for name, response in answers.items():
            question, yes, no = QUESTIONS[name]
            reason = {"Yes":yes,"No":no,"Unsure":"Still unknown."}[response]
            history.append(f"{question} — {response}. {reason}")
            st.write(history[-1])
        if slot not in state:
            if st.button("Ask next question",type="primary"):
                state[slot] = choose(case["device_profile"],case["symptoms"][0]["description"],answers)
                st.rerun()
        else:
            name, method = state[slot]
            st.caption(method)
            if name:
                st.write(QUESTIONS[name][0])
                for col, answer in zip(st.columns(3),["Yes","No","Unsure"]):
                    if col.button(answer,key=cid+name+answer,use_container_width=True):
                        answers[name] = answer
                        del state[slot]
                        state.pop("draft",None)
                        st.rerun()
            else:
                st.info("Review your observations and generate the passport. Unresolved faults need qualified assessment.")
    return "\n".join(history)


def preview(report):
    with st.container(border=True):
        st.caption("CIRCUITSAGE  /  DIGITAL REPAIR PASSPORT")
        st.subheader(str(report["Model"]) + " · " + report["Device"].replace("_"," ").title())
        st.caption(report["Generated UTC"][:10]+"  ·  "+report["Case"][:8].upper())
        for label in ["Symptoms","Safety","Assessment","Recorded observations","Quote","Reported outcome"]:
            if label in report:
                st.markdown("**"+label+"**")
                st.markdown('<div class="record">'+escape(str(report[label]))+'</div>',unsafe_allow_html=True)
        with st.expander("Sources and technical details"):
            for label in ["Evidence","Search","Identification","Component","Limitations","Trace"]:
                if label in report:
                    st.markdown('<div class="record">'+escape(label+"\n"+report[label])+'</div>',unsafe_allow_html=True)
