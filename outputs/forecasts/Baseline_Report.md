# Baseline & CV Report (2026-12-11)

CV months: 2019-02 -> 2023-06 (53) | min_train 24 | horizon 12

## Benchmark

| Group | Best baseline | MAPE % | MAE | Bias % | Folds |
|---|---|---|---|---|---|
| h1 | drift_log12_cal | 5.17 | 5,040 | 0.18 | 29 |
| h1-3 | drift_log12_cal | 5.68 | 5,453 | 0.9 | 27 |
| h1-6 | drift_log12_cal | 7.26 | 7,157 | 1.27 | 24 |
| h1-12 | drift_log12_cal | 11.05 | 11,211 | 2.69 | 18 |

## Findings

- Best baseline for h1-6: drift_log12_cal (MAPE 7.3%, Bias +1.3%, fold-MAPE std 6.2) -> the bar for ML/TS models.
- Best baseline for h1-12: drift_log12_cal (MAPE 11.1%, Bias +2.7%, fold-MAPE std 9.9) -> the bar for ML/TS models.
- Calendar (per-day) adjustment of naive: MAPE +24% better at h1 and +3% at h1-6 -> keep it (month length matters most for short horizons).
- Calendar (per-day) adjustment of drift_log12: MAPE +38% better at h1 and +19% at h1-6 -> keep it (month length matters most for short horizons).
- Plain seasonal naive MAPE 44% vs growth-scaled 18% -> with ~2x annual growth, last year's value alone is a poor benchmark; the growth-aware version is the fair seasonal baseline.
- Under-forecasting baselines (Bias<0): holt_log, holt_log_cal, hw_log, hw_log_cal, ma3, ma6, naive, naive_cal, snaive; over-forecasting: drift_log12, drift_log12_cal, snaive_growth, snaive_growth_cal (relevant for budget prudence).

## Acceptance rule

A model is accepted only if, on the CV, it beats the best baseline MAPE by >=10% (relative) AND wins in >=60% of folds for both h1-6 and h1-12, and its |Bias_%| is not worse than the baseline's by more than 2 pp. Otherwise choose the simplest baseline.
