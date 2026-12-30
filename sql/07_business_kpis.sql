-- 1. Business KPIs

SELECT
    ROUND(SUM(total_amount), 2)
        AS gross_revenue,

    COUNT(DISTINCT invoice)
        AS total_orders,

    COUNT(DISTINCT customer_id)
        AS total_customers,

    SUM(quantity)
        AS total_units,

    COUNT(DISTINCT stock_code)
        AS unique_products,

    ROUND(
        SUM(total_amount)
        / NULLIF(COUNT(DISTINCT invoice), 0),
        2
    ) AS average_order_value

FROM cleaned.transactions;

-- 2. Monthly revenue

SELECT
    year_month,

    ROUND(SUM(total_amount), 2)
        AS revenue,

    COUNT(DISTINCT invoice)
        AS total_orders,

    COUNT(DISTINCT customer_id)
        AS total_customers

FROM cleaned.transactions

GROUP BY year_month

ORDER BY year_month;

-- 3. Monthly revenue growth

WITH monthly AS (

    SELECT
        year_month,

        SUM(total_amount) AS revenue

    FROM cleaned.transactions

    GROUP BY year_month

),

previous_month AS (

    SELECT
        year_month,

        revenue,

        LAG(revenue) OVER (
            ORDER BY year_month
        ) AS previous_revenue

    FROM monthly

)

SELECT
    year_month,

    ROUND(revenue, 2) AS revenue,

    ROUND(previous_revenue, 2)
        AS previous_revenue,

    ROUND(
        100.0 *
        (revenue - previous_revenue)
        / NULLIF(previous_revenue, 0),
        2
    ) AS growth_percentage

FROM previous_month

ORDER BY year_month;

-- 4. Top 10 products

SELECT
    stock_code,

    SUM(quantity) AS units_sold,

    ROUND(SUM(total_amount), 2)
        AS revenue

FROM cleaned.transactions

GROUP BY stock_code

ORDER BY revenue DESC

LIMIT 10;

-- 5. Country revenue contribution

SELECT
    country,

    ROUND(SUM(total_amount), 2)
        AS revenue,

    ROUND(
        100.0 * SUM(total_amount)
        / NULLIF(
            SUM(SUM(total_amount)) OVER (),
            0
        ),
        2
    ) AS revenue_percentage

FROM cleaned.transactions

GROUP BY country

ORDER BY revenue DESC;