"""Extract the four CSV source datasets without changing their business values."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

SOURCE_DIR = Path(__file__).resolve().parents[2] / "data" / "source"
CSV_FILES = (
    ("customers", "customers.csv"),
    ("products", "products.csv"),
    ("stores", "stores.csv"),
    ("inventory", "inventory.csv"),
)


def extract_csv_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read and return customers, products, stores, and inventory in that order."""
    extracted: list[pd.DataFrame] = []
    for dataset_name, filename in CSV_FILES:
        path = SOURCE_DIR / filename
        if not path.is_file():
            raise FileNotFoundError(f"Required source file is missing: {path}")

        try:
            frame = pd.read_csv(path)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
            raise ValueError(f"Unable to parse source CSV {filename}: {exc}") from exc
        except OSError as exc:
            raise OSError(f"Unable to read source CSV {filename}.") from exc

        if frame.empty:
            raise ValueError(f"Source CSV {filename} contains no data records.")
        if frame.columns.duplicated().any():
            raise ValueError(f"Source CSV {filename} contains duplicate column names.")

        print(f"Extracted {dataset_name}: {len(frame)} records")
        extracted.append(frame)

    return extracted[0], extracted[1], extracted[2], extracted[3]