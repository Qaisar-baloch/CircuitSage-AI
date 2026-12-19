"""Local CircuitSage foundation UI. No external AI provider is called."""

from __future__ import annotations

import sys
import secrets
sys.path.extend(["src", "work/lib"])
import streamlit as st
from circuitsage.agents import orchestrate, safety
from circuitsage.history import History, passport, pdf
from circuitsage.pilot import SOURCES, Quote, reference

from circuitsage.contracts import (
    DEEP_PROFILES,
    PROFILE_CATEGORY,
    DeviceCategory,
    DeviceProfile,
    DiagnosticCase,
    DiagnosticProfile,
    Symptom,
    UserMode,
)
from circuitsage.engine.diagnostics import diagnose


st.set_page_config(page_title="CircuitSage AI", page_icon="🔧", layout="wide")
from circuitsage.studio import studio
st.sidebar.markdown('<div class="brand">◈ Circuit<span>Sage</span></div>',unsafe_allow_html=True)
page = st.sidebar.radio("CircuitSage", ["Assistant", "Workshop", "Virtual Lab", "History"],label_visibility="collapsed")
if page == "Virtual Lab":
    from circuitsage.bench import lab
    lab()
    st.stop()
if page == "History":
    from circuitsage.pilot_ui import library
    library()
    st.stop()
if page == "Assistant":
    studio()
    st.stop()
from circuitsage.views import banner, preview
banner()
from circuitsage.cloud_ui import connect
connected = connect()
guided = ""
PROFILE_LABELS = {
    DeviceProfile.WASHING_MACHINE: "Washing machine",
    DeviceProfile.FAN: "Fan",
    DeviceProfile.LED_MONITOR: "LED monitor",
    DeviceProfile.LOW_VOLTAGE_DC_DC_CONVERTER: "Low-voltage DC-DC converter",
    DeviceProfile.ESP32_DEVELOPMENT_BOARD: "ESP32 development board",
}
CATEGORY_LABELS = {
    DeviceCategory.HOME_APPLIANCE: "Home appliances",
    DeviceCategory.ELECTRICAL_EQUIPMENT: "Electrical equipment",
    DeviceCategory.CONSUMER_ELECTRONICS: "Consumer electronics",
    DeviceCategory.POWER_ELECTRONICS: "Power electronics",
    DeviceCategory.EMBEDDED_SYSTEMS: "Embedded systems / PCB",
}

st.info("Workshop has five reference profiles for manual search and quotes. Choose Assistant in the sidebar for any device and conversational diagnosis.")
st.subheader("01   Device & symptoms")
device_profile = st.selectbox("Device", list(PROFILE_LABELS), format_func=PROFILE_LABELS.get)
category = PROFILE_CATEGORY[device_profile]
source = SOURCES[device_profile]
st.link_button(f"{source.model} · {source.section}", source.url)
with st.form("diagnostic_intake"):
    mode_label = st.radio("Choose your mode", ["Consumer", "Professional"], horizontal=True)
    mode = UserMode.CONSUMER if mode_label == "Consumer" else UserMode.PROFESSIONAL
    model = st.text_input("Exact model / revision (if known)", key=device_profile.value)
    symptom_label = st.selectbox(
        "Main symptom",
        ["Board not booting", "USB not detected", "No power", "Intermittent operation", "Other / not listed"]
        if device_profile == DeviceProfile.ESP32_DEVELOPMENT_BOARD else
        ["No power", "No video signal", "Intermittent operation", "Rapid battery drain", "Other / not listed"],
    )
    symptom_code = {
        "Board not booting": "boot_failure", "USB not detected": "usb_missing",
        "No power": "no_power", "No video signal": "no_video",
        "Intermittent operation": "intermittent_power",
        "Rapid battery drain": "rapid_battery_drain",
        "Other / not listed": "other",
    }[symptom_label]
    if device_profile == DeviceProfile.ESP32_DEVELOPMENT_BOARD and model.strip().casefold() == "esp32 devkitc v4":
        model = source.model
    symptom_details = st.text_area("Describe what you observed")

    st.subheader("Safety check")
    col1, col2 = st.columns(2)
    with col1:
        smoke = st.checkbox("Smoke or burning smell")
        hot = st.checkbox("Device or battery is unusually hot")
        swollen = st.checkbox("Battery looks swollen or damaged")
        shock = st.checkbox("Someone received an electric shock")
    with col2:
        liquid = st.checkbox("Liquid entered the device")
        exposed = st.checkbox("Exposed conductors are visible")
        mains = st.checkbox("Mains voltage or energized equipment is involved")

    submitted = st.form_submit_button("Run safe preliminary check", type="primary")

if submitted:
    st.session_state.pop("draft", None)
    deep = device_profile in DEEP_PROFILES
    case = DiagnosticCase(
        mode=mode,
        category=category,
        device_profile=device_profile,
        profile=DiagnosticProfile.DEEP if deep else DiagnosticProfile.BASIC,
        model=model.strip() or None,
        symptoms=(Symptom(code=symptom_code, description=symptom_details or symptom_label),),
        battery_swollen=swollen,
        smoke_or_burning_smell=smoke,
        unusually_hot=hot,
        liquid_exposure=liquid,
        shock_reported=shock,
        exposed_conductor=exposed,
        mains_voltage_involved=mains,
    )
    preliminary = diagnose(case).model_dump(mode="json")
    if safety(case) and not preliminary["safety_findings"]:
        preliminary["safety_findings"] = [dict(severity="stop",message="Possible hazard",action=safety(case))]
    st.session_state["last_result"] = preliminary
    st.session_state["last_case"] = case.model_dump(mode="json")

if "last_result" in st.session_state and st.session_state.last_case["device_profile"] == device_profile.value:
    result = st.session_state["last_result"]
    case = st.session_state["last_case"]
    st.divider()
    st.subheader("Preliminary result")
    st.caption(f"Case ID: {case['case_id']} · Mode: {case['mode']} · Profile: {case['device_profile']}")
    if not case.get("model"):
        st.warning("No exact model was entered. Model-specific guidance must wait until the model is confirmed.")
    is_blocked = any(item["severity"] == "stop" for item in result["safety_findings"])
    if is_blocked:
        st.error("Stop work and follow the safety referral below.")
        for finding in result["safety_findings"]:
            st.markdown(f"**{finding['message']}**\n\n{finding['action']}")
    elif result["hypotheses"]:
        st.warning("These are unverified possibilities, not a confirmed fault.")
        for item in result["hypotheses"]:
            st.markdown(f"**{item['title']}** — {item['rationale']}")
    else:
        st.info("There is not enough information for even a preliminary rule-based hypothesis.")

st.caption(
    "Do not open energized equipment or perform mains measurements. This preview is not certified repair advice. "
    "Manufacturer notes are manually curated. Confirm the model before use."
)
if "last_case" in st.session_state and st.session_state.last_case["device_profile"] == device_profile.value and not is_blocked:
    if reference(device_profile, case["model"] or ""):
        st.info(source.note)
        st.caption(source.section)
        if mode == UserMode.PROFESSIONAL and device_profile == DeviceProfile.LOW_VOLTAGE_DC_DC_CONVERTER:
            if st.checkbox("My existing record matches the guide’s PWM test conditions"):
                value = st.number_input("Recorded output (V)", value=None, format="%.3f")
                if value is not None:
                    st.write("Within documented range" if 3.227 <= value <= 3.427 else "Outside documented range. Request review.")
    elif case["model"]:
        st.warning("Model mismatch. No device-specific evidence available.")

st.subheader("02   Repair or replace?")
st.caption("Pakistan · Your quote in whole PKR. Leave unknown amounts blank. Enter 0 for waived fees.")
with st.container(key="quote_" + device_profile.value):
    left, right = st.columns(2)
    observed = left.date_input("Quote date")
    quantity = right.number_input("Part quantity", min_value=1, step=1)
    amounts = [col.number_input(label, min_value=0, value=None, step=1, key=device_profile.value + label)
               for col,label in zip(st.columns(4), ("Unit part price", "Labour", "Other fees", "Comparable replacement"))]
    quote = Quote(observed, amounts[0], quantity, *amounts[1:])
    total, delta = quote.compare()
    if total is None:
        st.info("Incomplete quote. Fill in parts, labour and fees to calculate a total.")
    else:
        st.metric("Quoted repair", f"PKR {total:,}")
        if delta is not None:
            st.write(f"Replacement minus repair = PKR {delta:,}. A positive difference means repair costs less.")
        st.caption("Compare warranty, downtime and expected life before deciding.")

db = History()
state = st.session_state
if "vault" not in state:
    state.vault = secrets.token_urlsafe(32)
with st.sidebar:
    st.header("Diagnostic history")
    st.caption("Save this private key before closing the tab. Anyone with it can access your saved cases on this computer.")
    if st.checkbox("Reveal key to copy privately"):
        st.code(state.vault, language=None)
    restore = st.text_input("Previous recovery key", type="password")
    if st.button("Restore history"):
        if len(restore) >= 32 and db.list(restore):
            state.vault = restore
            state.pop("draft", None)
            st.rerun()
        else:
            st.error("No saved cases found.")
    saved = db.list(state.vault)
    labels = {f"{r['Model']} | {r['Generated UTC'][:10]} | {r['Case'][:8]}":r["Case"] for r in saved}
    chosen = st.selectbox("Reopen a passport", ["Current"] + list(labels))
    if chosen != "Current":
        st.info("Viewing a saved passport below. Select Current to generate a new passport.")
    selected = labels.get(chosen,"Current")
    if selected != "Current" and st.button("Delete selected case"):
        db.delete(state.vault, selected)
        state.pop("draft", None)
        st.rerun()

if selected != "Current":
    report = next(r for r in saved if r["Case"] == selected)
else:
    report = None
    if "last_case" in state and state.last_case["device_profile"] == device_profile.value:
        active = DiagnosticCase.model_validate(state.last_case)
        st.subheader("03   Digital Repair Passport")
        st.caption("Uses the last submitted check and current quote. Submit again to change symptoms.")
        pairs = []
        manual = photo = None
        observation = outcome = ""
        if not is_blocked:
            manual = st.file_uploader("Exact model manual (PDF)", type=["pdf"], key="m"+device_profile.value)
            photo = st.file_uploader("Photo for file validation only", type=["jpeg","jpg","png"])
            observation = st.text_input("Previous observations or readings with units")
            outcome = st.text_input("Reported repair outcome", "Unresolved")
            if active.mode == UserMode.PROFESSIONAL:
                with st.expander("Compare component attributes"):
                    for attr in ["Function","Operating range","Absolute ratings","Pinout","Package","Thermal limits","Tolerance"]:
                        left,right = st.columns(2)
                        pairs.append((left.text_input("Original "+attr).strip(),right.text_input("Candidate "+attr).strip()))
        if st.button("Generate passport"):
            state.pop("draft", None)
            try:
                state.draft = orchestrate(active,quote,manual.getvalue() if manual else None,
                    photo.getvalue() if photo else None,pairs,"\n".join(filter(None,[guided,observation])),outcome)
            except Exception:
                st.error("Could not process this case. Check file formats and limits or retry without uploads.")
        if state.get("draft",{}).get("Case") == active.case_id:
            report = state.draft
            if not any(r["Case"] == active.case_id for r in saved):
                st.caption("Saving retains this snapshot including matched excerpts. Original uploads are excluded.")
                if st.button("Save to history"):
                    db.save(state.vault, report)
                    st.rerun()
if report:
    preview(report)
    st.download_button("Download HTML", passport(report).encode(), "passport.html", "text/html")
    try:
        st.download_button("Download PDF", pdf(report), "passport.pdf", "application/pdf")
    except Exception:
        st.warning("PDF unavailable. Use HTML instead.")
