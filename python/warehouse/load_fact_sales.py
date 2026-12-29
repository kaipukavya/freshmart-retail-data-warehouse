"""Load order-item-grain sales facts into the FreshMart warehouse."""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_warehouse_engine, verify_connection
from python.warehouse.common import (
    date_key,
    decimal_value,
    ensure_warehouse_tables,
    upsert_rows,
)
from python.warehouse.load_dimensions import DIMENSION_COLUMNS, read_dimension_keys

FACT_COLUMNS = {
    "fm_fact_sales": {
        "sales_key",
        "source_order_item_id",
        "source_order_id",
        "date_key",
        "customer_key",
        "product_key",
        "store_key",
        "channel",
        "order_status",
        "quantity",
        "unit_price",
        "discount_amount",
        "gross_amount",
        "net_amount",
    }
}


def _orders_by_id(orders: pd.DataFrame) -> dict[int, object]:
    return {int(row.order_id): row for row in orders.itertuples(index=False)}


def _fact_rows(
    frames: Mapping[str, pd.DataFrame],
    dimension_keys: Mapping[str, Mapping[int, int]],
) -> list[dict[str, object]]:
    orders = _orders_by_id(frames["orders"])
    rows: list[dict[str, object]] = []
    missing_references = 0

    for item in frames["order_items"].itertuples(index=False):
        order = orders.get(int(item.order_id))
        if order is None:
            missing_references += 1
            continue
        customer_key = dimension_keys["customers"].get(int(order.customer_id))
        product_key = dimension_keys["products"].get(int(item.product_id))
        store_key = dimension_keys["stores"].get(int(order.store_id))
        order_date = order.order_timestamp.date()
        date_dimension_key = dimension_keys["dates"].get(date_key(order_date))
        if None in (customer_key, product_key, store_key, date_dimension_key):
            missing_references += 1
            continue

        quantity = int(item.quantity)
        unit_price = decimal_value(item.unit_price)
        discount = decimal_value(item.discount_amount)
        gross = unit_price * quantity
        if discount > gross:
            raise ValueError(
                f"Order item {item.order_item_id} has a discount greater than its gross amount."
            )
        rows.append(
            {
                "source_order_item_id": int(item.order_item_id),
                "source_order_id": int(order.order_id),
                "date_key": date_dimension_key,
                "customer_key": customer_key,
                "product_key": product_key,
                "store_key": store_key,
                "channel": order.channel,
                "order_status": order.order_status,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_amount": discount,
                "gross_amount": gross,
                "net_amount": gross - discount,
            }
        )

    if missing_references:
        raise ValueError(
            f"Cannot load sales facts: {missing_references} order items have "
            "missing order or dimension references."
        )
    return rows


def load_fact_sales(frames: Mapping[str, pd.DataFrame]) -> int:
    """Idempotently upsert each source order item as one sales fact."""
    dimension_keys = read_dimension_keys()
    rows = _fact_rows(frames, dimension_keys)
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
                "fm_fact_sales",
                (
                    "source_order_item_id",
                    "source_order_id",
                    "date_key",
                    "customer_key",
                    "product_key",
                    "store_key",
                    "channel",
                    "order_status",
                    "quantity",
                    "unit_price",
                    "discount_amount",
                    "gross_amount",
                    "net_amount",
                ),
                rows,
                ("source_order_item_id",),
            )
        print(f"Upserted fm_fact_sales: {count} order-item rows")
        return count
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Sales fact load failed; warehouse transaction rolled back ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()