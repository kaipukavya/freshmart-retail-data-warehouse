USE retail_staging;

-- Duplicate source identifiers
SELECT 'stg_customers' AS table_name, customer_id AS source_key, COUNT(*) AS occurrences
FROM stg_customers GROUP BY customer_id HAVING COUNT(*) > 1;
SELECT 'stg_products' AS table_name, product_id AS source_key, COUNT(*) AS occurrences
FROM stg_products GROUP BY product_id HAVING COUNT(*) > 1;
SELECT 'stg_orders' AS table_name, order_id AS source_key, COUNT(*) AS occurrences
FROM stg_orders GROUP BY order_id HAVING COUNT(*) > 1;
SELECT 'stg_order_items' AS table_name, order_item_id AS source_key, COUNT(*) AS occurrences
FROM stg_order_items GROUP BY order_item_id HAVING COUNT(*) > 1;
SELECT 'stg_payments' AS table_name, payment_id AS source_key, COUNT(*) AS occurrences
FROM stg_payments GROUP BY payment_id HAVING COUNT(*) > 1;
SELECT snapshot_date, store_id, product_id, COUNT(*) AS occurrences
FROM stg_inventory
GROUP BY snapshot_date, store_id, product_id
HAVING COUNT(*) > 1;

-- Invalid numeric ranges and missing required keys
SELECT COUNT(*) AS invalid_order_items
FROM stg_order_items
WHERE order_item_id IS NULL OR order_id IS NULL OR product_id IS NULL
   OR quantity IS NULL OR quantity <= 0
   OR unit_price IS NULL OR unit_price < 0
   OR discount_amount IS NULL OR discount_amount < 0
   OR discount_amount > quantity * unit_price;

SELECT COUNT(*) AS invalid_inventory_rows
FROM stg_inventory
WHERE snapshot_date IS NULL OR store_id IS NULL OR product_id IS NULL
   OR available_quantity IS NULL OR available_quantity < 0
   OR reorder_level IS NULL OR reorder_level < 0;

-- Broken source relationships
SELECT COUNT(*) AS orders_without_customers
FROM stg_orders AS o
LEFT JOIN stg_customers AS c ON c.customer_id = o.customer_id
WHERE c.customer_id IS NULL;
SELECT COUNT(*) AS orders_without_stores
FROM stg_orders AS o
LEFT JOIN stg_stores AS s ON s.store_id = o.store_id
WHERE s.store_id IS NULL;
SELECT COUNT(*) AS order_items_without_orders
FROM stg_order_items AS oi
LEFT JOIN stg_orders AS o ON o.order_id = oi.order_id
WHERE o.order_id IS NULL;
SELECT COUNT(*) AS order_items_without_products
FROM stg_order_items AS oi
LEFT JOIN stg_products AS p ON p.product_id = oi.product_id
WHERE p.product_id IS NULL;
SELECT COUNT(*) AS payments_without_orders
FROM stg_payments AS pay
LEFT JOIN stg_orders AS o ON o.order_id = pay.order_id
WHERE o.order_id IS NULL;
SELECT COUNT(*) AS inventory_without_products_or_stores
FROM stg_inventory AS i
LEFT JOIN stg_products AS p ON p.product_id = i.product_id
LEFT JOIN stg_stores AS s ON s.store_id = i.store_id
WHERE p.product_id IS NULL OR s.store_id IS NULL;