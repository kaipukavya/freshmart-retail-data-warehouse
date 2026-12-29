USE retail_data_warehouse;

INSERT INTO fm_fact_payment (
    source_payment_id, source_order_id, order_date_key, customer_key, store_key,
    payment_method, payment_status, paid_amount
)
SELECT
    p.payment_id,
    o.order_id,
    CAST(DATE_FORMAT(DATE(o.order_timestamp), '%Y%m%d') AS UNSIGNED),
    c.customer_key,
    s.store_key,
    p.payment_method,
    p.payment_status,
    p.paid_amount
FROM retail_staging.stg_payments AS p
JOIN retail_staging.stg_orders AS o ON o.order_id = p.order_id
JOIN fm_dim_customer AS c ON c.source_customer_id = o.customer_id
JOIN fm_dim_store AS s ON s.source_store_id = o.store_id
JOIN fm_dim_date AS d ON d.full_date = DATE(o.order_timestamp)
WHERE p.payment_id IS NOT NULL
  AND p.paid_amount IS NOT NULL
  AND p.paid_amount >= 0
ON DUPLICATE KEY UPDATE
    source_order_id = VALUES(source_order_id),
    order_date_key = VALUES(order_date_key),
    customer_key = VALUES(customer_key),
    store_key = VALUES(store_key),
    payment_method = VALUES(payment_method),
    payment_status = VALUES(payment_status),
    paid_amount = VALUES(paid_amount);
