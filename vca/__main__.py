"""Command line entry point.

    python -m vca run data/budget_vs_actual_2026-10.csv --backend auto
    python -m vca check output/2026-10/commentary.md --facts output/2026-10/facts.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import facts as facts_mod
from . import validate, variance, writer

COMPANY = "Ridgeback Provisions (fictional)"


def _print_checks(checks, summary) -> None:
    for c in checks:
        if c.status == "verified":
            print(f"  ok {c.text:<12} {c.matched_fact}")
        elif c.status == "check label":
            print(f"  !! {c.text:<12} CHECK LABEL: real number, but it belongs to {c.matched_fact}")
        else:
            print(f"  !! {c.text:<12} NOT FOUND in source data")
    flagged = summary["unverified"] + summary["check_label"]
    print(f"\n{summary['verified']} of {summary['numbers_checked']} numbers verified. "
          + ("PASSED" if summary["passed"] else "REVIEW NEEDED: " + ", ".join(flagged)))


def cmd_run(args) -> int:
    from .report import write_pack

    df = variance.load(args.input)
    facts = facts_mod.build(df, COMPANY)
    print(f"Writing commentary for {facts['period_label']} ...")
    commentary, used = writer.write(facts, args.backend)
    checks = validate.validate(commentary, facts)
    summary = validate.summary(checks)
    out = Path(args.out or f"output/{facts['period']}")
    path = write_pack(df, facts, commentary, checks, summary, used, out)
    print(f"Backend: {used}\n")
    _print_checks(checks, summary)
    print(f"\nReport: {path}")
    return 0 if summary["passed"] else 2


def cmd_check(args) -> int:
    facts = json.loads(Path(args.facts).read_text())
    checks = validate.validate(Path(args.commentary).read_text(), facts)
    summary = validate.summary(checks)
    _print_checks(checks, summary)
    return 0 if summary["passed"] else 2


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="vca", description="AI variance commentary with number checks")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="build the report pack from a budget vs. actual CSV")
    r.add_argument("input")
    r.add_argument("--backend", default="auto", choices=["auto", "api", "cli", "offline"])
    r.add_argument("--out", help="output folder (default output/<period>)")
    r.set_defaults(func=cmd_run)

    c = sub.add_parser("check", help="check any commentary file against a facts.json")
    c.add_argument("commentary")
    c.add_argument("--facts", required=True)
    c.set_defaults(func=cmd_check)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
