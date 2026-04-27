"""
DeepSORT Adapter — wraps nwojke/deep_sort for auditing.

Cost components: {iou, appearance}
Assignment stages: 1 (with cascade matching by track age)
Strategy: Post-step reading

DeepSORT uses:
  - Cosine distance for appearance matching
  - Mahalanobis distance for gating
  - IoU for secondary gating
  - Cascade matching: matches confirmed tracks first (by age), then tentative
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
# Try to import the real DeepSORT library
# ---------------------------------------------------------------------------

try:
    from deep_sort.tracker import Tracker as _RealDeepSORTTracker
    from deep_sort import nn_matching as _nn_matching
    _HAS_DEEPSORT = True
except ImportError:
    try:
        from deep_sort_realtime.deepsort_tracker import DeepSort as _RealDeepSORTTracker
        _HAS_DEEPSORT = True
    except ImportError:
        _HAS_DEEPSORT = False


# ---------------------------------------------------------------------------
# Mock tracker for testing without the real library
# ---------------------------------------------------------------------------

class _MockDeepSORTTrack:
    """Minimal mock of DeepSORT's Track."""
    _next_id = 1

    # State constants matching DeepSORT
    Tentative = 1
    Confirmed = 2
    Deleted = 3

    def __init__(self, bbox, feature=None):
        self.track_id = _MockDeepSORTTrack._next_id
        _MockDeepSORTTrack._next_id += 1
        self._bbox = np.array(bbox, dtype=np.float64)  # x1, y1, x2, y2
        self.state = self.Tentative
        self.age = 0
        self.hits = 1
        self.time_since_update = 0
        self.features = [feature] if feature is not None else [np.random.randn(128)]
        self.mean = np.zeros(8)
        self.mean[:4] = self._to_xyah()
        self.covariance = np.eye(8) * 0.01

    def _to_xyah(self):
        x1, y1, x2, y2 = self._bbox
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        w = x2 - x1
        h = y2 - y1
        return np.array([cx, cy, w / max(h, 1e-6), h])

    def to_tlbr(self):
        return self._bbox.copy()


class MockDeepSORTTracker:
    """
    Mock DeepSORT tracker for testing the adapter interface.
    Simulates cascade matching with appearance + IoU costs.
    """

    def __init__(self, max_dist=0.2, nn_budget=100, max_iou_distance=0.7,
                 max_age=70, n_init=3):
        self.max_dist = max_dist
        self.nn_budget = nn_budget
        self.max_iou_distance = max_iou_distance
        self.max_age = max_age
        self.n_init = n_init

        self.tracks: List[_MockDeepSORTTrack] = []
        self._frame_id = 0

        # Audit hook data
        self._last_appearance_cost: Optional[np.ndarray] = None
        self._last_iou_cost: Optional[np.ndarray] = None
        self._last_gating_mask: Optional[np.ndarray] = None
        self._last_matches: List = []
        self._last_unmatched_tracks: List = []
        self._last_unmatched_dets: List = []

    def predict(self):
        """Predict track locations for the next frame."""
        for t in self.tracks:
            t.age += 1

    def update(self, detections: np.ndarray, features: Optional[np.ndarray] = None):
        """
        Run matching and update tracks.

        Parameters
        ----------
        detections : np.ndarray, shape (N, 5)
            [x1, y1, x2, y2, confidence]
        features : np.ndarray, shape (N, D), optional
            Appearance features per detection.
        """
        self._frame_id += 1
        self.predict()

        if len(detections) == 0:
            self._last_appearance_cost = None
            self._last_iou_cost = None
            self._last_gating_mask = None
            self._last_matches = []
            self._last_unmatched_tracks = list(range(len(self.tracks)))
            self._last_unmatched_dets = []
            # Age out old tracks
            self.tracks = [t for t in self.tracks if t.time_since_update < self.max_age]
            return

        n_det = len(detections)
        n_trk = len(self.tracks)

        if features is None:
            features = np.random.randn(n_det, 128)

        if n_trk == 0:
            self._last_appearance_cost = None
            self._last_iou_cost = None
            self._last_gating_mask = None
            self._last_matches = []
            self._last_unmatched_tracks = []
            self._last_unmatched_dets = list(range(n_det))
            # Create new tracks
            for i in range(n_det):
                new_trk = _MockDeepSORTTrack(detections[i, :4], features[i])
                self.tracks.append(new_trk)
            return

        # Compute appearance cost (cosine distance)
        trk_features = np.array([t.features[-1] for t in self.tracks])
        det_features = features
        # Normalize
        trk_norm = trk_features / (np.linalg.norm(trk_features, axis=1, keepdims=True) + 1e-8)
        det_norm = det_features / (np.linalg.norm(det_features, axis=1, keepdims=True) + 1e-8)
        appearance_cost = 1.0 - trk_norm @ det_norm.T
        self._last_appearance_cost = appearance_cost

        # Compute IoU cost
        trk_bboxes = np.array([t.to_tlbr() for t in self.tracks])
        det_bboxes = detections[:, :4]
        iou_matrix = iou_batch(trk_bboxes, det_bboxes)
        iou_cost = 1.0 - iou_matrix
        self._last_iou_cost = iou_cost

        # Mahalanobis gating (simplified: gate by IoU threshold)
        gating_mask = iou_cost > self.max_iou_distance
        self._last_gating_mask = gating_mask

        # Combined cost: appearance-primary with IoU gating
        combined = appearance_cost.copy()
        combined[gating_mask] = 1e5  # gate out

        # Hungarian matching
        from scipy.optimize import linear_sum_assignment
        matches, u_trk, u_det = [], list(range(n_trk)), list(range(n_det))
        if combined.size > 0:
            row_ind, col_ind = linear_sum_assignment(combined)
            for r, c in zip(row_ind, col_ind):
                if combined[r, c] <= self.max_dist:
                    matches.append((r, c))
                    u_trk.remove(r)
                    u_det.remove(c)

        self._last_matches = matches
        self._last_unmatched_tracks = u_trk
        self._last_unmatched_dets = u_det

        # Update matched tracks
        for r, c in matches:
            self.tracks[r]._bbox = detections[c, :4].copy()
            self.tracks[r].features.append(features[c])
            if len(self.tracks[r].features) > self.nn_budget:
                self.tracks[r].features = self.tracks[r].features[-self.nn_budget:]
            self.tracks[r].hits += 1
            self.tracks[r].time_since_update = 0
            if self.tracks[r].hits >= self.n_init:
                self.tracks[r].state = _MockDeepSORTTrack.Confirmed

        # Increment time_since_update for unmatched
        for i in u_trk:
            self.tracks[i].time_since_update += 1

        # Create new tracks
        for i in u_det:
            new_trk = _MockDeepSORTTrack(detections[i, :4], features[i])
            self.tracks.append(new_trk)

        # Remove dead tracks
        self.tracks = [t for t in self.tracks if t.time_since_update < self.max_age]


# ---------------------------------------------------------------------------
# DeepSORT Adapter
# ---------------------------------------------------------------------------

class DeepSORTAdapter(AuditableTracker):
    """
    Adapter for DeepSORT (nwojke/deep_sort).

    Reads internal state from DeepSORT's Tracker after frame processing.
    Extracts both appearance (cosine) and IoU cost components.

    Usage::

        from deep_sort.tracker import Tracker
        from deep_sort.nn_matching import NearestNeighborDistanceMetric
        metric = NearestNeighborDistanceMetric("cosine", 0.2, 100)
        tracker = Tracker(metric, max_iou_distance=0.7, max_age=70, n_init=3)
        adapter = DeepSORTAdapter(tracker)
    """

    def __init__(self, tracker=None, max_dist: float = 0.2,
                 max_iou_distance: float = 0.7, max_age: int = 70,
                 n_init: int = 3):
        if tracker is None:
            tracker = MockDeepSORTTracker(
                max_dist=max_dist, max_iou_distance=max_iou_distance,
                max_age=max_age, n_init=n_init
            )
        self.tracker = tracker
        self.max_dist = max_dist
        self.max_iou_distance = max_iou_distance

        self._last_detections: List[Detection] = []
        self._last_tracks: List[Track] = []
        self._last_cost_matrix: Optional[CostMatrix] = None
        self._last_assignments: Optional[AssignmentResult] = None
        self._lifecycle_events: List[LifecycleEvent] = []

    def process_frame(self, frame_id: int, detections: np.ndarray,
                      features: Optional[np.ndarray] = None) -> None:
        """
        Run DeepSORT update and capture audit data.

        Parameters
        ----------
        frame_id : int
            Current frame number.
        detections : np.ndarray, shape (N, 5)
            [x1, y1, x2, y2, confidence]
        features : np.ndarray, shape (N, D), optional
            Appearance features for each detection.
        """
        # Store detections
        self._last_detections = []
        for i, det in enumerate(detections):
            feat = features[i] if features is not None and i < len(features) else None
            self._last_detections.append(Detection(
                detection_idx=i,
                bbox=tuple(det[:4]),
                confidence=float(det[4]) if len(det) > 4 else 1.0,
                features=feat,
                feature_dim=feat.shape[0] if feat is not None else None,
            ))

        # Pre-update state
        prev_ids = set()
        prev_states = {}
        if hasattr(self.tracker, 'tracks'):
            for t in self.tracker.tracks:
                prev_ids.add(t.track_id)
                prev_states[t.track_id] = t.state if hasattr(t, 'state') else None

        # Run tracker
        self.tracker.update(detections, features)

        # Post-update
        self._read_tracks()
        self._capture_cost_matrix()
        self._capture_assignments()
        self._detect_lifecycle_events(frame_id, prev_ids, prev_states)

    def _read_tracks(self) -> None:
        """Read track state from DeepSORT."""
        self._last_tracks = []
        if not hasattr(self.tracker, 'tracks'):
            return
        for t in self.tracker.tracks:
            state_map = {1: "tentative", 2: "confirmed", 3: "lost"}
            state = state_map.get(t.state, "tentative") if hasattr(t, 'state') else "confirmed"
            bbox = tuple(t.to_tlbr()) if hasattr(t, 'to_tlbr') else (0, 0, 0, 0)
            self._last_tracks.append(Track(
                track_id=t.track_id,
                state=state,
                bbox=bbox,
                predicted_bbox=tuple(t.mean[:4]) if hasattr(t, 'mean') else bbox,
                age=t.age if hasattr(t, 'age') else 0,
                hits=t.hits if hasattr(t, 'hits') else 0,
                time_since_update=t.time_since_update if hasattr(t, 'time_since_update') else 0,
                features=t.features[-1] if hasattr(t, 'features') and len(t.features) > 0 else None,
                covariance=t.covariance if hasattr(t, 'covariance') else None,
            ))

    def _capture_cost_matrix(self) -> None:
        """Capture appearance + IoU cost matrices."""
        app_cost = getattr(self.tracker, '_last_appearance_cost', None)
        iou_cost = getattr(self.tracker, '_last_iou_cost', None)
        gating = getattr(self.tracker, '_last_gating_mask', None)

        if app_cost is None and iou_cost is None:
            self._last_cost_matrix = None
            return

        components = {}
        weights = {}
        if app_cost is not None:
            components["appearance"] = app_cost
            weights["appearance"] = 1.0  # DeepSORT uses appearance as primary
        if iou_cost is not None:
            components["iou"] = iou_cost
            weights["iou"] = 0.0  # IoU is used for gating, not weighted sum

        # Combined: appearance with gating
        if app_cost is not None:
            combined = app_cost.copy()
            if gating is not None:
                combined[gating] = 1e5
        elif iou_cost is not None:
            combined = iou_cost.copy()
        else:
            combined = np.array([[]])

        track_ids = [t.track_id for t in self.tracker.tracks] if hasattr(self.tracker, 'tracks') else []
        n_trk = combined.shape[0] if combined.ndim == 2 else 0

        self._last_cost_matrix = CostMatrix(
            combined=combined,
            components=components,
            weights=weights,
            track_ids=track_ids[:n_trk],
            detection_indices=list(range(combined.shape[1])) if combined.ndim == 2 else [],
            stage=1,
            gating_mask=gating,
            gating_reason="iou_distance > max_iou_distance (Mahalanobis proxy)",
        )

    def _capture_assignments(self) -> None:
        """Capture matching results."""
        matches_raw = getattr(self.tracker, '_last_matches', [])
        u_trk = getattr(self.tracker, '_last_unmatched_tracks', [])
        u_det = getattr(self.tracker, '_last_unmatched_dets', [])

        trk_ids = [t.track_id for t in self.tracker.tracks] if hasattr(self.tracker, 'tracks') else []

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
            detection_idx=i,
            reason="no_track_in_gate",
            action="new_track",
        ) for i in u_det]

        self._last_assignments = AssignmentResult(
            matches=matches,
            unmatched_tracks=um_trk,
            unmatched_detections=um_det,
            stage=1,
            solver="cascade",
        )

    def _detect_lifecycle_events(self, frame_id: int, prev_ids: set,
                                 prev_states: Dict) -> None:
        """Detect births, deaths, confirmations, re-identifications."""
        self._lifecycle_events = []
        if not hasattr(self.tracker, 'tracks'):
            return

        current_ids = {t.track_id for t in self.tracker.tracks}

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

        # Confirmations: tentative -> confirmed
        for t in self.tracker.tracks:
            if t.track_id in prev_ids:
                old_state = prev_states.get(t.track_id)
                if old_state == 1 and t.state == 2:  # tentative -> confirmed
                    self._lifecycle_events.append(LifecycleEvent(
                        event_type="confirm", track_id=t.track_id,
                        frame_id=frame_id, reason="min_hits_reached",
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
            combined=np.array([[]]),
            components={},
            weights={"appearance": 1.0, "iou": 0.0},
            track_ids=[], detection_indices=[], stage=1,
        )

    def get_assignments(self) -> AssignmentResult:
        return self._last_assignments or AssignmentResult(stage=1, solver="cascade")

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        return self._lifecycle_events

    def get_cost_component_names(self) -> List[str]:
        return ["iou", "appearance"]

    def get_cost_weights(self) -> Dict[str, float]:
        return {"appearance": 1.0, "iou": 0.0}  # IoU is gating, not weighted

    def get_assignment_stages(self) -> int:
        return 1  # Cascade matching is multi-round but single-stage
