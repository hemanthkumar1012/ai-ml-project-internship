"""Run each synthetic reply against a fresh 09:00 booking and two open 16:00 slots."""

import json
import unittest
from pathlib import Path

from backend.agents import call, prepare, resolve
from backend.storage import logs, setup, snapshot


def cases():
    path = Path(__file__).with_name("fresh_conversations.jsonl")
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


class TestConversations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def check_reply(self, text, expected):
        setup(True)
        r = call("V01", "3" if expected in ("move", "price") else "1", text)
        expected_action = {
            "move": "moved",
            "price": "moved",
            "stop": "opt_out",
            "away": "away",
            "urgent": "urgent",
        }.get(expected, "review")
        self.assertEqual(r["action"], expected_action, r["reason"])
        self.assertEqual(r["paused"], expected_action != "moved")
        state = snapshot()
        slots = {row["visit"]: row["slot"] for row in state["rows"]}
        self.assertEqual(state["blocked"], ["V01"] if expected == "stop" else [])
        self.assertEqual(state["held"], ["V01"] if expected == "hold" else [])
        self.assertEqual(
            slots.get("V01"), {"away": None, "moved": "16:00"}.get(expected_action, "09:00")
        )
        if expected_action in ("away", "moved"):
            self.assertEqual(slots["W1"], "09:00")
        self.assertEqual(logs.find_one({"_id": r["thread"]})["transcript"][-1], r["reason"])
        if expected == "price":
            self.assertIn("₹299", r["reason"])
            self.assertIn("[P1]", r["reason"])
        if expected == "unknown":
            self.assertIn("FAQ unavailable", r["reason"])
            self.assertNotIn("₹", r["reason"])
        if expected in ("hold", "stop"):
            self.assertEqual(call("V01", "2")["action"], "blocked")
            self.assertEqual(len(snapshot()["attempts"]), 1)
            resolve(r["thread"], "Follow-up arranged")
            self.assertEqual(
                call("V01", "1", "Fan noisy near Bank at 9 am")["action"],
                "confirmed" if expected == "hold" else "blocked",
            )
        return r

    def test_new_conversations(self):
        for case in cases():
            with self.subTest(text=case["text"]):
                self.check_reply(**case)

    def test_conflicting_signals(self):
        self.check_reply("I won't be home. Actually I can be home tomorrow.", "unclear")
        self.check_reply("If I won't be home tomorrow, can I change the time?", "unknown")
        setup(True)
        r = call("V01", "1", "Do not call me again. My oven is sparking.")
        self.assertEqual(r["action"], "urgent")
        self.assertEqual(snapshot()["blocked"], ["V01"])
        self.assertEqual(call("V01", "2")["action"], "blocked")

    def test_review_findings(self):
        self.check_reply("Please don't call me before 11 am", "hold")
        self.check_reply("My AC is noisy, near City Mall, 9 बजे रात", "unclear")
        self.check_reply("There is no burning smell, near Park, 2 pm", "unclear")
        self.check_reply("I won't be able to be home tomorrow", "away")
        r = self.check_reply(
            "Please reschedule my fridge repair. I live near Bank. How about 4 pm?", "move"
        )
        self.assertEqual(r["details"]["landmark"], "Bank")
        setup(True)
        r = call(
            "V07",
            "1",
            "My washer is leaking, near Central School, 2 pm. How much is the inspection fee?",
        )
        self.assertEqual(r["action"], "confirmed")
        self.assertIn("₹299", r["reason"])
        self.assertEqual(r["details"]["landmark"], "Central School")
