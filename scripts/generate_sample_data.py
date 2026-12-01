"""Generate the fictional budget vs. actual dataset used in the demo.

Ridgeback Provisions is a made up 8 location premium meat retailer. The
actuals contain a few planted business stories so the commentary has real
drivers to find:

  * Beef: list price raised about 4%, but supplier cost rose about 7%.
  * Westside: road construction cut traffic, units down about 12%.
  * Downtown: customers shifted toward higher priced prepared foods.
  * Lakeview: new restaurant accounts lifted volume about 6%.
  * Poultry: softer demand chain wide, units down about 5%.

The output is deterministic (fixed seed), so rebuilding gives identical data.
"""

from pathlib import Path
import random

import pandas as pd

SEED = 7
PERIOD = "2026-10"

LOCATIONS = {
    "Downtown": 1.3,
    "Westside": 1.1,
    "Eastside": 1.0,
    "North Hills": 0.9,
    "Airport": 0.7,
    "Riverside": 1.0,
    "University": 0.8,
    "Lakeview": 1.2,
}

# category: (base monthly lbs at scale 1.0, budget price per lb, budget cost per lb)
CATEGORIES = {
    "Beef": (8400, 14.00, 9.10),
    "Pork": (7000, 6.50, 4.00),
    "Poultry": (9800, 5.00, 3.10),
    "Prepared Foods": (3500, 11.00, 5.50),
}


def build() -> pd.DataFrame:
    rng = random.Random(SEED)
    rows = []
    for loc, scale in LOCATIONS.items():
        for cat, (base_units, bp, bc) in CATEGORIES.items():
            budget_units = round(base_units * scale)

            units_factor = 1 + rng.uniform(-0.02, 0.02)
            price_factor = 1 + rng.uniform(-0.005, 0.005)
            cost_factor = 1 + rng.uniform(-0.005, 0.005)

            if cat == "Beef":
                price_factor += 0.04
                cost_factor += 0.07
            if cat == "Poultry":
                units_factor -= 0.05
            if loc == "Westside":
                units_factor -= 0.12
            if loc == "Lakeview":
                units_factor += 0.06
            if loc == "Downtown" and cat == "Prepared Foods":
                units_factor += 0.25
            if loc == "Downtown" and cat == "Beef":
                units_factor -= 0.06

            rows.append(
                {
                    "period": PERIOD,
                    "location": loc,
                    "category": cat,
                    "budget_units": budget_units,
                    "budget_price": bp,
                    "budget_unit_cost": bc,
                    "actual_units": round(budget_units * units_factor),
                    "actual_price": round(bp * price_factor, 2),
                    "actual_unit_cost": round(bc * cost_factor, 2),
                }
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data" / f"budget_vs_actual_{PERIOD}.csv"
    df = build()
    df.to_csv(out, index=False)
    rev_b = (df.budget_units * df.budget_price).sum()
    rev_a = (df.actual_units * df.actual_price).sum()
    print(f"Wrote {out.name}: {len(df)} rows, budget revenue ${rev_b:,.0f}, actual ${rev_a:,.0f}")
