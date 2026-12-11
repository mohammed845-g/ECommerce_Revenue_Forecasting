# Power BI and SQL Server package

This package uses curated, aggregated outputs only. It contains no customer names, addresses, emails, or item-level records.

Tables: DimMonth; FactMonthlyFinancial; DimCategory and FactCategoryPerformance; DimDepartment and FactDepartmentPerformance; FactRevenueForecast; DimScenario and FactBudgetScenario; FactBudgetBacktest.

SQLServer/01_create_schema.sql creates database ECommerceRevenueBI and its tables. SQLServer/02_load_powerbi_data.sql loads the curated data. The exports folder contains the same tables as UTF-8 CSV, also suitable for direct Power BI import.

Relationships: DimMonth[DateKey] one-to-many to each monthly fact DateKey; DimCategory[CategoryKey] to FactCategoryPerformance; DimDepartment[DepartmentKey] to FactDepartmentPerformance; DimScenario[ScenarioKey] to FactBudgetScenario. Use single-direction filtering. Sort DimMonth[YearMonth] by DateKey.

Filter actual financial trends to FactMonthlyFinancial[IsComplete] = 1. January 2024 actual data is partial while the forecast covers the full month: do not calculate a direct variance between them. Backtest actuals and budgets represent a separate forecast experiment.

SSMS and sqlcmd client tools are installed on this computer, but this run could not connect to a local SQL Server Database Engine at localhost or SQLEXPRESS. When a local engine instance is installed and running, execute 01_create_schema.sql then 02_load_powerbi_data.sql in SSMS. The scripts stop safely if package tables or loaded rows already exist; they do not delete or overwrite existing tables or data.
