# life-interactions

A table of core biochemical reactions, recording for each one its energy change, ATP
equivalents, efficiency where meaningful, needs, and waste, plus a balance module for
biomass routes.

**Status: partly sourced.** Each reaction and route value carries a `confidence` field:

- `cited`: a source was located and the value matches it. The source is named in the entry.
- `low`: a source exists but is secondary, or the value is derived or contested.
- `unverified`: no source was found. These values were written from memory and are not
  checked. Values for which no source could be found were removed, and the known limits
  section lists them.

Route parameters that need a measured value are left null, so those routes refuse to compute.
Do not use the table for decisions until the `unverified` entries are checked.

## Scope

The reaction table has 35 entries:

- **Energy capture:** glycolysis, lactic and alcoholic fermentation, aerobic respiration of
  glucose, palmitate oxidation, methanogenesis, photosynthesis.
- **Electron transport:** NADH and FADH2 oxidation to water, with the ATP yields from the
  standard P/O model.
- **Hydrogen and CO2 fixation:** Knallgas hydrogen oxidation, the Calvin cycle (per 3 CO2),
  water electrolysis (an input process, not biological), and net acetogenesis by the
  Wood-Ljungdahl pathway (4 H2 + 2 CO2 to acetate; individual steps not listed).
- **TCA cycle:** the 8 steps, plus a summary of 10 ATP per acetyl-CoA.
- **Pentose phosphate pathway:** the oxidative phase (NADPH production) and the non-oxidative
  phase. No free-energy values are given for these.
- **Storage:** glycogen synthesis and breakdown, triacylglycerol breakdown and assembly, and
  palmitate synthesis.
- **Biosynthesis and nitrogen:** protein and DNA synthesis, the urea cycle, nitrogen fixation.
- **Energy currency:** ATP hydrolysis.

Not yet covered: gluconeogenesis, amino acid and nucleotide synthesis, nitrification and
other chemolithotrophy, sulfur and iron metabolism, signalling, and ecological interactions
between organisms.

Entry kinds: `pathway_step` is one enzymatic step, with its own dG0' and no efficiency.
`pathway_summary` is a net result for a whole pathway. `input_process` is a non-biological
step that supplies energy.

## Mass and energy balance (`routes.json`, `balance.py`)

Computes the energy, CO2, nitrogen and hydrogen needed to make 1 kg of dry biomass for a
route. A route is only computed when every parameter it needs is set. Routes that are not
set report which parameter is missing.

```bash
PYTHONPATH=src python -m life_interactions routes
PYTHONPATH=src python -m life_interactions balance h2_chemolithoautotroph --kg 1
```

Current state of the routes:

- **h2_chemolithoautotroph:** electrolyser efficiency 65% (DOE PEM status, cited). The biomass
  yield is a sourced range, 2.3 to 3.6 g biomass per g H2, and not a single value. The low end
  is a stoichiometric estimate, and the high end is a patent experiment with *C. necator*.
  Neither is a measured value under defined conditions. The output is a range: about 14 to
  22 kWh of electricity per kg of biomass, and 29-45% energy efficiency.
- **h2_acetogen:** electrolyser efficiency 65%, but no biomass yield was found for the organism
  (C. ljungdahlii). It cannot be computed.
- **crop_photosynthesis:** sourced solar-to-biomass range of 1.0% to 2.4% (C3 field values; low
  confidence, source snippets only). Output is a range, about 270 to 640 kWh of solar energy per
  kg of biomass.
- **microalgae_photobioreactor:** 4% solar-to-biomass for outdoor photobioreactors (low
  confidence, one source). The theoretical limit reported is 8-13%.

The high end of the hydrogen range implies that about 69% of the H2 combustion energy ends up
in biomass. That is hard to reconcile with an ATP yield of about 2 per H2, so treat the upper
bound with suspicion. The earlier placeholder I used (0.40 g/g) had no source and has been
withdrawn.

The carbon balance (CO2 from the carbon fraction of the biomass formula) and the electrolysis
stoichiometry (water and O2 from molar masses) are computed from formulas, not from recalled
values. The result is a carbon balance, not a full mass balance. Respired CO2, water in the
biomass, the oxygen the bacteria consume, and nitrogen-source energy are not modelled, and each
caveat is printed with the result.

## Safety requirements

`docs/SAFETY_REQUIREMENTS.md` lists the checks each candidate organism and process would need
to pass, grouped by identity, toxicology, pathogens, nutrition, process safety, and
environment. Every check is currently "not assessed". This repository does not establish that
any organism is safe to eat.

## Definitions

- **dG0'**: standard free energy change at pH 7, kJ/mol. Negative means the reaction releases
  energy.
- **ATP equivalent**: one ATP hydrolysis counts as one. High-energy bonds such as those in GTP,
  PPi or dNTPs are counted as ATP equivalents.
- **Efficiency** (catabolic reactions only): ATP captured / |dG0'|, where captured energy is
  ATP equivalents times 30.5 kJ/mol. The 30.5 kJ/mol value is the standard-state figure for ATP
  hydrolysis, recalled from memory and not yet verified. Real cells run at different
  concentrations, so real values differ.
- Efficiency is `n/a` for anabolic, photosynthetic, pathway and cofactor entries. Their question
  is the ATP cost, not the fraction of energy captured.

## Known limits

- Most values are `unverified`. Several are from memory, and there is no evidence for them yet.
  The net ATP yields for glycolysis and most pathway entries are unverified, and so are the
  ATP costs of protein and DNA synthesis.
- Several values were removed because I could not find a source. That includes the glycolysis
  free energy (the -96 kJ/mol I found is a cellular value, not standard), the FADH2 free energy,
  aconitase, isocitrate dehydrogenase, pyruvate dehydrogenase, and the other TCA steps. Their
  entries have `dG_kj: null`.
- Some values disagree between sources. Glycogen synthesis costs 1 or 2 ATP equivalents
  depending on where you start counting, and the palmitate ATP yield is 106 or 129 depending on
  the P/O convention. The table uses one figure and marks it.
- Two earlier values were wrong and have been corrected from search results: citrate
  synthase (-32.2 kJ/mol, not -31.4) and the Knallgas ATP yield (2 per H2, not 1).
- ATP yields for respiration and the electron transport chain are model values from the P/O
  ratio. Proton leak and transport costs reduce the real yield in cells.
- Glycolysis efficiency is the ATP made in that step divided by the energy released by the whole
  glucose-to-pyruvate step. The full cost-benefit depends on what happens next.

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
data/routes.json             biomass routes and their parameters (null until sourced)
src/life_interactions/       loader, efficiency, balance, validation, CLI
tests/                       checks on the table, the balance arithmetic, and missing-data handling
docs/SAFETY_REQUIREMENTS.md  safety checklist, all not assessed
```
