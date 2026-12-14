-- Aggregate each child before joining to the order grain.
WITH items AS (
    SELECT order_id, count(*) AS item_count, sum(price) AS products, sum(freight) AS freight
    FROM gold.fact_order_items GROUP BY 1
), payments AS (
    SELECT order_id, count(*) AS payment_count, sum(payment_value) AS paid
    FROM gold.fact_payments GROUP BY 1
)
SELECT o.commercial, count(*) AS orders, count(DISTINCT o.customer_key) AS customers,
       coalesce(sum(i.item_count), 0) AS items, coalesce(sum(p.payment_count), 0) AS payments,
       coalesce(sum(i.products), 0) AS products, coalesce(sum(i.freight), 0) AS freight,
       coalesce(sum(p.paid), 0) AS paid,
       coalesce(sum(p.paid), 0) - coalesce(sum(i.products), 0) - coalesce(sum(i.freight), 0) AS difference,
       count(*) FILTER (WHERE i.order_id IS NULL) AS no_item,
       count(*) FILTER (WHERE p.order_id IS NULL) AS no_payment,
       count(*) FILTER (WHERE coalesce(p.paid, 0) <> coalesce(i.products, 0) + coalesce(i.freight, 0))
           AS orders_with_difference
FROM gold.fact_orders o LEFT JOIN items i USING(order_id) LEFT JOIN payments p USING(order_id)
GROUP BY 1 ORDER BY 1 DESC;
