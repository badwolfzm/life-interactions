import unittest

from life_interactions import ATP_KJ_STANDARD, find, load_reactions, validate


class ReactionTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reactions = load_reactions()

    def test_table_is_consistent(self):
        self.assertEqual(validate(self.reactions), [])

    def test_glucose_respiration_is_about_a_third_efficient(self):
        r = find(self.reactions, "aerobic_respiration_glucose")
        # 30 ATP * 30.5 kJ / 2870 kJ is about 32%. Accept the range from the 30-32 ATP model.
        self.assertGreater(r.efficiency, 0.30)
        self.assertLess(r.efficiency, 0.34)

    def test_fermentation_captures_far_less_energy_than_respiration(self):
        ferm = find(self.reactions, "lactic_fermentation")
        resp = find(self.reactions, "aerobic_respiration_glucose")
        self.assertEqual(ferm.atp_equiv, 2)
        self.assertLess(ferm.energy_kj, resp.energy_kj / 10)

    def test_fat_releases_more_energy_per_mole_than_glucose(self):
        fat = find(self.reactions, "palmitate_beta_oxidation")
        glc = find(self.reactions, "aerobic_respiration_glucose")
        self.assertLess(fat.dG_kj, glc.dG_kj)
        self.assertGreater(fat.atp_equiv, glc.atp_equiv)

    def test_nitrogen_fixation_is_the_most_expensive_anabolic_step_per_unit(self):
        anabolic = [r for r in self.reactions if r.kind == "anabolic"]
        most = min(anabolic, key=lambda r: r.atp_equiv)
        self.assertEqual(most.id, "nitrogen_fixation")

    def test_efficiency_is_none_for_non_catabolic_reactions(self):
        self.assertIsNone(find(self.reactions, "photosynthesis_glucose").efficiency)
        self.assertIsNone(find(self.reactions, "protein_synthesis_per_aa").efficiency)

    def test_atp_hydrolysis_is_the_unit(self):
        atp = find(self.reactions, "atp_hydrolysis")
        self.assertAlmostEqual(atp.dG_kj, -ATP_KJ_STANDARD)

    def test_every_reaction_names_its_waste_and_needs(self):
        for r in self.reactions:
            self.assertTrue(r.needs, r.id)
            self.assertTrue(r.waste, r.id)


if __name__ == "__main__":
    unittest.main()
