# TRACKER_ADAPTER_INTERFACE: Per-Tracker Adapter Specifications

**Document type:** Detailed adapter specification for each of the 7 SORT-family trackers
**Date:** 2026-04-22
**Parent document:** AUDITTRACK_FRAMEWORK_DESIGN.md (Layer 2)

---

## 1. Cost Component Availability Matrix

| Tracker | IoU | Appearance | Motion (KF) | CMC | Observation Momentum | Mahalanobis Gating |
|---------|:---:|:----------:|:-----------:|:---:|:--------------------:|:------------------:|
| SORT | Yes | No | Yes | No | No | No |
| DeepSORT | Yes | Yes (ReID) | Yes | No | No | Yes |
| OC-SORT | Yes | No | Yes | No | Yes | No |
| ByteTrack | Yes | No | Yes | No | No | No |
| BoT-SORT | Yes | Yes (ReID) | Yes | Yes | No | No |
| StrongSORT | Yes | Yes (strong ReID) | Yes | Yes (ECC) | No | No |
| Deep OC-SORT | Yes | Yes (learned) | Yes | No | Yes | No |

This matrix shows that cost decomposition is **richer for trackers with more components** — a genuine analytical advantage of the framework approach. SORT's audit log shows one number per pair; BoT-SORT's shows three or more.

---

## 2. Per-Tracker Adapter Specifications

### 2.1 SORTAdapter

**Base tracker:** SORT (Bewley et al., ICIP 2016)
**Repository:** `abewley/sort`

#### Internal Data Structures
- `KalmanBoxTracker`: per-track object with KF state (`self.kf.x`), covariance (`self.kf.P`)
- `Sort.trackers`: list of active `KalmanBoxTracker` instances
- Cost matrix: computed inline in `Sort.update()` as `1 - iou_batch(trks, dets)`
- Assignment: `linear_assignment(iou_matrix)` using Hungarian

#### What the Adapter Extracts
| Signal | Source | Type |
|--------|--------|------|
| Detections | Input to `update()` | External (passed through) |
| Tracks | `self.trackers` | `KalmanBoxTracker` list |
| Cost matrix | `iou_matrix` in `update()` | `np.ndarray` (N_trk x N_det) |
| Assignments | Return of `linear_assignment()` | Matched + unmatched lists |
| Lifecycle | Track creation/deletion in `update()` | New trackers + deleted trackers |

#### Cost Components
```
components = {"iou": iou_cost_matrix}
weights = {"iou": 1.0}
```
Single component only. Decomposition is trivial but the audit log still provides decision margins and lifecycle tracking.

#### Adapter Complexity
~50 lines of code.

#### Quirks
- SORT creates tracks immediately (min_hits=1 default), no tentative period
- Very short max_age (default 1) — tracks die quickly
- No appearance features — all appearance-related audit fields are None
- IoU matrix is computed on `trks` (predicted bboxes), not updated bboxes

---

### 2.2 DeepSORTAdapter

**Base tracker:** DeepSORT (Wojke et al., ICIP 2017)
**Repository:** `nwojke/deep_sort`

#### Internal Data Structures
- `Track`: per-track object with `mean`, `covariance`, `features` (gallery), `state`
- `Tracker.tracks`: list of active `Track` instances
- `nn_matching.NearestNeighborDistanceMetric`: appearance distance calculator
- Cost matrix: combined in `Tracker._match()` via `min_cost_matching()` with cascade
- `linear_assignment.matching_cascade()`: age-based cascade matching
- `linear_assignment.min_cost_matching()`: Hungarian on cost matrix

#### What the Adapter Extracts
| Signal | Source | Type |
|--------|--------|------|
| Detections | Input detections + features | Detection list |
| Tracks | `self.tracks` | Track list with state, features, mean, covariance |
| IoU cost | `iou_cost` in `_match()` | `np.ndarray` |
| Appearance cost | `self.metric.distance()` | `np.ndarray` (cosine distances) |
| Mahalanobis gating | `kf.gating_distance()` | Boolean mask |
| Assignments | Output of cascade matching | Matched + unmatched |
| Lifecycle | `_initiate_track()`, track state transitions | Events |

#### Cost Components
```
components = {"appearance": cosine_distance_matrix, "iou": iou_cost_matrix}
weights = {"appearance": lambda_, "iou": 1 - lambda_}  # lambda_ typically 0.0 (appearance only with IoU gating)
```
Note: DeepSORT's default uses appearance distance as the primary cost with Mahalanobis gating, NOT a weighted sum. The adapter exposes both matrices and documents the gating strategy.

#### Adapter Complexity
~80 lines of code.

#### Quirks
- Cascade matching: matches are done in rounds by track age (recently seen first)
- The cascade is NOT a simple single-pass Hungarian — the adapter must capture per-round results
- Feature gallery: DeepSORT maintains a gallery of recent features per track, not just EMA
- Mahalanobis gating is a binary gate, not a cost component — adapter exposes it as `gating_mask`

---

### 2.3 OCSORTAdapter

**Base tracker:** OC-SORT (Cao et al., CVPR 2023)
**Repository:** `noahcao/OC_SORT`

#### Internal Data Structures
- `KalmanBoxTracker`: similar to SORT but with observation history
- `OCSort.trackers`: list of active trackers
- Observation-centric momentum (OCM): uses last observed bbox (not just KF prediction)
- `speed_direction`: per-track velocity direction from observations
- Cost matrix: `iou_batch()` with momentum-adjusted bboxes

#### What the Adapter Extracts
| Signal | Source | Type |
|--------|--------|------|
| Detections | Input detections | Detection list |
| Tracks | `self.trackers` | KalmanBoxTracker list + observation history |
| IoU cost | `iou_batch(trks, dets)` | `np.ndarray` |
| Momentum cost | Implicit in bbox adjustment | Exposed as adjusted IoU |
| Assignments | `linear_assignment()` | Matched + unmatched |
| Virtual trajectory | `speed_direction`, `last_observation` | Per-track metadata |

#### Cost Components
```
components = {"iou": iou_cost_with_momentum}
weights = {"iou": 1.0}
```
Note: OC-SORT's momentum is embedded in the bbox prediction, not as a separate cost term. The adapter documents this: "IoU is computed against momentum-adjusted bboxes, not raw KF predictions."

Optionally, the adapter can expose the raw KF-predicted IoU alongside the momentum-adjusted IoU for comparison:
```
components = {"iou_kf": raw_kf_iou, "iou_ocm": momentum_adjusted_iou}
```

#### Adapter Complexity
~70 lines of code.

#### Quirks
- OCM uses observation history, not KF prediction, for bbox estimation during lost periods
- Observation-centric recovery (OCR): lost tracks use last observation for re-matching
- The "momentum" is not a separate cost term — it modifies the IoU base

---

### 2.4 ByteTrackAdapter

**Base tracker:** ByteTrack (Zhang et al., ECCV 2022)
**Repository:** `ifzhang/ByteTrack`

#### Internal Data Structures
- `STrack`: per-track object with `tlwh`, `score`, `kalman_filter`, `is_activated`
- `BYTETracker.tracked_stracks`: confirmed tracks
- `BYTETracker.lost_stracks`: lost tracks
- `BYTETracker.removed_stracks`: deleted tracks
- Two-stage association in `BYTETracker.update()`:
  - Stage 1: `matching.linear_assignment(dists, thresh=self.args.match_thresh)`
  - Stage 2: same function with unmatched tracks and low-conf detections

#### What the Adapter Extracts
| Signal | Source | Type |
|--------|--------|------|
| Detections (high) | `dets` filtered by `self.args.track_thresh` | Detection list |
| Detections (low) | `dets_second` | Detection list |
| Tracks | `tracked_stracks + lost_stracks` | STrack list |
| Cost matrix (Stage 1) | `matching.iou_distance(strack_pool, detections)` | `np.ndarray` |
| Cost matrix (Stage 2) | `matching.iou_distance(r_tracked_stracks, detections_second)` | `np.ndarray` |
| Assignments (Stage 1) | `matching.linear_assignment()` result | Matches + unmatched |
| Assignments (Stage 2) | Second `linear_assignment()` result | Matches + unmatched |
| Lifecycle | Track state transitions in `update()` | Events |

#### Cost Components
```
# Stage 1
components_s1 = {"iou": iou_cost_high_conf}
weights_s1 = {"iou": 1.0}

# Stage 2
components_s2 = {"iou": iou_cost_low_conf}
weights_s2 = {"iou": 1.0}
```
Two separate CostMatrix objects, one per stage.

#### Adapter Complexity
~80 lines of code.

#### Quirks
- Two-stage assignment is ByteTrack's defining feature — the adapter must expose BOTH stages
- Stage 2 only considers tracks unmatched from Stage 1 — this dependency is documented
- Detection confidence threshold splits detections, not a cost component
- The adapter logs which detections went to which stage (audit insight: "this detection was low-confidence, processed in Stage 2")

---

### 2.5 BoTSORTAdapter

**Base tracker:** BoT-SORT (Aharon et al., 2022)
**Repository:** `NirAharon/BoT-SORT`

#### Internal Data Structures
- `STrack`: similar to ByteTrack STrack with additional `curr_feat` for appearance
- `BoTSORT`: main tracker class
- Camera motion compensation: `GMC` class with ECC or sparse optical flow
- ReID model: separate network producing appearance embeddings
- Cost matrix: weighted combination of IoU and appearance

#### What the Adapter Extracts
| Signal | Source | Type |
|--------|--------|------|
| Detections | Input detections + ReID features | Detection list with features |
| Tracks | `tracked_stracks + lost_stracks` | STrack list with features |
| IoU cost | `matching.iou_distance()` with CMC-adjusted bboxes | `np.ndarray` |
| Appearance cost | `matching.embedding_distance()` | `np.ndarray` |
| CMC transform | `self.gmc.apply()` | 2x3 affine matrix |
| Combined cost | `fuse_score()` or weighted combination | `np.ndarray` |
| Assignments | `linear_assignment()` (two-stage) | Matches + unmatched |

#### Cost Components
```
components = {
    "iou": iou_cost_with_cmc,      # IoU after camera motion compensation
    "appearance": cosine_distance,  # ReID cosine distance
}
weights = {"iou": w_iou, "appearance": w_app}  # configurable
```
Additionally, the CMC transform is logged as metadata (not a cost component, but an input transformation):
```
metadata = {"cmc_matrix": affine_2x3, "cmc_method": "ecc" | "sparseOptFlow"}
```

#### Adapter Complexity
~100 lines of code.

#### Quirks
- CMC is applied to track predictions BEFORE IoU computation — adapter logs both pre-CMC and post-CMC bboxes
- ReID features may be extracted by an external model (not part of the tracker loop)
- Two-stage assignment (like ByteTrack): Stage 1 uses IoU + appearance, Stage 2 uses IoU-only
- `fuse_score()` multiplies IoU distance by detection confidence — nonstandard weighting

---

### 2.6 StrongSORTAdapter

**Base tracker:** StrongSORT (Du et al., IEEE TMM 2023)
**Repository:** `dyhBUPT/StrongSORT`

#### Internal Data Structures
- `Track`: similar to DeepSORT Track with enhanced features
- `StrongSORT`: main tracker class
- ECC: enhanced correlation coefficient for camera motion alignment
- Strong ReID: BoT features (bag-of-tricks) with BNNeck
- NSA Kalman: noise-scale-adaptive Kalman filter

#### What the Adapter Extracts
| Signal | Source | Type |
|--------|--------|------|
| Detections | Input + strong ReID features | Detection list |
| Tracks | `self.tracker.tracks` | Track list with features |
| IoU cost | `iou_cost` with ECC-aligned bboxes | `np.ndarray` |
| Appearance cost | `self.metric.distance()` (cosine) | `np.ndarray` |
| ECC transform | Camera alignment matrix | 2x3 matrix |
| Assignments | Cascade matching (by age) | Matches + unmatched |
| Lifecycle | Track state machine | Events |

#### Cost Components
```
components = {
    "iou": iou_cost_with_ecc,
    "appearance": strong_reid_cosine_distance,
}
weights = {"iou": 1 - lambda_, "appearance": lambda_}
```
ECC alignment is logged as metadata, similar to BoT-SORT's CMC.

#### Adapter Complexity
~90 lines of code.

#### Quirks
- Cascade matching (like DeepSORT): per-round results must be captured
- NSA Kalman: noise is adapted based on detection confidence — adapter logs the adapted noise
- AFLink (appearance-free link): optional post-processing that links broken tracks — adapter logs relink decisions if enabled
- GSI (Gaussian-smoothed interpolation): optional post-processing for smoothing — not part of online audit

---

### 2.7 DeepOCSORTAdapter

**Base tracker:** Deep OC-SORT (Maggiolino et al., 2023)
**Repository:** `GerardMaggworkcollino/Deep-OC-SORT`

#### Internal Data Structures
- `KalmanBoxTracker`: extended with appearance features
- `OCSort`: main tracker class (extended from OC-SORT)
- Learned appearance model: trained end-to-end with tracking objective
- Observation-centric momentum: same as OC-SORT
- Cost matrix: combination of IoU (with momentum) and learned appearance

#### What the Adapter Extracts
| Signal | Source | Type |
|--------|--------|------|
| Detections | Input + learned appearance features | Detection list |
| Tracks | `self.trackers` | KalmanBoxTracker list with features |
| IoU cost | `iou_batch()` with OCM | `np.ndarray` |
| Appearance cost | Learned appearance distance | `np.ndarray` |
| Momentum info | `speed_direction`, `last_observation` | Per-track metadata |
| Assignments | `linear_assignment()` | Matches + unmatched |

#### Cost Components
```
components = {
    "iou": iou_cost_with_ocm,
    "appearance": learned_appearance_distance,
}
weights = {"iou": w_iou, "appearance": w_app}
```
Optionally expose raw KF IoU vs. OCM-adjusted IoU for analysis.

#### Adapter Complexity
~90 lines of code.

#### Quirks
- Learned appearance model is trained with the tracker — adapter reads the computed distances, not the model weights
- OCM (observation-centric momentum) modifies bboxes, not costs — same handling as OC-SORT
- Dynamic weight: some implementations adapt IoU/appearance weights based on track state — adapter logs the actual weights used per frame

---

## 3. Cross-Tracker Comparison of Auditable Signals

### 3.1 Information Richness by Tracker

| Tracker | Cost Components | Signals per (track, det) pair | Lifecycle Events | Overall Richness |
|---------|:--------------:|:-----------------------------:|:----------------:|:----------------:|
| SORT | 1 | 3 (IoU, cost, margin) | birth, death | Low |
| DeepSORT | 2 (+gating) | 6 (IoU, appearance, gate, cost, margin, gallery) | birth, confirm, lost, re-id, death | High |
| OC-SORT | 1 (+OCM metadata) | 4 (IoU, momentum info, cost, margin) | birth, death, OCR | Medium |
| ByteTrack | 1 (x2 stages) | 4 per stage (IoU, cost, margin, stage) | birth, death | Medium |
| BoT-SORT | 2 (+CMC metadata) | 7 (IoU, appearance, CMC, pre/post-CMC bbox, cost, margin) | birth, confirm, lost, re-id, death | High |
| StrongSORT | 2 (+ECC +NSA) | 7 (IoU, appearance, ECC, NSA noise, cost, margin, cascade round) | birth, confirm, lost, re-id, death, AFLink | Very High |
| Deep OC-SORT | 2 (+OCM metadata) | 6 (IoU, appearance, momentum, cost, margin, weight) | birth, death, OCR | High |

### 3.2 Failure Attribution Capability by Tracker

| Failure Category | SORT | DeepSORT | OC-SORT | ByteTrack | BoT-SORT | StrongSORT | Deep OC-SORT |
|------------------|:----:|:--------:|:-------:|:---------:|:--------:|:----------:|:------------:|
| detection_miss | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| appearance_ambiguity | N/A (no appearance) | Yes | N/A | N/A | Yes | Yes | Yes |
| occlusion | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| threshold_mismatch | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| motion_surprise | Yes | Yes | Yes* | Yes | Yes* | Yes | Yes* |
| confidence_drop | N/A (no two-stage) | N/A | N/A | Yes | Yes | N/A | N/A |

*For OC-SORT, BoT-SORT, Deep OC-SORT: motion surprise detection accounts for momentum/CMC adjustments.

---

## 4. Adapter Testing Protocol

For each adapter:

### 4.1 Correctness Test
1. Run tracker WITHOUT adapter on MOT17-02
2. Run tracker WITH adapter on MOT17-02
3. Verify: tracking output files are BYTE-IDENTICAL
4. If not identical: adapter is modifying tracker behavior — fix it

### 4.2 Consistency Test
1. From adapter, read `get_cost_matrix().combined`
2. Recompute from components: `sum(weights[k] * components[k] for k in components)`
3. Verify: `allclose(combined, recomputed, atol=1e-6)`
4. If not: adapter is reading wrong matrices — fix it

### 4.3 Completeness Test
1. Count total matches + unmatched from `get_assignments()` across all stages
2. Verify: total matches + unmatched_tracks + unmatched_dets = N_tracks + N_detections
3. Verify: all lifecycle events (births + deaths) are captured

### 4.4 Overhead Test
1. Measure FPS without adapter
2. Measure FPS with adapter (reading all signals)
3. Verify: overhead < 5% FPS
4. If overhead > 5%: profile and optimize adapter

---

*End of tracker adapter specification. This document provides sufficient detail for implementing adapters for all 7 SORT-family trackers.*
