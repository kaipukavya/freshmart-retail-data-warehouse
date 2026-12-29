"""Load payment-grain facts without multiplying sales lines."""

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
    "fm_fact_payment": {
        "payment_key",
        "source_payment_id",
        "source_order_id",
        "order_date_key",
        "customer_key",
        "store_key",
        "payment_method",
        "payment_status",
        "paid_amount",
    }
}


def load_fact_payments(frames: Mapping[str, pd.DataFrame]) -> int:
    """Upsert one row per source payment; payment date is not invented."""
    dimension_keys = read_dimension_keys()
    orders = {
        int(row.order_id): row for row in frames["orders"].itertuples(index=False)
    }
    rows: list[dict[str, object]] = []
    missing_references = 0
    for payment in frames["payments"].itertuples(index=False):
        order = orders.get(int(payment.order_id))
        if order is None:
            missing_references += 1
            continue
        customer_key = dimension_keys["customers"].get(int(order.customer_id))
        store_key = dimension_keys["stores"].get(int(order.store_id))
        order_date_key = dimension_keys["dates"].get(
            date_key(order.order_timestamp.date())
        )
        if None in (customer_key, store_key, order_date_key):
            missing_references += 1
            continue
        rows.append(
            {
                "source_payment_id": int(payment.payment_id),
                "source_order_id": int(order.order_id),
                "order_date_key": order_date_key,
                "customer_key": customer_key,
                "store_key": store_key,
                "payment_method": payment.payment_method,
                "payment_status": payment.payment_status,
                "paid_amount": decimal_value(payment.paid_amount),
            }
        )

    if missing_references:
        raise ValueError(
            f"Cannot load payment facts: {missing_references} payments have "
            "missing order or dimension references."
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
                "fm_fact_payment",
                (
                    "source_payment_id",
                    "source_order_id",
                    "order_date_key",
                    "customer_key",
                    "store_key",
                    "payment_method",
                    "payment_status",
                    "paid_amount",
                ),
                rows,
                ("source_payment_id",),
            )
        print(f"Upserted fm_fact_payment: {count} payment rows")
        return count
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Payment fact load failed; warehouse transaction rolled back ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()
