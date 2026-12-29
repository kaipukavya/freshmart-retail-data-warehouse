USE retail_data_warehouse;

INSERT INTO fm_dim_customer (
    source_customer_id, customer_name, email, city, state, created_at, updated_at
)
SELECT customer_id, customer_name, email, city, state, created_at, updated_at
FROM retail_staging.stg_customers
WHERE customer_id IS NOT NULL AND customer_name IS NOT NULL
ON DUPLICATE KEY UPDATE
    customer_name = VALUES(customer_name),
    email = VALUES(email),
    city = VALUES(city),
    state = VALUES(state),
    created_at = VALUES(created_at),
    updated_at = VALUES(updated_at);

INSERT INTO fm_dim_product (
    source_product_id, product_name, category, brand, unit_price, active_flag
)
SELECT product_id, product_name, category, brand, unit_price, active_flag
FROM retail_staging.stg_products
WHERE product_id IS NOT NULL AND product_name IS NOT NULL
ON DUPLICATE KEY UPDATE
    product_name = VALUES(product_name),
    category = VALUES(category),
    brand = VALUES(brand),
    unit_price = VALUES(unit_price),
    active_flag = VALUES(active_flag);

INSERT INTO fm_dim_store (
    source_store_id, store_name, city, state, store_type
)
SELECT store_id, store_name, city, state, store_type
FROM retail_staging.stg_stores
WHERE store_id IS NOT NULL AND store_name IS NOT NULL
ON DUPLICATE KEY UPDATE
    store_name = VALUES(store_name),
    city = VALUES(city),
    state = VALUES(state),
    store_type = VALUES(store_type);

INSERT INTO fm_dim_date (
    date_key, full_date, day_number, month_number, month_name,
    quarter_number, year_number, weekday_number, weekday_name, is_weekend
)
SELECT
    CAST(DATE_FORMAT(d.full_date, '%Y%m%d') AS UNSIGNED),
    d.full_date,
    DAYOFMONTH(d.full_date),
    MONTH(d.full_date),
    DATE_FORMAT(d.full_date, '%M'),
    QUARTER(d.full_date),
    YEAR(d.full_date),
    WEEKDAY(d.full_date) + 1,
    DATE_FORMAT(d.full_date, '%W'),
    WEEKDAY(d.full_date) >= 5
FROM (
    SELECT DATE(order_timestamp) AS full_date
    FROM retail_staging.stg_orders
    WHERE order_timestamp IS NOT NULL
    UNION
    SELECT snapshot_date AS full_date
    FROM retail_staging.stg_inventory
    WHERE snapshot_date IS NOT NULL
) AS d
ON DUPLICATE KEY UPDATE
    day_number = VALUES(day_number),
    month_number = VALUES(month_number),
    month_name = VALUES(month_name),
    quarter_number = VALUES(quarter_number),
    year_number = VALUES(year_number),
    weekday_number = VALUES(weekday_number),
    weekday_name = VALUES(weekday_name),
    is_weekend = VALUES(is_weekend);