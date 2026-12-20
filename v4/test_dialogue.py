import unittest
from unittest.mock import patch
from v4.server import Turn, turn


def flow(*msgs, device="Auto", online=False, pro=False):
    replies=[]
    for i in range(len(msgs)):
        r=turn(Turn(device=device,messages=list(msgs[:i+1]),replies=replies,language="Roman Urdu",online=online,pro=pro),"mock")
        replies.append(r["answer"])
    return r


class Dialogue(unittest.TestCase):
    def test_intro(self):
        with patch("circuitsage.consult.complete") as ai:
            self.assertTrue(flow("hi",online=True)["conversational"])
            ai.assert_not_called()
        r=flow("hi","what?","mera printer nhn chal raha")
        self.assertIn("Printer",r["answer"])
        self.assertFalse(r["facts"])
        self.assertEqual(r["detected"]["device"],"Printer")

    def test_ups(self):
        self.assertIn("number",flow("mere ups me error aagya hai")["answer"])
        self.assertIn("waqf",flow("mera ups nhn chal raha","haan")["answer"])
        r=flow("ups beep sound arahi thi bss","ruk ruk kar","backup par","inverex 8.5")
        self.assertEqual(r["identity"]["model"],"inverex 8.5")
        self.assertTrue(r["done"])
        self.assertIn("battery",r["answer"])
        self.assertNotIn("Display / indicator",r["facts"])

    def test_confusion(self):
        r=flow("ups error","what?","pata nhn")
        self.assertNotIn("what?",r["facts"].values())
        self.assertIn("beep",r["answer"])

    def test_variants(self):
        for msg,word in [("Printer offline","offline"),("Printer jam","Kaghaz"),("fan band hai","bhin"),("Router internet nahi","internet"),("Laptop charging","charging"),("AC cooling","Hawa")]:
            with self.subTest(msg=msg):
                self.assertIn(word,flow(msg,device="Air conditioner" if msg.startswith("AC") else "Auto")["answer"])
        self.assertEqual(flow("hi","UPS smoke")["source"],"Safety")
        self.assertIn("Backup",flow("UPS beep",pro=True)["technical"][0])

    @patch("circuitsage.consult.complete")
    def test_screen_before_split(self,ai):
        ai.return_value='{"decision":"ask","text":"UPS par kya code tha? Kya beep thi?"}'
        r=flow("ups error",online=True)
        self.assertEqual(r["source"],"Groq")
        self.assertEqual(r["answer"],"UPS par kya code tha?")
        ai.return_value='{"decision":"ask","text":"UPS par kya code tha? Open the casing?"}'
        self.assertFalse(flow("UPS error",online=True)["source"].startswith("Groq"))

    @patch("circuitsage.consult.complete")
    def test_live_ups_regression(self,ai):
        t=Turn(device="UPS",language="Roman Urdu",online=True,
               messages=["mera ups nhn chal raha","sirf beep ki awaaz aa rahi thi"],
               replies=["Kya UPS ki LED lights jal rahi hain?"])
        ai.return_value='{"decision":"ask","text":"Kya LED band thi?"}'
        r=turn(t,"mock")
        self.assertIn("Duplicate",r["fallback"])
        self.assertNotIn("Display / indicator",r["facts"])
        t.messages+=["waqfay se, backup par tha","Inverex 8.5 hai, code yaad nahi"]
        t.replies+=[r["answer"],"Kaunsa model yaad hai?"]
        ai.side_effect=ValueError("Groq request failed (HTTP 400). Check model access.")
        r=turn(t,"mock")
        self.assertTrue(r["conversational"])
        self.assertEqual(ai.call_count,2)
        offline=turn(t.model_copy(update={"online":False}),"")
        self.assertTrue(offline["done"])
        self.assertIn("waqfay",offline["answer"].lower())
        t.messages[-1]="Inverex 8.5, smoke from case"
        self.assertEqual(turn(t,"mock")["source"],"Safety")
        t.messages=["UPS error"]
        t.replies=[]
        self.assertIn("failed",turn(t,"mock")["fallback"])

    @patch("circuitsage.cloud.urlopen")
    def test_text_format(self,send):
        from circuitsage.cloud import complete
        import json
        send.return_value.__enter__.return_value.read.return_value=b'{"choices":[{"message":{"content":"OK"}}]}'
        for role,content,structured in [("system","Return ONLY a JSON object",True),("user","Reply OK",False)]:
            complete("gsk_mock",[dict(role=role,content=content)])
            body=json.loads(send.call_args.args[0].data)
            self.assertEqual("response_format" in body,structured)
            self.assertEqual("reasoning_effort" in body,structured)
            if structured:
                cfg=body["response_format"]["json_schema"]
                self.assertTrue(cfg["strict"])
                self.assertEqual(set(cfg["schema"]["required"]),set(cfg["schema"]["properties"]))

    @patch("circuitsage.consult.complete")
    def test_unreported_alarm(self,ai):
        for question in ("Beep kis waqt aayi thi?", "Light thi aur kya error tha?"):
            ai.return_value='{"decision":"ask","text":"'+question+'"}'
            r=flow("hi mera ups nhn chal raha",online=True)
            self.assertNotEqual(r["answer"],question)
            self.assertEqual(r["source"],"AI unavailable")
            self.assertNotIn("koi beep",str(ai.call_args))

    @patch("circuitsage.consult.complete")
    def test_professional_arduino(self,ai):
        t=Turn(device="Auto",pro=True,online=True,messages=["HEELO"],replies=[])
        greeting=turn(t,"mock")
        self.assertTrue(greeting["conversational"])
        self.assertNotIn("device",greeting["answer"])
        ai.assert_not_called()
        t.messages+=["MY ARDUINO BOARD IS NOT BOOTING","ITS RESETTING CONTINUOUS","YES"]
        t.replies+=[greeting["answer"],"What happened?","Was supply stable?"]
        ai.return_value='{"decision":"assess","text":"Reset origin is uncertain. Check the existing boot log."}'
        r=turn(t,"mock")
        self.assertTrue(r["done"])
        self.assertEqual(r["detected"]["device"],"Arduino")
        self.assertNotIn("HEELO",str(ai.call_args))
        self.assertNotIn("Suggested question",str(ai.call_args))

    @patch("circuitsage.consult.complete")
    def test_inferred_risk(self,ai):
        ai.return_value='{"decision":"stop","text":"Possible overheating."}'
        t=Turn(device="Arduino",messages=["Resetting continuously"],replies=[],online=True)
        r=turn(t,"mock")
        self.assertFalse(r["done"])
        self.assertEqual(r["source"],"Safety clarification")
        t.replies.append(r["answer"])
        t.messages.append("yes")
        self.assertEqual(turn(t,"mock")["source"],"Safety")
        ai.assert_called_once()
        t.messages[-1]="no"
        ai.return_value='{"decision":"ask","text":"What did the last log show?"}'
        self.assertEqual(turn(t,"mock")["source"],"Groq")

    @patch("circuitsage.consult.complete")
    def test_acknowledgment_is_not_a_repeat(self,ai):
        ai.return_value='{"decision":"ask","text":"The LED stayed on. What did the boot log show?"}'
        t=Turn(device="Arduino",messages=["Resetting","Yes"],replies=["Was the LED lit?"],online=True)
        self.assertEqual(turn(t,"mock")["source"],"Groq")

    @patch("circuitsage.consult.complete")
    def test_device_independent_screen(self,ai):
        import json
        for question in ["Did it power on?", "Was the touch screen responsive?", "Did the machine stop?", "Was there a short beep?"]:
            ai.return_value=json.dumps(dict(decision="ask",text=question))
            self.assertEqual(flow("Device remains unresponsive",online=True)["source"],"Groq")
        for question in ["Did it fail? Disconnect the plug.", "Please power on the board.", "Open the cover. Was there a short beep?"]:
            ai.return_value=json.dumps(dict(decision="ask",text=question))
            self.assertNotEqual(flow("Device remains unresponsive",online=True)["source"],"Groq")
        self.assertEqual(flow("exposed mains wire",online=True)["source"],"Safety")

    def test_name_correction(self):
        from v4.memory import brief
        for name in ["AC nhn air conditioner","TV nahi television","i mean printer"]:
            self.assertFalse(brief(["Stopped",name],["Which model?"]))
        self.assertTrue(brief(["Stopped","HP 2100"],["Which model?"]))

    @patch("circuitsage.consult.complete")
    def test_unverified_spec(self,ai):
        ai.return_value='{"decision":"ask","text":"Was the reset line (pin 10) active?"}'
        r=flow("Arduino boot loop",online=True)
        self.assertNotIn("pin 10",r["answer"])
        self.assertEqual(r["source"],"Groq")
        ai.return_value='{"decision":"ask","text":"Was the supply rated 12V?"}'
        self.assertNotEqual(flow("Router issue",online=True)["source"],"Groq")
        t=Turn(device="Air conditioner",messages=["auto off","AC nhn air conditioner"],replies=["When?"],online=True)
        self.assertTrue(turn(t,"mock")["conversational"])

    @patch("circuitsage.consult.complete")
    def test_one_screened_retry(self,ai):
        from unittest.mock import Mock
        charge=Mock(return_value="mock")
        t=Turn(device="Auto",messages=["Device failed"],replies=[],online=True)
        unsafe='{"decision":"ask","text":"Open the cover."}'
        ai.side_effect=[unsafe,'{"decision":"ask","text":"When did it fail?"}']
        self.assertEqual(turn(t,charge)["answer"],"When did it fail?")
        self.assertEqual(charge.call_count,2)
        ai.side_effect=[unsafe,unsafe]
        self.assertEqual(turn(t,charge)["source"],"AI unavailable")
        self.assertEqual(charge.call_count,4)
