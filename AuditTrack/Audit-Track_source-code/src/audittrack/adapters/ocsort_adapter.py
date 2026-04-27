"""
OC-SORT Adapter — wraps noahcao/OC_SORT for auditing.

Cost components: {iou} (with observation-centric momentum embedded in IoU)
Assignment stages: 1
Strategy: Post-step reading

OC-SORT's key innovation is observation-centric momentum (OCM):
  - Uses last OBSERVED bbox (not KF prediction) for lost track re-matching
  - speed_direction tracks observed velocity for virtual trajectory generation
  - The momentum modifies the BBOX before IoU, not the cost function itself
"""

from typing import List, Dict, Optional
import numpy as np

from ..core.base import AuditableTracker
from ..core.schemas import (
    Detection, Track, CostMatrix, AssignmentResult,
    Match, UnmatchedTrack, UnmatchedDetection, LifecycleEvent,
)
from ..utils.iou import iou_batch

# ---------------------------------------------------------------------------
# Try to import the real OC-SORT library
# ---------------------------------------------------------------------------

try:
    from trackers.ocsort_tracker.ocsort import OCSort as _RealOCSort
    _HAS_OCSORT = True
except ImportError:
    try:
        from ocsort.ocsort import OCSort as _RealOCSort
        _HAS_OCSORT = True
    except ImportError:
        _HAS_OCSORT = False


# ---------------------------------------------------------------------------
# Mock tracker for testing without the real library
# ---------------------------------------------------------------------------

class _MockOCKalmanTracker:
    """Minimal mock of OC-SORT's KalmanBoxTracker with observation history."""
    _count = 0

    def __init__(self, bbox):
        _MockOCKalmanTracker._count += 1
        self.id = _MockOCKalmanTracker._count
        self._bbox = np.array(bbox[:4], dtype=np.float64)
        self.age = 0
        self.hits = 1
        self.time_since_update = 0
        self.last_observation = self._bbox.copy()
        self.observations = {0: self._bbox.copy()}
        self.history_observations = [self._bbox.copy()]
        self.velocity = np.array([0.0, 0.0, 0.0, 0.0])

    def get_state(self):
        return [self._bbox.copy()]

    def predict(self):
        self.age += 1
        return [self._bbox.copy()]

    def update(self, bbox):
        self._bbox = np.array(bbox[:4], dtype=np.float64)
        self.last_observation = self._bbox.copy()
        self.hits += 1
        self.time_since_update = 0
        self.history_observations.append(self._bbox.copy())


class MockOCSort:
    """
    Mock OC-SORT tracker simulating observation-centric momentum.
    """

    def __init__(self, det_thresh=0.6, max_age=30, min_hits=3,
                 iou_threshold=0.3, delta_t=3, inertia=0.2):
        self.det_thresh = det_thresh
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.delta_t = delta_t
        self.inertia = inertia

        self.trackers: List[_MockOCKalmanTracker] = []
        self.frame_count = 0

        # Audit hook data
        self._last_iou_cost: Optional[np.ndarray] = None
        self._last_iou_cost_raw_kf: Optional[np.ndarray] = None  # without momentum
        self._last_matches: List = []
        self._last_unmatched_tracks: List = []
        self._last_unmatched_dets: List = []

    def update(self, detections: np.ndarray) -> np.ndarray:
        """Run OC-SORT update with observation-centric momentum."""
        self.frame_count += 1

        if len(detections) == 0:
            self._last_iou_cost = None
            self._last_matches = []
            self._last_unmatched_tracks = list(range(len(self.trackers)))
            self._last_unmatched_dets = []
            # Predict and age
            for t in self.trackers:
                t.predict()
                t.time_since_update += 1
            self.trackers = [t for t in self.trackers if t.time_since_update < self.max_age]
            return np.array([])

        # Filter by det_thresh
        scores = detections[:, 4] if detections.shape[1] > 4 else np.ones(len(detections))
        mask = scores >= self.det_thresh
        dets = detections[mask]

        prev_ids = {t.id for t in self.trackers}

        # Predict all trackers
        trk_bboxes_kf = []
        trk_bboxes_ocm = []
        for t in self.trackers:
            pred = t.predict()[0]
            trk_bboxes_kf.append(pred)
            # OCM: use last observation + velocity for momentum-adjusted bbox
            if t.time_since_update > 0 and t.last_observation is not None:
                adjusted = t.last_observation + t.velocity * t.time_since_update * self.inertia
                trk_bboxes_ocm.append(adjusted)
            else:
                trk_bboxes_ocm.append(pred)

        n_trk = len(self.trackers)
        n_det = len(dets)

        if n_trk > 0 and n_det > 0:
            trk_arr_kf = np.array(trk_bboxes_kf)
            trk_arr_ocm = np.array(trk_bboxes_ocm)
            det_arr = dets[:, :4]

            # IoU with momentum-adjusted bboxes
            iou_mat_ocm = iou_batch(trk_arr_ocm, det_arr)
            iou_cost_ocm = 1.0 - iou_mat_ocm
            self._last_iou_cost = iou_cost_ocm

            # Also store raw KF IoU for comparison
            iou_mat_kf = iou_batch(trk_arr_kf, det_arr)
            self._last_iou_cost_raw_kf = 1.0 - iou_mat_kf

            # Hungarian matching
            from scipy.optimize import linear_sum_assignment
            matches, u_trk, u_det = [], list(range(n_trk)), list(range(n_det))
            row_ind, col_ind = linear_sum_assignment(iou_cost_ocm)
            for r, c in zip(row_ind, col_ind):
                if iou_cost_ocm[r, c] <= (1.0 - self.iou_threshold):
                    matches.append((r, c))
                    u_trk.remove(r)
                    u_det.remove(c)

            self._last_matches = matches
            self._last_unmatched_tracks = u_trk
            self._last_unmatched_dets = u_det

            # Update matched
            for r, c in matches:
                self.trackers[r].update(dets[c])

            # Increment unmatched
            for i in u_trk:
                self.trackers[i].time_since_update += 1

            # Create new
            for i in u_det:
                new_t = _MockOCKalmanTracker(dets[i])
                self.trackers.append(new_t)
        else:
            self._last_iou_cost = None
            self._last_matches = []
            self._last_unmatched_tracks = list(range(n_trk))
            self._last_unmatched_dets = list(range(n_det))
            for i in range(n_det):
                new_t = _MockOCKalmanTracker(dets[i])
                self.trackers.append(new_t)

        # Remove dead tracks
        self.trackers = [t for t in self.trackers if t.time_since_update < self.max_age]

        # Build output
        outputs = []
        for t in self.trackers:
            if t.hits >= self.min_hits or self.frame_count <= self.min_hits:
                outputs.append([*t.get_state()[0], t.id])
        return np.array(outputs) if outputs else np.array([])


# ---------------------------------------------------------------------------
# OC-SORT Adapter
# ---------------------------------------------------------------------------

class OCSORTAdapter(AuditableTracker):
    """
    Adapter for OC-SORT (noahcao/OC_SORT).

    Reads internal state from OC-SORT's tracker after frame processing.
    Exposes the momentum-adjusted IoU as the primary cost component
    and optionally the raw KF-predicted IoU for comparison.

    Usage::

        from trackers.ocsort_tracker.ocsort import OCSort
        tracker = OCSort(det_thresh=0.6, max_age=30, min_hits=3,
                         iou_threshold=0.3, delta_t=3, inertia=0.2)
        adapter = OCSORTAdapter(tracker)
    """

    def __init__(self, tracker=None, det_thresh: float = 0.6,
                 iou_threshold: float = 0.3, max_age: int = 30,
                 min_hits: int = 3, delta_t: int = 3, inertia: float = 0.2):
        if tracker is None:
            tracker = MockOCSort(
                det_thresh=det_thresh, max_age=max_age, min_hits=min_hits,
                iou_threshold=iou_threshold, delta_t=delta_t, inertia=inertia,
            )
        self.tracker = tracker
        self.iou_threshold = iou_threshold

        self._last_detections: List[Detection] = []
        self._last_tracks: List[Track] = []
        self._last_cost_matrix: Optional[CostMatrix] = None
        self._last_assignments: Optional[AssignmentResult] = None
        self._lifecycle_events: List[LifecycleEvent] = []

    def process_frame(self, frame_id: int, detections: np.ndarray) -> np.ndarray:
        """
        Run OC-SORT update and capture audit data.

        Parameters
        ----------
        frame_id : int
            Current frame number.
        detections : np.ndarray, shape (N, 5+)
            [x1, y1, x2, y2, confidence, ...]
        """
        self._last_detections = []
        for i, det in enumerate(detections):
            self._last_detections.append(Detection(
                detection_idx=i,
                bbox=tuple(det[:4]),
                confidence=float(det[4]) if len(det) > 4 else 1.0,
            ))

        prev_ids = {t.id for t in self.tracker.trackers} if hasattr(self.tracker, 'trackers') else set()

        result = self.tracker.update(detections)

        self._read_tracks()
        self._capture_cost_matrix()
        self._capture_assignments()
        self._detect_lifecycle_events(frame_id, prev_ids)

        return result

    def _read_tracks(self) -> None:
        """Read track state from OC-SORT."""
        self._last_tracks = []
        if not hasattr(self.tracker, 'trackers'):
            return
        for t in self.tracker.trackers:
            bbox = tuple(t.get_state()[0]) if hasattr(t, 'get_state') else (0, 0, 0, 0)
            last_obs = t.last_observation if hasattr(t, 'last_observation') else None
            velocity = t.velocity if hasattr(t, 'velocity') else None

            self._last_tracks.append(Track(
                track_id=t.id if hasattr(t, 'id') else 0,
                state="confirmed" if (hasattr(t, 'hits') and t.hits >= 3) else "tentative",
                bbox=bbox,
                predicted_bbox=bbox,
                age=t.age if hasattr(t, 'age') else 0,
                hits=t.hits if hasattr(t, 'hits') else 0,
                time_since_update=t.time_since_update if hasattr(t, 'time_since_update') else 0,
                velocity=tuple(velocity) if velocity is not None else None,
            ))

    def _capture_cost_matrix(self) -> None:
        """Capture the IoU cost matrix (momentum-adjusted)."""
        iou_cost = getattr(self.tracker, '_last_iou_cost', None)
        iou_cost_kf = getattr(self.tracker, '_last_iou_cost_raw_kf', None)

        if iou_cost is None:
            self._last_cost_matrix = None
            return

        components = {"iou": iou_cost.copy()}
        if iou_cost_kf is not None:
            # Expose raw KF IoU for comparison (OCM analysis)
            components["iou_kf_raw"] = iou_cost_kf.copy()

        track_ids = [t.id for t in self.tracker.trackers] if hasattr(self.tracker, 'trackers') else []
        n_trk = iou_cost.shape[0]

        self._last_cost_matrix = CostMatrix(
            combined=iou_cost,
            components=components,
            weights={"iou": 1.0},
            track_ids=track_ids[:n_trk],
            detection_indices=list(range(iou_cost.shape[1])),
            stage=1,
        )

    def _capture_assignments(self) -> None:
        """Capture matching results."""
        matches_raw = getattr(self.tracker, '_last_matches', [])
        u_trk = getattr(self.tracker, '_last_unmatched_tracks', [])
        u_det = getattr(self.tracker, '_last_unmatched_dets', [])

        trk_ids = [t.id for t in self.tracker.trackers] if hasattr(self.tracker, 'trackers') else []

        matches = []
        for r, c in matches_raw:
            tid = trk_ids[r] if r < len(trk_ids) else r
            cost = 0.0
            if self._last_cost_matrix is not None and self._last_cost_matrix.combined.size > 0:
                if r < self._last_cost_matrix.combined.shape[0] and c < self._last_cost_matrix.combined.shape[1]:
                    cost = float(self._last_cost_matrix.combined[r, c])
            matches.append(Match(track_id=tid, detection_idx=c, cost=cost))

        um_trk = [UnmatchedTrack(
            track_id=trk_ids[i] if i < len(trk_ids) else i,
            reason="cost_above_threshold",
        ) for i in u_trk]

        um_det = [UnmatchedDetection(
            detection_idx=i, reason="no_track_in_gate", action="new_track",
        ) for i in u_det]

        self._last_assignments = AssignmentResult(
            matches=matches,
            unmatched_tracks=um_trk,
            unmatched_detections=um_det,
            stage=1,
            solver="hungarian",
        )

    def _detect_lifecycle_events(self, frame_id: int, prev_ids: set) -> None:
        """Detect births, deaths, and observation-centric recovery events."""
        self._lifecycle_events = []
        current_ids = {t.id for t in self.tracker.trackers} if hasattr(self.tracker, 'trackers') else set()

        for tid in current_ids - prev_ids:
            self._lifecycle_events.append(LifecycleEvent(
                event_type="birth", track_id=tid, frame_id=frame_id,
                reason="new_track_from_unmatched_detection",
            ))
        for tid in prev_ids - current_ids:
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
        if self._last_cost_matrix is not None:
            return self._last_cost_matrix
        return CostMatrix(
            combined=np.array([[]]), components={},
            weights={"iou": 1.0}, track_ids=[], detection_indices=[], stage=1,
        )

    def get_assignments(self) -> AssignmentResult:
        return self._last_assignments or AssignmentResult(stage=1)

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        return self._lifecycle_events

    def get_cost_component_names(self) -> List[str]:
        return ["iou"]

    def get_cost_weights(self) -> Dict[str, float]:
        return {"iou": 1.0}

    def get_assignment_stages(self) -> int:
        return 1
