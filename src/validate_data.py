
import pandas as pd
import numpy as np
from pathlib import Path

# =========================================================
# 1. PROJECT PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "cleaned_data"

# =========================================================
# 2. LOAD CLEANED DATA
# =========================================================

def load_cleaned_data():

    print("\n[1/8] Loading cleaned datasets...")

    files = {
        "orders": "cleaned_orders.csv",
        "order_items": "cleaned_order_items.csv",
        "inventory": "cleaned_inventory_items.csv",
        "products": "cleaned_products.csv",
        "users": "cleaned_users.csv",
        "distribution_centers": "cleaned_distribution_centers.csv",
        "financial": "cleaned_financial_transactions.csv"
    }

    data = {}

    for name, filename in files.items():

        path = DATA_DIR / filename

        if not path.exists():
            raise FileNotFoundError(
                f"Missing file: {path}"
            )

        data[name] = pd.read_csv(path)

        print(f"{filename}: {data[name].shape}")

    return data


# =========================================================
# 3. PRIMARY KEY VALIDATION
# =========================================================

def validate_primary_keys(data):

    print("\n[2/8] PRIMARY KEY VALIDATION")

    primary_keys = {
        "orders": "order_id",
        "order_items": "id",
        "inventory": "id",
        "products": "id",
        "users": "id",
        "distribution_centers": "id",
        "financial": "id"
    }

    for name, key in primary_keys.items():

        df = data[name]

        missing = df[key].isna().sum()
        duplicates = df[key].duplicated().sum()

        print(f"\n{name.upper()}")

        print(f"Missing Primary Keys: {missing}")
        print(f"Duplicate Primary Keys: {duplicates}")


# =========================================================
# 4. FOREIGN KEY VALIDATION
# =========================================================

def validate_foreign_keys(data):

    print("\n[3/8] FOREIGN KEY VALIDATION")

    orders = data["orders"]
    order_items = data["order_items"]
    inventory = data["inventory"]
    products = data["products"]
    users = data["users"]
    financial = data["financial"]

    checks = {
        "Order Items -> Orders": (
            order_items["order_id"],
            orders["order_id"]
        ),

        "Order Items -> Products": (
            order_items["product_id"],
            products["id"]
        ),

        "Order Items -> Users": (
            order_items["user_id"],
            users["id"]
        ),

        "Order Items -> Inventory": (
            order_items["inventory_item_id"],
            inventory["id"]
        ),

        "Financial -> Orders": (
            financial["order_id"],
            orders["order_id"]
        ),

        "Financial -> Inventory": (
            financial["inventory_item_id"],
            inventory["id"]
        )
    }

    for name, (child, parent) in checks.items():

        missing = (~child.isin(parent)).sum()

        print(f"{name}: {missing} unmatched records")


# =========================================================
# 5. FINANCIAL VALIDATION
# =========================================================

def validate_financial_values(data):

    print("\n[4/8] FINANCIAL VALIDATION")

    financial = data["financial"]

    checks = {
        "Negative Sale Prices":
            (financial["sale_price"] < 0).sum(),

        "Negative Unit Costs":
            (financial["unit_cost"] < 0).sum(),

        "Missing Sale Prices":
            financial["sale_price"].isna().sum(),

        "Missing Unit Costs":
            financial["unit_cost"].isna().sum(),

        "Missing Gross Profit":
            financial["gross_profit"].isna().sum(),

        "Negative Revenue":
            (financial["revenue"] < 0).sum()
    }

    for name, result in checks.items():

        print(f"{name}: {result}")


# =========================================================
# 6. MERGE VALIDATION
# =========================================================

def validate_merge(data):

    print("\n[5/8] MERGE VALIDATION")

    original = data["order_items"]
    financial = data["financial"]

    print("Original Order Items:", len(original))
    print("Financial Records:", len(financial))

    print(
        "Record Count Difference:",
        len(financial) - len(original)
    )

    print(
        "Missing Original Item IDs:",
        (~original["id"].isin(financial["id"])).sum()
    )

    print(
        "Unexpected Financial Item IDs:",
        (~financial["id"].isin(original["id"])).sum()
    )


# =========================================================
# 7. DATE AND STATUS VALIDATION
# =========================================================

def validate_dates_and_status(data):

    print("\n[6/8] DATE AND STATUS VALIDATION")

    financial = data["financial"]

    date_columns = [
        "created_at",
        "shipped_at",
        "delivered_at",
        "returned_at"
    ]

    for column in date_columns:

        if column not in financial.columns:
            continue

        dates = pd.to_datetime(
            financial[column],
            errors="coerce",
            utc=True
        )

        missing = dates.isna().sum()

        print(f"\n{column}")
        print("Missing Dates:", missing)

        if dates.notna().any():

            print("Earliest:", dates.min())
            print("Latest:", dates.max())

    print("\nMissing Created Dates by Status:")

    created_dates = pd.to_datetime(
        financial["created_at"],
        errors="coerce",
        utc=True
    )

    print(
        financial.assign(
            date_missing=created_dates.isna()
        )
        .groupby("status")["date_missing"]
        .sum()
    )

    print("\nStatus Distribution:")

    print(
        financial["status"].value_counts(
            dropna=False
        )
    )

    print("\n" + "=" * 60)
    print("STATUS AND DATE CONSISTENCY CHECK")
    print("=" * 60)

    date_columns = [
        "created_at",
        "shipped_at",
        "delivered_at",
        "returned_at"
    ]

    for col in date_columns:
        financial[col] = pd.to_datetime(
            financial[col],
            errors="coerce",
            utc=True
        )

    # Missing dates by status
    print("\nMissing Dates by Status:")

    for col in date_columns:
        print(f"\n{col}:")

        print(
            financial.groupby("status")[col]
            .apply(lambda x: x.isna().sum())
        )

    # Check logically inconsistent dates

    print("\nDate Consistency:")

    checks = {
        "Shipped before Created": (
                financial["shipped_at"] < financial["created_at"]
        ),

        "Delivered before Shipped": (
                financial["delivered_at"] < financial["shipped_at"]
        ),

        "Returned before Delivered": (
                financial["returned_at"] < financial["delivered_at"]
        )
    }

    for name, condition in checks.items():
        print(f"{name}: {condition.sum()}")

    # Check statuses against expected date availability

    expected_dates = {
        "Complete": "delivered_at",
        "Returned": "returned_at",
        "Shipped": "shipped_at"
    }

    print("\nStatus Date Availability:")

    for status, date_col in expected_dates.items():
        subset = financial[
            financial["status"] == status
            ]

        print(
            f"{status} without {date_col}: "
            f"{subset[date_col].isna().sum()}"
        )


# =========================================================
# 8. PROFIT CALCULATION VALIDATION
# =========================================================

def validate_profit(data):

    print("\n[7/8] PROFIT VALIDATION")

    financial = data["financial"]

    valid = (
        financial["sale_price"].notna()
        & financial["unit_cost"].notna()
        & financial["gross_profit"].notna()
    )

    expected_profit = (
        financial.loc[valid, "sale_price"]
        - financial.loc[valid, "unit_cost"]
    )

    actual_profit = financial.loc[
        valid, "gross_profit"
    ]

    differences = (
        actual_profit - expected_profit
    ).abs()

    incorrect = (differences > 0.01).sum()

    print("Valid Profit Records:", valid.sum())
    print("Incorrect Profit Calculations:", incorrect)

    print(
        "Missing Cost Flag Mismatches:",
        (
            financial["cost_missing"].astype(bool)
            != financial["unit_cost"].isna()
        ).sum()
    )


# =========================================================
# 9. FINAL SUMMARY
# =========================================================

def final_summary(data):

    print("\n[8/8] FINAL DATASET SUMMARY")

    for name, df in data.items():

        print(
            f"{name}: {len(df):,} rows | "
            f"{len(df.columns)} columns"
        )

    print("\nFinancial Dataset Information:")

    financial = data["financial"]

    print("Total Records:", len(financial))

    print(
        "Total Revenue:",
        financial["revenue"].sum()
    )

    print(
        "Total Gross Profit:",
        financial["gross_profit"].sum()
    )

    print(
        "Missing Values:",
        financial.isna().sum().sum()
    )


# =========================================================
# MAIN EXECUTION
# =========================================================

def main():

    print("=" * 60)
    print("ECOMMERCE FINANCIAL DATA VALIDATION")
    print("=" * 60)

    data = load_cleaned_data()

    validate_primary_keys(data)

    validate_foreign_keys(data)

    validate_financial_values(data)

    validate_merge(data)

    validate_dates_and_status(data)

    validate_profit(data)

    final_summary(data)

    print("\n" + "=" * 60)
    print("VALIDATION COMPLETED")
    print("=" * 60)


if __name__ == "__main__":

    main()
