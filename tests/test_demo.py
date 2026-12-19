import unittest
from circuitsage.bench import LAB, simulate, posterior
from circuitsage.consult import respond,STOP


class DemoTests(unittest.TestCase):
    def test_lab(self):
        for profile in LAB:
            for seed in range(10):
                scores,steps,fault=simulate(profile,seed,3)
                self.assertEqual((scores,steps,fault),simulate(profile,seed,3))
                self.assertAlmostEqual(sum(w for _,w in scores),1)
                self.assertEqual(len(set(n for n,_,_ in steps)),3)
                self.assertEqual(max(scores,key=lambda item:item[1])[0],fault)

    def test_conflict(self):
        with self.assertRaises(ValueError):
            posterior([.3,.7],[0,0])

    def test_languages(self):
        for lang,text in [("اردو","فریج"),("Roman Urdu","fridge")]:
            self.assertFalse(respond("Auto",[text],[],language=lang)[2])
            self.assertTrue(respond("Auto",[text,"yes"],[],language=lang)[2])

    def test_risks(self):
        for symptom in ["smoking","burning","shock","sparks","swollen","exposed","mains","wet","overheating","water ingress","liquid","damaged battery","fire","gas leak","230 V","bare wire","chingari","jhatka","دھواں","کرنٹ"]:
            self.assertEqual(respond("Auto",[symptom],[])[0],STOP,symptom)
