# life-interactions

A data-backed table of core biochemical reactions in living cells, recording for each one:

- its energy change (standard free energy, dG0')
- the ATP equivalents it produces or consumes
- its efficiency, where that is meaningful
- what it needs (inputs and cofactors)
- what it produces as waste

## Scope

"Every known interaction" is not achievable in one table. The current version covers 27 entries:

- **Energy capture:** glycolysis, lactic and alcoholic fermentation, aerobic respiration of
  glucose, palmitate oxidation, methanogenesis, photosynthesis.
- **TCA cycle:** all 8 steps from pyruvate dehydrogenase to malate dehydrogenase, plus a summary
  of 10 ATP per acetyl-CoA.
- **Storage:** glycogen synthesis and breakdown, triacylglycerol breakdown and assembly, and
  palmitate synthesis.
- **Biosynthesis and nitrogen:** protein and DNA synthesis, the urea cycle, nitrogen fixation.
- **Energy currency:** ATP hydrolysis.

It is designed to grow: add an entry to `data/reactions.json` and run
`python -m life_interactions check`.

Not yet covered: the electron transport chain as separate complexes, the pentose phosphate
pathway, gluconeogenesis, amino acid and nucleotide synthesis pathways, nitrification and other
chemolithotrophy, sulfur and iron metabolism, signalling, and ecological interactions between
organisms.

Pathway kinds: `pathway_step` is one enzymatic step, with its own dG0' and no efficiency.
`pathway_summary` is a net result for a whole pathway.

## Definitions

- **dG0'**: standard free energy change at pH 7, kJ/mol. Negative means the reaction releases
  energy.
- **ATP equivalent**: one ATP hydrolysis (dG0' = -30.5 kJ/mol) counts as one. High-energy bonds
  such as those in GTP, PPi or dNTPs are counted as ATP equivalents.
- **Efficiency** (catabolic reactions only): ATP captured / |dG0'|, where captured energy is
  ATP equivalents x 30.5 kJ/mol. This is a standard-state figure. Real cells run at different
  concentrations, so real values differ.
- Efficiency is `n/a` for anabolic, photosynthetic and cofactor reactions. Their question is the
  cost in ATP, not the fraction of energy captured.

## Known limits

- Numbers are standard-state values from textbooks and reviews. The `confidence` and `source`
  fields say where each figure comes from and how firm it is.
- ATP yields for respiration are model estimates (30-32 per glucose). Proton leak and transport
  costs reduce the real yield.
- Glycolysis efficiency (about 72%) is the energy captured by the 2 ATP made, divided by the
  energy released by the whole glucose-to-pyruvate step. The full cost-benefit of
  glycolysis depends on what happens next.
- Photosynthesis is not given an efficiency. Its limit is set by light capture, about 4.6% of
  total solar energy in theory and 1-2% in crops.

## Usage

```bash
PYTHONPATH=src python -m life_interactions list
PYTHONPATH=src python -m life_interactions show urea_cycle
PYTHONPATH=src python -m life_interactions check
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Layout

```
data/reactions.json          the reaction table (edit this to add or correct entries)
src/life_interactions/       loader, efficiency calculation, validation, CLI
tests/test_reactions.py      checks on the table and on the efficiency logic
```
