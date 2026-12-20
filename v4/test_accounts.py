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

 def test_reset(self):
    a=self.a
    a.post('/api/member/auth/register',json=self.data)
    path='/api/member/backup/code'
    self.assertEqual(a.post(path,json={'password':'wrong-password'}).status_code,401)
    code=a.post(path,json={'password':self.data['password']}).json()['code']
    new={**self.data,'code':code,'password':secrets.token_urlsafe(24)}
    self.assertEqual(a.post('/api/member/backup/reset',json=new).status_code,200)
    self.assertIsNone(a.get('/api/member/me').json())
    self.assertEqual(a.post('/api/member/backup/reset',json=new).status_code,400)
    self.assertEqual(a.post('/api/member/auth/login',json=self.data).status_code,401)
    self.assertEqual(a.post('/api/member/auth/login',json=new).status_code,200)

 @patch.object(accounts,'ai_key','test-only-secret')
 @patch('circuitsage.consult.complete',return_value='{"decision":"ask","text":"Which mode was active?"}')
 def test_managed(self,stub):
    a=self.a
    data=dict(device='Fan',messages=['Stopped'],replies=[],online=True)
    self.assertEqual(a.post('/api/turn',json=data).status_code,401)
    a.post('/api/member/auth/register',json=self.data)
    for i in range(6):
        result=a.post('/api/turn',json=data)
        self.assertEqual(result.status_code,200)
        self.assertNotIn('test-only-secret',result.text)
    self.assertEqual(stub.call_args.args[0],'test-only-secret')
    blocked=a.post('/api/turn',json=data)
    self.assertEqual(blocked.status_code,429)
    self.assertIn('Shared minute',blocked.text)
    self.assertTrue(1<=int(blocked.headers['Retry-After'])<=60)
    self.assertNotIn('test-only-secret',a.get('/api/catalog').text)

 @patch.object(accounts,'google_id','test-client')
 @patch('google.oauth2.id_token.verify_oauth2_token')
 def test_google(self,verify):
    endpoint='/api/member/identity/google'
    nonce=self.a.post('/api/member/identity/challenge',json={}).json()['nonce']
    verify.return_value={'email_verified':False,'sub':'123','nonce':nonce}
    self.assertEqual(self.a.post(endpoint,json={'credential':'fake'}).status_code,401)
    verify.return_value={'email_verified':True,'sub':'123'}
    self.assertEqual(self.a.post(endpoint,json={'credential':'fake'}).status_code,401)
    verify.return_value['nonce']=nonce
    self.assertEqual(self.b.post(endpoint,json={'credential':'fake'}).status_code,401)
    self.assertEqual(self.a.post(endpoint,json={'credential':'fake'}).status_code,200)
    self.assertEqual(verify.call_args.args[2],'test-client')
    self.assertTrue(self.a.get('/api/member/me').json()['name'].startswith('google:'))
    self.assertEqual(self.a.post(endpoint,json={'credential':'fake'}).status_code,401)
