"""
04_Revenue_Forecasting.py
Phase 7 (step 1) - Validation setup + Baselines | E-Commerce Revenue Forecasting & Annual Budget Planning

What this script does
  1. Reads outputs/datasets/ml_features.csv and keeps ONLY split == 'train_cv'  (final holdout is NOT touched here)
  2. Runs an expanding-window (rolling-origin) CV, forecasting up to 12 months ahead from every origin
  3. Evaluates the Roadmap baselines (+ growth-aware and calendar-adjusted variants)
  4. Writes the acceptance benchmark that every later ML/TS model must beat (benchmark.json)

Needs: statsmodels (pip install statsmodels) for Holt / Holt-Winters.  Run:  python src/04_Revenue_Forecasting.py
"""
import argparse
import json
import sys
import warnings
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecasting_utils import HORIZON_GROUPS, run_cv, summarize_cv  # noqa: E402

try:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    HAS_SM = True
except ImportError:
    HAS_SM = False
    print("WARNING: statsmodels not installed -> Holt / Holt-Winters skipped.  Install with: pip install statsmodels")

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.figsize": (11, 5)})

_here = Path(__file__).resolve().parent
ROOT = _here.parent if _here.name.lower() == "src" else _here
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="outputs")
ap.add_argument("--docs", default="docs")
ap.add_argument("--min-train", type=int, default=24, help="first CV fold trains on this many months (>=24 required)")
ap.add_argument("--horizon", type=int, default=12)
args = ap.parse_args()
assert args.min_train >= 24, "snaive_growth/Holt-Winters need at least 24 months"


def _p(x):
    x = Path(x)
    return x if x.is_absolute() else ROOT / x


OUT, DOCS = _p(args.out), _p(args.docs)
DS, FC, CH = OUT / "datasets", OUT / "forecasts", OUT / "charts"
src = DS / "ml_features.csv"
if not src.exists():
    raise SystemExit(f"Missing {src}. Run 03_Feature_Engineering.py first.")
for p in (FC, CH, DOCS):
    p.mkdir(parents=True, exist_ok=True)

FINDINGS, DECISIONS = [], []


def finding(t):
    FINDINGS.append(t); print(f"  [FINDING] {t}")


def decide(topic, d, why):
    DECISIONS.append((topic, d, why)); print(f"  [DECISION] {topic}: {d}")


def section(t):
    print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)


# --------------------------------------------------------------------------- #
section("7.1 VALIDATION SET-UP")
ml = pd.read_csv(src)
ml["month"] = pd.PeriodIndex(ml["month"], freq="M")
ml = ml.set_index("month")
cv_df = ml.loc[ml["split"] == "train_cv", ["target_net_revenue", "days_in_month"]].rename(
    columns={"target_net_revenue": "y", "days_in_month": "days"})
hold = ml.index[ml["split"] == "holdout"]
assert not set(cv_df.index) & set(hold), "holdout leaked into CV data"
n = len(cv_df)
n_folds = n - args.min_train
print(f"CV data: {cv_df.index[0]} -> {cv_df.index[-1]} ({n} months) | holdout (untouched): {hold[0]} -> {hold[-1]}")
print(f"Expanding window: first fold trains on {args.min_train} months; {n_folds} origins; horizon up to {args.horizon}")
for g, (a, b) in HORIZON_GROUPS.items():
    if b <= args.horizon:
        print(f"  group {g}: {n - args.min_train - b + 1} folds with the full horizon available")
decide("Validation", f"Expanding window, min_train={args.min_train}, multi-step horizon up to {args.horizon}, step=1",
       "Budget needs multi-step forecasts; one-step accuracy alone would be misleading")
decide("Holdout", f"{hold[0]} -> {hold[-1]} not used in this script", "Roadmap 7.1: evaluate once at the end")


# --------------------------------------------------------------------------- #
section("7.2 BASELINE FORECASTERS")


def _hs(tr):
    return tr["y"].values


def naive(tr, fd, H):
    return np.repeat(_hs(tr)[-1], H)


def ma(k):
    return lambda tr, fd, H: np.repeat(_hs(tr)[-k:].mean(), H)


def snaive(tr, fd, H):
    y = _hs(tr); return np.array([y[len(y) - 12 + h] for h in range(H)])


def snaive_growth(tr, fd, H):
    """Seasonal naive scaled by the latest year-over-year growth factor (growth-aware)."""
    y = _hs(tr); g = y[-12:].sum() / y[-24:-12].sum()
    return snaive(tr, fd, H) * g


def drift_log(tr, fd, H):
    """Random walk with drift on log(y); drift = mean log growth of the last 12 months."""
    ly = np.log(_hs(tr)); d = np.diff(ly[-13:]).mean()
    return np.exp(ly[-1] + d * np.arange(1, H + 1))


def holt_log(tr, fd, H):
    ly = np.log(_hs(tr))
    fit = ExponentialSmoothing(ly, trend="add", damped_trend=True, initialization_method="estimated").fit()
    return np.exp(fit.forecast(H))


def hw_log(tr, fd, H):
    ly = np.log(_hs(tr))
    fit = ExponentialSmoothing(ly, trend="add", damped_trend=True, seasonal="add", seasonal_periods=12,
                               initialization_method="estimated").fit()
    return np.exp(fit.forecast(H))


def cal(fn):
    """Calendar-adjusted: model revenue PER DAY, then multiply by the target month's days_in_month."""
    def g(tr, fd, H):
        t2 = tr.copy(); t2["y"] = t2["y"] / t2["days"]
        return fn(t2, fd, H) * np.asarray(fd, float)
    return g


MODELS = {"naive": naive, "ma3": ma(3), "ma6": ma(6), "snaive": snaive, "snaive_growth": snaive_growth, "drift_log12": drift_log,
          "naive_cal": cal(naive), "snaive_growth_cal": cal(snaive_growth), "drift_log12_cal": cal(drift_log)}
if HAS_SM:
    MODELS.update({"holt_log": holt_log, "hw_log": hw_log, "holt_log_cal": cal(holt_log), "hw_log_cal": cal(hw_log)})
print("Baselines:", ", ".join(MODELS))

section("7.3 RUNNING ROLLING-ORIGIN CV")
pred = run_cv(cv_df, MODELS, args.min_train, args.horizon)
summary, folds = summarize_cv(pred)
pred.to_csv(FC / "baseline_cv_predictions.csv", index=False)
summary.to_csv(FC / "baseline_cv_summary.csv", index=False)
folds.to_csv(FC / "baseline_cv_folds.csv", index=False)
fails = int((~pred["fit_ok"]).sum())
if fails:
    print(f"WARNING: {fails} forecasts fell back to naive because the model failed to fit")

section("7.4 RESULTS")
show = ["model", "folds", "MAE", "RMSE", "MAPE", "sMAPE", "Bias_%", "MAPE_fold_mean", "MAPE_fold_std", "MAPE_fold_worst"]
for g in ["h1", "h1-3", "h1-6", "h1-12"]:
    s = summary[summary["group"] == g].sort_values("MAPE")
    if s.empty:
        continue
    print(f"\n--- horizon group {g} (sorted by MAPE) ---")
    print(s[show].round(2).to_string(index=False))

# benchmark = best baseline per group
bench = {}
for g in ["h1", "h1-3", "h1-6", "h1-12"]:
    s = summary[summary["group"] == g].sort_values("MAPE")
    if len(s):
        b = s.iloc[0]
        bench[g] = {"best_baseline": b["model"], "MAPE": round(float(b["MAPE"]), 2), "MAE": round(float(b["MAE"]), 1),
                    "RMSE": round(float(b["RMSE"]), 1), "Bias_%": round(float(b["Bias_%"]), 2),
                    "fold_MAPE_std": round(float(b["MAPE_fold_std"]), 2), "folds": int(b["folds"])}
rule = {"min_relative_MAPE_improvement_%": 10, "min_fold_win_rate_%": 60, "groups_required": ["h1-6", "h1-12"],
        "note": "A model is accepted only if, on the CV, it beats the best baseline MAPE by >=10% (relative) AND wins in >=60% of folds "
                "for both h1-6 and h1-12, and its |Bias_%| is not worse than the baseline's by more than 2 pp. Otherwise choose the simplest baseline."}
json.dump({"benchmark": bench, "acceptance_rule": rule, "cv": {"min_train": args.min_train, "horizon": args.horizon, "n_cv_months": n}},
          open(FC / "benchmark.json", "w"), indent=2)

for g in ["h1-6", "h1-12"]:
    if g in bench:
        b = bench[g]
        finding(f"Best baseline for {g}: {b['best_baseline']} (MAPE {b['MAPE']:.1f}%, Bias {b['Bias_%']:+.1f}%, fold-MAPE std {b['fold_MAPE_std']:.1f}) -> the bar for ML/TS models.")
sg = summary[summary["group"] == "h1-6"].set_index("model")
s1 = summary[summary["group"] == "h1"].set_index("model")
for base in ("naive", "drift_log12"):
    if base in s1.index and f"{base}_cal" in s1.index:
        i1 = (1 - s1.loc[f"{base}_cal", "MAPE"] / s1.loc[base, "MAPE"]) * 100
        i6 = (1 - sg.loc[f"{base}_cal", "MAPE"] / sg.loc[base, "MAPE"]) * 100
        finding(f"Calendar (per-day) adjustment of {base}: MAPE {i1:+.0f}% better at h1 and {i6:+.0f}% at h1-6 -> "
                f"{'keep it' if i1 > 10 else 'small effect'} (month length matters most for short horizons).")
if "snaive" in sg.index and "snaive_growth" in sg.index:
    finding(f"Plain seasonal naive MAPE {sg.loc['snaive','MAPE']:.0f}% vs growth-scaled {sg.loc['snaive_growth','MAPE']:.0f}% "
            f"-> with ~2x annual growth, last year's value alone is a poor benchmark; the growth-aware version is the fair seasonal baseline.")
bias_pos = sg[sg["Bias_%"] > 0].index.tolist(); bias_neg = sg[sg["Bias_%"] < 0].index.tolist()
finding(f"Under-forecasting baselines (Bias<0): {', '.join(bias_neg) or 'none'}; over-forecasting: {', '.join(bias_pos) or 'none'} (relevant for budget prudence).")

# --------------------------------------------------------------------------- #
section("CHARTS")
s6 = summary[summary["group"] == "h1-6"].sort_values("MAPE"); s12 = summary[summary["group"] == "h1-12"].sort_values("MAPE")
fig, axs = plt.subplots(1, 2, figsize=(14, 5.5))
for ax, s, t in [(axs[0], s6, "h1-6"), (axs[1], s12, "h1-12")]:
    ax.barh(s["model"][::-1], s["MAPE"][::-1], color="#2b6cb0"); ax.set_title(f"CV MAPE % - horizon {t}")
    for i, (m, v) in enumerate(zip(s["model"][::-1], s["MAPE"][::-1])):
        ax.text(v, i, f" {v:.1f}", va="center", fontsize=8)
plt.tight_layout(); plt.savefig(CH / "7_baseline_mape_by_model.png"); plt.close()

pred["ape"] = (pred["pred"] - pred["actual"]).abs() / pred["actual"] * 100
top = s12["model"].head(4).tolist() if len(s12) else s6["model"].head(4).tolist()
fig, ax = plt.subplots()
for m in top:
    ax.plot(pred[pred["model"] == m].groupby("h")["ape"].mean(), marker="o", label=m)
ax.set_xlabel("forecast horizon (months)"); ax.set_ylabel("MAPE %"); ax.legend(); ax.set_title("Error vs horizon - top baselines")
plt.tight_layout(); plt.savefig(CH / "7_baseline_error_by_horizon.png"); plt.close()

last_o = max(o for o in pred["origin"].unique() if (pred["origin"] == o).sum() >= args.horizon * len(MODELS))
fig, ax = plt.subplots()
ax.plot(cv_df.index.astype(str), cv_df["y"], color="k", lw=2, label="actual")
for m in top[:3]:
    q = pred[(pred["model"] == m) & (pred["origin"] == last_o)]
    ax.plot(q["target_month"], q["pred"], marker="o", ms=3, label=f"{m}")
ax.axvline(str(cv_df.index[last_o - 1]), color="gray", ls="--"); ax.set_xticks(range(0, n, 4)); ax.set_xticklabels(cv_df.index.astype(str)[::4], rotation=60, fontsize=8)
ax.legend(); ax.set_title(f"12-month-ahead forecasts from origin {cv_df.index[last_o - 1]} (top baselines)")
plt.tight_layout(); plt.savefig(CH / "7_baseline_forecast_example.png"); plt.close()

# --------------------------------------------------------------------------- #
today = date.today().isoformat()
dl = DOCS / "decision_log.md"
with open(dl, "a", encoding="utf-8") as f:
    if not dl.exists() or dl.stat().st_size == 0:
        f.write("# Decision Log\n\n")
    f.write(f"\n## Phase 7 - Validation & Baselines ({today})\n\n| Topic | Decision | Reason |\n|---|---|---|\n")
    for tp, d_, w in DECISIONS:
        f.write(f"| {tp} | {d_} | {w} |\n")
    f.write(f"| Acceptance rule | {rule['note']} | Roadmap 7.2 |\n")
with open(FC / "Baseline_Report.md", "w", encoding="utf-8") as f:
    f.write(f"# Baseline & CV Report ({today})\n\nCV months: {cv_df.index[0]} -> {cv_df.index[-1]} ({n}) | min_train {args.min_train} | horizon {args.horizon}\n\n## Benchmark\n\n")
    f.write("| Group | Best baseline | MAPE % | MAE | Bias % | Folds |\n|---|---|---|---|---|---|\n")
    for g, b in bench.items():
        f.write(f"| {g} | {b['best_baseline']} | {b['MAPE']} | {b['MAE']:,.0f} | {b['Bias_%']} | {b['folds']} |\n")
    f.write("\n## Findings\n\n" + "\n".join(f"- {x}" for x in FINDINGS) + f"\n\n## Acceptance rule\n\n{rule['note']}\n")
print(f"\nDone. Files in {FC}: " + ", ".join(sorted(p.name for p in FC.glob('*'))))
