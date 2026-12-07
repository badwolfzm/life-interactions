"""Exact atom and charge bookkeeping for explicitly specified chemical species.

No inference from display equations, no thermodynamic or biological claims.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "stoichiometry.json"


@dataclass(frozen=True)
class Species:
    atoms: dict[str, int]
    charge: int

    def __post_init__(self):
        if type(self.charge) is not int:
            raise ValueError("charge must be an integer")
        if not isinstance(self.atoms, dict):
            raise ValueError("atoms must be a mapping")
        for element, count in self.atoms.items():
            if not isinstance(element, str) or not re.fullmatch(r"[A-Z][a-z]?", element):
                raise ValueError(f"invalid element label: {element!r}")
            if type(count) is not int or count <= 0:
                raise ValueError(f"invalid atom count for {element}")
        if not self.atoms and self.charge != -1:
            raise ValueError("only an electron may have no atoms")


def coefficient(value: int | str) -> Fraction:
    """Use explicit exact numbers, never binary floats or booleans."""
    if type(value) not in (int, str):
        raise ValueError("coefficient must be an integer or rational string")
    try:
        result = Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"invalid coefficient: {value!r}") from exc
    if not result:
        raise ValueError("zero coefficient")
    return result


@dataclass(frozen=True)
class Residual:
    atoms: dict[str, Fraction]
    charge: Fraction

    @property
    def balanced(self) -> bool:
        return not self.atoms and self.charge == 0


def residual(species: dict[str, Species], terms: dict[str, int | str]) -> Residual:
    """Return products minus reactants for each element and for charge."""
    if not isinstance(terms, dict) or not terms:
        raise ValueError("reaction terms must be a nonempty mapping")
    coeffs = {name: coefficient(value) for name, value in terms.items()}
    if not any(v < 0 for v in coeffs.values()) or not any(v > 0 for v in coeffs.values()):
        raise ValueError("reaction must have both reactants and products")
    atoms: dict[str, Fraction] = {}
    charge = Fraction(0)
    for name, n in coeffs.items():
        if name not in species:
            raise ValueError(f"unknown species: {name}")
        item = species[name]
        charge += n * item.charge
        for element, count in item.atoms.items():
            atoms[element] = atoms.get(element, Fraction(0)) + n * count
    return Residual({k: v for k, v in sorted(atoms.items()) if v}, charge)


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def load_stoichiometry(path: Path = DEFAULT_PATH) -> tuple[dict[str, Species], list[dict]]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    species = {key: Species(value["atoms"], value["charge"])
               for key, value in raw["species"].items()}
    entries = raw["equations"]
    seen = set()
    for entry in entries:
        reaction_id = entry["reaction_id"]
        if not isinstance(reaction_id, str) or not reaction_id.strip() or reaction_id in seen:
            raise ValueError(f"invalid or duplicate reaction id: {reaction_id!r}")
        seen.add(reaction_id)
        if not entry["note"].strip():
            raise ValueError(f"{reaction_id}: missing scope note")
        residual(species, entry["terms"])
    return species, entries


def main(argv=None) -> int:
    from .model import load_reactions

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true",
                        help="also fail if any catalog entry lacks an explicit equation")
    args = parser.parse_args(argv)
    try:
        species, entries = load_stoichiometry()
        catalog = {r.id for r in load_reactions()}
        checked = {e["reaction_id"] for e in entries}
        unknown = checked - catalog
        if unknown:
            raise ValueError(f"equations reference unknown reaction IDs: {sorted(unknown)}")
        failed = 0
        for entry in entries:
            r = residual(species, entry["terms"])
            print(f"{entry['reaction_id']}: {'BALANCED' if r.balanced else 'UNBALANCED'}")
            if not r.balanced:
                failed += 1
                print(f"  atoms={r.atoms}; charge={r.charge}")
        missing = sorted(catalog - checked)
        print(f"{len(entries)-failed} balanced, {failed} unbalanced, {len(missing)} not assessed")
        if missing:
            print("Not assessed: " + ", ".join(missing))
        return int(bool(failed or (args.require_complete and missing)))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Invalid stoichiometry data: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
