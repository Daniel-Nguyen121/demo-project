"""
Converters — transform audit log data into analysis-friendly formats.
"""

from typing import List, Dict, Any, Optional
import json

import numpy as np


def audit_log_to_dataframe(path: str):
    """
    Convert a JSONL audit log to a pandas DataFrame (one row per match).

    Columns: frame_id, track_id, detection_idx, stage, final_cost,
             dominant_component, dominant_fraction, margin,
             + one column per cost component (e.g., iou, appearance).

    Returns
    -------
    pandas.DataFrame
    """
    import pandas as pd

    rows = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if record.get("type") != "decision_trace":
                continue

            frame_id = record["frame_id"]
            for stage_rec in record.get("stages", []):
                stage_num = stage_rec.get("stage", 1)
                for match in stage_rec.get("matches", []):
                    row = {
                        "frame_id": frame_id,
                        "track_id": match.get("track_id"),
                        "detection_idx": match.get("detection_idx"),
                        "stage": stage_num,
                        "final_cost": match.get("cost"),
                        "dominant_component": match.get("dominant_component"),
                        "dominant_fraction": match.get("dominant_fraction"),
                        "margin": match.get("margin"),
                    }
                    # Add per-component costs
                    for comp, val in match.get("component_costs", {}).items():
                        row[f"cost_{comp}"] = val
                    for comp, val in match.get("weighted_costs", {}).items():
                        row[f"wcost_{comp}"] = val
                    rows.append(row)

    return pd.DataFrame(rows)


def numpy_to_list(obj: Any) -> Any:
    """Recursively convert numpy arrays/scalars to Python types for JSON serialization."""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, dict):
        return {k: numpy_to_list(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [numpy_to_list(v) for v in obj]
    return obj
