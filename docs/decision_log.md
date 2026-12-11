# Decision Log


## Phase 4 - EDA (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Valid modeling months | 2019-02 -> 2023-12 (59 months) | Partial months excluded: ['2019-01', '2024-01'] |
| Null created_at | Exclude from time series; keep for non-time analysis | 4,405 items, unrecoverable |
| Outliers | Keep all high-price items | They are real products; check top_sale_price_items.csv |
| Date basis (recommendation for Phase 5.0) | Created date as the revenue date basis | delivered_at exists for only 29% of items; 13% of delivered items cross a month boundary; Created gives full coverage and no recency truncation. Final sign-off in docs/revenue_policy.md. |
| COGS budgeting (for Phase 8) | Budget COGS with a stable cost ratio, validated by category mix | Monthly margin std = 0.30 pp |

## Phase 5 - Financial Analysis (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Net Revenue definition | Gross - Cancelled - Returned (Returned in original created month) | docs/revenue_policy.md v1.0 |
| Customer metrics | Active customer = at least one net (non-cancelled, non-returned) item in the month | Consistent with Net Revenue |
| Growth reporting | YoY/CAGR on full years only (2019 has 11 months in window) | Avoid partial-year distortion |

## Phase 6 - Feature Engineering (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Datasets | monthly_revenue/financials keep ALL months with is_complete flag; ML tables use complete months only | Dashboard can show partial months distinctly; models can never see them |
| Leakage control | Features for t use data up to t-1 only; verified by perturbation test inside the script | Roadmap 6.4; test will be reused in tests/ (Phase 10) |
| Target variants | target_net_revenue (level), y_log, y_log_diff1 (log growth), y_per_day (calendar-adjusted) | Series is exponential-like; log/growth targets are stationary |
| Feature sets | calendar_only / compact / full_no_ops / full (monthly) + weekly set | Only 46 usable months with the full set |
| Holdout | Last 6 complete months (2023-07 -> 2023-12); weekly: last 26 weeks | Roadmap 7.1; evaluate once |
| Scaling/encoding | Not applied here; fit inside each CV fold | Prevents leakage from scaler statistics |
| Category mix features | Only selection-free summaries (HHI, top-3 share) of the previous month | Choosing 'top-N categories' on full data would leak |

**Information-timing caveat:** under the cohort basis, Net Revenue of month t-1 is only final after returns/cancellations settle (returns arrive a median 5.4 days, P95 8.5 days after creation). In production, lag-1 features must be taken after that settlement (~10 days into month t). The synthetic snapshot has final statuses, so this does not affect the current results.

## Phase 7 - Validation & Baselines (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Validation | Expanding window, min_train=24, multi-step horizon up to 12, step=1 | Budget needs multi-step forecasts; one-step accuracy alone would be misleading |
| Holdout | 2023-07 -> 2023-12 not used in this script | Roadmap 7.1: evaluate once at the end |
| Acceptance rule | A model is accepted only if, on the CV, it beats the best baseline MAPE by >=10% (relative) AND wins in >=60% of folds for both h1-6 and h1-12, and its |Bias_%| is not worse than the baseline's by more than 2 pp. Otherwise choose the simplest baseline. | Roadmap 7.2 |

## Phase 7 - Model selection (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Candidates | direct_ridge, direct_lasso, direct_rf, direct_gb, direct_xgb, rec_ridge, rec_gb, arima_cal, sarima_cal + declared ensembles | Roadmap 7.3 (conservative settings, small data) |
| Modeling target | log(revenue per day), forecast average monthly log growth (direct, pooled over horizons) | Removes month-length effect and avoids level extrapolation |
| Not used | Prophet, LightGBM | Optional in Roadmap; ~50 monthly points do not justify them |
| Selected model | ens_drift_ridge_gb | Passed the acceptance rule; lowest CV MAPE at h1-12 among accepted candidates. |

## Phase 7 - Model selection (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Candidates | direct_ridge, direct_lasso, direct_rf, direct_gb, direct_xgb, rec_ridge, rec_gb, arima_cal, sarima_cal + declared ensembles | Roadmap 7.3 (conservative settings, small data) |
| Modeling target | log(revenue per day), forecast average monthly log growth (direct, pooled over horizons) | Removes month-length effect and avoids level extrapolation |
| Not used | Prophet, LightGBM | Optional in Roadmap; ~50 monthly points do not justify them |
| Selected model | ens_drift_ridge_gb | Passed the acceptance rule; lowest CV MAPE at h1-12 among accepted candidates. |

## Phase 7 - Validation & Baselines (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Validation | Expanding window, min_train=24, multi-step horizon up to 12, step=1 | Budget needs multi-step forecasts; one-step accuracy alone would be misleading |
| Holdout | 2023-07 -> 2023-12 not used in this script | Roadmap 7.1: evaluate once at the end |
| Acceptance rule | A model is accepted only if, on the CV, it beats the best baseline MAPE by >=10% (relative) AND wins in >=60% of folds for both h1-6 and h1-12, and its |Bias_%| is not worse than the baseline's by more than 2 pp. Otherwise choose the simplest baseline. | Roadmap 7.2 |

## Phase 7 - Model selection (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Candidates | direct_ridge, direct_lasso, direct_rf, direct_gb, direct_xgb, rec_ridge, rec_gb, arima_cal, sarima_cal + declared ensembles | Roadmap 7.3 (conservative settings, small data) |
| Modeling target | log(revenue per day), forecast average monthly log growth (direct, pooled over horizons) | Removes month-length effect and avoids level extrapolation |
| Not used | Prophet, LightGBM | Optional in Roadmap; ~50 monthly points do not justify them |
| Selected model | ens_drift_ridge_gb | Passed the acceptance rule; lowest CV MAPE at h1-12 among accepted candidates. |

## Phase 7 - Final forecast (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Holdout | Scored once: ens_drift_ridge_gb, drift_log12_cal, naive_cal (locked in holdout_lock.json) | Roadmap 7.1 |
| Final model | ens_drift_ridge_gb, refit on all 59 months | Selected by CV acceptance rule |
| Intervals | Empirical quantiles of the model's CV log-errors by horizon; sums via fold-level actual/forecast ratios | No distributional assumption; small samples -> indicative |

## Phase 8 - Budget planning (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Budget year | 2024; base equals forecast with no discretionary uplift | No approved growth target supplied |
| Scenarios | Forecast 80% revenue bounds and historical COGS ratio P10/P50/P90 | Evidence-based inputs |
| Backtest | 2023 forecast using prior data only | No historical approved budget exists |
| Return stress | No added deduction | Target is already Net Revenue; avoids double-counting |

## Phase 8 - Budget planning (2026-12-11)

| Topic | Decision | Reason |
|---|---|---|
| Budget year | 2024; base equals forecast with no discretionary uplift | No approved growth target supplied |
| Scenarios | Forecast 80% revenue bounds and historical COGS ratio P10/P50/P90 | Evidence-based inputs |
| Backtest | 2023 forecast using prior data only | No historical approved budget exists |
| Return stress | No added deduction | Target is already Net Revenue; avoids double-counting |
