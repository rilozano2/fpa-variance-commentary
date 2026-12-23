# Ridgeback Provisions (fictional): October 2026 Budget vs. Actual

*Commentary drafted by: Claude via Claude Code CLI (claude -p). Numbers checked automatically against the source data.*

**Number check: PASSED: every number matches the source data** (37 of 37 verified)

---

**October 2026: Revenue on budget, gross profit $18K short**

Revenue of $2.01M was on budget ($427 above), but gross profit of $754K came in $18K (2.4%) below the $772K budget.

**Key drivers**
- **Beef unit cost (largest impact):** Unit cost cut gross profit by $42K, almost all of it in Beef. Beef cost per unit rose +7.0% but price rose only +3.9%. That price increase added $36K, which did not cover the $42K cost hit. Beef revenue was $18K above budget, yet its gross profit was $12K below.
- **Volume:** Units were 2.4% below budget, which cost $19K of gross profit. Westside caused most of it: its units fell 14.2%, revenue was $32K below budget and gross profit was $14K below.
- **Poultry volume:** Poultry revenue was $23K below budget on 5.9% fewer units, which cost $8.3K of gross profit. Its price and unit cost were flat, so the shortfall came from volume alone.
- **Offsets:** Price added $35K and product mix added $7.1K. Lakeview beat revenue budget by $20K and gross profit by $4.4K, mostly on volume. Prepared Foods added $4.1K.

**Margin**
Gross margin was 37.6% against a 38.5% budget, down 0.9 pts. Beef margin fell to 33.0% from 35.0%, and 7 of 8 locations missed their gross profit budget.

**Recommended actions**
- **Beef cost:** Ask purchasing whether the +7.0% Beef cost increase is a lasting supplier change or a temporary spike. Then decide whether to raise prices again or renegotiate contracts.
- **Westside:** Ask the regional lead why units fell 14.2% (local competition, staffing, or store operations?) and what the plan is to recover.
- **Poultry:** Confirm whether the 5.9% unit decline reflects lower customer demand or stock availability problems before changing the forecast.

---

## Action log

| ID | Area | Driver | GP impact | Owner | Proposed action (to confirm) | Review at | Status |
|---|---|---|---:|---|---|---|---|
| A1 | Beef | Unit cost | -$42K | Purchasing | Confirm with suppliers whether the Beef cost increase is lasting; renegotiate or reprice | November 2026 close | Open |
| A2 | Westside | Volume | -$15K | Westside store manager | Find the cause of the unit shortfall (traffic, staffing, stock) and agree a recovery plan | November 2026 close | Open |
| A3 | Downtown | Volume | -$2.1K | Downtown store manager | Find the cause of the unit shortfall (traffic, staffing, stock) and agree a recovery plan | November 2026 close | Open |

These 3 items cover $59K of the $67K in unfavorable gross profit effects (88%). Owners fill in status and result. At the next close, compare each item with the same area and driver in the new month's bridge.

![Gross profit bridge](gp_bridge.png)

![Gross profit vs. budget by location](gp_by_location.png)

## By location

| Location | Budget revenue | Actual revenue | Revenue var | Volume | Mix | Price | Budget GP | Actual GP | GP var | Unit cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Westside | $276K | $243K | -$32K | -$39K | $1.8K | $5.1K | $106K | $92K | -$14K | -$5.1K |
| Eastside | $251K | $250K | -$137 | -$4.6K | $658 | $3.8K | $97K | $94K | -$2.8K | -$5.1K |
| University | $200K | $202K | $1.1K | -$5.2K | $2.2K | $4.1K | $77K | $76K | -$1.7K | -$4.5K |
| Airport | $175K | $177K | $1.4K | -$3.9K | $2.1K | $3.2K | $68K | $66K | -$1.5K | -$4.0K |
| Riverside | $251K | $256K | $5.0K | -$1.6K | $2.0K | $4.6K | $97K | $96K | -$845 | -$5.6K |
| Downtown | $326K | $327K | $1.7K | -$5.5K | $2.3K | $4.9K | $125K | $125K | -$815 | -$6.3K |
| North Hills | $226K | $229K | $3.6K | -$2.2K | $1.5K | $4.3K | $87K | $86K | -$630 | -$4.6K |
| Lakeview | $301K | $321K | $20K | $13K | $1.2K | $5.4K | $116K | $120K | $4.4K | -$6.8K |

## By category

| Category | Revenue var | GP var | Units % | Avg price % | Unit cost % |
|---|---:|---:|---:|---:|---:|
| Beef | $18K | -$12K | -1.9% | +3.9% | +7.0% |
| Pork | -$3.8K | -$1.8K | -0.9% | -0.1% | +0.0% |
| Poultry | -$23K | -$8.3K | -5.9% | +0.1% | -0.1% |
| Prepared Foods | $8.7K | $4.1K | +3.0% | -0.2% | -0.1% |

## Number check detail

Every number in the commentary, and the source fact it matched.

| Written | Status | Matched fact |
|---|---|---|
| $18K | verified | `company_totals.gross_profit_variance` |
| $2.01M | verified | `company_totals.actual_revenue` |
| $427 | verified | `company_totals.revenue_variance` |
| $754K | verified | `company_totals.actual_gross_profit` |
| $18K | verified | `company_totals.gross_profit_variance` |
| 2.4% | verified | `company_totals.gross_profit_variance_pct` |
| $772K | verified | `company_totals.budget_gross_profit` |
| $42K | verified | `categories_sorted_by_gross_profit_variance[Beef].unit_cost_effect` |
| 7.0% | verified | `categories_sorted_by_gross_profit_variance[Beef].avg_unit_cost_change_pct` |
| 3.9% | verified | `categories_sorted_by_gross_profit_variance[Beef].avg_price_change_pct` |
| $36K | verified | `categories_sorted_by_gross_profit_variance[Beef].price_effect` |
| $42K | verified | `company_totals.gross_profit_bridge.unit_cost` |
| $18K | verified | `categories_sorted_by_gross_profit_variance[Beef].revenue_variance` |
| $12K | verified | `categories_sorted_by_gross_profit_variance[Beef].gross_profit_variance` |
| 2.4% | verified | `company_totals.gross_profit_variance_pct` |
| $19K | verified | `company_totals.gross_profit_bridge.volume` |
| 14.2% | verified | `locations_sorted_by_revenue_variance[Westside].units_variance_pct` |
| $32K | verified | `locations_sorted_by_revenue_variance[Westside].revenue_variance` |
| $14K | verified | `locations_sorted_by_revenue_variance[Westside].gross_profit_variance` |
| $23K | verified | `categories_sorted_by_gross_profit_variance[Poultry].revenue_variance` |
| 5.9% | verified | `categories_sorted_by_gross_profit_variance[Poultry].units_variance_pct` |
| $8.3K | verified | `categories_sorted_by_gross_profit_variance[Poultry].gross_profit_variance` |
| $35K | verified | `company_totals.revenue_bridge.price` |
| $7.1K | verified | `company_totals.gross_profit_bridge.mix` |
| $20K | verified | `locations_sorted_by_revenue_variance[Lakeview].revenue_variance` |
| $4.4K | verified | `locations_sorted_by_revenue_variance[Lakeview].gross_profit_variance` |
| $4.1K | verified | `categories_sorted_by_gross_profit_variance[Prepared Foods].gross_profit_variance` |
| 37.6% | verified | `company_totals.actual_gross_margin` |
| 38.5% | verified | `company_totals.budget_gross_margin` |
| 0.9 pts | verified | `company_totals.gross_margin_change` |
| 33.0% | verified | `categories_sorted_by_gross_profit_variance[Beef].actual_gross_margin` |
| 35.0% | verified | `categories_sorted_by_gross_profit_variance[Beef].budget_gross_margin` |
| 7 | verified | `counts.locations_below_gross_profit_budget` |
| 8 | verified | `counts.locations` |
| 7.0% | verified | `categories_sorted_by_gross_profit_variance[Beef].avg_unit_cost_change_pct` |
| 14.2% | verified | `locations_sorted_by_revenue_variance[Westside].units_variance_pct` |
| 5.9% | verified | `categories_sorted_by_gross_profit_variance[Poultry].units_variance_pct` |

Full tables and the action log: `variance_pack.xlsx` (also `action_log.csv`). Facts given to the AI: `facts.json`.
