"""Command-line interface: python -m life_interactions <command>."""

from __future__ import annotations

import argparse
import sys

from .balance import MissingParameter, balance, balance_range, find_route, load_routes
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


def cmd_routes(reference, routes) -> int:
    print(f"{'id':<32}{'energy':<13}{'efficiency':>12}{'kWh/kg':>10}{'confidence':>12}")
    for r in routes:
        try:
            b = balance(r, reference, 1.0)
        except MissingParameter:
            if r.get("biomass_yield_range_g_per_g_h2"):
                lo, hi = balance_range(r, reference, 1.0)
                eff = f"{lo.energy_efficiency * 100:.0f}-{hi.energy_efficiency * 100:.0f}%"
                kwh = f"{lo.electricity_kwh:.0f}-{hi.electricity_kwh:.0f}"
            else:
                eff, kwh = "not set", "-"
        else:
            eff = f"{b.energy_efficiency * 100:.2f}%"
            kwh = f"{b.electricity_kwh:.0f}" if b.electricity_kwh is not None else "-"
        print(f"{r['id']:<32}{r['energy_source']:<13}{eff:>12}{kwh:>10}{r.get('confidence', 'unverified'):>12}")
    return 0


def cmd_balance(reference, routes, route_id: str, kg: float) -> int:
    route = find_route(routes, route_id)
    if route.get("biomass_yield_g_per_g_h2") is None and route.get("biomass_yield_range_g_per_g_h2"):
        lo, hi = balance_range(route, reference, kg)
        print(f"{route['name']}  [{route['id']}]  per {kg:g} kg dry biomass")
        print("  biomass yield is a sourced RANGE, not a single value (see data/routes.json):")
        for label, b in (("low yield ", lo), ("high yield", hi)):
            print(f"  {label}: efficiency {b.energy_efficiency * 100:.1f}%, "
                  f"electricity {b.electricity_kwh:.1f} kWh, H2 {b.h2_kg:.3f} kg, CO2 {b.co2_kg:.3f} kg")
        print("  caveats:")
        for w in lo.warnings:
            print(f"    - {w}")
        print("    - The high end implies a large share of H2 energy in biomass; see routes.json notes.")
        return 0
    try:
        b = balance(route, reference, kg)
    except MissingParameter as e:
        print(e)
        return 2
    print(f"{b.name}  [{b.route_id}]  per {kg:g} kg dry biomass")
    print(f"  energy efficiency:  {b.energy_efficiency * 100:.2f}%   (confidence: {b.confidence})")
    print(f"  biomass energy:     {b.biomass_energy_kj / 3600:.2f} kWh")
    if b.electricity_kwh is not None:
        print(f"  electricity in:     {b.electricity_kwh:.1f} kWh")
        print(f"  H2 consumed:        {b.h2_kg:.3f} kg")
        print(f"  water for electrolysis: {b.water_kg:.2f} kg")
        print(f"  O2 from electrolysis:   {b.o2_produced_kg:.2f} kg")
    else:
        print(f"  solar energy in:    {b.solar_kj / 3600:.1f} kWh")
    print(f"  CO2 fixed:          {b.co2_kg:.3f} kg (carbon balance)")
    print(f"  nitrogen needed:    {b.nitrogen_g:.1f} g")
    print("  not modelled / caveats:")
    for w in b.warnings:
        print(f"    - {w}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="life_interactions")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="table of all reactions")
    show = sub.add_parser("show", help="details of one reaction")
    show.add_argument("reaction_id")
    sub.add_parser("check", help="validate the data file")
    sub.add_parser("routes", help="list biomass production routes")
    bal = sub.add_parser("balance", help="mass and energy balance for one route")
    bal.add_argument("route_id")
    bal.add_argument("--kg", type=float, default=1.0, help="kg of dry biomass (default 1)")
    args = parser.parse_args(argv)

    reactions = load_reactions()
    if args.command == "list":
        return cmd_list(reactions)
    if args.command == "show":
        return cmd_show(reactions, args.reaction_id)
    if args.command == "routes":
        reference, routes = load_routes()
        return cmd_routes(reference, routes)
    if args.command == "balance":
        reference, routes = load_routes()
        return cmd_balance(reference, routes, args.route_id, args.kg)
    return cmd_check(reactions)


if __name__ == "__main__":
    sys.exit(main())
