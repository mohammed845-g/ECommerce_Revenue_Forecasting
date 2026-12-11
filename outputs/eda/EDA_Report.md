# EDA Report (generated 2026-12-11)

- Rows (items): 146,694 | Orders: 117,642 | Customers: 76,986
- Created range: 2019-01-06 -> 2024-01-21 | Complete months: 59 (2019-02 -> 2023-12)
- Partial months: 2019-01, 2024-01

## Key Findings

- sale_price skewness = 4.95 (right-skewed; use log or robust stats for price work).
- Cancelled = 18.4% and Returned = 8.8% of gross sale value; Processing+Shipped = 50.9% (not final yet).
- Top category by sales: Outerwear & Coats (11.8%). Top-5 share = 43.4%.
- Age-group avg spend ratio (max/min) = 1.04x -> weak age effect.
- Pending share is stable (51.5% earlier vs 51.5% recent) -> status is not a recency artifact; it looks like a random synthetic status assignment, not a real lifecycle.
- Strong growth: median YoY = 89% | latest complete-month YoY = 171% -> series is highly non-stationary (trend dominates).
- Seasonality: peak month = 1 (1.05x), trough = 2 (0.90x).
- Only 29.5% of items have delivered_at (Complete only) vs 54.8% shipped. Delivered-basis revenue would drop most Shipped/Processing items and create a data-maturity bias.
- Weekday effect (max/min) = 1.03x.
- Overall margin is nearly flat (std 0.30 pp) -> a single Cost Ratio (0.481) is acceptable at total level.
- Category margins differ (37.5%-62.1%) -> Mix matters; COGS should be category-based.

## Issues

See docs/issues_list.md

## Decisions

See docs/decision_log.md

## Charts

- charts/4_0_month_completeness.png
- charts/4_2_category_revenue.png
- charts/4_2_customers_age_country.png
- charts/4_2_department_revenue.png
- charts/4_2_numeric_distributions.png
- charts/4_2_sale_price_log.png
- charts/4_2_status_counts.png
- charts/4_3_age_vs_spending.png
- charts/4_3_category_vs_revenue.png
- charts/4_3_department_vs_gp.png
- charts/4_3_price_vs_cost.png
- charts/4_3_status_vs_revenue.png
- charts/4_4_brand_gross_profit.png
- charts/4_4_category_department_heatmap.png
- charts/4_4_status_mix_by_month.png
- charts/4_5_created_to_delivered_lag.png
- charts/4_5_mom_heatmap.png
- charts/4_5_monthly_revenue.png
- charts/4_5_seasonality_index.png
- charts/4_5_weekday.png
- charts/4_5_weekly_revenue.png
- charts/4_5_yearly_quarterly.png
- charts/4_6_margin_distribution.png
- charts/4_6_monthly_margin.png
