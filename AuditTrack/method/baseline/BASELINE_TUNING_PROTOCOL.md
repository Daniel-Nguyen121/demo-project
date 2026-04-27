# BASELINE_TUNING_PROTOCOL: Standardized Hyperparameter and Evaluation Protocol

**Document type:** Experimental protocol specification
**Date:** 2026-04-23
**Parent document:** AUDITTRACK_FRAMEWORK_DESIGN.md

---

## 1. Unit of Comparison

### 1.1 What Is Being Compared

The evaluation compares:

```
"tracker + AuditTrack wrapper"  vs.  "tracker alone"
```

AuditTrack is a **read-only audit layer**. It does not modify the base tracker's behavior. The comparison is therefore:

- **Same tracking results** (identical output trajectories, identical HOTA/MOTA/IDF1)
- **WITH** audit visibility (cost decomposition, failure attribution, decision traces)
- **WITHOUT** audit visibility (standard tracking metrics only)

### 1.2 What This Means

AuditTrack adds **zero accuracy impact**. It is instrumentation, not modification. The evaluation demonstrates:

1. Tracking accuracy is unchanged (byte-identical output files)
2. The audit layer provides diagnostic information not available from metrics alone
3. The overhead (latency, memory) is within acceptable bounds (<5% FPS reduction)

### 1.3 What Is NOT Being Compared

AuditTrack is NOT a new tracker. We do NOT claim:
- "AuditTrack achieves higher HOTA than ByteTrack"
- "AuditTrack reduces ID switches"
- "AuditTrack improves tracking accuracy"

We claim: "AuditTrack provides structured, faithful diagnostic output that explains WHY each association decision was made and WHERE each tracking error originated."

---

## 2. Hyperparameter Tuning Rules

### 2.1 Default-First Policy

Each tracker uses its **published default hyperparameters** from the original paper or official repository. No per-dataset tuning is allowed in the main experiments.

**Rationale:** Per-dataset tuning confounds tracker capability with tuning effort. A tracker that achieves HOTA=65 with defaults and HOTA=68 with heavy tuning is not necessarily better than one that achieves HOTA=66 with defaults. Since AuditTrack's contribution is diagnostic, not accuracy improvement, fair defaults are essential.

### 2.2 Source of Defaults

For each tracker, the default hyperparameters are taken from:

1. **Primary source:** The official repository's default configuration file or command-line defaults
2. **Secondary source:** The original paper's experimental section (Table of hyperparameters)
3. **Tertiary source:** If neither 1 nor 2 provides defaults for a specific dataset, use MOT17-train validation split for limited tuning (see Section 2.3)

### 2.3 Exception: Missing Defaults

If a tracker has no published defaults for a specific dataset (e.g., OC-SORT does not publish DanceTrack defaults):

1. Use MOT17-train (first half of training sequences) as the validation split
2. Grid search over the critical parameters (see Section 3) with a maximum of **10 configurations**
3. Select the configuration with the best HOTA on the validation split
4. Report the selected configuration explicitly in the results
5. Mark these results with a dagger symbol to indicate non-default parameters

### 2.4 Tuning Budget

- **Maximum configurations per tracker:** 10 (grid search on critical parameters only)
- **Validation split:** MOT17-train (first half: MOT17-02, MOT17-04, MOT17-05)
- **Selection metric:** HOTA (primary), with MOTA as tiebreaker
- **No test-set tuning:** Test-set hyperparameters are frozen before evaluation

---

## 3. Critical Parameters Per Tracker

The following parameters are identified as "critical" -- they have the largest impact on tracking performance and are the only ones subject to tuning (when defaults are unavailable).

### 3.1 SORT

| Parameter | Description | Default | Tuning Range |
|-----------|-------------|---------|-------------|
| `max_age` | Frames before track deletion | 1 | {1, 3, 5} |
| `min_hits` | Hits before track confirmation | 3 | {1, 3, 5} |
| `iou_threshold` | Minimum IoU for valid match | 0.3 | {0.2, 0.3, 0.4} |

### 3.2 DeepSORT

| Parameter | Description | Default | Tuning Range |
|-----------|-------------|---------|-------------|
| `max_dist` | Maximum cosine distance for matching | 0.2 | {0.15, 0.2, 0.3} |
| `nn_budget` | Feature gallery size per track | 100 | {50, 100, 150} |
| `max_iou_distance` | Maximum IoU distance for gating | 0.7 | {0.5, 0.7, 0.9} |

### 3.3 ByteTrack

| Parameter | Description | Default | Tuning Range |
|-----------|-------------|---------|-------------|
| `track_thresh` | Confidence threshold for high-conf detections | 0.5 | {0.4, 0.5, 0.6} |
| `match_thresh` | IoU threshold for matching | 0.8 | {0.7, 0.8, 0.9} |
| `track_buffer` | Frames to keep lost tracks | 30 | {20, 30, 50} |

### 3.4 OC-SORT

| Parameter | Description | Default | Tuning Range |
|-----------|-------------|---------|-------------|
| `delta_t` | Time window for observation-centric momentum | 3 | {1, 3, 5} |
| `asso_func` | Association function | "iou" | {"iou", "giou"} |
| `inertia` | Weight of velocity in cost | 0.2 | {0.1, 0.2, 0.3} |

### 3.5 BoT-SORT

| Parameter | Description | Default | Tuning Range |
|-----------|-------------|---------|-------------|
| `track_high_thresh` | High confidence threshold | 0.6 | {0.5, 0.6, 0.7} |
| `new_track_thresh` | Threshold for new track creation | 0.7 | {0.6, 0.7, 0.8} |
| `proximity_thresh` | Spatial proximity gate | 0.5 | {0.3, 0.5, 0.7} |

### 3.6 StrongSORT

| Parameter | Description | Default | Tuning Range |
|-----------|-------------|---------|-------------|
| `ecc` | Enable ECC camera alignment | True | {True, False} |
| `mc_lambda` | Appearance weight in cascade matching | 0.98 | {0.9, 0.95, 0.98} |
| `ema_alpha` | EMA decay for feature update | 0.9 | {0.8, 0.9, 0.95} |

### 3.7 Deep OC-SORT

| Parameter | Description | Default | Tuning Range |
|-----------|-------------|---------|-------------|
| `w_assoc_emb` | Weight of appearance in association | 0.75 | {0.5, 0.75, 0.9} |
| `aw_param` | Adaptive weighting parameter | 0.5 | {0.3, 0.5, 0.7} |

---

## 4. Shared Detector Policy

### 4.1 Principle

**ALL trackers in the evaluation use the same detector.** This isolates tracker (association) differences from detector differences.

### 4.2 Primary Detector

| Property | Value |
|----------|-------|
| Model | YOLOX-X |
| Weights | COCO-pretrained, ByteTrack-released checkpoint |
| Input resolution | 1440x800 (MOT17), as per ByteTrack defaults |
| Confidence threshold | 0.01 (all detections passed to tracker; tracker applies its own thresholds) |
| NMS threshold | 0.7 |
| Classes | Person (class 0) only |

### 4.3 Alternative Detector (Ablation)

| Property | Value |
|----------|-------|
| Model | YOLOv11-m |
| Weights | COCO-pretrained, Ultralytics checkpoint |
| Configuration | Same confidence/NMS thresholds as primary |
| Purpose | Ablation study to verify conclusions hold across detectors |

### 4.4 Detection Caching

To ensure exact reproducibility:
1. Run the detector once per sequence and cache all detections to disk
2. All trackers read from the same cached detection file
3. The detection file format follows MOTChallenge convention: `frame, -1, x, y, w, h, conf, -1, -1, -1`
4. The cache includes detection features (ReID embeddings) pre-computed by the shared ReID model

### 4.5 Shared ReID Model

For trackers that use appearance features (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT):

| Property | Value |
|----------|-------|
| Model | BoT (Bag of Tricks) with BNNeck, ResNet50 backbone |
| Weights | Market-1501 pretrained (standard MOT ReID model) |
| Feature dimension | 2048 |
| Input resolution | 256x128 |

All appearance-using trackers receive the same ReID features. This isolates the association algorithm from the ReID model quality.

**Exception:** Deep OC-SORT uses a jointly trained appearance model by default. In the main experiments, we use the shared BoT features for fair comparison. In an ablation, we also report Deep OC-SORT with its native appearance model.

---

## 5. Evaluation Datasets

| Dataset | Sequences | Frames | Density | Primary Use |
|---------|-----------|--------|---------|-------------|
| MOT17 | 7 test | ~5,300 | Medium | Main benchmark |
| MOT20 | 4 test | ~2,100 | High (dense crowds) | Density stress test |
| DanceTrack | 40 test | ~40,000 | Medium (complex motion) | Motion/appearance stress test |

### 5.1 Validation Split

- MOT17-train first half (MOT17-02, MOT17-04, MOT17-05): hyperparameter validation
- MOT17-train second half (MOT17-09, MOT17-10, MOT17-11, MOT17-13): development testing
- All test sets: final evaluation only (no tuning)

---

## 6. Evaluation Metrics

### 6.1 Standard Tracking Metrics (from TrackEval)

| Metric | What It Measures |
|--------|-----------------|
| HOTA | Holistic tracking accuracy (detection + association quality) |
| MOTA | Multi-object tracking accuracy (FP, FN, IDSW) |
| IDF1 | Identity F1 score (identity preservation) |
| IDSW | ID switch count |
| Frag | Fragmentation count |
| FP | False positive count |
| FN | False negative count |

### 6.2 AuditTrack Diagnostic Outputs (novel)

| Output | What It Provides |
|--------|-----------------|
| Failure profile | Distribution over 11 root cause categories |
| Dominant component distribution | How often each cost component drives decisions |
| Decision margin statistics | How confident/ambiguous association decisions are |
| Cross-tracker comparison | Side-by-side failure profiles for all 7 trackers |

### 6.3 Reporting Format

For each tracker on each dataset, report:

```
| Tracker | HOTA | MOTA | IDF1 | IDSW | Top Failure Cause | Top Cause % | Mean Margin |
```

AuditTrack adds columns 6-7 (and the full failure profile in the appendix). Columns 1-5 are identical whether or not AuditTrack is used, because AuditTrack does not modify tracking behavior.

---

*End of baseline tuning protocol. This document defines the standardized evaluation conditions for all AuditTrack experiments.*
