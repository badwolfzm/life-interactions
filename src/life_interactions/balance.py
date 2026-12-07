"""Mass and energy balance for routes that turn an energy source and CO2 into biomass.

Everything is computed per kilogram of dry biomass. The results depend on the parameters in
data/routes.json. Where a parameter is a placeholder, the result is only as good as that
parameter, and the report says so.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_ROUTES = Path(__file__).resolve().parents[2] / "data" / "routes.json"

# Molar masses (g/mol)
M = {"C": 12.011, "H": 1.008, "O": 15.999, "N": 14.007}

# H2 lower heating value (LHV), kJ per kg. Standard value, ~120 MJ/kg.
H2_LHV_KJ_PER_KG = 120_000

# Stoichiometry of water electrolysis, per gram of H2 produced
WATER_G_PER_G_H2 = 9.0   # 2 H2O (36 g) -> 2 H2 (4 g)
O2_G_PER_G_H2 = 8.0      # 2 H2O -> 2 H2 + O2 (32 g O2 per 4 g H2)


@dataclass
class Balance:
    route_id: str
    name: str
    biomass_kg: float
    energy_source: str
    energy_input_kj: float
    electricity_kwh: float | None
    solar_kj: float | None
    biomass_energy_kj: float
    energy_efficiency: float
    co2_kg: float
    nitrogen_g: float
    h2_kg: float | None = None
    water_kg: float | None = None
    o2_produced_kg: float | None = None
    confidence: str = "low"
    warnings: list[str] = field(default_factory=list)


def positive_finite(value: float, name: str) -> float:
    """Reject invalid physical quantities, including bool, NaN and infinity."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a positive finite number")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    return value


def fraction(value: float, name: str) -> float:
    value = positive_finite(value, name)
    if value > 1:
        raise ValueError(f"{name} must not exceed 1")
    return value


def formula_mass(formula: dict[str, float]) -> float:
    if not isinstance(formula, dict) or not formula:
        raise ValueError("biomass formula must be a nonempty mapping")
    for el, n in formula.items():
        if el not in M:
            raise ValueError(f"unsupported biomass element {el}")
        positive_finite(n, f"formula coefficient for {el}")
    return positive_finite(sum(M[el] * n for el, n in formula.items()), "formula mass")


def load_routes(path: Path = DEFAULT_ROUTES) -> tuple[dict, list[dict]]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return raw["biomass_reference"], raw["routes"]


def balance(route: dict, reference: dict, biomass_kg: float = 1.0) -> Balance:
    """Energy, carbon, nitrogen and hydrogen balance for producing biomass_kg of dry biomass."""
    positive_finite(biomass_kg, "biomass_kg")
    positive_finite(reference["energy_kj_per_g"], "biomass energy per gram")
    formula = reference["formula"]
    mass_per_mol = formula_mass(formula)
    if not {"C", "N"}.issubset(formula):
        raise ValueError("biomass formula must contain C and N")
    carbon_fraction = M["C"] * formula["C"] / mass_per_mol
    nitrogen_fraction = M["N"] * formula["N"] / mass_per_mol

    biomass_g = biomass_kg * 1000.0
    biomass_energy_kj = biomass_g * reference["energy_kj_per_g"]
    co2_kg = biomass_g * carbon_fraction * (44.0 / 12.0) / 1000.0
    nitrogen_g = biomass_g * nitrogen_fraction

    warnings: list[str] = []
    if route["energy_source"] == "electricity":
        yield_g = positive_finite(route["biomass_yield_g_per_g_h2"], "biomass yield")
        eff_el = fraction(route["electrolysis_efficiency"], "electrolysis efficiency")
        if yield_g * reference["energy_kj_per_g"] * 1000 > H2_LHV_KJ_PER_KG:
            raise ValueError("biomass energy exceeds hydrogen energy on the model's LHV basis")
        h2_kg = biomass_kg / yield_g  # yield is g biomass per g H2, so kg H2 = kg biomass / yield
        h2_chemical_kj = h2_kg * H2_LHV_KJ_PER_KG
        energy_input_kj = h2_chemical_kj / eff_el
        electricity_kwh = energy_input_kj / 3600.0
        water_kg = h2_kg * WATER_G_PER_G_H2
        o2_produced_kg = h2_kg * O2_G_PER_G_H2
        solar_kj = None
        energy_efficiency = biomass_energy_kj / energy_input_kj
        warnings.append(
            "Oxygen the bacteria consume for H2 oxidation is not modelled; the O2 figure is what electrolysis makes."
        )
        warnings.append(
            "Water inside the biomass and water released by respiration are not modelled."
        )
        warnings.append(
            "Ammonia or nitrogen-fixation energy for the nitrogen source is not modelled."
        )
    elif route["energy_source"] == "solar":
        eff = fraction(route["solar_to_biomass_efficiency"], "solar efficiency")
        energy_input_kj = biomass_energy_kj / eff
        solar_kj = energy_input_kj
        electricity_kwh = None
        h2_kg = None
        water_kg = None
        o2_produced_kg = None
        energy_efficiency = eff
        warnings.append(
            "Photosynthesis takes water and CO2 from the air or medium. Those flows are not "
            "computed per kg, because they depend on the photosynthetic efficiency of the system."
        )
    else:
        raise ValueError(f"unknown energy_source {route['energy_source']!r} in {route['id']}")

    for name, value in {
        "energy input": energy_input_kj, "biomass energy": biomass_energy_kj,
        "CO2": co2_kg, "nitrogen": nitrogen_g, "efficiency": energy_efficiency,
        "electricity": electricity_kwh, "solar": solar_kj, "hydrogen": h2_kg,
        "water": water_kg, "oxygen": o2_produced_kg,
    }.items():
        if value is not None:
            positive_finite(value, name)

    if energy_efficiency > 1:
        raise ValueError(f"{route['id']}: energy efficiency above 100%, check parameters")

    return Balance(
        route_id=route["id"],
        name=route["name"],
        biomass_kg=biomass_kg,
        energy_source=route["energy_source"],
        energy_input_kj=energy_input_kj,
        electricity_kwh=electricity_kwh,
        solar_kj=solar_kj,
        biomass_energy_kj=biomass_energy_kj,
        energy_efficiency=energy_efficiency,
        co2_kg=co2_kg,
        nitrogen_g=nitrogen_g,
        h2_kg=h2_kg,
        water_kg=water_kg,
        o2_produced_kg=o2_produced_kg,
        confidence=route.get("confidence", "low"),
        warnings=warnings,
    )


def find_route(routes: list[dict], route_id: str) -> dict:
    for r in routes:
        if r["id"] == route_id:
            return r
    raise KeyError(f"no route with id {route_id!r}")


def validate_routes(reference: dict, routes: list[dict]) -> list[str]:
    """Check model inputs and outputs; this is not experimental validation."""
    problems: list[str] = []
    seen: set[str] = set()
    for route in routes:
        route_id = route.get("id", "")
        if not isinstance(route_id, str) or not route_id.strip():
            problems.append("route has missing or invalid id")
            continue
        if route_id in seen:
            problems.append(f"duplicate route id {route_id}")
        seen.add(route_id)
        if route.get("confidence") not in {"low", "medium", "high"}:
            problems.append(f"{route_id}: invalid confidence")
        if not isinstance(route.get("source"), str) or not route["source"].strip():
            problems.append(f"{route_id}: missing source")
        try:
            balance(route, reference)
        except (ValueError, KeyError, TypeError, OverflowError) as exc:
            problems.append(f"{route_id}: {exc}")
    if not routes:
        problems.append("no routes")
    return problems
