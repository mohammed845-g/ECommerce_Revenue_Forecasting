"""Prepare curated Power BI CSVs and SSMS-ready SQL Server scripts."""
from pathlib import Path
import math
import pandas as pd

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"outputs"; PBI=ROOT/"powerbi"; EXP=PBI/"exports"; SQL=PBI/"SQLServer"
EXP.mkdir(parents=True,exist_ok=True); SQL.mkdir(parents=True,exist_ok=True)
def read(path): return pd.read_csv(path)
def save(name,df): df.to_csv(EXP/f"{name}.csv",index=False,encoding="utf-8-sig")
def keys(s): return pd.PeriodIndex(s.astype(str),freq="M").strftime("%Y%m").astype(int)

monthly=read(OUT/"datasets"/"monthly_financials.csv")
forecast=read(OUT/"forecasts"/"forecast_next12.csv")
budget=read(OUT/"budget"/"monthly_budget_scenarios.csv")
backtest=read(OUT/"budget"/"backtest_monthly.csv")
months=sorted(set(monthly.month.astype(str))|set(forecast.month.astype(str))|set(budget.month.astype(str))|set(backtest.month.astype(str)))
complete=dict(zip(monthly.month.astype(str),monthly.is_complete.astype(bool)))
p=pd.PeriodIndex(months,freq="M")
dim_month=pd.DataFrame({"DateKey":p.strftime("%Y%m").astype(int),"MonthStart":p.to_timestamp().strftime("%Y-%m-%d"),"Year":p.year,"Quarter":p.quarter,"MonthNumber":p.month,"MonthName":p.strftime("%B"),"YearMonth":p.astype(str),"DaysInMonth":p.days_in_month,"IsCompleteActualMonth":[bool(complete.get(str(x),False)) for x in p]})
save("DimMonth",dim_month)

m=monthly.copy(); m["DateKey"]=keys(m.month)
m=m.rename(columns={"gross":"GrossSales","cancelled":"CancelledSales","returned":"ReturnedSales","net_revenue":"NetRevenue","cogs":"COGS","gross_profit":"GrossProfit","items":"Items","net_orders":"NetOrders","net_items":"NetItems","active_customers":"ActiveCustomers","new_customers":"NewCustomers","aov":"AOV","items_per_order":"ItemsPerOrder","new_customer_share":"NewCustomerShare","cancel_rate":"CancelRate","return_rate":"ReturnRate","net_to_gross":"NetToGross","gross_margin":"GrossMargin","cost_ratio":"CostRatio","mix_hhi":"MixHHI","mix_top3_share":"MixTop3Share","is_complete":"IsComplete","days_in_month":"DaysInMonth"}).drop(columns="month")
mcols=["DateKey","GrossSales","CancelledSales","ReturnedSales","NetRevenue","COGS","GrossProfit","Items","NetOrders","NetItems","ActiveCustomers","NewCustomers","AOV","ItemsPerOrder","NewCustomerShare","CancelRate","ReturnRate","NetToGross","GrossMargin","CostRatio","MixHHI","MixTop3Share","IsComplete","DaysInMonth"]
m=m[mcols]; save("FactMonthlyFinancial",m)

cat=read(OUT/"financial"/"category_performance.csv")
cats=sorted(cat.category.fillna("Unknown").astype(str).unique())
dc=pd.DataFrame({"CategoryKey":range(1,len(cats)+1),"Category":cats}); save("DimCategory",dc)
cat["CategoryKey"]=cat.category.fillna("Unknown").astype(str).map(dict(zip(cats,dc.CategoryKey)))
cat=cat.rename(columns={"gross":"GrossSales","cancelled":"CancelledSales","returned":"ReturnedSales","net_revenue":"NetRevenue","cogs":"COGS","gross_profit":"GrossProfit","items":"Items","margin_%":"GrossMarginPct","net_share_%":"NetRevenueSharePct","gp_share_%":"GrossProfitSharePct","return_rate_%":"ReturnRatePct","cancel_rate_%":"CancelRatePct","quadrant":"PerformanceQuadrant"})
catcols=["CategoryKey","GrossSales","CancelledSales","ReturnedSales","NetRevenue","COGS","GrossProfit","Items","GrossMarginPct","NetRevenueSharePct","GrossProfitSharePct","ReturnRatePct","CancelRatePct","PerformanceQuadrant"]
cat=cat[catcols]; save("FactCategoryPerformance",cat)
dep=read(OUT/"financial"/"department_performance.csv")
depts=sorted(dep.department.fillna("Unknown").astype(str).unique())
dd=pd.DataFrame({"DepartmentKey":range(1,len(depts)+1),"Department":depts}); save("DimDepartment",dd)
dep["DepartmentKey"]=dep.department.fillna("Unknown").astype(str).map(dict(zip(depts,dd.DepartmentKey)))
dep=dep.rename(columns={"gross":"GrossSales","cancelled":"CancelledSales","returned":"ReturnedSales","net_revenue":"NetRevenue","cogs":"COGS","gross_profit":"GrossProfit","items":"Items","margin_%":"GrossMarginPct","net_share_%":"NetRevenueSharePct","gp_share_%":"GrossProfitSharePct","return_rate_%":"ReturnRatePct","cancel_rate_%":"CancelRatePct"})
depcols=["DepartmentKey","GrossSales","CancelledSales","ReturnedSales","NetRevenue","COGS","GrossProfit","Items","GrossMarginPct","NetRevenueSharePct","GrossProfitSharePct","ReturnRatePct","CancelRatePct"]
dep=dep[depcols]; save("FactDepartmentPerformance",dep)

f=forecast.copy(); f["DateKey"]=keys(f.month)
f=f.rename(columns={"h":"Horizon","days_in_month":"DaysInMonth","forecast":"ForecastRevenue","lower_80":"Lower80","upper_80":"Upper80","lower_90":"Lower90","upper_90":"Upper90","per_day":"ForecastPerDay","yoy_vs_2023_%":"YoYvs2023Pct"})
fcols=["DateKey","Horizon","DaysInMonth","ForecastRevenue","Lower80","Upper80","Lower90","Upper90","ForecastPerDay","YoYvs2023Pct"]
f=f[fcols]; save("FactRevenueForecast",f)
scenarios=sorted(budget.scenario.unique()); ds=pd.DataFrame({"ScenarioKey":range(1,len(scenarios)+1),"Scenario":scenarios}); save("DimScenario",ds)
budget["DateKey"]=keys(budget.month); budget["ScenarioKey"]=budget.scenario.map(dict(zip(scenarios,ds.ScenarioKey)))
budget=budget.rename(columns={"revenue_budget":"RevenueBudget","cost_ratio":"CostRatio","cogs_budget":"COGSBudget","gross_profit_budget":"GrossProfitBudget","revenue_source":"RevenueSource"})
budget=budget[["DateKey","ScenarioKey","RevenueBudget","CostRatio","COGSBudget","GrossProfitBudget","RevenueSource"]]; save("FactBudgetScenario",budget)
b=backtest.copy(); b["DateKey"]=keys(b.month)
b=b.rename(columns={"actual_revenue":"ActualRevenue","budget_revenue":"BudgetRevenue","variance":"Variance","variance_pct":"VariancePct","budget_achievement_pct":"BudgetAchievementPct"})
b=b[["DateKey","ActualRevenue","BudgetRevenue","Variance","VariancePct","BudgetAchievementPct"]]; save("FactBudgetBacktest",b)

schema="""/* Run in SSMS against a local SQL Server instance. */
IF DB_ID(N'ECommerceRevenueBI') IS NULL CREATE DATABASE ECommerceRevenueBI;
GO
USE ECommerceRevenueBI;
GO
IF EXISTS (SELECT 1 FROM sys.tables WHERE schema_id=SCHEMA_ID('dbo') AND name IN ('DimMonth','DimCategory','DimDepartment','DimScenario','FactMonthlyFinancial','FactCategoryPerformance','FactDepartmentPerformance','FactRevenueForecast','FactBudgetScenario','FactBudgetBacktest'))
    THROW 51000, 'ECommerceRevenueBI already contains one or more package tables. Review before rebuilding; no tables were changed.', 1;
CREATE TABLE dbo.DimMonth(DateKey int NOT NULL PRIMARY KEY,MonthStart date NOT NULL,[Year] smallint NOT NULL,[Quarter] tinyint NOT NULL,MonthNumber tinyint NOT NULL,MonthName nvarchar(12) NOT NULL,YearMonth char(7) NOT NULL,DaysInMonth tinyint NOT NULL,IsCompleteActualMonth bit NOT NULL);
CREATE TABLE dbo.DimCategory(CategoryKey int NOT NULL PRIMARY KEY,Category nvarchar(120) NOT NULL UNIQUE);
CREATE TABLE dbo.DimDepartment(DepartmentKey int NOT NULL PRIMARY KEY,Department nvarchar(80) NOT NULL UNIQUE);
CREATE TABLE dbo.DimScenario(ScenarioKey int NOT NULL PRIMARY KEY,Scenario nvarchar(30) NOT NULL UNIQUE);
CREATE TABLE dbo.FactMonthlyFinancial(DateKey int NOT NULL PRIMARY KEY REFERENCES dbo.DimMonth(DateKey),GrossSales decimal(19,4),CancelledSales decimal(19,4),ReturnedSales decimal(19,4),NetRevenue decimal(19,4),COGS decimal(19,4),GrossProfit decimal(19,4),Items int,NetOrders int,NetItems int,ActiveCustomers int,NewCustomers int,AOV decimal(19,4),ItemsPerOrder decimal(19,6),NewCustomerShare decimal(12,8),CancelRate decimal(12,8),ReturnRate decimal(12,8),NetToGross decimal(12,8),GrossMargin decimal(12,8),CostRatio decimal(12,8),MixHHI decimal(12,8),MixTop3Share decimal(12,8),IsComplete bit NOT NULL,DaysInMonth tinyint);
CREATE TABLE dbo.FactCategoryPerformance(CategoryKey int NOT NULL PRIMARY KEY REFERENCES dbo.DimCategory(CategoryKey),GrossSales decimal(19,4),CancelledSales decimal(19,4),ReturnedSales decimal(19,4),NetRevenue decimal(19,4),COGS decimal(19,4),GrossProfit decimal(19,4),Items int,GrossMarginPct decimal(12,6),NetRevenueSharePct decimal(12,6),GrossProfitSharePct decimal(12,6),ReturnRatePct decimal(12,6),CancelRatePct decimal(12,6),PerformanceQuadrant nvarchar(80));
CREATE TABLE dbo.FactDepartmentPerformance(DepartmentKey int NOT NULL PRIMARY KEY REFERENCES dbo.DimDepartment(DepartmentKey),GrossSales decimal(19,4),CancelledSales decimal(19,4),ReturnedSales decimal(19,4),NetRevenue decimal(19,4),COGS decimal(19,4),GrossProfit decimal(19,4),Items int,GrossMarginPct decimal(12,6),NetRevenueSharePct decimal(12,6),GrossProfitSharePct decimal(12,6),ReturnRatePct decimal(12,6),CancelRatePct decimal(12,6));
CREATE TABLE dbo.FactRevenueForecast(DateKey int NOT NULL PRIMARY KEY REFERENCES dbo.DimMonth(DateKey),Horizon tinyint,DaysInMonth tinyint,ForecastRevenue decimal(19,4),Lower80 decimal(19,4),Upper80 decimal(19,4),Lower90 decimal(19,4),Upper90 decimal(19,4),ForecastPerDay decimal(19,4),YoYvs2023Pct decimal(12,6));
CREATE TABLE dbo.FactBudgetScenario(DateKey int NOT NULL REFERENCES dbo.DimMonth(DateKey),ScenarioKey int NOT NULL REFERENCES dbo.DimScenario(ScenarioKey),RevenueBudget decimal(19,4),CostRatio decimal(12,8),COGSBudget decimal(19,4),GrossProfitBudget decimal(19,4),RevenueSource nvarchar(80),CONSTRAINT PK_FactBudgetScenario PRIMARY KEY(DateKey,ScenarioKey));
CREATE TABLE dbo.FactBudgetBacktest(DateKey int NOT NULL PRIMARY KEY REFERENCES dbo.DimMonth(DateKey),ActualRevenue decimal(19,4),BudgetRevenue decimal(19,4),Variance decimal(19,4),VariancePct decimal(12,6),BudgetAchievementPct decimal(12,6));
GO
"""
(SQL/"01_create_schema.sql").write_text(schema,encoding="utf-8")
tables={"DimMonth":dim_month,"DimCategory":dc,"DimDepartment":dd,"DimScenario":ds,"FactMonthlyFinancial":m,"FactCategoryPerformance":cat,"FactDepartmentPerformance":dep,"FactRevenueForecast":f,"FactBudgetScenario":budget,"FactBudgetBacktest":b}
def val(x):
    if pd.isna(x): return "NULL"
    if isinstance(x,(bool,)): return "1" if x else "0"
    if isinstance(x,(int,)): return str(x)
    if isinstance(x,(float,)):
        return format(x,".10f").rstrip("0").rstrip(".") or "0" if math.isfinite(x) else "NULL"
    return "N'"+str(x).replace("'","''")+"'"
seed=["/* Generated from current project exports. Execute after 01_create_schema.sql. */","USE ECommerceRevenueBI;","GO","IF EXISTS (SELECT 1 FROM dbo.DimMonth) THROW 51001, 'ECommerceRevenueBI already contains loaded rows. Review before reloading; no data was changed.', 1;","GO"]
for name,df in tables.items():
    cols=list(df.columns); seed.append(f"INSERT dbo.{name} ({','.join('['+c+']' for c in cols)}) VALUES")
    chunks=[]
    for start in range(0,len(df),100):
        part=df.iloc[start:start+100]
        chunks.append(",\n".join("("+",".join(val(x) for x in row) + ")" for row in part.itertuples(index=False,name=None))+";")
    seed.extend(chunks or ["-- no rows"]); seed.append("GO")
(SQL/"02_load_powerbi_data.sql").write_text("\n".join(seed)+"\n",encoding="utf-8")

readme="""# Power BI and SQL Server package

This package uses curated, aggregated outputs only. It contains no customer names, addresses, emails, or item-level records.

Tables: DimMonth; FactMonthlyFinancial; DimCategory and FactCategoryPerformance; DimDepartment and FactDepartmentPerformance; FactRevenueForecast; DimScenario and FactBudgetScenario; FactBudgetBacktest.

SQLServer/01_create_schema.sql creates database ECommerceRevenueBI and its tables. SQLServer/02_load_powerbi_data.sql loads the curated data. The exports folder contains the same tables as UTF-8 CSV, also suitable for direct Power BI import.

Relationships: DimMonth[DateKey] one-to-many to each monthly fact DateKey; DimCategory[CategoryKey] to FactCategoryPerformance; DimDepartment[DepartmentKey] to FactDepartmentPerformance; DimScenario[ScenarioKey] to FactBudgetScenario. Use single-direction filtering. Sort DimMonth[YearMonth] by DateKey.

Filter actual financial trends to FactMonthlyFinancial[IsComplete] = 1. January 2024 actual data is partial while the forecast covers the full month: do not calculate a direct variance between them. Backtest actuals and budgets represent a separate forecast experiment.

SSMS and sqlcmd client tools are installed on this computer, but this run could not connect to a local SQL Server Database Engine at localhost or SQLEXPRESS. When a local engine instance is installed and running, execute 01_create_schema.sql then 02_load_powerbi_data.sql in SSMS. The scripts stop safely if package tables or loaded rows already exist; they do not delete or overwrite existing tables or data.
"""
(PBI/"README.md").write_text(readme,encoding="utf-8")
print(f"Prepared {len(tables)} CSV tables, SQL schema/load scripts, {len(dim_month)} months, {len(m)} monthly actual rows.")
