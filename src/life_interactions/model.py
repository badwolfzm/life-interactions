"""Load and analyse the reaction table in data/reactions.json."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

# Standard free energy of ATP hydrolysis (kJ/mol). Used to convert ATP
# equivalents into energy. The in-cell value is larger (about -50 to -60).
ATP_KJ_STANDARD = 30.5

KINDS = {
    "catabolic", "anabolic", "photosynthetic", "cofactor",
    "pathway_step", "pathway_summary", "input_process",
}
CONFIDENCE = {"high", "medium", "low"}

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "reactions.json"


@dataclass(frozen=True)
class Reaction:
    id: str
    name: str
    equation: str
    kind: str
    dG_kj: float | None
    atp_equiv: float
    needs: tuple[str, ...]
    waste: tuple[str, ...]
    confidence: str
    source: str
    notes: str

    @property
    def energy_kj(self) -> float | None:
        """Energy carried by the net ATP equivalents, in kJ/mol at standard state.

        Positive means energy is captured by the cell. Negative means energy is spent.
        """
        return self.atp_equiv * ATP_KJ_STANDARD

    @property
    def efficiency(self) -> float | None:
        """Fraction of the released free energy that is captured as ATP.

        Defined only for catabolic reactions with a negative dG. Returns None for
        anabolic, photosynthetic and cofactor reactions, where the question is
        different (see notes in the data file).
        """
        if self.kind != "catabolic" or self.dG_kj is None or self.dG_kj >= 0:
            return None
        return (self.atp_equiv * ATP_KJ_STANDARD) / abs(self.dG_kj)


def load_reactions(path: Path = DEFAULT_PATH) -> list[Reaction]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    reactions = []
    for entry in raw["reactions"]:
        reactions.append(
            Reaction(
                id=entry["id"],
                name=entry["name"],
                equation=entry["equation"],
                kind=entry["kind"],
                dG_kj=entry["dG_kj"],
                atp_equiv=float(entry["atp_equiv"]),
                needs=tuple(entry["needs"]),
                waste=tuple(entry["waste"]),
                confidence=entry["confidence"],
                source=entry["source"],
                notes=entry["notes"],
            )
        )
    return reactions


def find(reactions: list[Reaction], reaction_id: str) -> Reaction:
    for r in reactions:
        if r.id == reaction_id:
            return r
    raise KeyError(f"no reaction with id {reaction_id!r}")


def validate(reactions: list[Reaction]) -> list[str]:
    """Return a list of problems. An empty list means the table is consistent."""
    problems: list[str] = []
    seen: set[str] = set()
    for r in reactions:
        if r.id in seen:
            problems.append(f"duplicate id {r.id}")
        seen.add(r.id)
        if not r.id.strip():
            problems.append("empty reaction id")
        if not math.isfinite(r.atp_equiv):
            problems.append(f"{r.id}: non-finite ATP equivalents")
        if r.dG_kj is not None and not math.isfinite(r.dG_kj):
            problems.append(f"{r.id}: non-finite dG_kj")
        if r.kind not in KINDS:
            problems.append(f"{r.id}: unknown kind {r.kind!r}")
        if r.confidence not in CONFIDENCE:
            problems.append(f"{r.id}: unknown confidence {r.confidence!r}")
        if r.kind == "catabolic" and (r.dG_kj is None or r.dG_kj >= 0):
            problems.append(f"{r.id}: catabolic reactions must have negative dG_kj")
        if r.kind == "catabolic" and r.efficiency is not None and not 0 <= r.efficiency <= 1:
            problems.append(f"{r.id}: ATP capture fraction outside [0, 1] in standard-state model")
        if r.kind == "anabolic" and r.atp_equiv > 0:
            problems.append(f"{r.id}: anabolic reactions should consume ATP (atp_equiv <= 0)")
        if not r.needs:
            problems.append(f"{r.id}: no needs listed")
        if not r.source.strip():
            problems.append(f"{r.id}: no source given")
    return problems
