import unittest
from unittest.mock import Mock
from v4.server import turn,Turn,catalog

def run(messages,device="Auto",lang="Roman Urdu"):
    replies=[]
    charge=Mock()
    for i in range(len(messages)):
        r=turn(Turn(messages=messages[:i+1],replies=replies,device=device,language=lang,online=False),charge)
        replies.append(r["answer"])
    charge.assert_not_called()
    return r

class V50(unittest.TestCase):
    def test_all_codes(self):
        for brand,rows in catalog()["guides"].items():
            for row in rows:
                for code in row["codes"]:
                    r=run([brand+" washer error "+code])
                    self.assertIn(brand,r["source"])
                    self.assertIn(row["roman"],r["answer"])
                    self.assertEqual(row["url"],r["reference"]["url"])

    def test_demo(self):
        r=run(["Meri Samsung washing machine par 5C aa raha hai.","haan","ji"],"Home appliances / Washing machine")
        self.assertTrue(r["done"])
        self.assertIn("dobara",r["answer"])
        self.assertIn("Drum",r["answer"])

    def test_roman(self):
        r=run(["Meri Bosch kapray dhone wali machine E18 paani reh gaya"])
        self.assertIn("pehle bhi",r["answer"])

    def test_model(self):
        r=run(["LG error FE"],"Home appliances / Washing machine / T123")
        self.assertIn("zyada",r["answer"])

    def test_hazard(self):
        r=run(["Samsung washer 5C","smoke coming out"])
        self.assertEqual(r["source"],"Safety")
        self.assertIsNone(r["reference"])

    def test_english(self):
        r=run(["Bosch washing machine E18","no","unknown"],lang="English")
        self.assertIn("empty drum",r["answer"])
        self.assertNotIn("recurred",r["answer"])
