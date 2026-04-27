"""End-to-end integration test for the AuditTrack pipeline."""

import json
import tempfile
import pytest

from audittrack import (
    AuditEngine, AuditLogger, CostDecompositionEngine, LogLevel,
)
from tests.conftest import MockTracker
from audittrack.core.schemas import (
    Detection, Track, CostMatrix, AssignmentResult, Match,
    UnmatchedDetection, LifecycleEvent,
)
import numpy as np


class TestIntegration:
    def test_full_pipeline(self, mock_tracker):
        """Run the complete audit pipeline with a mock tracker."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.FULL,
                tracker_name="MockTracker", dataset="TestDS", sequence="seq01",
            )
            engine = AuditEngine(mock_tracker, logger)

            engine.start(config={"test": True})

            # Audit 3 frames
            for frame_id in range(3):
                trace = engine.audit_frame(frame_id)
                assert trace.frame_id == frame_id
                assert trace.num_detections == 3
                assert trace.num_tracks == 2

            engine.finish()

            # Verify log file
            with open(logger.output_path, "r") as f:
                lines = f.readlines()
            assert len(lines) == 5  # header + 3 frames + footer

            header = json.loads(lines[0])
            assert header["type"] == "header"
            assert header["tracker_name"] == "MockTracker"

            frame0 = json.loads(lines[1])
            assert frame0["type"] == "decision_trace"
            assert frame0["scene"]["num_detections"] == 3

            footer = json.loads(lines[4])
            assert footer["type"] == "footer"
            assert footer["total_frames"] == 3

    def test_summary_statistics(self, mock_tracker):
        """Verify sequence-level summary computation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.FULL,
                tracker_name="MockTracker",
            )
            engine = AuditEngine(mock_tracker, logger)
            engine.start()
            for i in range(5):
                engine.audit_frame(i)
            engine.finish()

            summary = engine.get_summary()
            assert summary["total_frames"] == 5
            assert summary["total_matches"] == 10  # 2 matches per frame * 5 frames

    def test_iou_only_tracker(self, iou_only_tracker):
        """Test with an IoU-only tracker (like SORT)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir, log_level=LogLevel.FULL,
                tracker_name="SORT",
            )
            engine = AuditEngine(iou_only_tracker, logger)

            # Check effective weights
            assert abs(engine.effective_weights["iou"] - 1.0) < 1e-6

            engine.start()
            trace = engine.audit_frame(0)
            engine.finish()

            assert len(trace.stages) == 1
            for m in trace.stages[0].matches:
                assert m.dominant_component == "iou"
                assert abs(m.dominant_fraction - 1.0) < 1e-6
