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
