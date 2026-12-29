"""Extract payment records from the source JSON file."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

PAYMENTS_PATH = Path(__file__).resolve().parents[2] / "data" / "source" / "payments.json"


def extract_payments() -> pd.DataFrame:
    """Parse payments.json into a flat DataFrame and report its record count."""
    if not PAYMENTS_PATH.is_file():
        raise FileNotFoundError(f"Required source file is missing: {PAYMENTS_PATH}")

    try:
        payload = json.loads(PAYMENTS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in {PAYMENTS_PATH.name} at line {exc.lineno}, "
            f"column {exc.colno}."
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise OSError(f"Unable to read source JSON {PAYMENTS_PATH.name}.") from exc

    if not isinstance(payload, (list, dict)):
        raise ValueError("payments.json must contain a JSON array or object.")

    frame = pd.json_normalize(payload)
    if frame.columns.duplicated().any():
        raise ValueError("payments.json contains duplicate field names.")
    if frame.empty:
        raise ValueError("payments.json contains no payment records.")

    print(f"Extracted payments: {len(frame)} records")
    return frame