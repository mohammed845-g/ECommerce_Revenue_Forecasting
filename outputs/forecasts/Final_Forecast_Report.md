# Final Forecast Report (2026-12-11)

Model: ens_drift_ridge_gb (benchmark drift_log12_cal)

## Holdout

| model | MAE | RMSE | MAPE | sMAPE | Bias % |
|---|---|---|---|---|---|
| ens_drift_ridge_gb | 49,001 | 63,079 | 14.1 | 15.7 | -15.8 |
| drift_log12_cal | 49,264 | 62,786 | 14.2 | 15.8 | -15.9 |
| naive_cal | 92,381 | 110,420 | 27.3 | 33.0 | -29.8 |

## Next 12 months

| Month | Forecast | 80% low | 80% high |
|---|---|---|---|
| 2024-01 | 452,405 | 407,833 | 485,049 |
| 2024-02 | 440,760 | 394,922 | 472,636 |
| 2024-03 | 498,808 | 446,245 | 534,882 |
| 2024-04 | 512,858 | 452,518 | 549,948 |
| 2024-05 | 562,446 | 485,746 | 604,578 |
| 2024-06 | 577,865 | 499,062 | 622,207 |
| 2024-07 | 634,874 | 548,297 | 685,402 |
| 2024-08 | 675,406 | 571,650 | 735,004 |
| 2024-09 | 695,440 | 557,555 | 761,976 |
| 2024-10 | 763,113 | 583,304 | 845,227 |
| 2024-11 | 782,688 | 590,308 | 885,061 |
| 2024-12 | 855,520 | 639,050 | 968,339 |

## Findings

- Holdout (2023-07 -> 2023-12): ens_drift_ridge_gb MAPE 14.1%, Bias -15.8%; benchmark drift_log12_cal MAPE 14.2% -> +1% relative.
- Holdout is ONE origin of 6 months (strong-growth period, all above training maximum): treat it as a sanity check, not as proof of superiority.
- WARNING: holdout MAPE (14.1%) is >2x the CV MAPE at h1-6 (6.2%) -> possible regime change/overfit.
- Interval calibration check: CV-based 80% / 90% bands covered 17% / 33% of the 6 holdout months (nominal 80% / 90%) -> bands look too narrow.
- Next-12-month Net Revenue forecast (2024-01 -> 2024-12): $7,452,182 (80% band $6,148,214 - $8,127,679), +152% vs 2023 actual ($2,962,517).
- Historic full-year growth: 2021: +93%, 2022: +72%, 2023: +103%.
- Forecast month-by-month YoY vs the same month of 2023 ranges +102% to +186% (Dec-2024 vs Dec-2023: +102%) -> the model assumes roughly the same pace as recent years, i.e. another doubling.
- The headline +152% annual growth is mostly CARRY-OVER: the last-3-month run-rate annualised is $4,301,558; the 2024 forecast is +73% above that run-rate. Budget scenarios must stress this momentum assumption (growth in a synthetic series can stop abruptly).
- Intervals come from the model's own CV log-errors (pooled over neighbouring horizons); sums use fold-level ratios of actual/forecast, so annual bands rest on only 18 overlapping folds -> indicative, not statistical guarantees.
