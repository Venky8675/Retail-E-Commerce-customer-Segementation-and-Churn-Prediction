from pathlib import Path

import pandas as pd

from sqlalchemy import text

from src.database import get_engine


# Project paths

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_PATH = PROJECT_ROOT / "reports"

REPORT_PATH.mkdir(
    parents=True,
    exist_ok=True
)


# Expected results from Day 1

EXPECTED_METRICS = {
    "total_records": 1067371,
    "unique_customers": 5942,
    "unique_invoices": 53628,
    "unique_products": 5305,
    "unique_countries": 43,
    "missing_customer_ids": 243007,
    "missing_descriptions": 4382,
    "negative_quantities": 22950,
    "zero_quantities": 0,
    "negative_prices": 5,
    "zero_prices": 6202,
    "cancelled_transactions": 19494,
    "duplicate_records": 34335
}


# Database validation function

def validate_database():

    engine = get_engine()

    summary_query = """
        SELECT
            COUNT(*) AS total_records,

            COUNT(DISTINCT customer_id)
                AS unique_customers,

            COUNT(DISTINCT invoice)
                AS unique_invoices,

            COUNT(DISTINCT stock_code)
                AS unique_products,

            COUNT(DISTINCT country)
                AS unique_countries,

            COUNT(*) FILTER (
                WHERE customer_id IS NULL
            ) AS missing_customer_ids,

            COUNT(*) FILTER (
                WHERE description IS NULL
            ) AS missing_descriptions,

            COUNT(*) FILTER (
                WHERE quantity < 0
            ) AS negative_quantities,

            COUNT(*) FILTER (
                WHERE quantity = 0
            ) AS zero_quantities,

            COUNT(*) FILTER (
                WHERE price < 0
            ) AS negative_prices,

            COUNT(*) FILTER (
                WHERE price = 0
            ) AS zero_prices,

            COUNT(*) FILTER (
                WHERE invoice ILIKE 'C%'
            ) AS cancelled_transactions

        FROM raw.retail_transactions;
    """

    duplicate_query = """
        SELECT COALESCE(
            SUM(record_count - 1), 0
        ) AS duplicate_records

        FROM (
            SELECT COUNT(*) AS record_count

            FROM raw.retail_transactions

            GROUP BY
                invoice,
                stock_code,
                description,
                quantity,
                invoice_date,
                price,
                customer_id,
                country

            HAVING COUNT(*) > 1

        ) AS duplicates;
    """

    try:

        print("Starting database validation...")

        with engine.connect() as conn:

            result = conn.execute(
                text(summary_query)
            ).mappings().one()

            actual_metrics = dict(result)

            duplicate_count = conn.execute(
                text(duplicate_query)
            ).scalar()

            actual_metrics["duplicate_records"] = (
                duplicate_count
            )

        # Compare expected and actual results

        validation_results = []

        for metric, expected_value in EXPECTED_METRICS.items():

            actual_value = int(
                actual_metrics[metric]
            )

            difference = (
                actual_value - expected_value
            )

            status = (
                "PASS"
                if difference == 0
                else "FAIL"
            )

            validation_results.append({
                "Metric": metric,
                "Expected_Value": expected_value,
                "Actual_Value": actual_value,
                "Difference": difference,
                "Status": status
            })

        report = pd.DataFrame(
            validation_results
        )

        # Export reconciliation report

        report_file = (
            REPORT_PATH / "day04_reconciliation.csv"
        )

        report.to_csv(
            report_file,
            index=False
        )

        passed = report["Status"].eq("PASS").sum()

        failed = report["Status"].eq("FAIL").sum()

        print("\nDATA RECONCILIATION REPORT\n")

        print(report.to_string(index=False))

        print("\nVALIDATION SUMMARY")

        print(f"Total checks: {len(report)}")

        print(f"Passed: {passed}")

        print(f"Failed: {failed}")

        print(f"\nReport saved: {report_file}")

        if failed > 0:

            raise AssertionError(
                f"{failed} validation checks failed. "
                "Review the reconciliation report."
            )

        print("\nAll validation checks passed!")

        return report

    finally:

        engine.dispose()


# Execute module

if __name__ == "__main__":

    validate_database()