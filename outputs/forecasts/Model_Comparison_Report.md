# Model Comparison Report (2026-12-11)

Benchmark: drift_log12_cal

## Acceptance

| model | MAPE_h1-6 | rel_impr_h1-6_% | win_rate_h1-6_% | Bias_h1-6_% | bias_worse_pp_h1-6 | MAPE_h1-12 | rel_impr_h1-12_% | win_rate_h1-12_% | Bias_h1-12_% | bias_worse_pp_h1-12 | ACCEPTED |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ens_drift_ridge_gb | 6.24 | 14.08 | 66.67 | 1.73 | 0.46 | 9.16 | 17.13 | 66.67 | 1.9 | -0.8 | True |
| ens_drift_ridge | 6.09 | 16.15 | 70.83 | 1.16 | -0.11 | 9.3 | 15.85 | 44.44 | -0.69 | -2.01 | False |
| direct_gb | 6.98 | 3.92 | 58.33 | 2.87 | 1.59 | 11.15 | -0.88 | 61.11 | 7.06 | 4.37 | False |
| direct_xgb | 7.03 | 3.23 | 58.33 | 2.88 | 1.61 | 11.3 | -2.26 | 72.22 | 6.61 | 3.92 | False |
| direct_rf | 6.95 | 4.35 | 54.17 | 2.48 | 1.21 | 11.35 | -2.71 | 61.11 | 6.96 | 4.27 | False |
| direct_ridge | 5.61 | 22.7 | 58.33 | 1.05 | -0.22 | 11.69 | -5.76 | 27.78 | -4.07 | 1.37 | False |
| direct_lasso | 7.04 | 3.08 | 58.33 | 1.76 | 0.49 | 13.21 | -19.54 | 50.0 | 1.51 | -1.19 | False |
| ens_drift_ridge_arima | 9.67 | -33.1 | 16.67 | 7.58 | 6.31 | 17.89 | -61.9 | 16.67 | 15.94 | 13.24 | False |
| rec_gb | 9.6 | -32.22 | 33.33 | 5.12 | 3.85 | 18.63 | -68.58 | 16.67 | 14.16 | 11.47 | False |
| rec_ridge | 13.04 | -79.57 | 16.67 | 10.58 | 9.3 | 27.66 | -150.26 | 5.56 | 26.68 | 23.99 | False |
| sarima_cal | 18.22 | -150.87 | 8.33 | 11.73 | 10.46 | 41.27 | -273.48 | 11.11 | 36.1 | 33.4 | False |
| arima_cal | 22.26 | -206.5 | 4.17 | 20.41 | 19.14 | 49.16 | -344.83 | 0.0 | 49.19 | 46.49 | False |


## Selected: ens_drift_ridge_gb

Passed the acceptance rule; lowest CV MAPE at h1-12 among accepted candidates.

## Findings

- Selected model: ens_drift_ridge_gb. Passed the acceptance rule; lowest CV MAPE at h1-12 among accepted candidates.
- Best candidate by h1-12 MAPE: ens_drift_ridge_gb (9.2% vs benchmark 11.1%; win-rate 67% of folds).
- Ridge (standardized) drivers of average monthly log growth: accel, m12, vol6.
- Gradient Boosting top features: m6, accel, m12.
