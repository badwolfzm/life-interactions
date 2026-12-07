"""Carbon, energy and hydrogen balance for routes that make biomass from an energy source and CO2.

Results are per kilogram of dry biomass. A route is only computed when every parameter it
needs is set in data/routes.json. Parameters are left null until they come from a measured or
sourced value. A route with a missing parameter raises MissingParameter instead of guessing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_ROUTES = Path(__file__).resolve().parents[2] / "data" / "routes.json"

# Standard atomic masses (g/mol)
M = {"C": 12.011, "H": 1.008, "O": 15.999, "N": 14.007}

# Electrolysis stoichiometry, derived from molar masses: 2 H2O -> 2 H2 + O2
_H2_G_PER_MOL = 2 * M["H"]
_H2O_G_PER_MOL = 2 * M["H"] + M["O"]
WATER_G_PER_G_H2 = (2 * _H2O_G_PER_MOL) / (2 * _H2_G_PER_MOL)
O2_G_PER_G_H2 = (M["O"] * 2) / (2 * _H2_G_PER_MOL)

# Hydrogen lower heating value, kJ/kg. 120.1 MJ/kg from National Academies Table H-2
# (https://www.nationalacademies.org/read/10922/chapter/21).
H2_LHV_KJ_PER_KG = 120_100


class MissingParameter(ValueError):
    """Raised when a route needs a parameter that is not set in the data file."""


@dataclass
class Balance:
    route_id: str
    name: str
    biomass_kg: float
    energy_source: str
    energy_input_kj: float
    energy_efficiency: float
    biomass_energy_kj: float
    electricity_kwh: float | None
    solar_kj: float | None
    co2_kg: float
    nitrogen_g: float
    h2_kg: float | None = None
    water_kg: float | None = None
    o2_produced_kg: float | None = None
    confidence: str = "unverified"
    warnings: list[str] = field(default_factory=list)


def formula_mass(formula: dict[str, float]) -> float:
    return sum(M[el] * n for el, n in formula.items())


def load_routes(path: Path = DEFAULT_ROUTES) -> tuple[dict, list[dict]]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return raw["biomass_reference"], raw["routes"]


def _require(route: dict, reference: dict, keys: list[str]) -> None:
    missing = [k for k in keys if route.get(k) is None]
    if reference.get("energy_kj_per_g") is None:
        missing.append("biomass_reference.energy_kj_per_g")
    if missing:
        raise MissingParameter(
            f"{route['id']}: not computable, missing {', '.join(missing)}. "
            "These must come from a measured or sourced value in data/routes.json."
        )


def balance(route: dict, reference: dict, biomass_kg: float = 1.0) -> Balance:
    """Carbon, energy, nitrogen and hydrogen balance for biomass_kg of dry biomass."""
    if route["energy_source"] == "electricity":
        _require(route, reference, ["biomass_yield_g_per_g_h2", "electrolysis_efficiency"])
    elif route["energy_source"] == "solar_pv":
        _require(route, reference, ["biomass_yield_g_per_g_h2", "electrolysis_efficiency", "pv_efficiency"])
    elif route["energy_source"] == "solar":
        _require(route, reference, ["solar_to_biomass_efficiency"])
    else:
        raise ValueError(f"unknown energy_source {route['energy_source']!r} in {route['id']}")

    formula = reference["formula"]
    mass_per_mol = formula_mass(formula)
    carbon_fraction = M["C"] * formula["C"] / mass_per_mol
    nitrogen_fraction = M["N"] * formula["N"] / mass_per_mol

    biomass_g = biomass_kg * 1000.0
    biomass_energy_kj = biomass_g * reference["energy_kj_per_g"]
    co2_kg = biomass_g * carbon_fraction * (44.0 / 12.0) / 1000.0
    nitrogen_g = biomass_g * nitrogen_fraction

    warnings: list[str] = []
    if route["energy_source"] == "solar_pv":
        h2_kg = biomass_kg / route["biomass_yield_g_per_g_h2"]
        electricity_kj = h2_kg * H2_LHV_KJ_PER_KG / route["electrolysis_efficiency"]
        sunlight_kj = electricity_kj / route["pv_efficiency"]
        result = Balance(
            route_id=route["id"],
            name=route["name"],
            biomass_kg=biomass_kg,
            energy_source="solar_pv",
            energy_input_kj=sunlight_kj,
            energy_efficiency=biomass_energy_kj / sunlight_kj,
            biomass_energy_kj=biomass_energy_kj,
            electricity_kwh=electricity_kj / 3600.0,
            solar_kj=sunlight_kj,
            co2_kg=co2_kg,
            nitrogen_g=nitrogen_g,
            h2_kg=h2_kg,
            water_kg=h2_kg * WATER_G_PER_G_H2,
            o2_produced_kg=h2_kg * O2_G_PER_G_H2,
            confidence=route.get("confidence", "unverified"),
        )
        warnings += [
            "Panel efficiency is a rating under standard test conditions. Real output is lower (heat, dust, angle). Not modelled.",
            "Inverter, storage and grid losses are not modelled.",
            "Oxygen the bacteria consume, water in the biomass, and nitrogen-source energy are not modelled.",
        ]
    elif route["energy_source"] == "electricity":
        h2_kg = biomass_kg / route["biomass_yield_g_per_g_h2"]  # yield is g biomass per g H2
        energy_input_kj = h2_kg * H2_LHV_KJ_PER_KG / route["electrolysis_efficiency"]
        energy_efficiency = biomass_energy_kj / energy_input_kj
        result = Balance(
            route_id=route["id"],
            name=route["name"],
            biomass_kg=biomass_kg,
            energy_source="electricity",
            energy_input_kj=energy_input_kj,
            energy_efficiency=energy_efficiency,
            biomass_energy_kj=biomass_energy_kj,
            electricity_kwh=energy_input_kj / 3600.0,
            solar_kj=None,
            co2_kg=co2_kg,
            nitrogen_g=nitrogen_g,
            h2_kg=h2_kg,
            water_kg=h2_kg * WATER_G_PER_G_H2,
            o2_produced_kg=h2_kg * O2_G_PER_G_H2,
            confidence=route.get("confidence", "unverified"),
        )
        warnings += [
            "Oxygen the bacteria consume for H2 oxidation is not modelled; the O2 figure is what electrolysis makes.",
            "Water inside the biomass and water released by respiration are not modelled.",
            "Energy for the nitrogen source (ammonia or nitrogen fixation) is not modelled.",
        ]
    else:
        energy_input_kj = biomass_energy_kj / route["solar_to_biomass_efficiency"]
        result = Balance(
            route_id=route["id"],
            name=route["name"],
            biomass_kg=biomass_kg,
            energy_source="solar",
            energy_input_kj=energy_input_kj,
            energy_efficiency=route["solar_to_biomass_efficiency"],
            biomass_energy_kj=biomass_energy_kj,
            electricity_kwh=None,
            solar_kj=energy_input_kj,
            co2_kg=co2_kg,
            nitrogen_g=nitrogen_g,
            confidence=route.get("confidence", "unverified"),
        )
        warnings.append(
            "Water and CO2 uptake by photosynthesis are not computed per kg, because they depend on "
            "the efficiency of the whole system."
        )

    if result.energy_efficiency > 1:
        raise ValueError(f"{route['id']}: energy efficiency above 100%, check parameters")
    result.warnings = warnings
    return result


def find_route(routes: list[dict], route_id: str) -> dict:
    for r in routes:
        if r["id"] == route_id:
            return r
    raise KeyError(f"no route with id {route_id!r}")


def _keys(route: dict) -> tuple[str, str]:
    """(point-value key, range key) for the route's energy source."""
    if route["energy_source"] in ("electricity", "solar_pv"):
        return "biomass_yield_g_per_g_h2", "biomass_yield_range_g_per_g_h2"
    return "solar_to_biomass_efficiency", "solar_to_biomass_range"


def range_only(route: dict) -> bool:
    """True when the route has a sourced range but no single point value."""
    point_key, range_key = _keys(route)
    return route.get(point_key) is None and bool(route.get(range_key))


def balance_range(route: dict, reference: dict, biomass_kg: float = 1.0) -> tuple[Balance, Balance]:
    """Balance at the low and high end of a sourced range (yield or solar efficiency).

    Returns (low_end_result, high_end_result), in the order of the sorted range.
    """
    point_key, range_key = _keys(route)
    rng = route.get(range_key)
    if not rng:
        raise MissingParameter(f"{route['id']}: no sourced range in data/routes.json")
    lo, hi = sorted(rng)
    return (
        balance({**route, point_key: lo}, reference, biomass_kg),
        balance({**route, point_key: hi}, reference, biomass_kg),
    )
