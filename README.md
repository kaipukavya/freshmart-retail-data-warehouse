# FreshMart – Retail Data Warehouse & Analytics Platform

FreshMart is an end-to-end retail analytics project: it extracts the supplied
CSV/JSON datasets and MySQL OLTP tables, loads MySQL staging, validates and
standardizes records, builds a dimensional warehouse and reporting views, and
prepares those views for Power BI.

## Stack and data flow

- Python, pandas, SQLAlchemy, PyMySQL, python-dotenv
- MySQL Workbench / MySQL
- Power BI Desktop

`data/source` + `retail_oltp` → `retail_staging` → data-quality validation and
rejection files → FreshMart-prefixed warehouse dimensions/facts in
`retail_data_warehouse` → `fm_mart_*` views → Power BI.

The warehouse tables and views use the `fm_` prefix because the existing
`retail_data_warehouse` database already contains unrelated objects with
unprefixed dimension and fact names. The project scripts do not drop or replace
those objects. No database DDL or warehouse load was run as part of this setup,
and no Power BI `.pbix` file is included.

## Existing databases and safety

Use only the existing databases:

- `retail_oltp` — source `orders` and `order_items`; Python reads these tables.
- `retail_staging` — seven `stg_*` tables; the Python full refresh clears only
  these tables transactionally and appends the extracted rows.
- `retail_data_warehouse` — FreshMart objects are named `fm_*`; other existing
  objects are left alone.

Do **not** run `sql/01_source_database/mysql_source_tables.sql` against the
existing populated OLTP database: that legacy setup script contains `DROP TABLE`
statements. It is included for reference only. The supplied source CSV/JSON files
are read-only inputs to the Python pipeline.

## Setup and execution

1. Activate the project environment and install dependencies:

   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Keep the root `.env` private. On a new machine, copy `.env.example` to `.env`
   and fill in your own MySQL settings. Never commit a real password.
3. In MySQL Workbench, inspect the existing source and staging schemas. The
   scripts in `sql/02_staging/` and `sql/03_data_warehouse/` use
   `CREATE ... IF NOT EXISTS`; review them before execution. Run the warehouse
   database, dimension, and fact DDL scripts in that order. They create only
   `fm_*` tables and do not alter the existing unprefixed tables.
4. Run `sql/04_data_marts/create_mart_database.sql`, then
   `create_sales_mart.sql` and `create_inventory_mart.sql` to create the views
   inside the existing warehouse database.
5. From the project root, run the complete pipeline:

   ```powershell
   python -m python.main
   ```

   It extracts all seven datasets, performs a staging full refresh, validates
   cross-dataset references, saves rejected rows as uniquely named CSV files,
   standardizes accepted records, upserts dimensions and facts, and checks the
   mart views. Run `python -m python.main --staging-only` to stop after staging.
   `python -m python.main --append` appends to staging instead of refreshing it;
   avoid this for repeat runs unless duplicate staging rows are intentional.
6. To use SQL rather than the Python warehouse loaders, run
   `sql/05_etl/data_quality_checks.sql` first and review its results; then run
   `load_dimensions.sql`, `load_fact_sales.sql`, `load_fact_payments.sql`, and
   `load_fact_inventory.sql` in that order. Run
   `sql/06_validation/validation_queries.sql` to verify warehouse/mart counts.
7. Connect Power BI Desktop to the existing `retail_data_warehouse` database and
   import `fm_mart_sales`, `fm_mart_payments`, and `fm_mart_inventory`. Follow
   [`docs/powerbi_guide.md`](docs/powerbi_guide.md) for model and measure guidance.

## Project layout

| Path | Purpose |
| --- | --- |
| `data/source/` | Original input CSV and JSON files (do not modify). |
| `data/raw/` | Reserved for unchanged landing copies. |
| `data/processed/` | Reserved for curated exports. |
| `data/rejected/` | Timestamped rejected-row CSV outputs. |
| `sql/` | Source reference, staging/DW DDL, ETL, mart, and validation scripts. |
| `python/` | Ingestion, data quality, transformations, warehouse, and mart modules. |
| `logs/` | Runtime logs (Git-ignored). |
| `powerbi/screenshots/` | Optional report screenshots; create the report in Power BI Desktop. |
| `docs/` | Overview, architecture, mapping, dictionary, testing, and Power BI guidance. |
| `tests/` | Focused ingestion, quality, and transformation unit tests. |

Never commit `.env`, credentials, generated logs, or virtual environments.
