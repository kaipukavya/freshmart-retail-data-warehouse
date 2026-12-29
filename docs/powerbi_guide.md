# Power BI guide

## Connect

In Power BI Desktop, connect to MySQL and select the existing
`retail_data_warehouse` database. Import `fm_mart_sales`,
`fm_mart_payments`, and `fm_mart_inventory`. The views are already denormalized
for their own grains; do not join payment facts directly to sales lines because
that can multiply payment measures.

The database views must first be created by running the scripts in
`sql/04_data_marts/`. This repository does not create or modify a `.pbix` file.

## Suggested report pages

1. **Sales overview:** net/gross sales, discounts, units, orders, sales by month,
   category, store, channel, and order status.
2. **Payments:** paid amount by payment method/status and order date.
3. **Inventory:** available quantity versus reorder level by snapshot date, product, and
store; highlight `reorder_required`.

## Suggested DAX measures

```DAX
Line Net Amount = SUM(fm_mart_sales[net_amount])

Gross Sales = SUM(fm_mart_sales[gross_amount])

Discounts = SUM(fm_mart_sales[discount_amount])

Units Sold = SUM(fm_mart_sales[quantity])

Orders = DISTINCTCOUNT(fm_mart_sales[source_order_id])

Average Order Net Amount = DIVIDE([Line Net Amount], [Orders])

Payment Amount = SUM(fm_mart_payments[paid_amount])

Inventory Units = SUM(fm_mart_inventory[available_quantity])

Below Reorder Rows =
CALCULATE(
    COUNTROWS(fm_mart_inventory),
    fm_mart_inventory[reorder_required] = TRUE()
)
```

Inventory is a snapshot fact: filter to one snapshot date for point-in-time
inventory totals. Do not sum inventory quantities across dates as if they were
sales. Sales measures above include all order statuses; apply the business's
approved status filter once the desired sales-status definition is confirmed.
