"""Write the monthly report pack: Markdown report, Excel workbook, charts."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from openpyxl.styles import Font, PatternFill  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

from . import actions  # noqa: E402
from . import variance as v  # noqa: E402
from .facts import fmt_money  # noqa: E402

GOOD, BAD, NEUTRAL = "#2f7d4f", "#b03a2e", "#5b6b7a"


# ---------- charts ----------

def gp_bridge_chart(total: v.Bridge, title: str, path: Path) -> None:
    steps = [
        ("Budget GP", total.budget_gp, "total"),
        ("Volume", total.gp_volume, "step"),
        ("Mix", total.gp_mix, "step"),
        ("Price", total.gp_price, "step"),
        ("Unit cost", total.gp_cost, "step"),
        ("Actual GP", total.actual_gp, "total"),
    ]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    running = 0.0
    for i, (label, val, kind) in enumerate(steps):
        if kind == "total":
            ax.bar(i, val, color=NEUTRAL, width=0.6)
            running = val
            ax.text(i, val, fmt_money(val), ha="center", va="bottom", fontsize=9)
        else:
            bottom = running if val >= 0 else running + val
            ax.bar(i, abs(val), bottom=bottom, color=GOOD if val >= 0 else BAD, width=0.6)
            ax.text(i, bottom + abs(val), fmt_money(val), ha="center", va="bottom", fontsize=9)
            running += val
    lo = min(total.budget_gp, total.actual_gp)
    ax.set_ylim(lo - 120_000, max(total.budget_gp, total.actual_gp) + 60_000)
    ax.set_xticks(range(len(steps)), [s[0] for s in steps])
    ax.yaxis.set_major_formatter(lambda x, _: fmt_money(x))
    ax.set_title(title, loc="left", fontsize=11)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def location_chart(locs: dict[str, v.Bridge], path: Path) -> None:
    items = sorted(locs.items(), key=lambda kv: kv[1].gp_variance)
    names = [k for k, _ in items]
    vals = [b.gp_variance for _, b in items]
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    ax.barh(names, vals, color=[GOOD if x >= 0 else BAD for x in vals])
    for i, x in enumerate(vals):
        ax.text(x, i, f" {fmt_money(x)} ", va="center", ha="left" if x >= 0 else "right", fontsize=9)
    ax.axvline(0, color="#999", lw=0.8)
    ax.xaxis.set_major_formatter(lambda x, _: fmt_money(x))
    lim = max(abs(min(vals)), abs(max(vals))) * 1.35
    ax.set_xlim(-lim, lim)
    ax.set_title("Gross profit vs. budget by location", loc="left", fontsize=11)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---------- tables ----------

def location_table(locs: dict[str, v.Bridge]) -> pd.DataFrame:
    rows = []
    for name, b in locs.items():
        rows.append(
            {
                "Location": name,
                "Budget revenue": b.budget_revenue,
                "Actual revenue": b.actual_revenue,
                "Revenue var": b.revenue_variance,
                "Volume": b.rev_volume,
                "Mix": b.rev_mix,
                "Price": b.rev_price,
                "Budget GP": b.budget_gp,
                "Actual GP": b.actual_gp,
                "GP var": b.gp_variance,
                "Unit cost": b.gp_cost,
            }
        )
    return pd.DataFrame(rows).sort_values("GP var")


def _md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] + ["---:"] * (len(cols) - 1)) + "|"]
    for _, r in df.iterrows():
        cells = [str(r[cols[0]])]
        for c in cols[1:]:
            x = r[c]
            cells.append(f"{x:+.1f}%" if "%" in c else fmt_money(x))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def write_excel(df: pd.DataFrame, locs, cats: pd.DataFrame, path: Path,
                action_log: pd.DataFrame | None = None) -> None:
    loc_df = location_table(locs)
    cat_df = cats.rename(columns=lambda c: c.replace("_", " ").capitalize())
    with pd.ExcelWriter(path, engine="openpyxl") as xl:
        if action_log is not None:
            action_log.to_excel(xl, sheet_name="Action log", index=False)
        loc_df.to_excel(xl, sheet_name="By location", index=False)
        cat_df.to_excel(xl, sheet_name="By category", index=False)
        df.to_excel(xl, sheet_name="Detail", index=False)
        for ws in xl.book.worksheets:
            ws.freeze_panes = "B2"
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="1F3A5F")
            for col in range(1, ws.max_column + 1):
                header = str(ws.cell(1, col).value).lower()
                ws.column_dimensions[get_column_letter(col)].width = max(12, len(header) + 2)
                fmt = None
                if "pct" in header:
                    fmt = '0.0"%"'
                elif any(k in header for k in ("revenue", "gp", "var", "volume", "mix",
                                                "price", "cost", "effect", "cogs")):
                    fmt = '#,##0;[Red](#,##0)'
                if ws.title == "Action log":
                    fmt = '#,##0;[Red](#,##0)' if header == "gp impact" else None
                    ws.column_dimensions[get_column_letter(col)].width = (
                        70 if header.startswith("proposed") else max(14, len(header) + 2))
                if fmt and "units" not in header:
                    for row in range(2, ws.max_row + 1):
                        ws.cell(row, col).number_format = fmt


# ---------- report ----------

def write_pack(df: pd.DataFrame, facts: dict, commentary: str, checks, summary: dict,
               backend: str, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    locs = v.by_location(df)
    total = v.sum_bridges(list(locs.values()))
    cats = v.by_category(df)

    (out / "facts.json").write_text(json.dumps(facts, indent=2))
    (out / "commentary.md").write_text(commentary + "\n")
    (out / "validation.json").write_text(json.dumps(
        {"summary": summary, "checks": [c.__dict__ for c in checks]}, indent=2))
    gp_bridge_chart(total, f"Gross profit bridge, {facts['period_label']}", out / "gp_bridge.png")
    location_chart(locs, out / "gp_by_location.png")
    log, coverage = actions.build(df)
    log.to_csv(out / "action_log.csv", index=False)
    write_excel(df, locs, cats, out / "variance_pack.xlsx", log)

    n_flag = len(summary["unverified"]) + len(summary["check_label"])
    status = ("PASSED: every number matches the source data" if summary["passed"]
              else f"REVIEW NEEDED: {n_flag} number(s) flagged")
    label = {"verified": "verified", "unverified": "**NOT FOUND**", "check label": "**CHECK LABEL**"}
    check_rows = "\n".join(
        f"| {c.text} | {label[c.status]} | "
        f"{('`' + c.matched_fact + '`') if c.matched_fact else ''} |"
        for c in checks
    )
    cat_view = cats[["category", "revenue_variance", "gp_variance", "units_variance_pct",
                     "avg_price_change_pct", "avg_unit_cost_change_pct"]].rename(columns={
        "category": "Category", "revenue_variance": "Revenue var", "gp_variance": "GP var",
        "units_variance_pct": "Units %", "avg_price_change_pct": "Avg price %",
        "avg_unit_cost_change_pct": "Unit cost %"})

    md = f"""# {facts['company']}: {facts['period_label']} Budget vs. Actual

*Commentary drafted by: {backend}. Numbers checked automatically against the source data.*

**Number check: {status}** ({summary['verified']} of {summary['numbers_checked']} verified)

---

{commentary}

---

## Action log

{actions.markdown(log, coverage)}

![Gross profit bridge](gp_bridge.png)

![Gross profit vs. budget by location](gp_by_location.png)

## By location

{_md_table(location_table(locs))}

## By category

{_md_table(cat_view)}

## Number check detail

Every number in the commentary, and the source fact it matched.

| Written | Status | Matched fact |
|---|---|---|
{check_rows}

Full tables and the action log: `variance_pack.xlsx` (also `action_log.csv`). Facts given to the AI: `facts.json`.
"""
    path = out / "report.md"
    path.write_text(md)
    return path
