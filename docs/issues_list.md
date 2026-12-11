# Issues List - EDA (generated 2026-12-11)

| # | Severity | Area | Issue |
|---|---|---|---|
| 1 | HIGH | Month completeness | Partial months ['2019-01', '2024-01'] must be excluded from Train/Test. |
| 2 | HIGH | Revenue column | 'revenue' equals sale_price for ALL rows (incl. Cancelled/Returned) -> it is Gross Sales, not realized revenue. Net Revenue must be rebuilt in Phase 5 per the Revenue Policy. |
| 3 | MEDIUM | Missing created_at | 4,405 items (3.0%) have no created_at and it is NOT recoverable from orders.created_at -> excluded from all time-based analysis/modeling (these rows also lack shipped/delivered dates). Document the revenue gap vs. total in the Revenue Policy. |
| 4 | MEDIUM | Returns date | 448 Returned items have no returned_at -> cannot date their deduction exactly. |
| 5 | MEDIUM | Non-stationarity | Exponential-like growth -> models need log transform / differencing / trend-aware features; tree models cannot extrapolate beyond the training range. |
| 6 | LOW | Lifecycle | 1,107 Complete items have no shipped_at (likely the null created_at group). |
| 7 | LOW | Missing text | brand: 120 nulls (0.08%) -> fill 'Unknown' for brand analysis. |
| 8 | LOW | Missing text | product_name: 8 nulls (0.01%) -> fill 'Unknown' for brand analysis. |
| 9 | LOW | Tiny prices | 8 items with sale_price < $1 (min 0.02) - review. |
| 10 | INFO | Synthetic data | theLook is synthetic: item-level margins/status are generator-driven; don't over-interpret business causality. |
