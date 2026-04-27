# BASELINE_INSTANCE_DEFINITION: Per-Tracker Configuration and Source Specification

**Document type:** Exact configuration record for each baseline tracker instance
**Date:** 2026-04-23
**Parent document:** BASELINE_TUNING_PROTOCOL.md

---

## 1. Overview

This document records the exact configuration, source repository, commit hash, and detector used for each of the 7 baseline tracker instances in the AuditTrack evaluation. Every entry is sufficient to reproduce the baseline exactly.

---

## 2. Shared Components (All Trackers)

### 2.1 Detector

| Property | Value |
|----------|-------|
| Model | YOLOX-X |
| Source | https://github.com/ifzhang/ByteTrack |
| Weights | `bytetrack_x_mot17.pth.tar` (ByteTrack-released) |
| Input resolution | 1440x800 |
| Confidence threshold | 0.01 |
| NMS threshold | 0.7 |
| Detection format | Cached to disk; all trackers read identical detections |

### 2.2 ReID Model (for appearance-using trackers)

| Property | Value |
|----------|-------|
| Model | BoT (Bag of Tricks), ResNet50 backbone, BNNeck |
| Source | https://github.com/michuanhaohao/reid-strong-baseline |
| Weights | Market-1501 pretrained |
| Feature dimension | 2048 |
| Input resolution | 256x128 |
| Feature format | Cached to disk alongside detections |

### 2.3 Evaluation Toolkit

| Property | Value |
|----------|-------|
| Tool | TrackEval |
| Source | https://github.com/JonathonLuiten/TrackEval |
| Commit | Latest stable release at experiment time |
| Metrics | HOTA, MOTA, IDF1, IDSW, Frag, FP, FN |

---

## 3. Per-Tracker Instance Definitions

### 3.1 SORT

| Property | Value |
|----------|-------|
| Full name | Simple Online and Realtime Tracking |
| Paper | Bewley et al., ICIP 2016 |
| Repository | https://github.com/abewley/sort |
| Commit hash | `master` branch, commit to be pinned at experiment time |
| Language | Python |
| Detector | Shared YOLOX-X (cached detections) |
| ReID model | None (IoU-only tracker) |
| AuditTrack adapter | `SORTAdapter` |

**Hyperparameters (published defaults):**

| Parameter | Value | Source |
|-----------|-------|--------|
| `max_age` | 1 | Official repo default |
| `min_hits` | 3 | Official repo default |
| `iou_threshold` | 0.3 | Official repo default |

**Cost components exposed:** {iou}
**Assignment stages:** 1

---

### 3.2 DeepSORT

| Property | Value |
|----------|-------|
| Full name | Deep Simple Online and Realtime Tracking |
| Paper | Wojke et al., ICIP 2017 |
| Repository | https://github.com/nwojke/deep_sort |
| Commit hash | `master` branch, commit to be pinned at experiment time |
| Language | Python |
| Detector | Shared YOLOX-X (cached detections) |
| ReID model | Shared BoT ReID (cached features) |
| AuditTrack adapter | `DeepSORTAdapter` |

**Hyperparameters (published defaults):**

| Parameter | Value | Source |
|-----------|-------|--------|
| `max_dist` | 0.2 | Official repo default |
| `nn_budget` | 100 | Official repo default |
| `max_iou_distance` | 0.7 | Official repo default |
| `max_age` | 70 | Official repo default |
| `n_init` | 3 | Official repo default |

**Cost components exposed:** {iou, appearance}
**Assignment stages:** 1 (with cascade matching by track age)

---

### 3.3 OC-SORT

| Property | Value |
|----------|-------|
| Full name | Observation-Centric SORT |
| Paper | Cao et al., CVPR 2023 |
| Repository | https://github.com/noahcao/OC_SORT |
| Commit hash | `master` branch, commit to be pinned at experiment time |
| Language | Python |
| Detector | Shared YOLOX-X (cached detections) |
| ReID model | None (IoU-only with momentum) |
| AuditTrack adapter | `OCSORTAdapter` |

**Hyperparameters (published defaults for MOT17):**

| Parameter | Value | Source |
|-----------|-------|--------|
| `delta_t` | 3 | Paper Table |
| `asso_func` | "iou" | Paper default |
| `inertia` | 0.2 | Paper Table |
| `det_thresh` | 0.6 | Official repo default |
| `max_age` | 30 | Official repo default |
| `min_hits` | 3 | Official repo default |
| `iou_threshold` | 0.3 | Official repo default |
| `use_byte` | False | Official repo default |

**Cost components exposed:** {iou} (momentum embedded in bbox prediction)
**Assignment stages:** 1

---

### 3.4 ByteTrack

| Property | Value |
|----------|-------|
| Full name | ByteTrack: Multi-Object Tracking by Associating Every Detection Box |
| Paper | Zhang et al., ECCV 2022 |
| Repository | https://github.com/ifzhang/ByteTrack |
| Commit hash | `main` branch, commit to be pinned at experiment time |
| Language | Python |
| Detector | Shared YOLOX-X (cached detections) |
| ReID model | None (IoU-only, two-stage) |
| AuditTrack adapter | `ByteTrackAdapter` |

**Hyperparameters (published defaults for MOT17):**

| Parameter | Value | Source |
|-----------|-------|--------|
| `track_thresh` | 0.5 | Paper / official config |
| `track_buffer` | 30 | Paper / official config |
| `match_thresh` | 0.8 | Paper / official config |
| `det_thresh` | 0.01 | Official config (low threshold to get all detections) |
| `frame_rate` | 30 | MOT17 default |

**Cost components exposed:** {iou} (per stage)
**Assignment stages:** 2 (high-confidence + low-confidence)

---

### 3.5 BoT-SORT

| Property | Value |
|----------|-------|
| Full name | BoT-SORT: Robust Associations Multi-Pedestrian Tracking |
| Paper | Aharon et al., 2022 |
| Repository | https://github.com/NirAharon/BoT-SORT |
| Commit hash | `main` branch, commit to be pinned at experiment time |
| Language | Python |
| Detector | Shared YOLOX-X (cached detections) |
| ReID model | Shared BoT ReID (cached features) |
| AuditTrack adapter | `BoTSORTAdapter` |

**Hyperparameters (published defaults for MOT17):**

| Parameter | Value | Source |
|-----------|-------|--------|
| `track_high_thresh` | 0.6 | Official repo config |
| `new_track_thresh` | 0.7 | Official repo config |
| `track_buffer` | 30 | Official repo config |
| `match_thresh` | 0.8 | Official repo config |
| `proximity_thresh` | 0.5 | Official repo config |
| `appearance_thresh` | 0.25 | Official repo config |
| `cmc_method` | "sparseOptFlow" | Official repo config |
| `with_reid` | True | Official repo config |

**Cost components exposed:** {iou, appearance} (CMC as metadata)
**Assignment stages:** 2 (high-confidence with IoU+appearance, low-confidence with IoU-only)

---

### 3.6 StrongSORT

| Property | Value |
|----------|-------|
| Full name | StrongSORT: Make DeepSORT Great Again |
| Paper | Du et al., IEEE TMM 2023 |
| Repository | https://github.com/dyhBUPT/StrongSORT |
| Commit hash | `master` branch, commit to be pinned at experiment time |
| Language | Python |
| Detector | Shared YOLOX-X (cached detections) |
| ReID model | Shared BoT ReID (cached features) |
| AuditTrack adapter | `StrongSORTAdapter` |

**Hyperparameters (published defaults for MOT17):**

| Parameter | Value | Source |
|-----------|-------|--------|
| `ecc` | True | Paper default |
| `mc_lambda` | 0.98 | Paper default |
| `ema_alpha` | 0.9 | Paper default |
| `max_dist` | 0.2 | Inherited from DeepSORT |
| `nn_budget` | 100 | Inherited from DeepSORT |
| `max_age` | 70 | Official repo default |
| `n_init` | 3 | Official repo default |
| `AFLink` | False | Disabled for online-only evaluation |
| `GSI` | False | Disabled for online-only evaluation |

**Cost components exposed:** {iou, appearance} (ECC as metadata)
**Assignment stages:** 1 (with cascade matching by track age)

**Note:** AFLink (appearance-free link) and GSI (Gaussian-smoothed interpolation) are post-processing steps. They are disabled in the main evaluation to compare online tracking only. An ablation with AFLink/GSI enabled is reported separately.

---

### 3.7 Deep OC-SORT

| Property | Value |
|----------|-------|
| Full name | Deep OC-SORT: Multi-Pedestrian Tracking by Observation-Centric Re-Identification |
| Paper | Maggiolino et al., 2023 |
| Repository | https://github.com/GerardMaggworkcollino/Deep-OC-SORT |
| Commit hash | `main` branch, commit to be pinned at experiment time |
| Language | Python |
| Detector | Shared YOLOX-X (cached detections) |
| ReID model | Shared BoT ReID (cached features) -- see note |
| AuditTrack adapter | `DeepOCSORTAdapter` |

**Hyperparameters (published defaults for MOT17):**

| Parameter | Value | Source |
|-----------|-------|--------|
| `w_assoc_emb` | 0.75 | Paper / official config |
| `aw_param` | 0.5 | Paper / official config |
| `delta_t` | 3 | Inherited from OC-SORT |
| `inertia` | 0.2 | Inherited from OC-SORT |
| `det_thresh` | 0.6 | Official repo default |
| `max_age` | 30 | Official repo default |
| `min_hits` | 3 | Official repo default |
| `iou_threshold` | 0.3 | Official repo default |

**Cost components exposed:** {iou, appearance} (momentum embedded in bbox prediction)
**Assignment stages:** 1

**Note on ReID:** Deep OC-SORT natively uses a jointly trained appearance model. In the main experiments, we replace it with the shared BoT ReID features for fair cross-tracker comparison. An ablation with the native appearance model is reported separately.

---

## 4. Commit Hash Policy

All commit hashes will be pinned at the start of the experimental campaign and recorded in a `requirements.txt` or `environment.yml` file. The pinned commits will be:

1. The latest stable release tag, if available
2. Otherwise, the HEAD of the default branch at experiment start date

The exact commits will be filled in at experiment time and appended to this document.

---

## 5. Reproducibility Checklist

For each tracker instance, verify:

- [ ] Source repository cloned at pinned commit
- [ ] Hyperparameters match this document exactly
- [ ] Shared detector produces identical detections (checksum verification)
- [ ] Shared ReID model produces identical features (checksum verification)
- [ ] Tracking output on MOT17-02 matches expected metrics within tolerance
- [ ] AuditTrack adapter produces byte-identical tracking output vs. tracker alone
- [ ] All random seeds fixed (if applicable)

---

*End of baseline instance definition. This document provides the exact specification needed to reproduce each baseline tracker instance.*
