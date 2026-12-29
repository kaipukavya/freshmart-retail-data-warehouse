USE retail_data_warehouse;

CREATE OR REPLACE VIEW fm_mart_sales AS
SELECT
    f.source_order_item_id,
    f.source_order_id,
    d.full_date AS order_date,
    d.year_number,
    d.quarter_number,
    d.month_number,
    d.month_name,
    d.weekday_name,
    c.source_customer_id,
    c.customer_name,
    c.city AS customer_city,
    c.state AS customer_state,
    p.source_product_id,
    p.product_name,
    p.category,
    p.brand,
    s.source_store_id,
    s.store_name,
    s.city AS store_city,
    s.state AS store_state,
    s.store_type,
    f.channel,
    f.order_status,
    f.quantity,
    f.unit_price,
    f.discount_amount,
    f.gross_amount,
    f.net_amount
FROM fm_fact_sales AS f
JOIN fm_dim_date AS d ON d.date_key = f.date_key
JOIN fm_dim_customer AS c ON c.customer_key = f.customer_key
JOIN fm_dim_product AS p ON p.product_key = f.product_key
JOIN fm_dim_store AS s ON s.store_key = f.store_key;

CREATE OR REPLACE VIEW fm_mart_payments AS
SELECT
    f.source_payment_id,
    f.source_order_id,
    d.full_date AS order_date,
    d.year_number,
    d.month_number,
    c.source_customer_id,
    c.customer_name,
    s.source_store_id,
    s.store_name,
    f.payment_method,
    f.payment_status,
    f.paid_amount
FROM fm_fact_payment AS f
JOIN fm_dim_date AS d ON d.date_key = f.order_date_key
JOIN fm_dim_customer AS c ON c.customer_key = f.customer_key
JOIN fm_dim_store AS s ON s.store_key = f.store_key;