"""This suite owns both demo stores and resets them before each scenario."""

import json
import unittest

import psycopg

from backend.agents import call, prepare
from backend.config import ROOT, tomorrow
from backend.extract import Details, extract
from backend.rag import answer, faq
from backend.storage import database, setup, snapshot
from scripts.demo import cases, run_cases, simulate
from tests.check_language import check
from tests.test_api import check_api
from tests.test_claim import race


class TestDispatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def setUp(self):
        setup(True)

    def test_rubric(self):
        run_cases()

    def test_conversational_variants(self):
        self.assertTrue(check())

    def test_paraphrases_through_graph(self):
        first = call("V01", "1", "Please never ring me again")
        self.assertEqual(first["action"], "opt_out")
        self.assertTrue(first["paused"])
        self.assertEqual(call("V01", "1", "Call later")["action"], "blocked")
        self.assertEqual(len(snapshot()["attempts"]), 1)
        for phrase in ("Do you have weekend hours?", "Is the inspection fee refundable?"):
            r = call("V02", "1", phrase)
            self.assertEqual(r["action"], "review")
            self.assertTrue(r["paused"])
            self.assertNotIn("299", r["reason"])
        hindi = call("V03", "1", "फ्रिज खराब है मंदिर के पास कल सुबह 9 बजे आना")
        self.assertEqual(hindi["action"], "confirmed")
        english = call(
            "V04", "1", "My fridge is not cooling. I live by City Mall. Please come at 11 am."
        )
        self.assertEqual(english["action"], "confirmed")
        self.assertEqual(english["details"]["landmark"], "City Mall")

    def test_competing_transactions(self):
        race()

    def test_primary_key(self):
        with self.assertRaises(psycopg.errors.UniqueViolation), database() as db:
            db.execute("INSERT INTO schedule VALUES ('Anu',%s,'09:00','W4')", (tomorrow(),))
        self.assertEqual(len(snapshot()["rows"]), 10)

    def test_retry_and_resolution(self):
        check_api()

    def test_suppression(self):
        simulate(cases[7])
        self.assertEqual(call("V08", "1", "Fan broken, near Bank, 9 am")["action"], "blocked")
        self.assertEqual(len(snapshot()["attempts"]), 1)
        self.assertEqual(len(snapshot()["queue"]), 1)

    def test_move_and_cancel(self):
        result = simulate(cases[11])
        self.assertEqual(result["place"], "Dev 16:00")
        self.assertEqual(result["replacement"], "W1")
        self.assertEqual(call("V01", "2")["replacement"], "W2")
        self.assertEqual(call("V01", "2")["action"], "review")
        self.assertEqual(snapshot()["waiting"], ["W3", "W4"])

    def test_empty_queue(self):
        for c in cases[:10]:
            call(c["visit"], "2")
        self.assertEqual(len(snapshot()["rows"]), 4)
        self.assertEqual(snapshot()["waiting"], [])

    def test_mixed_and_hindi(self):
        self.assertEqual(call("V01", "3", "AC खराब है, near Metro, 4 pm")["action"], "moved")
        self.assertEqual(call("V02", "1", "जलने की गंध")["action"], "urgent")
        self.assertEqual(call("V03", "1", "दोबारा फोन मत करना")["action"], "opt_out")
        self.assertIn("₹299", simulate(cases[12])["reason"])

    def test_uncertainty(self):
        for text in ("Fan broken, near Metro, 2 pm or 4 pm", "Fan broken, near Bank, 9 am", ""):
            self.assertEqual(call("V01", "3", text)["action"], "review")
        self.assertEqual(snapshot()["rows"][0]["visit"], "V01")

    def test_policies(self):
        for row in faq:
            for q in row["questions"]:
                self.assertIn(row["id"], answer(q)[1])
        for missing in [
            "मरम्मत का खर्च कितना है?",
            "Who owns the company?",
            "How much will the repair cost?",
        ]:
            self.assertEqual(answer(missing)[0], "review")

    def test_samples(self):
        lines = (ROOT / "samples.jsonl").read_text(encoding="utf8").splitlines()
        self.assertEqual(len(lines), 10)
        for line in lines:
            sample = json.loads(line)
            Details.model_validate(sample["output"])
            self.assertEqual(extract(sample["input"])[0], sample["output"])


if __name__ == "__main__":
    unittest.main()
