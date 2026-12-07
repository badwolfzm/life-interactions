# Stoichiometric verification

Run from the repository root:

```sh
PYTHONPATH=src python -m life_interactions.stoichiometry
PYTHONPATH=src python -m unittest discover -s tests -v
```

The independent command avoids modifying the main CLI while other contributions are open.
Use `--require-complete` to fail if any catalog reaction lacks an explicit representation.

Each species has an elemental composition and an integer charge. Negative coefficients
represent reactants; positive coefficients represent products. Integer coefficients and
rational strings are evaluated with Python's exact Fraction type.

For each explicit reaction, the kernel calculates the product-minus-reactant residual
for every element and for electrical charge. Only zero residuals pass. Eight initial
representations are included; all other catalog entries are reported as not assessed.
Some representations add an explicit proton to a simplified catalog equation. The
catalog's original equation and energy values are unchanged.

This is a bookkeeping check on the explicit representation, not independent verification
of the molecular compositions or the catalog's prose. It does not demonstrate that a
reaction occurs, is thermodynamically favorable, is kinetically feasible, conserves
energy, or is safe. Light and electricity are not molecular species. Ionic species are
explicit, and the dataset does not model pH-dependent distributions or metal binding.

For expansion: use curated species identifiers and references, specify protonation states,
and keep pathway summaries with omitted species unassessed until a complete explicit
equation is available. Do not silently infer species from free-text equations.
