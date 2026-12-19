import unittest
from unittest.mock import patch
from v4.server import Turn, turn, catalog
from v4.library import lookup
from v4.memory import normalize

def ask(text, **kw):
    return turn(Turn(device=kw.pop("device","Auto"),messages=[text],replies=[],**kw),"")

class Studio48(unittest.TestCase):
    def test_slang(self):
        for text in ["frij thanda nhn kr rha","freej cooling nai kar raha","frige cooling nhi kr rha"]:
            r=ask(text,language="Roman Urdu")
            self.assertIn("freezer",r["answer"])
            self.assertEqual(r["detected"]["device"],"Refrigerator")
        self.assertEqual(normalize("pta nhn"),"pata nahi")

    def test_memory(self):
        r=ask("Microwav start ni ho raha display chal rhi hai. Smell bilkul nahi ayi.")
        self.assertIn("lock",r["answer"])
        self.assertEqual(r["facts"]["Unusual smell"],"No")
        self.assertEqual(r["facts"]["Display / indicator"],"Yes")

    def test_conflict(self):
        r=turn(Turn(device="Microwave",messages=["display on","display off"],replies=["Lock icon?"]),"")
        self.assertEqual(r["source"],"Clarification")

    def test_safety(self):
        r=ask("Samsung microwave smell nahi ayi lekin smoke tha",pro=True)
        self.assertEqual(r["source"],"Safety")
        self.assertIsNone(r["reference"])
        self.assertIsNone(r["technical"])

    def test_match(self):
        self.assertIn("69",ask("My Dell P2422H monitor is blank")["reference"]["title"])
        self.assertIsNone(ask("Microwave",model="P2422H")["reference"])
        self.assertIsNone(ask("LED monitor",model="P2422H-B")["reference"])
        self.assertIn("General",ask("Samsung microwave")["reference"]["scope"])
        self.assertIsNone(ask("microwave")["reference"])

    def test_modes(self):
        self.assertIsNone(ask("ESP-32 boot issue")["technical"])
        result=ask("ESP-32 boot issue",pro=True,model="ESP32-DevKitC V4")
        self.assertIn("USB",result["technical"][0])
        self.assertEqual(result["reference"]["scope"],"Model match")

    def test_parts(self):
        parts=catalog()["parts"]
        self.assertEqual(len(set(p["id"] for p in parts)),20)
        for p in parts:
            self.assertEqual(ask(p["id"],device="Custom PCB")["reference"]["url"],p["url"])
        self.assertIsNone(ask("LM3580",device="Custom PCB")["reference"])

    def test_boards(self):
        for label in ("Arduino Mega 2560 Rev3","Arduino Nano"):
            self.assertIn(label,ask(label+" boot problem")["reference"]["title"])
        self.assertIsNone(ask("Arduino Nano 33 BLE")["reference"])

    def test_image_matches(self):
        from v4.library import photo_parts
        self.assertEqual(photo_parts(["LM358"],"LM358P or LM358-1"),[])
        self.assertEqual(photo_parts("LM358","LM358"),[])
        self.assertEqual(photo_parts(["LM358"],"unclear"),[])

    @patch("circuitsage.cloud.urlopen")
    def test_vision_usage(self,request):
        import base64,io,json
        from PIL import Image
        from circuitsage.cloud import turn_info
        buf=io.BytesIO()
        Image.new("RGB",(80,80),"green").save(buf,"PNG")
        payload=dict(usage=dict(prompt_tokens=250,completion_tokens=45,total_tokens=295),
                     choices=[dict(message=dict(content=json.dumps(dict(decision="ask",text="LM358 near U2. What was observed?",markings=["LM358","LM339"]))))])
        request.return_value.__enter__.return_value.read.return_value=json.dumps(payload).encode()
        t=Turn(device="Custom PCB",messages=["Identify this board"],replies=[],online=True,photo=base64.b64encode(buf.getvalue()).decode(),consent=True)
        result=turn(t,"gsk_mock")
        self.assertEqual(result["usage"]["total_tokens"],295)
        self.assertEqual([x["id"] for x in result["photoParts"]],["LM358"])
        self.assertIsNone(turn_info.get())
        self.assertIsNone(ask("fridge")["usage"])
        self.assertEqual(request.call_count,1)
        self.assertEqual(turn(t.model_copy(update={"messages":["smoke from PCB"]}),"gsk_mock")["photoParts"],[])
        self.assertEqual(request.call_count,1)

    @patch("circuitsage.consult.complete",return_value='{"decision":"ask","text":"Which mode was active?"}')
    def test_budget(self,call):
        t=Turn(device="ESP32",messages=["boot issue"]+["unknown"]*10,replies=["Prior observation?"]*10,online=True)
        turn(t,"mock")
        call.assert_called_once()
        history=call.call_args.args[1]
        self.assertLessEqual(len(history),10)
        self.assertIn("Espressif",history[1]["content"])
        self.assertIn("boot issue",history[2]["content"])

