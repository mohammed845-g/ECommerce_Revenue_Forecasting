"""
02_Financial_Analysis.py
Phase 5 - Financial Analysis & Business Insights | E-Commerce Revenue Forecasting & Annual Budget Planning

Applies docs/revenue_policy.md (v1.0):
  - Date basis      : created_at (month of order creation)
  - Net Revenue     : Gross Sales - Cancelled - Returned   (Returned deducted in the ORIGINAL created month)
  - Processing/Shipped are counted in Net Revenue (documented assumption)
  - Rows without created_at are excluded from time analysis (reported in the reconciliation)
  - Modeling window : complete months only (read from outputs/eda/valid_months_for_modeling.csv)

Run from anywhere:  python src/02_Financial_Analysis.py
Outputs:
  outputs/charts/5_*.png | outputs/financial/*.csv | outputs/financial/Financial_Analysis_Report.md
  outputs/financial/kpis.csv | docs/decision_log.md (appended)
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
from matplotlib.ticker import FuncFormatter

warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.figsize": (11, 5)})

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
    raise SystemExit(f"Cannot find cleaned_financial_transactions.csv in: {DATA}")
CH, FN, EDA = OUT / "charts", OUT / "financial", OUT / "eda"
for p in (CH, FN, DOCS):
    p.mkdir(parents=True, exist_ok=True)

FINDINGS, DECISIONS, KPIS = [], [], []


def finding(t):
    FINDINGS.append(t); print(f"  [FINDING] {t}")


def decide(topic, d, why):
    DECISIONS.append((topic, d, why)); print(f"  [DECISION] {topic}: {d}")


def kpi(name, value, unit="", note=""):
    KPIS.append(dict(kpi=name, value=value, unit=unit, note=note))


def save(n):
    plt.tight_layout(); plt.savefig(CH / f"{n}.png"); plt.close()


def money(x, _=None):
    return f"${x:,.0f}" if abs(x) < 1e6 else f"${x/1e6:,.1f}M"


def fm(ax, axis="y"):
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(FuncFormatter(money))


def section(t):
    print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)


# --------------------------------------------------------------------------- #
# 5.0 Apply the Revenue Policy
# --------------------------------------------------------------------------- #
section("5.0 APPLY REVENUE POLICY")
fin = pd.read_csv(DATA / "cleaned_financial_transactions.csv")
users = pd.read_csv(DATA / "cleaned_users.csv")
for c in ["created_at", "returned_at"]:
    fin[c] = pd.to_datetime(fin[c], utc=True, errors="coerce").dt.tz_convert(None)
fin["brand"] = fin["brand"].fillna("Unknown")
fin["month"] = fin["created_at"].dt.to_period("M")

vm_path = EDA / "valid_months_for_modeling.csv"
if vm_path.exists():
    valid = pd.read_csv(vm_path)["month"].tolist()
else:  # fallback: calendar completeness
    d = fin.dropna(subset=["created_at"])
    first, last = d["created_at"].min(), d["created_at"].max()
    ms = sorted(d["month"].unique())
    valid = [str(m) for m in ms if not ((m == ms[0] and first.day > 2) or (m == ms[-1] and last.day < m.days_in_month - 1))]
    print("valid_months file not found -> recomputed from calendar rule")
valid_p = pd.PeriodIndex(valid, freq="M")
print(f"Valid modeling months: {valid[0]} -> {valid[-1]} ({len(valid)})")

fin["is_cancelled"] = fin["status"].eq("Cancelled")
fin["is_returned"] = fin["status"].eq("Returned")
fin["is_net"] = ~(fin["is_cancelled"] | fin["is_returned"])
fin["gross"] = fin["sale_price"]
fin["cancelled"] = np.where(fin["is_cancelled"], fin["sale_price"], 0.0)
fin["returned"] = np.where(fin["is_returned"], fin["sale_price"], 0.0)
fin["net_revenue"] = fin["gross"] - fin["cancelled"] - fin["returned"]
fin["cogs"] = np.where(fin["is_net"], fin["unit_cost"], 0.0)
fin["net_gp"] = fin["net_revenue"] - fin["cogs"]

dated = fin[fin["month"].notna()].copy()
V = dated[dated["month"].isin(valid_p)].copy()      # modeling window
print(f"All rows {len(fin):,} | dated {len(dated):,} | valid-window {len(V):,}")

# Reconciliation
rec = pd.DataFrame([
    ("Gross Sales - all rows", fin["gross"].sum()),
    ("(-) rows without created_at", -fin.loc[fin["month"].isna(), "gross"].sum()),
    ("= Gross Sales - dated", dated["gross"].sum()),
    ("(-) Cancelled", -dated["cancelled"].sum()),
    ("(-) Returned", -dated["returned"].sum()),
    ("= Net Revenue - dated", dated["net_revenue"].sum()),
    ("(-) partial months (outside modeling window)", -(dated["net_revenue"].sum() - V["net_revenue"].sum())),
    ("= Net Revenue - modeling window", V["net_revenue"].sum()),
    ("   COGS - modeling window", V["cogs"].sum()),
    ("   Gross Profit - modeling window", V["net_gp"].sum()),
], columns=["item", "amount"])
rec.to_csv(FN / "reconciliation.csv", index=False)
print(rec.round(0).to_string(index=False))
assert abs(rec.loc[rec.item.str.startswith("= Net Revenue - dated"), "amount"].iloc[0]
           - (dated["gross"].sum() - dated["cancelled"].sum() - dated["returned"].sum())) < 1e-6, "reconciliation broken"

# --------------------------------------------------------------------------- #
# 5.1 Revenue, cost, profitability, growth
# --------------------------------------------------------------------------- #
section("5.1 REVENUE, COST, PROFITABILITY & GROWTH")
net_orders = V[V["is_net"]].groupby("month")["order_id"].nunique()
active = V[V["is_net"]].groupby("month")["user_id"].nunique()
M = V.groupby("month").agg(gross=("gross", "sum"), cancelled=("cancelled", "sum"), returned=("returned", "sum"),
                           net_revenue=("net_revenue", "sum"), cogs=("cogs", "sum"), gross_profit=("net_gp", "sum"),
                           items=("id", "count"), all_orders=("order_id", "nunique"))
M["net_orders"] = net_orders; M["active_customers"] = active
M["gross_margin_%"] = M["gross_profit"] / M["net_revenue"] * 100
M["cost_ratio"] = M["cogs"] / M["net_revenue"]
M["cancel_rate_%"] = M["cancelled"] / M["gross"] * 100
M["return_rate_%"] = M["returned"] / M["gross"] * 100
M["net_to_gross_%"] = M["net_revenue"] / M["gross"] * 100
M["aov"] = M["net_revenue"] / M["net_orders"]
M["orders_per_customer"] = M["net_orders"] / M["active_customers"]
M["mom_%"] = M["net_revenue"].pct_change() * 100
M["yoy_%"] = M["net_revenue"].pct_change(12) * 100
M["ttm_net_revenue"] = M["net_revenue"].rolling(12).sum()
M.index = M.index.astype(str); M.to_csv(FN / "monthly_financials_reference.csv")

# Quarterly (complete quarters only)
Q = V.assign(q=V["created_at"].dt.to_period("Q")).groupby("q").agg(
    net_revenue=("net_revenue", "sum"), gross_profit=("net_gp", "sum"), gross=("gross", "sum"), months=("month", "nunique"))
Q = Q[Q["months"] == 3].copy()
Q["qoq_%"] = Q["net_revenue"].pct_change() * 100
Q["yoy_%"] = Q["net_revenue"].pct_change(4) * 100
Q.index = Q.index.astype(str); Q.to_csv(FN / "quarterly_financials.csv")

# Yearly (full years only for growth)
Y = V.assign(y=V["created_at"].dt.year).groupby("y").agg(
    net_revenue=("net_revenue", "sum"), cogs=("cogs", "sum"), gross_profit=("net_gp", "sum"), gross=("gross", "sum"),
    months=("month", "nunique"))
Y["margin_%"] = Y["gross_profit"] / Y["net_revenue"] * 100
Y["yoy_%"] = np.where(Y["months"] == 12, Y["net_revenue"].pct_change() * 100, np.nan)
Y.loc[Y["months"].shift(1) != 12, "yoy_%"] = np.nan
Y["note"] = np.where(Y["months"] < 12, f"partial year (months in window)", "")
Y.to_csv(FN / "yearly_financials.csv"); print(Y.round(1).to_string())

full = Y[Y["months"] == 12]
cagr = (full["net_revenue"].iloc[-1] / full["net_revenue"].iloc[0]) ** (1 / (len(full) - 1)) - 1
finding(f"Net Revenue grew from ${full['net_revenue'].iloc[0]:,.0f} ({full.index[0]}) to ${full['net_revenue'].iloc[-1]:,.0f} ({full.index[-1]}): CAGR {cagr:.0%}.")
last_y = full.iloc[-1]
finding(f"{full.index[-1]}: Net Revenue ${last_y['net_revenue']:,.0f}, Gross Profit ${last_y['gross_profit']:,.0f} ({last_y['margin_%']:.1f}% margin).")
yoy_series = full["yoy_%"].dropna()
if len(yoy_series) >= 2:
    finding("YoY growth by full year: " + ", ".join(f"{int(i)}: {v:.0f}%" for i, v in yoy_series.items())
            + " -> growth is not decelerating monotonically; avoid hard-coding a growth rate in the budget.")
finding(f"Net revenue margin stable: monthly gross margin {M['gross_margin_%'].min():.1f}%-{M['gross_margin_%'].max():.1f}% "
        f"(std {M['gross_margin_%'].std():.2f} pp).")
finding(f"Net-to-Gross ratio averages {M['net_to_gross_%'].mean():.1f}% (range {M['net_to_gross_%'].min():.1f}%-{M['net_to_gross_%'].max():.1f}%).")

kpi("Net Revenue (modeling window)", V["net_revenue"].sum(), "$")
kpi("Gross Profit (modeling window)", V["net_gp"].sum(), "$")
kpi("Gross Margin", V["net_gp"].sum() / V["net_revenue"].sum() * 100, "%")
kpi("Cost Ratio (COGS / Net Revenue)", V["cogs"].sum() / V["net_revenue"].sum(), "ratio")
kpi(f"Net Revenue {full.index[-1]}", last_y["net_revenue"], "$")
kpi("Revenue CAGR (full years)", cagr * 100, "%")
kpi("Latest TTM Net Revenue", M["ttm_net_revenue"].iloc[-1], "$", f"as of {M.index[-1]}")
kpi("Latest month YoY", M["yoy_%"].iloc[-1], "%", M.index[-1])

# charts
fig, ax = plt.subplots()
ax.bar(M.index, M["net_revenue"], color="#2b6cb0", label="Net Revenue")
ax.plot(M.index, M["gross_profit"], color="#38a169", lw=2, label="Gross Profit")
ax.set_xticks(range(0, len(M), 3)); ax.set_xticklabels(M.index[::3], rotation=60, fontsize=8); fm(ax); ax.legend()
ax.set_title("Monthly Net Revenue & Gross Profit (modeling window)"); save("5_1_monthly_net_revenue_gp")

fig, ax = plt.subplots()
ax.plot(M.index, M["gross"], color="#a0aec0", label="Gross Sales"); ax.plot(M.index, M["net_revenue"], color="#2b6cb0", lw=2, label="Net Revenue")
ax.fill_between(M.index, M["net_revenue"], M["gross"], color="#e53e3e", alpha=.15, label="Cancelled + Returned")
ax.set_xticks(range(0, len(M), 3)); ax.set_xticklabels(M.index[::3], rotation=60, fontsize=8); fm(ax); ax.legend()
ax.set_title("Gross Sales to Net Revenue bridge"); save("5_1_gross_to_net")

fig, ax = plt.subplots(); ax.semilogy(M.index, M["net_revenue"], color="#2b6cb0")
ax.set_xticks(range(0, len(M), 3)); ax.set_xticklabels(M.index[::3], rotation=60, fontsize=8); ax.set_title("Net Revenue (log scale) - near-linear = exponential growth")
save("5_1_net_revenue_log")

fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
axs[0].plot(M.index, M["yoy_%"], color="#dd6b20"); axs[0].set_title("YoY growth % (monthly)")
axs[0].set_xticks(range(0, len(M), 6)); axs[0].set_xticklabels(M.index[::6], rotation=60, fontsize=8)
axs[1].bar(Q.index, Q["qoq_%"], color="#805ad5"); axs[1].set_title("QoQ growth % (complete quarters)")
axs[1].set_xticks(range(0, len(Q), 3)); axs[1].set_xticklabels(Q.index[::3], rotation=60, fontsize=8)
save("5_1_growth_rates")

fig, ax = plt.subplots(figsize=(8, 4.5)); full["net_revenue"].plot.bar(ax=ax, color="#2b6cb0"); fm(ax)
ax.set_title("Net Revenue by full year"); plt.xticks(rotation=0); save("5_1_yearly_net_revenue")

# --------------------------------------------------------------------------- #
# 5.2 / 5.4 Product, category & profitability
# --------------------------------------------------------------------------- #
section("5.2 / 5.4 PROFITABILITY, PRODUCT & CATEGORY")


def perf(df, key):
    g = df.groupby(key).agg(gross=("gross", "sum"), cancelled=("cancelled", "sum"), returned=("returned", "sum"),
                            net_revenue=("net_revenue", "sum"), cogs=("cogs", "sum"), gross_profit=("net_gp", "sum"),
                            items=("id", "count"))
    g["margin_%"] = g["gross_profit"] / g["net_revenue"] * 100
    g["net_share_%"] = g["net_revenue"] / g["net_revenue"].sum() * 100
    g["gp_share_%"] = g["gross_profit"] / g["gross_profit"].sum() * 100
    g["return_rate_%"] = g["returned"] / g["gross"] * 100
    g["cancel_rate_%"] = g["cancelled"] / g["gross"] * 100
    return g.sort_values("net_revenue", ascending=False)


C = perf(V, "category"); C.to_csv(FN / "category_performance.csv")
D = perf(V, "department"); D.to_csv(FN / "department_performance.csv")
B = perf(V, "brand"); B.to_csv(FN / "brand_performance.csv")
print(C[["net_revenue", "gross_profit", "margin_%", "net_share_%", "return_rate_%"]].head(10).round(2).to_string())
print(D[["net_revenue", "gross_profit", "margin_%"]].round(2).to_string())

finding(f"Top category by Net Revenue: {C.index[0]} ({C.iloc[0]['net_share_%']:.1f}%); by Gross Profit: {C['gross_profit'].idxmax()} "
        f"({C['gp_share_%'].max():.1f}%). Top-5 categories = {C['net_share_%'].head(5).sum():.1f}% of Net Revenue.")
finding(f"Category margins range {C['margin_%'].min():.1f}% ({C['margin_%'].idxmin()}) to {C['margin_%'].max():.1f}% ({C['margin_%'].idxmax()}).")
finding(f"Departments: Men margin {D.loc['Men','margin_%']:.1f}% vs Women {D.loc['Women','margin_%']:.1f}% - near-identical profitability.")
top10b = B.head(10)["net_share_%"].sum()
finding(f"Brand concentration: top-10 brands = {top10b:.1f}% of Net Revenue across {len(B):,} brands (long tail).")

# High-revenue / low-margin quadrant
rev_med, mar_med = C["net_revenue"].median(), C["margin_%"].median()
C["quadrant"] = np.select(
    [(C["net_revenue"] >= rev_med) & (C["margin_%"] >= mar_med), (C["net_revenue"] >= rev_med) & (C["margin_%"] < mar_med),
     (C["net_revenue"] < rev_med) & (C["margin_%"] >= mar_med)],
    ["Stars (high rev / high margin)", "High-Revenue / Low-Margin", "Niche (low rev / high margin)"], "Low priority")
C.to_csv(FN / "category_performance.csv")
hrlm = C[C["quadrant"] == "High-Revenue / Low-Margin"]
if len(hrlm):
    finding("High-Revenue / Low-Margin categories: " + ", ".join(f"{i} ({r['margin_%']:.1f}%)" for i, r in hrlm.iterrows()) + ".")

fig, ax = plt.subplots(figsize=(11, 7))
ax.scatter(C["net_revenue"], C["margin_%"], s=C["items"] / 25, alpha=.6, color="#2b6cb0")
for n, r in C.iterrows():
    ax.annotate(n, (r["net_revenue"], r["margin_%"]), fontsize=7, xytext=(4, 3), textcoords="offset points")
ax.axvline(rev_med, color="gray", ls="--", lw=.8); ax.axhline(mar_med, color="gray", ls="--", lw=.8); fm(ax, "x")
ax.set_xlabel("Net Revenue"); ax.set_ylabel("Gross Margin %"); ax.set_title("Category map: Net Revenue vs Margin (bubble = items)")
save("5_2_category_quadrant")

fig, axs = plt.subplots(1, 2, figsize=(14, 7))
t = C.head(15).iloc[::-1]
axs[0].barh(t.index, t["net_revenue"], color="#2b6cb0"); fm(axs[0], "x"); axs[0].set_title("Top 15 categories - Net Revenue")
t2 = C.sort_values("gross_profit", ascending=False).head(15).iloc[::-1]
axs[1].barh(t2.index, t2["gross_profit"], color="#38a169"); fm(axs[1], "x"); axs[1].set_title("Top 15 categories - Gross Profit")
save("5_2_category_revenue_gp")

# Pareto
cs = C["net_revenue"].sort_values(ascending=False); cum = cs.cumsum() / cs.sum() * 100
fig, ax = plt.subplots(figsize=(10, 4.5)); ax.bar(range(len(cs)), cs.values, color="#2b6cb0"); ax.set_xticks(range(len(cs)))
ax.set_xticklabels(cs.index, rotation=75, fontsize=7); fm(ax); ax2 = ax.twinx(); ax2.plot(range(len(cs)), cum.values, color="#e53e3e", marker="o", ms=3)
ax2.set_ylim(0, 105); ax2.grid(False); ax.set_title("Category Pareto - Net Revenue"); save("5_2_category_pareto")
n80 = int((cum < 80).sum() + 1); finding(f"{n80} of {len(cs)} categories generate 80% of Net Revenue.")

P = V.groupby(["product_id", "product_name", "category"]).agg(net_revenue=("net_revenue", "sum"), gross_profit=("net_gp", "sum"),
                                                              units=("is_net", "sum")).reset_index().sort_values("net_revenue", ascending=False)
P.head(50).to_csv(FN / "top_products.csv", index=False)
ps = P["net_revenue"].sort_values(ascending=False)
finding(f"Product concentration: top 1% of products ({max(1,int(len(ps)*.01)):,}) = {ps.head(max(1,int(len(ps)*.01))).sum()/ps.sum()*100:.1f}% of Net Revenue; "
        f"{len(P):,} products sold in total.")

mix = V.pivot_table(index="month", columns="category", values="net_revenue", aggfunc="sum", fill_value=0)
mix_pct = mix.div(mix.sum(axis=1), axis=0) * 100; mix_pct.index = mix_pct.index.astype(str); mix_pct.to_csv(FN / "category_mix_by_month.csv")
mix_std = mix_pct.std().sort_values(ascending=False)
finding(f"Category mix is stable over time (largest share std: {mix_std.index[0]} {mix_std.iloc[0]:.2f} pp) -> supports category-based COGS with fixed mix assumptions.")
fig, ax = plt.subplots(figsize=(12, 5)); top8 = mix_pct[C.index[:8]]; (top8.assign(Other=100 - top8.sum(axis=1))).plot.area(ax=ax, alpha=.85, cmap="tab20")
ax.set_xticks(range(0, len(mix_pct), 6)); ax.set_xticklabels(mix_pct.index[::6], rotation=60, fontsize=8); ax.set_ylabel("%"); ax.legend(fontsize=7, ncol=3)
ax.set_title("Category mix (% of Net Revenue)"); save("5_2_category_mix_over_time")

# --------------------------------------------------------------------------- #
# 5.3 Customer financial analysis
# --------------------------------------------------------------------------- #
section("5.3 CUSTOMER FINANCIAL ANALYSIS")
N = V[V["is_net"]]
cust = N.groupby("user_id").agg(net_revenue=("net_revenue", "sum"), gross_profit=("net_gp", "sum"), orders=("order_id", "nunique"),
                                first=("created_at", "min"), last=("created_at", "max")).reset_index()
total_customers = len(cust)
print(f"Customers with at least one net purchase in window: {total_customers:,} of {users.shape[0]:,} registered")
cust = cust.merge(users[["id", "age", "gender", "country", "traffic_source"]], left_on="user_id", right_on="id", how="left")
cust.sort_values("net_revenue", ascending=False).head(25).to_csv(FN / "top_customers.csv", index=False)

cs_ = cust["net_revenue"].sort_values(ascending=False)
top1 = cs_.head(max(1, int(len(cs_) * .01))).sum() / cs_.sum() * 100
top10 = cs_.head(int(len(cs_) * .10)).sum() / cs_.sum() * 100
finding(f"Customer concentration is LOW: top 1% = {top1:.1f}% and top 10% = {top10:.1f}% of Net Revenue -> no key-account dependency.")
rep = (cust["orders"] > 1).mean() * 100
finding(f"{rep:.1f}% of customers placed more than one net order; avg orders/customer = {cust['orders'].mean():.2f}; "
        f"avg net revenue/customer = ${cust['net_revenue'].mean():,.0f} (median ${cust['net_revenue'].median():,.0f}).")
kpi("Customers with net purchase (window)", total_customers, "count")
kpi("Repeat customer rate", rep, "%")
kpi("Avg net revenue per customer", cust["net_revenue"].mean(), "$")
kpi("Avg order value (AOV, window)", V["net_revenue"].sum() / N["order_id"].nunique(), "$")
kpi("Avg items per net order", len(N) / N["order_id"].nunique(), "items")

# new vs returning by month
first_m = N.groupby("user_id")["month"].min().rename("first_month")
NN = N.merge(first_m, left_on="user_id", right_index=True)
NN["is_new_month"] = NN["month"] == NN["first_month"]
nr = NN.groupby("month").apply(lambda d: pd.Series({"new_customers": d.loc[d["is_new_month"], "user_id"].nunique(),
                                                      "returning_customers": d.loc[~d["is_new_month"], "user_id"].nunique(),
                                                      "new_cust_revenue": d.loc[d["is_new_month"], "net_revenue"].sum(),
                                                      "returning_cust_revenue": d.loc[~d["is_new_month"], "net_revenue"].sum()}))
nr["new_revenue_share_%"] = nr["new_cust_revenue"] / (nr["new_cust_revenue"] + nr["returning_cust_revenue"]) * 100
nr.index = nr.index.astype(str); nr.to_csv(FN / "new_vs_returning_by_month.csv")
finding(f"Growth is acquisition-driven: new customers generate {nr['new_revenue_share_%'].tail(12).mean():.0f}% of Net Revenue over the last 12 months "
        f"(vs {nr['new_revenue_share_%'].head(12).mean():.0f}% in the first 12).")
fig, ax = plt.subplots(); ax.bar(nr.index, nr["new_customers"], color="#2b6cb0", label="New")
ax.bar(nr.index, nr["returning_customers"], bottom=nr["new_customers"], color="#ed8936", label="Returning")
ax.set_xticks(range(0, len(nr), 3)); ax.set_xticklabels(nr.index[::3], rotation=60, fontsize=8); ax.legend(); ax.set_title("Active customers per month: new vs returning")
save("5_3_new_vs_returning")

fig, axs = plt.subplots(1, 3, figsize=(16, 4.5))
axs[0].plot(M.index, M["aov"], color="#805ad5"); axs[0].set_title("AOV (Net Revenue / net orders)")
axs[1].plot(M.index, M["active_customers"], color="#2b6cb0"); axs[1].set_title("Active customers")
axs[2].plot(M.index, M["orders_per_customer"], color="#dd6b20"); axs[2].set_title("Purchase frequency (orders / active customer / month)")
for a in axs:
    a.set_xticks(range(0, len(M), 12)); a.set_xticklabels(M.index[::12], rotation=45, fontsize=8)
save("5_3_aov_customers_frequency")
aov_g = (M["aov"].tail(12).mean() / M["aov"].head(12).mean() - 1) * 100
cust_g = M["active_customers"].tail(12).sum() / M["active_customers"].head(12).sum()
finding(f"AOV is flat-ish ({aov_g:+.0f}% last-12 vs first-12 months avg, ${M['aov'].mean():,.1f} mean) while active customers grew {cust_g:.0f}x "
        f"-> revenue growth comes from customer volume, not basket value.")
finding(f"Purchase frequency per month is ~{M['orders_per_customer'].mean():.2f} orders/active customer (almost no intra-month repeat).")

# Segmentation by traffic source / country / gender / age
def seg(col):
    g = cust.groupby(col).agg(customers=("user_id", "count"), net_revenue=("net_revenue", "sum"), avg_rev=("net_revenue", "mean"),
                              orders=("orders", "mean")).sort_values("net_revenue", ascending=False)
    g["share_%"] = g["net_revenue"] / g["net_revenue"].sum() * 100
    return g


seg_ts, seg_c, seg_g = seg("traffic_source"), seg("country"), seg("gender")
seg_ts.to_csv(FN / "segment_traffic_source.csv"); seg_c.to_csv(FN / "segment_country.csv"); seg_g.to_csv(FN / "segment_gender.csv")
print(seg_ts.round(2).to_string()); print(seg_c.head(8).round(2).to_string())
finding(f"Top traffic source: {seg_ts.index[0]} ({seg_ts.iloc[0]['share_%']:.0f}% of net revenue); top country: {seg_c.index[0]} ({seg_c.iloc[0]['share_%']:.0f}%).")
fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
seg_ts["net_revenue"].plot.bar(ax=axs[0], color="#2b6cb0"); fm(axs[0]); axs[0].set_title("Net Revenue by traffic source"); axs[0].tick_params(axis="x", rotation=0)
seg_c["net_revenue"].head(8).iloc[::-1].plot.barh(ax=axs[1], color="#2b6cb0"); fm(axs[1], "x"); axs[1].set_title("Net Revenue by country (top 8)")
save("5_3_segments")

# RFM (optional, light)
snap = V["created_at"].max().normalize() + pd.Timedelta(days=1)
rfm = cust.assign(recency=(snap - cust["last"]).dt.days, frequency=cust["orders"], monetary=cust["net_revenue"])
rfm["R"] = pd.qcut(rfm["recency"].rank(method="first"), 4, labels=[4, 3, 2, 1]).astype(int)
rfm["F"] = rfm["frequency"].clip(upper=4).astype(int)
rfm["M"] = pd.qcut(rfm["monetary"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
rfm["segment"] = np.select([(rfm.R >= 3) & (rfm.F >= 2) & (rfm.M >= 3), (rfm.R >= 3) & (rfm.F >= 2), (rfm.R >= 3), (rfm.R <= 2) & (rfm.F >= 2)],
                           ["Champions", "Loyal", "Recent one-time", "At risk (repeat, inactive)"], "Lapsed one-time")
rs = rfm.groupby("segment").agg(customers=("user_id", "count"), net_revenue=("net_revenue", "sum"), avg_recency_days=("recency", "mean"))
rs["share_%"] = rs["net_revenue"] / rs["net_revenue"].sum() * 100; rs.to_csv(FN / "rfm_segments.csv"); print(rs.round(1).to_string())

# --------------------------------------------------------------------------- #
# 5.5 Returns & cancellations
# --------------------------------------------------------------------------- #
section("5.5 RETURNS & CANCELLATIONS")
rc_tot_c, rc_tot_r = V["cancelled"].sum() / V["gross"].sum() * 100, V["returned"].sum() / V["gross"].sum() * 100
finding(f"Cancelled = {rc_tot_c:.1f}% and Returned = {rc_tot_r:.1f}% of Gross Sales; together they remove {rc_tot_c+rc_tot_r:.1f}% "
        f"(${V['cancelled'].sum()+V['returned'].sum():,.0f}) before Net Revenue.")
finding(f"Monthly rates are moderately stable (Net-to-Gross ranges {M['net_to_gross_%'].min():.0f}%-{M['net_to_gross_%'].max():.0f}%): cancel {M['cancel_rate_%'].mean():.1f}% (std {M['cancel_rate_%'].std():.2f} pp), "
        f"return {M['return_rate_%'].mean():.1f}% (std {M['return_rate_%'].std():.2f} pp) -> a constant Net-to-Gross factor is a reasonable budget input, "
        f"but test the +/- range in the Pessimistic/Optimistic scenarios.")
kpi("Cancellation rate (value)", rc_tot_c, "%"); kpi("Return rate (value)", rc_tot_r, "%")
kpi("Net-to-Gross ratio", V["net_revenue"].sum() / V["gross"].sum() * 100, "%")
rr_cat = C[["return_rate_%", "cancel_rate_%", "net_revenue"]].sort_values("return_rate_%", ascending=False)
rr_cat.to_csv(FN / "returns_cancellations_by_category.csv")
spread = rr_cat["return_rate_%"].max() - rr_cat["return_rate_%"].min()
finding(f"Return rate by category ranges {rr_cat['return_rate_%'].min():.1f}%-{rr_cat['return_rate_%'].max():.1f}% (spread {spread:.1f} pp): "
        f"highest = {rr_cat.index[0]} ({rr_cat.iloc[0]['return_rate_%']:.1f}%).")
dep_rr = D[["return_rate_%", "cancel_rate_%"]]; dep_rr.to_csv(FN / "returns_cancellations_by_department.csv")

# lost-profit view
lost = V.assign(lost_gp=np.where(V["is_cancelled"] | V["is_returned"], V["sale_price"] - V["unit_cost"], 0.0))
finding(f"Profit leakage: Cancelled+Returned items carry ${lost['lost_gp'].sum():,.0f} of potential gross profit "
        f"({lost['lost_gp'].sum()/(V['net_gp'].sum()+lost['lost_gp'].sum())*100:.1f}% of potential).")
# sensitivity: +/- 1pp return rate
sens = V["gross"].sum() * 0.01
kpi("Net Revenue impact of +1pp return rate", -sens, "$", "over the modeling window")

fig, axs = plt.subplots(1, 2, figsize=(14, 4.5))
axs[0].plot(M.index, M["cancel_rate_%"], label="Cancel %"); axs[0].plot(M.index, M["return_rate_%"], label="Return %"); axs[0].legend()
axs[0].set_xticks(range(0, len(M), 6)); axs[0].set_xticklabels(M.index[::6], rotation=60, fontsize=8); axs[0].set_title("Cancel & return rate by month (value %)")
rr_cat["return_rate_%"].sort_values().plot.barh(ax=axs[1], color="#e53e3e"); axs[1].set_title("Return rate by category (%)")
save("5_5_returns_cancellations")

# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #
section("WRITING REPORTS")
k = pd.DataFrame(KPIS); k.to_csv(FN / "kpis.csv", index=False); print(k.round(2).to_string(index=False))
today = date.today().isoformat()
decide("Net Revenue definition", "Gross - Cancelled - Returned (Returned in original created month)", "docs/revenue_policy.md v1.0")
decide("Customer metrics", "Active customer = at least one net (non-cancelled, non-returned) item in the month", "Consistent with Net Revenue")
decide("Growth reporting", "YoY/CAGR on full years only (2019 has 11 months in window)", "Avoid partial-year distortion")
dl = DOCS / "decision_log.md"
with open(dl, "a", encoding="utf-8") as f:
    if not dl.exists() or dl.stat().st_size == 0:
        f.write("# Decision Log\n\n")
    f.write(f"\n## Phase 5 - Financial Analysis ({today})\n\n| Topic | Decision | Reason |\n|---|---|---|\n")
    for tp, d_, w in DECISIONS:
        f.write(f"| {tp} | {d_} | {w} |\n")
with open(FN / "Financial_Analysis_Report.md", "w", encoding="utf-8") as f:
    f.write(f"# Financial Analysis Report (generated {today})\n\nPolicy: docs/revenue_policy.md v1.0 | Window: {valid[0]} -> {valid[-1]} ({len(valid)} months)\n\n")
    f.write("## Reconciliation\n\n| Item | Amount |\n|---|---|\n")
    for _, r in rec.iterrows():
        f.write(f"| {r['item']} | ${r['amount']:,.0f} |\n")
    f.write("\n## KPIs\n\n| KPI | Value | Unit |\n|---|---|---|\n")
    for _, r in k.iterrows():
        f.write(f"| {r['kpi']} | {r['value']:,.2f} | {r['unit']} |\n")
    f.write("\n## Key Findings\n\n")
    for x in FINDINGS:
        f.write(f"- {x}\n")
print(f"\nDone. Findings: {len(FINDINGS)} | KPIs: {len(KPIS)} | Tables in {FN}")
