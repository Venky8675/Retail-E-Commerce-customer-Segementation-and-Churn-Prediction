-- 1. Customer feature count

SELECT COUNT(*) AS customer_count
FROM analytics.mv_customer_features;

-- 2. Duplicate customer IDs

SELECT
    customer_id,
    COUNT(*) AS records
FROM analytics.mv_customer_features
GROUP BY customer_id
HAVING COUNT(*) > 1;

-- 3. Missing customer IDs

SELECT COUNT(*) AS missing_ids
FROM analytics.mv_customer_features
WHERE customer_id IS NULL;

-- 4. Invalid RFM values

SELECT COUNT(*) AS invalid_rfm_records
FROM analytics.mv_customer_features
WHERE recency < 1
   OR frequency < 1
   OR monetary <= 0
   OR recency IS NULL
   OR frequency IS NULL
   OR monetary IS NULL;

-- 5. Revenue reconciliation

SELECT
    ROUND(SUM(monetary), 2)
        AS customer_feature_revenue
FROM analytics.mv_customer_features;

-- 6. Repeat customer validation

SELECT
    SUM(is_repeat_customer) AS repeat_customers,

    COUNT(*) - SUM(is_repeat_customer)
        AS one_time_customers

FROM analytics.mv_customer_features;

-- 7. RFM statistical summary

SELECT
    MIN(recency) AS min_recency,

    MAX(recency) AS max_recency,

    ROUND(AVG(recency), 2) AS avg_recency,

    MIN(frequency) AS min_frequency,

    MAX(frequency) AS max_frequency,

    ROUND(AVG(frequency), 2) AS avg_frequency,

    MIN(monetary) AS min_monetary,

    MAX(monetary) AS max_monetary,

    ROUND(AVG(monetary), 2) AS avg_monetary

FROM analytics.mv_customer_features;

-- 8. Top 10 customers by spending

SELECT
    customer_id,
    recency,
    frequency,
    monetary

FROM analytics.mv_customer_features

ORDER BY monetary DESC

LIMIT 10;

-- 9. Customer order reconciliation

SELECT
    SUM(frequency) AS total_customer_orders
FROM analytics.mv_customer_features;

SELECT COUNT(*) AS total_customer_orders
FROM analytics.v_customer_order_history;