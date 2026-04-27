"""
Audit Logger — structured JSONL output at configurable verbosity.

File naming convention:
  {log_dir}/{tracker_name}/{dataset}/{sequence}/audit_{level}_{timestamp}.jsonl

Log levels:
  FULL    — complete cost matrices, all decompositions, all lifecycle events
  COMPACT — top-K decompositions per track, matched pairs, margins
  SUMMARY — per-frame counts only
  OFF     — nothing
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Any, List

import numpy as np

from .schemas import (
    LogLevel,
    DecisionTrace,
    StageTrace,
    CostDecomposition,
    UnmatchedTrack,
    UnmatchedDetection,
    LifecycleEvent,
)


class _NumpyEncoder(json.JSONEncoder):
    """JSON encoder that handles numpy types."""
    def default(self, obj: Any) -> Any:
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.bool_):
            return bool(obj)
        return super().default(obj)


class AuditLogger:
    """
    Writes structured JSONL audit logs with configurable verbosity.

    Usage::

        logger = AuditLogger(
            log_dir="./audit_logs",
            log_level=LogLevel.FULL,
            tracker_name="ByteTrack",
            dataset="MOT17",
            sequence="MOT17-02",
        )
        logger.open()
        logger.log_header(config={...})
        for frame_trace in traces:
            logger.log_frame(frame_trace)
        logger.log_footer(total_frames=600, total_matches=8420, processing_time=42.3)
        logger.close()
    """

    def __init__(
        self,
        log_dir: str,
        log_level: LogLevel,
        tracker_name: str,
        dataset: str = "",
        sequence: str = "",
        log_format: str = "jsonl",
        top_k: int = 3,
        margin_threshold: float = 0.1,
    ):
        self.log_dir = Path(log_dir)
        self.log_level = log_level
        self.tracker_name = tracker_name
        self.dataset = dataset
        self.sequence = sequence
        self.log_format = log_format
        self.top_k = top_k
        self.margin_threshold = margin_threshold

        self._file = None
        self._frame_count = 0

        # Build output path
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        parts = [tracker_name]
        if dataset:
            parts.append(dataset)
        if sequence:
            parts.append(sequence)
        subdir = self.log_dir.joinpath(*parts)
        subdir.mkdir(parents=True, exist_ok=True)
        self.output_path = subdir / f"audit_{log_level.value}_{ts}.jsonl"

    def open(self) -> None:
        """Open the log file for writing."""
        if self.log_level == LogLevel.OFF:
            return
        self._file = open(self.output_path, "w")

    def close(self) -> None:
        """Flush and close the output file."""
        if self._file is not None:
            self._file.close()
            self._file = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *args):
        self.close()

    # ----- header / footer -----

    def log_header(self, config: Optional[Dict] = None) -> None:
        """Write header record with tracker config, framework version, timestamp."""
        if self._file is None:
            return
        record = {
            "type": "header",
            "tracker_name": self.tracker_name,
            "dataset": self.dataset,
            "sequence": self.sequence,
            "log_level": self.log_level.value,
            "framework_version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "config": config or {},
        }
        self._write(record)

    def log_footer(self, total_frames: int, total_matches: int,
                   processing_time: float) -> None:
        """Write footer record with aggregate counts."""
        if self._file is None:
            return
        record = {
            "type": "footer",
            "total_frames": total_frames,
            "total_matches": total_matches,
            "processing_time_s": processing_time,
        }
        self._write(record)

    # ----- per-frame logging -----

    def log_frame(self, trace: DecisionTrace) -> None:
        """Write one JSONL line per frame. Apply log_level filtering."""
        if self.log_level == LogLevel.OFF or self._file is None:
            return

        record: Dict[str, Any] = {
            "type": "decision_trace",
            "frame_id": trace.frame_id,
            "timestamp": trace.timestamp,
            "tracker_name": trace.tracker_name,
        }

        # Scene summary (always included)
        record["scene"] = {
            "num_detections": trace.num_detections,
            "num_tracks": trace.num_tracks,
            "num_confirmed_tracks": trace.num_confirmed_tracks,
            "num_tentative_tracks": trace.num_tentative_tracks,
            "num_lost_tracks": trace.num_lost_tracks,
        }

        # Stages
        record["stages"] = []
        for st in trace.stages:
            stage_rec = self._serialize_stage(st)
            record["stages"].append(stage_rec)

        # Lifecycle events
        record["lifecycle_events"] = self._serialize_lifecycle(trace)

        # Timing
        record["timing"] = {
            "audit_overhead_ms": trace.audit_overhead_ms,
            "total_tracker_ms": trace.total_tracker_ms,
        }

        # Domain context block (duck-typed, no import from domain/)
        dc = getattr(trace, "domain_context", None)
        if dc is not None and self.log_level in (LogLevel.FULL, LogLevel.COMPACT):
            try:
                record["domain"] = self._serialize_domain_context(dc)
            except Exception:
                record["domain"] = {"error": "serialization_failed"}

        self._write(record)
        self._frame_count += 1

    # ----- serialization helpers -----

    def _serialize_stage(self, st: StageTrace) -> Dict[str, Any]:
        """Serialize a StageTrace according to log level."""
        stage_rec: Dict[str, Any] = {
            "stage": st.stage,
            "num_tracks": len(st.unmatched_tracks) + len(st.matches),
            "num_detections": len(st.unmatched_detections) + len(st.matches),
            "num_matches": len(st.matches),
            "num_unmatched_tracks": len(st.unmatched_tracks),
            "num_unmatched_detections": len(st.unmatched_detections),
        }

        if self.log_level == LogLevel.FULL:
            stage_rec["matches"] = [self._serialize_decomp(m) for m in st.matches]
            stage_rec["unmatched_tracks"] = [self._serialize_unmatched_track(u) for u in st.unmatched_tracks]
            stage_rec["unmatched_detections"] = [self._serialize_unmatched_det(u) for u in st.unmatched_detections]
            if st.cost_matrix_snapshot is not None:
                stage_rec["cost_matrix_snapshot"] = st.cost_matrix_snapshot.tolist()

        elif self.log_level == LogLevel.COMPACT:
            # Top-K most ambiguous matches (lowest margin)
            sorted_matches = sorted(st.matches, key=lambda m: m.margin)
            top_k = sorted_matches[: self.top_k]
            stage_rec["matches"] = [self._serialize_decomp(m) for m in top_k]
            stage_rec["unmatched_tracks"] = [self._serialize_unmatched_track(u) for u in st.unmatched_tracks]
            stage_rec["unmatched_detections"] = [self._serialize_unmatched_det(u) for u in st.unmatched_detections]

        # SUMMARY: counts only (already in stage_rec)

        return stage_rec

    def _serialize_decomp(self, d: CostDecomposition) -> Dict[str, Any]:
        """Serialize a CostDecomposition record."""
        return {
            "track_id": d.track_id,
            "detection_idx": d.detection_idx,
            "cost": d.final_cost,
            "dominant_component": d.dominant_component,
            "dominant_fraction": round(d.dominant_fraction, 4),
            "margin": round(d.margin, 4) if not np.isinf(d.margin) else None,
            "weighted_costs": {k: round(v, 6) for k, v in d.weighted_costs.items()},
            "component_costs": {k: round(v, 6) for k, v in d.component_costs.items()},
        }

    @staticmethod
    def _serialize_unmatched_track(u: UnmatchedTrack) -> Dict[str, Any]:
        return {
            "track_id": u.track_id,
            "reason": u.reason,
            "best_cost": u.best_candidate_cost,
            "threshold": u.threshold,
        }

    @staticmethod
    def _serialize_unmatched_det(u: UnmatchedDetection) -> Dict[str, Any]:
        return {
            "detection_idx": u.detection_idx,
            "confidence": u.confidence,
            "reason": u.reason,
            "action": u.action,
        }

    def _serialize_lifecycle(self, trace: DecisionTrace) -> Any:
        """Serialize lifecycle events according to log level."""
        if self.log_level in (LogLevel.FULL, LogLevel.COMPACT):
            events = []
            for ev in trace.births:
                events.append({"event": ev.event_type, "track_id": ev.track_id,
                               "reason": ev.reason, "metadata": ev.metadata})
            for ev in trace.deaths:
                events.append({"event": ev.event_type, "track_id": ev.track_id,
                               "reason": ev.reason, "metadata": ev.metadata})
            for ev in trace.confirmations:
                events.append({"event": ev.event_type, "track_id": ev.track_id,
                               "reason": ev.reason, "metadata": ev.metadata})
            return events
        else:
            # SUMMARY: counts only
            return {
                "births": len(trace.births),
                "deaths": len(trace.deaths),
                "confirmations": len(trace.confirmations),
            }

    @staticmethod
    def _serialize_domain_context(dc: Any) -> Dict[str, Any]:
        """
        Serialize a domain context object (FrameDomainContext or similar) to a dict.

        Uses duck typing — no import from domain/ subpackage.
        Handles nested objects (e.g., TrackLocalContext list, DomainMetadata)
        by recursively calling vars() on dataclass-like objects.
        Enums are serialized via their .value attribute.
        Lists of dataclass-like objects are serialized element-wise.
        """
        def _to_json_safe(v: Any) -> Any:
            if v is None:
                return None
            if isinstance(v, (int, float, str, bool)):
                return v
            if isinstance(v, np.ndarray):
                return v.tolist()
            if isinstance(v, (np.integer,)):
                return int(v)
            if isinstance(v, (np.floating,)):
                return float(v)
            # Enum: serialize as value
            if hasattr(v, "value") and hasattr(v, "__class__") and hasattr(v.__class__, "__mro__"):
                # Check if it's an Enum-like object
                if any(c.__name__ == "Enum" for c in v.__class__.__mro__):
                    return v.value
            # Dataclass-like: has __dataclass_fields__ or supports vars()
            if hasattr(v, "__dataclass_fields__") or hasattr(v, "__dict__"):
                try:
                    return {
                        k2: _to_json_safe(v2)
                        for k2, v2 in vars(v).items()
                        if not k2.startswith("_")
                    }
                except TypeError:
                    return str(v)
            # List or tuple: recurse
            if isinstance(v, (list, tuple)):
                return [_to_json_safe(item) for item in v]
            # Fallback: convert to string to avoid serialization failure
            return str(v)

        try:
            return {
                k: _to_json_safe(v)
                for k, v in vars(dc).items()
                if not k.startswith("_")
            }
        except TypeError:
            return {"error": "serialization_failed"}

    def _write(self, record: Dict) -> None:
        """Write a single JSON line."""
        if self._file is not None:
            self._file.write(json.dumps(record, cls=_NumpyEncoder) + "\n")
