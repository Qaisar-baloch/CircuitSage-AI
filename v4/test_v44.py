import unittest
from unittest.mock import patch
from v4.server import Turn,turn
from v4.memory import brief,evidence,extract

class Memory(unittest.TestCase):
    def test_identity(self):
        self.assertEqual(extract("Samsung MS23K microwave display chal rahi hai"),dict(power="Yes",brand="Samsung",model="MS23K"))
        self.assertEqual(extract("display nahi chal rahi")["power"],"No")

    def test_screenshot(self):
        f=brief(["Microwave start nahi ho raha. Display chal rahi hai","haan","nahn kuch nhn","Nahi"],["Door fully closed?","Any error code?","Internal light when pressing Start button?"])
        self.assertEqual(f["Interior light"],"No")
        self.assertNotIn("Start response",f)
        self.assertEqual(f["Door appeared closed"],"Yes")
        self.assertEqual(f["Error code"],"None reported")
        self.assertIn("unknown",evidence(f)[-1])

    @patch("circuitsage.consult.complete")
    def test_filter(self,stub):
        for q in ["Was the display lit?","Did you hear a beep? Was the door closed?"]:
            stub.return_value='{"decision":"ask","text":"'+q+'"}'
            r=turn(Turn(device="Microwave",messages=["Display chal rahi hai"],replies=[],online=True),"fake")
            self.assertEqual(r["source"],"AI unavailable")
            self.assertTrue(r["conversational"])

    def test_reason(self):
        self.assertIn("Start input",evidence({"Display / indicator":"Yes","Start response":"No","Other keys":"Yes"})[-1])
