from pathlib import Path
import logging

import pandas as pd
import numpy as np

from sqlalchemy import text
from src.database import get_engine

# =====================================
# 1. PROJECT CONFIGURATION
# =====================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROCESSED_PATH = PROJECT_ROOT / "data" / "processed"
REPORT_PATH = PROJECT_ROOT / "reports"
LOG_PATH = PROJECT_ROOT / "logs"

for path in [
    PROCESSED_PATH,
    REPORT_PATH,
    LOG_PATH
]:
    path.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_PATH / "extraction.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# =====================================
# 2. SQL QUERIES
# =====================================

QUERIES = {

    "customer_features": """
        SELECT *
        FROM analytics.mv_customer_features
        ORDER BY customer_id;
    """,

    "customer_order_history": """
        SELECT *
        FROM analytics.v_customer_order_history
        ORDER BY customer_id, order_date, invoice;
    """,

    "monthly_sales": """
        SELECT *
        FROM analytics.v_monthly_sales
        ORDER BY sales_month;
    """,

    "product_performance": """
        SELECT *
        FROM analytics.v_product_performance
        ORDER BY revenue DESC, stock_code;
    """,

    "country_performance": """
        SELECT *
        FROM analytics.v_country_performance
        ORDER BY revenue DESC, country;
    """,

    "business_kpis": """
        SELECT *
        FROM analytics.v_business_kpis;
    """,

    "customer_loyalty": """
        SELECT *
        FROM analytics.v_customer_loyalty;
    """

}

# =====================================
# 3. DATA EXTRACTION
# =====================================

def extract_datasets():

    engine = get_engine()

    datasets = {}

    try:

        with engine.connect() as conn:

            with conn.begin():

                conn.execute(text(
                    "SET TRANSACTION ISOLATION LEVEL "
                    "REPEATABLE READ"
                ))

                for name, query in QUERIES.items():

                    df = pd.read_sql(
                        text(query),
                        conn
                    )

                    datasets[name] = df

                    logger.info(
                        f"Extracted {name}: "
                        f"{len(df):,} records"
                    )

        return datasets

    finally:

        engine.dispose()

# =====================================
# 4. VALIDATION
# =====================================

def validate_datasets(datasets):

    customers = datasets["customer_features"]

    orders = datasets["customer_order_history"]

    monthly = datasets["monthly_sales"]

    products = datasets["product_performance"]

    countries = datasets["country_performance"]

    kpis = datasets["business_kpis"].iloc[0]

    loyalty = datasets["customer_loyalty"].iloc[0]

    invalid_rfm = (

        customers[
            ["recency", "frequency", "monetary"]
        ].isna().any(axis=1)

        | customers["recency"].lt(1)

        | customers["frequency"].lt(1)

        | customers["monetary"].le(0)

    ).sum()

    checks = [

        (
            "Customer feature count",
            5878,
            len(customers),
            0
        ),

        (
            "Duplicate customer IDs",
            0,
            customers["customer_id"]
            .duplicated().sum(),
            0
        ),

        (
            "Missing customer IDs",
            0,
            customers["customer_id"]
            .isna().sum(),
            0
        ),

        (
            "Invalid RFM records",
            0,
            invalid_rfm,
            0
        ),

        (
            "Customer monetary total",
            17374804.27,
            customers["monetary"].sum(),
            0.01 * len(customers)
        ),

        (
            "Gross purchase revenue",
            20476260.45,
            kpis["gross_revenue"],
            0.01
        ),

        (
            "Identified customer revenue",
            17374804.27,
            kpis["identified_revenue"],
            0.01
        ),

        (
            "Anonymous customer revenue",
            3101456.18,
            kpis["anonymous_revenue"],
            0.01
        ),

        (
            "Repeat customers",
            4255,
            customers["is_repeat_customer"].sum(),
            0
        ),

        (
            "One-time customers",
            1623,
            customers["frequency"].eq(1).sum(),
            0
        ),

        (
            "Repeat purchase rate",
            72.39,
            loyalty["repeat_purchase_rate"],
            0.01
        ),

        (
            "Customer order reconciliation",
            len(orders),
            customers["frequency"].sum(),
            0
        ),

        (
            "Monthly revenue reconciliation",
            20476260.45,
            monthly["revenue"].sum(),
            0.01 * len(monthly)
        ),

        (
            "Product revenue reconciliation",
            20476260.45,
            products["revenue"].sum(),
            0.01 * len(products)
        ),

        (
            "Country revenue reconciliation",
            20476260.45,
            countries["revenue"].sum(),
            0.01 * len(countries)
        )

    ]

    results = []

    for metric, expected, actual, tolerance in checks:

        passed = np.isclose(
            float(actual),
            float(expected),
            rtol=0,
            atol=tolerance
        )

        results.append({

            "Validation_Rule": metric,

            "Expected_Value": expected,

            "Actual_Value": actual,

            "Difference": round(
                float(actual) - float(expected),
                6
            ),

            "Tolerance": tolerance,

            "Status": "PASS" if passed else "FAIL"

        })

    validation = pd.DataFrame(results)

    validation.to_csv(
        REPORT_PATH / "day07_validation.csv",
        index=False
    )

    print(validation.to_string(index=False))

    if not validation["Status"].eq("PASS").all():

        raise ValueError(
            "One or more Day 7 validation checks failed."
        )

    logger.info("All 15 validation checks passed")

    return validation

# =====================================
# 5. EXPORT DATASETS
# =====================================

def export_datasets(datasets):

    summary = []

    for name, df in datasets.items():

        if name in [
            "business_kpis",
            "customer_loyalty"
        ]:

            file_path = (
                REPORT_PATH / f"day07_{name}.csv"
            )

        else:

            file_path = (
                PROCESSED_PATH / f"{name}.csv"
            )

        df.to_csv(
            file_path,
            index=False
        )

        summary.append({

            "Dataset": name,

            "Rows": len(df),

            "Columns": len(df.columns),

            "File_Size_MB": round(
                file_path.stat().st_size
                / (1024 * 1024),
                2
            ),

            "File_Path": str(
                file_path.relative_to(PROJECT_ROOT)
            )

        })

        logger.info(
            f"Exported {file_path.name}"
        )

    summary_df = pd.DataFrame(summary)

    summary_df.to_csv(

        REPORT_PATH / "day07_extraction_summary.csv",

        index=False

    )

    return summary_df

# =====================================
# 6. MAIN PIPELINE
# =====================================

def run_extraction():

    logger.info(
        "Starting Day 7 analytical extraction"
    )

    datasets = extract_datasets()

    validation = validate_datasets(datasets)

    summary = export_datasets(datasets)

    print("\nEXTRACTION SUMMARY\n")

    print(summary.to_string(index=False))

    logger.info(
        "Day 7 extraction completed successfully"
    )

    return summary, validation

if __name__ == "__main__":

    run_extraction()