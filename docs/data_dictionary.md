# Data dictionary

## Dimensions

| Table | Key | Attributes |
| --- | --- | --- |
| `fm_dim_date` | `date_key` (`YYYYMMDD`) | `full_date`, day/month/quarter/year, weekday, weekend flag |
| `fm_dim_customer` | `customer_key`; unique `source_customer_id` | name, email, city, state, created/updated timestamps |
| `fm_dim_product` | `product_key`; unique `source_product_id` | name, category, brand, current unit price, active flag |
| `fm_dim_store` | `store_key`; unique `source_store_id` | name, city, state, store type |

## Facts

| Table | Grain / unique source key | Measures and dimensions |
| --- | --- | --- |
| `fm_fact_sales` | One source order item; `source_order_item_id` | order id/date, customer/product/store keys, channel/status, quantity, unit price, discount, gross and net amounts |
| `fm_fact_payment` | One source payment; `source_payment_id` | source order, order-date key, customer/store keys, method/status, paid amount |
| `fm_fact_inventory_snapshot` | One date/product/store | available quantity and reorder level |

## Marts

- `fm_mart_sales` exposes sales at order-item grain with date and dimension
  labels and calculated gross/net amounts.
- `fm_mart_payments` exposes payment-grain amounts with the associated order
  date. No payment date exists in the source.
- `fm_mart_inventory` exposes each inventory snapshot with a boolean
  `reorder_required` indicator (`available_quantity <= reorder_level`).

All source identifiers remain available in the facts/dimensions for lineage.
Surrogate keys are warehouse-generated. Nullable descriptive source fields
remain nullable; the pipeline does not fabricate replacement values.