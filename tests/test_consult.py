import unittest
from unittest.mock import patch
from circuitsage.consult import respond, GROUPS, STOP

class Consult(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(len(GROUPS),6)
        for group in GROUPS.values():
            for d in group+["My instrument"]:
                for mode in (False,True):
                    self.assertFalse(respond(d,["issue"],[],mode)[2])
    def test_hazard(self):
        self.assertEqual(respond("Fridge",["dhuan"],[])[0],STOP)
    @patch("circuitsage.consult.complete")
    def test_flow(self,send):
        send.side_effect=['{"decision":"ask","text":"Was it cold?"}','{"decision":"assess","text":"Air circulation may be limited.","tip":"cooling"}']
        q,_,done=respond("Fridge",["warm"],[],True,"mock")
        self.assertFalse(done)
        self.assertTrue(respond("Fridge",["warm","yes"],[q],True,"mock")[2])
        self.assertIn("technical",send.call_args.args[1][0]["content"])
