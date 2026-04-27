"""
Deep OC-SORT Adapter — wraps GerardMaggolino/Deep-OC-SORT for auditing.

Cost components: {iou, appearance} (IoU with OCM + learned appearance)
Assignment stages: 1
Strategy: Post-step reading

Deep OC-SORT combines:
  - OC-SORT's observation-centric momentum (OCM) for IoU
  - Learned appearance model (trained end-to-end with tracking objective)
  - Dynamic weighting between IoU and appearance based on track state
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
# Try to import the real Deep OC-SORT library
# ---------------------------------------------------------------------------

try:
    from trackers.deep_ocsort import OCSort as _RealDeepOCSort
    _HAS_DEEP_OCSORT = True
except ImportError:
    try:
        from deep_ocsort.ocsort import OCSort as _RealDeepOCSort
        _HAS_DEEP_OCSORT = True
    except ImportError:
        _HAS_DEEP_OCSORT = False


# ---------------------------------------------------------------------------
# Mock tracker for testing without the real library
# ---------------------------------------------------------------------------

class _MockDeepOCKalmanTracker:
    """Minimal mock of Deep OC-SORT's KalmanBoxTracker with appearance."""
    _count = 0

    def __init__(self, bbox, feature=None):
        _MockDeepOCKalmanTracker._count += 1
        self.id = _MockDeepOCKalmanTracker._count
        self._bbox = np.array(bbox[:4], dtype=np.float64)
        self.age = 0
        self.hits = 1
        self.time_since_update = 0
        self.last_observation = self._bbox.copy()
        self.history_observations = [self._bbox.copy()]
        self.velocity = np.array([0.0, 0.0, 0.0, 0.0])
        self.features = feature if feature is not None else np.random.randn(2048).astype(np.float32)
        self.smooth_feat = self.features.copy()

    def get_state(self):
        return [self._bbox.copy()]

    def predict(self):
        self.age += 1
        return [self._bbox.copy()]

    def update(self, bbox, feature=None):
        self._bbox = np.array(bbox[:4], dtype=np.float64)
        self.last_observation = self._bbox.copy()
        self.hits += 1
        self.time_since_update = 0
        self.history_observations.append(self._bbox.copy())
        if feature is not None:
            self.features = feature.copy()
            self.smooth_feat = 0.9 * self.smooth_feat + 0.1 * feature


class MockDeepOCSort:
    """
    Mock Deep OC-SORT tracker simulating OCM + learned appearance.
    """

    def __init__(self, det_thresh=0.6, max_age=30, min_hits=3,
                 iou_threshold=0.3, delta_t=3, inertia=0.2,
                 w_assoc_emb=0.75, aw_param=0.5):
        self.det_thresh = det_thresh
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.delta_t = delta_t
        self.inertia = inertia
        self.w_assoc_emb = w_assoc_emb  # weight for appearance
        self.aw_param = aw_param  # adaptive weight parameter

        self.trackers: List[_MockDeepOCKalmanTracker] = []
        self.frame_count = 0

        # Audit hook data
        self._last_iou_cost: Optional[np.ndarray] = None
        self._last_iou_cost_raw_kf: Optional[np.ndarray] = None
        self._last_appearance_cost: Optional[np.ndarray] = None
        self._last_combined_cost: Optional[np.ndarray] = None
        self._last_effective_weights: Optional[Dict[str, float]] = None
        self._last_matches: List = []
        self._last_unmatched_tracks: List = []
        self._last_unmatched_dets: List = []

    def update(self, detections: np.ndarray,
               features: Optional[np.ndarray] = None) -> np.ndarray:
        """Run Deep OC-SORT update with OCM + appearance."""
        self.frame_count += 1

        if len(detections) == 0:
            self._last_iou_cost = None
            self._last_appearance_cost = None
            self._last_combined_cost = None
            self._last_matches = []
            self._last_unmatched_tracks = list(range(len(self.trackers)))
            self._last_unmatched_dets = []
            for t in self.trackers:
                t.predict()
                t.time_since_update += 1
            self.trackers = [t for t in self.trackers if t.time_since_update < self.max_age]
            return np.array([])

        scores = detections[:, 4] if detections.shape[1] > 4 else np.ones(len(detections))
        mask = scores >= self.det_thresh
        dets = detections[mask]
        if features is not None:
            det_feats = features[mask]
        else:
            det_feats = np.random.randn(len(dets), 2048).astype(np.float32)

        n_trk = len(self.trackers)
        n_det = len(dets)

        # Predict all trackers
        trk_bboxes_kf = []
        trk_bboxes_ocm = []
        for t in self.trackers:
            pred = t.predict()[0]
            trk_bboxes_kf.append(pred)
            # OCM: momentum-adjusted bbox
            if t.time_since_update > 0 and t.last_observation is not None:
                adjusted = t.last_observation + t.velocity * t.time_since_update * self.inertia
                trk_bboxes_ocm.append(adjusted)
            else:
                trk_bboxes_ocm.append(pred)

        if n_trk > 0 and n_det > 0:
            trk_arr_ocm = np.array(trk_bboxes_ocm)
            trk_arr_kf = np.array(trk_bboxes_kf)
            det_arr = dets[:, :4]

            # IoU cost (momentum-adjusted)
            iou_mat = iou_batch(trk_arr_ocm, det_arr)
            iou_cost = 1.0 - iou_mat
            self._last_iou_cost = iou_cost

            # Raw KF IoU for comparison
            iou_mat_kf = iou_batch(trk_arr_kf, det_arr)
            self._last_iou_cost_raw_kf = 1.0 - iou_mat_kf

            # Appearance cost (cosine distance)
            trk_feats = np.array([t.smooth_feat for t in self.trackers])
            trk_norm = trk_feats / (np.linalg.norm(trk_feats, axis=1, keepdims=True) + 1e-8)
            det_norm = det_feats / (np.linalg.norm(det_feats, axis=1, keepdims=True) + 1e-8)
            app_cost = 1.0 - trk_norm @ det_norm.T
            self._last_appearance_cost = app_cost

            # Dynamic weighting
            w_app = self.w_assoc_emb
            w_iou = 1.0 - w_app
            self._last_effective_weights = {"iou": w_iou, "appearance": w_app}

            # Combined cost
            combined = w_iou * iou_cost + w_app * app_cost
            self._last_combined_cost = combined

            # Hungarian matching
            from scipy.optimize import linear_sum_assignment
            matches, u_trk, u_det = [], list(range(n_trk)), list(range(n_det))
            row_ind, col_ind = linear_sum_assignment(combined)
            for r, c in zip(row_ind, col_ind):
                if iou_cost[r, c] <= (1.0 - self.iou_threshold):
                    matches.append((r, c))
                    u_trk.remove(r)
                    u_det.remove(c)

            self._last_matches = matches
            self._last_unmatched_tracks = u_trk
            self._last_unmatched_dets = u_det

            # Update matched
            for r, c in matches:
                self.trackers[r].update(dets[c], det_feats[c])

            for i in u_trk:
                self.trackers[i].time_since_update += 1

            for i in u_det:
                new_t = _MockDeepOCKalmanTracker(dets[i], det_feats[i])
                self.trackers.append(new_t)
        else:
            self._last_iou_cost = None
            self._last_appearance_cost = None
            self._last_combined_cost = None
            self._last_matches = []
            self._last_unmatched_tracks = list(range(n_trk))
            self._last_unmatched_dets = list(range(n_det))
            for i in range(n_det):
                new_t = _MockDeepOCKalmanTracker(dets[i], det_feats[i])
                self.trackers.append(new_t)

        self.trackers = [t for t in self.trackers if t.time_since_update < self.max_age]

        # Build output
        outputs = []
        for t in self.trackers:
            if t.hits >= self.min_hits or self.frame_count <= self.min_hits:
                outputs.append([*t.get_state()[0], t.id])
        return np.array(outputs) if outputs else np.array([])


# ---------------------------------------------------------------------------
# Deep OC-SORT Adapter
# ---------------------------------------------------------------------------

class DeepOCSORTAdapter(AuditableTracker):
    """
    Adapter for Deep OC-SORT (GerardMaggolino/Deep-OC-SORT).

    Reads internal state including momentum-adjusted IoU, learned appearance
    distances, and dynamic weighting between components.

    Usage::

        from trackers.deep_ocsort import OCSort
        tracker = OCSort(det_thresh=0.6, max_age=30, min_hits=3,
                         iou_threshold=0.3, delta_t=3, inertia=0.2,
                         w_assoc_emb=0.75, aw_param=0.5)
        adapter = DeepOCSORTAdapter(tracker)
    """

    def __init__(self, tracker=None, det_thresh: float = 0.6,
                 iou_threshold: float = 0.3, max_age: int = 30,
                 min_hits: int = 3, delta_t: int = 3, inertia: float = 0.2,
                 w_assoc_emb: float = 0.75, aw_param: float = 0.5):
        if tracker is None:
            tracker = MockDeepOCSort(
                det_thresh=det_thresh, max_age=max_age, min_hits=min_hits,
                iou_threshold=iou_threshold, delta_t=delta_t, inertia=inertia,
                w_assoc_emb=w_assoc_emb, aw_param=aw_param,
            )
        self.tracker = tracker

        self._last_detections: List[Detection] = []
        self._last_tracks: List[Track] = []
        self._last_cost_matrix: Optional[CostMatrix] = None
        self._last_assignments: Optional[AssignmentResult] = None
        self._lifecycle_events: List[LifecycleEvent] = []

    def process_frame(self, frame_id: int, detections: np.ndarray,
                      features: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Run Deep OC-SORT update and capture audit data.

        Parameters
        ----------
        frame_id : int
            Current frame number.
        detections : np.ndarray, shape (N, 5+)
            [x1, y1, x2, y2, confidence, ...]
        features : np.ndarray, shape (N, D), optional
            Learned appearance features.
        """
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

        prev_ids = {t.id for t in self.tracker.trackers} if hasattr(self.tracker, 'trackers') else set()

        result = self.tracker.update(detections, features)

        self._read_tracks()
        self._capture_cost_matrix()
        self._capture_assignments()
        self._detect_lifecycle_events(frame_id, prev_ids)

        return result

    def _read_tracks(self) -> None:
        """Read track state from Deep OC-SORT."""
        self._last_tracks = []
        if not hasattr(self.tracker, 'trackers'):
            return
        for t in self.tracker.trackers:
            bbox = tuple(t.get_state()[0]) if hasattr(t, 'get_state') else (0, 0, 0, 0)
            self._last_tracks.append(Track(
                track_id=t.id if hasattr(t, 'id') else 0,
                state="confirmed" if (hasattr(t, 'hits') and t.hits >= 3) else "tentative",
                bbox=bbox,
                predicted_bbox=bbox,
                age=t.age if hasattr(t, 'age') else 0,
                hits=t.hits if hasattr(t, 'hits') else 0,
                time_since_update=t.time_since_update if hasattr(t, 'time_since_update') else 0,
                features=t.smooth_feat if hasattr(t, 'smooth_feat') else None,
                velocity=tuple(t.velocity) if hasattr(t, 'velocity') else None,
            ))

    def _capture_cost_matrix(self) -> None:
        """Capture IoU + appearance cost matrices."""
        iou_cost = getattr(self.tracker, '_last_iou_cost', None)
        iou_cost_kf = getattr(self.tracker, '_last_iou_cost_raw_kf', None)
        app_cost = getattr(self.tracker, '_last_appearance_cost', None)
        combined = getattr(self.tracker, '_last_combined_cost', None)
        eff_weights = getattr(self.tracker, '_last_effective_weights', None)

        if combined is None:
            self._last_cost_matrix = None
            return

        components = {}
        if iou_cost is not None:
            components["iou"] = iou_cost.copy()
        if iou_cost_kf is not None:
            components["iou_kf_raw"] = iou_cost_kf.copy()
        if app_cost is not None:
            components["appearance"] = app_cost.copy()

        weights = eff_weights or {"iou": 0.25, "appearance": 0.75}

        track_ids = [t.id for t in self.tracker.trackers] if hasattr(self.tracker, 'trackers') else []
        n_trk = combined.shape[0]

        self._last_cost_matrix = CostMatrix(
            combined=combined,
            components=components,
            weights=weights,
            track_ids=track_ids[:n_trk],
            detection_indices=list(range(combined.shape[1])),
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

        self._last_assignments = AssignmentResult(
            matches=matches,
            unmatched_tracks=[UnmatchedTrack(track_id=trk_ids[i] if i < len(trk_ids) else i) for i in u_trk],
            unmatched_detections=[UnmatchedDetection(detection_idx=i, action="new_track") for i in u_det],
            stage=1,
            solver="hungarian",
        )

    def _detect_lifecycle_events(self, frame_id: int, prev_ids: set) -> None:
        """Detect births, deaths, and OCR events."""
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
            weights={"iou": 0.25, "appearance": 0.75},
            track_ids=[], detection_indices=[], stage=1,
        )

    def get_assignments(self) -> AssignmentResult:
        return self._last_assignments or AssignmentResult(stage=1)

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        return self._lifecycle_events

    def get_cost_component_names(self) -> List[str]:
        return ["iou", "appearance"]

    def get_cost_weights(self) -> Dict[str, float]:
        eff = getattr(self.tracker, '_last_effective_weights', None)
        return eff or {"iou": 0.25, "appearance": 0.75}

    def get_assignment_stages(self) -> int:
        return 1
