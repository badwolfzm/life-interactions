import unittest

from life_interactions.balance import balance, find_route, load_routes


class RouteComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference, cls.routes = load_routes()

    def test_acetogen_route_exists_and_is_flagged_low_confidence(self):
        r = find_route(self.routes, "h2_acetogen")
        self.assertEqual(r["confidence"], "low")
        self.assertIn("placeholder", r["source"])

    def test_acetogen_uses_same_electrolysis_as_knallgas_route(self):
        a = find_route(self.routes, "h2_acetogen")
        k = find_route(self.routes, "h2_chemolithoautotroph")
        self.assertEqual(a["electrolysis_efficiency"], k["electrolysis_efficiency"])

    def test_lower_yield_means_proportionally_more_electricity(self):
        a = balance(find_route(self.routes, "h2_acetogen"), self.reference, 1.0)
        k = balance(find_route(self.routes, "h2_chemolithoautotroph"), self.reference, 1.0)
        self.assertAlmostEqual(a.electricity_kwh / k.electricity_kwh, 2.0, places=6)


if __name__ == "__main__":
    unittest.main()
