"""Row-level validation and source-reference checks before warehouse loading."""

from __future__ import annotations

import math
from collections.abc import Mapping

import pandas as pd

EXPECTED_COLUMNS = {
    "customers": (
        "customer_id", "customer_name", "email", "city", "state", "created_at", "updated_at"
    ),
    "products": (
        "product_id", "product_name", "category", "brand", "unit_price", "active_flag"
    ),
    "stores": ("store_id", "store_name", "city", "state", "store_type"),
    "orders": (
        "order_id", "customer_id", "order_timestamp", "store_id", "channel", "order_status"
    ),
    "order_items": (
        "order_item_id", "order_id", "product_id", "quantity", "unit_price", "discount_amount"
    ),
    "payments": (
        "payment_id", "order_id", "payment_method", "payment_status", "paid_amount"
    ),
    "inventory": (
        "snapshot_date", "store_id", "product_id", "available_quantity", "reorder_level"
    ),
}

REQUIRED_FIELDS = {
    "customers": ("customer_id", "customer_name"),
    "products": ("product_id", "product_name", "unit_price", "active_flag"),
    "stores": ("store_id", "store_name"),
    "orders": ("order_id", "customer_id", "order_timestamp", "store_id", "channel", "order_status"),
    "order_items": (
        "order_item_id", "order_id", "product_id", "quantity", "unit_price", "discount_amount"
    ),
    "payments": ("payment_id", "order_id", "payment_method", "payment_status", "paid_amount"),
    "inventory": (
        "snapshot_date", "store_id", "product_id", "available_quantity", "reorder_level"
    ),
}

INTEGER_FIELDS = {
    "customers": ("customer_id",),
    "products": ("product_id", "active_flag"),
    "stores": ("store_id",),
    "orders": ("order_id", "customer_id", "store_id"),
    "order_items": ("order_item_id", "order_id", "product_id", "quantity"),
    "payments": ("payment_id", "order_id"),
    "inventory": ("store_id", "product_id", "available_quantity", "reorder_level"),
}

NUMERIC_FIELDS = {
    "products": ("unit_price",),
    "order_items": ("unit_price", "discount_amount"),
    "payments": ("paid_amount",),
}

DATE_FIELDS = {
    "customers": ("created_at", "updated_at"),
    "orders": ("order_timestamp",),
    "inventory": ("snapshot_date",),
}

NON_NEGATIVE_FIELDS = {
    "products": ("unit_price",),
    "order_items": ("quantity", "unit_price", "discount_amount"),
    "payments": ("paid_amount",),
    "inventory": ("available_quantity", "reorder_level"),
}

UNIQUE_KEYS = {
    "customers": "customer_id",
    "products": "product_id",
    "stores": "store_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
    "inventory": ("snapshot_date", "store_id", "product_id"),
}


def _append_reasons(
    reasons: list[list[str]], mask: pd.Series, message: str
) -> None:
    for position, invalid in enumerate(mask.fillna(False).to_numpy()):
        if invalid:
            reasons[position].append(message)


def validate_dataset(name: str, frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return valid and rejected rows; schema mismatches fail before row processing."""
    if name not in EXPECTED_COLUMNS:
        raise ValueError(f"Unknown source dataset: {name}")
    if not isinstance(frame, pd.DataFrame):
        raise TypeError(f"{name} must be provided as a pandas DataFrame.")
    if frame.empty:
        raise ValueError(f"{name} has no records to validate.")
    if frame.columns.duplicated().any():
        raise ValueError(f"{name} contains duplicate column names.")

    expected = list(EXPECTED_COLUMNS[name])
    missing = [column for column in expected if column not in frame.columns]
    extra = [column for column in frame.columns if column not in expected]
    if missing or extra:
        raise ValueError(f"{name} schema mismatch; missing={missing}, unexpected={extra}.")

    validated = frame.loc[:, expected].copy().reset_index(drop=True)
    reasons: list[list[str]] = [[] for _ in range(len(validated))]

    for column in REQUIRED_FIELDS[name]:
        missing_value = validated[column].isna()
        if pd.api.types.is_string_dtype(validated[column].dtype):
            missing_value |= validated[column].str.strip().eq("")
        _append_reasons(
            reasons,
            missing_value,
            f"missing required value: {column}",
        )

    for column in INTEGER_FIELDS.get(name, ()):
        values = pd.to_numeric(validated[column], errors="coerce")
        invalid = validated[column].notna() & values.isna()
        fractional = values.notna() & (values % 1 != 0)
        non_finite = values.map(
            lambda value: pd.notna(value) and not math.isfinite(float(value))
        )
        _append_reasons(
            reasons,
            invalid | fractional | non_finite,
            f"invalid integer: {column}",
        )
        validated[column] = values

    for column in NUMERIC_FIELDS.get(name, ()):
        values = pd.to_numeric(validated[column], errors="coerce")
        invalid = validated[column].notna() & values.isna()
        invalid |= values.map(
            lambda value: pd.notna(value) and not math.isfinite(float(value))
        )
        _append_reasons(reasons, invalid, f"invalid numeric value: {column}")
        validated[column] = values

    for column in DATE_FIELDS.get(name, ()):
        values = pd.to_datetime(validated[column], errors="coerce")
        invalid = validated[column].notna() & values.isna()
        _append_reasons(reasons, invalid, f"invalid date/time: {column}")
        validated[column] = values

    unique_key = UNIQUE_KEYS.get(name)
    if unique_key:
        key_columns = (unique_key,) if isinstance(unique_key, str) else unique_key
        _append_reasons(
            reasons,
            validated.duplicated(subset=list(key_columns), keep="first"),
            f"duplicate key: {', '.join(key_columns)}",
        )

    for column in NON_NEGATIVE_FIELDS.get(name, ()):
        invalid = validated[column].notna() & (validated[column] < 0)
        if name == "order_items" and column == "quantity":
            invalid |= validated[column].notna() & (validated[column] == 0)
        _append_reasons(
            reasons,
            invalid,
            f"value outside allowed range: {column}",
        )

    if name == "products":
        invalid_flag = validated["active_flag"].notna() & ~validated["active_flag"].isin((0, 1))
        _append_reasons(reasons, invalid_flag, "active_flag must be 0 or 1")
    elif name == "order_items":
        gross = validated["quantity"] * validated["unit_price"]
        invalid_discount = validated["discount_amount"].notna() & (validated["discount_amount"] > gross)
        _append_reasons(reasons, invalid_discount, "discount_amount exceeds line gross amount")

    is_rejected = pd.Series([bool(row_reasons) for row_reasons in reasons])
    valid = validated.loc[~is_rejected].copy().reset_index(drop=True)
    rejected = frame.loc[is_rejected.to_numpy()].copy().reset_index(drop=True)
    rejected["rejection_reason"] = [
        "; ".join(row_reasons) for row_reasons, is_bad in zip(reasons, is_rejected) if is_bad
    ]
    return valid, rejected


def _reject_orphan_rows(
    child: pd.DataFrame,
    child_column: str,
    parent: pd.DataFrame,
    parent_column: str,
    parent_name: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    parent_keys = set(parent[parent_column].dropna().tolist())
    orphaned = ~child[child_column].isin(parent_keys)
    rejected = child.loc[orphaned].copy()
    if rejected.empty:
        return child, rejected

    rejected["rejection_reason"] = (
        f"unknown {child_column} reference in {parent_name}.{parent_column}"
    )
    return child.loc[~orphaned].copy(), rejected


def validate_datasets(
    dataframes: Mapping[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Validate all seven datasets and enforce their source-key relationships."""
    if set(dataframes) != set(EXPECTED_COLUMNS):
        raise ValueError(
            f"Dataset set mismatch; expected={sorted(EXPECTED_COLUMNS)}, "
            f"received={sorted(dataframes)}."
        )

    valid: dict[str, pd.DataFrame] = {}
    rejected: dict[str, pd.DataFrame] = {}
    for name in EXPECTED_COLUMNS:
        valid[name], rejected[name] = validate_dataset(name, dataframes[name])

    relationships = (
        ("orders", "customer_id", "customers", "customer_id"),
        ("orders", "store_id", "stores", "store_id"),
        ("order_items", "order_id", "orders", "order_id"),
        ("order_items", "product_id", "products", "product_id"),
        ("payments", "order_id", "orders", "order_id"),
        ("inventory", "store_id", "stores", "store_id"),
        ("inventory", "product_id", "products", "product_id"),
    )
    for child_name, child_column, parent_name, parent_column in relationships:
        valid[child_name], orphaned = _reject_orphan_rows(
            valid[child_name],
            child_column,
            valid[parent_name],
            parent_column,
            parent_name,
        )
        if not orphaned.empty:
            existing = rejected[child_name]
            rejected[child_name] = pd.concat(
                [existing, orphaned], ignore_index=True
            )

    return valid, rejected