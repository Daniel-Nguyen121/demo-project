"""
BoT-SORT Adapter — wraps NirAharon/BoT-SORT for auditing.

Cost components: {iou, appearance} (with CMC modifying IoU inputs)
Assignment stages: 2 (high-conf with IoU+appearance, low-conf with IoU-only)
Strategy: Post-step reading

BoT-SORT's key additions over ByteTrack:
  - Camera motion compensation (CMC) via ECC or sparse optical flow
  - ReID appearance features for association
  - Two-stage: Stage 1 uses IoU + appearance, Stage 2 uses IoU-only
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
# Try to import the real BoT-SORT library
# ---------------------------------------------------------------------------

try:
    from tracker.bot_sort import BoTSORT as _RealBoTSORT
    _HAS_BOTSORT = True
except ImportError:
    try:
        from bot_sort.tracker.bot_sort import BoTSORT as _RealBoTSORT
        _HAS_BOTSORT = True
    except ImportError:
        _HAS_BOTSORT = False


# ---------------------------------------------------------------------------
# Mock tracker for testing without the real library
# ---------------------------------------------------------------------------

class _MockBoTSTrack:
    """Minimal mock of BoT-SORT's STrack with appearance features."""
    _next_id = 1

    def __init__(self, tlbr, score=0.9, feature=None):
        self.track_id = _MockBoTSTrack._next_id
        _MockBoTSTrack._next_id += 1
        self._tlbr = np.array(tlbr, dtype=np.float64)
        self.score = score
        self.is_activated = True
        self.tracklet_len = 1
        self.start_frame = 0
        self.frame_id = 0
        self.time_since_update = 0
        self.curr_feat = feature if feature is not None else np.random.randn(2048).astype(np.float32)
        self.smooth_feat = self.curr_feat.copy()

    @property
    def tlbr(self):
        return self._tlbr

    @property
    def tlwh(self):
        x1, y1, x2, y2 = self._tlbr
        return np.array([x1, y1, x2 - x1, y2 - y1])


class MockBoTSORT:
    """
    Mock BoT-SORT tracker simulating CMC + ReID + two-stage association.
    """

    def __init__(self, track_high_thresh=0.6, new_track_thresh=0.7,
                 track_buffer=30, match_thresh=0.8,
                 proximity_thresh=0.5, appearance_thresh=0.25,
                 cmc_method="sparseOptFlow", with_reid=True):
        self.track_high_thresh = track_high_thresh
        self.new_track_thresh = new_track_thresh
        self.track_buffer = track_buffer
        self.match_thresh = match_thresh
        self.proximity_thresh = proximity_thresh
        self.appearance_thresh = appearance_thresh
        self.cmc_method = cmc_method
        self.with_reid = with_reid

        self.tracked_stracks: List[_MockBoTSTrack] = []
        self.lost_stracks: List[_MockBoTSTrack] = []
        self.removed_stracks: List[_MockBoTSTrack] = []
        self.frame_id = 0

        # Audit hook data
        self._last_iou_cost_s1: Optional[np.ndarray] = None
        self._last_appearance_cost_s1: Optional[np.ndarray] = None
        self._last_combined_cost_s1: Optional[np.ndarray] = None
        self._last_iou_cost_s2: Optional[np.ndarray] = None
        self._last_cmc_matrix: Optional[np.ndarray] = None
        self._last_matches_s1: List = []
        self._last_matches_s2: List = []
        self._last_unmatched_trk_s1: List = []
        self._last_unmatched_det_s1: List = []
        self._last_unmatched_trk_s2: List = []
        self._last_unmatched_det_s2: List = []

    def update(self, detections: np.ndarray,
               features: Optional[np.ndarray] = None) -> np.ndarray:
        """Simplified BoT-SORT update with CMC + ReID + two-stage."""
        self.frame_id += 1

        if len(detections) == 0:
            return np.array([])

        scores = detections[:, 4] if detections.shape[1] > 4 else np.ones(len(detections))

        # Split high/low confidence
        high_mask = scores >= self.track_high_thresh
        low_mask = (~high_mask) & (scores >= 0.1)
        high_dets = detections[high_mask]
        low_dets = detections[low_mask]

        n_det_high = len(high_dets)
        n_det_low = len(low_dets)

        if features is not None:
            high_feats = features[high_mask]
            low_feats = features[low_mask]
        else:
            high_feats = np.random.randn(n_det_high, 2048).astype(np.float32) if n_det_high > 0 else None
            low_feats = None

        # Simulate CMC (identity transform for mock)
        self._last_cmc_matrix = np.eye(2, 3, dtype=np.float64)

        prev_ids = {t.track_id for t in self.tracked_stracks}
        n_trk = len(self.tracked_stracks)

        # Stage 1: high-conf dets vs tracked (IoU + appearance)
        if n_trk > 0 and n_det_high > 0:
            trk_bboxes = np.array([t.tlbr for t in self.tracked_stracks])
            det_bboxes = high_dets[:, :4]

            iou_mat = iou_batch(trk_bboxes, det_bboxes)
            iou_cost = 1.0 - iou_mat
            self._last_iou_cost_s1 = iou_cost

            # Appearance cost (cosine distance)
            if self.with_reid and high_feats is not None:
                trk_feats = np.array([t.smooth_feat for t in self.tracked_stracks])
                trk_norm = trk_feats / (np.linalg.norm(trk_feats, axis=1, keepdims=True) + 1e-8)
                det_norm = high_feats / (np.linalg.norm(high_feats, axis=1, keepdims=True) + 1e-8)
                app_cost = 1.0 - trk_norm @ det_norm.T
                self._last_appearance_cost_s1 = app_cost

                # BoT-SORT fuse: min(iou_cost, appearance_cost) with thresholds
                combined = np.where(
                    (iou_cost < self.proximity_thresh) | (app_cost < self.appearance_thresh),
                    np.minimum(iou_cost, app_cost),
                    1.0,
                )
            else:
                self._last_appearance_cost_s1 = None
                combined = iou_cost.copy()

            self._last_combined_cost_s1 = combined

            from scipy.optimize import linear_sum_assignment
            matches_s1, u_trk_s1, u_det_s1 = [], list(range(n_trk)), list(range(n_det_high))
            row_ind, col_ind = linear_sum_assignment(combined)
            for r, c in zip(row_ind, col_ind):
                if combined[r, c] <= self.match_thresh:
                    matches_s1.append((r, c))
                    u_trk_s1.remove(r)
                    u_det_s1.remove(c)

            self._last_matches_s1 = matches_s1
            self._last_unmatched_trk_s1 = u_trk_s1
            self._last_unmatched_det_s1 = u_det_s1
        else:
            self._last_iou_cost_s1 = None
            self._last_appearance_cost_s1 = None
            self._last_combined_cost_s1 = None
            self._last_matches_s1 = []
            self._last_unmatched_trk_s1 = list(range(n_trk))
            self._last_unmatched_det_s1 = list(range(n_det_high))

        # Stage 2: low-conf dets vs unmatched tracks (IoU-only)
        r_stracks = [self.tracked_stracks[i] for i in self._last_unmatched_trk_s1]
        if len(r_stracks) > 0 and n_det_low > 0:
            trk_bboxes2 = np.array([t.tlbr for t in r_stracks])
            det_bboxes2 = low_dets[:, :4]
            iou_mat2 = iou_batch(trk_bboxes2, det_bboxes2)
            iou_cost2 = 1.0 - iou_mat2
            self._last_iou_cost_s2 = iou_cost2

            from scipy.optimize import linear_sum_assignment
            matches_s2, u_trk_s2, u_det_s2 = [], list(range(len(r_stracks))), list(range(n_det_low))
            row_ind, col_ind = linear_sum_assignment(iou_cost2)
            for r, c in zip(row_ind, col_ind):
                if iou_cost2[r, c] <= self.match_thresh:
                    matches_s2.append((r, c))
                    u_trk_s2.remove(r)
                    u_det_s2.remove(c)

            self._last_matches_s2 = matches_s2
            self._last_unmatched_trk_s2 = u_trk_s2
            self._last_unmatched_det_s2 = u_det_s2
        else:
            self._last_iou_cost_s2 = None
            self._last_matches_s2 = []
            self._last_unmatched_trk_s2 = list(range(len(r_stracks)))
            self._last_unmatched_det_s2 = list(range(n_det_low))

        # Update matched tracks (stage 1)
        for r, c in self._last_matches_s1:
            t = self.tracked_stracks[r]
            t._tlbr = high_dets[c, :4].copy()
            t.frame_id = self.frame_id
            t.tracklet_len += 1
            if high_feats is not None:
                t.curr_feat = high_feats[c].copy()
                t.smooth_feat = 0.9 * t.smooth_feat + 0.1 * t.curr_feat

        # Create new tracks from unmatched high-conf dets
        for d_idx in self._last_unmatched_det_s1:
            if high_dets[d_idx, 4] >= self.new_track_thresh if high_dets.shape[1] > 4 else True:
                feat = high_feats[d_idx] if high_feats is not None else None
                new_trk = _MockBoTSTrack(high_dets[d_idx, :4], feature=feat)
                new_trk.start_frame = self.frame_id
                new_trk.frame_id = self.frame_id
                self.tracked_stracks.append(new_trk)

        # Build output
        outputs = []
        for t in self.tracked_stracks:
            if t.is_activated:
                outputs.append([*t.tlbr, t.track_id])
        return np.array(outputs) if outputs else np.array([])


# ---------------------------------------------------------------------------
# BoT-SORT Adapter
# ---------------------------------------------------------------------------

class BoTSORTAdapter(AuditableTracker):
    """
    Adapter for BoT-SORT (NirAharon/BoT-SORT).

    Reads internal state including CMC transforms, ReID features,
    and two-stage assignment results.

    Usage::

        from tracker.bot_sort import BoTSORT
        tracker = BoTSORT(args)
        adapter = BoTSORTAdapter(tracker)
    """

    def __init__(self, tracker=None, track_high_thresh: float = 0.6,
                 match_thresh: float = 0.8, proximity_thresh: float = 0.5,
                 appearance_thresh: float = 0.25, with_reid: bool = True):
        if tracker is None:
            tracker = MockBoTSORT(
                track_high_thresh=track_high_thresh,
                match_thresh=match_thresh,
                proximity_thresh=proximity_thresh,
                appearance_thresh=appearance_thresh,
                with_reid=with_reid,
            )
        self.tracker = tracker

        self._last_detections: List[Detection] = []
        self._last_tracks: List[Track] = []
        self._last_cost_matrices: List[CostMatrix] = []
        self._last_assignments: List[AssignmentResult] = []
        self._lifecycle_events: List[LifecycleEvent] = []

    def process_frame(self, frame_id: int, detections: np.ndarray,
                      features: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Run BoT-SORT update and capture audit data.

        Parameters
        ----------
        frame_id : int
            Current frame number.
        detections : np.ndarray, shape (N, 5+)
            [x1, y1, x2, y2, confidence, ...]
        features : np.ndarray, shape (N, D), optional
            ReID appearance features.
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

        prev_ids = {t.track_id for t in self.tracker.tracked_stracks} if hasattr(self.tracker, 'tracked_stracks') else set()

        result = self.tracker.update(detections, features)

        self._read_tracks()
        self._capture_cost_matrices()
        self._capture_assignments()
        self._detect_lifecycle_events(frame_id, prev_ids)

        return result

    def _read_tracks(self) -> None:
        """Read track state from BoT-SORT."""
        self._last_tracks = []
        for attr, state in [('tracked_stracks', 'confirmed'), ('lost_stracks', 'lost')]:
            if hasattr(self.tracker, attr):
                for t in getattr(self.tracker, attr):
                    bbox = tuple(t.tlbr) if hasattr(t, 'tlbr') else (0, 0, 0, 0)
                    self._last_tracks.append(Track(
                        track_id=t.track_id if hasattr(t, 'track_id') else 0,
                        state=state, bbox=bbox, predicted_bbox=bbox,
                        age=(t.frame_id - t.start_frame) if hasattr(t, 'frame_id') and hasattr(t, 'start_frame') else 0,
                        hits=t.tracklet_len if hasattr(t, 'tracklet_len') else 0,
                        time_since_update=t.time_since_update if hasattr(t, 'time_since_update') else 0,
                        features=t.curr_feat if hasattr(t, 'curr_feat') else None,
                    ))

    def _capture_cost_matrices(self) -> None:
        """Capture cost matrices for both stages."""
        self._last_cost_matrices = []

        # Stage 1: IoU + appearance
        combined_s1 = getattr(self.tracker, '_last_combined_cost_s1', None)
        iou_s1 = getattr(self.tracker, '_last_iou_cost_s1', None)
        app_s1 = getattr(self.tracker, '_last_appearance_cost_s1', None)

        if combined_s1 is not None:
            components = {"iou": iou_s1.copy()} if iou_s1 is not None else {}
            if app_s1 is not None:
                components["appearance"] = app_s1.copy()
            weights = {"iou": 0.5, "appearance": 0.5} if app_s1 is not None else {"iou": 1.0}

            trk_ids = [t.track_id for t in self.tracker.tracked_stracks] if hasattr(self.tracker, 'tracked_stracks') else []
            n_trk = combined_s1.shape[0]

            # Log CMC matrix as metadata
            cmc = getattr(self.tracker, '_last_cmc_matrix', None)

            self._last_cost_matrices.append(CostMatrix(
                combined=combined_s1,
                components=components,
                weights=weights,
                track_ids=trk_ids[:n_trk],
                detection_indices=list(range(combined_s1.shape[1])),
                stage=1,
            ))

        # Stage 2: IoU-only
        iou_s2 = getattr(self.tracker, '_last_iou_cost_s2', None)
        if iou_s2 is not None:
            u_trk_s1 = getattr(self.tracker, '_last_unmatched_trk_s1', [])
            trk_ids_s2 = []
            if hasattr(self.tracker, 'tracked_stracks'):
                for idx in u_trk_s1:
                    if idx < len(self.tracker.tracked_stracks):
                        trk_ids_s2.append(self.tracker.tracked_stracks[idx].track_id)

            self._last_cost_matrices.append(CostMatrix(
                combined=iou_s2,
                components={"iou": iou_s2.copy()},
                weights={"iou": 1.0},
                track_ids=trk_ids_s2,
                detection_indices=list(range(iou_s2.shape[1])),
                stage=2,
            ))

    def _capture_assignments(self) -> None:
        """Capture assignment results for both stages."""
        self._last_assignments = []
        trk_ids = [t.track_id for t in self.tracker.tracked_stracks] if hasattr(self.tracker, 'tracked_stracks') else []

        # Stage 1
        matches_s1 = getattr(self.tracker, '_last_matches_s1', [])
        u_trk_s1 = getattr(self.tracker, '_last_unmatched_trk_s1', [])
        u_det_s1 = getattr(self.tracker, '_last_unmatched_det_s1', [])

        s1_matches = []
        for r, c in matches_s1:
            tid = trk_ids[r] if r < len(trk_ids) else r
            cost = 0.0
            combined_s1 = getattr(self.tracker, '_last_combined_cost_s1', None)
            if combined_s1 is not None and r < combined_s1.shape[0] and c < combined_s1.shape[1]:
                cost = float(combined_s1[r, c])
            s1_matches.append(Match(track_id=tid, detection_idx=c, cost=cost))

        self._last_assignments.append(AssignmentResult(
            matches=s1_matches,
            unmatched_tracks=[UnmatchedTrack(track_id=trk_ids[i] if i < len(trk_ids) else i) for i in u_trk_s1],
            unmatched_detections=[UnmatchedDetection(detection_idx=i, action="deferred_to_stage2") for i in u_det_s1],
            stage=1, solver="hungarian",
        ))

        # Stage 2
        matches_s2 = getattr(self.tracker, '_last_matches_s2', [])
        u_trk_s2 = getattr(self.tracker, '_last_unmatched_trk_s2', [])
        u_det_s2 = getattr(self.tracker, '_last_unmatched_det_s2', [])

        s2_matches = []
        for r, c in matches_s2:
            tid = 0
            if u_trk_s1 and r < len(u_trk_s1):
                orig_idx = u_trk_s1[r]
                tid = trk_ids[orig_idx] if orig_idx < len(trk_ids) else orig_idx
            cost = 0.0
            iou_s2 = getattr(self.tracker, '_last_iou_cost_s2', None)
            if iou_s2 is not None and r < iou_s2.shape[0] and c < iou_s2.shape[1]:
                cost = float(iou_s2[r, c])
            s2_matches.append(Match(track_id=tid, detection_idx=c, cost=cost))

        self._last_assignments.append(AssignmentResult(
            matches=s2_matches,
            unmatched_tracks=[UnmatchedTrack(track_id=i) for i in u_trk_s2],
            unmatched_detections=[UnmatchedDetection(detection_idx=i) for i in u_det_s2],
            stage=2, solver="hungarian",
        ))

    def _detect_lifecycle_events(self, frame_id: int, prev_ids: set) -> None:
        """Detect births and deaths."""
        self._lifecycle_events = []
        current_ids = {t.track_id for t in self.tracker.tracked_stracks} if hasattr(self.tracker, 'tracked_stracks') else set()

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
        if self._last_cost_matrices:
            return self._last_cost_matrices[0]
        return CostMatrix(
            combined=np.array([[]]), components={},
            weights={"iou": 0.5, "appearance": 0.5},
            track_ids=[], detection_indices=[], stage=1,
        )

    def get_all_cost_matrices(self) -> List[CostMatrix]:
        """Return cost matrices for ALL stages."""
        return self._last_cost_matrices

    def get_assignments(self) -> AssignmentResult:
        if self._last_assignments:
            return self._last_assignments[0]
        return AssignmentResult(stage=1)

    def get_all_assignments(self) -> List[AssignmentResult]:
        """Return assignments for ALL stages."""
        return self._last_assignments

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        return self._lifecycle_events

    def get_cost_component_names(self) -> List[str]:
        return ["iou", "appearance"]

    def get_cost_weights(self) -> Dict[str, float]:
        return {"iou": 0.5, "appearance": 0.5}

    def get_assignment_stages(self) -> int:
        return 2

    def get_cmc_matrix(self) -> Optional[np.ndarray]:
        """Return the CMC affine transform matrix (BoT-SORT-specific)."""
        return getattr(self.tracker, '_last_cmc_matrix', None)
