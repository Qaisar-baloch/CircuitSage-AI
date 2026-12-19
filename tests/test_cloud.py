import unittest, io, json
from unittest.mock import patch
from PIL import Image
from circuitsage.cloud import chat, STOP, photo_url

class CloudTests(unittest.TestCase):
    @patch("circuitsage.cloud.complete")
    def test_board_screening(self,send):
        send.return_value="No visible burn marks. The module marking is unclear."
        self.assertIn("unclear",chat("","ESP32",[],"Identify visible markings"))
        for reply in ["STOP","Burn marks near USB.","No visible burn marks. Smoke is visible.","No burns but exposed wires."]:
            send.return_value=reply
            self.assertTrue(chat("","ESP32",[],"Identify visible markings").endswith(STOP))
    @patch("circuitsage.cloud.urlopen")
    def test_routes(self,send):
        from circuitsage.cloud import complete, test_vision
        send.side_effect=[io.BytesIO(json.dumps({"choices":[{"message":{"content":s}}]}).encode()) for s in ("OK","Blue.")]
        complete("gsk_mock",[dict(role="user",content="hello")])
        test_vision("gsk_mock")
        self.assertEqual([json.loads(c.args[0].data)["model"] for c in send.call_args_list],
                         ["openai/gpt-oss-20b","qwen/qwen3.8-27b"])

    @patch("circuitsage.cloud.urlopen")
    def test_permissions(self,send):
        from urllib.error import HTTPError
        from circuitsage.cloud import complete
        for suffix,expected in [("org","Organization"),("project","Project"),("other","unknown")]:
            body=json.dumps({"error":{"code":"model_permission_blocked_"+suffix}}).encode()
            send.side_effect=HTTPError("",403,"",{},io.BytesIO(body))
            with self.assertRaisesRegex(ValueError,expected):
                complete("gsk_mock",[])

    @patch("circuitsage.cloud.urlopen")
    def test_image_and_memory(self,send):
        send.return_value=io.BytesIO(b'{"choices":[{"message":{"content":"Was the light visible?"}}]}')
        buf=io.BytesIO()
        Image.new("RGB",(34,40)).save(buf,"PNG")
        self.assertIn("light",chat("gsk_mock","monitor",[("hello","hi")],"photo",buf.getvalue()))
        body=json.loads(send.call_args.args[0].data)
        self.assertEqual(body["messages"][-2]["content"],"hi")
        self.assertTrue(body["messages"][-1]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,"))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            photo_url(b"invalid")
    @patch("circuitsage.cloud.complete")
    def test_hazard(self,send):
        self.assertEqual(chat("","monitor",[],"smoke"),STOP)
        send.assert_not_called()
        send.return_value="Open the cover"
        with self.assertRaises(ValueError):
            chat("","monitor",[],"help")
    @patch("circuitsage.cloud.urlopen",side_effect=TimeoutError)
    def test_timeout(self,send):
        with self.assertRaisesRegex(ValueError,"connection"):
            chat("gsk_mock","monitor",[],"help")
