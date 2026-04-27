# AUDIT_ABSTRACTION_LAYER: Detailed Interface Specification

**Document type:** Detailed specification of the AuditTrack abstraction interface
**Date:** 2026-04-22
**Parent document:** AUDITTRACK_FRAMEWORK_DESIGN.md (Layer 1)

---

## 1. Purpose

The Audit Abstraction Layer defines the generic interface through which the audit engine reads tracker internals. Every SORT-family tracker, regardless of its specific cost formulation or assignment strategy, must expose these signals through a concrete adapter.

The interface is designed to be:
- **Minimal:** only signals needed for auditing are required
- **Read-only:** no method modifies tracker state
- **Variable-width:** trackers with different numbers of cost components are handled uniformly
- **Stage-aware:** trackers with multi-stage assignment (ByteTrack) expose per-stage data

---

## 2. Detection Schema

```python
@dataclass
class Detection:
    """
    A single detection produced by the tracker's detector.
    Read from the tracker after detection step completes.
    """
    detection_idx: int          # 0-based index within the frame
    bbox: Tuple[float, float, float, float]  # (x1, y1, x2, y2) in image coordinates
    confidence: float           # detector confidence score in [0, 1]
    class_id: int               # object class (0 for class-agnostic)
    features: Optional[np.ndarray]  # appearance embedding (None if tracker has no ReID)
    feature_dim: Optional[int]  # dimensionality of features (e.g., 128, 256, 512)
```

### Mapping to Tracker Internals

| Tracker | Detection Source | Features | Notes |
|---------|-----------------|----------|-------|
| SORT | Detector output (external) | None | SORT takes detections as input, no internal detector |
| DeepSORT | Detector output + ReID extractor | 128-d or 256-d ReID embedding | Features extracted by separate ReID model |
| OC-SORT | Detector output (external) | None | Same as SORT |
| ByteTrack | Detector output (external) | None | Detections split into high/low conf internally |
| BoT-SORT | Detector output + ReID extractor | ReID embedding | Similar to DeepSORT |
| StrongSORT | Detector output + BoT ReID | 2048-d (pre-BNNeck) or 256-d | Strong ReID with BNNeck |
| Deep OC-SORT | Detector output + learned appearance | Learned appearance embedding | End-to-end learned appearance model |

---

## 3. Track Schema

```python
@dataclass
class Track:
    """
    A single active track maintained by the tracker.
    Read from the tracker's internal track list.
    """
    track_id: int               # unique persistent identity
    state: str                  # "confirmed" | "tentative" | "lost"
    bbox: Tuple[float, float, float, float]  # current estimated bbox (after last update)
    predicted_bbox: Tuple[float, float, float, float]  # KF prediction for current frame (before update)
    velocity: Optional[Tuple[float, float, float, float]]  # (dx, dy, da, dh) if available
    age: int                    # frames since track creation
    hits: int                   # total number of successful matches
    time_since_update: int      # frames since last successful match
    features: Optional[np.ndarray]  # track's appearance features (EMA or gallery)
    covariance: Optional[np.ndarray]  # KF state covariance matrix
    innovation: Optional[np.ndarray]  # last innovation vector (measurement - prediction)
    innovation_covariance: Optional[np.ndarray]  # innovation covariance S
```

### Mapping to Tracker Internals

| Tracker | Track Class | State Variable | Bbox Source | Covariance |
|---------|------------|----------------|-------------|------------|
| SORT | `KalmanBoxTracker` | `hits`, `time_since_update` | `self.kf.x` (state vector) | `self.kf.P` |
| DeepSORT | `Track` | `self.state` (enum) | `self.mean` | `self.covariance` |
| OC-SORT | `KalmanBoxTracker` | `hits`, `time_since_update` | `self.kf.x` | `self.kf.P` |
| ByteTrack | `STrack` | `self.is_activated`, `self.state` | `self.tlwh` | `self.kalman_filter.P` |
| BoT-SORT | `STrack` | Same as ByteTrack | `self.tlwh` | `self.kalman_filter.P` |
| StrongSORT | `Track` | `self.state` | `self.mean` | `self.covariance` |
| Deep OC-SORT | `KalmanBoxTracker` | `hits`, `time_since_update` | `self.kf.x` | `self.kf.P` |

---

## 4. CostMatrix Schema

```python
@dataclass
class CostMatrix:
    """
    The cost matrix used for assignment, with full component breakdown.

    CRITICAL: This is the ACTUAL matrix the tracker computed. The audit
    layer reads it, not reconstructs it. This is what makes the cost
    decomposition structurally faithful.
    """
    # The final combined cost matrix used by the solver
    combined: np.ndarray        # shape (N_tracks, N_detections)

    # Per-component cost matrices
    # Key = component name (e.g., "iou", "appearance", "cmc", "momentum")
    # Value = cost matrix for that component, same shape as combined
    components: Dict[str, np.ndarray]

    # Weights applied to each component
    # combined[i,j] = sum(weights[k] * components[k][i,j] for k in components)
    weights: Dict[str, float]

    # Row and column identifiers
    track_ids: List[int]        # maps row index -> track_id
    detection_indices: List[int] # maps col index -> detection_idx

    # Assignment stage
    stage: int                  # 1 (primary) or 2 (secondary, for ByteTrack-style)

    # Gating information
    gating_mask: Optional[np.ndarray]  # shape (N_tracks, N_detections), True = gated out
    gating_reason: Optional[str]       # e.g., "iou < 0.01" or "mahalanobis > chi2_threshold"
```

### Component Availability by Tracker

| Component | SORT | DeepSORT | OC-SORT | ByteTrack | BoT-SORT | StrongSORT | Deep OC-SORT |
|-----------|:----:|:--------:|:-------:|:---------:|:--------:|:----------:|:------------:|
| `iou` | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| `appearance` | - | Yes (cosine) | - | - | Yes (ReID) | Yes (strong ReID) | Yes (learned) |
| `mahalanobis` | - | Yes (gating) | - | - | - | - | - |
| `momentum` | - | - | Yes (OCM) | - | - | - | Yes (OCM) |
| `cmc` | - | - | - | - | Yes | Yes (ECC) | - |
| `confidence` | - | - | - | implicit (stage split) | - | - | - |

### How Each Tracker Computes Its Cost Matrix

**SORT:**
```
cost[i,j] = 1 - IoU(predicted_bbox_i, detected_bbox_j)
```
Single component. Weight: `{"iou": 1.0}`.

**DeepSORT:**
```
cost[i,j] = lambda * appearance_cost[i,j] + (1 - lambda) * mahalanobis_gate[i,j]
appearance_cost[i,j] = min(cosine_distance(track_gallery_k, det_feat_j) for k in gallery)
```
Gating: Mahalanobis distance thresholded at chi-squared 95%.

**OC-SORT:**
```
cost[i,j] = 1 - IoU(virtual_trajectory_bbox_i, detected_bbox_j)
```
Where `virtual_trajectory_bbox` incorporates observation-centric momentum (OCM): the track's bbox is adjusted based on the direction of previous observations, not just KF prediction.

**ByteTrack:**
```
Stage 1: cost[i,j] = 1 - IoU(predicted_bbox_i, high_conf_det_j)
Stage 2: cost[i,j] = 1 - IoU(predicted_bbox_i, low_conf_det_j)
```
Two separate cost matrices, one per stage.

**BoT-SORT:**
```
cost[i,j] = w_iou * (1 - IoU(cmc_bbox_i, det_j)) + w_app * cosine_distance(track_feat_i, det_feat_j)
```
Where `cmc_bbox_i` is the KF prediction compensated for camera motion (affine transform estimated via ECC or sparse optical flow).

**StrongSORT:**
```
cost[i,j] = w_iou * (1 - IoU(ecc_bbox_i, det_j)) + w_app * cosine_distance(track_ema_feat_i, det_feat_j)
```
Similar to BoT-SORT but with stronger ReID features and ECC-based alignment.

**Deep OC-SORT:**
```
cost[i,j] = w_iou * (1 - IoU(ocm_bbox_i, det_j)) + w_app * learned_distance(track_feat_i, det_feat_j)
```
Combines OC-SORT's observation-centric momentum with a learned appearance distance.

---

## 5. Assignment Schema

```python
@dataclass
class AssignmentResult:
    """
    The output of the assignment solver (Hungarian algorithm).
    """
    matches: List[Match]
    unmatched_tracks: List[UnmatchedTrack]
    unmatched_detections: List[UnmatchedDetection]
    stage: int
    solver: str  # "hungarian" | "greedy" | "cascade"

@dataclass
class Match:
    track_id: int
    detection_idx: int
    cost: float                 # final cost of the match
    rank: int                   # was this the solver's 1st, 2nd, ... choice for this track?

@dataclass
class UnmatchedTrack:
    track_id: int
    reason: str                 # "no_candidate_in_gate" | "cost_above_threshold" | "preempted"
    best_candidate_cost: Optional[float]  # lowest cost candidate (even if above threshold)
    best_candidate_det_idx: Optional[int]
    threshold: float            # cost threshold that was applied

@dataclass
class UnmatchedDetection:
    detection_idx: int
    reason: str                 # "no_track_in_gate" | "cost_above_threshold" | "below_conf_threshold"
    confidence: float
    best_candidate_cost: Optional[float]
    best_candidate_track_id: Optional[int]
    action: str                 # "new_track" | "discarded" | "deferred_to_stage2"
```

### Assignment Strategy by Tracker

| Tracker | Strategy | Stages | Cascade | Notes |
|---------|----------|--------|---------|-------|
| SORT | Hungarian | 1 | No | Single-round assignment |
| DeepSORT | Hungarian + cascade | 1 (multi-round) | Yes (by age) | Cascade matches recently-seen tracks first |
| OC-SORT | Hungarian | 1 | No | With observation-centric cost |
| ByteTrack | Hungarian | 2 | No | Stage 1: high-conf, Stage 2: low-conf |
| BoT-SORT | Hungarian | 2 | No | Same two-stage as ByteTrack |
| StrongSORT | Hungarian + cascade | 1 (multi-round) | Yes | Similar to DeepSORT cascade |
| Deep OC-SORT | Hungarian | 1 | No | With learned appearance + OCM |

---

## 6. LifecycleEvent Schema

```python
@dataclass
class LifecycleEvent:
    """
    Events in a track's lifecycle. These provide context for failure
    attribution and enable timeline reconstruction.
    """
    event_type: str   # one of the types below
    track_id: int
    frame_id: int
    timestamp: Optional[float]
    reason: str       # human-readable explanation
    metadata: Dict    # event-specific additional data

# Event types:
# "birth"     - new track created from unmatched detection
#               metadata: {source_detection_idx, confidence, bbox}
# "confirm"   - tentative track promoted to confirmed
#               metadata: {hits_at_confirmation}
# "lost"      - track not matched in current frame, enters lost buffer
#               metadata: {frames_since_update, last_bbox}
# "re-identify" - lost track re-matched to a detection (only for trackers with ReID)
#               metadata: {gap_frames, matched_detection_idx, match_cost}
# "death"     - track permanently deleted
#               metadata: {total_age, total_hits, death_reason}
```

### Lifecycle Policy by Tracker

| Tracker | Tentative Period | Max Lost Age | Re-identification | Notes |
|---------|-----------------|-------------|-------------------|-------|
| SORT | 1 frame (min_hits) | 1 frame | No | Very aggressive deletion |
| DeepSORT | 3 frames (n_init) | 30 frames | Yes (appearance) | Long buffer for ReID |
| OC-SORT | 1 frame | 30 frames | No (but uses virtual trajectory) | OCR extends track memory |
| ByteTrack | 1 frame | 30 frames | No | Standard buffer |
| BoT-SORT | 1 frame | 30 frames | Yes (appearance) | Similar to ByteTrack + ReID |
| StrongSORT | 3 frames | 30 frames | Yes (strong ReID) | Long buffer like DeepSORT |
| Deep OC-SORT | 1 frame | 30 frames | Yes (learned) | Learned re-identification |

---

## 7. Interface Compliance Checklist

For each new tracker adapter, verify:

- [ ] `get_detections()` returns all detections (not just matched ones)
- [ ] `get_tracks()` returns all tracks (confirmed + tentative + lost)
- [ ] `get_cost_matrix()` returns the ACTUAL cost matrix used (not a recomputed one)
- [ ] `get_cost_matrix().components` matches `get_cost_component_names()`
- [ ] `get_cost_matrix().combined` equals the weighted sum of components (within float tolerance)
- [ ] `get_assignments()` is consistent with `get_cost_matrix()` (matched pairs have costs below threshold)
- [ ] `get_track_lifecycle_events()` covers all births and deaths in the frame
- [ ] `get_cost_weights()` returns actual weights used (not defaults)
- [ ] `get_assignment_stages()` matches the number of CostMatrix objects produced
- [ ] Features are None (not zero-vectors) when the tracker has no appearance model

---

## 8. Adapter Implementation Guide

### Step 1: Identify Internal Data Structures
For any SORT-family tracker, find:
1. Where detections are stored after detection step
2. Where tracks are stored (class name, attributes)
3. Where the cost matrix is computed (function name, variable name)
4. Where assignments are produced (output of `linear_sum_assignment` or equivalent)
5. Where lifecycle decisions are made (track creation, deletion logic)

### Step 2: Hook Points
Two strategies for reading internal state:

**Strategy A: Post-step reading** (preferred)
- After each pipeline step, read the relevant internal variables
- Requires that the tracker stores intermediate results (most do)
- No modification to tracker code

**Strategy B: Monkey-patching** (fallback)
- Replace specific methods with wrappers that capture and forward data
- Example: wrap `compute_cost_matrix()` to save the matrix before returning it
- Minimal modification, well-contained

### Step 3: Validate
- Run tracker with and without adapter
- Verify tracking output is IDENTICAL (byte-for-byte in MOT format)
- Verify cost matrices match (load saved matrices and compare)
- Verify timing overhead is < 5%

---

*End of abstraction layer specification. This document provides sufficient detail for implementing adapters for any SORT-family tracker.*
