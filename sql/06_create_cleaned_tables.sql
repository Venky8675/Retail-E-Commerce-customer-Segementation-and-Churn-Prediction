CREATE SCHEMA IF NOT EXISTS cleaned;

CREATE TABLE IF NOT EXISTS cleaned.transactions (

    transaction_id BIGINT PRIMARY KEY,

    invoice VARCHAR(30) NOT NULL,

    stock_code VARCHAR(30) NOT NULL,

    description TEXT,

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    invoice_date TIMESTAMP NOT NULL,

    price NUMERIC(18,6) NOT NULL
        CHECK (price > 0),

    customer_id INTEGER,

    country VARCHAR(100),

    description_missing BOOLEAN,

    transaction_type VARCHAR(40),

    total_amount NUMERIC(24,6),

    year INTEGER,

    month INTEGER,

    year_month VARCHAR(7),

    day_of_week VARCHAR(15),

    has_customer_id BOOLEAN

);


CREATE TABLE IF NOT EXISTS cleaned.customer_transactions
(
    LIKE cleaned.transactions INCLUDING ALL
);


ALTER TABLE cleaned.customer_transactions
ALTER COLUMN customer_id SET NOT NULL;