"""Combine new landmarks and faults with valid and invalid clock expressions."""

import unittest
from itertools import product

from tests.check_language import evaluate


class TestCombinations(unittest.TestCase):
    def test_slot_variations(self):
        problems = ["Freezer rattling", "पंखा धीमा चल रहा है", "Cooler se paani tapakta hai"]
        landmarks = ["Cedar Arcade", "Blue Bridge", "रेलवे स्टेशन"]
        times = {
            "nine a.m.": "09:00",
            "सुबह ११ बजे": "11:00",
            "2 in the afternoon": "14:00",
            "shaam 4 baje": "16:00",
            "9 baje raat": None,
            "11 in the evening": None,
            "सुबह ४ बजे": None,
            "14:30": None,
        }
        for problem, landmark, clock in product(problems, landmarks, times):
            text = f"{problem}, near {landmark}, {clock}"
            slot = times[clock]
            case = {"text": text, "slot": slot}
            if slot:
                case.update(problem=problem, landmark=landmark)
            with self.subTest(text=text):
                self.assertEqual(evaluate(case), "visit" if slot else "unclear")
