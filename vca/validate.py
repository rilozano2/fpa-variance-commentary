"""Check every number in the commentary against the facts payload.

Each number the AI wrote is parsed (with its unit: $, %, pts, plain),
then matched against the facts allowed for that unit. Rounding is allowed
only to the precision the number is written in: "$85K" must be within
$500 of a real fact, "4.2%" within 0.05 points, "4%" within 0.5 points.

Anything that does not match is flagged as UNVERIFIED for analyst review.

It also checks attribution: when a sentence names a location or category,
the number must belong to that location or category (or to company
totals). A real number pinned on the wrong store is flagged CHECK LABEL.

What this does NOT catch (by design, review still matters):
  * a wrong direction word ("beat" instead of "missed")
  * a sentence that names two stores and swaps their numbers
  * reasoning or causes that are not in the data
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .facts import flatten

NUMBER = re.compile(
    r"(?<![A-Za-z0-9.])"                 # not part of a word, code or decimal
    r"(?P<dollar>\$)?"
    r"(?P<num>\d{1,3}(?:,\d{3})+|\d+)"
    r"(?:\.(?P<dec>\d+))?"
    r"(?:\s?(?P<suffix>K|M|B|million|thousand|billion)\b)?"
    r"(?P<unit>\s?%|\s?(?:percentage points|pts|points|pp)\b)?"
)

SCALE = {None: 1, "K": 1e3, "thousand": 1e3, "M": 1e6, "million": 1e6, "B": 1e9, "billion": 1e9}

# which fact kinds a written number may be checked against
COMPATIBLE = {
    "currency": {"currency"},
    "pct": {"pct"},
    "pts": {"pts"},
    "plain": {"units", "count"},
}


SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


@dataclass
class Check:
    text: str
    value: float
    kind: str
    tolerance: float
    status: str                      # verified | unverified | check label
    matched_fact: str | None = None
    sentence: str = ""

    @property
    def verified(self) -> bool:
        return self.status == "verified"


def sentences(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:\d+\.|[-*+])\s+", "", line)  # list markers
        out.extend(s for s in SENTENCE_END.split(line) if s.strip())
    return out


def parse(text: str) -> list[tuple[str, float, str, float, str]]:
    """Return (written text, value, kind, tolerance, sentence) for each number."""
    found = []
    for line in sentences(text):
        for m in NUMBER.finditer(line):
            raw = m.group(0).strip()
            num = m.group("num").replace(",", "")
            dec = m.group("dec")
            scale = SCALE[m.group("suffix")]
            unit = (m.group("unit") or "").strip()

            value = float(f"{num}.{dec}" if dec else num) * scale

            if m.group("dollar"):
                kind = "currency"
            elif unit == "%":
                kind = "pct"
            elif unit:
                kind = "pts"
            else:
                kind = "plain"

            # skip years and other plain integers that are not data
            if kind == "plain" and not dec and 1900 <= value <= 2100:
                continue

            # precision = the place value of the last digit written
            if dec:
                precision = 10 ** -len(dec) * scale
            elif m.group("suffix"):
                precision = scale
            elif kind in ("currency", "plain") and value >= 1000:
                zeros = len(num) - len(num.rstrip("0"))
                precision = 10 ** min(zeros, 3)
            else:
                precision = 1
            found.append((raw, value, kind, precision / 2, line))
    return found


def _entity(path: str) -> str | None:
    m = re.search(r"\[(.+?)\]", path)
    return m.group(1) if m else None


def validate(commentary: str, facts: dict) -> list[Check]:
    allowed = flatten(facts)
    entities = {e for e in (_entity(p) for p, *_ in allowed) if e}
    checks = []
    for raw, value, kind, tol, sentence in parse(commentary):
        candidates = [
            path for path, fact_value, fact_kind, _ in allowed
            if fact_kind in COMPATIBLE[kind] and abs(abs(fact_value) - value) <= tol + 1e-9
        ]
        named = {e for e in entities if re.search(rf"\b{re.escape(e)}\b", sentence)}
        if not candidates:
            status, match = "unverified", None
        elif not named:
            # no store or category named: any matching fact will do, company first
            match = min(candidates, key=lambda p: _entity(p) is not None)
            status = "verified"
        else:
            fitting = [p for p in candidates if _entity(p) in named or _entity(p) is None]
            # prefer a fact for the named store/category over a company total
            fitting.sort(key=lambda p: _entity(p) not in named)
            status = "verified" if fitting else "check label"
            match = fitting[0] if fitting else candidates[0]
        checks.append(Check(raw, value, kind, tol, status, match, sentence))
    return checks


def summary(checks: list[Check]) -> dict:
    bad = [c for c in checks if c.status == "unverified"]
    label = [c for c in checks if c.status == "check label"]
    return {
        "numbers_checked": len(checks),
        "verified": len(checks) - len(bad) - len(label),
        "unverified": [c.text for c in bad],
        "check_label": [c.text for c in label],
        "passed": not bad and not label,
    }
