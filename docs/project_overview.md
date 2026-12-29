# Project overview

FreshMart is a retail data warehouse and analytics platform for customer,
product, store, sales, payment, and inventory data. The implementation uses
Python for extraction, validation, standardization, and warehouse upserts;
MySQL for OLTP, staging, dimensional storage, and data marts; and Power BI
Desktop for reporting.

## Scope and deliverables

- Extract customers, products, stores, and inventory CSV files.
- Extract payments from JSON and orders/order items from the existing OLTP schema.
- Load the seven datasets into existing staging tables.
- Validate schema, required values, numeric/date compatibility, duplicate keys,
  source relationships, nonnegative measures, and sales discount bounds.
- Write invalid records to uniquely named files under `data/rejected/`.
- Load customer, product, store, and date dimensions and sales, payment, and
  inventory snapshot facts in the existing warehouse.
- Publish sales, payment, and inventory mart views for Power BI.

The warehouse scripts and Python loaders use the `fm_` prefix to avoid
collisions with pre-existing, differently shaped warehouse tables. The current
work creates implementation and SQL scripts only; no DDL/load is executed
automatically by this repository update.

## Grain

- `fm_fact_sales`: one row per source order item.
- `fm_fact_payment`: one row per payment record. The source has no payment
  timestamp, so payment reporting uses its order date and does not invent a
  payment date.
- `fm_fact_inventory_snapshot`: one row per snapshot date, product, and store.

## Success criteria

The supplied student data is expected to contain 500 customers, 50 products,
5 stores, 500 orders, 1,226 order items, 500 payments, and 500 inventory
snapshots (3,281 total rows). Runtime output and actual database counts are the
source of truth if files differ from those expectations.