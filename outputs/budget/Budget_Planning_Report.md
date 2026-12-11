# Budget Planning Report (2024)

Model: ens_drift_ridge_gb. Base budget equals the forecast; no discretionary growth adjustment is applied.

## Annual scenarios

| Scenario | Revenue | COGS | Gross profit | Gross margin |
|---|---:|---:|---:|---:|
| base | USD 7,452,182 | USD 3,587,273 | USD 3,864,910 | 51.9% |
| optimistic | USD 8,150,308 | USD 3,886,426 | USD 4,263,882 | 52.3% |
| pessimistic | USD 6,176,489 | USD 2,998,217 | USD 3,178,272 | 51.5% |

## 2023 pseudo-budget backtest

Actual revenue USD 2,962,517 versus a pre-year forecast budget USD 2,617,619; variance USD 344,898 (+13.2%), achievement 113.2%.

| Quarter | Actual | Budget | Variance | Variance % | Achievement % |
|---|---:|---:|---:|---:|---:|
| Q1 | 509,793 | 508,681 | 1,111 | +0.2% | 100.2% |
| Q2 | 593,611 | 597,847 | -4,236 | -0.7% | 99.3% |
| Q3 | 777,848 | 701,711 | 76,138 | +10.9% | 110.9% |
| Q4 | 1,081,266 | 809,380 | 271,886 | +33.6% | 133.6% |

## Method and limitations

COGS ratios use the P10, P50, and P90 of complete historical monthly cost_ratio values. Optimistic and pessimistic revenue use the forecast upper and lower 80% bounds. No separate return shock is applied because the target is already policy-based Net Revenue; another deduction would double-count returns.

The forecast report notes weak holdout interval coverage and synthetic data. Treat these scenarios as planning aids, not guarantees or an approved operating budget.
