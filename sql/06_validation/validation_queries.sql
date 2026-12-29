USE retail_data_warehouse;

-- FreshMart warehouse object presence and final row counts
SELECT 'fm_dim_customer' AS object_name, COUNT(*) AS row_count FROM fm_dim_customer
UNION ALL SELECT 'fm_dim_product', COUNT(*) FROM fm_dim_product
UNION ALL SELECT 'fm_dim_store', COUNT(*) FROM fm_dim_store
UNION ALL SELECT 'fm_dim_date', COUNT(*) FROM fm_dim_date
UNION ALL SELECT 'fm_fact_sales', COUNT(*) FROM fm_fact_sales
UNION ALL SELECT 'fm_fact_payment', COUNT(*) FROM fm_fact_payment
UNION ALL SELECT 'fm_fact_inventory_snapshot', COUNT(*) FROM fm_fact_inventory_snapshot;

-- Fact rows with missing dimension references (should return zero for every count)
SELECT
    SUM(c.customer_key IS NULL) AS missing_customer,
    SUM(p.product_key IS NULL) AS missing_product,
    SUM(s.store_key IS NULL) AS missing_store,
    SUM(d.date_key IS NULL) AS missing_order_date
FROM fm_fact_sales AS f
LEFT JOIN fm_dim_customer AS c ON c.customer_key = f.customer_key
LEFT JOIN fm_dim_product AS p ON p.product_key = f.product_key
LEFT JOIN fm_dim_store AS s ON s.store_key = f.store_key
LEFT JOIN fm_dim_date AS d ON d.date_key = f.date_key;

-- Business measures
SELECT
    COUNT(DISTINCT source_order_id) AS order_count,
    COUNT(*) AS order_line_count,
    SUM(quantity) AS units_sold,
    SUM(gross_amount) AS gross_sales,
    SUM(discount_amount) AS discounts,
    SUM(net_amount) AS net_sales
FROM fm_fact_sales;

-- Data mart views
SELECT COUNT(*) AS sales_mart_rows FROM fm_mart_sales;
SELECT COUNT(*) AS inventory_mart_rows FROM fm_mart_inventory;
SELECT COUNT(*) AS payment_mart_rows FROM fm_mart_payments;