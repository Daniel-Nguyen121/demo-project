"""Tests for data schema instantiation and basic properties."""

import numpy as np
import pytest

from audittrack.core.schemas import (
    Detection, Track, CostMatrix, AssignmentResult,
    Match, UnmatchedTrack, UnmatchedDetection,
    LifecycleEvent, CostDecomposition, DecisionTrace, StageTrace,
    FailureRecord, FailureCategory, LogLevel, FAILURE_CAUSES,
)


class TestDetection:
    def test_basic_creation(self):
        d = Detection(detection_idx=0, bbox=(10, 20, 30, 40), confidence=0.9)
        assert d.detection_idx == 0
        assert d.confidence == 0.9
        assert d.features is None

    def test_with_features(self):
        feat = np.random.randn(128)
        d = Detection(detection_idx=1, bbox=(0, 0, 10, 10), confidence=0.5,
                      features=feat, feature_dim=128)
        assert d.feature_dim == 128
        assert d.features.shape == (128,)


class TestTrack:
    def test_defaults(self):
        t = Track(track_id=7)
        assert t.state == "confirmed"
        assert t.age == 0
        assert t.hits == 0
        assert t.features is None

    def test_full(self):
        t = Track(track_id=3, state="lost", bbox=(1, 2, 3, 4),
                  predicted_bbox=(1.1, 2.1, 3.1, 4.1), age=50, hits=40,
                  time_since_update=10)
        assert t.time_since_update == 10


class TestCostMatrix:
    def test_shape_consistency(self):
        combined = np.zeros((3, 5))
        cm = CostMatrix(
            combined=combined,
            components={"iou": np.zeros((3, 5))},
            weights={"iou": 1.0},
            track_ids=[1, 2, 3],
            detection_indices=[0, 1, 2, 3, 4],
        )
        assert cm.combined.shape == (3, 5)
        assert len(cm.track_ids) == 3
        assert len(cm.detection_indices) == 5


class TestAssignmentResult:
    def test_empty(self):
        ar = AssignmentResult()
        assert len(ar.matches) == 0
        assert ar.solver == "hungarian"


class TestEnumerations:
    def test_log_levels(self):
        assert LogLevel.FULL.value == "full"
        assert LogLevel.OFF.value == "off"

    def test_failure_causes_count(self):
        assert len(FAILURE_CAUSES) == 11

    def test_failure_category_enum(self):
        assert FailureCategory.DETECTION_MISS.name == "DETECTION_MISS"
        assert FailureCategory.ASSOCIATION_FN.name == "ASSOCIATION_FN"


class TestCostDecomposition:
    def test_default(self):
        cd = CostDecomposition(track_id=1, detection_idx=0)
        assert cd.final_cost == 0.0
        assert cd.dominant_component == ""


class TestDecisionTrace:
    def test_default(self):
        dt = DecisionTrace(frame_id=42)
        assert dt.num_detections == 0
        assert len(dt.stages) == 0
        assert len(dt.births) == 0
