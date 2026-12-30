-- 1. Customer spending analysis

SELECT
    customer_id,

    COUNT(DISTINCT invoice)
        AS total_orders,

    ROUND(SUM(total_amount), 2)
        AS total_revenue,

    MIN(invoice_date)
        AS first_purchase,

    MAX(invoice_date)
        AS last_purchase

FROM cleaned.customer_transactions

GROUP BY customer_id

ORDER BY total_revenue DESC;

-- 2. Repeat purchase rate

WITH customer_orders AS (

    SELECT
        customer_id,

        COUNT(DISTINCT invoice)
            AS total_orders

    FROM cleaned.customer_transactions

    GROUP BY customer_id

)

SELECT

    COUNT(*) AS total_customers,

    COUNT(*) FILTER (
        WHERE total_orders = 1
    ) AS one_time_customers,

    COUNT(*) FILTER (
        WHERE total_orders > 1
    ) AS repeat_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE total_orders > 1
        )
        / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_purchase_rate

FROM customer_orders;

-- 3. Customer revenue ranking

WITH customer_revenue AS (

    SELECT
        customer_id,

        SUM(total_amount) AS revenue

    FROM cleaned.customer_transactions

    GROUP BY customer_id

)

SELECT
    customer_id,

    ROUND(revenue, 2) AS revenue,

    DENSE_RANK() OVER (
        ORDER BY revenue DESC
    ) AS revenue_rank

FROM customer_revenue;

-- 4. Customer revenue concentration

WITH customer_revenue AS (

    SELECT
        customer_id,

        SUM(total_amount) AS revenue

    FROM cleaned.customer_transactions

    GROUP BY customer_id

)

SELECT
    customer_id,

    ROUND(revenue, 2) AS revenue,

    ROUND(
        100.0 * SUM(revenue) OVER (

            ORDER BY revenue DESC, customer_id

            ROWS BETWEEN
                UNBOUNDED PRECEDING
                AND CURRENT ROW

        )

        / NULLIF(
            SUM(revenue) OVER (),
            0
        ),

        2

    ) AS cumulative_revenue_percentage

FROM customer_revenue

ORDER BY revenue DESC, customer_id;

-- 5. Identified vs anonymous revenue

SELECT

    CASE

        WHEN customer_id IS NULL
            THEN 'Anonymous'

        ELSE 'Identified'

    END AS customer_type,

    COUNT(*) AS transaction_lines,

    ROUND(SUM(total_amount), 2)
        AS revenue

FROM cleaned.transactions

GROUP BY 1;