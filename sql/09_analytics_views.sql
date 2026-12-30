CREATE SCHEMA IF NOT EXISTS analytics;


-- 1. Business KPI view

CREATE OR REPLACE VIEW analytics.v_business_kpis AS

SELECT
    COUNT(*) AS transaction_lines,

    COUNT(DISTINCT invoice) AS total_orders,

    COUNT(DISTINCT customer_id) AS total_customers,

    COUNT(DISTINCT stock_code) AS unique_products,

    COUNT(DISTINCT country) AS unique_countries,

    SUM(quantity) AS total_units_sold,

    ROUND(SUM(total_amount), 2) AS gross_revenue,

    ROUND(
        SUM(total_amount)
        / NULLIF(COUNT(DISTINCT invoice), 0),
        2
    ) AS average_order_value,

    ROUND(
        SUM(total_amount) FILTER (
            WHERE customer_id IS NOT NULL
        ), 2
    ) AS identified_revenue,

    ROUND(
        SUM(total_amount) FILTER (
            WHERE customer_id IS NULL
        ), 2
    ) AS anonymous_revenue

FROM cleaned.transactions;


-- 2. Monthly sales view

CREATE OR REPLACE VIEW analytics.v_monthly_sales AS

WITH monthly AS (

    SELECT
        DATE_TRUNC('month', invoice_date)::date
            AS sales_month,

        SUM(total_amount) AS revenue,

        COUNT(DISTINCT invoice) AS total_orders,

        COUNT(DISTINCT customer_id) AS total_customers,

        SUM(quantity) AS units_sold

    FROM cleaned.transactions

    GROUP BY 1

),

growth AS (

    SELECT
        *,

        LAG(revenue) OVER (
            ORDER BY sales_month
        ) AS previous_revenue

    FROM monthly

)

SELECT
    sales_month,

    ROUND(revenue, 2) AS revenue,

    total_orders,

    total_customers,

    units_sold,

    ROUND(
        revenue / NULLIF(total_orders, 0),
        2
    ) AS average_order_value,

    ROUND(
        100.0 * (revenue - previous_revenue)
        / NULLIF(previous_revenue, 0),
        2
    ) AS revenue_growth_pct

FROM growth;


-- 3. Product performance view

CREATE OR REPLACE VIEW analytics.v_product_performance AS

SELECT
    stock_code,

    SUM(quantity) AS units_sold,

    COUNT(DISTINCT invoice) AS total_orders,

    COUNT(DISTINCT customer_id) AS total_customers,

    ROUND(SUM(total_amount), 2) AS revenue,

    ROUND(
        100.0 * SUM(total_amount)
        / NULLIF(SUM(SUM(total_amount)) OVER (), 0),
        2
    ) AS revenue_percentage

FROM cleaned.transactions

GROUP BY stock_code;


-- 4. Country performance view

CREATE OR REPLACE VIEW analytics.v_country_performance AS

SELECT
    country,

    COUNT(*) AS transaction_lines,

    COUNT(DISTINCT invoice) AS total_orders,

    COUNT(DISTINCT customer_id) AS total_customers,

    SUM(quantity) AS units_sold,

    ROUND(SUM(total_amount), 2) AS revenue,

    ROUND(
        SUM(total_amount)
        / NULLIF(COUNT(DISTINCT invoice), 0),
        2
    ) AS average_order_value,

    ROUND(
        100.0 * SUM(total_amount)
        / NULLIF(SUM(SUM(total_amount)) OVER (), 0),
        2
    ) AS revenue_percentage

FROM cleaned.transactions

GROUP BY country;


-- 5. Customer order history

CREATE OR REPLACE VIEW analytics.v_customer_order_history AS

SELECT
    customer_id,

    invoice,

    MIN(invoice_date) AS order_date,

    SUM(quantity) AS total_units,

    COUNT(*) AS transaction_lines,

    COUNT(DISTINCT stock_code) AS unique_products,

    SUM(total_amount) AS order_value

FROM cleaned.customer_transactions

GROUP BY customer_id, invoice;


-- 6. Customer loyalty view

CREATE OR REPLACE VIEW analytics.v_customer_loyalty AS

WITH customer_orders AS (

    SELECT
        customer_id,

        COUNT(*) AS total_orders

    FROM analytics.v_customer_order_history

    GROUP BY customer_id

)

SELECT
    COUNT(*) AS total_customers,

    COUNT(*) FILTER (
        WHERE total_orders > 1
    ) AS repeat_customers,

    COUNT(*) FILTER (
        WHERE total_orders = 1
    ) AS one_time_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE total_orders > 1
        )
        / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_purchase_rate

FROM customer_orders;