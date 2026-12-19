import unittest
from unittest.mock import patch
from v4.server import Turn,turn
from v4.triage import yesno

class V42(unittest.TestCase):
    def flow(self,*answers,device="Microwave",lang="Roman Urdu",**opts):
        replies=[]
        for i in range(len(answers)):
            result=turn(Turn(device=device,messages=answers[:i+1],replies=replies,language=lang,**opts),"fake" if opts.get("online") else "")
            replies.append(result["answer"])
            if i<len(answers)-1:
                self.assertFalse(result["done"],result)
        return result

    def test_screenshot(self):
        r=self.flow("on nahi hota","haan","nahn","nhn","haan","nhn model ka nhn pata","nhn","haan garam hua tha")
        self.assertIn("khana",r["answer"])
        self.assertFalse(r["done"])

    def test_body(self):
        self.assertIn("mamool",self.flow("garam hua","body")["answer"])
        self.assertEqual(self.flow("garam hua","body","haan")["source"],"Safety")

    def test_food(self):
        self.assertIn("clock",self.flow("garam hua","khana")["answer"])

    def test_unknown_heat(self):
        self.assertEqual(self.flow("garam hua","pata nahi")["source"],"Safety")

    def test_spellings(self):
        for word in ("nahn","nhn","nahi","nahin","nhi","no"):
            self.assertIs(yesno(word),False)
        self.assertIsNone(yesno("nhn pata mujhe"))

    def test_long_case(self):
        r=self.flow("band","haan","nahn","nahn","haan","pata nahi","nahi","haan garam hua tha","khana")
        self.assertTrue(r["done"])
        self.assertIn("Start button",r["answer"])
        self.assertIn("Doosra",r["answer"])

    def test_quick(self):
        self.assertTrue(self.flow("band","haan","haan",quick=True)["done"])

    def test_board(self):
        r=self.flow("boot failed","yes","download mode","unknown","unknown","no",device="ESP32",pro=True)
        self.assertIn("boot configuration",r["answer"])

    def test_photo_offer(self):
        self.assertIn("photo",self.flow("band","nahi","nahi")["answer"])

    def test_fridge(self):
        self.assertIn("darwaza",self.flow("cooling nahi","nahi",device="Refrigerator")["answer"])

    def test_urdu(self):
        self.assertIn("گھڑی",self.flow("خراب",lang="اردو")["answer"])

    @patch("circuitsage.consult.complete",return_value='{"decision":"ask","text":"What changed yesterday?"}')
    def test_cloud(self,stub):
        self.assertEqual(self.flow("band",online=True)["source"],"Groq")
        self.assertNotEqual(self.flow("band","haan",online=True)["answer"],"What changed yesterday?")

    def test_followup(self):
        self.assertIn("Pichli service",self.flow("phir band",prior="power outage")["answer"])

    def test_hot_variants(self):
        for phrase in ("bht garam", "boht garam", "bahut garam"):
            self.assertEqual(self.flow(phrase)["source"],"Safety")

    def test_legacy_replay(self):
        t=Turn(device="Microwave",language="Roman Urdu",messages=["band","haan","nahn","nhn model ka nhn pata","haan garam hua tha"],replies=["Jab masla hua, kya clock thi?","Kya lock ka nishan ya code tha?","Model kya hai?","Kya pehle koi ajeeb boo ya hadd se zyada garmi mehsoos hui thi?"])
        self.assertIn("khana",turn(t,"")["answer"])

    @patch("circuitsage.consult.complete")
    def test_safety_before_cloud(self,stub):
        result=turn(Turn(device="Auto",messages=["mera microwave","haan"],replies=["Kya ajeeb boo thi?"],online=True),"fake")
        self.assertEqual(result["source"],"Safety")
        self.assertEqual(result["detected"]["device"],"Microwave")
        stub.assert_not_called()

    def test_repeated_complaint(self):
        r=self.flow("mera microwave","mera microwave")
        self.assertEqual(r["source"],"Clarification")
        self.assertFalse(r["facts"])
