# AUDITTRACK_FRAMEWORK_DESIGN: Three-Layer Audit Framework Architecture

**Document type:** Complete framework specification (replaces GTA_METHOD_DESIGN.md)
**Date:** 2026-04-22
**Supersedes:** GTA_METHOD_DESIGN.md

---

## 0. Design Philosophy

AuditTrack is a **tracker-agnostic audit framework**, not a tracker. It wraps any SORT-family tracker via a thin adapter layer and produces structured audit output. The framework:

1. **Does not modify the base tracker.** Tracking accuracy is unchanged.
2. **Reads, does not reconstruct.** Cost decomposition reads the tracker's actual cost matrix — explanations are faithful by construction.
3. **Adds minimal overhead.** The audit layer is pure instrumentation; no neural network, no learnable parameters.
4. **Supports variable cost structures.** Trackers with 1 cost component (SORT: IoU only) and trackers with 5+ components (BoT-SORT: IoU + appearance + CMC + motion + confidence) are handled uniformly.

---

## 1. Architecture Overview: 3 Layers

```
┌──────────────────────────────────────────────────────────────────┐
│                     LAYER 3: AUDIT ENGINE                        │
│                                                                  │
│  CostDecomposition  │  DecisionTrace  │  FailureAttribution     │
│  (per-pair, per-frame)  (per-frame)    (per-error, offline)     │
│                                                                  │
│  AuditLog (JSONL, configurable verbosity)                        │
│  SummaryStatistics (per-sequence aggregate)                      │
│  CrossTrackerComparison (multi-tracker failure profiles)         │
├──────────────────────────────────────────────────────────────────┤
│                   LAYER 2: TRACKER ADAPTERS                      │
│                                                                  │
│  SORTAdapter │ DeepSORTAdapter │ OCSORTAdapter │ ByteTrackAdapter│
│  BoTSORTAdapter │ StrongSORTAdapter │ DeepOCSORTAdapter          │
│                                                                  │
│  Each adapter: ~50-100 lines, extracts signals via               │
│  AuditableTracker interface                                      │
├──────────────────────────────────────────────────────────────────┤
│                LAYER 1: AUDIT ABSTRACTION LAYER                  │
│                                                                  │
│  AuditableTracker interface:                                     │
│    get_detections(frame) → List[Detection]                       │
│    get_tracks() → List[Track]                                    │
│    get_cost_matrix() → CostMatrix (with component breakdown)     │
│    get_assignments() → Matches, UnmatchedTracks, UnmatchedDets   │
│    get_track_lifecycle_events() → List[Event]                    │
├──────────────────────────────────────────────────────────────────┤
│              BASE TRACKER (unmodified, user-provided)            │
│                                                                  │
│  SORT │ DeepSORT │ OC-SORT │ ByteTrack │ BoT-SORT │ ...         │
│  (runs normally — AuditTrack reads its internal state)           │
└──────────────────────────────────────────────────────────────────┘
```

---

## 2. Layer 1: Audit Abstraction Layer

### 2.1 AuditableTracker Interface

```python
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple, Dict
from dataclasses import dataclass
import numpy as np

class AuditableTracker(ABC):
    """
    Abstract interface for any SORT-family tracker to be auditable.
    Each tracker needs a concrete adapter implementing these methods.
    The adapter reads internal tracker state WITHOUT modifying it.
    """

    @abstractmethod
    def get_detections(self, frame_id: int) -> List['Detection']:
        """Return all detections for the current frame."""
        pass

    @abstractmethod
    def get_tracks(self) -> List['Track']:
        """Return all active tracks with current state."""
        pass

    @abstractmethod
    def get_cost_matrix(self) -> 'CostMatrix':
        """
        Return the cost matrix used for assignment.
        Must include per-component breakdown.
        """
        pass

    @abstractmethod
    def get_assignments(self) -> 'AssignmentResult':
        """Return the assignment result: matches + unmatched."""
        pass

    @abstractmethod
    def get_track_lifecycle_events(self) -> List['LifecycleEvent']:
        """Return lifecycle events for the current frame (births, deaths, re-ids)."""
        pass

    @abstractmethod
    def get_cost_component_names(self) -> List[str]:
        """
        Return the names of cost components this tracker uses.
        E.g., SORT returns ["iou"]
              DeepSORT returns ["iou", "appearance"]
              BoT-SORT returns ["iou", "appearance", "cmc"]
        """
        pass

    @abstractmethod
    def get_cost_weights(self) -> Dict[str, float]:
        """
        Return the weights applied to each cost component.
        E.g., {"iou": 0.5, "appearance": 0.35, "confidence": 0.15}
        """
        pass

    @abstractmethod
    def get_assignment_stages(self) -> int:
        """
        Return the number of assignment stages.
        SORT/DeepSORT/OC-SORT: 1
        ByteTrack/BoT-SORT: 2 (high-conf + low-conf)
        """
        pass
```

### 2.2 Data Schemas

```python
@dataclass
class Detection:
    """A single detection in a frame."""
    detection_idx: int
    bbox: Tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    class_id: int
    features: Optional[np.ndarray] = None  # appearance features, if available

@dataclass
class Track:
    """A single active track."""
    track_id: int
    state: str  # "confirmed" | "tentative" | "lost"
    bbox: Tuple[float, float, float, float]  # current predicted bbox
    predicted_bbox: Tuple[float, float, float, float]  # KF-predicted bbox before update
    age: int  # frames since creation
    hits: int  # total successful matches
    time_since_update: int  # frames since last match
    features: Optional[np.ndarray] = None  # appearance features, if available
    covariance: Optional[np.ndarray] = None  # KF covariance, if available

@dataclass
class CostMatrix:
    """
    The cost matrix used for assignment, with per-component breakdown.
    This is the ACTUAL matrix the tracker computed, not a reconstruction.
    """
    combined: np.ndarray  # shape (N_tracks, N_detections) — final cost used for assignment
    components: Dict[str, np.ndarray]  # name -> matrix, each shape (N_tracks, N_detections)
    weights: Dict[str, float]  # name -> weight
    track_ids: List[int]  # row ordering
    detection_indices: List[int]  # column ordering
    stage: int  # which assignment stage (1 or 2 for ByteTrack-style)
    gating_mask: Optional[np.ndarray] = None  # boolean mask, True = gated out (inf cost)

@dataclass
class AssignmentResult:
    """Result of the assignment step."""
    matches: List[Tuple[int, int]]  # (track_id, detection_idx) pairs
    unmatched_tracks: List[int]  # track_ids not matched
    unmatched_detections: List[int]  # detection_indices not matched
    stage: int  # which assignment stage

@dataclass
class LifecycleEvent:
    """Track lifecycle event."""
    event_type: str  # "birth" | "death" | "confirm" | "re-identify" | "lost"
    track_id: int
    frame_id: int
    reason: str  # human-readable reason
    metadata: Dict  # event-specific data (e.g., source detection for birth)
```

---

## 3. Layer 2: Tracker Adapters

Each adapter is a thin wrapper (~50-100 lines) that implements the `AuditableTracker` interface by reading the tracker's internal data structures.

### 3.1 Adapter Design Principles

1. **Read-only:** Adapters never modify tracker state. They read internal variables after each step.
2. **Minimal coupling:** Adapters access only public or semi-public attributes. If a tracker encapsulates state too aggressively, the adapter may need minor monkey-patching (documented per adapter).
3. **No performance impact on tracker:** The adapter reads data that already exists in memory. No additional computation.
4. **Graceful degradation:** If a cost component is not available (e.g., appearance for SORT), the adapter returns None for that component, and the audit engine handles it.

### 3.2 Adapter Summary

| Adapter | Base Tracker | Cost Components Exposed | Assignment Stages | Special Handling |
|---------|-------------|------------------------|-------------------|-----------------|
| `SORTAdapter` | SORT (Bewley 2016) | IoU | 1 | KF predictions from `KalmanBoxTracker` |
| `DeepSORTAdapter` | DeepSORT (Wojke 2017) | IoU, appearance (cosine) | 1 (with cascade) | Cascade matching = multi-round single-stage |
| `OCSORTAdapter` | OC-SORT (Cao 2022) | IoU, observation-centric momentum | 1 | OCM costs from virtual trajectory |
| `ByteTrackAdapter` | ByteTrack (Zhang 2022) | IoU | 2 (high/low conf) | Stage 2 uses IoU-only with low-conf dets |
| `BoTSORTAdapter` | BoT-SORT (Aharon 2022) | IoU, appearance (ReID), CMC | 2 | Camera motion compensation matrix exposed |
| `StrongSORTAdapter` | StrongSORT (Du 2023) | IoU, appearance (strong ReID), ECC | 1 (with cascade) | ECC alignment transform exposed |
| `DeepOCSORTAdapter` | Deep OC-SORT (Maggiolino 2023) | IoU, learned appearance, observation momentum | 1 | Learned appearance model costs |

### 3.3 Adapter Skeleton

```python
class ByteTrackAdapter(AuditableTracker):
    """
    Adapter for ByteTrack. Reads internal state from ByteTrack's
    BYTETracker class after each frame is processed.
    """

    def __init__(self, byte_tracker):
        self.tracker = byte_tracker
        self._last_detections = []
        self._last_cost_matrices = []
        self._last_assignments = []
        self._lifecycle_events = []

    def get_detections(self, frame_id: int) -> List[Detection]:
        # Read from byte_tracker.last_detections (or hook into update())
        return self._last_detections

    def get_tracks(self) -> List[Track]:
        tracks = []
        for t in self.tracker.tracked_stracks + self.tracker.lost_stracks:
            tracks.append(Track(
                track_id=t.track_id,
                state="confirmed" if t.is_activated else "tentative",
                bbox=tuple(t.tlbr),
                predicted_bbox=tuple(t.predicted_tlbr),
                age=t.frame_id - t.start_frame,
                hits=t.tracklet_len,
                time_since_update=t.time_since_update,
            ))
        return tracks

    def get_cost_matrix(self) -> CostMatrix:
        # ByteTrack uses IoU-only cost matrix
        # Read from the last computed cost matrix
        return CostMatrix(
            combined=self._last_cost_matrices[0],
            components={"iou": self._last_cost_matrices[0]},
            weights={"iou": 1.0},
            track_ids=[t.track_id for t in self.tracker.tracked_stracks],
            detection_indices=list(range(len(self._last_detections))),
            stage=1,
        )

    def get_cost_component_names(self) -> List[str]:
        return ["iou"]

    def get_cost_weights(self) -> Dict[str, float]:
        return {"iou": 1.0}

    def get_assignment_stages(self) -> int:
        return 2  # ByteTrack has high-conf and low-conf stages

    # ... remaining methods
```

---

## 4. Layer 3: Audit Engine

The audit engine consumes abstraction layer outputs and produces all audit artifacts.

### 4.1 CostDecomposition

For every (track, detection) pair considered during assignment:

```python
@dataclass
class CostDecomposition:
    track_id: int
    detection_idx: int
    frame_id: int
    stage: int  # assignment stage (1 or 2)

    # Per-component costs (variable number of components)
    component_costs: Dict[str, float]  # e.g., {"iou": 0.15, "appearance": 0.22}
    component_weights: Dict[str, float]  # e.g., {"iou": 0.5, "appearance": 0.35}
    weighted_costs: Dict[str, float]  # e.g., {"iou": 0.075, "appearance": 0.077}

    # Combined
    final_cost: float  # sum of weighted costs

    # Analysis
    dominant_component: str  # component with highest weighted cost
    dominant_fraction: float  # fraction of final cost from dominant component

    # Decision
    decision: str  # "matched" | "unmatched_track" | "unmatched_detection"

    # Decision margin
    margin: float  # cost(second_best) - cost(this)
    second_best_id: Optional[int]  # track_id or detection_idx of second-best
```

**Key property:** `component_costs` has variable length. SORT produces 1 entry, DeepSORT produces 2, BoT-SORT produces 3+. The audit engine handles all uniformly.

### 4.2 DecisionTrace

Per-frame complete decision record:

```python
@dataclass
class DecisionTrace:
    frame_id: int
    timestamp: float

    # Scene summary
    num_detections: int
    num_tracks: int

    # Per-stage results
    stages: List[StageTrace]  # one per assignment stage

    # Lifecycle events
    births: List[LifecycleEvent]
    deaths: List[LifecycleEvent]
    confirmations: List[LifecycleEvent]

    # Timing
    audit_overhead_ms: float  # time spent in audit engine only

@dataclass
class StageTrace:
    stage: int
    num_candidates: int  # tracks * detections considered
    matches: List[CostDecomposition]  # matched pairs with full breakdown
    unmatched_tracks: List[UnmatchedTrackRecord]
    unmatched_detections: List[UnmatchedDetRecord]
    cost_matrix_snapshot: Optional[np.ndarray]  # full level only
```

### 4.3 FailureAttribution

Offline analysis requiring ground-truth annotations. Classifies every tracking error into one of 11 categories.

#### 4.3.1 Error Types Analyzed

| Error Type | Definition | Source |
|------------|-----------|--------|
| ID Switch (IDSW) | Track identity changes to a different GT object | TrackEval |
| Fragmentation (Frag) | Track breaks; same GT identity gets a new track ID | TrackEval |
| False Positive (FP) | Tracked object has no corresponding GT | TrackEval |
| False Negative (FN) | GT object is not tracked in this frame | TrackEval |

#### 4.3.2 Root Cause Categories (11)

**For ID Switches and Fragmentations (6 categories):**

| # | Category | Condition | Description |
|---|----------|-----------|-------------|
| 1 | `detection_miss` | GT object has no detection with IoU > 0.5 | Detector failed; tracker had no candidate |
| 2 | `appearance_ambiguity` | Top-2 appearance costs differ by < 0.1 (when appearance available) | Multiple tracks look similar |
| 3 | `occlusion` | GT visibility < 0.3 OR IoU with another GT > 0.5 | Object is hidden |
| 4 | `threshold_mismatch` | Correct match existed but was rejected by cost threshold | Threshold too strict |
| 5 | `motion_surprise` | KF innovation norm > 3x innovation covariance | Non-linear or sudden motion |
| 6 | `confidence_drop` | Detection conf < high threshold AND correct match possible in Stage 1 | Detection pushed to weaker matching stage |

**For False Positives (3 categories):**

| # | Category | Condition | Description |
|---|----------|-----------|-------------|
| 7 | `detector_hallucination` | No GT box within IoU > 0.3 | Detector invented an object |
| 8 | `double_detection` | Another detection already matched the same GT | Duplicate detection |
| 9 | `background_confusion` | Detection overlaps distractor annotation | Static object / crowd region |

**For False Negatives (2 categories):**

| # | Category | Condition | Description |
|---|----------|-----------|-------------|
| 10 | `detector_fn` | GT object present, no detection produced | Detector missed the object |
| 11 | `association_fn` | Detection exists but was not matched to the correct track | Association failed despite available detection |

#### 4.3.3 Classification Priority Order

```
detection_miss > occlusion > motion_surprise > appearance_ambiguity >
threshold_mismatch > confidence_drop > (default: unclassified)
```

Higher-priority causes are checked first. The first matching cause is assigned. This prevents double-counting (e.g., an occluded object that is also a detection miss is classified as detection_miss, since that is the more fundamental cause).

#### 4.3.4 Validation

Failure attribution is validated by predictive evaluation:
- Binary cause-features (one per category) are used in logistic regression to predict IDSW events
- 5-fold cross-validation, report mean AUROC
- If AUROC > 0.65: the failure categories have predictive value
- If AUROC < 0.55: categories are not capturing real patterns; revise taxonomy

### 4.4 AuditLog

Structured JSONL output at configurable verbosity.

| Level | Contents | Overhead | Use Case |
|-------|----------|----------|----------|
| `full` | Complete cost matrices, all decompositions, all lifecycle events | ~2-5 ms/frame | Server analysis, paper evaluation |
| `compact` | Top-3 decompositions per track, matched pairs only, margins | ~0.5-1 ms/frame | Edge with auditability |
| `summary` | Per-frame counts only (num matches, num unmatched, timing) | ~0.1 ms/frame | Lightweight monitoring |
| `off` | Nothing | 0 ms | Pure speed benchmark |

### 4.5 CrossTrackerComparison

When the framework is run with multiple trackers on the same sequences, it produces:

```python
@dataclass
class CrossTrackerProfile:
    tracker_name: str
    dataset: str
    sequence: str

    # Tracking metrics (from TrackEval)
    hota: float
    mota: float
    idf1: float
    idsw: int
    frag: int
    fp: int
    fn: int

    # Failure distribution (from FailureAttribution)
    failure_counts: Dict[str, int]  # category -> count
    failure_fractions: Dict[str, float]  # category -> fraction

    # Cost structure
    cost_components: List[str]  # what components this tracker uses
    mean_dominant_component: str  # most common dominant component
    mean_margin: float  # average decision margin
    low_margin_fraction: float  # fraction of decisions with margin < 0.1
```

**Key analysis:** Compare `failure_fractions` across trackers on the same dataset. This reveals:
- Which trackers are bottlenecked by detection vs. association
- Which trackers benefit from appearance features
- Which failure modes are invariant across trackers (detector-caused) vs. tracker-specific

---

## 5. What the Framework Does NOT Include

| Component | Why Excluded | Where It Lives |
|-----------|-------------|----------------|
| Object detector (YOLO, etc.) | Part of the base tracker | Tracker's responsibility |
| Kalman filter / motion model | Part of the base tracker | Tracker's responsibility |
| Association solver (Hungarian, etc.) | Part of the base tracker | Tracker's responsibility |
| Appearance model (ReID, etc.) | Part of the base tracker | Tracker's responsibility |
| Track lifecycle manager | Part of the base tracker | Tracker's responsibility |
| Training pipeline | Framework has no trainable components | Not applicable |
| Edge optimization (TensorRT, INT8) | Tracker deployment concern | Tracker's responsibility |

The framework has **zero trainable parameters**. It is pure instrumentation code.

---

## 6. Framework Parameters

These are the ONLY parameters the framework introduces (distinct from tracker parameters):

| Parameter | Default | Description |
|-----------|---------|-------------|
| `log_level` | `"full"` | Logging verbosity: "full", "compact", "summary", "off" |
| `log_format` | `"jsonl"` | Output format: "jsonl", "msgpack" |
| `log_dir` | `"./audit_logs/"` | Directory for audit output |
| `top_k` | 3 | Number of top candidates to log per track (compact mode) |
| `failure_attribution` | `true` | Whether to run offline failure attribution |
| `cross_tracker` | `false` | Whether to produce cross-tracker comparison output |
| `margin_threshold` | 0.1 | Margin below which a decision is flagged as "ambiguous" |

Note: The framework does NOT introduce any threshold that affects tracking accuracy. All accuracy-relevant parameters belong to the base tracker.

---

## 7. Key Design Insight: Structural Faithfulness

The cost decomposition is **structurally faithful** because:

1. The audit layer reads the **ACTUAL** cost matrix the tracker computed
2. The component breakdown reads the **ACTUAL** per-component matrices
3. The weights read the **ACTUAL** weights the tracker applied
4. No reconstruction, approximation, or surrogate model is used

Therefore: **the explanation IS the decision.** If the audit log says "IoU cost was 0.15 and appearance cost was 0.22, and IoU was dominant," that is exactly what the tracker computed. There is no gap between explanation and reality.

This is fundamentally different from post-hoc XAI methods (GradCAM, SHAP, LIME) where the explanation is an approximation of the model's behavior. In AuditTrack, the explanation is the behavior itself.

**Limitation:** This structural faithfulness guarantee holds ONLY for trackers with explicit cost matrices and weighted linear combination. For end-to-end trackers with learned attention, the cost matrix does not exist, and a surrogate explanation would be needed. This is why AuditTrack is scoped to SORT-family trackers.

---

*End of framework design. This document specifies the complete AuditTrack audit framework for implementation.*
