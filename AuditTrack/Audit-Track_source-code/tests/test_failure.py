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

    def test_domain_context_propagates_to_failure_record(self, attributor):
        """domain_context passed to classify_error must appear in the returned FailureRecord.

        Fix for MAJOR-8: FailureRecord.domain_context was never populated because
        classify_error did not accept domain_context as a parameter. After the fix,
        domain_context is propagated so DomainAwareExplainer.explain_failure_with_domain()
        can access domain features at the time of each failure event.
        """
        from audittrack.domain.schemas import FrameDomainContext

        error = {"frame_id": 5, "error_type": "IDSW", "track_id": 1, "gt_id": 2}
        gt = {"bbox": (100, 100, 200, 200), "visibility": 1.0}
        dets = []

        # Create a synthetic domain context snapshot
        dc = FrameDomainContext(frame_id=5, detection_count=10, crowding_score=0.25)

        result = attributor.classify_error(error, gt, dets, domain_context=dc)

        # domain_context must be propagated to the FailureRecord
        assert result.domain_context is dc
        assert result.domain_context.detection_count == 10
        assert result.domain_context.crowding_score == pytest.approx(0.25)

    def test_domain_context_defaults_to_none(self, attributor):
        """classify_error without domain_context produces FailureRecord with None domain_context."""
        error = {"frame_id": 1, "error_type": "FP", "track_id": 1,
                 "gt_id": -1, "track_bbox": (100, 100, 200, 200)}
        gt = {"gt_bboxes": [(500, 500, 600, 600)]}
        dets = []

        result = attributor.classify_error(error, gt, dets)
        assert result.domain_context is None
