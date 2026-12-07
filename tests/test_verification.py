"""Regression tests for invalid inputs and model boundaries."""
import unittest
from dataclasses import replace

from life_interactions import load_reactions, validate
from life_interactions.balance import balance, find_route, load_routes, validate_routes


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.reference, self.routes = load_routes()
        self.h2 = find_route(self.routes, "h2_chemolithoautotroph")
        self.solar = find_route(self.routes, "crop_photosynthesis")

    def test_current_routes_pass(self):
        self.assertEqual(validate_routes(self.reference, self.routes), [])

    def test_invalid_biomass_quantities(self):
        for value in (0, -1, float("nan"), float("inf"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                balance(self.h2, self.reference, value)

    def test_invalid_efficiencies(self):
        for route, field in ((self.h2, "electrolysis_efficiency"),
                             (self.solar, "solar_to_biomass_efficiency")):
            for value in (0, -1, 1.01, float("nan"), float("inf")):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    balance(dict(route, **{field: value}), self.reference)

    def test_invalid_hydrogen_yield(self):
        for value in (0, -1, float("nan"), float("inf"), 7):
            with self.subTest(value=value), self.assertRaises(ValueError):
                balance(dict(self.h2, biomass_yield_g_per_g_h2=value), self.reference)

    def test_invalid_reference(self):
        for formula in ({}, {"C": 1, "N": -1}, {"C": 1}, {"C": 1, "N": 1, "X": 1}):
            with self.subTest(formula=formula), self.assertRaises(ValueError):
                balance(self.h2, dict(self.reference, formula=formula))
        with self.assertRaises(ValueError):
            balance(self.h2, dict(self.reference, energy_kj_per_g=0))

    def test_duplicate_route_ids(self):
        self.assertTrue(any("duplicate" in p for p in validate_routes(
            self.reference, [self.h2, self.h2])))

    def test_non_finite_reactions_and_impossible_capture(self):
        reaction = next(r for r in load_reactions() if r.id == "glycolysis")
        for changed in (replace(reaction, dG_kj=float("nan")),
                        replace(reaction, atp_equiv=float("inf")),
                        replace(reaction, atp_equiv=100),
                        replace(reaction, atp_equiv=-1)):
            with self.subTest(changed=changed):
                self.assertTrue(validate([changed]))


if __name__ == "__main__":
    unittest.main()
