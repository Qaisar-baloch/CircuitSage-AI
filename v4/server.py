from pathlib import Path
import re, sys, base64, secrets, json
import logging
from datetime import datetime, timezone
from uuid import uuid4
from typing import Literal
ROOT=Path(__file__).resolve().parents[1]
logger=logging.getLogger(__name__)
sys.path.extend([str(ROOT/"src"),str(ROOT/"work/lib")])
from fastapi import Request, FastAPI, HTTPException, Header, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from circuitsage.consult import GROUPS,respond,hazard,STOP
from circuitsage.history import History,pdf,passport
from circuitsage.cloud import complete,turn_info
from v4.library import photo_parts
from v4.fieldguide import washer,regions
from v4.guides50 import rows,GUIDES
from circuitsage.bench import LAB,simulate
from circuitsage.pilot import SOURCES,Quote
from circuitsage.rag.ingest import ingest_pdf
from circuitsage.rag.retrieval import retrieve
from circuitsage.rag.dense import semantic
from v4.library import components,lookup,technical
from v4.memory import normalize

app=FastAPI(title="CircuitSage",docs_url=None,redoc_url=None)
db=History(ROOT/"data/private/history.sqlite")

from v4.interview import interview
from v4.memory import brief,detect,topic,evidence,extract
class Turn(BaseModel):
    prior:str=Field(default="",max_length=2500)
    model:str=""
    messages:list[str]=Field(min_length=1,max_length=16)
    replies:list[str]=Field(max_length=15)
    device:str=Field(max_length=140)
    pro:bool=False
    quick:bool=False
    language:Literal["English","Roman Urdu","اردو"]="English"
    photo:str=Field(default="",max_length=7100000)
    consent:bool=False
    online:bool=False

@app.get("/api/catalog")
def catalog():
    return dict(version="5.0",guides={brand:rows(brand) for brand in GUIDES},codes=rows("Samsung"),parts=components(),ai=bool(accounts.ai_key),google=accounts.google_id,hosted=accounts.hosted,groups=GROUPS,lab=list(LAB),sources=[dict(model=s.model,url=s.url,title=s.section) for s in SOURCES.values()])

@app.post("/api/vision")
def vision(x_groq:str=Header()):
    from circuitsage.cloud import test_vision
    try:
        test_vision(x_groq)
        return {"ok":True}
    except ValueError as exc:
        raise HTTPException(400,str(exc))

@app.post("/api/connect")
def connect(x_groq:str=Header()):
    try:
        complete(x_groq,[dict(role="user",content="Reply OK")])
        return {"ok":True}
    except ValueError as exc:
        raise HTTPException(400,str(exc))

@app.post("/api/turn")
def turn(t:Turn,x_groq:str=Header(""),req:Request=None):
    if req and t.online and (accounts.hosted or not x_groq):
        x_groq=lambda:accounts.charge(req)
    if len(t.messages)!=len(t.replies)+1 or any(len(m)>1800 for m in t.messages+t.replies):
        raise HTTPException(400,"Review conversation length.")
    if t.photo and not (t.online and t.consent and x_groq):
        raise HTTPException(400,"Connect Groq and consent to image processing.")
    if t.online and not x_groq:
        raise HTTPException(400,"Reconnect Groq.")
    try:
        photo=base64.b64decode(t.photo,validate=True) if t.photo else None
        t=t.model_copy(update={"messages":[normalize(m) for m in t.messages]})
        from v4.dialogue import intent
        if not photo:
            pairs=[(msg,q) for msg,q in zip(t.messages,t.replies) if not intent(msg)]
            t=t.model_copy(update={"messages":[msg for msg,q in pairs]+t.messages[-1:],"replies":[q for msg,q in pairs]})
        code=washer(t)
        ref=code or lookup(t)
        info={}
        token=turn_info.set(info)
        try:
            answer,source,done=interview(t,x_groq if t.online else "",photo,ref)
        finally:
            turn_info.reset(token)
        if source=="AI unavailable":
            return dict(answer=answer,source=source,done=False,stage="Conversation",conversational=True,
                        fallback=info.get("fallback"),usage=info.get("usage"),facts={},identity={},evidence=[],detected={},quickReply=False)
        if source in ("Greeting","Explanation"):
            return dict(answer=answer,source=source,done=False,stage="Conversation",conversational=True,
                        facts=brief(t.messages[:-1],t.replies[:-1]) if t.replies else {},identity={},evidence=[],detected={},quickReply=False)
        if source=="Safety" and t.language!="English":
            from circuitsage.languages import TEXT
            answer=TEXT[t.language][0]
        if len(t.messages)>=16 and not done:
            answer={"Roman Urdu":"Mazeed tasdeeq zaroori hai. Device band rakhein aur ye record technician ko dikhayein.","English":"Evidence incomplete. Keep the device off and share this record with a technician.","اردو":"معلومات ناکافی ہیں۔ آلہ بند رکھیں اور ماہر کو دکھائیں۔"}[t.language]
            source,done="Review",True
        stage="Safety" if source.startswith("Safety") else "Review" if done else "Intake" if len(t.messages)==1 else "Evidence"
        facts=brief(t.messages,t.replies)
        if source=="Safety":
            answer+="\n"+("Ajeeb boo ka imkaan. " if t.language=="Roman Urdu" and "Unusual smell" in facts else "")+("Dobara na chalayein. Technician se safety aur repair ka jaiza lein. Koi part confirm nahi." if t.language=="Roman Urdu" else "Service assessment required before reuse. No component confirmed." if t.language=="English" else "دوبارہ استعمال سے پہلے ماہر سے معائنہ کروائیں۔")
        identity=extract(t.messages[0])
        if not t.model and facts.get("Model") not in (None,"Unknown") and len(facts["Model"])<=60 and any(c.isdigit() for c in facts["Model"]):
            identity["model"]=facts["Model"]
        return dict(usage=info.get("usage"),regions=regions(info,answer) if photo and source.startswith("Groq") else [],
                    fallback=info.get("fallback") if stage!="Safety" else None,
                    photoParts=photo_parts(info.get("markings"),answer) if photo and source.startswith("Groq") else [],
                    reference=ref if stage!="Safety" else None,technical=technical(t,facts) if t.pro and stage!="Safety" else None,
                    answer=answer,source=source,done=done,stage=stage,facts=facts,identity=identity,evidence=evidence(facts),
                    detected=next((d for msg in t.messages if (d:=detect(msg))),{}),quickReply=topic(answer) in ("power","lock","keys","odor","heat","start","outage","door") and not done)
    except ValueError as exc:
        raise HTTPException(400,str(exc))

@app.get("/api/lab")
def lab(seed:int=7,step:int=0,board:int=0):
    ranks,steps,fault=simulate(list(LAB)[board % len(LAB)],seed,max(0,min(3,step)))
    return dict(ranks=ranks,steps=steps,fault=fault if step>=3 else None)

class Manual(BaseModel):
    data:str=Field(max_length=21000000)
    model:str=Field(min_length=2,max_length=100)
    query:str=Field(min_length=2,max_length=400)

@app.post("/api/manual")
def manual(m:Manual):
    import re
    try:
        try:
            doc,chunks,warnings=ingest_pdf(base64.b64decode(m.data,validate=True),title="User PDF",model=m.model)
        except ValueError as exc:
            raise HTTPException(400,"Use a readable, unencrypted PDF under 15 MB and 100 pages.") from exc
        if not any(re.search(r"(?<![\w-])"+re.escape(m.model)+r"(?![\w-])",c.text,re.I) for c in chunks):
            raise HTTPException(400,"Exact model missing from PDF. Check revision and document text.")
        try:
            r=retrieve(m.query,chunks,model=m.model,semantic_retriever=semantic)
        except Exception:
            logger.warning("Semantic manual retrieval failed; using keyword search", exc_info=True)
            r=retrieve(m.query,chunks,model=m.model)
        return dict(mode=r.mode,hits=[f"Page {c.page} · {c.text[:450]}" for c in r.chunks],hash=doc.sha256)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unexpected error while processing manual PDF")
        raise HTTPException(500,"Manual processing failed.") from None

def vault(token):
    if len(token)<32: raise HTTPException(403,"Recovery key required")
    return token

@app.get("/api/history")
def history(x_vault:str=Header("")):
    return db.list(vault(x_vault))

@app.delete("/api/history/{cid}")
def delete(cid:str,x_vault:str=Header("")):
    return {"deleted":db.delete(vault(x_vault),cid)}

class Record(BaseModel):
    model:str
    device:str
    mode:str
    log:list[tuple[str,str]]=Field(min_length=1,max_length=16)
    prices:list[int|None]=Field(min_length=5,max_length=5)
    sources:str=""
    used:int|None=Field(default=None,ge=0)
    demo:bool=False
    outcome:str="Unresolved"

@app.post("/api/report/{kind}")
def export(kind:Literal["save","pdf","html"],r:Record,x_vault:str=Header(""),member_request:Request=None):
    if "gsk_" in r.model_dump_json() or len(r.model_dump_json())>40000:
        raise HTTPException(400,"Remove secrets or shorten report.")
    qty,part,labour,fees,replacement=r.prices
    now=datetime.now(timezone.utc)
    try:
        total,diff=Quote(now.date(),part,qty,labour,fees,replacement).compare()
    except ValueError:
        raise HTTPException(400,"Invalid PKR amounts")
    report={"Case":str(uuid4()),"Generated UTC":now.isoformat(),"Device":r.device,"Mode":r.mode,"Model":r.model or "Unconfirmed",
    "Symptoms":r.log[0][0],"Safety":"No clearance for physical work.","Assessment":r.log[-1][1],
    "Recorded observations":"\n".join(f"{q} — {v}" for (_,q),(v,_) in zip(r.log,r.log[1:])) or "No follow-up recorded","Evidence":r.sources or "No manual attached",
    "Quote":(("SIMULATED" if r.demo else "User input")+f" · PKR · {now.date()}\nParts {qty} x {part}, labour {labour}, fees {fees}, new {replacement}, used {r.used}\nRepair {total} · New minus repair {diff}").replace("None","unknown"),
    "Reported outcome":r.outcome,"Limitations":"Preliminary assessment. No verified physical diagnosis."}
    facts=brief([v for v,_ in r.log],[q for _,q in r.log])
    if facts: report["Recorded observations"]="\n".join(f"{k} — {v}" for k,v in facts.items())
    if evidence(facts): report["Evidence"]="\n".join(evidence(facts))+"\n"+report["Evidence"]
    from circuitsage.languages import TEXT
    if r.mode=="Professional" and not any(hazard(x) or STOP in x or any(x.startswith(row[0]) for row in TEXT.values()) for pair in r.log for x in pair):
        marked=sorted({p["id"] for p in components() if any(
            re.search(r"(?<![\w-])"+p["id"]+r"(?![\w-])",msg,re.I) for msg,_ in r.log)})
        if marked:
            report["Evidence"]+="\nReported part references (unconfirmed):\n"+"\n".join(
                f'{p["id"]} · {p["role"]} · {p["review"]} · {p["url"]}' for p in components() if p["id"] in marked)
    if kind=="save":
        if member_request and member_request.url.path=="/api/member/report/save":
            accounts.save(member_request,"history",report["Case"],report)
        else: db.save(vault(x_vault),report)
        return report
    return Response(pdf(report) if kind=="pdf" else passport(report),media_type="application/pdf" if kind=="pdf" else "text/html")

import sqlite3
from contextlib import closing
from circuitsage.history import owner
def storage():
    conn=sqlite3.connect(db.path)
    conn.execute("CREATE TABLE IF NOT EXISTS workspaces (person TEXT, id TEXT, body TEXT, PRIMARY KEY(person,id))")
    return conn

class Draft(BaseModel):
    id:str=Field(pattern=r"^[a-f0-9-]{36}$|^profile$")
    body:dict

@app.post("/api/workspace")
def store(d:Draft,x_vault:str=Header("")):
    person=owner(vault(x_vault))
    raw=d.model_dump_json()
    if len(raw)>250000 or "gsk_" in raw:
        raise HTTPException(400,"Case too long or contains a private key.")
    with closing(storage()) as c,c:
        c.execute("INSERT OR REPLACE INTO workspaces VALUES (?,?,?)",(person,d.id,raw))
    return {"ok":True}

@app.get("/api/workspace")
def drafts(x_vault:str=Header("")):
    with closing(storage()) as c:
        return [json.loads(row[0]) for row in c.execute("SELECT body FROM workspaces WHERE person=? ORDER BY rowid DESC",(owner(vault(x_vault)),))]

@app.delete("/api/workspace/{cid}")
def discard(cid:str,x_vault:str=Header("")):
    with closing(storage()) as c,c:
        return {"deleted":c.execute("DELETE FROM workspaces WHERE person=? AND id=?",(owner(vault(x_vault)),cid)).rowcount}

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
@app.exception_handler(RequestValidationError)
async def invalid(req,exc):
    return JSONResponse({"detail":"Invalid input. Check field length and format."},422)
from v4 import accounts
app.include_router(accounts.router)

@app.middleware("http")
async def protect(req,call_next):
    path=req.url.path
    if path.startswith("/api/member/") and req.method!="GET" and req.headers.get("x-cs-client")!="studio":
        return JSONResponse({"detail":"Invalid origin"},403)
    if accounts.hosted and path in ("/api/connect","/api/vision"):
        return JSONResponse({"detail":"Use managed AI."},403)
    if accounts.hosted and path.startswith("/api/"):
        if path.startswith(("/api/history","/api/workspace","/api/report/save")):
            return JSONResponse({"detail":"Sign in to save."},403)
        if req.method=="POST" and not req.headers.get("content-length","").isdigit():
            return JSONResponse({"detail":"Size required"},411)
        if int(req.headers.get("content-length") or 0)>(22000000 if path=="/api/manual" else 7500000 if path=="/api/turn" else 350000):
            return JSONResponse({"detail":"File too large"},413)
    response=await call_next(req)
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    return response

@app.post("/api/member/workspace")
def account_case(d:Draft,req:Request):
    if d.id=="profile":raise HTTPException(400)
    return accounts.save(req,"workspace",d.id,d.model_dump())

@app.post("/api/member/report/save")
def account_passport(r:Record,req:Request):
    report=export("save",r,member_request=req)
    return report

app.mount("/",StaticFiles(directory=ROOT/"v4/public",html=True),name="ui")
