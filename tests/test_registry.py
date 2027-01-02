import contextlib
import copy
import datetime as dt
import io
import math
import tempfile
import unittest
from pathlib import Path

from shock_response import matrix, registry
from shock_response.__main__ import main

FIXTURES = Path(__file__).parent / "fixtures" / "registry"
NAME = "fixture-2020-03-02-treasurer-steps-down.yml"
SHOCK = FIXTURES / "shocks" / "fixture" / "2020-03-02-treasurer-steps-down.yml"
PREDICTION = FIXTURES / "predictions" / NAME
OUTCOMES = FIXTURES / "results" / NAME


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


class RegistryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = matrix.load()

    def setUp(self):
        self.shock = registry.read_yaml(SHOCK)
        self.prediction = registry.read_yaml(PREDICTION)
        self.outcomes = registry.read_yaml(OUTCOMES)

    def test_fixtures_are_valid(self):
        self.assertEqual(registry.validate_shock(self.shock, self.m, SHOCK), [])
        self.assertEqual(registry.validate_prediction(self.prediction, self.m, self.shock), [])
        self.assertEqual(registry.validate_outcomes(self.outcomes, self.m, self.prediction), [])

    def test_the_schema_example_in_the_registry_readme_is_rejected_as_a_template(self):
        # The README example has empty nodes, source and ties. It shows the shape of an
        # entry and must not pass as one.
        text = (matrix.ROOT / "shocks" / "README.md").read_text(encoding="utf-8")
        block = text.split("```yaml\n")[1].split("```")[0].replace("[<resolved entity ids>]", "[]")
        import yaml
        problems = registry.validate_shock(yaml.safe_load(block), self.m)
        self.assertIn("nodes must be a non-empty list of entity ids", problems)
        self.assertIn("source.ref must be a non-empty string", problems)
        self.assertIn("eligible_ties.treatment must be a non-empty list", problems)
        self.assertNotIn("class must be one of", " ".join(problems))

    def shock_problems(self, **changes):
        entry = copy.deepcopy(self.shock)
        entry.update(changes)
        return registry.validate_shock(entry, self.m, SHOCK)

    def test_shock_rejects_an_unknown_class(self):
        self.assertTrue(any("class must be one of" in p for p in self.shock_problems(**{"class": "merger"})))

    def test_shock_rejects_an_id_that_does_not_carry_system_and_date(self):
        self.assertTrue(any("id must be" in p for p in self.shock_problems(id="treasurer-steps-down")))

    def test_shock_rejects_a_file_in_the_wrong_place(self):
        problems = registry.validate_shock(self.shock, self.m, Path("shocks/other/2020-03-02-x.yml"))
        self.assertEqual(problems, ["file must be at shocks/fixture/2020-03-02-treasurer-steps-down.yml"])

    def test_shock_rejects_a_date_written_as_text(self):
        self.assertIn("date must be an ISO date (YYYY-MM-DD)", self.shock_problems(date="March 2020"))

    def test_shock_rejects_a_tie_in_both_arms(self):
        ties = {"treatment": [["person-a", "person-b"]], "control": [["person-a", "person-b"]]}
        self.assertTrue(any("listed twice" in p for p in self.shock_problems(eligible_ties=ties)))

    def test_shock_reports_every_missing_field(self):
        self.assertEqual(len(registry.validate_shock({"id": "x"}, self.m)), 7)

    def prediction_problems(self, mutate):
        record = copy.deepcopy(self.prediction)
        mutate(record)
        return registry.validate_prediction(record, self.m, self.shock)

    def test_prediction_rejects_a_cutoff_after_the_window_opens(self):
        def late(record):
            record["cutoff"]["timestamp"] = dt.datetime(2020, 3, 4, tzinfo=dt.timezone.utc)
        self.assertIn("cutoff.timestamp must not be later than window.opens", self.prediction_problems(late))

    def test_prediction_rejects_an_anchor_published_after_the_window_opens(self):
        def late(record):
            record["anchor"]["published"] = dt.datetime(2020, 3, 4, tzinfo=dt.timezone.utc)
        self.assertIn("anchor.published must not be later than window.opens", self.prediction_problems(late))

    def test_prediction_rejects_a_missing_anchor_url(self):
        def blank(record):
            record["anchor"]["url"] = ""
        self.assertTrue(any("anchor.url" in p for p in self.prediction_problems(blank)))

    def test_prediction_rejects_probabilities_that_do_not_sum_to_one(self):
        def skew(record):
            record["ties"][0]["probabilities"]["persists"] = 0.9
        self.assertTrue(any("probabilities sum to" in p for p in self.prediction_problems(skew)))

    def test_prediction_rejects_a_different_scoring_rule(self):
        def swap(record):
            record["scoring"] = "accuracy"
        self.assertIn('scoring must be "brier-per-tie, log-pooled"', self.prediction_problems(swap))

    def test_prediction_rejects_an_unknown_mechanism(self):
        def swap(record):
            record["mechanisms"] = {"friendship": 1.0}
        self.assertIn("unknown mechanisms: friendship", self.prediction_problems(swap))

    def test_prediction_must_cover_exactly_the_eligible_ties(self):
        def drop(record):
            record["ties"].pop()
        self.assertIn("eligible tie ['person-d', 'person-e'] has no forecast", self.prediction_problems(drop))
        def add(record):
            record["ties"].append({"tie": ["person-x", "person-y"], "probabilities": dict(record["ties"][0]["probabilities"])})
        self.assertIn("tie ['person-x', 'person-y'] is not eligible under the shock entry", self.prediction_problems(add))

    def test_outcomes_reject_an_observation_before_the_window_closes(self):
        record = copy.deepcopy(self.outcomes)
        record["observed"] = dt.datetime(2020, 4, 1, tzinfo=dt.timezone.utc)
        problems = registry.validate_outcomes(record, self.m, self.prediction)
        self.assertEqual(problems, ["observed is earlier than window.closes. The window has not ended"])

    def test_outcomes_reject_an_outcome_outside_task_1(self):
        record = copy.deepcopy(self.outcomes)
        record["ties"][0]["outcome"] = "merges"
        self.assertTrue(any("outcome must be one of" in p for p in registry.validate_outcomes(record, self.m)))

    def test_outcomes_reject_an_outcome_with_no_source(self):
        record = copy.deepcopy(self.outcomes)
        del record["ties"][0]["source"]
        self.assertTrue(any("source must say" in p for p in registry.validate_outcomes(record, self.m)))


class CommandLineTest(unittest.TestCase):
    def test_claims_exits_zero_and_counts_every_claim(self):
        code, out = run("claims")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"(\d+) of \1 claims hold\.")

    def test_matrix_and_gaps_print(self):
        code, out = run("matrix")
        self.assertEqual(code, 0)
        self.assertIn("obligation    transfers  transfers", out)
        code, out = run("gaps")
        self.assertEqual(code, 0)
        self.assertIn("15 of 21", out)
        self.assertIn("affiliation vs common-cause", out)

    def test_validate_says_the_real_registry_is_empty(self):
        # This test fails on the day the first real entry is committed. That is the
        # moment to update the Status sections, which all say the registry is empty.
        code, out = run("validate")
        self.assertEqual(code, 0)
        self.assertIn("0 shock entries, 0 prediction records, 0 outcome records.", out)
        self.assertIn("The registry is empty. Nothing was validated.", out)

    def test_validate_reads_a_populated_registry(self):
        code, out = run("validate", "--root", str(FIXTURES))
        self.assertEqual(code, 0, out)
        self.assertIn("1 shock entries, 1 prediction records, 1 outcome records.", out)

    def test_score_on_the_fixture(self):
        code, out = run("score", str(PREDICTION), str(OUTCOMES))
        self.assertEqual(code, 0, out)
        self.assertIn("person-a - person-b: observed transfers, Brier 0.5000, log 0.6931", out)
        self.assertIn("person-a - person-c: no outcome recorded, not scored", out)
        self.assertIn(f"2 ties scored. Mean Brier 0.2500. Pooled log score {math.log(2) / 2:.4f}.", out)


    def test_a_broken_record_is_reported(self):
        for text in ("", "a: [b", "id: [1, 2]"):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as root:
                (Path(root) / "shocks").mkdir()
                (Path(root) / "shocks" / "a.yml").write_text(text, encoding="utf-8")
                code, out = run("validate", "--root", root)
                self.assertEqual(code, 1, out)
                self.assertIn("FAIL  shocks/a.yml", out)

    def test_a_missing_folder_fails(self):
        code, out = run("validate", "--root", "no-such-folder")
        self.assertEqual(code, 1, out)


if __name__ == "__main__":
    unittest.main()
