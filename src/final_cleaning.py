
from pathlib import Path
import pandas as pd
import numpy as np

# ============================================================
# ECOMMERCE FINAL DATA CLEANING
# Financial Analytics & Machine Learning Project
# ============================================================

print("=" * 65)
print("ECOMMERCE FINAL DATA CLEANING")
print("=" * 65)

# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "Cleaned_Data"
OUTPUT_DIR = BASE_DIR / "Final_Data"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_FILE = OUTPUT_DIR / "final_cleaning_report.txt"
AUDIT_FILE = OUTPUT_DIR / "final_cleaning_audit.csv"

FILES = {
    "orders": "cleaned_orders.csv",
    "order_items": "cleaned_order_items.csv",
    "inventory": "cleaned_inventory_items.csv",
    "products": "cleaned_products.csv",
    "users": "cleaned_users.csv",
    "distribution_centers": "cleaned_distribution_centers.csv",
    "financial": "cleaned_financial_transactions.csv"
}

# ============================================================
# 2. LOAD DATASETS
# ============================================================

print("\n[1/7] Loading Cleaned Data...")

data = {}

for name, filename in FILES.items():

    path = INPUT_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}"
        )

    data[name] = pd.read_csv(
        path,
        low_memory=False
    )

    print(
        f"{filename}: {len(data[name]):,} rows | "
        f"{len(data[name].columns)} columns"
    )

initial_counts = {
    name: len(df)
    for name, df in data.items()
}

# ============================================================
# 3. INITIAL VALIDATION
# ============================================================

print("\n[2/7] Checking dataset structure...")

required_columns = {
    "orders": ["order_id"],
    "order_items": [
        "id", "order_id"
    ],
    "inventory": ["id"],
    "products": ["id"],
    "users": ["id"],
    "distribution_centers": ["id"],
    "financial": [
        "id", "order_id",
        "created_at", "shipped_at"
    ]
}

for name, columns in required_columns.items():

    missing = [
        col for col in columns
        if col not in data[name].columns
    ]

    if missing:
        raise ValueError(
            f"{name}: Missing required columns: {missing}"
        )

# Financial and order_items represent the same item records.
# Verify their IDs before synchronizing exclusions.

financial_ids = set(
    data["financial"]["id"].dropna()
)

item_ids = set(
    data["order_items"]["id"].dropna()
)

if financial_ids != item_ids:
    raise ValueError(
        "Financial IDs do not match Order Items IDs. "
        "Cannot safely synchronize record exclusions."
    )

# ============================================================
# 4. CLEANING AUDIT
# ============================================================

print("\n[3/7] Preparing cleaning audit...")

audit = []

def record_audit(dataset, reason, before, after):

    audit.append({
        "Dataset": dataset,
        "Cleaning_Reason": reason,
        "Records_Before": int(before),
        "Records_After": int(after),
        "Records_Removed": int(before - after)
    })

# ============================================================
# 5. DATE CLEANING
# ============================================================

print("\n[4/7] Investigating financial date consistency...")

financial = data["financial"].copy()

# Convert timestamps to UTC.
# Missing dates are preserved.

date_columns = [
    "created_at",
    "shipped_at",
    "delivered_at",
    "returned_at"
]

for col in date_columns:

    if col in financial.columns:

        financial[col] = pd.to_datetime(
            financial[col],
            errors="coerce",
            utc=True
        )

# ------------------------------------------------------------
# Rule 1: Shipped Before Created
# ------------------------------------------------------------

before = len(financial)

invalid_shipping = (
    financial["created_at"].notna()
    & financial["shipped_at"].notna()
    & (
        financial["shipped_at"]
        < financial["created_at"]
    )
)

invalid_item_ids = set(
    financial.loc[invalid_shipping, "id"]
)

removed_shipping = int(invalid_shipping.sum())

financial = financial.loc[
    ~invalid_shipping
].copy()

record_audit(
    "financial",
    "Shipped before Created",
    before,
    len(financial)
)

print(
    f"Shipped Before Created: "
    f"{removed_shipping:,} records removed"
)

# ------------------------------------------------------------
# Rule 2: Synchronize Order Items
# ------------------------------------------------------------

before = len(data["order_items"])

data["order_items"] = data["order_items"].loc[
    ~data["order_items"]["id"].isin(invalid_item_ids)
].copy()

record_audit(
    "order_items",
    "Corresponding invalid financial records",
    before,
    len(data["order_items"])
)

print(
    f"Corresponding Order Items Removed: "
    f"{before - len(data['order_items']):,}"
)

# ------------------------------------------------------------
# Keep the cleaned financial dataset
# ------------------------------------------------------------

data["financial"] = financial

# IMPORTANT:
# We do not delete records just because dates are missing.
# Missing dates can be expected depending on order status.
#
# We also do not delete:
# - Cancelled orders without shipping dates
# - Processing orders without delivery dates
# - Shipped orders without delivery dates
#
# Other date sequence violations are reported for review.

# ============================================================
# 6. FINAL INTEGRITY VALIDATION
# ============================================================

print("\n[5/7] Running final integrity validation...")

validation = []

def check_primary_key(dataset, key):

    df = data[dataset]

    missing = int(df[key].isna().sum())

    duplicates = int(
        df[key].duplicated().sum()
    )

    validation.append(
        f"{dataset} | Missing PK: {missing} | "
        f"Duplicate PK: {duplicates}"
    )

    return missing, duplicates


primary_keys = {
    "orders": "order_id",
    "order_items": "id",
    "inventory": "id",
    "products": "id",
    "users": "id",
    "distribution_centers": "id",
    "financial": "id"
}

for dataset, key in primary_keys.items():

    check_primary_key(dataset, key)


# ------------------------------------------------------------
# Foreign Key Validation
# ------------------------------------------------------------

foreign_keys = [
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "id"),
    ("order_items", "user_id", "users", "id"),
    ("order_items", "inventory_item_id", "inventory", "id"),
    ("financial", "order_id", "orders", "order_id"),
    ("financial", "inventory_item_id", "inventory", "id")
]

for child, child_key, parent, parent_key in foreign_keys:

    if child_key not in data[child].columns:
        continue

    valid_parent_ids = set(
        data[parent][parent_key].dropna()
    )

    unmatched = (
        ~data[child][child_key].isin(valid_parent_ids)
    ).sum()

    validation.append(
        f"{child} -> {parent}: "
        f"{unmatched} unmatched records"
    )


# ------------------------------------------------------------
# Financial Calculations Validation
# ------------------------------------------------------------

financial = data["financial"]

cost_column = next(
    (
        col for col in ["unit_cost", "cost"]
        if col in financial.columns
    ),
    None
)

if (
    cost_column is not None
    and "sale_price" in financial.columns
    and "gross_profit" in financial.columns
):

    expected_profit = (
        financial["sale_price"]
        - financial[cost_column]
    )

    incorrect_profit = ~np.isclose(
        financial["gross_profit"],
        expected_profit,
        rtol=1e-5,
        atol=0.01,
        equal_nan=True
    )

    validation.append(
        f"Incorrect Gross Profit Calculations: "
        f"{int(incorrect_profit.sum())}"
    )


# ------------------------------------------------------------
# Remaining Date Anomalies
# ------------------------------------------------------------

if {
    "shipped_at",
    "delivered_at"
}.issubset(financial.columns):

    delivered_before_shipped = (
        financial["delivered_at"].notna()
        & financial["shipped_at"].notna()
        & (
            financial["delivered_at"]
            < financial["shipped_at"]
        )
    ).sum()

    validation.append(
        f"Delivered Before Shipped: "
        f"{int(delivered_before_shipped)}"
    )

if {
    "delivered_at",
    "returned_at"
}.issubset(financial.columns):

    returned_before_delivered = (
        financial["returned_at"].notna()
        & financial["delivered_at"].notna()
        & (
            financial["returned_at"]
            < financial["delivered_at"]
        )
    ).sum()

    validation.append(
        f"Returned Before Delivered: "
        f"{int(returned_before_delivered)}"
    )

# ------------------------------------------------------------
# Record Count Consistency
# ------------------------------------------------------------

financial_item_ids = set(
    data["financial"]["id"].dropna()
)

order_item_ids = set(
    data["order_items"]["id"].dropna()
)

validation.append(
    "Financial / Order Items ID Match: "
    f"{financial_item_ids == order_item_ids}"
)

validation.append(
    f"Financial Records: {len(data['financial']):,}"
)

validation.append(
    f"Order Items Records: {len(data['order_items']):,}"
)

# ============================================================
# 7. SAVE FINAL DATASETS AND REPORTS
# ============================================================

print("\n[6/7] Saving Final Data...")

for name, df in data.items():

    filename = FILES[name]

    output_path = OUTPUT_DIR / filename

    df.to_csv(
        output_path,
        index=False
    )

    print(
        f"Saved: {filename} | "
        f"{len(df):,} records"
    )

# Save audit as CSV.

audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    AUDIT_FILE,
    index=False
)

# ============================================================
# 8. FINAL CLEANING REPORT
# ============================================================

print("\n[7/7] Generating final cleaning report...")

final_counts = {
    name: len(df)
    for name, df in data.items()
}

with open(
    REPORT_FILE,
    "w",
    encoding="utf-8"
) as report:

    report.write("=" * 65 + "\n")
    report.write("ECOMMERCE FINAL CLEANING REPORT\n")
    report.write("=" * 65 + "\n\n")

    report.write("DATASET SUMMARY\n")
    report.write("-" * 65 + "\n")

    for name in FILES:

        report.write(
            f"{name}: "
            f"{initial_counts[name]:,} -> "
            f"{final_counts[name]:,}\n"
        )

    report.write("\nCLEANING OPERATIONS\n")
    report.write("-" * 65 + "\n")

    for item in audit:

        report.write(
            f"{item['Dataset']} | "
            f"{item['Cleaning_Reason']} | "
            f"Removed: {item['Records_Removed']:,}\n"
        )

    report.write("\nFINAL VALIDATION\n")
    report.write("-" * 65 + "\n")

    for result in validation:

        report.write(result + "\n")

    report.write("\n" + "=" * 65 + "\n")
    report.write("FINAL CLEANING COMPLETED\n")
    report.write("=" * 65 + "\n")


# ============================================================
# FINAL OUTPUT
# ============================================================

print("\n" + "=" * 65)
print("FINAL CLEANING COMPLETED")
print("=" * 65)

print("\nFINAL DATASET SUMMARY")

for name in FILES:

    print(
        f"{name}: "
        f"{initial_counts[name]:,} -> "
        f"{final_counts[name]:,}"
    )

print("\nCLEANING AUDIT")

for item in audit:

    print(
        f"{item['Dataset']} | "
        f"{item['Cleaning_Reason']} | "
        f"Removed: {item['Records_Removed']:,}"
    )

print("\nFINAL VALIDATION")

for result in validation:

    print(result)

print("\nOutput Folder:", OUTPUT_DIR)
print("Cleaning Report:", REPORT_FILE)
print("Audit File:", AUDIT_FILE)

print("\nProcess finished successfully.")
