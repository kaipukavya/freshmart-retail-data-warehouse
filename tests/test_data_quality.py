import unittest

import pandas as pd

from python.data_quality.validate_data import validate_dataset


class DatasetValidationTests(unittest.TestCase):
    def test_rejects_nonpositive_quantity_and_discount_over_gross(self) -> None:
        frame = pd.DataFrame(
            {
                "order_item_id": [1, 2, 3, 4],
                "order_id": [10, 10, 11, 12],
                "product_id": [4, 4, 5, 6],
                "quantity": [2, 0, 1, 1],
                "unit_price": [5.0, 5.0, 3.0, float("inf")],
                "discount_amount": [1.0, 0.0, 4.0, 0.0],
            }
        )

        valid, rejected = validate_dataset("order_items", frame)

        self.assertEqual(valid["order_item_id"].tolist(), [1])
        self.assertEqual(set(rejected["order_item_id"]), {2, 3, 4})
        self.assertIn("quantity", rejected.loc[rejected["order_item_id"] == 2, "rejection_reason"].iloc[0])
        self.assertIn("discount_amount", rejected.loc[rejected["order_item_id"] == 3, "rejection_reason"].iloc[0])
        self.assertEqual(frame["quantity"].tolist(), [2, 0, 1, 1])

    def test_rejects_blank_required_text_without_fabricating_a_value(self) -> None:
        frame = pd.DataFrame(
            {
                "customer_id": [7],
                "customer_name": ["  "],
                "email": [None],
                "city": [None],
                "state": [None],
                "created_at": [None],
                "updated_at": [None],
            }
        )

        valid, rejected = validate_dataset("customers", frame)

        self.assertTrue(valid.empty)
        self.assertEqual(rejected.loc[0, "customer_name"], "  ")
        self.assertIn("missing required value", rejected.loc[0, "rejection_reason"])

    def test_keeps_first_key_and_quarantines_duplicate_source_id(self) -> None:
        frame = pd.DataFrame(
            {
                "customer_id": [7, 7],
                "customer_name": ["First", "Duplicate"],
                "email": [None, None],
                "city": [None, None],
                "state": [None, None],
                "created_at": [None, None],
                "updated_at": [None, None],
            }
        )

        valid, rejected = validate_dataset("customers", frame)

        self.assertEqual(valid["customer_name"].tolist(), ["First"])
        self.assertEqual(rejected["customer_name"].tolist(), ["Duplicate"])
        self.assertIn("duplicate key: customer_id", rejected.loc[0, "rejection_reason"])

    def test_inventory_snapshot_grain_rejects_duplicate_composite_key(self) -> None:
        frame = pd.DataFrame(
            {
                "snapshot_date": ["2025-01-01", "2025-01-01"],
                "store_id": [2, 2],
                "product_id": [8, 8],
                "available_quantity": [5, 7],
                "reorder_level": [3, 3],
            }
        )

        valid, rejected = validate_dataset("inventory", frame)

        self.assertEqual(valid["available_quantity"].tolist(), [5])
        self.assertEqual(rejected["available_quantity"].tolist(), [7])
        self.assertIn("snapshot_date, store_id, product_id", rejected.loc[0, "rejection_reason"])


if __name__ == "__main__":
    unittest.main()