"""
Shared test fixtures for AuditTrack tests.

Provides mock trackers, sample detections, and sample cost matrices.
"""

import pytest
import numpy as np
from typing import List, Dict

from audittrack.core.schemas import (
    Detection, Track, CostMatrix, AssignmentResult,
    Match, UnmatchedTrack, UnmatchedDetection, LifecycleEvent,
    CostDecomposition, DecisionTrace, StageTrace, LogLevel,
)
from audittrack.core.base import AuditableTracker


class MockTracker(AuditableTracker):
    """A mock tracker for testing that exposes IoU + appearance."""

    def __init__(self, cost_components=None):
        self._components = cost_components or ["iou", "appearance"]
        self._detections: List[Detection] = []
        self._tracks: List[Track] = []
        self._cost_matrix = None
        self._assignments = None
        self._lifecycle_events: List[LifecycleEvent] = []

    def set_state(self, detections, tracks, cost_matrix, assignments, events=None):
        """Set mock state for testing."""
        self._detections = detections
        self._tracks = tracks
        self._cost_matrix = cost_matrix
        self._assignments = assignments
        self._lifecycle_events = events or []

    def get_detections(self, frame_id: int) -> List[Detection]:
        return self._detections

    def get_tracks(self) -> List[Track]:
        return self._tracks

    def get_cost_matrix(self) -> CostMatrix:
        return self._cost_matrix

    def get_assignments(self) -> AssignmentResult:
        return self._assignments

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        return self._lifecycle_events

    def get_cost_component_names(self) -> List[str]:
        return self._components

    def get_cost_weights(self) -> Dict[str, float]:
        if self._components == ["iou"]:
            return {"iou": 1.0}
        return {"iou": 0.5, "appearance": 0.35}

    def get_assignment_stages(self) -> int:
        return 1


@pytest.fixture
def sample_detections():
    """Create 3 sample detections."""
    return [
        Detection(detection_idx=0, bbox=(100, 100, 200, 200), confidence=0.9),
        Detection(detection_idx=1, bbox=(300, 300, 400, 400), confidence=0.8),
        Detection(detection_idx=2, bbox=(500, 100, 600, 200), confidence=0.7),
    ]


@pytest.fixture
def sample_tracks():
    """Create 2 sample tracks."""
    return [
        Track(track_id=1, state="confirmed", bbox=(105, 105, 205, 205),
              predicted_bbox=(105, 105, 205, 205), age=10, hits=10),
        Track(track_id=2, state="confirmed", bbox=(305, 305, 405, 405),
              predicted_bbox=(305, 305, 405, 405), age=5, hits=5),
    ]


@pytest.fixture
def sample_cost_matrix():
    """Create a 2x3 cost matrix with IoU and appearance components."""
    iou_costs = np.array([
        [0.1, 0.8, 0.9],
        [0.9, 0.15, 0.85],
    ])
    app_costs = np.array([
        [0.2, 0.7, 0.8],
        [0.8, 0.25, 0.75],
    ])
    combined = 0.588 * iou_costs + 0.412 * app_costs

    return CostMatrix(
        combined=combined,
        components={"iou": iou_costs, "appearance": app_costs},
        weights={"iou": 0.588, "appearance": 0.412},
        track_ids=[1, 2],
        detection_indices=[0, 1, 2],
        stage=1,
    )


@pytest.fixture
def sample_assignments():
    """Create sample assignment results matching the cost matrix."""
    return AssignmentResult(
        matches=[
            Match(track_id=1, detection_idx=0, cost=0.141),
            Match(track_id=2, detection_idx=1, cost=0.191),
        ],
        unmatched_tracks=[],
        unmatched_detections=[
            UnmatchedDetection(detection_idx=2, confidence=0.7, reason="no_track_in_gate"),
        ],
        stage=1,
    )


@pytest.fixture
def mock_tracker(sample_detections, sample_tracks, sample_cost_matrix, sample_assignments):
    """Create a fully configured mock tracker."""
    tracker = MockTracker(cost_components=["iou", "appearance"])
    tracker.set_state(sample_detections, sample_tracks, sample_cost_matrix, sample_assignments)
    return tracker


@pytest.fixture
def iou_only_tracker():
    """Create a mock tracker with IoU-only cost."""
    tracker = MockTracker(cost_components=["iou"])
    iou_costs = np.array([[0.1, 0.8], [0.9, 0.15]])
    tracker.set_state(
        detections=[
            Detection(detection_idx=0, bbox=(100, 100, 200, 200), confidence=0.9),
            Detection(detection_idx=1, bbox=(300, 300, 400, 400), confidence=0.8),
        ],
        tracks=[
            Track(track_id=1, bbox=(105, 105, 205, 205)),
            Track(track_id=2, bbox=(305, 305, 405, 405)),
        ],
        cost_matrix=CostMatrix(
            combined=iou_costs,
            components={"iou": iou_costs},
            weights={"iou": 1.0},
            track_ids=[1, 2],
            detection_indices=[0, 1],
            stage=1,
        ),
        assignments=AssignmentResult(
            matches=[
                Match(track_id=1, detection_idx=0, cost=0.1),
                Match(track_id=2, detection_idx=1, cost=0.15),
            ],
            stage=1,
        ),
    )
    return tracker
