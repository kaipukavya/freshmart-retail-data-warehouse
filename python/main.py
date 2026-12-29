"""Run FreshMart ingestion, data quality, warehouse loading, and mart checks."""

from __future__ import annotations

import argparse
import sys

from python.ingestion.extract_csv import extract_csv_data
from python.ingestion.extract_json import extract_payments
from python.ingestion.extract_mysql import extract_mysql_data
from python.ingestion.load_staging import (
    STAGING_TABLES,
    get_staging_counts,
    load_staging_data,
)
from python.data_quality.reject_records import write_rejected_records
from python.data_quality.validate_data import validate_datasets
from python.marts.build_inventory_mart import build_inventory_mart
from python.marts.build_payment_mart import build_payment_mart
from python.marts.build_sales_mart import build_sales_mart
from python.transformations.clean_customers import clean_customers
from python.transformations.clean_inventory import clean_inventory
from python.transformations.clean_order_items import clean_order_items
from python.transformations.clean_orders import clean_orders
from python.transformations.clean_payments import clean_payments
from python.transformations.clean_products import clean_products
from python.transformations.clean_stores import clean_stores
from python.warehouse.load_dimensions import load_dimensions
from python.warehouse.load_fact_inventory import load_fact_inventory
from python.warehouse.load_fact_payments import load_fact_payments
from python.warehouse.load_fact_sales import load_fact_sales
from python.utils.logger import get_logger


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the FreshMart ingestion-to-marts pipeline."
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append records without clearing the seven staging tables first.",
    )
    parser.add_argument(
        "--staging-only",
        action="store_true",
        help="Stop after extraction and staging ingestion; do not validate or load the warehouse.",
    )
    args = parser.parse_args(argv)
    logger = get_logger(__name__)

    try:
        logger.info("Starting FreshMart pipeline")
        customers, products, stores, inventory = extract_csv_data()
        payments = extract_payments()
        orders, order_items = extract_mysql_data()

        source_frames = {
            "customers": customers,
            "products": products,
            "stores": stores,
            "orders": orders,
            "order_items": order_items,
            "payments": payments,
            "inventory": inventory,
        }
        staging_frames = {
            "stg_customers": customers,
            "stg_products": products,
            "stg_stores": stores,
            "stg_orders": orders,
            "stg_order_items": order_items,
            "stg_payments": payments,
            "stg_inventory": inventory,
        }

        loaded_counts = load_staging_data(
            staging_frames,
            full_refresh=not args.append,
        )
        final_counts = get_staging_counts()
        total_loaded = sum(loaded_counts.values())

        print("\nStaging verification:")
        for table_name in STAGING_TABLES:
            print(f"{table_name}: {final_counts[table_name]} rows total")
        print(f"Staging ingestion completed; {total_loaded} records loaded.")

        if args.staging_only:
            return 0

        valid_frames, rejected_frames = validate_datasets(source_frames)
        rejected_paths = write_rejected_records(rejected_frames)
        for dataset_name, frame in valid_frames.items():
            rejected_count = len(rejected_frames[dataset_name])
            print(
                f"Data quality {dataset_name}: {len(frame)} accepted, "
                f"{rejected_count} rejected"
            )
        for dataset_name, path in rejected_paths.items():
            print(f"Rejected rows saved for {dataset_name}: {path}")

        required_datasets = ("customers", "products", "stores", "orders", "order_items")
        empty_required = [
            dataset_name
            for dataset_name in required_datasets
            if valid_frames[dataset_name].empty
        ]
        if empty_required:
            raise ValueError(
                "Warehouse loading stopped because required datasets have no "
                f"accepted rows: {empty_required}."
            )

        cleaned_frames = {
            "customers": clean_customers(valid_frames["customers"]),
            "products": clean_products(valid_frames["products"]),
            "stores": clean_stores(valid_frames["stores"]),
            "orders": clean_orders(valid_frames["orders"]),
            "order_items": clean_order_items(valid_frames["order_items"]),
            "payments": clean_payments(valid_frames["payments"]),
            "inventory": clean_inventory(valid_frames["inventory"]),
        }

        dimension_counts = load_dimensions(cleaned_frames)
        sales_count = load_fact_sales(cleaned_frames)
        payment_count = load_fact_payments(cleaned_frames)
        inventory_count = load_fact_inventory(cleaned_frames)
        print(
            "Warehouse load complete: "
            f"{sum(dimension_counts.values())} dimension source rows, "
            f"{sales_count} sales lines, {payment_count} payments, "
            f"{inventory_count} inventory snapshots."
        )

        sales_mart = build_sales_mart()
        payment_mart = build_payment_mart()
        inventory_mart = build_inventory_mart()
        print(
            "Mart verification: "
            f"{len(sales_mart)} sales rows, {len(payment_mart)} payment rows, "
            f"{len(inventory_mart)} inventory rows."
        )
        logger.info("FreshMart pipeline completed successfully")
        return 0
    except (FileNotFoundError, OSError, ValueError, TypeError, RuntimeError) as exc:
        logger.error("FreshMart pipeline failed: %s", exc)
        print(f"Pipeline failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())