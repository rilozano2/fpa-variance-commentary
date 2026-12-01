"""Write CEO variance commentary from the facts payload.

Three backends:
  api      Anthropic API (needs ANTHROPIC_API_KEY or an `ant auth login` profile)
  cli      the Claude Code CLI (`claude -p`), uses your Claude subscription
  offline  a rule based template, no AI; used for tests and as a fallback
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess

MODEL = "claude-opus-5-5"

SYSTEM = """You are a senior FP&A analyst writing the monthly budget vs. actual \
commentary for the CEO of a multi location retailer.

Rules for numbers (these are checked automatically):
- Use ONLY numbers that appear in the FACTS JSON, copied from their "display" value.
- You may drop the +/- sign and use words instead ("$32K below budget").
- Never calculate new numbers: no sums, differences, ratios or averages of facts.
- If a point needs a number that is not in FACTS, make it without a number.
- Do not write dates or day counts.

Content:
- Start with a one sentence headline on revenue and gross profit vs. budget.
- "Key drivers": 3 to 4 bullets, largest gross profit impact first. Use the \
bridges to say whether volume, mix, price or unit cost drove each variance.
- "Margin": 1 to 2 sentences on gross margin.
- "Recommended actions": 2 to 3 bullets a CEO can act on, grounded in the facts. \
Frame causes you cannot see in the data as questions to confirm, not as facts.
- 180 to 260 words, Markdown, plain business English, no filler.
Return only the commentary."""


def _prompt(facts: dict) -> str:
    return f"FACTS:\n```json\n{json.dumps(facts, indent=2)}\n```\n\nWrite the commentary."


def write(facts: dict, backend: str = "auto") -> tuple[str, str]:
    """Return (commentary markdown, backend used)."""
    if backend == "auto":
        if os.environ.get("ANTHROPIC_API_KEY"):
            backend = "api"
        elif shutil.which("claude"):
            backend = "cli"
        else:
            backend = "offline"
    if backend == "api":
        return _api(facts), f"api ({MODEL})"
    if backend == "cli":
        return _cli(facts), "cli (claude -p)"
    if backend == "offline":
        return _offline(facts), "offline template"
    raise ValueError(f"Unknown backend: {backend}")


def _api(facts: dict) -> str:
    import anthropic

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium"},
        system=SYSTEM,
        messages=[{"role": "user", "content": _prompt(facts)}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("The model declined to write this commentary.")
    return "".join(b.text for b in response.content if b.type == "text").strip()


def _cli(facts: dict) -> str:
    result = subprocess.run(
        ["claude", "-p", "--output-format", "text"],
        input=f"{SYSTEM}\n\n{_prompt(facts)}",
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"claude CLI failed: {result.stderr.strip()[:500]}")
    return result.stdout.strip()


def _offline(facts: dict) -> str:
    """Deterministic template. Mechanical, but every number comes from FACTS."""
    t = facts["company_totals"]
    d = lambda f: f["display"].lstrip("+-")  # noqa: E731
    word = lambda f, pos, neg: pos if f["value"] >= 0 else neg  # noqa: E731

    lines = [
        f"**{facts['period_label']}:** revenue of {d(t['actual_revenue'])} was "
        f"{d(t['revenue_variance'])} {word(t['revenue_variance'], 'above', 'below')} budget, "
        f"while gross profit of {d(t['actual_gross_profit'])} was "
        f"{d(t['gross_profit_variance'])} {word(t['gross_profit_variance'], 'above', 'below')} budget.",
        "",
        "**Key drivers**",
    ]
    gp = t["gross_profit_bridge"]
    effects = sorted(gp.items(), key=lambda kv: -abs(kv[1]["value"]))
    names = {"volume": "Volume", "mix": "Product mix", "price": "Pricing", "unit_cost": "Unit cost"}
    for key, f in effects:
        lines.append(f"- {names[key]}: {d(f)} {word(f, 'favorable', 'unfavorable')} to gross profit.")
    worst = facts["locations_sorted_by_revenue_variance"][0]
    best = facts["locations_sorted_by_revenue_variance"][-1]
    lines.append(
        f"- {worst['location']} had the largest revenue shortfall ({d(worst['revenue_variance'])}); "
        f"{best['location']} had the largest gain ({d(best['revenue_variance'])})."
    )
    lines += [
        "",
        "**Margin**",
        "",
        f"Gross margin was {d(t['actual_gross_margin'])} vs. {d(t['budget_gross_margin'])} budget "
        f"({t['gross_margin_change']['display']}).",
        "",
        "**Recommended actions**",
        f"- Review the largest unfavorable driver above and the {worst['location']} result with the owners.",
    ]
    return "\n".join(lines)
