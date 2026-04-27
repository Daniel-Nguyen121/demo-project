# AuditTrack Implementation Specification

**Extracted from:** AUDITTRACK_FRAMEWORK_DESIGN.md, AUDIT_ABSTRACTION_LAYER.md, TRACKER_ADAPTER_INTERFACE.md, AUDIT_OUTPUT_SPEC.md, WEIGHTING_FORMULAS.md
**Date:** 2026-04-23
**Version:** 1.0

---

## 1. Python Dependencies

### Required (core)
```
numpy>=1.24
scipy>=1.10
lap>=0.4.0            # Linear assignment (Hungarian); fallback: scipy.optimize.linear_sum_assignment
filterpy>=1.4.5       # Kalman filter (used in SORT/OC-SORT)
pyyaml>=6.0           # Config files
pandas>=2.0           # Failure attribution CSV, analysis
matplotlib>=3.7       # Visualization
seaborn>=0.12         # Heatmaps, violin plots
scikit-learn>=1.2     # Logistic regression for cause-prediction AUROC
```

### Required (tracker dependencies)
```
opencv-python>=4.7    # Video I/O, ECC computation, optical flow
```

### Optional (experiment-time)
```
torch>=2.0            # Detector (YOLOX), ReID model
torchvision>=0.15     # Image transforms
onnxruntime>=1.14     # ONNX inference alternative
tensorrt>=8.6         # TensorRT INT8 for edge deployment (Jetson)
```

### Dev/Test
```
pytest>=7.0
pytest-cov>=4.0
```

### Minimum Python Version
```
python >= 3.9
```

---

## 2. Data Schemas (src/audittrack/core/schemas.py)

### 2.1 Detection
```python
@dataclass
class Detection:
    detection_idx: int                                    # 0-based index within frame
    bbox: Tuple[float, float, float, float]              # (x1, y1, x2, y2)
    confidence: float                                     # [0, 1]
    class_id: int                                         # 0 for class-agnostic
    features: Optional[np.ndarray] = None                 # appearance embedding
    feature_dim: Optional[int] = None                     # e.g., 128, 256, 512, 2048
```

### 2.2 Track
```python
@dataclass
class Track:
    track_id: int                                         # unique persistent identity
    state: str                                            # "confirmed" | "tentative" | "lost"
    bbox: Tuple[float, float, float, float]              # current estimated bbox
    predicted_bbox: Tuple[float, float, float, float]    # KF prediction before update
    velocity: Optional[Tuple[float, float, float, float]] = None  # (dx, dy, da, dh)
    age: int = 0                                          # frames since creation
    hits: int = 0                                         # total successful matches
    time_since_update: int = 0                            # frames since last match
    features: Optional[np.ndarray] = None                 # track appearance features
    covariance: Optional[np.ndarray] = None               # KF state covariance P
    innovation: Optional[np.ndarray] = None               # measurement - prediction
    innovation_covariance: Optional[np.ndarray] = None    # innovation covariance S
```

### 2.3 CostMatrix
```python
@dataclass
class CostMatrix:
    combined: np.ndarray                                  # (N_tracks, N_detections) final cost
    components: Dict[str, np.ndarray]                     # name -> per-component cost matrix
    weights: Dict[str, float]                             # name -> weight
    track_ids: List[int]                                  # row ordering
    detection_indices: List[int]                          # column ordering
    stage: int                                            # 1 (primary) or 2 (secondary)
    gating_mask: Optional[np.ndarray] = None              # boolean, True = gated out
    gating_reason: Optional[str] = None                   # e.g., "mahalanobis > chi2"
```

### 2.4 Assignment Result
```python
@dataclass
class Match:
    track_id: int
    detection_idx: int
    cost: float
    rank: int                                             # solver's choice rank for this track

@dataclass
class UnmatchedTrack:
    track_id: int
    reason: str                                           # "no_candidate_in_gate" | "cost_above_threshold" | "preempted"
    best_candidate_cost: Optional[float] = None
    best_candidate_det_idx: Optional[int] = None
    threshold: float = 0.0

@dataclass
class UnmatchedDetection:
    detection_idx: int
    reason: str                                           # "no_track_in_gate" | "cost_above_threshold" | "below_conf_threshold"
    confidence: float = 0.0
    best_candidate_cost: Optional[float] = None
    best_candidate_track_id: Optional[int] = None
    action: str = "new_track"                             # "new_track" | "discarded" | "deferred_to_stage2"

@dataclass
class AssignmentResult:
    matches: List[Match]
    unmatched_tracks: List[UnmatchedTrack]
    unmatched_detections: List[UnmatchedDetection]
    stage: int
    solver: str = "hungarian"                             # "hungarian" | "greedy" | "cascade"
```

### 2.5 LifecycleEvent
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

### 2.6 Enumerations
```python
class LogLevel(Enum):
    FULL = "full"
    COMPACT = "compact"
    SUMMARY = "summary"
    OFF = "off"

FAILURE_CAUSES = [
    # ID Switch / Fragmentation causes (6)
    "detection_miss",
    "appearance_ambiguity",
    "occlusion",
    "threshold_mismatch",
    "motion_surprise",
    "confidence_drop",
    # False Positive causes (3)
    "detector_hallucination",
    "double_detection",
    "background_confusion",
    # False Negative causes (2)
    "detector_fn",
    "association_fn",
]
```

---

## 3. Abstract Interface (src/audittrack/core/base.py)

### 3.1 AuditableTracker Protocol
```python
from abc import ABC, abstractmethod

class AuditableTracker(ABC):
    """Abstract interface for any SORT-family tracker to be auditable."""

    @abstractmethod
    def get_detections(self, frame_id: int) -> List[Detection]:
        """Return all detections for the current frame."""
        ...

    @abstractmethod
    def get_tracks(self) -> List[Track]:
        """Return all active tracks (confirmed + tentative + lost)."""
        ...

    @abstractmethod
    def get_cost_matrix(self) -> CostMatrix:
        """Return the ACTUAL cost matrix used for assignment (not reconstructed)."""
        ...

    @abstractmethod
    def get_assignments(self) -> AssignmentResult:
        """Return matches + unmatched tracks + unmatched detections."""
        ...

    @abstractmethod
    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        """Return lifecycle events for the current frame."""
        ...

    @abstractmethod
    def get_cost_component_names(self) -> List[str]:
        """Return names of cost components (e.g., ['iou'] or ['iou', 'appearance'])."""
        ...

    @abstractmethod
    def get_cost_weights(self) -> Dict[str, float]:
        """Return actual weights per component (e.g., {'iou': 0.5, 'appearance': 0.35})."""
        ...

    @abstractmethod
    def get_assignment_stages(self) -> int:
        """Return number of assignment stages (1 for SORT/DeepSORT, 2 for ByteTrack)."""
        ...
```

---

## 4. Cost Decomposition Engine (src/audittrack/core/cost.py)

### 4.1 CostDecomposition Dataclass
```python
@dataclass
class CostDecomposition:
    track_id: int
    detection_idx: int
    frame_id: int
    stage: int

    component_costs: Dict[str, float]       # raw cost per component
    component_weights: Dict[str, float]     # effective weight per component
    weighted_costs: Dict[str, float]        # component_costs[k] * component_weights[k]

    final_cost: float                       # sum of weighted_costs
    gated: bool = False

    dominant_component: str = ""
    dominant_fraction: float = 0.0

    decision: str = ""                      # "matched" | "unmatched_track" | "unmatched_detection"
    margin: float = 0.0
    second_best_id: Optional[int] = None
    second_best_type: Optional[str] = None  # "track" | "detection"
```

### 4.2 CostDecompositionEngine
```python
class CostDecompositionEngine:
    BASE_WEIGHTS = {"iou": 0.50, "appearance": 0.35, "confidence": 0.15}

    def __init__(self, base_weights: Optional[Dict[str, float]] = None):
        ...

    def effective_weights(self, available_components: List[str]) -> Dict[str, float]:
        """Capability-aware masking + renormalization.
        w_k^T = w_k * 1[k in S_T] / Z_T
        where Z_T = sum(w_k for k in S_T)
        """
        ...

    def decompose_frame(
        self,
        cost_matrix: CostMatrix,
        assignments: AssignmentResult,
        frame_id: int,
    ) -> List[CostDecomposition]:
        """Produce one CostDecomposition per (track, detection) pair considered."""
        ...

    def compute_margins(
        self,
        cost_matrix: CostMatrix,
        assignments: AssignmentResult,
    ) -> Dict[Tuple[int, int], float]:
        """For each matched pair, compute margin = cost(second_best) - cost(this)."""
        ...
```

### 4.3 Weighting Math (from WEIGHTING_FORMULAS.md)

Per-tracker effective weight vectors:

| Tracker | S_T | Z_T | w_iou^T | w_app^T |
|---------|-----|-----|---------|---------|
| SORT | {iou} | 0.50 | 1.000 | -- |
| DeepSORT | {iou, app} | 0.85 | 0.588 | 0.412 |
| OC-SORT | {iou} | 0.50 | 1.000 | -- |
| ByteTrack | {iou} | 0.50 | 1.000 | -- |
| BoT-SORT | {iou, app} | 0.85 | 0.588 | 0.412 |
| StrongSORT | {iou, app} | 0.85 | 0.588 | 0.412 |
| Deep OC-SORT | {iou, app} | 0.85 | 0.588 | 0.412 |

---

## 5. Decision Trace (src/audittrack/core/cost.py or logger.py)

### 5.1 DecisionTrace
```python
@dataclass
class StageTrace:
    stage: int
    num_candidates: int
    matches: List[CostDecomposition]
    unmatched_tracks: List[UnmatchedTrack]
    unmatched_detections: List[UnmatchedDetection]
    cost_matrix_snapshot: Optional[np.ndarray] = None     # full level only

@dataclass
class DecisionTrace:
    frame_id: int
    timestamp: float
    tracker_name: str

    num_detections: int
    num_tracks: int
    num_confirmed_tracks: int = 0
    num_tentative_tracks: int = 0
    num_lost_tracks: int = 0

    stages: List[StageTrace] = field(default_factory=list)

    births: List[LifecycleEvent] = field(default_factory=list)
    deaths: List[LifecycleEvent] = field(default_factory=list)
    confirmations: List[LifecycleEvent] = field(default_factory=list)

    audit_overhead_ms: float = 0.0
    total_tracker_ms: float = 0.0
```

---

## 6. Audit Logger (src/audittrack/core/logger.py)

### 6.1 AuditLogger
```python
class AuditLogger:
    def __init__(
        self,
        log_dir: str,
        log_level: LogLevel,
        tracker_name: str,
        dataset: str,
        sequence: str,
        log_format: str = "jsonl",
        top_k: int = 3,              # for compact mode
        margin_threshold: float = 0.1,
    ):
        ...

    def log_header(self, config: Dict) -> None:
        """Write header record with tracker config, framework version, timestamp."""
        ...

    def log_frame(self, trace: DecisionTrace) -> None:
        """Write one JSONL line per frame. Apply log_level filtering."""
        ...

    def log_footer(self, total_frames: int, total_matches: int, processing_time: float) -> None:
        """Write footer record with aggregate counts."""
        ...

    def close(self) -> None:
        """Flush and close the output file."""
        ...
```

### 6.2 File Naming
```
{log_dir}/{tracker_name}/{dataset}/{sequence}/audit_{level}_{timestamp}.jsonl
```

### 6.3 Log Level Filtering

| Field | Full | Compact | Summary | Off |
|-------|:----:|:-------:|:-------:|:---:|
| scene | Yes | Yes | Yes | -- |
| stages[].matches (all) | Yes | Top-3 per track | Count only | -- |
| stages[].unmatched | Yes | Yes | Count only | -- |
| lifecycle_events | Yes | Yes | Count only | -- |
| timing | Yes | Yes | Yes | -- |
| cost_matrix_snapshot | Yes | No | No | -- |

---

## 7. Failure Attribution (src/audittrack/core/failure.py)

### 7.1 FailureRecord
```python
@dataclass
class FailureRecord:
    frame_id: int
    error_type: str            # "IDSW" | "FRAG" | "FP" | "FN"
    track_id: int
    gt_id: int
    cause: str                 # one of FAILURE_CAUSES
    confidence: float          # classification confidence
    evidence: str              # human-readable evidence string
    tracker_name: str
    dataset: str
    sequence: str
```

### 7.2 FailureAttributor
```python
class FailureAttributor:
    def __init__(
        self,
        iou_threshold: float = 0.5,
        appearance_ambiguity_threshold: float = 0.1,
        occlusion_visibility_threshold: float = 0.3,
        margin_threshold: float = 0.05,
        innovation_multiplier: float = 3.0,
        boundary_margin: int = 20,
    ):
        ...

    def classify_error(
        self,
        error: Dict,
        gt_annotations: Dict,
        detections: List[Detection],
        audit_log: Optional[Dict] = None,
    ) -> FailureRecord:
        ...

    def classify_idsw(self, error, gt, dets, audit) -> str:
        """Priority: detection_miss > occlusion > motion_surprise > appearance_ambiguity > threshold_mismatch > confidence_drop"""
        ...

    def classify_track_loss(self, error, gt, dets, audit) -> str:
        """Priority: detection_miss > confidence_drop > prolonged_occlusion > scene_exit"""
        ...

    def classify_false_positive(self, error, gt, dets) -> str:
        """Priority: detector_hallucination > double_detection > background_confusion"""
        ...

    def validate_taxonomy(
        self,
        records: List[FailureRecord],
        n_folds: int = 5,
    ) -> float:
        """Logistic regression AUROC for cause-prediction. Target > 0.65."""
        ...
```

### 7.3 Helper Functions
```python
def iou_batch(bboxes_a: np.ndarray, bboxes_b: np.ndarray) -> np.ndarray:
    """Compute IoU between two sets of bboxes. Returns (N, M) matrix."""
    ...

def iou_single(bbox_a: Tuple, bbox_b: Tuple) -> float:
    """Compute IoU between two bboxes."""
    ...
```

---

## 8. Explanation Generator (src/audittrack/core/explain.py)

### 8.1 ExplanationGenerator
```python
class ExplanationGenerator:
    def explain_match(self, decomp: CostDecomposition) -> str:
        """E.g., 'Track 7 matched detection 3 (cost=0.15). Dominant: iou (67%). Margin: 0.12.'"""
        ...

    def explain_unmatched_track(self, record: UnmatchedTrack) -> str:
        ...

    def explain_unmatched_detection(self, record: UnmatchedDetection) -> str:
        ...

    def explain_lifecycle_event(self, event: LifecycleEvent) -> str:
        ...

    def explain_failure(self, record: FailureRecord) -> str:
        ...
```

---

## 9. Cross-Tracker Analysis (src/audittrack/analysis/cross_tracker.py)

### 9.1 CrossTrackerProfile
```python
@dataclass
class CrossTrackerProfile:
    tracker_name: str
    dataset: str
    sequence: str

    # Tracking metrics
    hota: float
    mota: float
    idf1: float
    idsw: int
    frag: int
    fp: int
    fn: int

    # Failure distribution
    failure_counts: Dict[str, int]
    failure_fractions: Dict[str, float]

    # Cost structure
    cost_components: List[str]
    mean_dominant_component: str
    mean_margin: float
    low_margin_fraction: float
```

### 9.2 CrossTrackerComparator
```python
class CrossTrackerComparator:
    def __init__(self, profiles: List[CrossTrackerProfile]):
        ...

    def compare(self) -> Dict:
        """Produce cross-tracker comparison JSON (invariant vs tracker-specific failures)."""
        ...

    def generate_insights(self) -> List[Dict]:
        """Generate observation/attribution/recommendation triples."""
        ...

    def plot_failure_profiles(self, output_path: str) -> None:
        """Grouped bar chart of failure fractions."""
        ...

    def plot_margin_distributions(self, output_path: str) -> None:
        """Violin plot of decision margins."""
        ...
```

---

## 10. Faithfulness Validation (src/audittrack/analysis/faithfulness.py)

```python
class FaithfulnessEvaluator:
    def ablation_rate(
        self,
        audit_logs: List[DecisionTrace],
        adapter: AuditableTracker,
    ) -> float:
        """Fraction of matches where zeroing dominant component changes assignment. Target: > 0.60."""
        ...

    def explanation_consistency(
        self,
        logs_a: List[DecisionTrace],
        logs_b: List[DecisionTrace],
    ) -> float:
        """Jaccard similarity of dominant factor sets. Target: 1.0 (deterministic)."""
        ...

    def completeness(self, logs: List[DecisionTrace]) -> float:
        """Fraction of matches with dominant_fraction > 0.50. Target: > 0.70."""
        ...
```

---

## 11. Profiling (src/audittrack/profiling/overhead.py)

```python
class OverheadProfiler:
    def __init__(self):
        self._frame_times: List[Dict[str, float]] = []

    def start_component(self, name: str) -> None:
        ...

    def end_component(self, name: str) -> None:
        ...

    def frame_report(self) -> Dict[str, float]:
        """Return per-component timing for the current frame in ms."""
        ...

    def summary(self) -> Dict:
        """Return aggregate timing: mean, std, p50, p95, p99 FPS, overhead %."""
        ...
```

---

## 12. Adapter Interface Summary

Each adapter in `src/audittrack/adapters/` implements `AuditableTracker`.

| Adapter File | Class | Base Tracker | Cost Components | Stages | ~LOC |
|-------------|-------|-------------|----------------|:------:|:----:|
| `sort_adapter.py` | `SORTAdapter` | abewley/sort | {iou} | 1 | ~50 |
| `deepsort_adapter.py` | `DeepSORTAdapter` | nwojke/deep_sort | {iou, appearance} | 1+cascade | ~80 |
| `bytetrack_adapter.py` | `ByteTrackAdapter` | ifzhang/ByteTrack | {iou} | 2 | ~80 |
| `ocsort_adapter.py` | `OCSORTAdapter` | noahcao/OC_SORT | {iou} | 1 | ~70 |
| `botsort_adapter.py` | `BoTSORTAdapter` | NirAharon/BoT-SORT | {iou, appearance} | 2 | ~100 |
| `strongsort_adapter.py` | `StrongSORTAdapter` | dyhBUPT/StrongSORT | {iou, appearance} | 1+cascade | ~90 |
| `deep_ocsort_adapter.py` | `DeepOCSORTAdapter` | GerardMaggolino/Deep-OC-SORT | {iou, appearance} | 1 | ~90 |

### Adapter Hook Strategy

**Strategy A (preferred): Post-step reading**
- After tracker's `update()` call, read internal variables
- No tracker modification required
- Works when tracker stores intermediate results (most do)

**Strategy B (fallback): Monkey-patching**
- Wrap specific methods (e.g., `compute_cost_matrix()`) to capture data
- Minimal, well-contained modification

### Adapter Validation Protocol
1. Correctness: tracker output BYTE-IDENTICAL with/without adapter
2. Consistency: `combined == sum(weights[k] * components[k])` within 1e-6
3. Completeness: matches + unmatched_tracks + unmatched_dets == N_tracks + N_dets
4. Overhead: < 5% FPS reduction

---

## 13. Module Dependency Graph

```
audittrack/
├── core/
│   ├── schemas.py          ← LEAF (no internal deps)
│   ├── base.py             ← depends on: schemas
│   ├── cost.py             ← depends on: schemas, base
│   ├── logger.py           ← depends on: schemas, cost (DecisionTrace, CostDecomposition)
│   ├── failure.py          ← depends on: schemas
│   └── explain.py          ← depends on: schemas, cost, failure
├── adapters/
│   ├── sort_adapter.py     ← depends on: core.schemas, core.base
│   ├── deepsort_adapter.py ← depends on: core.schemas, core.base
│   ├── bytetrack_adapter.py← depends on: core.schemas, core.base
│   ├── ocsort_adapter.py   ← depends on: core.schemas, core.base
│   ├── botsort_adapter.py  ← depends on: core.schemas, core.base
│   ├── strongsort_adapter.py ← depends on: core.schemas, core.base
│   └── deep_ocsort_adapter.py ← depends on: core.schemas, core.base
├── analysis/
│   ├── cross_tracker.py    ← depends on: core.schemas, core.cost
│   ├── faithfulness.py     ← depends on: core.schemas, core.cost, core.base
│   └── visualization.py    ← depends on: core.schemas, analysis.cross_tracker
└── profiling/
    └── overhead.py         ← depends on: nothing (standalone timer)
```

Implementation order (critical path):
```
schemas.py → base.py → cost.py → logger.py
                     → failure.py
                     → explain.py
                     → adapters/*
```

---

## 14. Configuration Schema (configs/weighting.yaml)

```yaml
# Base weights for cost component decomposition
base_weights:
  iou: 0.50
  appearance: 0.35
  confidence: 0.15

# Default new component weight (for future extensions)
default_new_component_weight: 0.10

# Framework parameters (NOT tracker parameters)
audit:
  log_level: "full"         # full | compact | summary | off
  log_format: "jsonl"       # jsonl | msgpack
  log_dir: "./audit_logs/"
  top_k: 3                  # candidates per track in compact mode
  margin_threshold: 0.1     # below this = "ambiguous" decision
  failure_attribution: true
  cross_tracker: false

# Failure attribution thresholds
failure:
  iou_threshold: 0.5
  appearance_ambiguity_threshold: 0.1
  occlusion_visibility_threshold: 0.3
  margin_threshold: 0.05
  innovation_multiplier: 3.0
  boundary_margin_px: 20
```

---

## 15. Entry Points

### 15.1 scripts/run_audit.py
```
Usage: python scripts/run_audit.py \
  --tracker {sort|deepsort|bytetrack|ocsort|botsort|strongsort|deep_ocsort} \
  --config configs/weighting.yaml \
  --detections path/to/cached_detections/ \
  --sequence MOT17-02 \
  --output path/to/output/
```

### 15.2 scripts/compare_trackers.py
```
Usage: python scripts/compare_trackers.py \
  --audit_logs path/to/sort/logs/ path/to/deepsort/logs/ ... \
  --output path/to/comparison.json
```

---

*End of implementation specification.*
