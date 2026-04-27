"""Tests for audit logger JSONL output."""

import json
import tempfile
import os
import pytest

from audittrack.core.logger import AuditLogger
from audittrack.core.schemas import (
    LogLevel, DecisionTrace, StageTrace, CostDecomposition,
    UnmatchedTrack, UnmatchedDetection, LifecycleEvent,
)


class TestAuditLogger:
    def _make_trace(self, frame_id=0):
        return DecisionTrace(
            frame_id=frame_id,
            tracker_name="TestTracker",
            num_detections=3,
            num_tracks=2,
            stages=[
                StageTrace(
                    stage=1,
                    num_candidates=6,
                    matches=[
                        CostDecomposition(
                            track_id=1, detection_idx=0, frame_id=frame_id, stage=1,
                            component_costs={"iou": 0.1, "appearance": 0.2},
                            component_weights={"iou": 0.588, "appearance": 0.412},
                            weighted_costs={"iou": 0.059, "appearance": 0.082},
                            final_cost=0.141,
                            dominant_component="appearance",
                            dominant_fraction=0.582,
                            margin=0.35,
                        ),
                    ],
                    unmatched_tracks=[UnmatchedTrack(track_id=2, reason="cost_above_threshold")],
                    unmatched_detections=[UnmatchedDetection(detection_idx=2, confidence=0.7)],
                ),
            ],
            births=[LifecycleEvent(event_type="birth", track_id=5, frame_id=frame_id)],
        )

    def test_full_logging(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.FULL,
                tracker_name="Test", dataset="D", sequence="S",
            )
            logger.open()
            logger.log_header({"param": 1})
            logger.log_frame(self._make_trace(0))
            logger.log_frame(self._make_trace(1))
            logger.log_footer(2, 2, 1.0)
            logger.close()

            # Read and verify
            with open(logger.output_path, "r") as f:
                lines = f.readlines()
            assert len(lines) == 4  # header + 2 frames + footer

            header = json.loads(lines[0])
            assert header["type"] == "header"

            frame0 = json.loads(lines[1])
            assert frame0["type"] == "decision_trace"
            assert frame0["frame_id"] == 0
            assert len(frame0["stages"][0]["matches"]) == 1

            footer = json.loads(lines[3])
            assert footer["type"] == "footer"

    def test_compact_logging(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.COMPACT,
                tracker_name="Test", top_k=1,
            )
            logger.open()
            logger.log_frame(self._make_trace(0))
            logger.close()

            with open(logger.output_path, "r") as f:
                lines = f.readlines()
            assert len(lines) == 1

    def test_summary_logging(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.SUMMARY,
                tracker_name="Test",
            )
            logger.open()
            logger.log_frame(self._make_trace(0))
            logger.close()

            with open(logger.output_path, "r") as f:
                record = json.loads(f.readline())
            # Summary should have counts but not full match data
            assert "stages" in record

    def test_off_logging(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.OFF,
                tracker_name="Test",
            )
            logger.open()
            logger.log_frame(self._make_trace(0))
            logger.close()
            # No file should be created
            assert logger._file is None

    def test_context_manager(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.FULL, tracker_name="Test",
            )
            with logger:
                logger.log_frame(self._make_trace(0))
            assert logger._file is None
