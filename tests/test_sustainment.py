import json
import unittest

from life_interactions.sustainment import DATA, compare


class SustainmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = json.loads(DATA.read_text())["routes"]

    def test_food_energy_conversion(self):
        self.assertAlmostEqual(compare(self.routes[0])["food_energy_kwh_day"], 2.3244444444)

    def test_pv_chain(self):
        b = compare(self.routes[2])
        self.assertAlmostEqual(b["gross_solar_efficiency"], .036)
        self.assertAlmostEqual(b["scenario_electricity_kwh_day"], 2.3244444444 / .09)

    def test_area_scaling(self):
        b = compare(self.routes[0])
        self.assertAlmostEqual(b["scenario_area_m2"], 2*b["gross_equivalent_area_m2"])
        self.assertAlmostEqual(compare(self.routes[0], daily_kcal=4000)["scenario_area_m2"],
                               2*b["scenario_area_m2"])

    def test_evidence_boundary(self):
        for r in self.routes:
            self.assertFalse(compare(r)["nutrition_complete"])
        self.assertIsNone(compare(self.routes[1])["scenario_electricity_kwh_day"])

    def test_invalid_assumptions(self):
        for kwargs in ({"daily_kcal": 0}, {"solar_kwh_m2_day": -1},
                       {"pv_efficiency": 1.2}, {"usable_energy_fraction": float("nan")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                compare(self.routes[0], **kwargs)

    def test_ambiguous_boundary_rejected(self):
        with self.assertRaises(ValueError):
            compare(dict(self.routes[0], electricity_to_biomass=.18))


if __name__ == "__main__":
    unittest.main()
