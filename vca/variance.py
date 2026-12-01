"""Budget vs. actual variance math: price, volume, mix and cost.

Revenue bridge (per location, across its product categories):

    volume = (AQ_total - BQ_total) * budget average price at budget mix
    mix    = AQ_total * sum((actual mix_i - budget mix_i) * budget price_i)
    price  = sum((actual price_i - budget price_i) * actual units_i)

    volume + mix + price == actual revenue - budget revenue   (exactly)

Gross profit bridge uses the same volume and mix split on budget unit
margin (price - cost), plus a price effect and a unit cost effect:

    cost   = -sum((actual cost_i - budget cost_i) * actual units_i)

Company totals are the sum of the location bridges.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

import pandas as pd

REQUIRED = [
    "period", "location", "category",
    "budget_units", "budget_price", "budget_unit_cost",
    "actual_units", "actual_price", "actual_unit_cost",
]


def load(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Input is missing columns: {', '.join(missing)}")
    if df["period"].nunique() != 1:
        raise ValueError("Input must contain exactly one period")
    df = df.copy()
    df["budget_revenue"] = df.budget_units * df.budget_price
    df["actual_revenue"] = df.actual_units * df.actual_price
    df["budget_cogs"] = df.budget_units * df.budget_unit_cost
    df["actual_cogs"] = df.actual_units * df.actual_unit_cost
    df["budget_gp"] = df.budget_revenue - df.budget_cogs
    df["actual_gp"] = df.actual_revenue - df.actual_cogs
    return df


@dataclass
class Bridge:
    budget_revenue: float
    actual_revenue: float
    budget_gp: float
    actual_gp: float
    budget_units: float
    actual_units: float
    rev_volume: float
    rev_mix: float
    rev_price: float
    gp_volume: float
    gp_mix: float
    gp_price: float
    gp_cost: float

    @property
    def revenue_variance(self) -> float:
        return self.actual_revenue - self.budget_revenue

    @property
    def gp_variance(self) -> float:
        return self.actual_gp - self.budget_gp

    def to_dict(self) -> dict:
        d = asdict(self)
        d["revenue_variance"] = self.revenue_variance
        d["gp_variance"] = self.gp_variance
        return d


def bridge(g: pd.DataFrame) -> Bridge:
    """Price/volume/mix bridge for one group of rows (e.g. one location)."""
    bq, aq = g.budget_units.sum(), g.actual_units.sum()
    b_mix, a_mix = g.budget_units / bq, g.actual_units / aq
    b_margin = g.budget_price - g.budget_unit_cost

    price = ((g.actual_price - g.budget_price) * g.actual_units).sum()
    cost = -((g.actual_unit_cost - g.budget_unit_cost) * g.actual_units).sum()

    return Bridge(
        budget_revenue=g.budget_revenue.sum(),
        actual_revenue=g.actual_revenue.sum(),
        budget_gp=g.budget_gp.sum(),
        actual_gp=g.actual_gp.sum(),
        budget_units=bq,
        actual_units=aq,
        rev_volume=(aq - bq) * (b_mix * g.budget_price).sum(),
        rev_mix=aq * ((a_mix - b_mix) * g.budget_price).sum(),
        rev_price=price,
        gp_volume=(aq - bq) * (b_mix * b_margin).sum(),
        gp_mix=aq * ((a_mix - b_mix) * b_margin).sum(),
        gp_price=price,
        gp_cost=cost,
    )


def sum_bridges(parts: list[Bridge]) -> Bridge:
    fields = Bridge.__dataclass_fields__
    return Bridge(**{f: sum(getattr(p, f) for p in parts) for f in fields})


def by_location(df: pd.DataFrame) -> dict[str, Bridge]:
    return {loc: bridge(g) for loc, g in df.groupby("location", sort=False)}


def company(df: pd.DataFrame) -> Bridge:
    return sum_bridges(list(by_location(df).values()))


def by_category(df: pd.DataFrame) -> pd.DataFrame:
    """Category view across all locations: volume, price and cost effects."""
    rows = []
    for cat, g in df.groupby("category", sort=False):
        bu, au = g.budget_units.sum(), g.actual_units.sum()
        b_rev, a_rev = g.budget_revenue.sum(), g.actual_revenue.sum()
        b_gp, a_gp = g.budget_gp.sum(), g.actual_gp.sum()
        rows.append(
            {
                "category": cat,
                "budget_revenue": b_rev,
                "actual_revenue": a_rev,
                "revenue_variance": a_rev - b_rev,
                "budget_gp": b_gp,
                "actual_gp": a_gp,
                "gp_variance": a_gp - b_gp,
                "units_variance_pct": (au / bu - 1) * 100,
                "avg_price_change_pct": ((a_rev / au) / (b_rev / bu) - 1) * 100,
                "avg_unit_cost_change_pct": (
                    (g.actual_cogs.sum() / au) / (g.budget_cogs.sum() / bu) - 1
                ) * 100,
                "price_effect": ((g.actual_price - g.budget_price) * g.actual_units).sum(),
                "cost_effect": -((g.actual_unit_cost - g.budget_unit_cost) * g.actual_units).sum(),
                "budget_gm_pct": b_gp / b_rev * 100,
                "actual_gm_pct": a_gp / a_rev * 100,
            }
        )
    return pd.DataFrame(rows)
