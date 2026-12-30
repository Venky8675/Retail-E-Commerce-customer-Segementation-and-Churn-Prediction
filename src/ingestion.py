import csv
import io
import logging
import time
from pathlib import Path

import pandas as pd

from src.database import get_engine


# Project paths

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    PROJECT_ROOT / "data" / "raw"
    / "online_retail_combined.csv"
)

LOG_PATH = PROJECT_ROOT / "logs"
REPORT_PATH = PROJECT_ROOT / "reports"

LOG_PATH.mkdir(parents=True, exist_ok=True)
REPORT_PATH.mkdir(parents=True, exist_ok=True)


# Configuration

CHUNK_SIZE = 100000
EXPECTED_ROWS = 1067371


# Logging configuration

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_PATH / "ingestion.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# Column mapping

COLUMN_MAPPING = {
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country"
}

DB_COLUMNS = list(COLUMN_MAPPING.values())


# Validate source dataset

def validate_source():

    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    headers = pd.read_csv(
        DATA_PATH,
        nrows=0
    ).columns.tolist()

    missing_columns = [
        column for column in COLUMN_MAPPING
        if column not in headers
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    logger.info("Source dataset validated successfully")


# Prepare each batch

def prepare_chunk(chunk):

    chunk = chunk.rename(
        columns=COLUMN_MAPPING
    )

    chunk = chunk[DB_COLUMNS].copy()

    chunk["customer_id"] = pd.to_numeric(
        chunk["customer_id"],
        errors="raise"
    ).astype("Int64")

    chunk["quantity"] = pd.to_numeric(
        chunk["quantity"],
        errors="raise"
    ).astype("Int64")

    chunk["invoice_date"] = pd.to_datetime(
        chunk["invoice_date"],
        errors="raise"
    )

    return chunk


# Main ingestion function

def ingest_data():

    validate_source()

    start_time = time.perf_counter()

    engine = get_engine()

    connection = None
    cursor = None

    total_inserted = 0
    batch_number = 0

    try:

        connection = engine.raw_connection()
        cursor = connection.cursor()

        # Prevent concurrent ingestion

        cursor.execute("""
            LOCK TABLE raw.retail_transactions
            IN SHARE ROW EXCLUSIVE MODE;
        """)

        # Prevent duplicate ingestion

        cursor.execute("""
            SELECT COUNT(*)
            FROM raw.retail_transactions;
        """)

        existing_records = cursor.fetchone()[0]

        if existing_records > 0:
            raise RuntimeError(
                f"Table already contains "
                f"{existing_records} records. "
                "Ingestion stopped to prevent duplicates."
            )

        logger.info("Starting full data ingestion")

        reader = pd.read_csv(
            DATA_PATH,
            chunksize=CHUNK_SIZE,
            dtype={
                "Invoice": "string",
                "StockCode": "string",
                "Description": "string",
                "Price": "string",
                "Country": "string"
            },
            keep_default_na=False,
            na_values=[""]
        )

        copy_sql = """
            COPY raw.retail_transactions (
                invoice,
                stock_code,
                description,
                quantity,
                invoice_date,
                price,
                customer_id,
                country
            )
            FROM STDIN
            WITH (
                FORMAT CSV,
                NULL '',
                HEADER FALSE
            );
        """

        for chunk in reader:

            batch_number += 1

            chunk = prepare_chunk(chunk)

            with io.StringIO() as buffer:

                chunk.to_csv(
                    buffer,
                    index=False,
                    header=False,
                    na_rep="",
                    quoting=csv.QUOTE_MINIMAL
                )

                buffer.seek(0)

                cursor.copy_expert(
                    copy_sql,
                    buffer
                )

            total_inserted += len(chunk)

            logger.info(
                f"Batch {batch_number} | "
                f"Inserted: {len(chunk):,} | "
                f"Total: {total_inserted:,}"
            )

        # Verify database record count

        cursor.execute("""
            SELECT COUNT(*)
            FROM raw.retail_transactions;
        """)

        database_records = cursor.fetchone()[0]

        if total_inserted != EXPECTED_ROWS:
            raise ValueError(
                f"Expected {EXPECTED_ROWS} rows, "
                f"but processed {total_inserted}"
            )

        if database_records != EXPECTED_ROWS:
            raise ValueError(
                f"Database contains {database_records} "
                f"instead of {EXPECTED_ROWS} records"
            )

        connection.commit()

        logger.info("Database transaction committed")

    except Exception:

        if connection is not None:
            connection.rollback()

        logger.exception(
            "Ingestion failed. Uncommitted changes rolled back."
        )

        raise

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()

        engine.dispose()

    elapsed_time = time.perf_counter() - start_time

    records_per_second = (
        total_inserted / elapsed_time
    )

    # Generate ingestion summary

    summary = pd.DataFrame({
        "Metric": [
            "Expected Records",
            "Inserted Records",
            "Database Records",
            "Batch Size",
            "Total Batches",
            "Ingestion Time (Seconds)",
            "Records Per Second",
            "Status"
        ],
        "Value": [
            EXPECTED_ROWS,
            total_inserted,
            database_records,
            CHUNK_SIZE,
            batch_number,
            round(elapsed_time, 2),
            round(records_per_second, 2),
            "SUCCESS"
        ]
    })

    report_file = (
        REPORT_PATH / "day04_ingestion_summary.csv"
    )

    summary.to_csv(
        report_file,
        index=False
    )

    logger.info("Ingestion completed successfully")

    logger.info(
        f"Total records inserted: {total_inserted:,}"
    )

    logger.info(
        f"Ingestion time: {elapsed_time:.2f} seconds"
    )

    logger.info(
        f"Report saved: {report_file}"
    )

    return summary


# Execute module

if __name__ == "__main__":

    result = ingest_data()

    print("\nINGESTION SUMMARY\n")

    print(result.to_string(index=False))