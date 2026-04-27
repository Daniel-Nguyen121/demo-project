"""
SORT Adapter — wraps abewley/sort for auditing.

Cost components: {iou}
Assignment stages: 1
Strategy: Post-step reading (reads KalmanBoxTracker internals)
"""

from typing import List, Dict, Optional
import numpy as np

from ..core.base import AuditableTracker
from ..core.schemas import (
    Detection,
    Track,
    CostMatrix,
    AssignmentResult,
    Match,
    UnmatchedTrack,
    UnmatchedDetection,
    LifecycleEvent,
)
from ..utils.iou import iou_batch


class SORTAdapter(AuditableTracker):
    """
    Adapter for SORT (Simple Online and Realtime Tracking).

    Reads internal state from SORT's KalmanBoxTracker instances
    after each frame is processed.

    Usage::

        from sort import Sort
        sort_tracker = Sort(max_age=1, min_hits=3, iou_threshold=0.3)
        adapter = SORTAdapter(sort_tracker)
    """

    def __init__(self, tracker, iou_threshold: float = 0.3):
        self.tracker = tracker
        self.iou_threshold = iou_threshold
        self._last_detections: List[Detection] = []
        self._last_tracks: List[Track] = []
        self._last_cost_matrix: Optional[CostMatrix] = None
        self._last_assignments: Optional[AssignmentResult] = None
        self._lifecycle_events: List[LifecycleEvent] = []

    def process_frame(self, frame_id: int, detections: np.ndarray) -> np.ndarray:
        """
        Run SORT's update and capture audit data.

        Parameters
        ----------
        frame_id : int
            Current frame number.
        detections : np.ndarray, shape (N, 5)
            Detections as [x1, y1, x2, y2, confidence].

        Returns
        -------
        np.ndarray
            Tracker output (same as sort.update()).
        """
        # Store detections
        self._last_detections = []
        for i, det in enumerate(detections):
            self._last_detections.append(Detection(
                detection_idx=i,
                bbox=tuple(det[:4]),
                confidence=float(det[4]) if len(det) > 4 else 1.0,
            ))

        # Read pre-update track state
        prev_track_ids = set()
        if hasattr(self.tracker, 'trackers'):
            prev_track_ids = {t.id for t in self.tracker.trackers}

        # Capture cost matrix before update
        self._capture_cost_matrix(detections)

        # Run SORT update
        result = self.tracker.update(detections)

        # Read post-update state
        self._read_tracks()
        self._detect_lifecycle_events(frame_id, prev_track_ids)

        return result

    def _capture_cost_matrix(self, detections: np.ndarray) -> None:
        """Compute and store the IoU cost matrix."""
        if not hasattr(self.tracker, 'trackers') or len(self.tracker.trackers) == 0 or len(detections) == 0:
            self._last_cost_matrix = None
            self._last_assignments = None
            return

        # Get predicted bboxes from trackers
        trks = []
        track_ids = []
        for t in self.tracker.trackers:
            pos = t.predict()[0] if hasattr(t, 'predict') else t.get_state()[0]
            trks.append(pos)
            track_ids.append(t.id if hasattr(t, 'id') else 0)

        if not trks:
            self._last_cost_matrix = None
            return

        trk_arr = np.array(trks)
        det_arr = detections[:, :4] if detections.ndim == 2 else detections

        iou_matrix = iou_batch(trk_arr, det_arr)
        cost_matrix = 1.0 - iou_matrix

        self._last_cost_matrix = CostMatrix(
            combined=cost_matrix,
            components={"iou": cost_matrix.copy()},
            weights={"iou": 1.0},
            track_ids=track_ids,
            detection_indices=list(range(len(detections))),
            stage=1,
        )

    def _read_tracks(self) -> None:
        """Read current track state from SORT."""
        self._last_tracks = []
        if not hasattr(self.tracker, 'trackers'):
            return
        for t in self.tracker.trackers:
            bbox = t.get_state()[0] if hasattr(t, 'get_state') else (0, 0, 0, 0)
            self._last_tracks.append(Track(
                track_id=t.id if hasattr(t, 'id') else 0,
                state="confirmed" if (hasattr(t, 'hits') and t.hits >= 3) else "tentative",
                bbox=tuple(bbox),
                predicted_bbox=tuple(bbox),
                age=t.age if hasattr(t, 'age') else 0,
                hits=t.hits if hasattr(t, 'hits') else 0,
                time_since_update=t.time_since_update if hasattr(t, 'time_since_update') else 0,
            ))

    def _detect_lifecycle_events(self, frame_id: int, prev_track_ids: set) -> None:
        """Detect births and deaths by comparing pre/post track sets."""
        self._lifecycle_events = []
        if not hasattr(self.tracker, 'trackers'):
            return
        current_ids = {t.id for t in self.tracker.trackers if hasattr(t, 'id')}
        for tid in current_ids - prev_track_ids:
            self._lifecycle_events.append(LifecycleEvent(
                event_type="birth", track_id=tid, frame_id=frame_id,
                reason="new_track_from_unmatched_detection",
            ))
        for tid in prev_track_ids - current_ids:
            self._lifecycle_events.append(LifecycleEvent(
                event_type="death", track_id=tid, frame_id=frame_id,
                reason="max_age_exceeded",
            ))

    # ----- AuditableTracker interface -----

    def get_detections(self, frame_id: int) -> List[Detection]:
        return self._last_detections

    def get_tracks(self) -> List[Track]:
        return self._last_tracks

    def get_cost_matrix(self) -> CostMatrix:
        if self._last_cost_matrix is None:
            return CostMatrix(
                combined=np.array([[]]),
                components={},
                weights={"iou": 1.0},
                track_ids=[],
                detection_indices=[],
                stage=1,
            )
        return self._last_cost_matrix

    def get_assignments(self) -> AssignmentResult:
        if self._last_assignments is not None:
            return self._last_assignments
        return AssignmentResult(stage=1)

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        return self._lifecycle_events

    def get_cost_component_names(self) -> List[str]:
        return ["iou"]

    def get_cost_weights(self) -> Dict[str, float]:
        return {"iou": 1.0}

    def get_assignment_stages(self) -> int:
        return 1
