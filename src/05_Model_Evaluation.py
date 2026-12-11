"""
05_Model_Evaluation.py
Phase 7 (step 2) - Candidate ML / TS models on the SAME expanding-window CV, compared with the baseline benchmark.

Needs (run first):  03_Feature_Engineering.py, 04_Revenue_Forecasting.py  (baseline_cv_predictions.csv + benchmark.json)
Packages: scikit-learn, statsmodels (optional: xgboost).   pip install scikit-learn statsmodels
The final holdout is NOT used here. Output: outputs/forecasts/model_comparison.csv, acceptance.csv, selected_model.json, charts.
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
try:
    import forecasting_models as FM
except ImportError as e:
    raise SystemExit(f"Missing package: {e}.  Install with:  pip install scikit-learn statsmodels")
from forecasting_utils import HORIZON_GROUPS, run_cv, summarize_cv  # noqa: E402

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.figsize": (11, 5)})
_here = Path(__file__).resolve().parent
ROOT = _here.parent if _here.name.lower() == "src" else _here
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="outputs")
ap.add_argument("--docs", default="docs")
args = ap.parse_args()


def _p(x):
    x = Path(x)
    return x if x.is_absolute() else ROOT / x


OUT, DOCS = _p(args.out), _p(args.docs)
DS, FC, CH = OUT / "datasets", OUT / "forecasts", OUT / "charts"
for need in (DS / "ml_features.csv", FC / "baseline_cv_predictions.csv", FC / "benchmark.json"):
    if not need.exists():
        raise SystemExit(f"Missing {need}. Run scripts 03 and 04 first.")
DOCS.mkdir(parents=True, exist_ok=True)

FINDINGS, DECISIONS = [], []


def finding(t):
    FINDINGS.append(t); print(f"  [FINDING] {t}")


def section(t):
    print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)


# --------------------------------------------------------------------------- #
section("7.5 SET-UP (same folds as the baselines)")
bj = json.load(open(FC / "benchmark.json"))
MIN_TRAIN, HORIZON = bj["cv"]["min_train"], bj["cv"]["horizon"]
rule = bj["acceptance_rule"]
bench_model = bj["benchmark"]["h1-12"]["best_baseline"]
ml = pd.read_csv(DS / "ml_features.csv"); ml["month"] = pd.PeriodIndex(ml["month"], freq="M"); ml = ml.set_index("month")
cv_df = ml.loc[ml["split"] == "train_cv", ["target_net_revenue", "days_in_month"]].rename(columns={"target_net_revenue": "y", "days_in_month": "days"})
assert (ml["split"] == "holdout").sum() > 0 and not set(cv_df.index) & set(ml.index[ml["split"] == "holdout"]), "holdout leaked"
print(f"CV months {cv_df.index[0]} -> {cv_df.index[-1]} ({len(cv_df)}) | min_train {MIN_TRAIN} | horizon {HORIZON} | benchmark = {bench_model}")
base_pred = pd.read_csv(FC / "baseline_cv_predictions.csv")
if not FM.HAS_SM:
    print("WARNING: statsmodels missing -> ARIMA/SARIMA skipped (pip install statsmodels)")
elif "holt_log_cal" not in set(base_pred["model"]):
    print("NOTE: baseline file has no Holt/Holt-Winters (04 was run without statsmodels). Re-run 04 for the full baseline set.")

cands = FM.build_candidates()
print("Candidates:", ", ".join(cands))
section("RUNNING CV (this can take a few minutes)")
cand_pred = run_cv(cv_df, cands, MIN_TRAIN, HORIZON)
fails = cand_pred.groupby("model")["fit_ok"].apply(lambda s: int((~s).sum()))
if fails.sum():
    print("WARNING fit failures (fell back to naive):", fails[fails > 0].to_dict())

# declared-in-advance ensembles (no selection on CV results)
allp = pd.concat([base_pred, cand_pred], ignore_index=True)
wide = allp.pivot_table(index=["origin", "h", "last_train_month", "target_month", "actual"], columns="model", values="pred").reset_index()
ens_defs = {"ens_drift_ridge": [bench_model, "direct_ridge"], "ens_drift_ridge_gb": [bench_model, "direct_ridge", "direct_gb"]}
if "arima_cal" in wide:
    ens_defs["ens_drift_ridge_arima"] = [bench_model, "direct_ridge", "arima_cal"]
ens_rows = []
for en, members in ens_defs.items():
    if all(m in wide.columns for m in members):
        e = wide[["origin", "h", "last_train_month", "target_month", "actual"]].copy()
        e["model"] = en; e["pred"] = wide[members].mean(axis=1); e["fit_ok"] = True; ens_rows.append(e)
allp = pd.concat([allp] + ens_rows, ignore_index=True)
allp.to_csv(FC / "all_models_cv_predictions.csv", index=False)

summary, folds = summarize_cv(allp)
summary.to_csv(FC / "model_comparison.csv", index=False); folds.to_csv(FC / "model_comparison_folds.csv", index=False)
baselines = set(base_pred["model"])

section("RESULTS")
show = ["model", "folds", "MAE", "RMSE", "MAPE", "sMAPE", "Bias_%", "MAPE_fold_mean", "MAPE_fold_std", "MAPE_fold_worst"]
for g in ["h1", "h1-6", "h1-12"]:
    s = summary[summary["group"] == g].sort_values("MAPE").copy()
    s["type"] = np.where(s["model"].isin(baselines), "baseline", "candidate")
    print(f"\n--- {g} ---"); print(s[show + ["type"]].round(2).head(12).to_string(index=False))

# --------------------------------------------------------------------------- #
section("ACCEPTANCE TEST vs benchmark (Roadmap 7.2 rule)")
imp_min, win_min = rule["min_relative_MAPE_improvement_%"], rule["min_fold_win_rate_%"]
S = summary.set_index(["group", "model"]); F = folds.set_index(["group", "model", "origin"])["fold_MAPE"]
rows = []
for m in sorted(set(allp["model"]) - baselines):
    r = {"model": m}; ok = True
    for g in rule["groups_required"]:
        if (g, m) not in S.index:
            ok = False; continue
        bm, mm = S.loc[(g, bench_model)], S.loc[(g, m)]
        rel = (1 - mm["MAPE"] / bm["MAPE"]) * 100
        fb = F.loc[g, bench_model]; fm = F.loc[g, m]; common = fb.index.intersection(fm.index)
        win = (fm.loc[common] < fb.loc[common]).mean() * 100
        biasd = abs(mm["Bias_%"]) - abs(bm["Bias_%"])
        r.update({f"MAPE_{g}": mm["MAPE"], f"rel_impr_{g}_%": rel, f"win_rate_{g}_%": win, f"Bias_{g}_%": mm["Bias_%"], f"bias_worse_pp_{g}": biasd})
        ok &= (rel >= imp_min) and (win >= win_min) and (biasd <= 2.0)
    r["ACCEPTED"] = bool(ok); rows.append(r)
acc = pd.DataFrame(rows).sort_values("MAPE_h1-12"); acc.to_csv(FC / "acceptance.csv", index=False)
print(acc.round(2).to_string(index=False))

accepted = acc[acc["ACCEPTED"]]
if len(accepted):
    sel = accepted.iloc[0]["model"]; why = "Passed the acceptance rule; lowest CV MAPE at h1-12 among accepted candidates."
else:
    sel = bench_model; why = ("No candidate beat the best baseline by the required margin with enough fold wins -> keep the simplest strong baseline "
                              "(Roadmap 7.2).")
best_cand = acc.iloc[0]["model"] if len(acc) else None
print(f"\nSELECTED: {sel}\n  {why}")
finding(f"Selected model: {sel}. {why}")
if best_cand:
    r = acc.iloc[0]
    finding(f"Best candidate by h1-12 MAPE: {best_cand} ({r['MAPE_h1-12']:.1f}% vs benchmark {bj['benchmark']['h1-12']['MAPE']:.1f}%; "
            f"win-rate {r['win_rate_h1-12_%']:.0f}% of folds).")
json.dump({"selected_model": sel, "reason": why, "benchmark_model": bench_model, "best_candidate": best_cand,
           "is_baseline": sel in baselines, "cv": bj["cv"], "acceptance_rule": rule}, open(FC / "selected_model.json", "w"), indent=2)

# --------------------------------------------------------------------------- #
section("INTERPRETABILITY (fit on all CV data - descriptive only)")
imps = {}
for nm in ["ridge", "lasso", "gb", "rf"]:
    if nm in FM.ESTIMATORS:
        est, X, y = FM.fit_direct_full(cv_df, nm)
        imps[nm] = FM.importance(est, FM.DIRECT_FEATURES)
imp_df = pd.DataFrame(imps); imp_df.to_csv(FC / "feature_importance_direct_models.csv")
print(imp_df.round(3).to_string())
if "ridge" in imp_df:
    top = imp_df["ridge"].abs().sort_values(ascending=False).head(3).index.tolist()
    finding(f"Ridge (standardized) drivers of average monthly log growth: {', '.join(top)}.")
if "gb" in imp_df:
    top = imp_df["gb"].sort_values(ascending=False).head(3).index.tolist()
    finding(f"Gradient Boosting top features: {', '.join(top)}.")

# --------------------------------------------------------------------------- #
section("CHARTS")
g12 = summary[summary["group"] == "h1-12"].sort_values("MAPE")
g6 = summary[summary["group"] == "h1-6"].set_index("model")
fig, axs = plt.subplots(1, 2, figsize=(15, 7))
for ax, g in zip(axs, ["h1-6", "h1-12"]):
    s = summary[summary["group"] == g].sort_values("MAPE", ascending=False)
    cols = ["#e53e3e" if m == bench_model else ("#a0aec0" if m in baselines else "#2b6cb0") for m in s["model"]]
    ax.barh(s["model"], s["MAPE"], color=cols); ax.set_title(f"CV MAPE % ({g})  red = benchmark, grey = baselines, blue = candidates")
plt.tight_layout(); plt.savefig(CH / "7_model_comparison_mape.png"); plt.close()

fig, ax = plt.subplots()
show_m = [bench_model] + [m for m in acc["model"].head(3).tolist() if m != bench_model]
for m in show_m:
    q = folds[(folds["group"] == "h1-6") & (folds["model"] == m)].sort_values("origin")
    ax.plot(q["origin"], q["fold_MAPE"], marker="o", ms=3, label=m, lw=2 if m == bench_model else 1.2)
ax.set_xlabel("origin (months of training data)"); ax.set_ylabel("fold MAPE % (h1-6)"); ax.legend(); ax.set_title("Fold-by-fold stability")
plt.tight_layout(); plt.savefig(CH / "7_fold_stability.png"); plt.close()

allp["ape"] = (allp["pred"] - allp["actual"]).abs() / allp["actual"] * 100
fig, ax = plt.subplots()
for m in show_m:
    ax.plot(allp[allp["model"] == m].groupby("h")["ape"].mean(), marker="o", label=m)
ax.set_xlabel("horizon (months)"); ax.set_ylabel("MAPE %"); ax.legend(); ax.set_title("Error by horizon")
plt.tight_layout(); plt.savefig(CH / "7_error_by_horizon_models.png"); plt.close()

fig, ax = plt.subplots(figsize=(10, 6)); b12 = summary[summary["group"] == "h1-12"].sort_values("Bias_%")
ax.barh(b12["model"], b12["Bias_%"], color=["#e53e3e" if v > 0 else "#2b6cb0" for v in b12["Bias_%"]]); ax.axvline(0, color="k", lw=.8)
ax.set_title("Forecast bias % at h1-12  (red = over-forecast / optimistic budget)")
plt.tight_layout(); plt.savefig(CH / "7_forecast_bias.png"); plt.close()

# --------------------------------------------------------------------------- #
today = date.today().isoformat()
dl = DOCS / "decision_log.md"
with open(dl, "a", encoding="utf-8") as f:
    if not dl.exists() or dl.stat().st_size == 0:
        f.write("# Decision Log\n\n")
    f.write(f"\n## Phase 7 - Model selection ({today})\n\n| Topic | Decision | Reason |\n|---|---|---|\n")
    f.write(f"| Candidates | {', '.join(cands)} + declared ensembles | Roadmap 7.3 (conservative settings, small data) |\n")
    f.write("| Modeling target | log(revenue per day), forecast average monthly log growth (direct, pooled over horizons) | Removes month-length effect and avoids level extrapolation |\n")
    f.write("| Not used | Prophet, LightGBM | Optional in Roadmap; ~50 monthly points do not justify them |\n")
    f.write(f"| Selected model | {sel} | {why} |\n")
with open(FC / "Model_Comparison_Report.md", "w", encoding="utf-8") as f:
    f.write(f"# Model Comparison Report ({today})\n\nBenchmark: {bench_model}\n\n## Acceptance\n\n")
    _a = acc.round(2)
    f.write("| " + " | ".join(_a.columns) + " |\n|" + "---|" * len(_a.columns) + "\n")
    for _, _r in _a.iterrows():
        f.write("| " + " | ".join(str(v) for v in _r.values) + " |\n")
    f.write(f"\n\n## Selected: {sel}\n\n{why}\n\n## Findings\n\n" + "\n".join(f"- {x}" for x in FINDINGS) + "\n")
print(f"\nDone. See {FC}")
