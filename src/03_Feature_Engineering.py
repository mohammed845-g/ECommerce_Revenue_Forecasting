"""
03_Feature_Engineering.py
Phase 6 - Feature Engineering & Revenue Dataset | E-Commerce Revenue Forecasting & Annual Budget Planning

Inputs : Final_Data/cleaned_financial_transactions.csv, outputs/eda/valid_months_for_modeling.csv (Phase 4)
Policy : docs/revenue_policy.md v1.0  (Net Revenue = Gross - Cancelled - Returned, created-date basis)

Outputs (outputs/datasets/):
  monthly_revenue.csv            all months + is_complete flag (BI friendly)
  monthly_financials.csv         full monthly P&L + KPIs + is_complete
  category_monthly_financials.csv  month x category (for category-based COGS budget)
  daily_revenue.csv              modeling window, zero-filled
  weekly_revenue.csv             complete Mon-Sun weeks inside the window
  ml_features.csv                monthly ML table (complete months only) + split + usable flags
  weekly_ml_features.csv         weekly ML table
  feature_dictionary.csv | feature_sets.json | split_info.json
Leakage rule: every feature of period t is computed from data up to t-1 only (shift(1) BEFORE rolling/growth).
The script ENFORCES it with a perturbation test and stops if it fails.
"""
import argparse
import json
import warnings
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.figsize": (11, 5)})

_here = Path(__file__).resolve().parent
ROOT = _here.parent if _here.name.lower() == "src" else _here
ap = argparse.ArgumentParser()
ap.add_argument("--data", default="Final_Data")
ap.add_argument("--out", default="outputs")
ap.add_argument("--docs", default="docs")
ap.add_argument("--holdout-months", type=int, default=6, help="final holdout = last N complete months (touch once!)")
ap.add_argument("--holdout-weeks", type=int, default=26)
args = ap.parse_args()


def _p(x):
    x = Path(x)
    return x if x.is_absolute() else ROOT / x


DATA, OUT, DOCS = _p(args.data), _p(args.out), _p(args.docs)
if not (DATA / "cleaned_financial_transactions.csv").exists():
    raise SystemExit(f"Cannot find cleaned_financial_transactions.csv in: {DATA}")
DS, CH, EDA, FIN = OUT / "datasets", OUT / "charts", OUT / "eda", OUT / "financial"
for p in (DS, CH, DOCS):
    p.mkdir(parents=True, exist_ok=True)

DECISIONS, FINDINGS = [], []


def finding(t):
    FINDINGS.append(t); print(f"  [FINDING] {t}")


def decide(topic, d, why):
    DECISIONS.append((topic, d, why)); print(f"  [DECISION] {topic}: {d}")


def section(t):
    print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)


# --------------------------------------------------------------------------- #
# 6.0 Load + apply revenue policy
# --------------------------------------------------------------------------- #
section("6.0 LOAD & APPLY REVENUE POLICY")
fin = pd.read_csv(DATA / "cleaned_financial_transactions.csv")
for c in ["created_at"]:
    fin[c] = pd.to_datetime(fin[c], utc=True, errors="coerce").dt.tz_convert(None)
fin["is_cancelled"] = fin["status"].eq("Cancelled")
fin["is_returned"] = fin["status"].eq("Returned")
fin["is_net"] = ~(fin["is_cancelled"] | fin["is_returned"])
fin["gross"] = fin["sale_price"]
fin["cancelled"] = np.where(fin["is_cancelled"], fin["sale_price"], 0.0)
fin["returned"] = np.where(fin["is_returned"], fin["sale_price"], 0.0)
fin["net_revenue"] = fin["gross"] - fin["cancelled"] - fin["returned"]
fin["cogs"] = np.where(fin["is_net"], fin["unit_cost"], 0.0)
fin["net_gp"] = fin["net_revenue"] - fin["cogs"]
D = fin[fin["created_at"].notna()].copy()
D["month"] = D["created_at"].dt.to_period("M")
D["date"] = D["created_at"].dt.normalize()

vm = EDA / "valid_months_for_modeling.csv"
if vm.exists():
    valid = pd.read_csv(vm)["month"].tolist()
else:
    ms = sorted(D["month"].unique()); first, last = D["created_at"].min(), D["created_at"].max()
    valid = [str(m) for m in ms if not ((m == ms[0] and first.day > 2) or (m == ms[-1] and last.day < m.days_in_month - 1))]
    print("valid_months file missing -> recomputed from calendar rule")
valid_p = pd.PeriodIndex(valid, freq="M")
W_START, W_END = valid_p[0].start_time.normalize(), valid_p[-1].end_time.normalize()
print(f"Modeling window: {W_START.date()} -> {W_END.date()} ({len(valid)} months)")

# consistency with Phase 5
rec_p = FIN / "reconciliation.csv"
net_window = D.loc[D["month"].isin(valid_p), "net_revenue"].sum()
if rec_p.exists():
    rec = pd.read_csv(rec_p); ref = rec.loc[rec["item"].str.startswith("= Net Revenue - modeling window"), "amount"].iloc[0]
    assert abs(ref - net_window) < 1, f"Net Revenue mismatch vs Phase 5: {ref:,.2f} vs {net_window:,.2f}"
    print(f"Consistency with Phase 5 reconciliation: OK (${net_window:,.0f})")
else:
    print(f"Phase 5 reconciliation not found; window Net Revenue = ${net_window:,.0f}")

# --------------------------------------------------------------------------- #
# 6.1/6.2 Aggregations
# --------------------------------------------------------------------------- #
section("6.1 / 6.2 AGGREGATIONS (Daily / Weekly / Monthly)")
N = D[D["is_net"]]
all_months = pd.period_range(D["month"].min(), D["month"].max(), freq="M")

first_m = N.groupby("user_id")["month"].min()
new_cust = first_m.value_counts()

mon = D.groupby("month").agg(gross=("gross", "sum"), cancelled=("cancelled", "sum"), returned=("returned", "sum"),
                             net_revenue=("net_revenue", "sum"), cogs=("cogs", "sum"), gross_profit=("net_gp", "sum"),
                             items=("id", "count")).reindex(all_months)
mon["net_orders"] = N.groupby("month")["order_id"].nunique()
mon["net_items"] = N.groupby("month")["id"].count()
mon["active_customers"] = N.groupby("month")["user_id"].nunique()
mon["new_customers"] = new_cust.reindex(all_months).fillna(0)
mon["aov"] = mon["net_revenue"] / mon["net_orders"]
mon["items_per_order"] = mon["net_items"] / mon["net_orders"]
mon["new_customer_share"] = mon["new_customers"] / mon["active_customers"]
mon["cancel_rate"] = mon["cancelled"] / mon["gross"]
mon["return_rate"] = mon["returned"] / mon["gross"]
mon["net_to_gross"] = mon["net_revenue"] / mon["gross"]
mon["gross_margin"] = mon["gross_profit"] / mon["net_revenue"]
mon["cost_ratio"] = mon["cogs"] / mon["net_revenue"]
cat_m = D.pivot_table(index="month", columns="category", values="net_revenue", aggfunc="sum", fill_value=0).reindex(all_months).fillna(0)
share = cat_m.div(cat_m.sum(axis=1), axis=0)
mon["mix_hhi"] = (share ** 2).sum(axis=1)
mon["mix_top3_share"] = share.apply(lambda r: r.nlargest(3).sum(), axis=1)
mon["is_complete"] = mon.index.isin(valid_p)
mon["days_in_month"] = mon.index.days_in_month

mon_out = mon.copy(); mon_out.index = mon_out.index.astype(str); mon_out.index.name = "month"
mon_out[["net_revenue", "gross", "cancelled", "returned", "net_orders", "active_customers", "aov", "is_complete"]].to_csv(DS / "monthly_revenue.csv")
mon_out.to_csv(DS / "monthly_financials.csv")
print(f"monthly_revenue.csv / monthly_financials.csv: {len(mon_out)} months ({int(mon_out['is_complete'].sum())} complete)")

# category x month (long) for Phase 8
cm = D.groupby(["month", "category"]).agg(gross=("gross", "sum"), net_revenue=("net_revenue", "sum"), cogs=("cogs", "sum"),
                                          gross_profit=("net_gp", "sum"), returned=("returned", "sum"), cancelled=("cancelled", "sum")).reset_index()
cm["is_complete"] = cm["month"].isin(valid_p); cm["month"] = cm["month"].astype(str)
cm.to_csv(DS / "category_monthly_financials.csv", index=False)

# daily (window, zero-filled)
Dw = D[(D["date"] >= W_START) & (D["date"] <= W_END)]
dr = pd.date_range(W_START, W_END, freq="D")
day = Dw.groupby("date").agg(net_revenue=("net_revenue", "sum"), gross=("gross", "sum"), cogs=("cogs", "sum")).reindex(dr).fillna(0)
day["net_orders"] = Dw[Dw["is_net"]].groupby("date")["order_id"].nunique().reindex(dr).fillna(0)
day.index.name = "date"; day.to_csv(DS / "daily_revenue.csv")
print(f"daily_revenue.csv: {len(day):,} days | zero-revenue days: {(day['net_revenue']==0).sum()}")

# weekly (complete Mon-Sun weeks inside window)
Dw = Dw.assign(week=Dw["date"] - pd.to_timedelta(Dw["date"].dt.weekday, unit="D"))
wk = Dw.groupby("week").agg(net_revenue=("net_revenue", "sum"), gross=("gross", "sum"), cogs=("cogs", "sum"),
                            cancelled=("cancelled", "sum"), returned=("returned", "sum"))
Nw = Dw[Dw["is_net"]]
wk["net_orders"] = Nw.groupby("week")["order_id"].nunique(); wk["active_customers"] = Nw.groupby("week")["user_id"].nunique()
wk = wk.reindex(pd.date_range(wk.index.min(), wk.index.max(), freq="W-MON")).fillna(0)
wk = wk[(wk.index >= W_START) & (wk.index + pd.Timedelta(days=6) <= W_END)]          # complete weeks only
wk["aov"] = wk["net_revenue"] / wk["net_orders"].replace(0, np.nan)
wk["cancel_rate"] = wk["cancelled"] / wk["gross"].replace(0, np.nan)
wk["return_rate"] = wk["returned"] / wk["gross"].replace(0, np.nan)
wk.index.name = "week_start"; wk.to_csv(DS / "weekly_revenue.csv")
print(f"weekly_revenue.csv: {len(wk)} complete weeks ({wk.index.min().date()} -> {wk.index.max().date()})")
decide("Datasets", "monthly_revenue/financials keep ALL months with is_complete flag; ML tables use complete months only",
       "Dashboard can show partial months distinctly; models can never see them")

# --------------------------------------------------------------------------- #
# 6.3 Feature builders (pure functions of the base table)
# --------------------------------------------------------------------------- #
OPS_M = ["net_orders", "aov", "active_customers", "items_per_order", "new_customer_share", "cancel_rate", "return_rate",
         "mix_hhi", "mix_top3_share"]
OPS_W = ["net_orders", "aov", "active_customers", "cancel_rate", "return_rate"]


def make_monthly_features(b: pd.DataFrame) -> pd.DataFrame:
    """b: index = PeriodIndex(M) of COMPLETE months, column 'y' = net revenue + OPS_M raw columns.
    Row t of the result may only use b rows <= t-1 (except calendar fields, which are known in advance)."""
    F = pd.DataFrame(index=b.index)
    y, ly = b["y"], np.log(b["y"])
    idx = b.index
    # calendar (deterministic, known in advance)
    F["t"] = np.arange(len(b)); F["year"] = idx.year; F["month"] = idx.month; F["quarter"] = idx.quarter
    F["month_sin"] = np.sin(2 * np.pi * idx.month / 12); F["month_cos"] = np.cos(2 * np.pi * idx.month / 12)
    F["days_in_month"] = idx.days_in_month
    F["weekend_days"] = [int(((pd.date_range(p.start_time, p.end_time.normalize())).weekday >= 5).sum()) for p in idx]
    F["weekdays"] = F["days_in_month"] - F["weekend_days"]
    # lags
    for L in (1, 2, 3, 6, 12):
        F[f"lag_{L}"] = y.shift(L); F[f"log_lag_{L}"] = ly.shift(L)
    # rolling (shift(1) FIRST)
    ys, lys = y.shift(1), ly.shift(1)
    for w in (3, 6, 12):
        F[f"ma_{w}"] = ys.rolling(w).mean(); F[f"log_ma_{w}"] = lys.rolling(w).mean(); F[f"std_{w}"] = ys.rolling(w).std()
    # growth (previous periods only)
    F["mom_lag1"] = y.shift(1) / y.shift(2) - 1
    F["yoy_lag1"] = y.shift(1) / y.shift(13) - 1
    F["log_diff_lag1"] = ly.shift(1) - ly.shift(2)
    F["momentum3"] = (ly - ly.shift(1)).shift(1).rolling(3).mean()
    F["lag1_to_ma3"] = F["lag_1"] / F["ma_3"]
    # operational (lagged only)
    for c in OPS_M:
        F[f"{c}_lag1"] = b[c].shift(1)
    return F


def make_weekly_features(b: pd.DataFrame) -> pd.DataFrame:
    F = pd.DataFrame(index=b.index)
    y, ly = b["y"], np.log1p(b["y"])
    idx = b.index
    F["t"] = np.arange(len(b)); woy = idx.isocalendar().week.astype(int).values
    F["week_of_year"] = woy; F["woy_sin"] = np.sin(2 * np.pi * woy / 52.18); F["woy_cos"] = np.cos(2 * np.pi * woy / 52.18)
    mid = idx + pd.Timedelta(days=3)
    F["month"] = mid.month; F["quarter"] = mid.quarter
    for L in (1, 2, 3, 4, 8, 13):
        F[f"lag_{L}"] = y.shift(L); F[f"log_lag_{L}"] = ly.shift(L)
    ys, lys = y.shift(1), ly.shift(1)
    for w in (4, 8, 13):
        F[f"ma_{w}"] = ys.rolling(w).mean(); F[f"log_ma_{w}"] = lys.rolling(w).mean()
    for w in (4, 8):
        F[f"std_{w}"] = ys.rolling(w).std()
    F["wow_lag1"] = y.shift(1) / y.shift(2).replace(0, np.nan) - 1
    F["log_diff_lag1"] = ly.shift(1) - ly.shift(2)
    for c in OPS_W:
        F[f"{c}_lag1"] = b[c].shift(1)
    return F


def check_no_leakage(base, fn, name, n_probe=8, seed=0):
    """Perturbation test: change ALL raw values of period k; features of rows <= k must be identical."""
    ref = fn(base); rng = np.random.default_rng(seed)
    probes = sorted(set(rng.choice(np.arange(5, len(base)), size=min(n_probe, len(base) - 5), replace=False).tolist() + [len(base) - 1]))
    raw_cols = [c for c in base.columns]
    for k in probes:
        b2 = base.copy(); b2.iloc[k, :] = b2.iloc[k, :] * 7.0 + 13.0      # scramble period k
        F2 = fn(b2)
        a, c_ = ref.iloc[:k + 1], F2.iloc[:k + 1]
        bad = [col for col in ref.columns if not np.allclose(a[col].values.astype(float), c_[col].values.astype(float), equal_nan=True)]
        if bad:
            raise SystemExit(f"LEAKAGE DETECTED ({name}): features {bad} at/before period {base.index[k]} change when that period is altered")
    print(f"  Leakage test PASSED ({name}): {len(probes)} perturbations, features of period t never depend on period t (or later)")


section("6.3 FEATURES (monthly)")
bm = mon.loc[valid_p, ["net_revenue"] + OPS_M].rename(columns={"net_revenue": "y"})
Fm = make_monthly_features(bm)
check_no_leakage(bm, make_monthly_features, "monthly")

# Feature sets
CAL = ["t", "month_sin", "month_cos", "quarter", "days_in_month", "weekend_days"]
COMPACT = CAL + ["lag_1", "lag_2", "lag_3", "ma_3", "log_lag_1", "log_ma_3", "log_diff_lag1", "mom_lag1"]
FULL_NO_OPS = COMPACT + ["lag_6", "lag_12", "log_lag_2", "log_lag_3", "log_lag_6", "log_lag_12", "ma_6", "ma_12", "log_ma_6", "log_ma_12",
                         "std_3", "std_6", "std_12", "yoy_lag1", "momentum3", "lag1_to_ma3"]
FULL = FULL_NO_OPS + [f"{c}_lag1" for c in OPS_M]
SETS = {"calendar_only": CAL, "compact": COMPACT, "full_no_ops": FULL_NO_OPS, "full": FULL}
for k, v in SETS.items():
    assert all(c in Fm.columns for c in v), f"missing columns in set {k}"

ML = pd.concat([bm[["y"]], Fm], axis=1)
ML["y_log"] = np.log(ML["y"]); ML["y_log_diff1"] = ML["y_log"].diff()
ML["y_per_day"] = ML["y"] / ML["days_in_month"]   # calendar-adjusted target variant (multiply back by days_in_month)
for k in ("compact", "full_no_ops", "full"):
    ML[f"usable_{k}"] = ML[SETS[k]].notna().all(axis=1)
H = args.holdout_months
ML["split"] = np.where(np.arange(len(ML)) >= len(ML) - H, "holdout", "train_cv")
ML.index = ML.index.astype(str); ML.index.name = "month"
ML = ML.rename(columns={"y": "target_net_revenue"})
ML.to_csv(DS / "ml_features.csv")

n_hold = (ML["split"] == "holdout").sum()
rows = {k: int(ML[f"usable_{k}"].sum()) for k in ("compact", "full_no_ops", "full")}
rows_cv = {k: int((ML[f"usable_{k}"] & (ML["split"] == "train_cv")).sum()) for k in rows}
print(f"Months: {len(ML)} | holdout: {n_hold} ({ML.index[-H]} -> {ML.index[-1]})")
print("Usable rows (all / train_cv only):", {k: f"{rows[k]} / {rows_cv[k]}" for k in rows})
finding(f"Usable monthly rows: compact={rows['compact']}, full={rows['full']} (train/CV only: {rows_cv['compact']} / {rows_cv['full']}) "
        f"-> small sample: prefer regularized/simple models and compare against the weekly model.")
if rows["full"] < 48:
    finding(f"Full feature set has only {rows['full']} usable months (< 48 threshold from Roadmap 6.2) -> weekly modeling is justified.")

# --------------------------------------------------------------------------- #
# Weekly
# --------------------------------------------------------------------------- #
section("6.3b FEATURES (weekly)")
bw = wk[["net_revenue"] + OPS_W].rename(columns={"net_revenue": "y"})
Fw = make_weekly_features(bw)
check_no_leakage(bw, make_weekly_features, "weekly")
WSET = ["t", "woy_sin", "woy_cos", "month", "quarter", "lag_1", "lag_2", "lag_3", "lag_4", "lag_8", "lag_13", "ma_4", "ma_8", "ma_13",
        "log_lag_1", "log_lag_4", "log_ma_4", "log_ma_13", "log_diff_lag1", "wow_lag1"]
WL = pd.concat([bw[["y"]], Fw], axis=1); WL["y_log"] = np.log1p(WL["y"])
WL["usable"] = WL[WSET].notna().all(axis=1)
WL["split"] = np.where(np.arange(len(WL)) >= len(WL) - args.holdout_weeks, "holdout", "train_cv")
WL = WL.rename(columns={"y": "target_net_revenue"}); WL.to_csv(DS / "weekly_ml_features.csv")
print(f"Weekly rows: {len(WL)} | usable: {int(WL['usable'].sum())} | holdout weeks: {args.holdout_weeks}")
finding(f"Weekly dataset: {len(WL)} complete weeks, {int(WL['usable'].sum())} usable -> ~{int(WL['usable'].sum())/max(rows['full'],1):.1f}x more observations than monthly.")

# --------------------------------------------------------------------------- #
# Dictionary & sets
# --------------------------------------------------------------------------- #
def describe(c):
    if c in ("t",): return ("calendar", "Time index (0 = first modeling period)")
    if c in ("year", "month", "quarter", "week_of_year"): return ("calendar", f"{c} of the target period (known in advance)")
    if c.startswith(("month_sin", "month_cos", "woy_")): return ("calendar", "Cyclical encoding of the period")
    if c in ("days_in_month", "weekend_days", "weekdays"): return ("calendar", "Calendar structure of the target month")
    if c.startswith("log_lag_"): return ("lag", f"log(Net Revenue) lagged {c.split('_')[-1]} periods")
    if c.startswith("lag_") and c != "lag_1_to_ma3": return ("lag", f"Net Revenue lagged {c.split('_')[-1]} periods")
    if c.startswith("log_ma_"): return ("rolling", f"Mean of log(Net Revenue) over previous {c.split('_')[-1]} periods (shift(1) first)")
    if c.startswith("ma_"): return ("rolling", f"Mean of previous {c.split('_')[-1]} periods (shift(1) first)")
    if c.startswith("std_"): return ("rolling", f"Std of previous {c.split('_')[-1]} periods (shift(1) first)")
    if c in ("mom_lag1", "wow_lag1"): return ("growth", "Growth of period t-1 vs t-2")
    if c == "yoy_lag1": return ("growth", "Growth of period t-1 vs t-13 (same month last year)")
    if c == "log_diff_lag1": return ("growth", "log growth of period t-1 vs t-2")
    if c == "momentum3": return ("growth", "Mean log growth over the 3 periods before t")
    if c == "lag1_to_ma3": return ("growth", "Last period relative to previous 3-period mean")
    if c.endswith("_lag1"): return ("operational", f"{c[:-5]} of period t-1 (previous period only)")
    return ("other", c)


dd = []
for c in Fm.columns:
    g_, d_ = describe(c); dd.append(dict(scope="monthly", feature=c, group=g_, description=d_, sets=",".join(k for k, v in SETS.items() if c in v)))
for c in Fw.columns:
    g_, d_ = describe(c); dd.append(dict(scope="weekly", feature=c, group=g_, description=d_, sets="weekly" if c in WSET else ""))
pd.DataFrame(dd).to_csv(DS / "feature_dictionary.csv", index=False)
json.dump({"monthly": SETS, "weekly": WSET, "targets": {"level": "target_net_revenue", "log": "y_log", "log_growth": "y_log_diff1", "per_day": "y_per_day"}},
          open(DS / "feature_sets.json", "w"), indent=2)
json.dump({"holdout_months": ML.index[-H:].tolist(), "train_cv_months": ML.index[:-H].tolist(), "holdout_weeks": args.holdout_weeks,
           "rule": "Holdout is evaluated ONCE at the end; scalers/encoders are fitted inside each CV fold on the training part only."},
          open(DS / "split_info.json", "w"), indent=2)

# --------------------------------------------------------------------------- #
# Diagnostics (for the modeling phase)
# --------------------------------------------------------------------------- #
section("DIAGNOSTICS")
fig, axs = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
x = np.arange(len(ML)); cols = np.where(ML["split"] == "holdout", "#e53e3e", "#2b6cb0")
axs[0].bar(x, ML["target_net_revenue"], color=cols); axs[0].set_title("Target: monthly Net Revenue (red = final holdout, touch once)")
axs[1].plot(x, ML["y_log"], color="#2b6cb0"); axs[1].axvspan(len(ML) - H - .5, len(ML) - .5, color="#e53e3e", alpha=.12)
axs[1].set_title("log(Net Revenue)"); axs[1].set_xticks(x[::4]); axs[1].set_xticklabels(ML.index[::4], rotation=60, fontsize=8)
plt.tight_layout(); plt.savefig(CH / "6_target_and_split.png"); plt.close()


def acf(s, nlags):
    s = s.dropna().values; s = s - s.mean(); den = (s ** 2).sum()
    return np.array([(s[:-k] * s[k:]).sum() / den for k in range(1, nlags + 1)]), len(s)


a1, n1 = acf(ML["y_log_diff1"], 24)
fig, ax = plt.subplots(figsize=(10, 4)); ax.bar(range(1, 25), a1, color="#2b6cb0")
ci = 1.96 / np.sqrt(n1); ax.axhline(ci, color="r", ls="--", lw=.8); ax.axhline(-ci, color="r", ls="--", lw=.8)
ax.set_title("ACF of monthly log growth (y_log_diff1) - bars beyond red lines = significant"); ax.set_xlabel("lag (months)")
plt.tight_layout(); plt.savefig(CH / "6_acf_log_growth.png"); plt.close()
sig = [int(i + 1) for i in np.where(np.abs(a1) > ci)[0]]
finding(f"Log-growth autocorrelation: significant lags = {sig or 'none'} (95% band +/-{ci:.2f}); "
        f"lag-1 = {a1[0]:.2f}, lag-12 = {a1[11]:.2f}.")
finding(f"Monthly log growth: mean {ML['y_log_diff1'].mean()*100:.1f}%/month, std {ML['y_log_diff1'].std()*100:.1f} pp -> "
        f"modeling log growth (stationary) is more promising than modeling the level.")

U = ML[ML["usable_full"]]
corr_lvl = U[FULL].corrwith(U["y_log"]).dropna(); corr_gr = U[FULL].corrwith(U["y_log_diff1"]).dropna()
fig, axs = plt.subplots(1, 2, figsize=(15, 7))
corr_lvl.reindex(corr_lvl.abs().sort_values().index).tail(15).plot.barh(ax=axs[0], color="#2b6cb0"); axs[0].set_title("Top |corr| with log level (trend-driven)")
corr_gr.reindex(corr_gr.abs().sort_values().index).tail(15).plot.barh(ax=axs[1], color="#dd6b20"); axs[1].set_title("Top |corr| with log growth (more informative)")
plt.tight_layout(); plt.savefig(CH / "6_feature_correlations.png"); plt.close()
finding("Features most related to log growth: " + ", ".join(f"{k} ({v:+.2f})" for k, v in corr_gr.reindex(corr_gr.abs().sort_values(ascending=False).index).head(5).items()) + ".")
const = [c for c in FULL if U[c].nunique() <= 1]
if const:
    print("  WARNING constant features:", const)

dim_c = ML["days_in_month"].corr(ML["y_log_diff1"])
finding(f"days_in_month correlates {dim_c:+.2f} with monthly log growth -> month length drives a large part of month-to-month swings "
        f"(e.g. February); try the per-day target (y_per_day) and multiply back by days_in_month.")
# Out-of-range warning for tree models
tr = ML[ML["split"] == "train_cv"]["target_net_revenue"]; ho = ML[ML["split"] == "holdout"]["target_net_revenue"]
over = (ho > tr.max()).mean() * 100
finding(f"{over:.0f}% of holdout months exceed the max Net Revenue seen in train/CV (${tr.max():,.0f}); holdout max = ${ho.max():,.0f} "
        f"-> tree models cannot extrapolate; model log-growth/detrended target or use linear/TS models alongside.")

# --------------------------------------------------------------------------- #
# Decisions & notes
# --------------------------------------------------------------------------- #
decide("Leakage control", "Features for t use data up to t-1 only; verified by perturbation test inside the script",
       "Roadmap 6.4; test will be reused in tests/ (Phase 10)")
decide("Target variants", "target_net_revenue (level), y_log, y_log_diff1 (log growth), y_per_day (calendar-adjusted)", "Series is exponential-like; log/growth targets are stationary")
decide("Feature sets", "calendar_only / compact / full_no_ops / full (monthly) + weekly set", f"Only {rows['full']} usable months with the full set")
decide("Holdout", f"Last {H} complete months ({ML.index[-H]} -> {ML.index[-1]}); weekly: last {args.holdout_weeks} weeks", "Roadmap 7.1; evaluate once")
decide("Scaling/encoding", "Not applied here; fit inside each CV fold", "Prevents leakage from scaler statistics")
decide("Category mix features", "Only selection-free summaries (HHI, top-3 share) of the previous month", "Choosing 'top-N categories' on full data would leak")
today = date.today().isoformat()
dl = DOCS / "decision_log.md"
with open(dl, "a", encoding="utf-8") as f:
    if not dl.exists() or dl.stat().st_size == 0:
        f.write("# Decision Log\n\n")
    f.write(f"\n## Phase 6 - Feature Engineering ({today})\n\n| Topic | Decision | Reason |\n|---|---|---|\n")
    for tp, d_, w in DECISIONS:
        f.write(f"| {tp} | {d_} | {w} |\n")
    f.write("\n**Information-timing caveat:** under the cohort basis, Net Revenue of month t-1 is only final after returns/cancellations "
            "settle (returns arrive a median 5.4 days, P95 8.5 days after creation). In production, lag-1 features must be taken after that settlement "
            "(~10 days into month t). The synthetic snapshot has final statuses, so this does not affect the current results.\n")
with open(DS / "Feature_Engineering_Report.md", "w", encoding="utf-8") as f:
    f.write(f"# Feature Engineering Report ({today})\n\n- Window: {valid[0]} -> {valid[-1]} ({len(valid)} months)\n"
            f"- Holdout: {', '.join(ML.index[-H:])}\n- Usable rows: {rows} (train/CV: {rows_cv})\n\n## Findings\n\n")
    for x_ in FINDINGS:
        f.write(f"- {x_}\n")
print(f"\nDone. Files in {DS}: " + ", ".join(sorted(p.name for p in DS.glob('*'))))
