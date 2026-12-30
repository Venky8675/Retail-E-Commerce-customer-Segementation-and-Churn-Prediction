CREATE SCHEMA IF NOT EXISTS analytics;


CREATE MATERIALIZED VIEW IF NOT EXISTS
analytics.mv_customer_features AS

WITH reference AS (

    SELECT
        MAX(invoice_date)::date + 1
            AS reference_date

    FROM cleaned.transactions

),

customer_summary AS (

    SELECT
        customer_id,

        MIN(invoice_date)::date
            AS first_purchase,

        MAX(invoice_date)::date
            AS last_purchase,

        COUNT(DISTINCT invoice)
            AS frequency,

        SUM(total_amount)
            AS monetary,

        SUM(quantity)
            AS total_units,

        COUNT(DISTINCT stock_code)
            AS unique_products,

        COUNT(DISTINCT
            DATE_TRUNC('month', invoice_date)
        ) AS active_months

    FROM cleaned.customer_transactions

    GROUP BY customer_id

),

order_gaps AS (

    SELECT
        customer_id,

        order_date::date
        - LAG(order_date::date) OVER (

            PARTITION BY customer_id

            ORDER BY order_date, invoice

        ) AS purchase_gap_days

    FROM analytics.v_customer_order_history

),

average_gaps AS (

    SELECT
        customer_id,

        AVG(purchase_gap_days)
            AS average_purchase_gap_days

    FROM order_gaps

    GROUP BY customer_id

)

SELECT
    c.customer_id,

    r.reference_date,

    c.first_purchase,

    c.last_purchase,

    r.reference_date - c.last_purchase
        AS recency,

    c.frequency,

    ROUND(c.monetary, 2)
        AS monetary,

    c.total_units,

    c.unique_products,

    ROUND(
        c.monetary / NULLIF(c.frequency, 0),
        2
    ) AS average_order_value,

    r.reference_date - c.first_purchase
        AS customer_tenure_days,

    c.last_purchase - c.first_purchase
        AS customer_lifespan_days,

    ROUND(g.average_purchase_gap_days, 2)
        AS average_purchase_gap_days,

    c.active_months,

    CASE
        WHEN c.frequency > 1 THEN 1
        ELSE 0
    END AS is_repeat_customer

FROM customer_summary c

CROSS JOIN reference r

LEFT JOIN average_gaps g
    ON c.customer_id = g.customer_id;


-- Create indexes

CREATE UNIQUE INDEX IF NOT EXISTS
idx_mv_customer_features_id

ON analytics.mv_customer_features(customer_id);


CREATE INDEX IF NOT EXISTS
idx_mv_customer_features_recency

ON analytics.mv_customer_features(recency);


CREATE INDEX IF NOT EXISTS
idx_mv_customer_features_monetary

ON analytics.mv_customer_features(monetary);


ANALYZE analytics.mv_customer_features;