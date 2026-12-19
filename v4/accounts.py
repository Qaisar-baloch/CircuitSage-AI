"""Account sessions and private case storage, independent of legacy recovery keys."""
import hashlib, secrets, sqlite3, os, time, json
from contextlib import contextmanager
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from threading import Lock

router=APIRouter(prefix="/api/member")
url=os.getenv("CS_DATABASE_URL")
hosted=os.getenv("CS_HOSTED")=="1"
if hosted and not url: raise RuntimeError("Persistent database required")
path=Path(__file__).resolve().parents[1]/"data/private/accounts.sqlite"
attempts={}
lock=Lock()
@contextmanager
def database():
    if url:
        import psycopg
        c=psycopg.connect(url,sslmode="require",connect_timeout=8,prepare_threshold=None)
    else:c=sqlite3.connect(path)
    try:
        def run(sql,args=()):
            return c.execute(sql.replace("?","%s") if url else sql,args)
        if url:
            run("CREATE SCHEMA IF NOT EXISTS circuitsage_private")
            run("SET LOCAL search_path TO circuitsage_private")
        run("CREATE TABLE IF NOT EXISTS members (name TEXT PRIMARY KEY, salt TEXT, digest TEXT, pro INTEGER)")
        run("CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, person TEXT, expires BIGINT)")
        run("CREATE TABLE IF NOT EXISTS records (person TEXT, kind TEXT, id TEXT, body TEXT, updated BIGINT, PRIMARY KEY(person,kind,id))")
        yield run
        c.commit()
    finally:c.close()

class Login(BaseModel):
    name:str=Field(pattern="^[a-zA-Z0-9_-]{3,32}$")
    password:str=Field(min_length=12,max_length=128)
    pro:bool=False

def token(req):
    return hashlib.sha256(req.cookies.get("cs_session","").encode()).hexdigest()

def member(req,run):
    r=run("SELECT name,pro FROM members JOIN sessions ON person=name WHERE token=? AND expires>?",(token(req),int(time.time()))).fetchone()
    if not r:raise HTTPException(401,"Sign in again.")
    if req.headers.get("x-account",r[0])!=r[0]:raise HTTPException(409,"Account changed. Reload this tab.")
    return dict(name=r[0],pro=bool(r[1]))

@router.post("/auth/{action}")
def auth(action:str,x:Login,req:Request,response:Response):
    if action not in ("register","login"):raise HTTPException(404)
    name=x.name.lower()
    now=int(time.time())
    with lock:
        for k in (req.client.host,name):
            attempts[k]=[v for v in attempts.get(k,[]) if v>now-300]
            if len(attempts[k])>=10:raise HTTPException(429,"Wait five minutes before retrying.")
            attempts[k].append(now)
    with database() as run:
        row=run("SELECT salt,digest FROM members WHERE name=?",(name,)).fetchone()
        salt=row[0] if row else secrets.token_hex(16)
        digest=hashlib.scrypt(x.password.encode(),salt=bytes.fromhex(salt),n=32768,r=8,p=3,maxmem=67108864).hex()
        if action=="register":
            if not run("INSERT INTO members VALUES(?,?,?,?) ON CONFLICT(name) DO NOTHING",(name,salt,digest,int(x.pro))).rowcount:
                raise HTTPException(409,"Choose another username.")
        elif not row or not secrets.compare_digest(row[1],digest):
            raise HTTPException(401,"Incorrect username or password.")
        raw=secrets.token_urlsafe(32)
        run("DELETE FROM sessions WHERE expires<=? OR token=?",(now,token(req)))
        run("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(raw.encode()).hexdigest(),name,now+28800))
        response.set_cookie("cs_session",raw,max_age=28800,httponly=True,secure=hosted or req.url.scheme=="https",samesite="strict",path="/api")
        return {"ok":True}

@router.post("/logout")
def logout(req:Request,response:Response):
    with database() as run:run("DELETE FROM sessions WHERE token=?",(token(req),))
    response.delete_cookie("cs_session",path="/api")
    return {"ok":True}

@router.get("/me")
def me(req:Request):
    if not req.cookies.get("cs_session"):return None
    with database() as run:
        try:return member(req,run)
        except HTTPException:return None

def save(req,kind,cid,body):
    raw=json.dumps(body,ensure_ascii=False,allow_nan=False)
    if len(raw)>250000 or "gsk_" in raw:raise HTTPException(400,"Review size and remove secrets.")
    with database() as run:
        name=member(req,run)["name"]
        run("INSERT INTO records VALUES(?,?,?,?,?) ON CONFLICT(person,kind,id) DO UPDATE SET body=excluded.body,updated=excluded.updated",(name,kind,cid,raw,time.time_ns()))
    return {"ok":True}

@router.get("/{kind}")
def records(kind:str,req:Request):
    with database() as run:
        user=member(req,run)
        rows=run("SELECT body FROM records WHERE person=? AND kind=? ORDER BY updated DESC",(user["name"],kind))
        return ([{"id":"profile","body":user}] if kind=="workspace" else [])+[json.loads(r[0]) for r in rows]

@router.delete("/{kind}/{cid}")
def remove(kind:str,cid:str,req:Request):
    with database() as run:
        return {"deleted":run("DELETE FROM records WHERE person=? AND kind=? AND id=?",(member(req,run)["name"],kind,cid)).rowcount}
