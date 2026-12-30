import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


def get_engine():

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME")
    )

    return create_engine(
        url,
        pool_pre_ping=True
    )


def test_connection():

    engine = get_engine()

    try:
        with engine.connect() as conn:

            result = conn.execute(
                text("SELECT current_database()")
            ).scalar()

            print("Database connected successfully!")
            print("Database:", result)

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_connection()