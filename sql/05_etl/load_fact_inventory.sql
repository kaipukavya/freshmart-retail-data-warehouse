USE retail_data_warehouse;

INSERT INTO fm_fact_inventory_snapshot (
    snapshot_date_key, product_key, store_key, available_quantity, reorder_level
)
SELECT
    CAST(DATE_FORMAT(i.snapshot_date, '%Y%m%d') AS UNSIGNED),
    p.product_key,
    s.store_key,
    i.available_quantity,
    i.reorder_level
FROM retail_staging.stg_inventory AS i
JOIN fm_dim_product AS p ON p.source_product_id = i.product_id
JOIN fm_dim_store AS s ON s.source_store_id = i.store_id
JOIN fm_dim_date AS d ON d.full_date = i.snapshot_date
WHERE i.available_quantity IS NOT NULL
  AND i.available_quantity >= 0
  AND i.reorder_level IS NOT NULL
  AND i.reorder_level >= 0
ON DUPLICATE KEY UPDATE
    available_quantity = VALUES(available_quantity),
    reorder_level = VALUES(reorder_level);
