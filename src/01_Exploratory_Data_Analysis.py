"""
01_Exploratory_Data_Analysis.py
Phase 4 - EDA  |  E-Commerce Revenue Forecasting & Annual Budget Planning

Run from the project root:   python src/01_Exploratory_Data_Analysis.py
Optional:                    python src/01_Exploratory_Data_Analysis.py --data "Final_Data" --out "outputs"

Order (per Roadmap v2):
  4.0 Month Completeness Audit  ->  4.1 Inspection  ->  4.2 Univariate  ->  4.3 Bivariate
  -> 4.4 Multivariate  ->  4.5 Time-Based  ->  4.6 Margin Structure Check
Outputs:
  outputs/charts/*.png | outputs/eda/*.csv | outputs/eda/EDA_Report.md
  docs/issues_list.md  | docs/decision_log.md (appended)
"""
import argparse
import warnings
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "axes.grid": True,
                     "grid.alpha": 0.25, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.figsize": (10, 5)})

# --------------------------------------------------------------------------- #
# Setup
# --------------------------------------------------------------------------- #
# Project root = parent of src/ (works no matter which folder PyCharm/terminal runs from)
_here = Path(__file__).resolve().parent
ROOT = _here.parent if _here.name.lower() == "src" else _here

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="Final_Data")
ap.add_argument("--out", default="outputs")
ap.add_argument("--docs", default="docs")
args = ap.parse_args()


def _p(x):
    x = Path(x)
    return x if x.is_absolute() else ROOT / x


DATA, OUT, DOCS = _p(args.data), _p(args.out), _p(args.docs)
if not (DATA / "cleaned_financial_transactions.csv").exists():
    raise SystemExit(f"Cannot find cleaned_financial_transactions.csv in: {DATA}\n"
                     f"Project root detected as: {ROOT}\nPass the folder explicitly: --data \"<path to Final_Data>\"")
CH, TB = OUT / "charts", OUT / "eda"
for p in (CH, TB, DOCS):
    p.mkdir(parents=True, exist_ok=True)

ISSUES, DECISIONS, FINDINGS = [], [], []


def issue(sev, area, text):
    ISSUES.append((sev, area, text)); print(f"  [ISSUE-{sev}] {area}: {text}")


def decide(topic, decision, why):
    DECISIONS.append((topic, decision, why)); print(f"  [DECISION] {topic}: {decision}")


def finding(text):
    FINDINGS.append(text); print(f"  [FINDING] {text}")


def save(name):
    plt.tight_layout(); plt.savefig(CH / f"{name}.png"); plt.close()


def money(x, _=None):
    return f"${x:,.0f}" if abs(x) < 1e6 else f"${x/1e6:,.1f}M"


def fmt_axis(ax, axis="y"):
    from matplotlib.ticker import FuncFormatter
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(FuncFormatter(money))


def section(t):
    print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)


# --------------------------------------------------------------------------- #
# Load
# --------------------------------------------------------------------------- #
section("LOADING")
fin = pd.read_csv(DATA / "cleaned_financial_transactions.csv")
users = pd.read_csv(DATA / "cleaned_users.csv")
orders = pd.read_csv(DATA / "cleaned_orders.csv")

for c in ["created_at", "shipped_at", "delivered_at", "returned_at"]:
    fin[c] = pd.to_datetime(fin[c], utc=True, errors="coerce").dt.tz_convert(None)
fin["created_date"] = fin["created_at"].dt.normalize()
fin["month"] = fin["created_at"].dt.to_period("M")
print(f"financial: {fin.shape} | users: {users.shape} | orders: {orders.shape}")

# --------------------------------------------------------------------------- #
# 4.0 Month Completeness Audit
# --------------------------------------------------------------------------- #
section("4.0 MONTH COMPLETENESS AUDIT")
dated = fin.dropna(subset=["created_at"])
dmin, dmax = dated["created_at"].min(), dated["created_at"].max()
print(f"Created range: {dmin}  ->  {dmax}")
print(f"Rows with NULL created_at: {fin['created_at'].isna().sum():,} "
      f"({fin['created_at'].isna().mean():.2%}) | revenue: ${fin.loc[fin['created_at'].isna(),'sale_price'].sum():,.0f}")

audit = (dated.groupby("month")
         .agg(items=("id", "count"), orders=("order_id", "nunique"),
              sale_price=("sale_price", "sum"),
              first_day=("created_date", "min"), last_day=("created_date", "max"),
              active_days=("created_date", "nunique"))
         .reset_index())
audit["month_start"] = audit["month"].dt.start_time
audit["month_end"] = audit["month"].dt.end_time.dt.normalize()
audit["days_in_month"] = audit["month"].dt.days_in_month
audit["calendar_complete"] = (audit["first_day"] <= audit["month_start"] + pd.Timedelta(days=1)) & \
                             (audit["last_day"] >= audit["month_end"] - pd.Timedelta(days=1))
audit["coverage_pct"] = audit["active_days"] / audit["days_in_month"]
audit["items_mom_%"] = audit["items"].pct_change() * 100
# anomaly flag: rolling-median ratio (robust to strong growth trend)
audit["vs_neighbours"] = audit["items"] / audit["items"].rolling(5, center=True, min_periods=3).median()
audit["anomaly_flag"] = (audit["vs_neighbours"] < 0.75) & audit["calendar_complete"]
audit["is_complete"] = audit["calendar_complete"]
audit["month"] = audit["month"].astype(str)
audit.drop(columns=["month_start", "month_end"]).to_csv(TB / "month_completeness.csv", index=False)

partial = audit.loc[~audit["is_complete"], "month"].tolist()
valid = audit.loc[audit["is_complete"], "month"].tolist()
print(f"Total months: {len(audit)} | complete: {len(valid)} | partial: {partial}")
print(audit.loc[audit["anomaly_flag"], ["month", "items", "vs_neighbours"]].to_string(index=False))

pd.Series(valid, name="month").to_csv(TB / "valid_months_for_modeling.csv", index=False)
decide("Valid modeling months", f"{valid[0]} -> {valid[-1]} ({len(valid)} months)",
       f"Partial months excluded: {partial}")
if partial:
    issue("HIGH", "Month completeness", f"Partial months {partial} must be excluded from Train/Test.")
if len(valid) < 48:
    issue("MEDIUM", "Sample size", f"Only {len(valid)} complete months -> consider weekly modeling.")

fig, ax = plt.subplots()
colors = ["#2b6cb0" if c else "#e53e3e" for c in audit["is_complete"]]
ax.bar(audit["month"], audit["items"], color=colors)
ax.set_xticks(range(0, len(audit), 3)); ax.set_xticklabels(audit["month"][::3], rotation=60, fontsize=8)
ax.set_title("Items per month  (red = partial month)"); ax.set_ylabel("Items")
save("4_0_month_completeness")

# Can null created_at be recovered from orders table?
miss_ids = fin.loc[fin["created_at"].isna(), "order_id"].unique()
o_dates = pd.to_datetime(orders.set_index("order_id")["created_at"], utc=True, errors="coerce")
recoverable = o_dates.reindex(miss_ids).notna().sum()
print(f"Orders with null item-level created_at: {len(miss_ids):,} | recoverable from orders table: {recoverable:,}")
if recoverable:
    decide("Recover created_at", "Fill from orders.created_at where available", f"{recoverable:,} orders recoverable")
    fill = o_dates.reindex(fin["order_id"]).dt.tz_convert(None).values
    mask = fin["created_at"].isna()
    fin.loc[mask, "created_at"] = pd.Series(fill, index=fin.index)[mask]
    fin["created_date"] = fin["created_at"].dt.normalize()
    fin["month"] = fin["created_at"].dt.to_period("M")
    print(f"Remaining null created_at after recovery: {fin['created_at'].isna().sum():,}")

n_null = fin["created_at"].isna().sum()
if n_null:
    issue("MEDIUM", "Missing created_at",
          f"{n_null:,} items ({n_null/len(fin):.1%}) have no created_at and it is NOT recoverable from orders.created_at -> "
          "excluded from all time-based analysis/modeling (these rows also lack shipped/delivered dates). "
          "Document the revenue gap vs. total in the Revenue Policy.")
    decide("Null created_at", "Exclude from time series; keep for non-time analysis", f"{n_null:,} items, unrecoverable")
fin["is_valid_month"] = fin["month"].astype(str).isin(valid)

# --------------------------------------------------------------------------- #
# 4.1 Inspection
# --------------------------------------------------------------------------- #
section("4.1 DATA LOADING & INSPECTION")
num_cols = ["sale_price", "unit_cost", "retail_price", "gross_profit"]
desc = fin[num_cols].describe(percentiles=[.01, .05, .25, .5, .75, .95, .99]).T
desc.to_csv(TB / "numeric_summary.csv")
print(desc.round(2).to_string())
miss = fin.isna().sum().to_frame("missing"); miss["pct"] = miss["missing"] / len(fin) * 100
miss.to_csv(TB / "missing_values.csv")
print(miss[miss.missing > 0].round(2).to_string())

# Consistency checks
print("\nConsistency checks")
rev_eq = np.isclose(fin["revenue"], fin["sale_price"]).all()
print(f"  revenue == sale_price for all rows: {rev_eq}")
if rev_eq:
    issue("HIGH", "Revenue column",
          "'revenue' equals sale_price for ALL rows (incl. Cancelled/Returned) -> it is Gross Sales, not realized revenue. "
          "Net Revenue must be rebuilt in Phase 5 per the Revenue Policy.")
gp_err = (fin["gross_profit"] - (fin["sale_price"] - fin["unit_cost"])).abs().max()
print(f"  max |gross_profit - (sale_price - unit_cost)| = {gp_err:.2e}")
st = fin["status"].value_counts()
ret_no_date = ((fin["status"] == "Returned") & fin["returned_at"].isna()).sum()
comp_no_ship = ((fin["status"] == "Complete") & fin["shipped_at"].isna()).sum()
print(f"  Returned w/o returned_at: {ret_no_date:,} | Complete w/o shipped_at: {comp_no_ship:,}")
if ret_no_date:
    issue("MEDIUM", "Returns date", f"{ret_no_date:,} Returned items have no returned_at -> cannot date their deduction exactly.")
if comp_no_ship:
    issue("LOW", "Lifecycle", f"{comp_no_ship:,} Complete items have no shipped_at (likely the null created_at group).")
for c in ["brand", "product_name"]:
    n = fin[c].isna().sum()
    if n:
        issue("LOW", "Missing text", f"{c}: {n:,} nulls ({n/len(fin):.2%}) -> fill 'Unknown' for brand analysis.")
fin["brand"] = fin["brand"].fillna("Unknown")

# Outliers (flag only - no deletion)
print("\nOutliers (IQR) - flagged, NOT removed")
rows = []
for c in ["sale_price", "unit_cost", "gross_profit"]:
    q1, q3 = fin[c].quantile([.25, .75]); iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    n = ((fin[c] < lo) | (fin[c] > hi)).sum()
    rows.append(dict(column=c, lower=lo, upper=hi, n_outliers=n, pct=n / len(fin) * 100,
                     p99=fin[c].quantile(.99), max=fin[c].max(),
                     revenue_share_of_outliers=fin.loc[fin[c] > hi, "sale_price"].sum() / fin["sale_price"].sum() * 100))
out_tbl = pd.DataFrame(rows); out_tbl.to_csv(TB / "outliers_iqr.csv", index=False)
print(out_tbl.round(2).to_string(index=False))
top_sp = fin.nlargest(10, "sale_price")[["id", "product_name", "category", "sale_price", "unit_cost", "status"]]
top_sp.to_csv(TB / "top_sale_price_items.csv", index=False)
if fin["sale_price"].max() > 5 * fin["sale_price"].quantile(.99):
    issue("LOW", "Outliers", f"Max sale_price {fin['sale_price'].max():,.0f} vs P99 {fin['sale_price'].quantile(.99):,.0f} "
                             "-> kept (valid luxury products); documented, not removed.")
decide("Outliers", "Keep all high-price items", "They are real products; check top_sale_price_items.csv")
tiny = (fin["sale_price"] < 1).sum()
if tiny:
    issue("LOW", "Tiny prices", f"{tiny:,} items with sale_price < $1 (min {fin['sale_price'].min():.2f}) - review.")

# --------------------------------------------------------------------------- #
# 4.2 Univariate
# --------------------------------------------------------------------------- #
section("4.2 UNIVARIATE")
fig, axs = plt.subplots(1, 3, figsize=(15, 4.5))
for ax, c in zip(axs, ["sale_price", "unit_cost", "gross_profit"]):
    ax.hist(fin[c].clip(upper=fin[c].quantile(.99)), bins=60, color="#2b6cb0", alpha=.85)
    ax.set_title(f"{c} (clipped at P99)")
save("4_2_numeric_distributions")

fig, ax = plt.subplots()
ax.hist(np.log1p(fin["sale_price"]), bins=60, color="#805ad5", alpha=.85)
ax.set_title("log(1 + sale_price) - right skew check")
save("4_2_sale_price_log")
skew = fin["sale_price"].skew(); finding(f"sale_price skewness = {skew:.2f} (right-skewed; use log or robust stats for price work).")

st_tbl = fin.groupby("status").agg(items=("id", "count"), sale_price=("sale_price", "sum"))
st_tbl["items_%"] = st_tbl["items"] / st_tbl["items"].sum() * 100
st_tbl["value_%"] = st_tbl["sale_price"] / st_tbl["sale_price"].sum() * 100
st_tbl.to_csv(TB / "status_summary.csv"); print(st_tbl.round(2).to_string())
fig, ax = plt.subplots(figsize=(8, 4.5)); st_tbl["items"].sort_values().plot.barh(ax=ax, color="#2b6cb0")
ax.set_title("Items by status"); save("4_2_status_counts")
finding(f"Cancelled = {st_tbl.loc['Cancelled','value_%']:.1f}% and Returned = {st_tbl.loc['Returned','value_%']:.1f}% of gross sale value; "
        f"Processing+Shipped = {st_tbl.loc[['Processing','Shipped'],'value_%'].sum():.1f}% (not final yet).")

for col, name in [("category", "category"), ("department", "department")]:
    t = fin.groupby(col)["sale_price"].agg(["count", "sum"]).sort_values("sum")
    fig, ax = plt.subplots(figsize=(9, max(3, .3 * len(t) + 1.5)))
    t["sum"].plot.barh(ax=ax, color="#2b6cb0"); fmt_axis(ax, "x"); ax.set_title(f"Gross sale value by {name}")
    save(f"4_2_{name}_revenue"); t.sort_values("sum", ascending=False).to_csv(TB / f"{name}_summary.csv")
print(f"Categories: {fin['category'].nunique()} | Departments: {fin['department'].nunique()} | Brands: {fin['brand'].nunique():,}")

u = users.copy()
u["age_group"] = pd.cut(u["age"], [0, 17, 24, 34, 44, 54, 64, 120], labels=["<18", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"])
fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
u["age"].hist(bins=40, ax=axs[0], color="#2b6cb0"); axs[0].set_title("Customer age")
ctry = u["country"].value_counts().head(10).sort_values(); ctry.plot.barh(ax=axs[1], color="#2b6cb0"); axs[1].set_title("Top 10 customer countries")
save("4_2_customers_age_country")
print(u["age"].describe().round(1).to_string())
if (u["age"] < 12).any() or (u["age"] > 90).any():
    issue("LOW", "Age", "Ages outside 12-90 exist (synthetic data) - review before using age in segmentation.")
print(u["traffic_source"].value_counts(normalize=True).round(3).to_string())

# --------------------------------------------------------------------------- #
# 4.3 Bivariate
# --------------------------------------------------------------------------- #
section("4.3 BIVARIATE")
samp = fin.sample(min(20000, len(fin)), random_state=42)
fig, ax = plt.subplots(figsize=(7, 6)); ax.scatter(samp["unit_cost"], samp["sale_price"], s=4, alpha=.3, color="#2b6cb0")
ax.set_xlabel("unit_cost"); ax.set_ylabel("sale_price"); ax.set_title("Sale price vs Cost (20k sample)"); save("4_3_price_vs_cost")
corr = fin[["sale_price", "unit_cost", "gross_profit", "retail_price"]].corr()
corr.to_csv(TB / "correlations.csv"); print(corr.round(3).to_string())

cat = fin.groupby("category").agg(items=("id", "count"), gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"),
                                  avg_price=("sale_price", "mean"))
cat["margin_%"] = cat["gross_profit"] / cat["gross_sales"] * 100
cat["sales_share_%"] = cat["gross_sales"] / cat["gross_sales"].sum() * 100
cat = cat.sort_values("gross_sales", ascending=False); cat.to_csv(TB / "category_performance.csv"); print(cat.round(2).head(10).to_string())
fig, ax1 = plt.subplots(figsize=(11, 6)); top = cat.head(15).iloc[::-1]
ax1.barh(top.index, top["gross_sales"], color="#2b6cb0"); fmt_axis(ax1, "x"); ax1.set_title("Top 15 categories: gross sales")
save("4_3_category_vs_revenue")
finding(f"Top category by sales: {cat.index[0]} ({cat.iloc[0]['sales_share_%']:.1f}%). Top-5 share = {cat['sales_share_%'].head(5).sum():.1f}%.")

dep = fin.groupby("department").agg(gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"))
dep["margin_%"] = dep["gross_profit"] / dep["gross_sales"] * 100; dep.to_csv(TB / "department_performance.csv"); print(dep.round(2).to_string())
fig, ax = plt.subplots(figsize=(7, 4.5)); dep["gross_profit"].plot.bar(ax=ax, color="#38a169"); fmt_axis(ax); ax.set_title("Gross profit by department")
plt.xticks(rotation=0); save("4_3_department_vs_gp")

stat = fin.groupby("status")["sale_price"].agg(["count", "sum", "mean", "median"]); stat.to_csv(TB / "status_vs_revenue.csv")
fig, ax = plt.subplots(figsize=(8, 4.5)); stat["sum"].plot.bar(ax=ax, color="#2b6cb0"); fmt_axis(ax); ax.set_title("Gross sale value by status")
plt.xticks(rotation=0); save("4_3_status_vs_revenue")

# Age vs spending (customer level, all statuses & non-cancelled)
valid_sales = fin[~fin["status"].isin(["Cancelled", "Returned"])]
cust = valid_sales.groupby("user_id").agg(spend=("sale_price", "sum"), items=("id", "count")).reset_index().merge(
    u[["id", "age", "age_group", "gender", "country"]], left_on="user_id", right_on="id", how="left")
age_tbl = cust.groupby("age_group", observed=True).agg(customers=("user_id", "count"), avg_spend=("spend", "mean"), median_spend=("spend", "median"))
age_tbl.to_csv(TB / "age_vs_spending.csv"); print(age_tbl.round(2).to_string())
fig, ax = plt.subplots(figsize=(8, 4.5)); age_tbl["avg_spend"].plot.bar(ax=ax, color="#dd6b20"); ax.set_title("Avg customer spend by age group (excl. Cancelled/Returned)")
plt.xticks(rotation=0); save("4_3_age_vs_spending")
spread = age_tbl["avg_spend"].max() / age_tbl["avg_spend"].min()
finding(f"Age-group avg spend ratio (max/min) = {spread:.2f}x -> {'meaningful' if spread > 1.3 else 'weak'} age effect.")

# --------------------------------------------------------------------------- #
# 4.4 Multivariate
# --------------------------------------------------------------------------- #
section("4.4 MULTIVARIATE")
pv = fin.pivot_table(index="category", columns="department", values="sale_price", aggfunc="sum", fill_value=0)
pv.to_csv(TB / "category_x_department_sales.csv")
fig, ax = plt.subplots(figsize=(7, 9)); im = ax.imshow(pv.values, aspect="auto", cmap="Blues")
ax.set_xticks(range(pv.shape[1])); ax.set_xticklabels(pv.columns); ax.set_yticks(range(pv.shape[0])); ax.set_yticklabels(pv.index, fontsize=8)
ax.grid(False); plt.colorbar(im, ax=ax); ax.set_title("Gross sales: Category x Department"); save("4_4_category_department_heatmap")

brand = fin.groupby(["brand"]).agg(gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"), items=("id", "count"))
brand["margin_%"] = brand["gross_profit"] / brand["gross_sales"] * 100
brand = brand.sort_values("gross_profit", ascending=False); brand.to_csv(TB / "brand_performance.csv")
fig, ax = plt.subplots(figsize=(9, 6)); brand.head(15).iloc[::-1]["gross_profit"].plot.barh(ax=ax, color="#38a169"); fmt_axis(ax, "x")
ax.set_title("Top 15 brands by gross profit"); save("4_4_brand_gross_profit")

cg = fin.groupby(["category", "brand"])["gross_profit"].sum().sort_values(ascending=False).head(20)
cg.to_csv(TB / "category_brand_gross_profit_top20.csv")

if fin["month"].notna().any():
    sm = fin[fin["is_valid_month"]].pivot_table(index="month", columns="status", values="id", aggfunc="count", fill_value=0)
    sm_pct = sm.div(sm.sum(axis=1), axis=0) * 100
    sm_pct.to_csv(TB / "status_mix_by_month.csv")
    fig, ax = plt.subplots(figsize=(12, 5)); sm_pct.plot.area(ax=ax, alpha=.85, cmap="tab10")
    ax.set_title("Order status mix by month (% of items)"); ax.set_ylabel("%"); save("4_4_status_mix_by_month")
    recent = sm_pct.tail(3).round(1)
    print("Last 3 valid months status mix (%):\n", recent.to_string())
    pending_recent = sm_pct[["Processing", "Shipped"]].sum(axis=1).tail(3).mean()
    pending_old = sm_pct[["Processing", "Shipped"]].sum(axis=1).iloc[:-12].mean()
    print(f"Pending share (Processing+Shipped): last 3 months {pending_recent:.1f}% vs earlier {pending_old:.1f}%")
    if pending_recent > pending_old + 5:
        issue("HIGH", "Status maturity",
              f"Recent months have more Processing/Shipped items ({pending_recent:.1f}% vs {pending_old:.1f}% earlier) -> "
              "statuses are not final; Net Revenue of recent months will be biased unless the Policy handles it.")
    else:
        finding(f"Pending share is stable ({pending_old:.1f}% earlier vs {pending_recent:.1f}% recent) -> status is not a recency artifact; "
                "it looks like a random synthetic status assignment, not a real lifecycle.")

# --------------------------------------------------------------------------- #
# 4.5 Time-based
# --------------------------------------------------------------------------- #
section("4.5 TIME-BASED ANALYSIS")
t = fin.dropna(subset=["created_at"]).copy()
t["week"] = t["created_at"].dt.to_period("W-SUN").dt.start_time
daily = t.groupby("created_date").agg(gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"), orders=("order_id", "nunique"))
weekly = t.groupby("week").agg(gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"), orders=("order_id", "nunique"))
monthly = t.groupby("month").agg(gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"), orders=("order_id", "nunique"), items=("id", "count"))
monthly.index = monthly.index.astype(str); monthly["is_complete"] = monthly.index.isin(valid)
monthly["aov"] = monthly["gross_sales"] / monthly["orders"]
monthly["mom_%"] = monthly["gross_sales"].pct_change() * 100
monthly["yoy_%"] = monthly["gross_sales"].pct_change(12) * 100
t["quarter"] = t["created_at"].dt.to_period("Q"); t["year"] = t["created_at"].dt.year
quarterly = t.groupby("quarter").agg(gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"), orders=("order_id", "nunique"))
yearly = t.groupby("year").agg(gross_sales=("sale_price", "sum"), gross_profit=("gross_profit", "sum"), orders=("order_id", "nunique"))
yearly["yoy_%"] = yearly["gross_sales"].pct_change() * 100
yearly["note"] = ""; yearly.loc[yearly.index.isin([t["year"].min(), t["year"].max()]), "note"] = "partial year - YoY not meaningful"
for n, d in [("daily", daily), ("weekly", weekly), ("monthly", monthly), ("quarterly", quarterly), ("yearly", yearly)]:
    d.to_csv(TB / f"revenue_{n}.csv")
print(yearly.round(1).to_string())

fig, ax = plt.subplots(figsize=(12, 5))
w = weekly.copy()
ax.plot(w.index, w["gross_sales"], color="#2b6cb0", lw=1.2); fmt_axis(ax); ax.set_title("Weekly gross sales (first/last weeks are partial)")
save("4_5_weekly_revenue")

fig, ax = plt.subplots(figsize=(12, 5))
mc = monthly.copy(); cols = np.where(mc["is_complete"], "#2b6cb0", "#e53e3e")
ax.bar(mc.index, mc["gross_sales"], color=cols); ax.plot(mc.index, mc["gross_sales"], color="#1a365d", lw=1)
ax.set_xticks(range(0, len(mc), 3)); ax.set_xticklabels(mc.index[::3], rotation=60, fontsize=8); fmt_axis(ax)
ax.set_title("Monthly gross sales  (red = partial month)"); save("4_5_monthly_revenue")

fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
yearly["gross_sales"].plot.bar(ax=axs[0], color="#2b6cb0"); fmt_axis(axs[0]); axs[0].set_title("Yearly gross sales (2019 & 2024 partial)")
quarterly["gross_sales"].plot.bar(ax=axs[1], color="#2b6cb0"); fmt_axis(axs[1]); axs[1].set_title("Quarterly gross sales")
axs[1].set_xticks(range(0, len(quarterly), 2)); axs[1].set_xticklabels([str(q) for q in quarterly.index][::2], rotation=60, fontsize=8)
save("4_5_yearly_quarterly")

cm = monthly[monthly["is_complete"]].copy()
yoy_med = cm["yoy_%"].dropna()
finding(f"Strong growth: median YoY = {yoy_med.median():.0f}% | latest complete-month YoY = {yoy_med.iloc[-1]:.0f}% -> series is highly non-stationary (trend dominates).")
issue("MEDIUM", "Non-stationarity", "Exponential-like growth -> models need log transform / differencing / trend-aware features; "
                                    "tree models cannot extrapolate beyond the training range.")

# Seasonality: detrend with centered 12m rolling mean (ratio-to-moving-average)
s = cm["gross_sales"].copy(); s.index = pd.PeriodIndex(s.index, freq="M")
ma = s.rolling(12, center=True).mean().rolling(2).mean().shift(-1)  # centered 2x12 MA
ratio = (s / ma).dropna()
sea = ratio.groupby(ratio.index.month).agg(["mean", "std", "count"]).rename_axis("month_of_year")
sea.to_csv(TB / "seasonality_index.csv"); print(sea.round(3).to_string())
fig, ax = plt.subplots(figsize=(9, 4.5)); ax.bar(sea.index, sea["mean"], yerr=sea["std"], color="#2b6cb0", capsize=3)
ax.axhline(1, color="k", lw=.8); ax.set_xticks(range(1, 13)); ax.set_title("Seasonality index (ratio to centered 12m MA; error bar = std)")
save("4_5_seasonality_index")
peak, trough = sea["mean"].idxmax(), sea["mean"].idxmin()
finding(f"Seasonality: peak month = {peak} ({sea['mean'].max():.2f}x), trough = {trough} ({sea['mean'].min():.2f}x).")

# month-of-year x year heatmap of MoM growth to expose repeated pattern
mom = cm["mom_%"].copy(); mom.index = pd.PeriodIndex(mom.index, freq="M")
hm = mom.to_frame("g").assign(y=mom.index.year, m=mom.index.month).pivot(index="y", columns="m", values="g")
fig, ax = plt.subplots(figsize=(11, 4)); im = ax.imshow(hm.values, cmap="RdYlGn", aspect="auto", vmin=-30, vmax=30)
ax.set_xticks(range(12)); ax.set_xticklabels(range(1, 13)); ax.set_yticks(range(len(hm))); ax.set_yticklabels(hm.index); ax.grid(False)
for (i, j), v in np.ndenumerate(hm.values):
    if not np.isnan(v): ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7)
plt.colorbar(im, ax=ax); ax.set_title("MoM growth % (complete months)"); save("4_5_mom_heatmap")

# Created vs Delivered date basis
dl = t.dropna(subset=["delivered_at"]).copy()
dl["lag_days"] = (dl["delivered_at"] - dl["created_at"]).dt.total_seconds() / 86400
dl["delivered_month"] = dl["delivered_at"].dt.to_period("M")
shift = (dl["delivered_month"] != dl["month"]).mean() * 100
print(f"Created->Delivered lag (days): mean {dl['lag_days'].mean():.1f} | median {dl['lag_days'].median():.1f} | P95 {dl['lag_days'].quantile(.95):.1f} | max {dl['lag_days'].max():.1f}")
print(f"Delivered items landing in a different month than created: {shift:.1f}%")
fig, ax = plt.subplots(figsize=(8, 4.5)); dl["lag_days"].hist(bins=50, ax=ax, color="#2b6cb0"); ax.set_title("Created -> Delivered lag (days)")
save("4_5_created_to_delivered_lag")
if "returned_at" in t:
    rt = t.dropna(subset=["returned_at"]).copy(); rt["ret_lag"] = (rt["returned_at"] - rt["created_at"]).dt.total_seconds() / 86400
    print(f"Created->Returned lag (days): median {rt['ret_lag'].median():.1f} | P95 {rt['ret_lag'].quantile(.95):.1f}")
delivered_share = fin["delivered_at"].notna().mean() * 100
finding(f"Only {delivered_share:.1f}% of items have delivered_at (Complete only) vs {fin['shipped_at'].notna().mean()*100:.1f}% shipped. "
        f"Delivered-basis revenue would drop most Shipped/Processing items and create a data-maturity bias.")
decide("Date basis (recommendation for Phase 5.0)", "Created date as the revenue date basis",
       f"delivered_at exists for only {delivered_share:.0f}% of items; {shift:.0f}% of delivered items cross a month boundary; "
       "Created gives full coverage and no recency truncation. Final sign-off in docs/revenue_policy.md.")

# Orders per month by status (complete months)
# day-of-week / hour pattern
t["dow"] = t["created_at"].dt.day_name()
dow = t.groupby("dow")["sale_price"].sum().reindex(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
fig, ax = plt.subplots(figsize=(8, 4)); dow.plot.bar(ax=ax, color="#2b6cb0"); fmt_axis(ax); ax.set_title("Gross sales by weekday"); plt.xticks(rotation=30)
save("4_5_weekday"); dow_spread = dow.max() / dow.min(); finding(f"Weekday effect (max/min) = {dow_spread:.2f}x.")

# --------------------------------------------------------------------------- #
# 4.6 Margin structure
# --------------------------------------------------------------------------- #
section("4.6 MARGIN STRUCTURE CHECK")
fin["margin_pct"] = fin["gross_profit"] / fin["sale_price"] * 100
print(fin["margin_pct"].describe().round(2).to_string())
fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
fin["margin_pct"].hist(bins=60, ax=axs[0], color="#2b6cb0"); axs[0].set_title("Item gross margin % distribution")
top_cats = cat.head(12).index
bp = [fin.loc[fin["category"] == c, "margin_pct"].values for c in top_cats]
axs[1].boxplot(bp, showfliers=False); axs[1].set_xticks(range(1, len(top_cats) + 1)); axs[1].set_xticklabels(top_cats); axs[1].tick_params(axis="x", rotation=70); axs[1].set_title("Margin % by category (top 12)")
save("4_6_margin_distribution")

cat_margin = cat["margin_%"]
print(f"Category margin range: {cat_margin.min():.1f}% - {cat_margin.max():.1f}% (std {cat_margin.std():.2f} pp)")
mm = monthly[monthly["is_complete"]].assign(margin=lambda d: d["gross_profit"] / d["gross_sales"] * 100)
print(f"Monthly overall margin: min {mm['margin'].min():.2f}% | max {mm['margin'].max():.2f}% | std {mm['margin'].std():.2f} pp")
fig, ax = plt.subplots(figsize=(12, 4)); ax.plot(mm.index, mm["margin"], color="#38a169"); ax.set_xticks(range(0, len(mm), 3))
ax.set_xticklabels(mm.index[::3], rotation=60, fontsize=8); ax.set_title("Monthly gross margin %"); ax.set_ylabel("%")
save("4_6_monthly_margin")

# Mix vs rate decomposition: how much of monthly margin variance is due to category mix?
mc_ = t[t["is_valid_month"]].groupby(["month", "category"]).agg(s=("sale_price", "sum"), g=("gross_profit", "sum")).reset_index()
mc_["month"] = mc_["month"].astype(str)
base_rate = cat["margin_%"] / 100
mc_["exp_g"] = mc_["s"] * mc_["category"].map(base_rate)
mix_only = mc_.groupby("month").apply(lambda d: d["exp_g"].sum() / d["s"].sum() * 100)
actual = mc_.groupby("month").apply(lambda d: d["g"].sum() / d["s"].sum() * 100)
corr_mix = np.corrcoef(mix_only, actual)[0, 1]
print(f"Corr(actual monthly margin, margin implied by category mix only) = {corr_mix:.2f}")
print(f"R^2 (monthly margin explained by category mix alone) = {corr_mix**2:.0%}")
pd.DataFrame({"actual_margin_%": actual, "mix_implied_margin_%": mix_only}).to_csv(TB / "margin_mix_decomposition.csv")

if mm["margin"].std() < 1.0:
    finding(f"Overall margin is nearly flat (std {mm['margin'].std():.2f} pp) -> a single Cost Ratio ({1 - mm['margin'].mean()/100:.3f}) is acceptable at total level.")
    decide("COGS budgeting (for Phase 8)", "Budget COGS with a stable cost ratio, validated by category mix",
           f"Monthly margin std = {mm['margin'].std():.2f} pp")
else:
    issue("MEDIUM", "Margin drift", f"Monthly margin std {mm['margin'].std():.2f} pp -> model COGS by category.")
if cat_margin.max() - cat_margin.min() > 5:
    finding(f"Category margins differ ({cat_margin.min():.1f}%-{cat_margin.max():.1f}%) -> Mix matters; COGS should be category-based.")
else:
    finding(f"Category margins are tight ({cat_margin.min():.1f}%-{cat_margin.max():.1f}%) -> insight is in Mix/volume, not margin rate.")
issue("INFO", "Synthetic data", "theLook is synthetic: item-level margins/status are generator-driven; don't over-interpret business causality.")

# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #
section("WRITING REPORTS")
today = date.today().isoformat()
sev_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}
with open(DOCS / "issues_list.md", "w", encoding="utf-8") as f:
    f.write(f"# Issues List - EDA (generated {today})\n\n| # | Severity | Area | Issue |\n|---|---|---|---|\n")
    for i, (s_, a, tx) in enumerate(sorted(ISSUES, key=lambda x: sev_order[x[0]]), 1):
        f.write(f"| {i} | {s_} | {a} | {tx} |\n")
dl_path = DOCS / "decision_log.md"
new = not dl_path.exists()
with open(dl_path, "a", encoding="utf-8") as f:
    if new:
        f.write("# Decision Log\n\n")
    f.write(f"\n## Phase 4 - EDA ({today})\n\n| Topic | Decision | Reason |\n|---|---|---|\n")
    for tp, d, w_ in DECISIONS:
        f.write(f"| {tp} | {d} | {w_} |\n")
with open(TB / "EDA_Report.md", "w", encoding="utf-8") as f:
    f.write(f"# EDA Report (generated {today})\n\n")
    f.write(f"- Rows (items): {len(fin):,} | Orders: {fin['order_id'].nunique():,} | Customers: {fin['user_id'].nunique():,}\n")
    f.write(f"- Created range: {dmin:%Y-%m-%d} -> {dmax:%Y-%m-%d} | Complete months: {len(valid)} ({valid[0]} -> {valid[-1]})\n")
    f.write(f"- Partial months: {', '.join(partial) or 'none'}\n\n## Key Findings\n\n")
    for x in FINDINGS:
        f.write(f"- {x}\n")
    f.write("\n## Issues\n\nSee docs/issues_list.md\n\n## Decisions\n\nSee docs/decision_log.md\n\n## Charts\n\n")
    for p in sorted(CH.glob("*.png")):
        f.write(f"- charts/{p.name}\n")

print(f"\nDone. Charts: {len(list(CH.glob('*.png')))} | Tables in {TB} | Issues: {len(ISSUES)} | Decisions: {len(DECISIONS)}")
