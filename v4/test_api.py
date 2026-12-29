import base64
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

    def test_manual_internal_error_is_logged_and_not_reported_as_bad_input(self):
        payload=dict(data=base64.b64encode(b"%PDF-1.7 synthetic").decode(),model="M123",query="power")
        with patch("v4.server.ingest_pdf",side_effect=RuntimeError("unexpected")):
            with self.assertLogs("v4.server",level="ERROR") as logs:
                response=client.post("/api/manual",json=payload)
        self.assertEqual(response.status_code,500)
        self.assertEqual(response.json()["detail"],"Manual processing failed.")
        self.assertIn("Unexpected error while processing manual PDF",logs.output[0])

    def test_manual_rejects_an_unreadable_pdf(self):
        payload=dict(data=base64.b64encode(b"%PDF-1.7 synthetic").decode(),model="M123",query="power")
        response=client.post("/api/manual",json=payload)
        self.assertEqual(response.status_code,400)

    def test_manual_semantic_error_is_logged_before_keyword_fallback(self):
        from types import SimpleNamespace
        payload=dict(data=base64.b64encode(b"%PDF-1.7 synthetic").decode(),model="M123",query="power")
        document=SimpleNamespace(sha256="digest")
        chunks=[SimpleNamespace(text="M123 manual",page=1)]
        fallback=SimpleNamespace(mode="keyword_only",chunks=[])
        with patch("v4.server.ingest_pdf",return_value=(document,chunks,())):
            with patch("v4.server.retrieve",side_effect=[RuntimeError("semantic failed"),fallback]):
                with self.assertLogs("v4.server",level="WARNING") as logs:
                    response=client.post("/api/manual",json=payload)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["mode"],"keyword_only")
        self.assertIn("Semantic manual retrieval failed",logs.output[0])

    def test_manual_retrieval_value_error_is_reported_as_server_error(self):
        from types import SimpleNamespace
        payload=dict(data=base64.b64encode(b"%PDF-1.7 synthetic").decode(),model="M123",query="power")
        document=SimpleNamespace(sha256="digest")
        chunks=[SimpleNamespace(text="M123 manual",page=1)]
        with patch("v4.server.ingest_pdf",return_value=(document,chunks,())):
            with patch("v4.server.retrieve",side_effect=ValueError("unexpected")):
                with self.assertLogs("v4.server",level="ERROR"):
                    response=client.post("/api/manual",json=payload)
        self.assertEqual(response.status_code,500)
