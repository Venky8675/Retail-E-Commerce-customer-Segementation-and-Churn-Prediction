from pathlib import Path
import logging

import pandas as pd

from sqlalchemy import text
from src.database import get_engine


# =====================================
# 1. PROJECT CONFIGURATION
# =====================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INTERIM_PATH = PROJECT_ROOT / "data" / "interim"
REPORT_PATH = PROJECT_ROOT / "reports"
LOG_PATH = PROJECT_ROOT / "logs"

for path in [INTERIM_PATH, REPORT_PATH, LOG_PATH]:
    path.mkdir(parents=True, exist_ok=True)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_PATH / "preprocessing.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


SOURCE_COLUMNS = [
    "invoice",
    "stock_code",
    "description",
    "quantity",
    "invoice_date",
    "price",
    "customer_id",
    "country"
]


# =====================================
# 2. EXTRACT RAW DATA
# =====================================

def load_raw_data():

    engine = get_engine()

    query = """
        SELECT
            transaction_id,
            invoice,
            stock_code,
            description,
            quantity,
            invoice_date,
            price,
            customer_id,
            country
        FROM raw.retail_transactions
        ORDER BY transaction_id;
    """

    try:

        with engine.connect() as conn:

            df = pd.read_sql(
                text(query),
                conn
            )

        logger.info(
            f"Loaded {len(df):,} raw records"
        )

        return df

    finally:

        engine.dispose()


# =====================================
# 3. STANDARDIZE DATA TYPES
# =====================================

def standardize_data(df):

    df = df.copy()

    text_columns = [
        "invoice",
        "stock_code",
        "description",
        "country"
    ]

    for column in text_columns:

        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    df["invoice"] = df["invoice"].str.upper()

    df["stock_code"] = df["stock_code"].str.upper()

    df["customer_id"] = pd.to_numeric(
        df["customer_id"],
        errors="raise"
    ).astype("Int64")

    df["quantity"] = pd.to_numeric(
        df["quantity"],
        errors="raise"
    ).astype("Int64")

    df["price"] = pd.to_numeric(
        df["price"],
        errors="raise"
    )

    df["invoice_date"] = pd.to_datetime(
        df["invoice_date"],
        errors="coerce"
    )

    logger.info("Data types standardized")

    return df


# =====================================
# 4. DATA QUALITY REPORT
# =====================================

def quality_report(df):

    return pd.Series({

        "total_records": len(df),

        "unique_customers":
            df["customer_id"].nunique(),

        "missing_customer_ids":
            df["customer_id"].isna().sum(),

        "missing_descriptions":
            df["description"].isna().sum(),

        "duplicate_records":
            df.duplicated(
                subset=SOURCE_COLUMNS
            ).sum(),

        "negative_quantities":
            df["quantity"].lt(0).sum(),

        "zero_quantities":
            df["quantity"].eq(0).sum(),

        "negative_prices":
            df["price"].lt(0).sum(),

        "zero_prices":
            df["price"].eq(0).sum(),

        "cancelled_transactions":
            df["invoice"].str.startswith(
                "C", na=False
            ).sum(),

        "missing_invoice_dates":
            df["invoice_date"].isna().sum()

    })


# =====================================
# 5. REMOVE EXACT DUPLICATES
# =====================================

def remove_duplicates(df):

    before = len(df)

    df = df.drop_duplicates(
        subset=SOURCE_COLUMNS,
        keep="first"
    ).copy()

    removed = before - len(df)

    logger.info(
        f"Duplicate records removed: {removed:,}"
    )

    return df, removed


# =====================================
# 6. RECOVER MISSING DESCRIPTIONS
# =====================================

def handle_missing_descriptions(df):

    df = df.copy()

    before = df["description"].isna().sum()

    valid_descriptions = df.dropna(
        subset=["stock_code", "description"]
    )

    # Count distinct descriptions per product

    description_counts = (
        valid_descriptions
        .groupby("stock_code")["description"]
        .nunique()
    )

    # Use only products with one known description

    reliable_codes = description_counts[
        description_counts == 1
    ].index

    description_mapping = (
        valid_descriptions[
            valid_descriptions["stock_code"]
            .isin(reliable_codes)
        ]
        .drop_duplicates("stock_code")
        .set_index("stock_code")["description"]
    )

    missing_mask = df["description"].isna()

    df.loc[missing_mask, "description"] = (
        df.loc[missing_mask, "stock_code"]
        .map(description_mapping)
    )

    remaining = df["description"].isna().sum()

    recovered = before - remaining

    # Preserve unresolved missingness as a flag

    df["description_missing"] = (
        df["description"].isna()
    )

    df["description"] = (
        df["description"]
        .fillna("Unknown Product")
    )

    logger.info(
        f"Descriptions recovered: {recovered:,}"
    )

    logger.info(
        f"Unresolved descriptions: {remaining:,}"
    )

    return df, recovered, remaining


# =====================================
# 7. CLASSIFY TRANSACTIONS
# =====================================

def classify_transactions(df):

    df = df.copy()

    cancelled = df["invoice"].str.startswith(
        "C", na=False
    )

    negative_quantity = (
        df["quantity"].lt(0).fillna(False)
    )

    valid_identifiers = (
        df["invoice"].notna()
        & df["stock_code"].notna()
        & df["invoice_date"].notna()
    )

    invalid = (
        ~valid_identifiers
        | df["quantity"].isna()
        | df["price"].isna()
        | df["price"].lt(0).fillna(False)
        | df["quantity"].eq(0).fillna(False)
    )

    return_mask = (
        (cancelled | negative_quantity)
        & ~invalid
    )

    purchase_mask = (
        ~cancelled
        & df["quantity"].gt(0).fillna(False)
        & df["price"].gt(0).fillna(False)
        & ~invalid
    )

    df["transaction_type"] = "QUARANTINED"

    df.loc[
        return_mask,
        "transaction_type"
    ] = "RETURN_OR_CANCELLATION"

    df.loc[
        purchase_mask,
        "transaction_type"
    ] = "PURCHASE"

    logger.info("Transaction classification completed")

    return df


# =====================================
# 8. FEATURE ENGINEERING
# =====================================

def create_features(df):

    df = df.copy()

    df["total_amount"] = (
        df["quantity"] * df["price"]
    ).round(6)

    df["year"] = (
        df["invoice_date"].dt.year
        .astype("Int64")
    )

    df["month"] = (
        df["invoice_date"].dt.month
        .astype("Int64")
    )

    df["year_month"] = (
        df["invoice_date"]
        .dt.strftime("%Y-%m")
    )

    df["day_of_week"] = (
        df["invoice_date"].dt.day_name()
    )

    df["has_customer_id"] = (
        df["customer_id"].notna()
    )

    logger.info("Transaction features created")

    return df


# =====================================
# 9. CREATE ANALYTICAL DATASETS
# =====================================

def split_datasets(df):

    cleaned = df[
        df["transaction_type"] == "PURCHASE"
    ].copy()

    customer = cleaned[
        cleaned["has_customer_id"]
    ].copy()

    returned = df[
        df["transaction_type"]
        == "RETURN_OR_CANCELLATION"
    ].copy()

    quarantined = df[
        df["transaction_type"] == "QUARANTINED"
    ].copy()

    return cleaned, customer, returned, quarantined


# =====================================
# 10. VALIDATE CLEANED DATA
# =====================================

def validate_cleaned_data(
    deduplicated_count,
    cleaned,
    customer,
    returned,
    quarantined
):

    assert len(cleaned) > 0

    assert len(customer) > 0

    assert cleaned["quantity"].gt(0).all()

    assert cleaned["price"].gt(0).all()

    assert cleaned["total_amount"].gt(0).all()

    assert cleaned["invoice_date"].notna().all()

    assert cleaned["invoice"].notna().all()

    assert cleaned["stock_code"].notna().all()

    assert not cleaned["invoice"].str.startswith(
        "C", na=False
    ).any()

    assert customer["customer_id"].notna().all()

    assert cleaned["transaction_id"].is_unique

    assert customer["transaction_id"].isin(
        cleaned["transaction_id"]
    ).all()

    assert (
        len(cleaned)
        + len(returned)
        + len(quarantined)
        == deduplicated_count
    )

    logger.info("All preprocessing checks passed")


# =====================================
# 11. EXPORT DATASETS
# =====================================

def export_datasets(
    cleaned,
    customer,
    returned,
    quarantined
):

    datasets = {
        "cleaned_transactions": cleaned,
        "customer_transactions": customer,
        "returned_transactions": returned,
        "quarantined_transactions": quarantined
    }

    for name, dataset in datasets.items():

        file_path = INTERIM_PATH / f"{name}.csv"

        dataset.to_csv(
            file_path,
            index=False
        )

        logger.info(
            f"Exported {name}: {len(dataset):,} records"
        )


# =====================================
# 12. GENERATE REPORTS
# =====================================

def generate_reports(
    raw_quality,
    raw_count,
    duplicates_removed,
    recovered,
    unresolved,
    cleaned,
    customer,
    returned,
    quarantined
):

    summary = pd.DataFrame({

        "Metric": [
            "Raw Records",
            "Duplicates Removed",
            "Deduplicated Records",
            "Descriptions Recovered",
            "Unresolved Descriptions",
            "Cleaned Purchase Records",
            "Customer Transaction Records",
            "Anonymous Purchase Records",
            "Return or Cancellation Records",
            "Quarantined Records",
            "Unique Identified Customers",
            "Gross Purchase Revenue"
        ],

        "Value": [
            raw_count,
            duplicates_removed,
            raw_count - duplicates_removed,
            recovered,
            unresolved,
            len(cleaned),
            len(customer),
            len(cleaned) - len(customer),
            len(returned),
            len(quarantined),
            customer["customer_id"].nunique(),
            round(cleaned["total_amount"].sum(), 2)
        ]

    })

    cleaned_quality = quality_report(cleaned)

    comparison = pd.DataFrame({
        "Before_Cleaning": raw_quality,
        "After_Cleaning": cleaned_quality
    })

    comparison["Difference"] = (
        comparison["Before_Cleaning"]
        - comparison["After_Cleaning"]
    )

    comparison.index.name = "Metric"

    summary.to_csv(
        REPORT_PATH / "day05_cleaning_summary.csv",
        index=False
    )

    comparison.to_csv(
        REPORT_PATH
        / "day05_data_quality_comparison.csv"
    )

    return summary, comparison


# =====================================
# 13. MAIN PREPROCESSING PIPELINE
# =====================================

def run_preprocessing():

    logger.info("Starting preprocessing pipeline")

    raw_df = load_raw_data()

    raw_count = len(raw_df)

    if raw_count != 1067371:

        raise ValueError(
            f"Unexpected raw record count: {raw_count}"
        )

    raw_quality = quality_report(raw_df)

    # Remove source duplicates before normalization

    df, duplicates_removed = remove_duplicates(
        raw_df
    )

    del raw_df

    df = standardize_data(df)

    df, recovered, unresolved = (
        handle_missing_descriptions(df)
    )

    df = classify_transactions(df)

    df = create_features(df)

    cleaned, customer, returned, quarantined = (
        split_datasets(df)
    )

    validate_cleaned_data(
        len(df),
        cleaned,
        customer,
        returned,
        quarantined
    )

    export_datasets(
        cleaned,
        customer,
        returned,
        quarantined
    )

    summary, comparison = generate_reports(
        raw_quality,
        raw_count,
        duplicates_removed,
        recovered,
        unresolved,
        cleaned,
        customer,
        returned,
        quarantined
    )

    logger.info("Preprocessing completed successfully")

    print("\nCLEANING SUMMARY\n")
    print(summary.to_string(index=False))

    print("\nDATA QUALITY COMPARISON\n")
    print(comparison)

    return summary, comparison


if __name__ == "__main__":

    run_preprocessing()