USE retail_data_warehouse;

CREATE OR REPLACE VIEW fm_mart_inventory AS
SELECT
    d.full_date AS snapshot_date,
    d.year_number,
    d.month_number,
    d.month_name,
    p.source_product_id,
    p.product_name,
    p.category,
    p.brand,
    s.source_store_id,
    s.store_name,
    s.city AS store_city,
    s.state AS store_state,
    s.store_type,
    f.available_quantity,
    f.reorder_level,
    f.available_quantity <= f.reorder_level AS reorder_required
FROM fm_fact_inventory_snapshot AS f
JOIN fm_dim_date AS d ON d.date_key = f.snapshot_date_key
JOIN fm_dim_product AS p ON p.product_key = f.product_key
JOIN fm_dim_store AS s ON s.store_key = f.store_key;