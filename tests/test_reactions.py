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

    def test_tca_cycle_has_all_eight_steps_and_yields_10_atp(self):
        steps = [
            "pyruvate_dehydrogenase", "citrate_synthase", "aconitase",
            "isocitrate_dehydrogenase", "alpha_ketoglutarate_dehydrogenase",
            "succinyl_coa_synthetase", "succinate_dehydrogenase",
            "fumarase", "malate_dehydrogenase",
        ]
        for sid in steps:
            self.assertEqual(find(self.reactions, sid).kind, "pathway_step", sid)
        summary = find(self.reactions, "tca_cycle_per_acetyl_coa")
        self.assertEqual(summary.atp_equiv, 10)
        self.assertIsNone(summary.efficiency)

    def test_tca_pathway_steps_have_no_efficiency(self):
        for r in self.reactions:
            if r.kind == "pathway_step":
                self.assertIsNone(r.efficiency, r.id)

    def test_malate_dehydrogenase_is_uphill(self):
        self.assertGreater(find(self.reactions, "malate_dehydrogenase").dG_kj, 0)

    def test_steps_without_a_sourced_value_have_no_dG(self):
        for rid in ["aconitase", "isocitrate_dehydrogenase", "pyruvate_dehydrogenase"]:
            self.assertIsNone(find(self.reactions, rid).dG_kj, rid)

    def test_glycogen_synthesis_costs_atp_and_breakdown_costs_none(self):
        self.assertLess(find(self.reactions, "glycogen_synthesis").atp_equiv, 0)
        self.assertEqual(find(self.reactions, "glycogenolysis").atp_equiv, 0)

    def test_fatty_acid_synthesis_costs_7_atp(self):
        fas = find(self.reactions, "fatty_acid_synthesis_palmitate")
        self.assertEqual(fas.atp_equiv, -7)
        self.assertIn("NADPH", fas.needs)

    def test_triacylglycerol_assembly_pays_two_per_fatty_acid(self):
        self.assertEqual(find(self.reactions, "triacylglycerol_assembly").atp_equiv, -6)


if __name__ == "__main__":
    unittest.main()
