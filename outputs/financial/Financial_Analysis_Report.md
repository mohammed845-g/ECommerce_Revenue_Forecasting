# Financial Analysis Report (generated 2026-12-11)

Policy: docs/revenue_policy.md v1.0 | Window: 2019-02 -> 2023-12 (59 months)

## Reconciliation

| Item | Amount |
|---|---|
| Gross Sales - all rows | $8,730,907 |
| (-) rows without created_at | $-267,749 |
| = Gross Sales - dated | $8,463,158 |
| (-) Cancelled | $-1,563,122 |
| (-) Returned | $-740,793 |
| = Net Revenue - dated | $6,159,244 |
| (-) partial months (outside modeling window) | $-317,336 |
| = Net Revenue - modeling window | $5,841,907 |
|    COGS - modeling window | $2,812,002 |
|    Gross Profit - modeling window | $3,029,906 |

## KPIs

| KPI | Value | Unit |
|---|---|---|
| Net Revenue (modeling window) | 5,841,907.50 | $ |
| Gross Profit (modeling window) | 3,029,905.67 | $ |
| Gross Margin | 51.87 | % |
| Cost Ratio (COGS / Net Revenue) | 0.48 | ratio |
| Net Revenue 2023 | 2,962,517.38 | $ |
| Revenue CAGR (full years) | 88.92 | % |
| Latest TTM Net Revenue | 2,962,517.38 | $ |
| Latest month YoY | 164.69 | % |
| Customers with net purchase (window) | 59,030.00 | count |
| Repeat customer rate | 28.24 | % |
| Avg net revenue per customer | 98.97 | $ |
| Avg order value (AOV, window) | 72.07 | $ |
| Avg items per net order | 1.21 | items |
| Cancellation rate (value) | 18.47 | % |
| Return rate (value) | 8.76 | % |
| Net-to-Gross ratio | 72.77 | % |
| Net Revenue impact of +1pp return rate | -80,282.24 | $ |

## Key Findings

- Net Revenue grew from $439,400 (2020) to $2,962,517 (2023): CAGR 89%.
- 2023: Net Revenue $2,962,517, Gross Profit $1,536,540 (51.9% margin).
- YoY growth by full year: 2021: 93%, 2022: 72%, 2023: 103% -> growth is not decelerating monotonically; avoid hard-coding a growth rate in the budget.
- Net revenue margin stable: monthly gross margin 50.6%-53.6% (std 0.46 pp).
- Net-to-Gross ratio averages 72.8% (range 63.4%-81.8%).
- Top category by Net Revenue: Outerwear & Coats (11.8%); by Gross Profit: Outerwear & Coats (12.6%). Top-5 categories = 43.5% of Net Revenue.
- Category margins range 37.5% (Clothing Sets) to 62.1% (Blazers & Jackets).
- Departments: Men margin 51.7% vs Women 52.0% - near-identical profitability.
- Brand concentration: top-10 brands = 13.9% of Net Revenue across 2,745 brands (long tail).
- High-Revenue / Low-Margin categories: Jeans (46.5%), Fashion Hoodies & Sweatshirts (48.0%), Swim (48.9%), Shorts (49.9%), Tops & Tees (44.0%), Intimates (46.8%).
- 13 of 26 categories generate 80% of Net Revenue.
- Product concentration: top 1% of products (287) = 9.7% of Net Revenue; 28,796 products sold in total.
- Category mix is stable over time (largest share std: Outerwear & Coats 3.54 pp) -> supports category-based COGS with fixed mix assumptions.
- Customer concentration is LOW: top 1% = 7.0% and top 10% = 34.4% of Net Revenue -> no key-account dependency.
- 28.2% of customers placed more than one net order; avg orders/customer = 1.37; avg net revenue/customer = $99 (median $64).
- Growth is acquisition-driven: new customers generate 68% of Net Revenue over the last 12 months (vs 96% in the first 12).
- AOV is flat-ish (-5% last-12 vs first-12 months avg, $72.4 mean) while active customers grew 19x -> revenue growth comes from customer volume, not basket value.
- Purchase frequency per month is ~1.01 orders/active customer (almost no intra-month repeat).
- Top traffic source: Search (70% of net revenue); top country: China (34%).
- Cancelled = 18.5% and Returned = 8.8% of Gross Sales; together they remove 27.2% ($2,186,317) before Net Revenue.
- Monthly rates are moderately stable (Net-to-Gross ranges 63%-82%): cancel 18.3% (std 2.72 pp), return 8.8% (std 1.35 pp) -> a constant Net-to-Gross factor is a reasonable budget input, but test the +/- range in the Pessimistic/Optimistic scenarios.
- Return rate by category ranges 7.9%-10.2% (spread 2.3 pp): highest = Suits (10.2%).
- Profit leakage: Cancelled+Returned items carry $1,134,161 of potential gross profit (27.2% of potential).
