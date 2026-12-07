import unittest

from life_interactions import find, load_reactions
from life_interactions.balance import balance, find_route, formula_mass, load_routes


class BalanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference, cls.routes = load_routes()

    def test_electricity_route_efficiency_matches_hand_calculation(self):
        # 1 kg biomass / 0.40 g per g H2 = 2.5 kg H2 = 300,000 kJ LHV.
        # Electricity = 300,000 / 0.70 = 428,571 kJ = 119 kWh.
        # Biomass energy = 1,000 g * 20 kJ/g = 20,000 kJ. Efficiency = 20,000 / 428,571.
        route = find_route(self.routes, "h2_chemolithoautotroph")
        b = balance(route, self.reference, 1.0)
        self.assertAlmostEqual(b.h2_kg, 2.5, places=6)
        self.assertAlmostEqual(b.electricity_kwh, 119.05, places=1)
        self.assertAlmostEqual(b.energy_efficiency, 20_000 / 428_571.4, places=4)

    def test_carbon_balance_gives_co2_from_carbon_fraction(self):
        route = find_route(self.routes, "h2_chemolithoautotroph")
        b = balance(route, self.reference, 1.0)
        carbon_fraction = 12.011 / formula_mass(self.reference["formula"])
        self.assertAlmostEqual(b.co2_kg, carbon_fraction * 44 / 12, places=6)

    def test_electrolysis_stoichiometry(self):
        route = find_route(self.routes, "h2_chemolithoautotroph")
        b = balance(route, self.reference, 1.0)
        self.assertAlmostEqual(b.water_kg, 9 * b.h2_kg, places=6)
        self.assertAlmostEqual(b.o2_produced_kg, 8 * b.h2_kg, places=6)

    def test_solar_route_reports_its_input_efficiency(self):
        route = find_route(self.routes, "crop_photosynthesis")
        b = balance(route, self.reference, 1.0)
        self.assertAlmostEqual(b.energy_efficiency, 0.015, places=9)
        self.assertIsNone(b.electricity_kwh)

    def test_scaling_is_linear(self):
        route = find_route(self.routes, "h2_chemolithoautotroph")
        one = balance(route, self.reference, 1.0)
        ten = balance(route, self.reference, 10.0)
        self.assertAlmostEqual(ten.electricity_kwh, 10 * one.electricity_kwh, places=6)
        self.assertAlmostEqual(ten.co2_kg, 10 * one.co2_kg, places=6)

    def test_no_route_can_exceed_100_percent(self):
        for route in self.routes:
            b = balance(route, self.reference, 1.0)
            self.assertLessEqual(b.energy_efficiency, 1.0, route["id"])

    def test_routes_are_flagged_with_confidence(self):
        for route in self.routes:
            self.assertIn(route.get("confidence"), {"low", "medium", "high"}, route["id"])


class NewReactionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reactions = load_reactions()

    def test_nadh_chain_efficiency_is_about_35_percent(self):
        r = find(self.reactions, "electron_transport_nadh")
        self.assertAlmostEqual(r.efficiency, 2.5 * 30.5 / 220, places=6)

    def test_fadh2_yields_less_than_nadh_per_mole(self):
        nadh = find(self.reactions, "electron_transport_nadh")
        fadh2 = find(self.reactions, "electron_transport_fadh2")
        self.assertLess(fadh2.atp_equiv, nadh.atp_equiv)

    def test_electrolysis_is_an_input_process_not_a_catabolic_reaction(self):
        r = find(self.reactions, "electrolysis_water")
        self.assertEqual(r.kind, "input_process")
        self.assertIsNone(r.efficiency)

    def test_calvin_cycle_costs_9_atp_per_3_co2(self):
        self.assertEqual(find(self.reactions, "calvin_cycle_per_3_co2").atp_equiv, -9)


if __name__ == "__main__":
    unittest.main()
