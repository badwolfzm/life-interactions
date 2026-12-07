"""Compare published gross biomass energy efficiencies on a common solar basis."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "sustainment.json"
KCAL_TO_KWH = 4.184 / 3600


def positive(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return value


def fraction(value, name):
    positive(value, name)
    if value > 1:
        raise ValueError(f"{name} must not exceed 1")
    return value


def compare(route, daily_kcal=2000, solar_kwh_m2_day=5,
            pv_efficiency=.20, usable_energy_fraction=.50):
    """Screening estimate; usable energy fraction is a hypothetical assumption."""
    demand = positive(daily_kcal, "daily kcal") * KCAL_TO_KWH
    sun = positive(solar_kwh_m2_day, "solar irradiance")
    pv = fraction(pv_efficiency, "PV efficiency")
    usable = fraction(usable_energy_fraction, "usable energy fraction")
    direct = route.get("solar_to_biomass")
    electric = route.get("electricity_to_biomass")
    if (direct is None) == (electric is None):
        raise ValueError("specify exactly one efficiency boundary")
    gross = fraction(direct, "solar efficiency") if direct is not None else (
        pv * fraction(electric, "electricity efficiency"))
    net = gross * usable
    return {
        "route": route["id"],
        "food_energy_kwh_day": demand,
        "gross_solar_efficiency": gross,
        "scenario_usable_solar_efficiency": net,
        "gross_equivalent_area_m2": demand / (sun * gross),
        "scenario_area_m2": demand / (sun * net),
        "scenario_electricity_kwh_day": None if electric is None else demand / (electric * usable),
        "nutrition_complete": False,
        "evidence": route["evidence"],
    }


def main(argv=None):
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    for key, default in raw["assumptions"].items():
        parser.add_argument("--" + key.replace("_", "-"), type=float, default=default)
    args = parser.parse_args(argv)
    try:
        for route in raw["routes"]:
            print(json.dumps(compare(route, **vars(args))))
    except ValueError as exc:
        parser.error(str(exc))
    print(raw["notes"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
