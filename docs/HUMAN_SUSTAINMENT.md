# Human sustainment screening

Run: `PYTHONPATH=src python -m life_interactions.sustainment`.

The tool compares gross biomass energy and a hypothetical usable-energy fraction on a
common solar-energy basis. It uses a 2,000 kcal/day reference, 5 kWh/m2/day incident
sunlight, 20% PV efficiency and 50% usable-energy fraction. These are scenario assumptions,
not individual dietary advice or measurements. The published efficiency boundaries differ;
the results are screening estimates, not a ranking of validated food factories.

Sources are in data/sustainment.json. The 2024 electro-agriculture estimate includes
direct air capture; the hydrogen route is a published space-system model, not a measured
commercial installation. No existing route parameters are replaced.

A human-sustaining system needs a nutritionally complete, safe diet (essential amino acids,
fatty acids, micronutrients, fiber and energy), drinking water, waste treatment, and, in an
enclosed habitat, controlled air, temperature, humidity and oxygen/CO2 management. A biomass
energy equivalent is not an edible ration. The program deliberately reports nutrition_complete
as false for every route. Do not use results to design or operate biological or gas equipment.
No process design, organism selection, or food safety validation is provided.

Next milestone: compare a diverse crop system with a supplementary approved protein
ingredient using actual edible yields, food composition and separately accounted utilities.
