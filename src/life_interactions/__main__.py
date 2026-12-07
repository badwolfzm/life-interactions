"""Command-line interface: python -m life_interactions <command>."""

from __future__ import annotations

import argparse
import sys

from .model import find, load_reactions, validate


def _fmt_eff(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def cmd_list(reactions) -> int:
    print(f"{'id':<34}{'kind':<16}{'dG kJ/mol':>10}{'ATP eq':>8}{'efficiency':>12}{'confidence':>12}")
    for r in reactions:
        dg = "n/a" if r.dG_kj is None else f"{r.dG_kj:.1f}"
        print(f"{r.id:<34}{r.kind:<16}{dg:>10}{r.atp_equiv:>8.1f}"
              f"{_fmt_eff(r.efficiency):>12}{r.confidence:>12}")
    return 0


def cmd_show(reactions, reaction_id: str) -> int:
    r = find(reactions, reaction_id)
    print(f"{r.name}  [{r.id}]")
    print(f"  equation:   {r.equation}")
    print(f"  kind:       {r.kind}")
    print(f"  dG0':       {'n/a' if r.dG_kj is None else f'{r.dG_kj} kJ/mol'}")
    print(f"  ATP eq:     {r.atp_equiv:+g}  ({'produced' if r.atp_equiv > 0 else 'consumed' if r.atp_equiv < 0 else 'neutral'})")
    print(f"  efficiency: {_fmt_eff(r.efficiency)}")
    print(f"  needs:      {', '.join(r.needs)}")
    print(f"  waste:      {', '.join(r.waste)}")
    print(f"  confidence: {r.confidence}")
    print(f"  source:     {r.source}")
    print(f"  notes:      {r.notes}")
    return 0


def cmd_check(reactions) -> int:
    problems = validate(reactions)
    if problems:
        for p in problems:
            print(p)
        return 1
    print(f"ok: {len(reactions)} reactions, no problems")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="life_interactions")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="table of all reactions")
    show = sub.add_parser("show", help="details of one reaction")
    show.add_argument("reaction_id")
    sub.add_parser("check", help="validate the data file")
    args = parser.parse_args(argv)

    reactions = load_reactions()
    if args.command == "list":
        return cmd_list(reactions)
    if args.command == "show":
        return cmd_show(reactions, args.reaction_id)
    return cmd_check(reactions)


if __name__ == "__main__":
    sys.exit(main())
