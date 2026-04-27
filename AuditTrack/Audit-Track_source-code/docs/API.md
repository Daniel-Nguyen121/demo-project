# AuditTrack API Reference

This document covers the public API of the AuditTrack framework.

---

## Table of Contents

1. [AuditableTracker](#1-auditabletracker)
2. [AuditEngine](#2-auditengine)
3. [CostDecompositionEngine](#3-costdecompositionengine)
4. [AuditLogger](#4-auditlogger)
5. [FailureAttributor](#5-failureattributor)
6. [ExplanationGenerator](#6-explanationgenerator)
7. [OverheadProfiler](#7-overheadprofiler)
8. [Data Schemas](#8-data-schemas)

---

## 1. AuditableTracker

**Module:** `audittrack.core.base`

Abstract base class that every tracker adapter must implement. The adapter reads internal tracker state without modifying it.

### Abstract Methods

```python
class AuditableTracker(ABC):

    @abstractmethod
    def get_detections(self, frame_id: int) -> List[Detection]:
        """Return all detections for the current frame.

        Parameters
        ----------
        frame_id : int
            The current frame number.

        Returns
        -------
        List[Detection]
            All detections in the frame.
        """

    @abstractmethod
    def get_tracks(self) -> List[Track]:
        """Return all active tracks (confirmed + tentative + lost).

        Returns
        -------
        List[Track]
            All tracks currently maintained by the tracker.
        """

    @abstractmethod
    def get_cost_matrix(self) -> CostMatrix:
        """Return the ACTUAL cost matrix used for assignment.

        Must include per-component breakdown in components dict.

        Returns
        -------
        CostMatrix
            The cost matrix with full component information.
        """

    @abstractmethod
    def get_assignments(self) -> AssignmentResult:
        """Return matches + unmatched tracks + unmatched detections.

        Returns
        -------
        AssignmentResult
            Complete assignment result from the solver.
        """

    @abstractmethod
    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        """Return lifecycle events for the current frame.

        Returns
        -------
        List[LifecycleEvent]
            Events such as birth, death, confirm, re-identify, lost.
        """

    @abstractmethod
    def get_cost_component_names(self) -> List[str]:
        """Return names of cost components this tracker uses.

        Returns
        -------
        List[str]
            E.g., ["iou"] for SORT or ["iou", "appearance"] for DeepSORT.
        """

    @abstractmethod
    def get_cost_weights(self) -> Dict[str, float]:
        """Return weights applied to each cost component.

        Returns
        -------
        Dict[str, float]
            E.g., {"iou": 1.0} or {"iou": 0.5, "appearance": 0.35}.
        """

    @abstractmethod
    def get_assignment_stages(self) -> int:
        """Return number of assignment stages.

        Returns
        -------
        int
            1 for SORT/DeepSORT/OC-SORT, 2 for ByteTrack/BoT-SORT.
        """
```

---

## 2. AuditEngine

**Module:** `audittrack.engine`

Main orchestrator that wraps an AuditableTracker adapter and produces structured audit output.

### Constructor

```python
AuditEngine(
    tracker: AuditableTracker,
    logger: AuditLogger,
    cost_engine: Optional[CostDecompositionEngine] = None,
)
```

**Parameters:**
- `tracker` — An adapter implementing AuditableTracker
- `logger` — An AuditLogger instance for output
- `cost_engine` — Optional custom CostDecompositionEngine (defaults to standard base weights)

### Methods

```python
def start(self, config: Optional[Dict] = None) -> None:
    """Initialize the audit session and write the log header.

    Parameters
    ----------
    config : dict, optional
        Tracker configuration to record in the header.
    """

def audit_frame(self, frame_id: int) -> DecisionTrace:
    """Read tracker state for the current frame and produce a DecisionTrace.

    The tracker must have already processed this frame (predict + update).
    The engine only reads; it does not drive the tracker.

    Parameters
    ----------
    frame_id : int
        Current frame number.

    Returns
    -------
    DecisionTrace
        Complete audit record for this frame.
    """

def finish(self) -> None:
    """Finalize the audit session and write the log footer."""

def get_summary(self) -> Dict:
    """Return sequence-level summary statistics.

    Returns
    -------
    dict
        Keys: total_frames, total_matches, total_unmatched_tracks,
        total_unmatched_dets, dominant_component_distribution,
        mean_margin, std_margin, low_margin_fraction.
    """
```

### Attributes

- `frame_traces: List[DecisionTrace]` — Accumulated traces for all frames processed
- `effective_weights: Dict[str, float]` — Pre-computed effective weights for this tracker

---

## 3. CostDecompositionEngine

**Module:** `audittrack.core.cost`

Produces per-pair cost decompositions with capability-aware masking and renormalization.

### Constructor

```python
CostDecompositionEngine(
    base_weights: Optional[Dict[str, float]] = None,
)
```

**Parameters:**
- `base_weights` — Override base weights (default: `{"iou": 0.50, "appearance": 0.35, "confidence": 0.15}`)

### Methods

```python
def effective_weights(self, available_components: List[str]) -> Dict[str, float]:
    """Capability-aware masking + renormalization.

    Formula: w_k^T = w_k * 1[k in S_T] / Z_T

    Components not in base_weights get DEFAULT_NEW_COMPONENT_WEIGHT (0.10).

    Parameters
    ----------
    available_components : List[str]
        Component names this tracker supports.

    Returns
    -------
    Dict[str, float]
        Effective weights summing to 1.0.
    """

def decompose_frame(
    self,
    cost_matrix: CostMatrix,
    assignments: AssignmentResult,
    frame_id: int,
) -> StageTrace:
    """Produce a StageTrace containing one CostDecomposition per matched pair.

    Parameters
    ----------
    cost_matrix : CostMatrix
        The tracker's actual cost matrix with per-component breakdown.
    assignments : AssignmentResult
        Matches and unmatched from the solver.
    frame_id : int
        Current frame number.

    Returns
    -------
    StageTrace
        Complete audit trace for this assignment stage.
    """

def compute_margins(
    self,
    cost_matrix: CostMatrix,
    assignments: AssignmentResult,
) -> Dict[Tuple[int, int], Tuple[float, Optional[int], Optional[str]]]:
    """For each matched pair, compute margin = cost(second_best) - cost(this).

    Returns
    -------
    Dict
        Mapping (track_id, det_idx) -> (margin, second_best_id, second_best_type).
    """
```

### Module-Level Functions

```python
def compute_effective_weights(
    available_components: List[str],
    base_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    """Convenience wrapper for one-off weight computation."""
```

---

## 4. AuditLogger

**Module:** `audittrack.core.logger`

Writes structured JSONL audit logs at configurable verbosity levels.

### Constructor

```python
AuditLogger(
    log_dir: str,
    log_level: LogLevel,
    tracker_name: str,
    dataset: str = "",
    sequence: str = "",
    log_format: str = "jsonl",
    top_k: int = 3,
    margin_threshold: float = 0.1,
)
```

**Parameters:**
- `log_dir` — Root directory for audit logs
- `log_level` — `LogLevel.FULL`, `COMPACT`, `SUMMARY`, or `OFF`
- `tracker_name` — Tracker identifier (used in file path)
- `dataset` — Dataset name (used in file path)
- `sequence` — Sequence name (used in file path)
- `log_format` — Output format (currently only "jsonl")
- `top_k` — Number of most ambiguous matches to keep in COMPACT mode
- `margin_threshold` — Margins below this are labeled "ambiguous"

### Methods

```python
def open(self) -> None:
    """Open the log file for writing."""

def close(self) -> None:
    """Flush and close the output file."""

def log_header(self, config: Optional[Dict] = None) -> None:
    """Write header record with tracker config, framework version, timestamp."""

def log_frame(self, trace: DecisionTrace) -> None:
    """Write one JSONL line per frame. Apply log_level filtering."""

def log_footer(self, total_frames: int, total_matches: int,
               processing_time: float) -> None:
    """Write footer record with aggregate counts."""
```

### Context Manager

```python
with AuditLogger(...) as logger:
    logger.log_header(config)
    for trace in traces:
        logger.log_frame(trace)
    logger.log_footer(...)
```

### Output Path

```
{log_dir}/{tracker_name}/{dataset}/{sequence}/audit_{level}_{timestamp}.jsonl
```

---

## 5. FailureAttributor

**Module:** `audittrack.core.failure`

Classifies tracking errors into 11 root-cause categories.

### Constructor

```python
FailureAttributor(
    iou_threshold: float = 0.5,
    appearance_ambiguity_threshold: float = 0.1,
    occlusion_visibility_threshold: float = 0.3,
    margin_threshold: float = 0.05,
    innovation_multiplier: float = 3.0,
    boundary_margin_px: int = 20,
)
```

### Methods

```python
def classify_error(
    self,
    error: Dict,
    gt_annotations: Dict,
    detections: List[Detection],
    audit_log: Optional[Dict] = None,
    tracker_name: str = "",
    dataset: str = "",
    sequence: str = "",
) -> FailureRecord:
    """Classify a single tracking error into one of 11 categories.

    Parameters
    ----------
    error : dict
        Keys: 'frame_id', 'error_type' ("IDSW"|"FRAG"|"FP"|"FN"), 'track_id', 'gt_id'.
    gt_annotations : dict
        Keys: 'bbox', 'visibility', 'gt_bboxes', 'distractor_bboxes', 'matched_gt_ids'.
    detections : List[Detection]
        All detections in the frame.
    audit_log : dict, optional
        Audit data: 'decompositions', 'innovation', 'innovation_covariance',
        'margin', 'threshold', 'best_cost'.

    Returns
    -------
    FailureRecord
    """

def classify_idsw(self, error, gt, dets, audit) -> Tuple[str, float, str]:
    """Classify IDSW/FRAG error. Returns (cause, confidence, evidence)."""

def classify_false_positive(self, error, gt, dets) -> Tuple[str, float, str]:
    """Classify FP error. Returns (cause, confidence, evidence)."""

def classify_false_negative(self, error, gt, dets, audit) -> Tuple[str, float, str]:
    """Classify FN error. Returns (cause, confidence, evidence)."""

def validate_taxonomy(self, records: List[FailureRecord], n_folds: int = 5) -> float:
    """Logistic regression AUROC for cause-prediction. Target > 0.65.

    Returns
    -------
    float
        Mean AUROC across folds.
    """
```

---

## 6. ExplanationGenerator

**Module:** `audittrack.core.explain`

Produces human-readable text explanations from audit records.

### Methods

```python
def explain_match(self, decomp: CostDecomposition) -> str:
    """Explain a matched (track, detection) pair.

    Example:
        Track 7 matched detection 3 (cost=0.152). Dominant: iou (67.2%).
        Margin: 0.124. Breakdown: iou=0.102 (67%), appearance=0.050 (33%).
    """

def explain_unmatched_track(self, record: UnmatchedTrack) -> str:
    """Explain why a track was not matched.

    Example:
        Track 12 unmatched (reason: cost_above_threshold).
        Best candidate cost: 0.890 (threshold: 0.700)
    """

def explain_unmatched_detection(self, record: UnmatchedDetection) -> str:
    """Explain why a detection was not matched.

    Example:
        Detection 5 unmatched (reason: no_track_in_gate, confidence: 0.82).
        Action: new_track
    """

def explain_lifecycle_event(self, event: LifecycleEvent) -> str:
    """Explain a track lifecycle event.

    Example:
        Track 3: birth -- first detection at high confidence [confidence=0.95]
    """

def explain_failure(self, record: FailureRecord) -> str:
    """Explain a classified tracking error.

    Example:
        Frame 42: IDSW on track 7 (GT 12). Cause: occlusion (confidence: 0.90).
        Evidence: visibility=0.25 < 0.3
    """

def explain_frame(self, trace: DecisionTrace) -> str:
    """Produce a multi-line explanation for an entire frame."""

def summarize_sequence(self, traces: List[DecisionTrace]) -> Dict:
    """Aggregate statistics across a full sequence.

    Returns
    -------
    dict
        Keys: total_frames, total_matches, total_unmatched_tracks,
        total_unmatched_dets, dominant_component_distribution,
        mean_margin, std_margin, low_margin_fraction.
    """
```

---

## 7. OverheadProfiler

**Module:** `audittrack.profiling.overhead`

Per-component timing measurement for overhead analysis.

### Methods

```python
def start_frame(self) -> None:
    """Begin timing a new frame."""

def end_frame(self) -> None:
    """Finish timing the current frame."""

def start_component(self, name: str) -> None:
    """Start timing a named component (e.g., 'read_state', 'decompose', 'log')."""

def end_component(self, name: str) -> None:
    """Stop timing a named component."""

def frame_report(self) -> Dict[str, float]:
    """Return per-component timing for the current frame in ms."""

def summary(self) -> Dict:
    """Return aggregate timing: mean, std, p50, p95, p99 per component, FPS, overhead %."""
```

---

## 8. Data Schemas

**Module:** `audittrack.core.schemas`

All data containers are defined as Python dataclasses.

### Detection

```python
@dataclass
class Detection:
    detection_idx: int                                # 0-based index within frame
    bbox: Tuple[float, float, float, float]          # (x1, y1, x2, y2)
    confidence: float                                 # [0, 1]
    class_id: int = 0                                 # 0 for class-agnostic
    features: Optional[np.ndarray] = None             # appearance embedding
    feature_dim: Optional[int] = None                 # e.g., 128, 256, 512, 2048
```

### Track

```python
@dataclass
class Track:
    track_id: int                                     # unique persistent identity
    state: str = "confirmed"                          # "confirmed" | "tentative" | "lost"
    bbox: Tuple[float, float, float, float] = (0,0,0,0)
    predicted_bbox: Tuple[float, float, float, float] = (0,0,0,0)
    velocity: Optional[Tuple[float, float, float, float]] = None
    age: int = 0
    hits: int = 0
    time_since_update: int = 0
    features: Optional[np.ndarray] = None
    covariance: Optional[np.ndarray] = None
    innovation: Optional[np.ndarray] = None
    innovation_covariance: Optional[np.ndarray] = None
```

### CostMatrix

```python
@dataclass
class CostMatrix:
    combined: np.ndarray                              # (N_tracks, N_detections)
    components: Dict[str, np.ndarray]                 # name -> per-component cost
    weights: Dict[str, float]                         # name -> weight
    track_ids: List[int]                              # row ordering
    detection_indices: List[int]                      # column ordering
    stage: int = 1                                    # 1 (primary) or 2 (secondary)
    gating_mask: Optional[np.ndarray] = None          # boolean, True = gated out
    gating_reason: Optional[str] = None
```

### AssignmentResult

```python
@dataclass
class Match:
    track_id: int
    detection_idx: int
    cost: float
    rank: int = 1

@dataclass
class UnmatchedTrack:
    track_id: int
    reason: str = "cost_above_threshold"
    best_candidate_cost: Optional[float] = None
    best_candidate_det_idx: Optional[int] = None
    threshold: float = 0.0

@dataclass
class UnmatchedDetection:
    detection_idx: int
    reason: str = "no_track_in_gate"
    confidence: float = 0.0
    best_candidate_cost: Optional[float] = None
    best_candidate_track_id: Optional[int] = None
    action: str = "new_track"

@dataclass
class AssignmentResult:
    matches: List[Match]
    unmatched_tracks: List[UnmatchedTrack]
    unmatched_detections: List[UnmatchedDetection]
    stage: int = 1
    solver: str = "hungarian"
```

### LifecycleEvent

```python
@dataclass
class LifecycleEvent:
    event_type: str          # "birth" | "death" | "confirm" | "re-identify" | "lost"
    track_id: int
    frame_id: int
    timestamp: Optional[float] = None
    reason: str = ""
    metadata: Dict = field(default_factory=dict)
```

### CostDecomposition

```python
@dataclass
class CostDecomposition:
    track_id: int
    detection_idx: int
    frame_id: int = 0
    stage: int = 1
    component_costs: Dict[str, float]
    component_weights: Dict[str, float]
    weighted_costs: Dict[str, float]
    final_cost: float = 0.0
    gated: bool = False
    dominant_component: str = ""
    dominant_fraction: float = 0.0
    decision: str = ""                  # "matched" | "unmatched_track" | "unmatched_detection"
    margin: float = 0.0
    second_best_id: Optional[int] = None
    second_best_type: Optional[str] = None
```

### DecisionTrace / StageTrace

```python
@dataclass
class StageTrace:
    stage: int
    num_candidates: int = 0
    matches: List[CostDecomposition]
    unmatched_tracks: List[UnmatchedTrack]
    unmatched_detections: List[UnmatchedDetection]
    cost_matrix_snapshot: Optional[np.ndarray] = None

@dataclass
class DecisionTrace:
    frame_id: int
    timestamp: float = 0.0
    tracker_name: str = ""
    num_detections: int = 0
    num_tracks: int = 0
    num_confirmed_tracks: int = 0
    num_tentative_tracks: int = 0
    num_lost_tracks: int = 0
    stages: List[StageTrace]
    births: List[LifecycleEvent]
    deaths: List[LifecycleEvent]
    confirmations: List[LifecycleEvent]
    audit_overhead_ms: float = 0.0
    total_tracker_ms: float = 0.0
```

### FailureRecord

```python
@dataclass
class FailureRecord:
    frame_id: int
    error_type: str            # "IDSW" | "FRAG" | "FP" | "FN"
    track_id: int
    gt_id: int
    cause: str                 # one of FAILURE_CAUSES
    confidence: float = 0.0
    evidence: str = ""
    tracker_name: str = ""
    dataset: str = ""
    sequence: str = ""
```

### Enumerations

```python
class LogLevel(Enum):
    FULL = "full"
    COMPACT = "compact"
    SUMMARY = "summary"
    OFF = "off"

class FailureCategory(Enum):
    DETECTION_MISS = auto()
    APPEARANCE_AMBIGUITY = auto()
    OCCLUSION = auto()
    THRESHOLD_MISMATCH = auto()
    MOTION_SURPRISE = auto()
    CONFIDENCE_DROP = auto()
    DETECTOR_HALLUCINATION = auto()
    DOUBLE_DETECTION = auto()
    BACKGROUND_CONFUSION = auto()
    DETECTOR_FN = auto()
    ASSOCIATION_FN = auto()

FAILURE_CAUSES: List[str] = [
    "detection_miss", "appearance_ambiguity", "occlusion",
    "threshold_mismatch", "motion_surprise", "confidence_drop",
    "detector_hallucination", "double_detection", "background_confusion",
    "detector_fn", "association_fn",
]
```
