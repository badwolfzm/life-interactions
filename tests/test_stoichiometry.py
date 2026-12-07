import contextlib
import io
import unittest
from fractions import Fraction

from life_interactions.stoichiometry import (
    Species, coefficient, load_stoichiometry, main, residual,
)


class StoichiometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.species, cls.entries = load_stoichiometry()

    def test_all_explicit_equations_balance(self):
        self.assertGreaterEqual(len(self.entries), 8)
        for entry in self.entries:
            with self.subTest(reaction=entry["reaction_id"]):
                self.assertTrue(residual(self.species, entry["terms"]).balanced)

    def test_exact_half(self):
        self.assertEqual(coefficient("-1/2"), Fraction(-1, 2))
        self.assertTrue(residual(self.species, {
            "hydrogen": -1, "oxygen": "-1/2", "water": 1,
        }).balanced)

    def test_detect_missing_oxygen(self):
        r = residual(self.species, {"hydrogen": -1, "water": 1})
        self.assertEqual(r.atoms, {"O": Fraction(1)})
        self.assertFalse(r.balanced)

    def test_detect_charge_only_error(self):
        species = {"neutral": Species({"H": 1}, 0), "ion": Species({"H": 1}, 1)}
        r = residual(species, {"neutral": -1, "ion": 1})
        self.assertEqual(r.atoms, {})
        self.assertEqual(r.charge, 1)
        self.assertFalse(r.balanced)

    def test_reject_invalid_coefficients(self):
        for value in (0, True, 0.5, "0", "1/0", "nan"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                coefficient(value)

    def test_reject_invalid_species_and_terms(self):
        for atoms, charge in (({"H": -1}, 0), ({"H": True}, 0), ({"H": 1}, 0.5)):
            with self.subTest(atoms=atoms, charge=charge), self.assertRaises(ValueError):
                Species(atoms, charge)
        for terms in ({}, {"water": 1}, {"unknown": -1, "water": 1}):
            with self.subTest(terms=terms), self.assertRaises(ValueError):
                residual(self.species, terms)

    def test_cli_reports_missing_coverage(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main([]), 0)
        self.assertIn("not assessed", output.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--require-complete"]), 1)


if __name__ == "__main__":
    unittest.main()
