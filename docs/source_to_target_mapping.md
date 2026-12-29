# Source-to-target mapping

| Source | Staging table | Warehouse target | Grain / key |
| --- | --- | --- | --- |
| `customers.csv` | `stg_customers` | `fm_dim_customer` | One customer; `customer_id` → `source_customer_id` |
| `products.csv` | `stg_products` | `fm_dim_product` | One product; `product_id` → `source_product_id` |
| `stores.csv` | `stg_stores` | `fm_dim_store` | One store; `store_id` → `source_store_id` |
| `orders` from `retail_oltp` | `stg_orders` | `fm_fact_sales`, `fm_fact_payment` | One source order |
| `order_items` from `retail_oltp` | `stg_order_items` | `fm_fact_sales` | One order item; unique `order_item_id` |
| `payments.json` | `stg_payments` | `fm_fact_payment` | One payment; unique `payment_id` |
| `inventory.csv` | `stg_inventory` | `fm_fact_inventory_snapshot` | One date/product/store snapshot |
| Order timestamps and inventory snapshot dates | Existing source columns | `fm_dim_date` | One calendar date; `YYYYMMDD` integer key |

## Measure definitions

- `gross_amount = quantity * unit_price`
- `net_amount = gross_amount - discount_amount`
- Payment facts preserve payment grain and are not joined into the sales-line
  mart; this prevents repeating a payment total on every order line.
- Inventory facts preserve each observed snapshot. Quantities across multiple
  snapshot dates are not additive without an explicit selected-date rule.

The Python and SQL paths use the same `fm_*` object names and natural-key
relationships. SQL staging and warehouse DDL are create-if-absent scripts; they
do not alter the existing unprefixed warehouse tables.