import pandas as pd
import numpy as np
from pathlib import Path

# =========================================================
# 1. PROJECT PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "cleaned_data"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FILES = [
    "orders.csv",
    "order_items.csv",
    "inventory_items.csv",
    "products.csv",
    "users.csv",
    "distribution_centers.csv"
]

# =========================================================
# 2. LOAD DATA
# =========================================================

def load_data(filename):

    # Search directly inside data or its subfolders
    matches = list(DATA_DIR.rglob(filename))

    if not matches:
        raise FileNotFoundError(
            f"Cannot find {filename} inside {DATA_DIR}"
        )

    return pd.read_csv(matches[0])


def load_all_data():

    print("\n[1/7] Loading datasets...")

    data = {}

    for filename in FILES:

        name = filename.replace(".csv", "")

        data[name] = load_data(filename)

        print(
            f"{filename}: {data[name].shape}"
        )

    return data


# =========================================================
# 3. DATA CLEANING
# =========================================================

def clean_text(df):

    for col in df.select_dtypes(include=["object"]).columns:

        df[col] = df[col].apply(
            lambda x: x.strip() if isinstance(x, str) else x
        )

    return df


def remove_duplicates(df, key):

    before = len(df)

    df = df.drop_duplicates(subset=key, keep="first")

    removed = before - len(df)

    return df, removed


def convert_dates(df, columns):

    for col in columns:

        if col in df.columns:

            df[col] = pd.to_datetime(
                df[col],
                errors="coerce",
                utc=True
            )

    return df


def convert_numeric(df, columns):

    for col in columns:

        if col in df.columns:

            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

    return df


# =========================================================
# 4. PREPROCESS INDIVIDUAL DATASETS
# =========================================================

def preprocess_data(data):

    print("\n[2/7] Cleaning datasets...")

    primary_keys = {
        "orders": "order_id",
        "order_items": "id",
        "inventory_items": "id",
        "products": "id",
        "users": "id",
        "distribution_centers": "id"
    }

    duplicate_report = {}

    for name, df in data.items():

        df = clean_text(df)

        key = primary_keys[name]

        # Remove rows without primary keys
        df = df.dropna(subset=[key]).copy()

        # Remove duplicate records based on primary key
        df, removed = remove_duplicates(df, key)

        duplicate_report[name] = removed

        data[name] = df

    print("\n[3/7] Converting data types...")

    date_columns = {
        "orders": [
            "created_at", "returned_at",
            "shipped_at", "delivered_at"
        ],

        "order_items": [
            "created_at", "shipped_at",
            "delivered_at", "returned_at"
        ],

        "inventory_items": [
            "created_at", "sold_at"
        ],

        "users": ["created_at"]
    }

    for name, columns in date_columns.items():

        data[name] = convert_dates(
            data[name], columns
        )

    numeric_columns = {
        "orders": ["user_id", "num_of_item"],

        "order_items": [
            "order_id", "user_id", "product_id",
            "inventory_item_id", "sale_price"
        ],

        "inventory_items": [
            "product_id", "cost",
            "product_retail_price",
            "product_distribution_center_id"
        ],

        "products": [
            "cost", "retail_price",
            "distribution_center_id"
        ],

        "users": [
            "age", "postal_code",
            "latitude", "longitude"
        ],

        "distribution_centers": [
            "latitude", "longitude"
        ]
    }

    for name, columns in numeric_columns.items():

        data[name] = convert_numeric(
            data[name], columns
        )

    # Remove invalid negative financial values
    for name, column in [
        ("order_items", "sale_price"),
        ("inventory_items", "cost"),
        ("products", "cost"),
        ("products", "retail_price")
    ]:

        data[name] = data[name][
            data[name][column].isna()
            | (data[name][column] >= 0)
        ].copy()

    print("\n[4/7] Individual datasets cleaned.")

    print("\nDuplicate records removed:")

    for name, count in duplicate_report.items():

        print(f"{name}: {count}")

    return data


# =========================================================
# 5. BUILD FINANCIAL TRANSACTIONS DATASET
# =========================================================

def build_financial_dataset(data):

    print("\n[5/7] Building financial transactions...")

    order_items = data["order_items"].copy()

    inventory = data["inventory_items"].copy()

    # Select inventory information needed for financial analysis

    inventory_columns = [
        "id",
        "cost",
        "product_category",
        "product_name",
        "product_brand",
        "product_department",
        "product_retail_price",
        "product_distribution_center_id"
    ]

    inventory = inventory[inventory_columns].copy()

    inventory.rename(
        columns={
            "id": "inventory_item_id",
            "cost": "unit_cost",
            "product_category": "category",
            "product_name": "product_name",
            "product_brand": "brand",
            "product_department": "department",
            "product_retail_price": "retail_price",
            "product_distribution_center_id": "distribution_center_id"
        },
        inplace=True
    )

    # Merge actual item cost with each order item

    financial_data = order_items.merge(
        inventory,
        on="inventory_item_id",
        how="left",
        validate="many_to_one"
    )

    # Data quality indicators

    financial_data["cost_missing"] = (
        financial_data["unit_cost"].isna()
    )

    financial_data["revenue"] = (
        financial_data["sale_price"]
    )

    # Profit is only meaningful when cost is available

    financial_data["gross_profit"] = (
        financial_data["sale_price"]
        - financial_data["unit_cost"]
    )

    financial_data.loc[
        financial_data["cost_missing"],
        "gross_profit"
    ] = np.nan

    # Time features

    financial_data["year"] = (
        financial_data["created_at"].dt.year
    )

    financial_data["month"] = (
        financial_data["created_at"].dt.month
    )

    financial_data["quarter"] = (
        financial_data["created_at"].dt.quarter
    )

    financial_data["financial_month"] = (
        financial_data["created_at"].dt.to_period("M").astype("string")
    )

    # Standardize status

    financial_data["status"] = (
        financial_data["status"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    return financial_data


# =========================================================
# 6. SAVE CLEANED DATASETS
# =========================================================

def save_data(data, financial_data):

    print("\n[6/7] Saving cleaned datasets...")

    for name, df in data.items():

        output_path = OUTPUT_DIR / f"cleaned_{name}.csv"

        df.to_csv(
            output_path,
            index=False,
            encoding="utf-8-sig"
        )

        print(f"Saved: {output_path.name}")

    financial_path = (
        OUTPUT_DIR / "cleaned_financial_transactions.csv"
    )

    financial_data.to_csv(
        financial_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Saved: {financial_path.name}")


# =========================================================
# 7. FINAL VALIDATION
# =========================================================

def validate_data(data, financial_data):

    print("\n[7/7] Final validation...")

    print("\nFinancial Dataset:")
    print(f"Rows: {len(financial_data):,}")
    print(f"Columns: {len(financial_data.columns)}")

    print(
        "Missing inventory costs:",
        financial_data["cost_missing"].sum()
    )

    print(
        "Duplicate transaction IDs:",
        financial_data["id"].duplicated().sum()
    )

    print("\nTransaction Status Distribution:")

    print(
        financial_data["status"].value_counts(
            dropna=False
        )
    )

    print("\nDataset Shapes:")

    for name, df in data.items():

        print(f"{name}: {df.shape}")

    print("\nOutput Folder:")
    print(OUTPUT_DIR)


# =========================================================
# MAIN EXECUTION
# =========================================================

def main():

    print("=" * 60)
    print("ECOMMERCE FINANCIAL DATA PREPROCESSING")
    print("=" * 60)

    data = load_all_data()

    data = preprocess_data(data)

    financial_data = build_financial_dataset(data)

    save_data(data, financial_data)

    validate_data(data, financial_data)

    print("\n" + "=" * 60)
    print("PREPROCESSING COMPLETED SUCCESSFULLY")
    print("=" * 60)

if __name__ == "__main__":

    main()
