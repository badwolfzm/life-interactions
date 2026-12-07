import unittest

from life_interactions.balance import MissingParameter, balance, find_route, load_routes


class RouteDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference, cls.routes = load_routes()

    def test_acetogen_route_exists_with_no_invented_yield(self):
        r = find_route(self.routes, "h2_acetogen")
        self.assertIsNone(r["biomass_yield_g_per_g_h2"])
        self.assertIn("Not set", r["source"])

    def test_acetogen_and_knallgas_routes_share_the_same_hydrogen_chain(self):
        a = find_route(self.routes, "h2_acetogen")
        k = find_route(self.routes, "h2_chemolithoautotroph")
        self.assertEqual(a["electrolysis_efficiency"], k["electrolysis_efficiency"])
        self.assertEqual(a["energy_source"], k["energy_source"])

    def test_acetogen_route_cannot_be_computed_yet(self):
        with self.assertRaises(MissingParameter):
            balance(find_route(self.routes, "h2_acetogen"), self.reference, 1.0)


if __name__ == "__main__":
    unittest.main()
