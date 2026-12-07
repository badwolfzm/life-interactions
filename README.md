# life-interactions

A data-backed table of core biochemical reactions in living cells, recording for each one:

- its energy change (standard free energy, dG0')
- the ATP equivalents it produces or consumes
- its efficiency, where that is meaningful
- what it needs (inputs and cofactors)
- what it produces as waste

## Scope

"Every known interaction" is not achievable in one table. The current version covers 35 entries:

- **Energy capture:** glycolysis, lactic and alcoholic fermentation, aerobic respiration of
  glucose, palmitate oxidation, methanogenesis, photosynthesis.
- **TCA cycle:** all 8 steps from pyruvate dehydrogenase to malate dehydrogenase, plus a summary
  of 10 ATP per acetyl-CoA.
- **Storage:** glycogen synthesis and breakdown, triacylglycerol breakdown and assembly, and
  palmitate synthesis.
- **Biosynthesis and nitrogen:** protein and DNA synthesis, the urea cycle, nitrogen fixation.
- **Energy currency:** ATP hydrolysis.

It is designed to grow: add an entry to `data/reactions.json` and run
`PYTHONPATH=src python -m life_interactions check`.
The check validates reaction and route model inputs, finite physical quantities and
energy bounds. It does not prove chemical balance, biological feasibility or food safety.

Not yet covered: the electron transport chain as separate complexes, gluconeogenesis, amino acid and nucleotide synthesis pathways, nitrification and other
chemolithotrophy, sulfur and iron metabolism, signalling, and ecological interactions between
organisms.

Pathway kinds: `pathway_step` is one enzymatic step, with its own dG0' and no efficiency.
`pathway_summary` is a net result for a whole pathway. `input_process` is a non-biological
step that supplies energy, such as electrolysis.

Added in the latest version: the electron transport chain (NADH and FADH2), Knallgas
hydrogen oxidation, water electrolysis, and the Calvin cycle (per 3 CO2). Latest additions:
the pentose phosphate pathway (oxidative and non-oxidative phases) and net acetogenesis by the
Wood-Ljungdahl pathway (4 H2 + 2 CO2 to acetate).

The Wood-Ljungdahl entry is a net summary. Its individual enzymatic steps are not listed.
The pentose phosphate entries are not given free-energy values, because I did not source
reliable ones.

## Mass and energy balance (`routes.json`, `balance.py`)

Estimates the energy input, CO2, nitrogen and hydrogen needed to make 1 kg of dry biomass
by a given route:

```bash
PYTHONPATH=src python -m life_interactions routes
PYTHONPATH=src python -m life_interactions balance h2_chemolithoautotroph --kg 1
```

Routes:

- **h2_chemolithoautotroph:** electricity, electrolysis to H2, bacteria fix CO2. The result
  depends on the biomass yield (0.4 g/g), which is a placeholder and must be measured.
- **crop_photosynthesis:** sunlight, 1.5% field efficiency.
- **microalgae_photobioreactor:** sunlight, 3% illustrative value.

The balance is a carbon balance, not a full mass balance. Respired CO2, water in the
biomass and the oxygen the bacteria consume are not modelled, and each caveat is printed
with the result. Treat any figure as an estimate under stated assumptions, not a measured
yield.

## Safety requirements

`docs/SAFETY_REQUIREMENTS.md` lists the checks each candidate organism and process would
need to pass, grouped by identity, toxicology, pathogens, nutrition, process safety, and
environment. Every check is currently "not assessed". This repository does not establish
that any organism is safe to eat.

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
