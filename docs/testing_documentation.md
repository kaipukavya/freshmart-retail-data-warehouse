# Testing and verification

## Automated tests

From the project root:

```powershell
python -m unittest discover -s tests -v
```

The focused unit tests cover unexpected columns, invalid date rejection, missing
required values, duplicate keys, numeric constraints, and non-destructive text
standardization. The complete pipeline additionally performs live database
schema and row-count checks when deliberately run by the project owner.

## Source and staging expected counts

| Dataset/table | Expected rows |
| --- | ---: |
| Customers / `stg_customers` | 500 |
| Products / `stg_products` | 50 |
| Stores / `stg_stores` | 5 |
| Orders / `stg_orders` | 500 |
| Order items / `stg_order_items` | 1,226 |
| Payments / `stg_payments` | 500 |
| Inventory / `stg_inventory` | 500 |
| **Total** | **3,281** |

## Manual MySQL Workbench checks

```sql
USE retail_staging;
SELECT 'stg_customers' AS table_name, COUNT(*) AS row_count FROM stg_customers
UNION ALL SELECT 'stg_products', COUNT(*) FROM stg_products
UNION ALL SELECT 'stg_stores', COUNT(*) FROM stg_stores
UNION ALL SELECT 'stg_orders', COUNT(*) FROM stg_orders
UNION ALL SELECT 'stg_order_items', COUNT(*) FROM stg_order_items
UNION ALL SELECT 'stg_payments', COUNT(*) FROM stg_payments
UNION ALL SELECT 'stg_inventory', COUNT(*) FROM stg_inventory;
```

Then run `sql/05_etl/data_quality_checks.sql` and
`sql/06_validation/validation_queries.sql`. Resolve unexpected rejects or
nonzero missing-reference counts before relying on report metrics.

The pipeline intentionally does not auto-run DDL or warehouse DML. Review and
execute the SQL scripts manually after confirming the target database and
FreshMart-prefixed objects are appropriate.

The project update was validated with Python parse/import checks, unit tests,
and read-only extraction/quality/transform checks against the actual source
datasets. Database DDL and warehouse loading were not executed.