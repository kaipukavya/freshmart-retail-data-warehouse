import unittest

import pandas as pd
from sqlalchemy import DateTime, String

from python.ingestion.load_staging import _validate_frame


class StagingFrameValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.columns = [
            {"name": "customer_name", "type": String(20), "nullable": True},
            {"name": "created_at", "type": DateTime(), "nullable": True},
        ]

    def test_rejects_unexpected_source_columns(self) -> None:
        frame = pd.DataFrame(
            {
                "customer_name": ["Sample"],
                "created_at": ["2025-01-01 10:00:00"],
                "unmapped_field": ["not loaded"],
            }
        )

        with self.assertRaisesRegex(ValueError, "unexpected columns"):
            _validate_frame("stg_customers", frame, self.columns)

    def test_rejects_invalid_datetime_before_loading(self) -> None:
        frame = pd.DataFrame(
            {"customer_name": ["Sample"], "created_at": ["not-a-date"]}
        )

        with self.assertRaisesRegex(ValueError, "invalid datetime"):
            _validate_frame("stg_customers", frame, self.columns)


if __name__ == "__main__":
    unittest.main()