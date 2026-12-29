"""Load store-product-date inventory snapshot facts."""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_warehouse_engine, verify_connection
from python.warehouse.common import (
    date_key,
    ensure_warehouse_tables,
    upsert_rows,
)
from python.warehouse.load_dimensions import DIMENSION_COLUMNS, read_dimension_keys

FACT_COLUMNS = {
    "fm_fact_inventory_snapshot": {
        "inventory_key",
        "snapshot_date_key",
        "product_key",
        "store_key",
        "available_quantity",
        "reorder_level",
    }
}


def load_fact_inventory(frames: Mapping[str, pd.DataFrame]) -> int:
    """Upsert each unique snapshot-date, product, and store observation."""
    dimension_keys = read_dimension_keys()
    rows: list[dict[str, object]] = []
    missing_references = 0
    for item in frames["inventory"].itertuples(index=False):
        product_key = dimension_keys["products"].get(int(item.product_id))
        store_key = dimension_keys["stores"].get(int(item.store_id))
        snapshot_key = dimension_keys["dates"].get(date_key(item.snapshot_date))
        if None in (product_key, store_key, snapshot_key):
            missing_references += 1
            continue
        rows.append(
            {
                "snapshot_date_key": snapshot_key,
                "product_key": product_key,
                "store_key": store_key,
                "available_quantity": int(item.available_quantity),
                "reorder_level": int(item.reorder_level),
            }
        )
    if missing_references:
        raise ValueError(
            f"Cannot load inventory facts: {missing_references} rows have "
            "missing dimension references."
        )

    engine = get_warehouse_engine()
    try:
        verify_connection(engine, "retail_data_warehouse")
        with engine.begin() as connection:
            ensure_warehouse_tables(
                connection,
                {**DIMENSION_COLUMNS, **FACT_COLUMNS},
            )
            count = upsert_rows(
                connection,
                "fm_fact_inventory_snapshot",
                (
                    "snapshot_date_key",
                    "product_key",
                    "store_key",
                    "available_quantity",
                    "reorder_level",
                ),
                rows,
                ("snapshot_date_key", "product_key", "store_key"),
            )
        print(f"Upserted fm_fact_inventory_snapshot: {count} snapshot rows")
        return count
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Inventory fact load failed; warehouse transaction rolled back "
            f"({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()
