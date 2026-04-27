"""
AuditTrack data schemas.

All dataclasses and enumerations used throughout the framework.
This module is a leaf dependency — it imports nothing from audittrack.
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Dict, Optional, Tuple
import numpy as np


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class LogLevel(Enum):
    """Logging verbosity level."""
    FULL = "full"
    COMPACT = "compact"
    SUMMARY = "summary"
    OFF = "off"


class FailureCategory(Enum):
    """11-category failure taxonomy."""
    # ID Switch / Fragmentation causes (6)
    DETECTION_MISS = auto()
    APPEARANCE_AMBIGUITY = auto()
    OCCLUSION = auto()
    THRESHOLD_MISMATCH = auto()
    MOTION_SURPRISE = auto()
    CONFIDENCE_DROP = auto()
    # False Positive causes (3)
    DETECTOR_HALLUCINATION = auto()
    DOUBLE_DETECTION = auto()
    BACKGROUND_CONFUSION = auto()
    # False Negative causes (2)
    DETECTOR_FN = auto()
    ASSOCIATION_FN = auto()


# Ordered list of failure cause names (for CSV / indexing)
FAILURE_CAUSES: List[str] = [
    "detection_miss",
    "appearance_ambiguity",
    "occlusion",
    "threshold_mismatch",
    "motion_surprise",
    "confidence_drop",
    "detector_hallucination",
    "double_detection",
    "background_confusion",
    "detector_fn",
    "association_fn",
]


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

@dataclass
class Detection:
    """A single detection produced by the object detector."""
    detection_idx: int                                    # 0-based index within frame
    bbox: Tuple[float, float, float, float]              # (x1, y1, x2, y2)
    confidence: float                                     # [0, 1]
    class_id: int = 0                                     # 0 for class-agnostic
    features: Optional[np.ndarray] = None                 # appearance embedding
    feature_dim: Optional[int] = None                     # e.g., 128, 256, 512, 2048


# ---------------------------------------------------------------------------
# Track
# ---------------------------------------------------------------------------

@dataclass
class Track:
    """A single active track maintained by the tracker."""
    track_id: int                                         # unique persistent identity
    state: str = "confirmed"                              # "confirmed" | "tentative" | "lost"
    bbox: Tuple[float, float, float, float] = (0, 0, 0, 0)
    predicted_bbox: Tuple[float, float, float, float] = (0, 0, 0, 0)
    velocity: Optional[Tuple[float, float, float, float]] = None  # (dx, dy, da, dh)
    age: int = 0                                          # frames since creation
    hits: int = 0                                         # total successful matches
    time_since_update: int = 0                            # frames since last match
    features: Optional[np.ndarray] = None                 # track appearance features
    covariance: Optional[np.ndarray] = None               # KF state covariance P
    innovation: Optional[np.ndarray] = None               # measurement - prediction
    innovation_covariance: Optional[np.ndarray] = None    # innovation covariance S


# ---------------------------------------------------------------------------
# Cost Matrix
# ---------------------------------------------------------------------------

@dataclass
class CostMatrix:
    """
    The cost matrix used for assignment, with full component breakdown.

    CRITICAL: This is the ACTUAL matrix the tracker computed.
    The audit layer reads it, not reconstructs it.
    """
    combined: np.ndarray                                  # (N_tracks, N_detections) final cost
    components: Dict[str, np.ndarray]                     # name -> per-component cost matrix
    weights: Dict[str, float]                             # name -> weight
    track_ids: List[int]                                  # row ordering
    detection_indices: List[int]                          # column ordering
    stage: int = 1                                        # 1 (primary) or 2 (secondary)
    gating_mask: Optional[np.ndarray] = None              # boolean, True = gated out
    gating_reason: Optional[str] = None                   # e.g., "mahalanobis > chi2"


# ---------------------------------------------------------------------------
# Assignment Result
# ---------------------------------------------------------------------------

@dataclass
class Match:
    """A single matched (track, detection) pair."""
    track_id: int
    detection_idx: int
    cost: float
    rank: int = 1                                         # solver's choice rank


@dataclass
class UnmatchedTrack:
    """A track that was not matched in this frame."""
    track_id: int
    reason: str = "cost_above_threshold"                  # "no_candidate_in_gate" | "cost_above_threshold" | "preempted"
    best_candidate_cost: Optional[float] = None
    best_candidate_det_idx: Optional[int] = None
    threshold: float = 0.0


@dataclass
class UnmatchedDetection:
    """A detection that was not matched to any track."""
    detection_idx: int
    reason: str = "no_track_in_gate"                      # "no_track_in_gate" | "cost_above_threshold" | "below_conf_threshold"
    confidence: float = 0.0
    best_candidate_cost: Optional[float] = None
    best_candidate_track_id: Optional[int] = None
    action: str = "new_track"                             # "new_track" | "discarded" | "deferred_to_stage2"


@dataclass
class AssignmentResult:
    """Complete result of the assignment step."""
    matches: List[Match] = field(default_factory=list)
    unmatched_tracks: List[UnmatchedTrack] = field(default_factory=list)
    unmatched_detections: List[UnmatchedDetection] = field(default_factory=list)
    stage: int = 1
    solver: str = "hungarian"                             # "hungarian" | "greedy" | "cascade"


# ---------------------------------------------------------------------------
# Lifecycle Events
# ---------------------------------------------------------------------------

@dataclass
class LifecycleEvent:
    """Track lifecycle event (birth, death, confirmation, re-identification, lost)."""
    event_type: str          # "birth" | "death" | "confirm" | "re-identify" | "lost"
    track_id: int
    frame_id: int
    timestamp: Optional[float] = None
    reason: str = ""
    metadata: Dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Cost Decomposition
# ---------------------------------------------------------------------------

@dataclass
class CostDecomposition:
    """Per-pair cost decomposition produced by the audit engine."""
    track_id: int
    detection_idx: int
    frame_id: int = 0
    stage: int = 1

    component_costs: Dict[str, float] = field(default_factory=dict)
    component_weights: Dict[str, float] = field(default_factory=dict)
    weighted_costs: Dict[str, float] = field(default_factory=dict)

    final_cost: float = 0.0
    gated: bool = False

    dominant_component: str = ""
    dominant_fraction: float = 0.0

    decision: str = ""                      # "matched" | "unmatched_track" | "unmatched_detection"
    margin: float = 0.0
    second_best_id: Optional[int] = None
    second_best_type: Optional[str] = None  # "track" | "detection"


# ---------------------------------------------------------------------------
# Decision / Stage Trace
# ---------------------------------------------------------------------------

@dataclass
class StageTrace:
    """Audit trace for a single assignment stage."""
    stage: int
    num_candidates: int = 0
    matches: List[CostDecomposition] = field(default_factory=list)
    unmatched_tracks: List[UnmatchedTrack] = field(default_factory=list)
    unmatched_detections: List[UnmatchedDetection] = field(default_factory=list)
    cost_matrix_snapshot: Optional[np.ndarray] = None     # full level only


@dataclass
class DecisionTrace:
    """Per-frame complete decision record."""
    frame_id: int
    timestamp: float = 0.0
    tracker_name: str = ""

    num_detections: int = 0
    num_tracks: int = 0
    num_confirmed_tracks: int = 0
    num_tentative_tracks: int = 0
    num_lost_tracks: int = 0

    stages: List[StageTrace] = field(default_factory=list)

    births: List[LifecycleEvent] = field(default_factory=list)
    deaths: List[LifecycleEvent] = field(default_factory=list)
    confirmations: List[LifecycleEvent] = field(default_factory=list)

    audit_overhead_ms: float = 0.0
    total_tracker_ms: float = 0.0
    # domain_context: typed `object` (not FrameDomainContext) intentionally to avoid
    # circular imports: core/schemas.py must not import from domain/schemas.py.
    # At runtime this field holds a FrameDomainContext instance or None.
    # Use `from audittrack.domain.schemas import FrameDomainContext` and cast at
    # call sites. A TYPE_CHECKING guard or Protocol would be the ideal solution;
    # `object` is used here as a necessary architectural concession.
    domain_context: object = None  # FrameDomainContext or None; populated by DomainContextExtractor


# ---------------------------------------------------------------------------
# Failure Record
# ---------------------------------------------------------------------------

@dataclass
class FailureRecord:
    """A single classified tracking error."""
    frame_id: int
    error_type: str            # "IDSW" | "FRAG" | "FP" | "FN"
    track_id: int
    gt_id: int
    cause: str                 # one of FAILURE_CAUSES
    confidence: float = 0.0    # classification confidence
    evidence: str = ""         # human-readable evidence string
    tracker_name: str = ""
    dataset: str = ""
    sequence: str = ""
    # domain_context: typed `object` (not FrameDomainContext) intentionally to avoid
    # circular imports: core/schemas.py must not import from domain/schemas.py.
    # At runtime this field holds a FrameDomainContext instance or None.
    # Propagated from FailureAttributor.classify_error(domain_context=...) parameter.
    domain_context: object = None  # FrameDomainContext snapshot at time of failure; propagated from DecisionTrace
