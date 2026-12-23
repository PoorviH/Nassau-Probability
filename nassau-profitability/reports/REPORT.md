# Product Line Profitability & Margin Performance Analysis: Nassau Candy Distributor

## 1. Objective
Sales volume alone can hide weak products. This study identifies which product lines and divisions truly drive gross profit, where margin is at risk, and how dependent Nassau Candy is on a few products.

## 2. Data and cleaning
- 10,194 order lines, 15 products, 3 divisions (Chocolate, Sugar, Other), 4 regions, 59 states/provinces, orders dated 2 Jan 2024 to 31 Dec 2025.
- Checks run: missing values, non-positive sales/units, negative cost, duplicate Row IDs, and the identity `Gross Profit = Sales - Cost` (1-cent tolerance). **No rows failed any check, so 0 rows were removed.** Labels were standardised (e.g. `Wonka Bar -Scrumdiddlyumptious` becomes `Wonka Bar - Scrumdiddlyumptious`).
- **Data-quality flags to disclose:**
  1. Order ID prefixes carry years 2021-2024 while Order Date spans 2024-2025.
  2. Ship Date is 900-1,640 days after Order Date (2026 dates), so shipping-lead-time analysis is not reliable. It is out of scope here.
  3. Every product has exactly one price per unit and one cost per unit, so **margin is constant per product** (see section 4.5).

## 3. Method
Per product: gross margin % = GP / Sales; profit per unit = GP / Units; revenue and profit contribution = share of company totals; margin volatility = std-dev of monthly margin. Products are segmented on two thresholds (defaults: margin 60%, revenue share 0.5%, both adjustable in the dashboard). Pareto and a Herfindahl-Hirschman Index (HHI) measure concentration. Code: `src/metrics.py`, `run_analysis.py`.

## 4. Findings

### 4.1 Headline numbers
Revenue $141,784 | gross profit $93,443 | gross margin 65.9% | 38,654 units | $2.42 profit/unit.

### 4.2 Product profitability
![Product leaderboard](figures/01_product_leaderboard.png)

- Five Wonka bars generate **$88,825 (95%) of profit**. Nutty Crunch Surprise has the best bar margin (71.4%); Milk Chocolate the lowest (64.9%) but the most units (8,267).
- **Scrumdiddlyumptious** is the top profit earner ($19,358, 69.4% margin). Triple Dazzle Caramel has the highest revenue ($28,485) but a lower margin (65.3%).
- **Lickable Wallpaper** is the 6th-largest product: 5.5% of revenue but 4.2% of profit at a 50% margin. It earns $10.00 per unit, the highest among material products, so it is a pricing opportunity, not a loss-maker.
- **Kazookles** is the clear margin risk: price $3.25 vs cost $3.00 gives a **7.7% margin** and $0.25 profit per unit. It brings in 0.85% of revenue but only 0.10% of profit.
- Several tiny Sugar products (Fun Dip 40%, Nerds and SweeTARTS 46.7%) are below 50% margin but sell only 3-41 units each.

![Margin vs revenue](figures/02_margin_vs_revenue.png)

### 4.3 Division performance
![Division shares](figures/03_division_shares.png)

| Division | Revenue share | Profit share | Gross margin | Profit/unit |
|---|---|---|---|---|
| Chocolate | 92.9% | 95.1% | 67.4% | $2.38 |
| Other | 6.8% | 4.6% | **44.8%** | $3.49 |
| Sugar | 0.3% | 0.3% | 66.6% | $2.08 |

Chocolate is financially efficient (profit share above revenue share). **Other** has a structural margin gap: it earns the highest profit per unit but a 22-point lower margin, dragged down by Kazookles (7.7%) and Wonka Gum (52%) and Lickable Wallpaper (50%). Sugar has healthy margin but is commercially negligible: 7 products, 137 units.

### 4.4 Concentration and dependency
![Pareto](figures/05_pareto_profit.png)

- **5 of 15 products (33%)** deliver 80% of both revenue and profit; the same five bars. Profit HHI = 1,831 (moderately concentrated).
- The real dependency is at the *division* level: Chocolate = 95% of profit.
- Geographically, 16 of 59 states deliver 80% of profit; California alone is ~20% and the top three states (CA, NY, TX) ~40%.

### 4.5 Cost-structure diagnostics
![Cost vs sales](figures/04_cost_vs_sales.png)

Points on or near the break-even diagonal are cost-heavy. Kazookles (cost = 92% of price) is the outlier; Lickable Wallpaper and Wonka Gum (cost 48-50% of price) sit mid-way; the chocolate bars sit well below the line (cost 29-35% of price).

**Margin volatility is zero for every product** because price and cost never change in the data. The portfolio margin varies only 64.5% to 66.7% month to month (std 0.53 pp), and that movement is entirely product-mix effect.

![Monthly margin](figures/06_monthly_margin.png)

**Geography and shipping do not change margin.** Margin ranges only 65.5-66.4% across regions and 65.7-66.1% across ship modes. Profitability is a *product* story, not a regional or logistics one.

## 5. Recommendations
| Priority | Product / area | Action | Estimated impact (from this dataset) |
|---|---|---|---|
| 1 | Kazookles | Reprice and/or renegotiate cost with The Other Factory; discontinue if the margin cannot reach about 50% | Reaching 50% margin at current volume adds about $510 GP (+0.55%) |
| 2 | Lickable Wallpaper | Test a price increase; cost is 50% of price | A 10% price rise with no volume loss adds about $786 GP (+0.84%) |
| 3 | Fun Dip, Nerds, SweeTARTS, Wonka Gum | Discontinuation / range-rationalisation review | Combined profit about $350, so freeing shelf and handling effort matters more than profit |
| 4 | Chocolate bars | Protect supply and promote the highest-margin bars (Nutty Crunch, Scrumdiddlyumptious) over Milk Chocolate | Each +1 pt of bar margin is about +$1,300 GP |
| 5 | Dependency | Grow Other/Sugar lines with proven margins (Everlasting Gobstopper 80%, Hair Toffee 78%) | Reduces 95% chocolate dependence |

## 6. Limitations
Gross profit only (no freight, marketing or overhead). Single price/cost per product means no price-elasticity or cost-trend analysis is possible. Two years of data. Impact estimates assume no volume change and are illustrative, not forecasts. Date anomalies noted in section 2 should be confirmed with the data owner.

## 7. Reproducibility
`pip install -r requirements.txt`, then `python run_analysis.py` (tables and figures) and `streamlit run app.py` (dashboard).
