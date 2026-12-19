from fastapi.testclient import TestClient
from unittest.mock import patch
from v4.server import app
import unittest
client=TestClient(app)

class Flow(unittest.TestCase):
    def test_micro(self):
        data=dict(device="Home appliances / Microwave",messages=["Mera microwave on nahi ho raha"],replies=[],language="Roman Urdu")
        r=client.post("/api/turn",json=data).json()
        self.assertIn("clock",r["answer"])
        self.assertFalse(r["done"])
        data["quick"]=True
        self.assertFalse(client.post("/api/turn",json=data).json()["done"])
        data["messages"]=["microwave mein dhuan"]
        self.assertEqual(client.post("/api/turn",json=data).json()["source"],"Safety")

    def test_photo_consent(self):
        self.assertEqual(client.post("/api/turn",json=dict(device="fan",messages=["help"],replies=[],photo="abcd")).status_code,400)

    def test_catalog(self):
        self.assertEqual(len(client.get("/api/catalog").json()["groups"]),6)

    def test_pdf(self):
        r=client.post("/api/report/pdf",json=dict(device="Microwave",model="unknown",mode="Professional",log=[["blank","review"]],prices=[1,3000,1000,0,25000]))
        self.assertTrue(r.content.startswith(b"%PDF"))
