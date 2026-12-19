import unittest
from unittest.mock import patch
from v4.server import Turn,turn,lab

class Interview(unittest.TestCase):
    def flow(self,*messages,pro=False):
        replies=[]
        for i in range(len(messages)):
            result=turn(Turn(device="Microwave",messages=list(messages[:i+1]),replies=replies,pro=pro),"")
            replies.append(result["answer"])
        return result

    def test_supply(self):
        self.assertIn("shared outage",self.flow("no power","no","yes","unknown","no")["answer"])

    def test_lock(self):
        self.assertIn("lock",self.flow("no power","yes")["answer"])

    def test_danger(self):
        self.assertEqual(self.flow("no power","no","yes","unknown","yes")["source"],"Safety")

    def test_professional(self):
        self.assertIn("IC marking",self.flow("no power","yes","no",pro=True)["answer"])

    @patch("circuitsage.consult.complete",return_value='{"decision":"assess","text":"Possible supply fault."}')
    def test_premature(self,stub):
        result=turn(Turn(device="Microwave",messages=["no power","no"],replies=["Clock visible?"],online=True),"fake")
        stub.assert_called_once()
        self.assertFalse(result["done"])

    @patch("circuitsage.consult.complete")
    def test_device_conflict(self,stub):
        from fastapi import HTTPException
        message="Mera microwave kal tak bilkul theek chal raha tha lekin aaj on nahi ho raha."
        t=Turn(device="Home appliances / Refrigerator",messages=[message],replies=[],online=True,pro=True,language="Roman Urdu")
        with self.assertRaises(HTTPException) as err:
            turn(t,"fake")
        self.assertIn("Microwave",err.exception.detail)
        stub.assert_not_called()
        stub.return_value='{"decision":"ask","text":"Was the clock visible?"}'
        t.device="Home appliances / Microwave"
        result=turn(t,"fake")
        self.assertIn("clock",result["answer"])
        self.assertFalse(result["done"])
        t.device="Home appliances / Refrigerator"
        t.messages=[message+" dhuan"]
        self.assertEqual(turn(t,"fake")["source"],"Safety")
        stub.assert_called_once()

    def test_lab(self):
        self.assertEqual(len({lab(board=i)["ranks"][0][0] for i in range(8)}),8)
