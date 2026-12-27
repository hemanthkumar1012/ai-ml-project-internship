"""Check the chat-model path with scripted replies. No network or API key is needed."""

import unittest
from unittest.mock import patch

import psycopg
from langchain_core.runnables import RunnableLambda

from backend import extract, rag
from backend.agents import call, prepare
from backend.storage import setup
from scripts.traces import conflict, taken

VISIT = {
    "intent": "visit",
    "problem": "fridge is making a loud noise",
    "landmark": "Lotus Temple",
    "slot": "16:00",
    "certainty": 0.9,
    "urgent": False,
    "question": None,
    "do_not_call": False,
}


def scripted(**changes):
    return RunnableLambda(lambda _: extract.Details(**{**VISIT, **changes}))


def broken(_):
    raise ConnectionError("provider offline")


class TestModel(unittest.TestCase):
    reply = "Well the fridge is making a loud noise, we stay just behind Lotus Temple, 4 pm"

    def read(self, model, text=None):
        with patch.object(extract, "remote", model), patch.object(extract, "MODEL", "scripted"):
            return extract.extract(text or self.reply)

    def test_model_fields_are_used(self):
        details, source = self.read(scripted())
        self.assertEqual((details["landmark"], details["slot"]), ("Lotus Temple", "16:00"))
        self.assertEqual((details["intent"], source), ("visit", "scripted"))

    def test_invented_fields_are_rejected(self):
        for change in ({"landmark": "City Hall"}, {"slot": "09:00"}, {"intent": "away"}):
            self.assertEqual(self.read(scripted(**change))[0]["intent"], "unclear", change)

    def test_rules_override_the_model(self):
        self.assertTrue(self.read(scripted(), "Do not call me again")[0]["do_not_call"])
        self.assertTrue(self.read(scripted(), "There is a burning smell")[0]["urgent"])
        details, _ = self.read(scripted(), "Come sometime after lunch, maybe")
        self.assertEqual((details["intent"], details["slot"]), ("unclear", None))

    def test_model_can_raise_urgency(self):
        details, _ = self.read(scripted(intent="urgent", urgent=True), "Flames behind my oven")
        self.assertTrue(details["urgent"])

    def test_provider_failure_uses_local_rules(self):
        details, source = self.read(RunnableLambda(broken), "Fan noisy, near Bank, 9 am")
        self.assertEqual((details["slot"], source), ("09:00", "local fallback"))

    def test_answer_cannot_change_a_price(self):
        question = "How much is the inspection fee?"
        for text, kept in (
            ("The inspection is ₹299, and repairs are quoted separately.", True),
            ("The inspection is ₹199.", False),
            ("The inspection has a fee.", False),
        ):
            with patch.object(rag, "writer", RunnableLambda(lambda _, text=text: text)):
                self.assertEqual(text in rag.answer(question)[1], kept)

    def test_price_list(self):
        for question, source in (
            ("How much does AC service cost?", "S1"),
            ("एसी सर्विस का शुल्क कितना है?", "S1"),
            ("What is the price of washing machine service?", "S2"),
            ("Which appliances do you repair?", "A1"),
            ("How long does the visit take?", "T1"),
        ):
            self.assertIn(f"[{source}]", rag.answer(question)[1])
        for question in ("How much does AC repair cost?", "What is the price of AC gas?"):
            self.assertEqual(rag.answer(question)[0], "review")

    def test_failed_trace_scenario(self):
        setup(True)
        with self.assertRaises(psycopg.errors.UniqueViolation):
            conflict(taken)

    def test_model_name_is_saved_with_the_call(self):
        setup(True)
        prepare()
        with patch.object(extract, "remote", scripted()), patch.object(extract, "MODEL", "m"):
            result = call("V01", "3", self.reply)
        self.assertEqual((result["action"], result["model"]), ("moved", "m"))
