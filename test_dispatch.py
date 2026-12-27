"""Regression tests for state transitions outside the eight supplied examples."""
import unittest
from demo import call, seed, verify


class DispatchTest(unittest.TestCase):
    def test_rubric(self):
        verify()

    def test_ambiguous_slot(self):
        r = call(1, "3", "Fan broken, near Metro, 2 pm or 4 pm")
        self.assertTrue(r["human"])
        self.assertIsNone(r["details"]["slot"])

    def test_same_time(self):
        r = call(1, "3", "AC noisy, near Central Park, 9 am")
        self.assertTrue(r["human"])
        self.assertEqual(r["schedule"], seed()[0])

    def test_silence_ignores_stale_reply(self):
        self.assertEqual(call(1, "", "burning smell")["action"], "pending")

    def test_queue_empty(self):
        r = call(10, "2", "", (seed()[0], []))
        self.assertEqual(len(r["schedule"]), 9)
        self.assertNotIn("replacement", r)

    def test_duplicate_cancellation(self):
        first = call(10, "2", "")
        second = call(10, "2", "", (first["schedule"], first["waiting"]))
        self.assertEqual(second["waiting"], ["W2", "W3", "W4"])
        self.assertTrue(second["human"])

    def test_no_dispatch_on_urgent_hindi(self):
        r = call(2, "1", "जलने की गंध, मंदिर के पास, दोपहर 2 बजे")
        self.assertEqual(r["action"], "urgent")
        self.assertEqual(r["schedule"], seed()[0])

    def test_hindi_suppression(self):
        self.assertEqual(call(3, "3", "दोबारा फोन मत करना")["action"], "opt_out")

    def test_all_appointments_cancelled(self):
        state = seed()
        for i in range(1, 11):
            r = call(i, "2", "", state)
            state = r["schedule"], r["waiting"]
        self.assertEqual(sorted(state[0].values()), ["W1", "W2", "W3", "W4"])
        self.assertFalse(state[1])


if __name__ == "__main__":
    unittest.main()
