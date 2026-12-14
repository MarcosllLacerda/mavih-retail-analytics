CREATE TABLE gold.dim_location AS
SELECT DISTINCT customer_state AS state FROM silver.customers;
CREATE TABLE gold.dim_customer AS
SELECT customer_unique_id AS customer_key, min(customer_id) AS sample_order_customer_id
FROM silver.customers GROUP BY 1;
CREATE TABLE gold.dim_seller AS SELECT seller_id, seller_city, seller_state FROM silver.sellers;
CREATE TABLE gold.dim_category AS
SELECT DISTINCT coalesce(p.product_category_name, 'sem_categoria') AS category,
       t.product_category_name_english AS category_english
FROM silver.products p LEFT JOIN silver.category_translation t USING(product_category_name);
CREATE TABLE gold.dim_product AS
SELECT product_id, coalesce(product_category_name, 'sem_categoria') AS category FROM silver.products;
CREATE TABLE gold.dim_payment_type AS SELECT DISTINCT payment_type FROM silver.order_payments;
CREATE TABLE gold.dim_date AS
SELECT day::DATE AS date_key, year(day) AS year, month(day) AS month, week(day) AS week
FROM generate_series(
    (SELECT min(order_purchase_timestamp)::DATE FROM silver.orders),
    (SELECT max(order_purchase_timestamp)::DATE FROM silver.orders), INTERVAL 1 DAY
) t(day);

CREATE TABLE gold.fact_orders AS
SELECT o.order_id, c.customer_unique_id AS customer_key, c.customer_state AS state,
       CAST(o.order_purchase_timestamp AS DATE) AS purchase_date,
       o.order_status AS status, o.order_purchase_timestamp AS purchased_at,
       o.order_approved_at AS approved_at, o.order_delivered_carrier_date AS carrier_at,
       o.order_delivered_customer_date AS delivered_at, o.order_estimated_delivery_date AS estimated_at,
       o.order_status NOT IN ('canceled', 'unavailable') AS commercial
FROM silver.orders o JOIN silver.customers c USING(customer_id);

CREATE TABLE gold.fact_order_items AS
SELECT i.order_id, i.order_item_id AS item_id, i.product_id, i.seller_id, i.price, i.freight_value AS freight
FROM silver.order_items i
JOIN gold.fact_orders o USING(order_id)
JOIN gold.dim_product p USING(product_id)
JOIN gold.dim_seller s USING(seller_id);

CREATE TABLE gold.fact_payments AS
SELECT p.order_id, p.payment_sequential, p.payment_type, p.payment_installments, p.payment_value
FROM silver.order_payments p JOIN gold.fact_orders o USING(order_id);

CREATE TABLE gold.fact_reviews AS
SELECT r.review_id, r.order_id, r.review_score, r.review_creation_date, r.review_answer_timestamp
FROM silver.order_reviews r JOIN gold.fact_orders o USING(order_id);

CREATE VIEW gold.sales_items AS
SELECT i.*, p.category, o.customer_key, o.state, o.purchase_date, o.status, o.commercial
FROM gold.fact_order_items i JOIN gold.dim_product p USING(product_id)
JOIN gold.fact_orders o USING(order_id);

CREATE VIEW gold.order_service AS
WITH reviews AS (
    SELECT order_id, avg(review_score) AS score FROM gold.fact_reviews GROUP BY order_id
)
SELECT o.*, r.score,
       CASE WHEN carrier_at >= approved_at AND approved_at >= purchased_at
            THEN date_diff('second', approved_at, carrier_at) / 86400.0 END AS processing_days,
       CASE WHEN delivered_at >= purchased_at
            THEN date_diff('second', purchased_at, delivered_at) / 86400.0 END AS delivery_days,
       CASE WHEN delivered_at >= purchased_at AND estimated_at::DATE >= purchase_date
            THEN date_diff('day', estimated_at::DATE, delivered_at::DATE) END AS delay_days
FROM gold.fact_orders o LEFT JOIN reviews r USING(order_id);
