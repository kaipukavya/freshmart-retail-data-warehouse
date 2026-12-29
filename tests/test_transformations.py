import unittest

import pandas as pd

from python.transformations.clean_orders import clean_orders


class TransformationTests(unittest.TestCase):
    def test_trims_text_and_parses_timestamp_without_mutating_input(self) -> None:
        source = pd.DataFrame(
            {
                "order_id": [1],
                "customer_id": [2],
                "order_timestamp": ["2025-03-01 09:30:00"],
                "store_id": [3],
                "channel": [" online "],
                "order_status": [" completed "],
            }
        )
        original_channel = source.loc[0, "channel"]

        cleaned = clean_orders(source)

        self.assertEqual(cleaned.loc[0, "channel"], "online")
        self.assertEqual(cleaned.loc[0, "order_status"], "completed")
        self.assertIsInstance(cleaned.loc[0, "order_timestamp"], pd.Timestamp)
        self.assertEqual(source.loc[0, "channel"], original_channel)


if __name__ == "__main__":
    unittest.main()