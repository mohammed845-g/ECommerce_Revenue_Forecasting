"""
forecasting_models.py - candidate ML / time-series forecasters for Phase 7 (shared by 05_Model_Evaluation.py and the final forecast script).

All forecasters follow the contract of forecasting_utils.run_cv:
    f(train: DataFrame[y, days] (PeriodIndex M), future_days: np.ndarray, H: int) -> np.ndarray(H)

Design (small, exponentially-growing series, ~24-53 training months):
  * Work on L = log(revenue / days_in_month)  -> removes month-length effect and makes growth additive/stationary-ish.
  * "direct_*": ONE pooled model over (origin, horizon) pairs predicting the AVERAGE monthly log growth over the next h months.
        forecast = L_T + h * g_hat(features at T, h)      -> trees/linear models never need to extrapolate levels.
  * "rec_*": one-step model of monthly log growth, applied recursively.
  * "arima_cal / sarima_cal": classical time-series on L.
  Training samples are built ONLY from the training window passed in (targets never go beyond its last month).
"""
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LassoCV, RidgeCV
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
try:
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    HAS_SM = True
except ImportError:
    HAS_SM = False
try:
    from xgboost import XGBRegressor
    HAS_XGB = True
except ImportError:
    HAS_XGB = False

DIRECT_FEATURES = ["m1", "m3", "m6", "m12", "accel", "vol6", "h", "sin_target_over_h", "cos_target_over_h", "sin_origin_over_h", "cos_origin_over_h"]
REC_FEATURES = ["g_1", "g_2", "g_3", "m3", "m6", "m12", "sin_month", "cos_month"]
MIN_T = 3          # earliest origin index used for building training samples
MAX_H = 12


# ----------------------------- estimators (conservative on purpose) ---------------------------- #
def est_ridge():
    return make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 15), cv=TimeSeriesSplit(4)))


def est_lasso():
    return make_pipeline(StandardScaler(), LassoCV(alphas=np.logspace(-5, -1, 30), cv=TimeSeriesSplit(4), max_iter=50000, random_state=0))


def est_rf():
    return RandomForestRegressor(n_estimators=200, max_depth=3, min_samples_leaf=8, max_features=0.7, random_state=42, n_jobs=-1)


def est_gb():
    return GradientBoostingRegressor(n_estimators=150, learning_rate=0.03, max_depth=2, subsample=0.7, min_samples_leaf=8, random_state=42)


def est_xgb():
    return XGBRegressor(n_estimators=150, max_depth=2, learning_rate=0.03, subsample=0.7, colsample_bytree=0.8, min_child_weight=5,
                        reg_lambda=5.0, random_state=42, n_jobs=1, verbosity=0)


ESTIMATORS = {"ridge": est_ridge, "lasso": est_lasso, "rf": est_rf, "gb": est_gb}
if HAS_XGB:
    ESTIMATORS["xgb"] = est_xgb


# ----------------------------- feature helpers ---------------------------- #
def _mk(L, T, k):
    kk = min(k, T)
    return (L[T] - L[T - kk]) / kk if kk > 0 else 0.0


def _sc(m):
    return np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)


def _direct_row(L, T, h, mo_o):
    d = np.diff(L[max(0, T - 6):T + 1]); vol = d.std() if len(d) > 1 else 0.0
    m3, m12 = _mk(L, T, 3), _mk(L, T, 12)
    mo_t = ((mo_o - 1 + h) % 12) + 1
    so, co = _sc(mo_o); st, ct = _sc(mo_t)
    return [_mk(L, T, 1), m3, _mk(L, T, 6), m12, m3 - m12, vol, h, st / h, ct / h, so / h, co / h]


def direct_samples(L, months):
    X, y = [], []
    n = len(L)
    for T in range(MIN_T, n - 1):
        for h in range(1, min(n - T, MAX_H + 1)):             # T + h <= n - 1  (inside the training window)
            X.append(_direct_row(L, T, h, months[T])); y.append((L[T + h] - L[T]) / h)
    return np.array(X), np.array(y)


def _rec_row(L, mo_t):
    T = len(L) - 1
    s, c = _sc(mo_t)
    return [L[T] - L[T - 1], L[T - 1] - L[T - 2], L[T - 2] - L[T - 3], _mk(L, T, 3), _mk(L, T, 6), _mk(L, T, 12), s, c]


def rec_samples(L, months):
    X, y = [], []
    for t in range(4, len(L)):                                # features from L[:t], target g_t
        X.append(_rec_row(L[:t], months[t])); y.append(L[t] - L[t - 1])
    return np.array(X), np.array(y)


def _prep(train):
    L = np.log(train["y"].values / train["days"].values)
    months = np.asarray(train.index.month)
    return L, months


# ----------------------------- forecasters ---------------------------- #
def make_direct(est_factory):
    def f(train, fdays, H):
        L, months = _prep(train)
        X, y = direct_samples(L, months)
        est = est_factory().fit(X, y)
        T = len(L) - 1
        rows = np.array([_direct_row(L, T, h, months[T]) for h in range(1, H + 1)])
        g = est.predict(rows)
        return np.exp(L[T] + np.arange(1, H + 1) * g) * np.asarray(fdays, float)
    return f


def make_recursive(est_factory):
    def f(train, fdays, H):
        L, months = _prep(train)
        X, y = rec_samples(L, months)
        est = est_factory().fit(X, y)
        Ls = list(L); out = []
        for h in range(1, H + 1):
            mo_t = ((months[-1] - 1 + h) % 12) + 1
            g = float(est.predict(np.array([_rec_row(np.array(Ls), mo_t)]))[0])
            Ls.append(Ls[-1] + g); out.append(Ls[-1])
        return np.exp(np.array(out)) * np.asarray(fdays, float)
    return f


def arima_cal(train, fdays, H):
    L, _ = _prep(train)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = ARIMA(L, order=(0, 1, 1), trend="t").fit()           # ARIMA(0,1,1) with drift on log revenue per day
    return np.exp(res.forecast(H)) * np.asarray(fdays, float)


def sarima_cal(train, fdays, H):
    L, _ = _prep(train)
    if len(L) < 36:                                             # not enough data for a seasonal difference -> documented fallback
        return arima_cal(train, fdays, H)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = SARIMAX(L, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12), enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
    return np.exp(res.forecast(H)) * np.asarray(fdays, float)


def build_candidates() -> dict:
    c = {}
    for k, fac in ESTIMATORS.items():
        c[f"direct_{k}"] = make_direct(fac)
    c["rec_ridge"] = make_recursive(est_ridge)
    c["rec_gb"] = make_recursive(est_gb)
    if HAS_SM:
        c["arima_cal"] = arima_cal
        c["sarima_cal"] = sarima_cal
    return c


# ----------------------------- interpretability ---------------------------- #
def fit_direct_full(train, est_name):
    """Fit a direct pooled model on ALL given data (for feature importance / final forecast)."""
    L, months = _prep(train)
    X, y = direct_samples(L, months)
    est = ESTIMATORS[est_name]().fit(X, y)
    return est, X, y


def importance(est, names):
    last = est[-1] if hasattr(est, "steps") else est
    if hasattr(last, "coef_"):
        return pd.Series(np.ravel(last.coef_), index=names, name="coef_standardized")
    if hasattr(last, "feature_importances_"):
        return pd.Series(last.feature_importances_, index=names, name="importance")
    return pd.Series(dtype=float)


# ----------------------------- baselines needed by the final script ---------------------------- #
def _drift_log12(tr, fdays, H):
    ly = np.log(tr["y"].values); d = np.diff(ly[-13:]).mean()
    return np.exp(ly[-1] + d * np.arange(1, H + 1))


def drift_log12_cal(train, fdays, H):
    t2 = train.copy(); t2["y"] = t2["y"] / t2["days"]
    return _drift_log12(t2, fdays, H) * np.asarray(fdays, float)


def naive_cal(train, fdays, H):
    return np.repeat(train["y"].iloc[-1] / train["days"].iloc[-1], H) * np.asarray(fdays, float)


ENSEMBLES = {"ens_drift_ridge": ["drift_log12_cal", "direct_ridge"],
             "ens_drift_ridge_gb": ["drift_log12_cal", "direct_ridge", "direct_gb"],
             "ens_drift_ridge_arima": ["drift_log12_cal", "direct_ridge", "arima_cal"]}


def get_forecaster(name):
    base = {"drift_log12_cal": drift_log12_cal, "naive_cal": naive_cal}
    cands = build_candidates()
    if name in base:
        return base[name]
    if name in cands:
        return cands[name]
    if name in ENSEMBLES:
        members = [get_forecaster(m) for m in ENSEMBLES[name]]
        return lambda tr, fd, H: np.mean([m(tr, fd, H) for m in members], axis=0)
    raise KeyError(f"Unknown model: {name}")
