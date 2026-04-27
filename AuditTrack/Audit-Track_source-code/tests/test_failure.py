"""Tests for failure attribution — 11-category classification."""

import pytest
import numpy as np

from audittrack.core.failure import FailureAttributor
from audittrack.core.schemas import Detection, FailureRecord


class TestFailureAttributor:
    @pytest.fixture
    def attributor(self):
        return FailureAttributor()

    def test_detection_miss(self, attributor):
        """No detection overlaps GT above threshold -> detection_miss."""
        error = {"frame_id": 10, "error_type": "IDSW", "track_id": 5, "gt_id": 3}
        gt = {"bbox": (100, 100, 200, 200), "visibility": 1.0}
        dets = [Detection(detection_idx=0, bbox=(500, 500, 600, 600), confidence=0.9)]

        result = attributor.classify_error(error, gt, dets)
        assert result.cause == "detection_miss"
        assert result.error_type == "IDSW"

    def test_occlusion_low_visibility(self, attributor):
        """GT visibility below threshold -> occlusion."""
        error = {"frame_id": 10, "error_type": "IDSW", "track_id": 5, "gt_id": 3}
        gt = {"bbox": (100, 100, 200, 200), "visibility": 0.1}
        dets = [Detection(detection_idx=0, bbox=(100, 100, 200, 200), confidence=0.9)]

        result = attributor.classify_error(error, gt, dets)
        assert result.cause == "occlusion"

    def test_detector_hallucination(self, attributor):
        """FP with no GT overlap -> detector_hallucination."""
        error = {"frame_id": 10, "error_type": "FP", "track_id": 5,
                 "gt_id": -1, "track_bbox": (100, 100, 200, 200)}
        gt = {"gt_bboxes": [(500, 500, 600, 600)]}
        dets = []

        result = attributor.classify_error(error, gt, dets)
        assert result.cause == "detector_hallucination"

    def test_detector_fn(self, attributor):
        """FN with no detection near GT -> detector_fn."""
        error = {"frame_id": 10, "error_type": "FN", "track_id": -1, "gt_id": 7}
        gt = {"bbox": (100, 100, 200, 200)}
        dets = [Detection(detection_idx=0, bbox=(500, 500, 600, 600), confidence=0.9)]

        result = attributor.classify_error(error, gt, dets)
        assert result.cause == "detector_fn"

    def test_association_fn(self, attributor):
        """FN with detection near GT -> association_fn."""
        error = {"frame_id": 10, "error_type": "FN", "track_id": -1, "gt_id": 7}
        gt = {"bbox": (100, 100, 200, 200)}
        dets = [Detection(detection_idx=0, bbox=(100, 100, 200, 200), confidence=0.9)]

        result = attributor.classify_error(error, gt, dets)
        assert result.cause == "association_fn"

    def test_failure_record_fields(self, attributor):
        """Verify all FailureRecord fields are populated."""
        error = {"frame_id": 42, "error_type": "IDSW", "track_id": 5, "gt_id": 3}
        gt = {"bbox": (100, 100, 200, 200), "visibility": 1.0}
        dets = []

        result = attributor.classify_error(
            error, gt, dets,
            tracker_name="SORT", dataset="MOT17", sequence="MOT17-02",
        )
        assert result.frame_id == 42
        assert result.tracker_name == "SORT"
        assert result.dataset == "MOT17"
        assert result.sequence == "MOT17-02"
        assert result.confidence > 0
