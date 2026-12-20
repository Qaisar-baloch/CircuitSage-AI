import unittest
from unittest.mock import patch,Mock
from v4.server import Turn,turn,Record,export,catalog
from v4.fieldguide import regions,washer

def sample(msg,device="Washing machine"):
    return Turn(messages=[msg],replies=[],device=device,online=True,language="Roman Urdu")

class Release49(unittest.TestCase):
    def test_codes_do_not_spend_quota(self):
        cost=Mock()
        for row in catalog()["codes"]:
            for code in row["codes"]:
                r=turn(sample("Samsung error "+code).model_copy(update={"online":False}),cost)
                self.assertIn(row["roman"],r["answer"])
                self.assertIsNone(r["usage"])
        cost.assert_not_called()

    def test_scope(self):
        for msg in ["LG 5C","Samsung 5C2","Samsung 4C 5C","Samsung code nahi","Samsung mujhe bata de"]:
            self.assertIsNone(washer(sample(msg)))
        self.assertIsNone(washer(sample("Samsung error 4C","Microwave")))

    def test_safety(self):
        cost=Mock()
        r=turn(sample("Samsung 4C smoke"),cost)
        self.assertEqual(r["source"],"Safety")
        self.assertIsNone(r["reference"])
        cost.assert_not_called()

    def test_regions(self):
        data={"regions":[{"label":"U1","cell":4},{"label":"U1","cell":6},{"label":"R5","cell":10},{"label":"R3","cell":True},{"label":"LM358","cell":2}]}
        self.assertEqual(regions(data,"U1 R5 R3 LM358P"),[dict(label="U1",cell=4)])
        self.assertFalse(regions(dict(regions="oops"),"U1"))

    @patch("circuitsage.consult.complete",side_effect=ValueError("Free request limit reached. Try later."))
    def test_outage(self,call):
        r=turn(sample("display on","Microwave"),"mock")
        self.assertIn("limited",r["fallback"])
        self.assertIsNone(r["usage"])
        call.assert_called_once()

    @patch("circuitsage.consult.complete",return_value='{"decision":"ask","text":"Display chal rahi hai? Is it on?"}')
    def test_repeated(self,call):
        r=turn(sample("display on","Microwave"),"mock")
        self.assertTrue(r["fallback"])
        self.assertNotIn("Is it on",r["answer"])

    def test_passport(self):
        record=Record(mode="Professional",model="",device="Custom PCB",log=[("LM358","unclear")],prices=[1,None,None,None,None])
        self.assertIn(b"ti.com/product/LM358",export("html",record).body)
        self.assertTrue(export("pdf",record).body.startswith(b"%PDF"))
        for changes in [dict(mode="Consumer"),dict(log=[("LM358 smoke","Safety")]),dict(log=[("LM358P","Unknown")])]:
            self.assertNotIn(b"ti.com/product/LM358",export("html",record.model_copy(update=changes)).body)

