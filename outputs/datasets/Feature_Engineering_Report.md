# Feature Engineering Report (2026-12-11)

- Window: 2019-02 -> 2023-12 (59 months)
- Holdout: 2023-07, 2023-08, 2023-09, 2023-10, 2023-11, 2023-12
- Usable rows: {'compact': 56, 'full_no_ops': 46, 'full': 46} (train/CV: {'compact': 50, 'full_no_ops': 40, 'full': 40})

## Findings

- Usable monthly rows: compact=56, full=46 (train/CV only: 50 / 40) -> small sample: prefer regularized/simple models and compare against the weekly model.
- Full feature set has only 46 usable months (< 48 threshold from Roadmap 6.2) -> weekly modeling is justified.
- Weekly dataset: 256 complete weeks, 243 usable -> ~5.3x more observations than monthly.
- Log-growth autocorrelation: significant lags = none (95% band +/-0.26); lag-1 = -0.20, lag-12 = 0.09.
- Monthly log growth: mean 8.5%/month, std 13.1 pp -> modeling log growth (stationary) is more promising than modeling the level.
- Features most related to log growth: days_in_month (+0.60), log_diff_lag1 (-0.52), mom_lag1 (-0.52), lag1_to_ma3 (-0.48), momentum3 (-0.40).
- days_in_month correlates +0.51 with monthly log growth -> month length drives a large part of month-to-month swings (e.g. February); try the per-day target (y_per_day) and multiply back by days_in_month.
- 100% of holdout months exceed the max Net Revenue seen in train/CV ($212,744); holdout max = $423,896 -> tree models cannot extrapolate; model log-growth/detrended target or use linear/TS models alongside.
