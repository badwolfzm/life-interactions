import unittest

from life_interactions.balance import MissingParameter, balance, find_route, load_routes


class RouteDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference, cls.routes = load_routes()

    def test_acetogen_route_exists_with_no_invented_yield(self):
        r = find_route(self.routes, "h2_acetogen")
        self.assertIsNone(r["biomass_yield_g_per_g_h2"])
        self.assertIn("No measured biomass yield", r["source"])

    def test_acetogen_and_knallgas_routes_share_the_same_hydrogen_chain(self):
        a = find_route(self.routes, "h2_acetogen")
        k = find_route(self.routes, "h2_chemolithoautotroph")
        self.assertEqual(a["electrolysis_efficiency"], k["electrolysis_efficiency"])
        self.assertEqual(a["energy_source"], k["energy_source"])

    def test_acetogen_route_cannot_be_computed_yet(self):
        with self.assertRaises(MissingParameter):
            balance(find_route(self.routes, "h2_acetogen"), self.reference, 1.0)


class SourcedRangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference, cls.routes = load_routes()

    def test_knallgas_route_has_a_sourced_range_not_a_point_value(self):
        r = find_route(self.routes, "h2_chemolithoautotroph")
        self.assertIsNone(r["biomass_yield_g_per_g_h2"])
        self.assertEqual(r["biomass_yield_range_g_per_g_h2"], [2.3, 3.6])

    def test_range_balance_is_ordered(self):
        from life_interactions.balance import balance_range
        r = find_route(self.routes, "h2_chemolithoautotroph")
        lo, hi = balance_range(r, self.reference, 1.0)
        self.assertLess(lo.energy_efficiency, hi.energy_efficiency)
        self.assertGreater(lo.electricity_kwh, hi.electricity_kwh)

    def test_range_arithmetic_matches_hand_calculation(self):
        from life_interactions.balance import balance_range, H2_LHV_KJ_PER_KG
        r = find_route(self.routes, "h2_chemolithoautotroph")
        lo, _ = balance_range(r, self.reference, 1.0)
        expected_kj = (1 / 2.3) * H2_LHV_KJ_PER_KG / 0.65
        self.assertAlmostEqual(lo.energy_input_kj, expected_kj, places=3)

    def test_crop_route_uses_a_sourced_solar_range(self):
        r = find_route(self.routes, "crop_photosynthesis")
        self.assertIsNone(r["solar_to_biomass_efficiency"])
        self.assertEqual(r["solar_to_biomass_range"], [0.01, 0.024])

    def test_microalgae_route_uses_a_sourced_point_value(self):
        r = find_route(self.routes, "microalgae_photobioreactor")
        self.assertEqual(r["solar_to_biomass_efficiency"], 0.04)

    def test_acetogen_has_no_range_because_no_measured_value_was_found(self):
        r = find_route(self.routes, "h2_acetogen")
        self.assertIsNone(r["biomass_yield_range_g_per_g_h2"])


class PvRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference, cls.routes = load_routes()

    def test_pv_route_uses_sourced_panel_efficiency(self):
        r = find_route(self.routes, "pv_h2_chemolithoautotroph")
        self.assertEqual(r["pv_efficiency"], 0.244)
        self.assertEqual(r["energy_source"], "solar_pv")

    def test_pv_sunlight_input_is_electricity_divided_by_panel_efficiency(self):
        from life_interactions.balance import balance_range
        r = find_route(self.routes, "pv_h2_chemolithoautotroph")
        lo, hi = balance_range(r, self.reference, 1.0)
        self.assertAlmostEqual(lo.solar_kj, lo.electricity_kwh * 3600 / 0.244, places=3)
        self.assertAlmostEqual(lo.energy_efficiency, lo.biomass_energy_kj / lo.solar_kj, places=9)

    def test_pv_efficiency_is_about_7_to_11_percent_of_sunlight(self):
        from life_interactions.balance import balance_range
        r = find_route(self.routes, "pv_h2_chemolithoautotroph")
        lo, hi = balance_range(r, self.reference, 1.0)
        self.assertAlmostEqual(lo.energy_efficiency, 0.070, places=2)
        self.assertAlmostEqual(hi.energy_efficiency, 0.109, places=2)

    def test_pv_route_has_its_own_caveats(self):
        from life_interactions.balance import balance_range
        r = find_route(self.routes, "pv_h2_chemolithoautotroph")
        lo, _ = balance_range(r, self.reference, 1.0)
        self.assertTrue(any("standard test conditions" in w for w in lo.warnings))


class InputDataTests(unittest.TestCase):
    @staticmethod
    def _inputs():
        import json
        from pathlib import Path
        return json.loads((Path(__file__).resolve().parents[1] / "data" / "inputs.json").read_text(encoding="utf-8"))

    def test_inputs_file_has_gaps_marked(self):
        gaps = [i["element"] for i in self._inputs()["per_kg_dry_biomass"]["items"] if i["g_per_kg"] is None]
        self.assertEqual(sorted(gaps), ["iron", "potassium"])

    def test_per_kg_values_match_percent_dry(self):
        for it in self._inputs()["per_kg_dry_biomass"]["items"]:
            if it["g_per_kg"] is not None:
                self.assertAlmostEqual(it["g_per_kg"], it["percent_dry"] * 10, places=6, msg=it["element"])


if __name__ == "__main__":
    unittest.main()
