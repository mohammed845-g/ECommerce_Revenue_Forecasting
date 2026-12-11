"""
05b_Final_Forecast.py
Phase 7 (step 3) - Final holdout test (ONCE) + final fit + 12-month forecast with prediction intervals.

Input : outputs/forecasts/selected_model.json (from 05), all_models_cv_predictions.csv, outputs/datasets/ml_features.csv
Output: outputs/forecasts/holdout_results.csv, holdout_metrics.csv, forecast_next12.csv, forecast_summary.json, charts, decision log.

HOLDOUT RULE: the holdout is evaluated a single time. The result is stored in holdout_lock.json; later runs reuse it
(use --force-holdout only if you accept that the holdout is then no longer untouched).
Only models declared BEFORE looking at the holdout are scored on it: the selected model, the benchmark, and naive_cal.
"""
import argparse
import json
import sys
import warnings
from datetime import date, datetime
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
    raise SystemExit(f"Missing package: {e}.  pip install scikit-learn statsmodels")
from forecasting_utils import metrics  # noqa: E402

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.figsize": (11, 5)})
_here = Path(__file__).resolve().parent
ROOT = _here.parent if _here.name.lower() == "src" else _here
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="outputs")
ap.add_argument("--docs", default="docs")
ap.add_argument("--force-holdout", action="store_true")
args = ap.parse_args()


def _p(x):
    x = Path(x)
    return x if x.is_absolute() else ROOT / x


OUT, DOCS = _p(args.out), _p(args.docs)
DS, FC, CH = OUT / "datasets", OUT / "forecasts", OUT / "charts"
for need in (FC / "selected_model.json", FC / "all_models_cv_predictions.csv", DS / "ml_features.csv"):
    if not need.exists():
        raise SystemExit(f"Missing {need}. Run scripts 03, 04, 05 first.")
DOCS.mkdir(parents=True, exist_ok=True)
FINDINGS, DECISIONS = [], []


def finding(t):
    FINDINGS.append(t); print(f"  [FINDING] {t}")


def section(t):
    print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)


sel = json.load(open(FC / "selected_model.json"))
SEL, BENCH = sel["selected_model"], sel["benchmark_model"]
ml = pd.read_csv(DS / "ml_features.csv"); ml["month"] = pd.PeriodIndex(ml["month"], freq="M"); ml = ml.set_index("month")
full = ml[["target_net_revenue", "days_in_month", "split"]].rename(columns={"target_net_revenue": "y", "days_in_month": "days"})
cv_df, hold = full[full["split"] == "train_cv"][["y", "days"]], full[full["split"] == "holdout"][["y", "days"]]
print(f"Selected: {SEL} | benchmark: {BENCH} | CV months: {len(cv_df)} | holdout: {hold.index[0]} -> {hold.index[-1]}")

# --------------------------------------------------------------------------- #
section("7.1 FINAL HOLDOUT (evaluated once)")
lock = FC / "holdout_lock.json"
models_h = list(dict.fromkeys([SEL, BENCH, "naive_cal"]))
if lock.exists() and not args.force_holdout:
    L = json.load(open(lock))
    if L.get("selected") != SEL or set(L.get("models", [])) != set(models_h):
        raise SystemExit(f"holdout_lock.json was written for selected model '{L.get('selected')}' but the current selection is '{SEL}'. "
                         "The holdout has already been used once; re-scoring it with a different model means it is no longer untouched. "
                         "Re-run with --force-holdout only if you accept that (and record it in the decision log).")
    print(f"Holdout was already evaluated on {L['evaluated_at']} -> reusing stored results (no re-scoring).")
    hres = pd.read_csv(FC / "holdout_results.csv"); hmet = pd.read_csv(FC / "holdout_metrics.csv")
else:
    rows = []
    for m in models_h:
        pr = FM.get_forecaster(m)(cv_df, hold["days"].values, len(hold))
        for i, mo in enumerate(hold.index):
            rows.append({"model": m, "month": str(mo), "h": i + 1, "actual": hold["y"].iloc[i], "pred": pr[i]})
    hres = pd.DataFrame(rows)
    hmet = pd.DataFrame([{"model": m, **metrics(g["actual"], g["pred"])} for m, g in hres.groupby("model")]).sort_values("MAPE")
    hres.to_csv(FC / "holdout_results.csv", index=False); hmet.to_csv(FC / "holdout_metrics.csv", index=False)
    json.dump({"evaluated_at": datetime.now().isoformat(timespec="seconds"), "models": models_h, "selected": SEL}, open(lock, "w"), indent=2)
    print("Holdout scored and locked.")
print(hmet.round(2).to_string(index=False))
hm = hmet.set_index("model")
imp = (1 - hm.loc[SEL, "MAPE"] / hm.loc[BENCH, "MAPE"]) * 100 if SEL != BENCH else 0.0
finding(f"Holdout ({hold.index[0]} -> {hold.index[-1]}): {SEL} MAPE {hm.loc[SEL,'MAPE']:.1f}%, Bias {hm.loc[SEL,'Bias_%']:+.1f}%; "
        f"benchmark {BENCH} MAPE {hm.loc[BENCH,'MAPE']:.1f}% -> {imp:+.0f}% relative.")
finding("Holdout is ONE origin of 6 months (strong-growth period, all above training maximum): treat it as a sanity check, not as proof of superiority.")
cv_h6 = pd.read_csv(FC / "model_comparison.csv"); cv_h6 = cv_h6[(cv_h6["group"] == "h1-6") & (cv_h6["model"] == SEL)]
if len(cv_h6) and hm.loc[SEL, "MAPE"] > 2.0 * cv_h6["MAPE"].iloc[0]:
    finding(f"WARNING: holdout MAPE ({hm.loc[SEL,'MAPE']:.1f}%) is >2x the CV MAPE at h1-6 ({cv_h6['MAPE'].iloc[0]:.1f}%) -> possible regime change/overfit.")

# --------------------------------------------------------------------------- #
section("7.6 FINAL FIT (all 59 months) + NEXT 12 MONTHS")
last = full.index[-1]
future = pd.period_range(last + 1, periods=12, freq="M")
fdays = np.array(future.days_in_month)
point = FM.get_forecaster(SEL)(full[["y", "days"]], fdays, 12)

cvp = pd.read_csv(FC / "all_models_cv_predictions.csv"); cvp = cvp[cvp["model"] == SEL].copy()
cvp["le"] = np.log(cvp["actual"] / cvp["pred"])
hsel = hres[hres["model"] == SEL].copy(); hsel["le"] = np.log(hsel["actual"] / hsel["pred"])


def quantile_table(errs, hmax=12):
    """errs: DataFrame[h, le]. Pools neighbouring horizons; intervals can only widen with horizon."""
    q = {}
    for h in range(1, hmax + 1):
        e = errs[errs["h"].between(max(1, h - 1), min(hmax, h + 1))]["le"]
        q[h] = {f"q{int(p*100):02d}": np.quantile(e, p) for p in (0.05, 0.10, 0.50, 0.90, 0.95)} | {"n": len(e)}
    Q = pd.DataFrame(q).T
    for c in ("q05", "q10"):
        Q[c] = np.minimum.accumulate(Q[c].values)
    for c in ("q90", "q95"):
        Q[c] = np.maximum.accumulate(Q[c].values)
    return Q


# (a) honest coverage test: intervals built from CV errors ONLY, applied to the holdout forecasts
Qcv = quantile_table(cvp[["h", "le"]])
hh = hsel.set_index("h")
cov80 = np.mean([(hh.loc[h, "actual"] >= hh.loc[h, "pred"] * np.exp(Qcv.loc[h, "q10"])) and
                 (hh.loc[h, "actual"] <= hh.loc[h, "pred"] * np.exp(Qcv.loc[h, "q90"])) for h in hh.index]) * 100
cov90 = np.mean([(hh.loc[h, "actual"] >= hh.loc[h, "pred"] * np.exp(Qcv.loc[h, "q05"])) and
                 (hh.loc[h, "actual"] <= hh.loc[h, "pred"] * np.exp(Qcv.loc[h, "q95"])) for h in hh.index]) * 100
print(f"Holdout coverage of CV-based intervals: 80% band -> {cov80:.0f}% of months inside; 90% band -> {cov90:.0f}%")
finding(f"Interval calibration check: CV-based 80% / 90% bands covered {cov80:.0f}% / {cov90:.0f}% of the 6 holdout months "
        f"(nominal 80% / 90%) -> {'bands look too narrow' if cov80 < 60 else 'acceptable'}.")
# (b) final intervals: after the model is frozen, the holdout errors are legitimate calibration data -> pool them with the CV errors
Q = quantile_table(pd.concat([cvp[["h", "le"]], hsel[["h", "le"]]], ignore_index=True))
fc = pd.DataFrame({"month": future.astype(str), "h": range(1, 13), "days_in_month": fdays, "forecast": point,
                   "lower_80": point * np.exp(Q["q10"].values), "upper_80": point * np.exp(Q["q90"].values),
                   "lower_80_cv_only": point * np.exp(Qcv["q10"].values), "upper_80_cv_only": point * np.exp(Qcv["q90"].values),
                   "lower_90": point * np.exp(Q["q05"].values), "upper_90": point * np.exp(Q["q95"].values)})
fc["per_day"] = fc["forecast"] / fc["days_in_month"]
fc.to_csv(FC / "forecast_next12.csv", index=False)
print(fc.round(0).to_string(index=False))


def sum_interval(hs):
    hp = hsel.assign(origin=10_000)[["origin", "h", "actual", "pred"]]            # holdout = one extra origin (only for h<=6)
    s = pd.concat([cvp[["origin", "h", "actual", "pred"]], hp], ignore_index=True)
    s = s[s["h"].isin(hs)]
    ok = s.groupby("origin")["h"].nunique(); ok = ok[ok == len(hs)].index
    g = s[s["origin"].isin(ok)].groupby("origin")[["actual", "pred"]].sum()
    r = g["actual"] / g["pred"]
    return {"folds": int(len(r)), "ratio_p10": float(r.quantile(.10)), "ratio_p50": float(r.median()), "ratio_p90": float(r.quantile(.90)),
            "ratio_min": float(r.min()), "ratio_max": float(r.max())}


summ = {"selected_model": SEL, "last_training_month": str(last), "forecast_start": str(future[0])}
for name, hs in [("next_month", [1]), ("next_quarter", [1, 2, 3]), ("next_12_months", list(range(1, 13)))]:
    tot = float(fc.loc[fc["h"].isin(hs), "forecast"].sum()); si = sum_interval(hs)
    summ[name] = {"forecast": tot, "lower_80": tot * si["ratio_p10"], "upper_80": tot * si["ratio_p90"], "cv_folds": si["folds"],
                  "cv_ratio_min": si["ratio_min"], "cv_ratio_max": si["ratio_max"]}
    print(f"{name:15s}: ${tot:,.0f}  (80% band ${tot*si['ratio_p10']:,.0f} - ${tot*si['ratio_p90']:,.0f}; based on {si['folds']} CV folds)")
y23 = full.loc[full.index.year == 2023, "y"].sum()
summ["actual_2023"] = float(y23); summ["implied_growth_vs_2023_%"] = float((summ["next_12_months"]["forecast"] / y23 - 1) * 100)
json.dump(summ, open(FC / "forecast_summary.json", "w"), indent=2)
finding(f"Next-12-month Net Revenue forecast ({future[0]} -> {future[-1]}): ${summ['next_12_months']['forecast']:,.0f} "
        f"(80% band ${summ['next_12_months']['lower_80']:,.0f} - ${summ['next_12_months']['upper_80']:,.0f}), "
        f"{summ['implied_growth_vs_2023_%']:+.0f}% vs 2023 actual (${y23:,.0f}).")
yoy_hist = {y: full.loc[full.index.year == y, "y"].sum() for y in (2020, 2021, 2022, 2023)}
act23 = full[full.index.year == 2023]["y"]; act23.index = act23.index.month
fc["yoy_vs_2023_%"] = [(r["forecast"] / act23.loc[int(r["month"][-2:])] - 1) * 100 for _, r in fc.iterrows()]
fc.to_csv(FC / "forecast_next12.csv", index=False)
exit_rate = float(full["y"].iloc[-3:].sum() / full["days"].iloc[-3:].sum() * 366)   # last-3-month per-day run-rate x 366 days (2024 leap year)
summ["run_rate_annualised"] = exit_rate
finding("Historic full-year growth: " + ", ".join(f"{y}: {yoy_hist[y]/yoy_hist[y-1]-1:+.0%}" for y in (2021, 2022, 2023)) + ".")
finding(f"Forecast month-by-month YoY vs the same month of 2023 ranges {fc['yoy_vs_2023_%'].min():+.0f}% to {fc['yoy_vs_2023_%'].max():+.0f}% "
        f"(Dec-2024 vs Dec-2023: {fc['yoy_vs_2023_%'].iloc[-1]:+.0f}%) -> the model assumes roughly the same pace as recent years, i.e. another doubling.")
finding(f"The headline {summ['implied_growth_vs_2023_%']:+.0f}% annual growth is mostly CARRY-OVER: the last-3-month run-rate annualised is ${exit_rate:,.0f}; "
        f"the 2024 forecast is {(summ['next_12_months']['forecast']/exit_rate-1)*100:+.0f}% above that run-rate. "
        "Budget scenarios must stress this momentum assumption (growth in a synthetic series can stop abruptly).")
finding("Intervals come from the model's own CV log-errors (pooled over neighbouring horizons); sums use fold-level ratios of actual/forecast, "
        f"so annual bands rest on only {summ['next_12_months']['cv_folds']} overlapping folds -> indicative, not statistical guarantees.")

# --------------------------------------------------------------------------- #
section("CHARTS")
fig, ax = plt.subplots()
ax.plot(cv_df.index.astype(str), cv_df["y"], color="k", label="actual (train/CV)")
ax.plot(hold.index.astype(str), hold["y"], color="k", lw=2.5, marker="o", label="actual (holdout)")
for m in models_h:
    d = hres[hres["model"] == m]; ax.plot(d["month"], d["pred"], marker="s", ms=4, label=m, lw=2 if m == SEL else 1.2)
ax.set_xticks(range(0, len(cv_df) + len(hold), 4)); ax.set_xticklabels(pd.concat([cv_df, hold]).index.astype(str)[::4], rotation=60, fontsize=8)
ax.legend(); ax.set_title("Holdout test: forecasts from 2023-06 origin"); plt.tight_layout(); plt.savefig(CH / "7_holdout_actual_vs_pred.png"); plt.close()

fig, ax = plt.subplots(figsize=(12, 5))
hist = full["y"]; ax.plot(hist.index.astype(str), hist.values, color="k", label="actual")
ax.plot(fc["month"], fc["forecast"], color="#2b6cb0", marker="o", label=f"forecast ({SEL})")
ax.fill_between(fc["month"], fc["lower_90"], fc["upper_90"], color="#2b6cb0", alpha=.12, label="90% band")
ax.fill_between(fc["month"], fc["lower_80"], fc["upper_80"], color="#2b6cb0", alpha=.25, label="80% band")
allm = list(hist.index.astype(str)) + fc["month"].tolist(); ax.set_xticks(range(0, len(allm), 6)); ax.set_xticklabels(allm[::6], rotation=60, fontsize=8)
ax.legend(); ax.set_title("Net Revenue: history and next-12-month forecast with prediction intervals")
plt.tight_layout(); plt.savefig(CH / "7_forecast_next12.png"); plt.close()

fig, ax = plt.subplots(figsize=(8, 5)); ys = [2020, 2021, 2022, 2023]
ax.bar([str(y) for y in ys], [yoy_hist[y] for y in ys], color="#a0aec0")
nf = summ["next_12_months"]
ax.bar(["2024F"], [nf["forecast"]], color="#2b6cb0", yerr=[[nf["forecast"] - nf["lower_80"]], [nf["upper_80"] - nf["forecast"]]], capsize=6)
ax.set_title("Annual Net Revenue: actual vs 2024 forecast (80% band)"); plt.tight_layout(); plt.savefig(CH / "7_annual_forecast.png"); plt.close()

# --------------------------------------------------------------------------- #
today = date.today().isoformat()
with open(DOCS / "decision_log.md", "a", encoding="utf-8") as f:
    f.write(f"\n## Phase 7 - Final forecast ({today})\n\n| Topic | Decision | Reason |\n|---|---|---|\n")
    f.write(f"| Holdout | Scored once: {', '.join(models_h)} (locked in holdout_lock.json) | Roadmap 7.1 |\n")
    f.write(f"| Final model | {SEL}, refit on all {len(full)} months | Selected by CV acceptance rule |\n")
    f.write("| Intervals | Empirical quantiles of the model's CV log-errors by horizon; sums via fold-level actual/forecast ratios | No distributional assumption; small samples -> indicative |\n")
with open(FC / "Final_Forecast_Report.md", "w", encoding="utf-8") as f:
    f.write(f"# Final Forecast Report ({today})\n\nModel: {SEL} (benchmark {BENCH})\n\n## Holdout\n\n")
    f.write("| model | MAE | RMSE | MAPE | sMAPE | Bias % |\n|---|---|---|---|---|---|\n")
    for _, r in hmet.iterrows():
        f.write(f"| {r['model']} | {r['MAE']:,.0f} | {r['RMSE']:,.0f} | {r['MAPE']:.1f} | {r['sMAPE']:.1f} | {r['Bias_%']:+.1f} |\n")
    f.write("\n## Next 12 months\n\n| Month | Forecast | 80% low | 80% high |\n|---|---|---|---|\n")
    for _, r in fc.iterrows():
        f.write(f"| {r['month']} | {r['forecast']:,.0f} | {r['lower_80']:,.0f} | {r['upper_80']:,.0f} |\n")
    f.write("\n## Findings\n\n" + "\n".join(f"- {x}" for x in FINDINGS) + "\n")
print(f"\nDone. Files in {FC}")
