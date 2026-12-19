import unittest,tempfile,secrets
from unittest.mock import patch
from fastapi.testclient import TestClient
from v4.server import app,accounts

class Accounts(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    for k,v in [("url",None),("path",self.tmp.name+"/test.sqlite"),("attempts",{})]:
        p=patch.object(accounts,k,v);p.start();self.addCleanup(p.stop)
    self.a,self.b=[TestClient(app,headers={"X-CS-Client":"studio"}) for _ in range(2)]
    self.data={"name":"test_user","password":secrets.token_urlsafe(20)}
 def test_isolation(self):
    a,b=self.a,self.b
    self.assertEqual(a.post("/api/member/auth/register",json=self.data).status_code,200)
    old=a.cookies.get("cs_session")
    self.assertEqual(b.post("/api/member/auth/register",json={**self.data,"name":"another"}).status_code,200)
    d={"id":"a"*36,"body":{"test":1}}
    self.assertEqual(a.post("/api/member/workspace",json=d).status_code,200)
    self.assertEqual(len(b.get("/api/member/workspace").json()),1)
    self.assertEqual(b.delete("/api/member/workspace/"+d["id"]).json()["deleted"],0)
    self.assertEqual(a.get("/api/member/history",headers={"X-Account":"another"}).status_code,409)
    a.post("/api/member/logout")
    self.assertEqual(a.get("/api/member/workspace",headers={"Cookie":"cs_session="+old}).status_code,401)
    self.assertEqual(a.post("/api/member/auth/login",json=self.data).status_code,200)
    self.assertEqual(a.get("/api/member/workspace").json()[1],d)
    r=dict(device="Microwave",model="unknown",mode="Consumer",log=[["blank","review"]],prices=[1,1,1,1,1])
    self.assertEqual(a.post("/api/member/report/save",json=r).status_code,200)
    self.assertEqual(len(a.get("/api/member/history").json()),1)
    self.assertEqual(b.get("/api/member/history").json(),[])
 def test_security(self):
    self.assertEqual(TestClient(app).post("/api/member/logout").status_code,403)
    self.assertNotIn("short",self.a.post("/api/member/auth/login",json={**self.data,"password":"short"}).text)
    self.assertEqual(self.a.post("/api/member/auth/login",json=self.data).status_code,401)
    with patch.object(accounts,"hosted",True):
        self.assertEqual(self.a.get("/api/history").status_code,403)
        cookie=self.a.post("/api/member/auth/register",json=self.data).headers["set-cookie"]
        for flag in ["HttpOnly","Secure","SameSite=strict"]:self.assertIn(flag,cookie)
