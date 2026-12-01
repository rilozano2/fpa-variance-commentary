"""Turn the variance math into a 'facts' payload.

The facts payload is the contract between the math and the AI writer:
every number the commentary may use is listed here, already formatted the
way a CFO deck would show it. The validator later checks the commentary
against exactly this list.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from . import variance as v


# ---------- formatting ----------

def fmt_money(x: float) -> str:
    a = abs(x)
    sign = "-" if x < 0 else ""
    if a >= 1_000_000:
        return f"{sign}${a / 1_000_000:.2f}M"
    if a >= 10_000:
        return f"{sign}${a / 1_000:.0f}K"
    if a >= 1_000:
        return f"{sign}${a / 1_000:.1f}K"
    return f"{sign}${a:,.0f}"


def fmt_pct(x: float) -> str:
    return f"{x:+.1f}%"


def fmt_pts(x: float) -> str:
    return f"{x:+.1f} pts"


def money(x: float) -> dict:
    return {"value": round(float(x), 2), "display": fmt_money(x), "kind": "currency"}


def pct(x: float) -> dict:
    return {"value": round(float(x), 4), "display": fmt_pct(x), "kind": "pct"}


def level_pct(x: float) -> dict:
    """A percentage level (e.g. a margin), shown without a sign."""
    return {"value": round(float(x), 4), "display": f"{x:.1f}%", "kind": "pct"}


def pts(x: float) -> dict:
    return {"value": round(float(x), 4), "display": fmt_pts(x), "kind": "pts"}


def units(x: float) -> dict:
    return {"value": float(x), "display": f"{x:,.0f}", "kind": "units"}


def count(x: int) -> dict:
    return {"value": int(x), "display": str(int(x)), "kind": "count"}


# ---------- facts ----------

def _bridge_facts(b: v.Bridge) -> dict:
    gm_b = b.budget_gp / b.budget_revenue * 100
    gm_a = b.actual_gp / b.actual_revenue * 100
    return {
        "budget_revenue": money(b.budget_revenue),
        "actual_revenue": money(b.actual_revenue),
        "revenue_variance": money(b.revenue_variance),
        "revenue_variance_pct": pct(b.revenue_variance / b.budget_revenue * 100),
        "budget_gross_profit": money(b.budget_gp),
        "actual_gross_profit": money(b.actual_gp),
        "gross_profit_variance": money(b.gp_variance),
        "gross_profit_variance_pct": pct(b.gp_variance / b.budget_gp * 100),
        "budget_gross_margin": level_pct(gm_b),
        "actual_gross_margin": level_pct(gm_a),
        "gross_margin_change": pts(gm_a - gm_b),
        "units_variance_pct": pct((b.actual_units / b.budget_units - 1) * 100),
        "revenue_bridge": {
            "volume": money(b.rev_volume),
            "mix": money(b.rev_mix),
            "price": money(b.rev_price),
        },
        "gross_profit_bridge": {
            "volume": money(b.gp_volume),
            "mix": money(b.gp_mix),
            "price": money(b.gp_price),
            "unit_cost": money(b.gp_cost),
        },
    }


def build(df: pd.DataFrame, company_name: str) -> dict:
    period = df["period"].iloc[0]
    period_label = datetime.strptime(period, "%Y-%m").strftime("%B %Y")

    locs = v.by_location(df)
    total = v.sum_bridges(list(locs.values()))
    cats = v.by_category(df)

    location_facts = []
    for name, b in sorted(locs.items(), key=lambda kv: kv[1].revenue_variance):
        f = {"location": name}
        f.update(_bridge_facts(b))
        location_facts.append(f)

    category_facts = []
    for _, r in cats.sort_values("gp_variance").iterrows():
        category_facts.append(
            {
                "category": r.category,
                "budget_revenue": money(r.budget_revenue),
                "actual_revenue": money(r.actual_revenue),
                "revenue_variance": money(r.revenue_variance),
                "gross_profit_variance": money(r.gp_variance),
                "units_variance_pct": pct(r.units_variance_pct),
                "avg_price_change_pct": pct(r.avg_price_change_pct),
                "avg_unit_cost_change_pct": pct(r.avg_unit_cost_change_pct),
                "price_effect": money(r.price_effect),
                "unit_cost_effect": money(r.cost_effect),
                "budget_gross_margin": level_pct(r.budget_gm_pct),
                "actual_gross_margin": level_pct(r.actual_gm_pct),
                "gross_margin_change": pts(r.actual_gm_pct - r.budget_gm_pct),
            }
        )

    n_loc = len(locs)
    return {
        "company": company_name,
        "period": period,
        "period_label": period_label,
        "notes": [
            "Variances are actual minus budget. Negative = unfavorable for revenue and gross profit.",
            "Bridges: volume + mix + price (+ unit_cost for gross profit) = total variance.",
            "Company bridge = sum of location bridges; mix is product mix within each location.",
        ],
        "company_totals": _bridge_facts(total),
        "counts": {
            "locations": count(n_loc),
            "locations_below_revenue_budget": count(sum(b.revenue_variance < 0 for b in locs.values())),
            "locations_below_gross_profit_budget": count(sum(b.gp_variance < 0 for b in locs.values())),
            "categories": count(len(cats)),
        },
        "locations_sorted_by_revenue_variance": location_facts,
        "categories_sorted_by_gross_profit_variance": category_facts,
    }


def flatten(facts, path: str = "") -> list[tuple[str, float, str, str]]:
    """List every numeric fact as (path, value, kind, display)."""
    out = []
    if isinstance(facts, dict):
        if {"value", "display", "kind"} <= facts.keys():
            return [(path, facts["value"], facts["kind"], facts["display"])]
        label = facts.get("location") or facts.get("category")
        for k, val in facts.items():
            sub = f"{path}.{k}" if path else k
            if label and k not in ("location", "category"):
                sub = f"{path}[{label}].{k}"
            out.extend(flatten(val, sub))
    elif isinstance(facts, list):
        for item in facts:
            out.extend(flatten(item, path))
    return out
