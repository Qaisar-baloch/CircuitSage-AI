import streamlit as st
from .pilot import Quote
from .history import History,passport,pdf
from .views import preview

DEMO = {
    "Fridge · Warm food": ("Refrigerator","My fridge is running but the food compartment is warm."),
    "Monitor · Blank screen": ("LED monitor","The monitor light is white but the screen is black."),
    "ESP32 · Startup": ("ESP32","The board is not booting after a firmware change."),
}


def quote_panel(cid, sample):
    with st.expander("Compare a repair quote · PKR",expanded=sample):
        st.caption("Simulated amounts for this demo only." if sample else "Enter your own prices. Leave unknown costs blank. Zero means waived.")
        prices=[3000,1000,0,25000] if sample else [None]*4
        day=st.date_input("Quote date",key=cid+"day")
        a,b=st.columns(2)
        qty=a.number_input("Quantity",1,100,1,key=cid+"qty")
        warranty=b.selectbox("Warranty",["Unknown","Under warranty","Expired"],key=cid+"war")
        values=[col.number_input(label,min_value=0,value=v,step=1,key=cid+label) for col,label,v in zip([a,b,a,b],["Part price","Labour","Fees","Replacement"],prices)]
        q=Quote(day,values[0],qty,*values[1:])
        total,diff=q.compare()
        note=("Simulated" if sample else "User quote")+f" · {day} · PKR · Warranty {warranty}\n"
        note+=f"Parts {qty} × {q.parts} | Labour {q.labour} | Fees {q.fees} | Replacement {q.replacement}\n".replace("None","unknown")
        if warranty=="Under warranty":
            st.info("Ask the authorised service centre about coverage before accepting a quote.")
        if total is None:
            st.caption("Partial estimate · total unavailable")
            return note+"Partial estimate"
        st.metric("Repair",f"PKR {total:,}")
        note+=f"Repair PKR {total:,}"
        if diff is not None:
            comparison=("Repair costs less" if diff>0 else "Replacement costs less" if diff<0 else "Same upfront cost")+f" · PKR {abs(diff):,} difference"
            st.write(comparison)
            if q.replacement:
                st.progress(min(1.,total/q.replacement),text=f"Repair is {total/q.replacement:.0%} of replacement cost")
            note+="\n"+comparison
        st.caption("Consider warranty, expected remaining life and downtime. Ask for parts and labour separately.")
        return note


def library():
    import secrets
    s=st.session_state
    s.setdefault("vault",secrets.token_urlsafe(32))
    db=History()
    st.title("Repair history")
    with st.expander("Access a previous session"):
        token=st.text_input("Private recovery key",type="password")
        if st.button("Restore saved cases"):
            if len(token)>=32 and db.list(token):
                s.vault=token
                st.rerun()
            else:
                st.warning("No saved records found.")
    records=db.list(s.vault)
    term=st.text_input("Find a model, symptom or date").strip().casefold()
    matches=[r for r in records if term in str(r).casefold()]
    if not matches:
        st.info("No matching records. Save a passport in Assistant or restore a previous session.")
        return
    record=st.selectbox("Case",matches,format_func=lambda r:r["Model"]+" · "+r["Generated UTC"][:10]+" · "+r["Case"][:8])
    preview(record)
    st.download_button("Download HTML",passport(record).encode(),"record.html","text/html")
    if not any('\u0600' <= c <= '\u06ff' for c in str(record)):
        st.download_button("Download PDF",pdf(record),"record.pdf","application/pdf")
    if st.checkbox("Permanently delete this record",key=record["Case"]) and st.button("Confirm deletion"):
        db.delete(s.vault,record["Case"])
        st.rerun()
