import unittest

from life_interactions import find, load_reactions
from life_interactions.balance import (
    H2_LHV_KJ_PER_KG,
    M,
    MissingParameter,
    O2_G_PER_G_H2,
    WATER_G_PER_G_H2,
    balance,
    formula_mass,
    load_routes,
)

# Test fixtures. These are arbitrary numbers chosen to check the arithmetic.
# They are NOT values for any real organism and must not be read as data.
TEST_REFERENCE = {
    "formula": {"C": 1, "H": 1.8, "O": 0.5, "N": 0.2},
    "energy_kj_per_g": 20,
}
TEST_ELECTRIC_ROUTE = {
    "id": "test_electric",
    "name": "test fixture",
    "energy_source": "electricity",
    "electrolysis_efficiency": 0.5,
    "biomass_yield_g_per_g_h2": 0.25,
    "confidence": "unverified",
}
TEST_SOLAR_ROUTE = {
    "id": "test_solar",
    "name": "test fixture",
    "energy_source": "solar",
    "solar_to_biomass_efficiency": 0.02,
    "confidence": "unverified",
}


class ArithmeticTests(unittest.TestCase):
    def test_electricity_arithmetic_with_fixture(self):
        # 1 kg biomass / 0.25 g per g H2 = 4 kg H2.
        # H2 chemical energy = 4 * 120,000 kJ = 480,000 kJ. Electricity = 480,000 / 0.5 = 960,000 kJ.
        b = balance(TEST_ELECTRIC_ROUTE, TEST_REFERENCE, 1.0)
        self.assertAlmostEqual(b.h2_kg, 4.0, places=9)
        expected_kj = 4 * H2_LHV_KJ_PER_KG / 0.5
        self.assertAlmostEqual(b.energy_input_kj, expected_kj, places=3)
        self.assertAlmostEqual(b.electricity_kwh, expected_kj / 3600, places=6)
        self.assertAlmostEqual(b.energy_efficiency, 20_000 / expected_kj, places=9)

    def test_solar_arithmetic_with_fixture(self):
        b = balance(TEST_SOLAR_ROUTE, TEST_REFERENCE, 1.0)
        self.assertAlmostEqual(b.energy_efficiency, 0.02, places=12)
        self.assertAlmostEqual(b.energy_input_kj, 20_000 / 0.02, places=3)

    def test_scaling_is_linear(self):
        one = balance(TEST_ELECTRIC_ROUTE, TEST_REFERENCE, 1.0)
        ten = balance(TEST_ELECTRIC_ROUTE, TEST_REFERENCE, 10.0)
        self.assertAlmostEqual(ten.electricity_kwh, 10 * one.electricity_kwh, places=6)
        self.assertAlmostEqual(ten.co2_kg, 10 * one.co2_kg, places=6)

    def test_carbon_balance_uses_formula_mass(self):
        b = balance(TEST_ELECTRIC_ROUTE, TEST_REFERENCE, 1.0)
        carbon_fraction = M["C"] / formula_mass(TEST_REFERENCE["formula"])
        self.assertAlmostEqual(b.co2_kg, carbon_fraction * 44 / 12, places=9)

    def test_electrolysis_stoichiometry_is_derived_from_molar_masses(self):
        h2_mass = 2 * 2 * M["H"]
        water_mass = 2 * (2 * M["H"] + M["O"])
        self.assertAlmostEqual(WATER_G_PER_G_H2, water_mass / h2_mass, places=9)
        self.assertAlmostEqual(O2_G_PER_G_H2, (2 * M["O"]) / h2_mass, places=9)
        b = balance(TEST_ELECTRIC_ROUTE, TEST_REFERENCE, 1.0)
        self.assertAlmostEqual(b.water_kg, WATER_G_PER_G_H2 * b.h2_kg, places=9)

    def test_h2_heating_value_is_the_one_used(self):
        self.assertEqual(H2_LHV_KJ_PER_KG, 120_100)


class MissingParameterTests(unittest.TestCase):
    def test_electricity_route_with_null_yield_refuses_to_compute(self):
        route = dict(TEST_ELECTRIC_ROUTE, biomass_yield_g_per_g_h2=None)
        with self.assertRaises(MissingParameter) as ctx:
            balance(route, TEST_REFERENCE, 1.0)
        self.assertIn("biomass_yield_g_per_g_h2", str(ctx.exception))

    def test_solar_route_with_null_efficiency_refuses_to_compute(self):
        route = dict(TEST_SOLAR_ROUTE, solar_to_biomass_efficiency=None)
        with self.assertRaises(MissingParameter):
            balance(route, TEST_REFERENCE, 1.0)

    def test_missing_biomass_energy_refuses_to_compute(self):
        reference = dict(TEST_REFERENCE, energy_kj_per_g=None)
        with self.assertRaises(MissingParameter):
            balance(TEST_SOLAR_ROUTE, reference, 1.0)

    def test_data_file_has_no_point_value_without_a_source(self):
        reference, routes = load_routes()
        for r in routes:
            if r["energy_source"] == "electricity":
                self.assertIsNone(r["biomass_yield_g_per_g_h2"], r["id"])
            elif r.get("solar_to_biomass_efficiency") is not None:
                self.assertIn(r["confidence"], {"low", "cited", "medium", "high"}, r["id"])
                self.assertTrue(r["source"], r["id"])

    def test_routes_without_any_value_refuse_to_compute(self):
        reference, routes = load_routes()
        for r in routes:
            point = r.get("biomass_yield_g_per_g_h2") if r["energy_source"] == "electricity" else r.get("solar_to_biomass_efficiency")
            rng = r.get("biomass_yield_range_g_per_g_h2") if r["energy_source"] == "electricity" else r.get("solar_to_biomass_range")
            if point is None and not rng:
                with self.assertRaises(MissingParameter, msg=r["id"]):
                    balance(r, reference, 1.0)


class ReactionDataTests(unittest.TestCase):
    def test_every_reaction_has_a_declared_confidence(self):
        for r in load_reactions():
            self.assertIn(r.confidence, {"unverified", "low", "cited", "medium", "high"}, r.id)

    def test_cited_values_have_a_source_mentioning_where(self):
        for r in load_reactions():
            if r.confidence == "cited":
                self.assertTrue(r.source, r.id)


if __name__ == "__main__":
    unittest.main()
