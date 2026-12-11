# Budget Assumptions Register

Budget planning run: 2026-12-11. Currency follows the source dataset (USD).

| Assumption | Value | Source | Rationale / limitation |
|---|---|---|---|
| Revenue model | ens_drift_ridge_gb | outputs/forecasts/selected_model.json | Selected by the documented expanding-window CV acceptance rule. |
| Base revenue budget | $7,452,182 for 2024 | outputs/forecasts/forecast_next12.csv | Equals the model point forecast; no unsupported discretionary uplift. |
| Revenue scenarios | Pessimistic $6,176,489; optimistic $8,150,308 | outputs/forecasts/forecast_next12.csv | Sums monthly empirical 80% prediction interval bounds. Coverage was weak on the six-month holdout, so bounds are indicative. |
| COGS ratio | Base 48.1%; optimistic 47.7%; pessimistic 48.5% | outputs/datasets/monthly_financials.csv, complete months | P50, P10, and P90 respectively of historical monthly cost_ratio. |
| Revenue recognition | Net Revenue and matching COGS per revenue policy | docs/revenue_policy.md | Returned and cancelled sales are already deducted under the chosen cohort policy. |
| Backtest | Forecast 2023 using data through December 2022 | Complete monthly financials | No 2023 actuals enter model fitting. This is a pseudo-budget because no approved historical budget exists. |
| Growth target adjustment | 0% | config/budget.json | No management target or independent evidence was supplied. |
| Return stress | No additional deduction | docs/revenue_policy.md | Avoids double-counting returns already excluded from Net Revenue. |
| Data limitation | Synthetic series; strong growth; holdout bias/coverage concerns | outputs/forecasts/Final_Forecast_Report.md | Forecast and scenarios are planning estimates, not approved operating commitments or statistical guarantees. |
