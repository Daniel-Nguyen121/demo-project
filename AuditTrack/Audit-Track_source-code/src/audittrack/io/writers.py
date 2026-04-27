"""
Writers for audit output files.

Supports:
  - CSV for failure attribution
  - JSON for cross-tracker comparison
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Any

from ..core.schemas import FailureRecord


def write_failure_csv(records: List[FailureRecord], path: str) -> None:
    """
    Write failure attribution records to a CSV file.

    Columns: frame_id, error_type, track_id, gt_id, cause,
             confidence, evidence, tracker_name, dataset, sequence
    """
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "frame_id", "error_type", "track_id", "gt_id", "cause",
        "confidence", "evidence", "tracker_name", "dataset", "sequence",
    ]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow({
                "frame_id": rec.frame_id,
                "error_type": rec.error_type,
                "track_id": rec.track_id,
                "gt_id": rec.gt_id,
                "cause": rec.cause,
                "confidence": f"{rec.confidence:.4f}",
                "evidence": rec.evidence,
                "tracker_name": rec.tracker_name,
                "dataset": rec.dataset,
                "sequence": rec.sequence,
            })


def write_json(data: Dict[str, Any], path: str, indent: int = 2) -> None:
    """Write a dictionary to a JSON file."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=indent)
