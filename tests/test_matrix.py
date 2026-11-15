import unittest

from shock_response import claims, matrix
from shock_response.matrix import OFF_VOCABULARY, UNSTATED


def _word(n):
    return ["Zero", "One", "Two", "Three", "Four", "Five"][n]


class MatrixTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = matrix.load()

    def test_every_cell_quotes_a_sentence_that_is_still_in_its_source(self):
        for cell in self.m.cells.values():
            with self.subTest(mechanism=cell.mechanism, shock_class=cell.shock_class):
                self.assertTrue(matrix.quote_present(cell.quote, cell.source), cell.quote)

    def test_every_mechanism_file_is_in_the_matrix_and_the_reverse(self):
        on_disk = {
            f"mechanisms/{p.name}"
            for p in (matrix.ROOT / "mechanisms").glob("*.md")
            if p.name != "README.md"
        }
        self.assertEqual(on_disk, {spec["file"] for spec in self.m.mechanisms.values()})

    def test_every_mechanism_file_carries_the_fields_the_library_promises(self):
        grades = ("VERIFIED", "LIKELY", "UNSURE", "QUARANTINED")
        for name, spec in self.m.mechanisms.items():
            text = (matrix.ROOT / spec["file"]).read_text(encoding="utf-8")
            with self.subTest(mechanism=name):
                self.assertTrue(text.startswith(f"# {spec['title']}\n"))
                for field in ("Definition", "Prediction under shock", "Discriminator",
                              "Identifiable under", "Grade", "Falsified by"):
                    self.assertIn(f"**{field}.**", text)
                grade = text.split("**Grade.**")[1].split()[0].rstrip(".")
                self.assertIn(grade, grades)

    def test_every_shock_class_has_a_row_in_the_registry_table(self):
        table = (matrix.ROOT / "shocks" / "README.md").read_text(encoding="utf-8")
        for label in self.m.classes.values():
            self.assertIn(f"| {label} |", table)

    def test_task_1_outcomes_match_the_benchmark_spec(self):
        spec = (matrix.ROOT / "benchmarks" / "README.md").read_text(encoding="utf-8")
        for outcome in self.m.outcomes:
            self.assertIn(f"`{outcome}`", spec)

    def test_unstated_pairs_report_unstated_and_are_never_separated(self):
        self.assertEqual(self.m.outcome("exchange", "endpoint-removal"), UNSTATED)
        self.assertFalse(self.m.separated("exchange", "obligation", "endpoint-removal"))

    def test_off_vocabulary_cells_are_never_separated(self):
        self.assertEqual(self.m.outcome("status", "public-status-change"), OFF_VOCABULARY)
        self.assertFalse(self.m.separated("status", "affiliation", "public-status-change"))

    def test_unknown_names_raise(self):
        with self.assertRaises(KeyError):
            self.m.outcome("friendship", "substitution")
        with self.assertRaises(KeyError):
            self.m.outcome("exchange", "earthquake")

    def test_the_six_separated_pairs(self):
        separated = {
            (a, b): self.m.separating_classes(a, b)
            for a in self.m.mechanisms for b in self.m.mechanisms
            if a < b and self.m.separating_classes(a, b)
        }
        self.assertEqual(separated, {
            ("affiliation", "brokerage"): ["disintermediation"],
            ("affiliation", "dependence"): ["substitution"],
            ("affiliation", "exchange"): ["resource-termination"],
            ("affiliation", "obligation"): ["endpoint-removal", "role-transfer"],
            ("common-cause", "obligation"): ["endpoint-removal", "role-transfer"],
            ("dependence", "exchange"): ["resource-termination", "substitution"],
        })

    def test_gaps_recorded_in_the_notes(self):
        # notes/README.md states these numbers. If the library changes them, the notes
        # have to change in the same commit.
        notes = matrix.normalise((matrix.ROOT / "notes" / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(len(self.m.unseparated_pairs()), 15)
        self.assertIn("15 of the 21 mechanism pairs", notes)
        self.assertIn(("affiliation", "common-cause"), self.m.unseparated_pairs())
        self.assertEqual(self.m.unpredicted_outcomes(), ["channel-shift"])
        self.assertIn("No mechanism predicts `channel-shift`", notes)
        self.assertEqual([c.mechanism for c in self.m.off_vocabulary_cells()], ["status"])
        self.assertEqual(self.m.unstated_count(), 32)
        self.assertIn("32 of the 49", notes)

    def test_counts_quoted_in_the_readme(self):
        readme = matrix.normalise((matrix.ROOT / "README.md").read_text(encoding="utf-8"))
        contrast = sum(1 for c in self.m.cells.values() if c.basis == "contrast")
        self.assertIn(f"{_word(contrast)} of its {len(self.m.cells)} cells are inferred", readme)
        self.assertIn(f"| {len(claims.load_claims())} sentences from the files above", readme)
        self.assertIn("15 of the 21 mechanism pairs", readme)

    def test_mixture_keeps_weight_with_no_prediction_out_of_the_outcomes(self):
        mix = self.m.mixture({"obligation": 0.5, "affiliation": 0.25, "exchange": 0.25}, "endpoint-removal")
        self.assertEqual(mix["transfers"], 0.5)
        self.assertEqual(mix["persists"], 0.25)
        self.assertEqual(mix[UNSTATED], 0.25)
        self.assertAlmostEqual(sum(mix.values()), 1.0)

    def test_mixture_rejects_weights_that_do_not_sum_to_one(self):
        with self.assertRaises(ValueError):
            self.m.mixture({"obligation": 0.5}, "endpoint-removal")


class ClaimsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = matrix.load()

    def test_every_claim_in_claims_toml_holds(self):
        for verdict in claims.check(self.m):
            with self.subTest(source=verdict.source, quote=verdict.quote):
                self.assertTrue(verdict.holds, verdict.reason)

    def decide(self, **claim):
        claim.setdefault("source", "README.md")
        claim.setdefault("quote", "shock-response")
        return claims.check(self.m, [claim])[0]

    def test_claims_the_first_commit_made_and_the_library_does_not_support(self):
        # shocks/README.md: "obligation vs affiliation vs exchange"
        v = self.decide(kind="separates", **{"class": "endpoint-removal"},
                        pairs=[["obligation", "exchange"], ["affiliation", "exchange"]])
        self.assertFalse(v.holds)
        # shocks/README.md: "obligation vs everything else"
        others = [[x, "obligation"] for x in self.m.mechanisms if x != "obligation"]
        self.assertFalse(self.decide(kind="separates", **{"class": "role-transfer"}, pairs=others).holds)
        # shocks/README.md: "everything vs common cause"
        others = [[x, "common-cause"] for x in self.m.mechanisms if x != "common-cause"]
        for shock_class in self.m.classes:
            self.assertFalse(self.decide(kind="separates", **{"class": shock_class}, pairs=others).holds)
        # mechanisms/obligation.md: no other mechanism predicts the tie survives the
        # removal of an endpoint. Affiliation and common cause both state `persists`.
        survivors = {
            x for x in self.m.mechanisms
            if self.m.outcome(x, "endpoint-removal") in ("persists", "transfers")
        }
        self.assertEqual(survivors, {"obligation", "affiliation", "common-cause"})
        # mechanisms/affiliation.md: every other mechanism predicts decay on
        # institutional exit. None of them states `dissolves`.
        decays = [x for x in self.m.mechanisms if self.m.outcome(x, "endpoint-removal") == "dissolves"]
        self.assertEqual(decays, [])

    def test_a_missing_quote_fails_the_claim(self):
        v = self.decide(kind="census", mechanisms=7, nulls=1, quote="a sentence nobody wrote")
        self.assertFalse(v.holds)
        self.assertEqual(v.reason, "quote not found in source")

    def test_a_recorded_gap_fails_once_the_gap_closes(self):
        v = self.decide(kind="unseparated", pair=["affiliation", "obligation"])
        self.assertFalse(v.holds)
        self.assertIn("Update the prose", v.reason)

    def test_only_fails_when_another_mechanism_states_the_outcome(self):
        self.assertFalse(self.decide(kind="only", mechanism="exchange", outcome="dissolves").holds)
        self.assertFalse(self.decide(kind="only", mechanism="status", outcome="transfers").holds)


if __name__ == "__main__":
    unittest.main()
