USE retail_data_warehouse;

INSERT INTO fm_fact_sales (
    source_order_item_id, source_order_id, date_key, customer_key, product_key,
    store_key, channel, order_status, quantity, unit_price, discount_amount,
    gross_amount, net_amount
)
SELECT
    oi.order_item_id,
    o.order_id,
    CAST(DATE_FORMAT(DATE(o.order_timestamp), '%Y%m%d') AS UNSIGNED),
    c.customer_key,
    p.product_key,
    s.store_key,
    o.channel,
    o.order_status,
    oi.quantity,
    oi.unit_price,
    oi.discount_amount,
    oi.quantity * oi.unit_price,
    oi.quantity * oi.unit_price - oi.discount_amount
FROM retail_staging.stg_order_items AS oi
JOIN retail_staging.stg_orders AS o ON o.order_id = oi.order_id
JOIN fm_dim_customer AS c ON c.source_customer_id = o.customer_id
JOIN fm_dim_product AS p ON p.source_product_id = oi.product_id
JOIN fm_dim_store AS s ON s.source_store_id = o.store_id
JOIN fm_dim_date AS d ON d.full_date = DATE(o.order_timestamp)
WHERE oi.order_item_id IS NOT NULL
  AND oi.quantity > 0
  AND oi.unit_price >= 0
  AND oi.discount_amount >= 0
  AND oi.discount_amount <= oi.quantity * oi.unit_price
ON DUPLICATE KEY UPDATE
    source_order_id = VALUES(source_order_id),
    date_key = VALUES(date_key),
    customer_key = VALUES(customer_key),
    product_key = VALUES(product_key),
    store_key = VALUES(store_key),
    channel = VALUES(channel),
    order_status = VALUES(order_status),
    quantity = VALUES(quantity),
    unit_price = VALUES(unit_price),
    discount_amount = VALUES(discount_amount),
    gross_amount = VALUES(gross_amount),
    net_amount = VALUES(net_amount);