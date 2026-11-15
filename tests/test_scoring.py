import math
import unittest

from shock_response import scoring

OUTCOMES = ("persists", "dissolves", "transfers", "channel-shift")


def forecast(persists=0.0, dissolves=0.0, transfers=0.0, shift=0.0):
    return {"persists": persists, "dissolves": dissolves, "transfers": transfers, "channel-shift": shift}


class ScoringTest(unittest.TestCase):
    def test_brier_is_zero_for_a_certain_correct_forecast(self):
        self.assertEqual(scoring.brier(forecast(persists=1.0), "persists"), 0.0)

    def test_brier_is_two_for_a_certain_wrong_forecast(self):
        self.assertEqual(scoring.brier(forecast(persists=1.0), "dissolves"), 2.0)

    def test_brier_is_three_quarters_for_a_uniform_forecast(self):
        self.assertAlmostEqual(scoring.brier(forecast(0.25, 0.25, 0.25, 0.25), "transfers"), 0.75)

    def test_brier_worked_example(self):
        # (0.7-1)^2 + 0.2^2 + 0.1^2 + 0^2 = 0.09 + 0.04 + 0.01
        self.assertAlmostEqual(scoring.brier(forecast(0.7, 0.2, 0.1), "persists"), 0.14)

    def test_log_score_worked_example(self):
        self.assertAlmostEqual(scoring.log_score(forecast(0.5, 0.5), "persists"), math.log(2))
        self.assertEqual(scoring.log_score(forecast(persists=1.0), "persists"), 0.0)

    def test_log_score_is_infinite_when_the_observed_outcome_was_given_zero(self):
        self.assertEqual(scoring.log_score(forecast(persists=1.0), "dissolves"), math.inf)

    def test_honest_forecast_beats_a_hedge_in_expectation(self):
        # Both rules are proper: under true probabilities q, reporting q scores best.
        q = forecast(0.6, 0.3, 0.1, 0.0)
        hedge = forecast(0.25, 0.25, 0.25, 0.25)
        overconfident = forecast(persists=1.0)
        def expected(rule, reported):
            return sum(p * rule(reported, o) for o, p in q.items() if p > 0)
        for rule in (scoring.brier, scoring.log_score):
            self.assertLess(expected(rule, q), expected(rule, hedge))
            self.assertLess(expected(rule, q), expected(rule, overconfident))

    def test_observed_outcome_outside_the_forecast_raises(self):
        with self.assertRaises(ValueError):
            scoring.brier(forecast(persists=1.0), "merges")

    def test_check_distribution(self):
        scoring.check_distribution(forecast(0.1, 0.2, 0.3, 0.4), OUTCOMES)
        bad = [
            forecast(0.5, 0.4),                               # sums to 0.9
            {"persists": 1.0},                                # missing outcomes
            {**forecast(persists=1.0), "merges": 0.0},        # extra outcome
            forecast(1.5, -0.5),                              # out of range
            {**forecast(), "persists": "1.0"},                # not a number
        ]
        for case in bad:
            with self.subTest(case=case), self.assertRaises(ValueError):
                scoring.check_distribution(case, OUTCOMES)

    def test_score_pools_resolved_ties_and_lists_the_rest(self):
        forecasts = {
            ("a", "b"): forecast(persists=0.5, transfers=0.5),
            ("a", "c"): forecast(0.25, 0.25, 0.25, 0.25),
            ("d", "e"): forecast(persists=1.0),
        }
        result = scoring.score(forecasts, {("a", "b"): "transfers", ("d", "e"): "persists"})
        self.assertEqual(result["n"], 2)
        self.assertEqual(result["unresolved"], [("a", "c")])
        self.assertAlmostEqual(result["per_tie"][("a", "b")]["brier"], 0.5)
        self.assertAlmostEqual(result["mean_brier"], 0.25)
        self.assertAlmostEqual(result["pooled_log"], math.log(2) / 2)

    def test_score_with_no_outcomes_reports_no_numbers(self):
        result = scoring.score({("a", "b"): forecast(persists=1.0)}, {})
        self.assertEqual(result["n"], 0)
        self.assertIsNone(result["mean_brier"])
        self.assertIsNone(result["pooled_log"])

    def test_outcome_for_a_tie_that_was_never_forecast_raises(self):
        with self.assertRaises(ValueError):
            scoring.score({("a", "b"): forecast(persists=1.0)}, {("x", "y"): "persists"})


if __name__ == "__main__":
    unittest.main()
