"""Phase 8 budget scenarios and leakage-safe pseudo-budget backtest."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import forecasting_models as FM
OUT=ROOT/"outputs"; FC=OUT/"forecasts"; DOCS=ROOT/"docs"; BUD=OUT/"budget"
BUD.mkdir(parents=True,exist_ok=True)
cfg=json.loads((ROOT/"config"/"budget.json").read_text(encoding="utf-8"))
by,bt_year=int(cfg["budget_year"]),int(cfg["backtest_year"])
model=json.loads((FC/"selected_model.json").read_text(encoding="utf-8"))["selected_model"]
data=pd.read_csv(OUT/"datasets"/"monthly_financials.csv")
data["month"]=pd.PeriodIndex(data["month"],freq="M")
hist=data[data.is_complete.astype(bool)].set_index("month").sort_index()
ratios=hist.cost_ratio.replace([np.inf,-np.inf],np.nan).dropna()
cr={k:float(ratios.quantile(float(q))) for k,q in cfg["cost_ratio_quantiles"].items()}
fc=pd.read_csv(FC/"forecast_next12.csv")
fc["month"]=pd.PeriodIndex(fc.month,freq="M"); fc=fc[fc.month.dt.year==by]
if len(fc)!=12: raise ValueError(f"Expected 12 forecast months for {by}; found {len(fc)}")
adj=cfg["revenue_adjustments"]; rows=[]
for _,r in fc.iterrows():
    for scenario,col in (("pessimistic","lower_80"),("base","forecast"),("optimistic","upper_80")):
        rev=float(r[col])*(1+float(adj[scenario])); ratio=cr[scenario]
        rows.append({"month":str(r.month),"scenario":scenario,"revenue_budget":rev,"cost_ratio":ratio,
         "cogs_budget":rev*ratio,"gross_profit_budget":rev*(1-ratio),
         "revenue_source":"80% forecast interval" if scenario!="base" else model})
sc=pd.DataFrame(rows); sc.to_csv(BUD/"monthly_budget_scenarios.csv",index=False)
annual=sc.groupby("scenario",as_index=False).agg(revenue_budget=("revenue_budget","sum"),cogs_budget=("cogs_budget","sum"),gross_profit_budget=("gross_profit_budget","sum"))
annual["gross_margin"]=annual.gross_profit_budget/annual.revenue_budget
annual.to_csv(BUD/"annual_budget_scenarios.csv",index=False)
# Forecast full prior year using data available strictly before that year.
train,actual=hist[hist.index.year<bt_year],hist[hist.index.year==bt_year]
future=pd.period_range(f"{bt_year}-01",periods=12,freq="M")
if len(actual)!=12 or len(train)<24: raise ValueError(f"Backtest requires 12 actual and 24 prior months; got {len(actual)}, {len(train)}")
days=np.array(future.days_in_month)
tr=train[["net_revenue","days_in_month"]].rename(columns={"net_revenue":"y","days_in_month":"days"})
pred=FM.get_forecaster(model)(tr,days,12)
b=pd.DataFrame({"month":future.astype(str),"actual_revenue":actual.loc[future,"net_revenue"].values,"budget_revenue":pred})
b["variance"]=b.actual_revenue-b.budget_revenue
b["variance_pct"]=b.variance/b.budget_revenue*100
b["budget_achievement_pct"]=b.actual_revenue/b.budget_revenue*100
b.to_csv(BUD/"backtest_monthly.csv",index=False)
b["quarter"]=pd.PeriodIndex(b.month,freq="M").quarter
q=b.groupby("quarter",as_index=False).agg(actual_revenue=("actual_revenue","sum"),budget_revenue=("budget_revenue","sum"))
q["variance"]=q.actual_revenue-q.budget_revenue; q["variance_pct"]=q.variance/q.budget_revenue*100; q["budget_achievement_pct"]=q.actual_revenue/q.budget_revenue*100
q.to_csv(BUD/"backtest_quarterly.csv",index=False)
at,bt=b.actual_revenue.sum(),b.budget_revenue.sum()
pd.DataFrame([{"year":bt_year,"actual_revenue":at,"budget_revenue":bt,"variance":at-bt,"variance_pct":(at/bt-1)*100,"budget_achievement_pct":at/bt*100}]).to_csv(BUD/"backtest_annual.csv",index=False)
assumptions=[
("Revenue model",model,"outputs/forecasts/selected_model.json","Selected by expanding-window CV rule."),
("Revenue scenarios","Monthly 80% prediction interval","outputs/forecasts/forecast_next12.csv","Empirical interval; calibration is indicative."),
("Revenue adjustments",json.dumps(adj,sort_keys=True),"config/budget.json","Zero absent supported business assumptions."),
("COGS ratio quantiles",f"P10={cr['optimistic']:.4f}; P50={cr['base']:.4f}; P90={cr['pessimistic']:.4f}","outputs/datasets/monthly_financials.csv; complete months","Empirical monthly cost ratio distribution."),
("Revenue policy","Net revenue and matching COGS","docs/revenue_policy.md","Consistent with documented recognition policy."),
("Backtest design",f"Forecast Jan-Dec {bt_year} using data through Dec {bt_year-1}","Complete monthly financials","No backtest-year outcomes enter model fitting."),
("Limitations","Synthetic series; single six-month holdout; weak interval coverage","outputs/forecasts/Final_Forecast_Report.md","Planning estimates, not approved commitments.")]
pd.DataFrame(assumptions,columns=["assumption","value","source","rationale"]).to_csv(DOCS/"assumptions.csv",index=False)
lines=[f"# Budget Planning Report ({by})","",f"Model: {model}. Base budget equals the forecast; no discretionary growth adjustment is applied.","",
"## Annual scenarios","","| Scenario | Revenue | COGS | Gross profit | Gross margin |","|---|---:|---:|---:|---:|"]
for _,r in annual.iterrows(): lines.append(f"| {r.scenario} | USD {r.revenue_budget:,.0f} | USD {r.cogs_budget:,.0f} | USD {r.gross_profit_budget:,.0f} | {r.gross_margin:.1%} |")
lines += ["",f"## {bt_year} pseudo-budget backtest","",f"Actual revenue USD {at:,.0f} versus a pre-year forecast budget USD {bt:,.0f}; variance USD {at-bt:,.0f} ({(at/bt-1)*100:+.1f}%), achievement {at/bt*100:.1f}%.","",
"| Quarter | Actual | Budget | Variance | Variance % | Achievement % |","|---|---:|---:|---:|---:|---:|"]
for _,r in q.iterrows(): lines.append(f"| Q{int(r.quarter)} | {r.actual_revenue:,.0f} | {r.budget_revenue:,.0f} | {r.variance:,.0f} | {r.variance_pct:+.1f}% | {r.budget_achievement_pct:.1f}% |")
lines += ["","## Method and limitations","",
"COGS ratios use the P10, P50, and P90 of complete historical monthly cost_ratio values. Optimistic and pessimistic revenue use the forecast upper and lower 80% bounds. No separate return shock is applied because the target is already policy-based Net Revenue; another deduction would double-count returns.",
"","The forecast report notes weak holdout interval coverage and synthetic data. Treat these scenarios as planning aids, not guarantees or an approved operating budget."]
(BUD/"Budget_Planning_Report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
with (DOCS/"decision_log.md").open("a",encoding="utf-8") as f:
 f.write(f"\n## Phase 8 - Budget planning ({pd.Timestamp.now().date()})\n\n| Topic | Decision | Reason |\n|---|---|---|\n")
 f.write(f"| Budget year | {by}; base equals forecast with no discretionary uplift | No approved growth target supplied |\n| Scenarios | Forecast 80% revenue bounds and historical COGS ratio P10/P50/P90 | Evidence-based inputs |\n| Backtest | {bt_year} forecast using prior data only | No historical approved budget exists |\n| Return stress | No added deduction | Target is already Net Revenue; avoids double-counting |\n")
print((BUD/"Budget_Planning_Report.md").read_text(encoding="utf-8"))
