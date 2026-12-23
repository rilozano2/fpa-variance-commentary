from pathlib import Path

import pytest

from vca import facts as facts_mod
from vca import validate, variance, writer

DATA = Path(__file__).resolve().parents[1] / "data" / "budget_vs_actual_2026-10.csv"


@pytest.fixture(scope="module")
def df():
    return variance.load(DATA)


@pytest.fixture(scope="module")
def facts(df):
    return facts_mod.build(df, "Test Co")


# ---------- the math reconciles ----------

def test_revenue_bridge_reconciles_for_every_location(df):
    for loc, b in variance.by_location(df).items():
        assert b.rev_volume + b.rev_mix + b.rev_price == pytest.approx(b.revenue_variance), loc


def test_gross_profit_bridge_reconciles_for_every_location(df):
    for loc, b in variance.by_location(df).items():
        parts = b.gp_volume + b.gp_mix + b.gp_price + b.gp_cost
        assert parts == pytest.approx(b.gp_variance), loc


def test_company_total_ties_to_source(df):
    total = variance.company(df)
    assert total.actual_revenue == pytest.approx(df.actual_revenue.sum())
    assert total.budget_gp == pytest.approx(df.budget_gp.sum())


def test_categories_tie_to_company(df):
    cats = variance.by_category(df)
    total = variance.company(df)
    assert cats.revenue_variance.sum() == pytest.approx(total.revenue_variance)
    assert cats.gp_variance.sum() == pytest.approx(total.gp_variance)


def test_planted_stories_show_up(df):
    """The sample data plants a beef cost squeeze and a Westside volume miss."""
    cats = variance.by_category(df).set_index("category")
    assert cats.loc["Beef", "avg_unit_cost_change_pct"] > cats.loc["Beef", "avg_price_change_pct"]
    locs = variance.by_location(df)
    worst = min(locs, key=lambda k: locs[k].revenue_variance)
    assert worst == "Westside"
    assert locs["Westside"].rev_volume < 0


# ---------- the checker ----------

def test_offline_commentary_passes(facts):
    text, _ = writer.write(facts, "offline")
    assert validate.summary(validate.validate(text, facts))["passed"]


def test_invented_number_is_flagged(facts):
    text = "Gross profit was $18K below budget, mainly a $55K unit cost hit."
    s = validate.summary(validate.validate(text, facts))
    assert not s["passed"]
    assert s["unverified"] == ["$55K"]


def test_rounding_only_to_written_precision(facts):
    gp_var = abs(facts["company_totals"]["gross_profit_variance"]["value"])  # about 18,295
    assert validate.validate(f"${gp_var / 1000:.1f}K", facts)[0].verified       # $18.3K ok
    assert validate.validate("$18K", facts)[0].verified                          # rounds fine
    assert not validate.validate("$17K", facts)[0].verified                      # wrong
    assert not validate.validate("$18.9K", facts)[0].verified                    # too precise to be right


def test_percent_and_points(facts):
    assert validate.validate("Gross margin fell 0.9 pts to 37.6%.", facts)[0].verified
    assert not validate.summary(validate.validate("Margin fell 1.4 pts.", facts))["passed"]


def test_years_and_list_markers_are_ignored(facts):
    text = "1. In October 2026 revenue was $2.01M.\n2. FY2027 plan to follow."
    checks = validate.validate(text, facts)
    assert [c.text for c in checks] == ["$2.01M"]


def test_real_number_on_wrong_location_is_flagged(facts):
    # Westside really missed revenue by $32K; Lakeview did not.
    assert validate.validate("Westside revenue was $32K below budget.", facts)[0].verified
    wrong = validate.validate("Lakeview revenue was $32K below budget.", facts)[0]
    assert wrong.status == "check label"
    assert "[Westside]" in wrong.matched_fact


def test_company_totals_allowed_in_named_sentences(facts):
    text = "Unit cost cut gross profit by $42K, almost all of it in Beef."
    assert validate.summary(validate.validate(text, facts))["passed"]


# ---------- the action log ----------

def test_action_log_effects_tie_to_company(df):
    from vca import actions
    e = actions.effects(df).groupby("driver").impact.sum()
    total = variance.company(df)
    assert e["unit_cost"] == pytest.approx(total.gp_cost)
    assert e["price"] == pytest.approx(total.gp_price)
    assert e["volume"] == pytest.approx(total.gp_volume)
    assert e["mix"] == pytest.approx(total.gp_mix)


def test_action_log_picks_largest_unfavorable_with_owners(df):
    from vca import actions
    log, cov = actions.build(df)
    assert (log["GP impact"] < 0).all()
    assert list(log["GP impact"]) == sorted(log["GP impact"])
    assert (log.iloc[0].Area, log.iloc[0].Driver, log.iloc[0].Owner) == ("Beef", "Unit cost", "Purchasing")
    assert ("Westside", "Volume", "Westside store manager") in set(zip(log.Area, log.Driver, log.Owner))
    assert 0 < cov["covered"] <= cov["total_unfavorable"]
    assert (log["Review at"] == "November 2026 close").all()


def test_next_close_rolls_over_year():
    from vca import actions
    assert actions.next_close("2026-12") == "January 2027 close"
