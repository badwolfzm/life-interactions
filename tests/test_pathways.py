import unittest

from life_interactions import find, load_reactions


class PentosePhosphateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reactions = load_reactions()

    def test_oxidative_phase_makes_nadph_not_atp(self):
        r = find(self.reactions, "ppp_oxidative_phase")
        self.assertEqual(r.atp_equiv, 0)
        self.assertIn("NADPH", " ".join(r.waste))

    def test_non_oxidative_phase_is_a_reversible_step(self):
        r = find(self.reactions, "ppp_non_oxidative_phase")
        self.assertEqual(r.kind, "pathway_step")
        self.assertIsNone(r.dG_kj)


class WoodLjungdahlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reactions = load_reactions()

    def test_acetogen_net_is_exergonic_and_low_yield(self):
        r = find(self.reactions, "wood_ljungdahl_net")
        self.assertLess(r.dG_kj, 0)
        self.assertLessEqual(r.atp_equiv, 2)
        self.assertEqual(r.confidence, "low")

    def test_acetogen_efficiency_is_below_glycolysis_yield_per_glucose(self):
        acetogen = find(self.reactions, "wood_ljungdahl_net")
        self.assertLessEqual(acetogen.atp_equiv, 2)


if __name__ == "__main__":
    unittest.main()
