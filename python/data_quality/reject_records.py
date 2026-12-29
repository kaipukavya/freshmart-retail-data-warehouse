"""Persist rejected rows without overwriting existing reject files."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Mapping
from uuid import uuid4

import pandas as pd

REJECTED_DIR = Path(__file__).resolve().parents[2] / "data" / "rejected"


def write_rejected_records(
    rejected: Mapping[str, pd.DataFrame],
    *,
    run_id: str | None = None,
) -> dict[str, Path]:
    """Write non-empty rejected datasets to unique CSV files; return their paths."""
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)
    batch_id = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
    output_paths: dict[str, Path] = {}

    for dataset_name, frame in rejected.items():
        if frame.empty:
            continue
        path = REJECTED_DIR / f"{dataset_name}_rejected_{batch_id}_{uuid4().hex[:8]}.csv"
        with path.open("x", encoding="utf-8-sig", newline="") as output_file:
            frame.to_csv(output_file, index=False)
        output_paths[dataset_name] = path
    return output_paths