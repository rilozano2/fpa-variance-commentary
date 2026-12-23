"""Turn the largest unfavorable variances into an action log.

The log is built by rules, not by the AI, so owners and amounts cannot be
invented. Each gross profit effect is assigned to the level where someone
can act on it:

    unit cost, price   by category   (purchasing, category manager)
    volume, mix        by location   (store manager, merchandising)

The two cuts do not overlap: category price and unit cost effects sum to
the company price and unit cost effects, and location volume and mix
effects sum to the company volume and mix effects. So the log can say how
much of the unfavorable variance its items cover.

Proposed actions are framed as things to confirm, because the cause is not
in the data. Status and result columns are left for the owner to fill in at
the next close.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from . import variance as v
from .facts import fmt_money

RULES = {
    "unit_cost": ("Purchasing",
                  "Confirm with suppliers whether the {area} cost increase is lasting; "
                  "renegotiate or reprice"),
    "price": ("Category manager",
              "Review {area} markdowns and price realization against plan"),
    "volume": ("{area} store manager",
               "Find the cause of the unit shortfall (traffic, staffing, stock) "
               "and agree a recovery plan"),
    "mix": ("Merchandising",
            "Review {area} assortment and promotions driving the mix shift"),
}

DRIVER_LABEL = {"unit_cost": "Unit cost", "price": "Price", "volume": "Volume", "mix": "Mix"}


def effects(df: pd.DataFrame) -> pd.DataFrame:
    """Every gross profit effect, each assigned to one area. Sums to company effects."""
    rows = []
    for _, r in v.by_category(df).iterrows():
        rows.append({"area": r.category, "level": "category", "driver": "unit_cost", "impact": r.cost_effect})
        rows.append({"area": r.category, "level": "category", "driver": "price", "impact": r.price_effect})
    for loc, b in v.by_location(df).items():
        rows.append({"area": loc, "level": "location", "driver": "volume", "impact": b.gp_volume})
        rows.append({"area": loc, "level": "location", "driver": "mix", "impact": b.gp_mix})
    return pd.DataFrame(rows)


def next_close(period: str) -> str:
    d = datetime.strptime(period, "%Y-%m")
    year, month = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return datetime(year, month, 1).strftime("%B %Y") + " close"


def build(df: pd.DataFrame, min_impact: float = 2_000, max_items: int = 6) -> tuple[pd.DataFrame, dict]:
    """Return (action log, coverage summary)."""
    e = effects(df)
    unfavorable = e[e.impact < 0].sort_values("impact")
    picked = unfavorable[unfavorable.impact <= -min_impact].head(max_items)
    review = next_close(df["period"].iloc[0])

    log = pd.DataFrame(
        {
            "ID": [f"A{i}" for i in range(1, len(picked) + 1)],
            "Area": picked.area.values,
            "Driver": [DRIVER_LABEL[d] for d in picked.driver],
            "GP impact": picked.impact.round(2).values,
            "Owner": [RULES[d][0].format(area=a) for d, a in zip(picked.driver, picked.area)],
            "Proposed action (to confirm)": [RULES[d][1].format(area=a)
                                             for d, a in zip(picked.driver, picked.area)],
            "Review at": review,
            "Status": "Open",
            "Result at review": "",
        }
    )
    coverage = {
        "items": len(log),
        "covered": float(-picked.impact.sum()),
        "total_unfavorable": float(-unfavorable.impact.sum()),
    }
    return log, coverage


def markdown(log: pd.DataFrame, coverage: dict) -> str:
    if log.empty:
        return "No unfavorable gross profit effect is large enough to log this month."
    head = "| ID | Area | Driver | GP impact | Owner | Proposed action (to confirm) | Review at | Status |"
    rows = [head, "|---|---|---|---:|---|---|---|---|"]
    for _, r in log.iterrows():
        rows.append(f"| {r.ID} | {r.Area} | {r.Driver} | {fmt_money(r['GP impact'])} | {r.Owner} | "
                    f"{r['Proposed action (to confirm)']} | {r['Review at']} | {r.Status} |")
    share = coverage["covered"] / coverage["total_unfavorable"] * 100
    rows.append("")
    rows.append(
        f"These {coverage['items']} items cover {fmt_money(coverage['covered'])} of the "
        f"{fmt_money(coverage['total_unfavorable'])} in unfavorable gross profit effects ({share:.0f}%). "
        "Owners fill in status and result. At the next close, compare each item with the same "
        "area and driver in the new month's bridge."
    )
    return "\n".join(rows)
