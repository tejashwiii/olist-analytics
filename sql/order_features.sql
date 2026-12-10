CREATE OR REPLACE TABLE order_features AS
WITH items AS (
    SELECT order_id,
           COUNT(*) AS n_items,
           COUNT(DISTINCT seller_id) AS n_sellers,
           SUM(price) AS total_price,
           SUM(freight_value) AS total_freight,
           ANY_VALUE(seller_id) AS main_seller_id,
           ANY_VALUE(product_id) AS main_product_id
    FROM order_items
    GROUP BY order_id
),
pay AS (
    SELECT order_id,
           COUNT(*) AS n_payments,
           SUM(payment_value) AS total_paid,
           MAX(payment_installments) AS installments
    FROM order_payments
    GROUP BY order_id
),
rev AS (
    SELECT order_id, review_score
    FROM order_reviews
    QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id
            ORDER BY review_answer_timestamp DESC) = 1
),
geo AS (
    SELECT CAST(geolocation_zip_code_prefix AS INT) AS zip,
           AVG(geolocation_lat) AS lat,
           AVG(geolocation_lng) AS lng
    FROM geolocation
    GROUP BY 1
)
SELECT o.order_id,
       o.order_purchase_timestamp,
       DATE_DIFF('day', o.order_estimated_delivery_date,
                        o.order_delivered_customer_date) AS delay_days,
       DATE_DIFF('day', o.order_purchase_timestamp,
                        o.order_delivered_customer_date) AS delivery_days,
       i.n_items, i.n_sellers, i.total_price, i.total_freight,
       i.total_freight / i.total_price AS freight_share,
       p.total_paid, p.installments,
       r.review_score,
       c.customer_state, s.seller_state, t.product_category_name_english AS category,
       2 * 6371 * ASIN(SQRT(
           POWER(SIN(RADIANS(gs.lat - gc.lat) / 2), 2) +
           COS(RADIANS(gc.lat)) * COS(RADIANS(gs.lat)) *
           POWER(SIN(RADIANS(gs.lng - gc.lng) / 2), 2)
       )) AS distance_km,
       CASE WHEN r.review_score <= 2 THEN 1 ELSE 0 END AS bad_review
FROM orders o
JOIN items i     ON i.order_id = o.order_id
JOIN pay p       ON p.order_id = o.order_id
JOIN rev r       ON r.order_id = o.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN sellers s   ON s.seller_id = i.main_seller_id
LEFT JOIN geo gc ON gc.zip = CAST(c.customer_zip_code_prefix AS INT)
LEFT JOIN geo gs ON gs.zip = CAST(s.seller_zip_code_prefix AS INT)
LEFT JOIN products pr ON pr.product_id = i.main_product_id
LEFT JOIN product_category_name_translation t
       ON t.product_category_name = pr.product_category_name
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL