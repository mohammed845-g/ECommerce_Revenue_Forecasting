"""
forecasting_utils.py - shared helpers for Phase 7 (metrics + rolling-origin / expanding-window CV).
Keep this file next to 04_Revenue_Forecasting.py and 05_Model_Evaluation.py (src/).

Forecaster contract:   f(train: DataFrame[y, days], future_days: np.ndarray, H: int) -> np.ndarray(H)
  train.index = PeriodIndex(M) of the training months only (no future information).
"""
import numpy as np
import pandas as pd

HORIZON_GROUPS = {"h1": (1, 1), "h1-3": (1, 3), "h1-6": (1, 6), "h1-12": (1, 12)}


def metrics(actual, pred) -> dict:
    a, p = np.asarray(actual, float), np.asarray(pred, float)
    err = p - a
    return {"MAE": np.mean(np.abs(err)),
            "RMSE": np.sqrt(np.mean(err ** 2)),
            "MAPE": np.mean(np.abs(err) / np.abs(a)) * 100,
            "sMAPE": np.mean(2 * np.abs(err) / (np.abs(a) + np.abs(p))) * 100,
            "Bias_%": err.sum() / a.sum() * 100,         # >0 = over-forecast (budget too optimistic)
            "Bias_$": err.mean()}


def expanding_origins(n_obs: int, min_train: int, step: int = 1):
    """Origin o = number of training observations. Train = [0, o), forecast starts at index o."""
    return list(range(min_train, n_obs, step))


def run_cv(df: pd.DataFrame, forecasters: dict, min_train: int, horizon: int, step: int = 1, verbose=True) -> pd.DataFrame:
    """df: index PeriodIndex(M), columns y (target) and days (days_in_month). Returns long table of forecasts."""
    n = len(df); rows = []
    origins = expanding_origins(n, min_train, step)
    for oi, o in enumerate(origins):
        train = df.iloc[:o]
        H = min(horizon, n - o)
        fdays = df["days"].iloc[o:o + H].values
        actual = df["y"].iloc[o:o + H].values
        for name, fn in forecasters.items():
            try:
                pred = np.asarray(fn(train, fdays, H), float)
                ok = True
            except Exception:                                    # model failed -> fall back to naive, flag it
                pred = np.repeat(train["y"].iloc[-1], H); ok = False
            for h in range(H):
                rows.append((name, o, str(train.index[-1]), h + 1, str(df.index[o + h]), actual[h], pred[h], ok))
        if verbose and (oi % 10 == 0 or oi == len(origins) - 1):
            print(f"  fold {oi + 1}/{len(origins)} (train through {train.index[-1]})")
    return pd.DataFrame(rows, columns=["model", "origin", "last_train_month", "h", "target_month", "actual", "pred", "fit_ok"])


def summarize_cv(pred: pd.DataFrame) -> tuple:
    """Pooled metrics + fold stability for each model and horizon group.
    Only folds with the FULL horizon group available are used (same folds for every model)."""
    pred = pred.copy()
    pred["ape"] = (pred["pred"] - pred["actual"]).abs() / pred["actual"].abs() * 100
    folds_rows, sum_rows = [], []
    ape = pred.pivot_table(index=["model", "origin"], columns="h", values="ape")
    for g, (a, b) in HORIZON_GROUPS.items():
        hs = list(range(a, b + 1))
        for model, sub in pred[pred["h"].between(a, b)].groupby("model"):
            avail = sub.groupby("origin")["h"].nunique()
            full = avail[avail == len(hs)].index
            s = sub[sub["origin"].isin(full)]
            if s.empty:
                continue
            m = metrics(s["actual"], s["pred"])
            fold_mape = ape.loc[model].loc[full, hs].mean(axis=1)
            m.update({"model": model, "group": g, "folds": len(full), "MAPE_fold_mean": fold_mape.mean(),
                      "MAPE_fold_std": fold_mape.std(), "MAPE_fold_median": fold_mape.median(),
                      "MAPE_fold_worst": fold_mape.max(), "fit_failures": int((~s["fit_ok"]).sum())})
            sum_rows.append(m)
            for o_, v in fold_mape.items():
                folds_rows.append({"model": model, "group": g, "origin": o_, "fold_MAPE": v})
    summary = pd.DataFrame(sum_rows)
    cols = ["group", "model", "folds", "MAE", "RMSE", "MAPE", "sMAPE", "Bias_%", "Bias_$", "MAPE_fold_mean", "MAPE_fold_std",
            "MAPE_fold_median", "MAPE_fold_worst", "fit_failures"]
    return summary[cols], pd.DataFrame(folds_rows)
