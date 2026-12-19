"""Offline educational cases. Illustrative weights only."""
from math import log2
from random import Random

LAB = {
    "ESP32 · Startup": (
        ["USB data path","Boot configuration","Supply interruption"],
        [("USB enumeration absent",(.95,.12,.8)),("Power indicator absent",(.02,.05,.97)),("Boot log shows download mode",(.04,.93,.02))]),
    "DC-DC · Output": (
        ["Input dropout","Overload","Feedback drift"],
        [("Input log below expected range",(.96,.15,.07)),("Drop only under load",(.22,.94,.06)),("Stable offset at light load",(.08,.05,.95))])
}


for name, causes, clues in [
    ("Microwave / Start",["Standby fault","Control lock","Door detection"],["Display dark","Lock icon visible","Door warning recorded"]),
    ("Fridge / Cooling",["Air circulation","Door seal","Sensor drift"],["Freezer cold but fridge warm","Door gap visible","Displayed and logged temperatures differ"]),
    ("Monitor / Blank",["Signal source","Backlight","Power path"],["No-signal message","Faint image recorded","Power indicator absent"]),
    ("Washer / Cycle",["Drain restriction","Door latch","Load imbalance"],["Water retained","Door warning","Spin vibration"]),
    ("Laptop / Charging",["Adapter","Battery wear","Charging port"],["Adapter error","Low battery health log","Intermittent connection log"]),
    ("Router / Offline",["ISP outage","Wi-Fi disabled","Restart loop"],["Provider incident","Ethernet still works","Uptime repeatedly resets"])
]:
    LAB[name]=(causes,[(clue,tuple(.94 if j==i else .09 for j in range(3))) for i,clue in enumerate(clues)])

def posterior(weights, likelihood):
    raw = [a*b for a,b in zip(weights,likelihood,strict=True)]
    total=sum(raw)
    if not total:
        raise ValueError("Observations conflict with the profile")
    return [v/total for v in raw]


def entropy(weights):
    return -sum(v*log2(v) for v in weights if v)


def gain(weights,likelihood):
    score=entropy(weights)
    for row in (likelihood,[1-p for p in likelihood]):
        chance=sum(a*b for a,b in zip(weights,row))
        if chance:
            score-=chance*entropy(posterior(weights,row))
    return score


def simulate(profile,seed,count):
    labels, tests=LAB[profile]
    fault=Random(seed).randrange(len(labels))
    weights=[1/len(labels)]*len(labels)
    steps=[]
    remaining=list(tests)
    while remaining and len(steps)<count:
        best=max(remaining,key=lambda t:gain(weights,t[1]))
        remaining.remove(best)
        name,row=best
        yes=row[fault]>.5
        steps.append((name,yes,gain(weights,row)))
        weights=posterior(weights,row if yes else [1-v for v in row])
    return list(zip(labels,weights)),steps,labels[fault]


def lab():
    import streamlit as st
    st.caption("CIRCUITSAGE   /   VIRTUAL LAB")
    st.title("Which observation helps most?")
    st.info("Simulation only · Synthetic readings and illustrative weights. No hardware connected.")
    profile=st.radio("Training board",list(LAB),horizontal=True)
    seed=st.number_input("Scenario number",1,1000,7)
    key=f"stage_{profile}{seed}"
    n=st.session_state.setdefault(key,0)
    ranks,steps,fault=simulate(profile,seed,n)
    for name,p in sorted(ranks,key=lambda x:-x[1]):
        st.progress(p,text=f"{name}   ·   {p:.1%} illustrative weight")
    for i,(name,yes,score) in enumerate(steps,1):
        st.write(f"{i}. {name} — {'Yes' if yes else 'No'} · expected information gain {score:.2f} bits")
    if n<3:
        if st.button("Reveal most informative observation",type="primary"):
            st.session_state[key]+=1
            st.rerun()
    else:
        st.success("Simulated fault · "+fault)
    if st.button("Reset experiment"):
        st.session_state[key]=0
        st.rerun()
