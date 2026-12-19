import unittest
from itertools import product

from domain import dashboard, matches, metrics, password_hash, require_role, score, validate


class Rules(unittest.TestCase):
    def test_every_integer_answer_combination(self):
        for answers in product(range(11), repeat=3):
            # Independent integer reference in tenths. Division by 3 cannot tie.
            tenths, remainder = divmod(sum(answers) * 100, 3)
            expected = (tenths + (remainder == 2)) / 10
            self.assertEqual(score(list(answers)), expected, answers)

    def test_average_uses_stored_scores_and_rounds_half_up(self):
        # Six respondents, one non-respondent. 9.9 / 6 = 1.65, displayed as 1.7.
        values = [0, 0, 0, 3.3, 3.3, 3.3, None]
        self.assertEqual(metrics(values), dict(
            average=1.7, respondents=6, eligible=7, participation=85.7
        ))
        self.assertEqual(metrics([0] * 5)["average"], 0.0)

    def test_scores(self):
        for values, expected in [([0]*3, 0), ([10]*3, 100), ([1, 2, 4], 23.3),
                                 ([7, 8, 6], 70), ([2, 2, 4], 26.7)]:
            self.assertEqual(score(values), expected)

    def test_invalid_answers(self):
        for bad in [[None, 4, 5], [True, 1, 2], [1, 2], [11, 2, 3], [-1, 0, 0],
                    [1.5, 2, 3], ["2", 2, 3], [1]*4]:
            with self.assertRaises(ValueError):
                score(bad)
        validate([None, 0, 10], False)
        with self.assertRaises(ValueError):
            validate([None, 2, 11], False)

    def test_suppression_and_denominator(self):
        self.assertIsNone(metrics([])["participation"])
        for n in range(5):
            m = metrics([0]*n + [None])
            self.assertEqual(m["respondents"], n)
            self.assertNotIn("average", m)
        self.assertEqual(metrics([0, 50, 75, 80, 95, None]),
                         dict(average=60, respondents=5, eligible=6, participation=83.3))

    def test_filtered_report(self):
        rows = [{"team": "A", "score": 90}]*4 + [{"team": "B", "score": 40}]
        self.assertEqual(dashboard(["A", "B"], rows, None)["summary"]["average"], 80)
        self.assertNotIn("average", dashboard(["A", "B"], rows, "A")["summary"])
        with self.assertRaises(ValueError):
            dashboard(["A", "B"], rows, "C")

    def test_roles(self):
        for a, b in [("employee", "hr"), ("hr", "employee")]:
            require_role({"role": a}, a)
            with self.assertRaises(PermissionError):
                require_role({"role": a}, b)

    def test_passwords(self):
        encoded = password_hash("example")
        self.assertTrue(matches("example", encoded))
        self.assertFalse(matches("wrong", encoded))
        self.assertNotEqual(encoded, password_hash("example"))
