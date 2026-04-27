"""
ByteTrack Adapter — wraps ifzhang/ByteTrack for auditing.

Cost components: {iou}
Assignment stages: 2 (high-conf + low-conf)
Strategy: Post-step reading

ByteTrack's defining feature is two-stage association:
  Stage 1: high-confidence detections matched to all tracks via IoU
  Stage 2: low-confidence detections matched to remaining unmatched tracks via IoU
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
# Try to import the real ByteTrack library
# ---------------------------------------------------------------------------

try:
    from byte_tracker import BYTETracker as _RealBYTETracker
    _HAS_BYTETRACK = True
except ImportError:
    try:
        from yolox.tracker.byte_tracker import BYTETracker as _RealBYTETracker
        _HAS_BYTETRACK = True
    except ImportError:
        _HAS_BYTETRACK = False


# ---------------------------------------------------------------------------
# Mock tracker for testing without the real library
# ---------------------------------------------------------------------------

class _MockSTrack:
    """Minimal mock of ByteTrack's STrack."""
    _next_id = 1

    def __init__(self, tlbr, score=0.9, is_activated=True):
        self.track_id = _MockSTrack._next_id
        _MockSTrack._next_id += 1
        self._tlbr = np.array(tlbr, dtype=np.float64)
        self.score = score
        self.is_activated = is_activated
        self.tracklet_len = 1
        self.start_frame = 0
        self.frame_id = 0
        self.time_since_update = 0

    @property
    def tlbr(self):
        return self._tlbr

    @property
    def tlwh(self):
        x1, y1, x2, y2 = self._tlbr
        return np.array([x1, y1, x2 - x1, y2 - y1])


class MockBYTETracker:
    """
    Mock BYTETracker that simulates the two-stage association interface.
    Used when the real ByteTrack library is not installed.
    """

    def __init__(self, track_thresh=0.5, track_buffer=30, match_thresh=0.8,
                 frame_rate=30):
        self.track_thresh = track_thresh
        self.track_buffer = track_buffer
        self.match_thresh = match_thresh
        self.frame_rate = frame_rate

        self.tracked_stracks: List[_MockSTrack] = []
        self.lost_stracks: List[_MockSTrack] = []
        self.removed_stracks: List[_MockSTrack] = []
        self.frame_id = 0

        # Audit hook data (populated by adapter)
        self._last_iou_s1: Optional[np.ndarray] = None
        self._last_iou_s2: Optional[np.ndarray] = None
        self._last_matches_s1: List = []
        self._last_matches_s2: List = []
        self._last_unmatched_trk_s1: List = []
        self._last_unmatched_det_s1: List = []
        self._last_unmatched_trk_s2: List = []
        self._last_unmatched_det_s2: List = []
        self._last_high_dets: np.ndarray = np.array([])
        self._last_low_dets: np.ndarray = np.array([])

    def update(self, detections: np.ndarray) -> np.ndarray:
        """Simplified update mirroring ByteTrack's two-stage logic."""
        self.frame_id += 1

        if len(detections) == 0:
            return np.array([])

        scores = detections[:, 4] if detections.shape[1] > 4 else np.ones(len(detections))

        # Split into high and low confidence
        high_mask = scores >= self.track_thresh
        low_mask = (~high_mask) & (scores >= 0.1)

        high_dets = detections[high_mask]
        low_dets = detections[low_mask]
        self._last_high_dets = high_dets
        self._last_low_dets = low_dets

        prev_ids = {t.track_id for t in self.tracked_stracks}

        # Stage 1: high-conf dets vs all tracked
        if len(self.tracked_stracks) > 0 and len(high_dets) > 0:
            trk_bboxes = np.array([t.tlbr for t in self.tracked_stracks])
            det_bboxes = high_dets[:, :4]
            iou_mat = iou_batch(trk_bboxes, det_bboxes)
            self._last_iou_s1 = 1.0 - iou_mat

            matches_s1, u_trk_s1, u_det_s1 = self._linear_assign(
                1.0 - iou_mat, self.match_thresh
            )
            self._last_matches_s1 = matches_s1
            self._last_unmatched_trk_s1 = u_trk_s1
            self._last_unmatched_det_s1 = u_det_s1
        else:
            self._last_iou_s1 = None
            matches_s1 = []
            u_trk_s1 = list(range(len(self.tracked_stracks)))
            u_det_s1 = list(range(len(high_dets)))
            self._last_matches_s1 = matches_s1
            self._last_unmatched_trk_s1 = u_trk_s1
            self._last_unmatched_det_s1 = u_det_s1

        # Stage 2: low-conf dets vs unmatched tracks from stage 1
        r_stracks = [self.tracked_stracks[i] for i in u_trk_s1] if u_trk_s1 else []
        if len(r_stracks) > 0 and len(low_dets) > 0:
            trk_bboxes2 = np.array([t.tlbr for t in r_stracks])
            det_bboxes2 = low_dets[:, :4]
            iou_mat2 = iou_batch(trk_bboxes2, det_bboxes2)
            self._last_iou_s2 = 1.0 - iou_mat2

            matches_s2, u_trk_s2, u_det_s2 = self._linear_assign(
                1.0 - iou_mat2, self.match_thresh
            )
            self._last_matches_s2 = matches_s2
            self._last_unmatched_trk_s2 = u_trk_s2
            self._last_unmatched_det_s2 = u_det_s2
        else:
            self._last_iou_s2 = None
            matches_s2 = []
            self._last_matches_s2 = matches_s2
            self._last_unmatched_trk_s2 = list(range(len(r_stracks)))
            self._last_unmatched_det_s2 = list(range(len(low_dets)))

        # Update matched tracks (simplified)
        for m in matches_s1:
            trk = self.tracked_stracks[m[0]]
            trk._tlbr = high_dets[m[1], :4].copy()
            trk.frame_id = self.frame_id
            trk.tracklet_len += 1

        # Create new tracks from unmatched high-conf dets
        for d_idx in u_det_s1:
            det = high_dets[d_idx]
            new_trk = _MockSTrack(det[:4], score=float(det[4]) if len(det) > 4 else 1.0)
            new_trk.start_frame = self.frame_id
            new_trk.frame_id = self.frame_id
            self.tracked_stracks.append(new_trk)

        # Build output
        outputs = []
        for t in self.tracked_stracks:
            if t.is_activated:
                outputs.append([*t.tlbr, t.track_id])
        return np.array(outputs) if outputs else np.array([])

    @staticmethod
    def _linear_assign(cost_matrix, thresh):
        """Simple greedy assignment for mock."""
        from scipy.optimize import linear_sum_assignment
        if cost_matrix.size == 0:
            return [], list(range(cost_matrix.shape[0])), list(range(cost_matrix.shape[1]))
        row_ind, col_ind = linear_sum_assignment(cost_matrix)
        matches = []
        u_trk = list(range(cost_matrix.shape[0]))
        u_det = list(range(cost_matrix.shape[1]))
        for r, c in zip(row_ind, col_ind):
            if cost_matrix[r, c] <= thresh:
                matches.append((r, c))
                if r in u_trk:
                    u_trk.remove(r)
                if c in u_det:
                    u_det.remove(c)
        return matches, u_trk, u_det


# ---------------------------------------------------------------------------
# ByteTrack Adapter
# ---------------------------------------------------------------------------

class ByteTrackAdapter(AuditableTracker):
    """
    Adapter for ByteTrack (ifzhang/ByteTrack).

    Reads internal state from ByteTrack's BYTETracker after frame processing.
    Exposes BOTH assignment stages separately for audit.

    Usage::

        from yolox.tracker.byte_tracker import BYTETracker
        tracker = BYTETracker(args)
        adapter = ByteTrackAdapter(tracker)
    """

    def __init__(self, tracker=None, track_thresh: float = 0.5,
                 match_thresh: float = 0.8):
        if tracker is None:
            tracker = MockBYTETracker(
                track_thresh=track_thresh, match_thresh=match_thresh
            )
        self.tracker = tracker
        self.track_thresh = track_thresh
        self.match_thresh = match_thresh

        self._last_detections: List[Detection] = []
        self._last_tracks: List[Track] = []
        self._last_cost_matrices: List[CostMatrix] = []
        self._last_assignments: List[AssignmentResult] = []
        self._lifecycle_events: List[LifecycleEvent] = []

    def process_frame(self, frame_id: int, detections: np.ndarray) -> np.ndarray:
        """
        Run ByteTrack update and capture audit data for both stages.

        Parameters
        ----------
        frame_id : int
            Current frame number.
        detections : np.ndarray, shape (N, 5+)
            Detections as [x1, y1, x2, y2, confidence, ...].

        Returns
        -------
        np.ndarray
            Tracker output.
        """
        # Store raw detections
        self._last_detections = []
        for i, det in enumerate(detections):
            self._last_detections.append(Detection(
                detection_idx=i,
                bbox=tuple(det[:4]),
                confidence=float(det[4]) if len(det) > 4 else 1.0,
            ))

        # Capture pre-update state
        prev_ids = set()
        if hasattr(self.tracker, 'tracked_stracks'):
            prev_ids = {t.track_id for t in self.tracker.tracked_stracks
                        if hasattr(t, 'track_id')}

        # Run tracker update
        result = self.tracker.update(detections)

        # Capture post-update state
        self._read_tracks()
        self._capture_cost_matrices()
        self._capture_assignments()
        self._detect_lifecycle_events(frame_id, prev_ids)

        return result

    def _read_tracks(self) -> None:
        """Read current track state from ByteTrack."""
        self._last_tracks = []
        track_lists = []
        if hasattr(self.tracker, 'tracked_stracks'):
            track_lists.append(('confirmed', self.tracker.tracked_stracks))
        if hasattr(self.tracker, 'lost_stracks'):
            track_lists.append(('lost', self.tracker.lost_stracks))

        for state, strack_list in track_lists:
            for t in strack_list:
                bbox = tuple(t.tlbr) if hasattr(t, 'tlbr') else (0, 0, 0, 0)
                self._last_tracks.append(Track(
                    track_id=t.track_id if hasattr(t, 'track_id') else 0,
                    state=state,
                    bbox=bbox,
                    predicted_bbox=bbox,
                    age=(t.frame_id - t.start_frame) if hasattr(t, 'frame_id') and hasattr(t, 'start_frame') else 0,
                    hits=t.tracklet_len if hasattr(t, 'tracklet_len') else 0,
                    time_since_update=t.time_since_update if hasattr(t, 'time_since_update') else 0,
                ))

    def _capture_cost_matrices(self) -> None:
        """Capture IoU cost matrices for both stages."""
        self._last_cost_matrices = []

        # Stage 1: high-conf cost matrix
        if hasattr(self.tracker, '_last_iou_s1') and self.tracker._last_iou_s1 is not None:
            cost_s1 = self.tracker._last_iou_s1
            trk_ids = [t.track_id for t in self.tracker.tracked_stracks]
            n_trk = cost_s1.shape[0]
            self._last_cost_matrices.append(CostMatrix(
                combined=cost_s1,
                components={"iou": cost_s1.copy()},
                weights={"iou": 1.0},
                track_ids=trk_ids[:n_trk],
                detection_indices=list(range(cost_s1.shape[1])),
                stage=1,
            ))

        # Stage 2: low-conf cost matrix
        if hasattr(self.tracker, '_last_iou_s2') and self.tracker._last_iou_s2 is not None:
            cost_s2 = self.tracker._last_iou_s2
            # Stage 2 tracks are the unmatched tracks from stage 1
            u_trk_s1 = getattr(self.tracker, '_last_unmatched_trk_s1', [])
            trk_ids_s2 = []
            if hasattr(self.tracker, 'tracked_stracks'):
                for idx in u_trk_s1:
                    if idx < len(self.tracker.tracked_stracks):
                        trk_ids_s2.append(self.tracker.tracked_stracks[idx].track_id)
            self._last_cost_matrices.append(CostMatrix(
                combined=cost_s2,
                components={"iou": cost_s2.copy()},
                weights={"iou": 1.0},
                track_ids=trk_ids_s2,
                detection_indices=list(range(cost_s2.shape[1])),
                stage=2,
            ))

    def _capture_assignments(self) -> None:
        """Capture assignment results for both stages."""
        self._last_assignments = []

        # Stage 1
        matches_s1 = getattr(self.tracker, '_last_matches_s1', [])
        u_trk_s1 = getattr(self.tracker, '_last_unmatched_trk_s1', [])
        u_det_s1 = getattr(self.tracker, '_last_unmatched_det_s1', [])

        s1_matches = []
        trk_ids_all = [t.track_id for t in self.tracker.tracked_stracks] if hasattr(self.tracker, 'tracked_stracks') else []
        for m in matches_s1:
            r, c = m[0], m[1]
            tid = trk_ids_all[r] if r < len(trk_ids_all) else r
            cost_val = 0.0
            if hasattr(self.tracker, '_last_iou_s1') and self.tracker._last_iou_s1 is not None:
                cost_val = float(self.tracker._last_iou_s1[r, c])
            s1_matches.append(Match(track_id=tid, detection_idx=c, cost=cost_val))

        s1_um_trk = [UnmatchedTrack(
            track_id=trk_ids_all[i] if i < len(trk_ids_all) else i,
            reason="cost_above_threshold",
        ) for i in u_trk_s1]

        s1_um_det = [UnmatchedDetection(
            detection_idx=i,
            reason="no_track_in_gate",
            action="deferred_to_stage2" if i < len(getattr(self.tracker, '_last_low_dets', [])) else "new_track",
        ) for i in u_det_s1]

        self._last_assignments.append(AssignmentResult(
            matches=s1_matches,
            unmatched_tracks=s1_um_trk,
            unmatched_detections=s1_um_det,
            stage=1,
            solver="hungarian",
        ))

        # Stage 2
        matches_s2 = getattr(self.tracker, '_last_matches_s2', [])
        u_trk_s2 = getattr(self.tracker, '_last_unmatched_trk_s2', [])
        u_det_s2 = getattr(self.tracker, '_last_unmatched_det_s2', [])

        s2_matches = []
        for m in matches_s2:
            r, c = m[0], m[1]
            tid = 0
            if u_trk_s1 and r < len(u_trk_s1):
                orig_idx = u_trk_s1[r]
                tid = trk_ids_all[orig_idx] if orig_idx < len(trk_ids_all) else orig_idx
            cost_val = 0.0
            if hasattr(self.tracker, '_last_iou_s2') and self.tracker._last_iou_s2 is not None:
                cost_val = float(self.tracker._last_iou_s2[r, c])
            s2_matches.append(Match(track_id=tid, detection_idx=c, cost=cost_val))

        self._last_assignments.append(AssignmentResult(
            matches=s2_matches,
            unmatched_tracks=[UnmatchedTrack(track_id=i) for i in u_trk_s2],
            unmatched_detections=[UnmatchedDetection(detection_idx=i) for i in u_det_s2],
            stage=2,
            solver="hungarian",
        ))

    def _detect_lifecycle_events(self, frame_id: int, prev_ids: set) -> None:
        """Detect track births and deaths."""
        self._lifecycle_events = []
        current_ids = set()
        if hasattr(self.tracker, 'tracked_stracks'):
            current_ids = {t.track_id for t in self.tracker.tracked_stracks
                          if hasattr(t, 'track_id')}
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
        """Return Stage 1 cost matrix (primary). Use get_all_cost_matrices() for both."""
        if self._last_cost_matrices:
            return self._last_cost_matrices[0]
        return CostMatrix(
            combined=np.array([[]]),
            components={},
            weights={"iou": 1.0},
            track_ids=[], detection_indices=[], stage=1,
        )

    def get_all_cost_matrices(self) -> List[CostMatrix]:
        """Return cost matrices for ALL stages (ByteTrack-specific)."""
        return self._last_cost_matrices

    def get_assignments(self) -> AssignmentResult:
        """Return Stage 1 assignments. Use get_all_assignments() for both."""
        if self._last_assignments:
            return self._last_assignments[0]
        return AssignmentResult(stage=1)

    def get_all_assignments(self) -> List[AssignmentResult]:
        """Return assignment results for ALL stages (ByteTrack-specific)."""
        return self._last_assignments

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        return self._lifecycle_events

    def get_cost_component_names(self) -> List[str]:
        return ["iou"]

    def get_cost_weights(self) -> Dict[str, float]:
        return {"iou": 1.0}

    def get_assignment_stages(self) -> int:
        return 2
