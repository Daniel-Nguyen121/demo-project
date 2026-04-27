"""
Readers for audit log files.

Supports:
  - JSONL audit logs
  - CSV failure attribution files
  - JSON cross-tracker comparison files
"""

import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Optional

from ..core.schemas import FailureRecord


def load_audit_log(path: str) -> List[Dict[str, Any]]:
    """
    Load a JSONL audit log file.

    Returns a list of records (dicts). The first record is typically a header,
    the last is a footer, and everything in between are decision traces.
    """
    records = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def load_failure_attribution(path: str) -> List[FailureRecord]:
    """
    Load a CSV failure attribution file.

    Expected columns: frame_id, error_type, track_id, gt_id, cause,
                      confidence, evidence, tracker_name, dataset, sequence
    """
    records = []
    with open(path, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(FailureRecord(
                frame_id=int(row["frame_id"]),
                error_type=row["error_type"],
                track_id=int(row["track_id"]),
                gt_id=int(row["gt_id"]),
                cause=row["cause"],
                confidence=float(row.get("confidence", 0)),
                evidence=row.get("evidence", ""),
                tracker_name=row.get("tracker_name", ""),
                dataset=row.get("dataset", ""),
                sequence=row.get("sequence", ""),
            ))
    return records


def load_cross_tracker(path: str) -> Dict[str, Any]:
    """Load a JSON cross-tracker comparison file."""
    with open(path, "r") as f:
        return json.load(f)
