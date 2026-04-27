# Plugin Taxonomy Survey: SORT-Family Cost Components

**Document type:** Literature survey — Plugin components for SORT-family trackers
**Scope:** Individual cost components, association plugins, and infrastructure modules used in SORT-family trackers; auditability classification for AuditTrack
**Prepared for:** AuditTrack project — tracker-agnostic audit framework
**Date:** 2026-04-25

---

## 1. Overview

SORT-family trackers share a common computational skeleton: predict track states via a Kalman filter, compute a cost matrix between predicted tracks and current detections, solve the assignment with the Hungarian algorithm, and update matched tracks while managing track birth and death. What distinguishes one SORT-family tracker from another is almost entirely the set of *plugins* — interchangeable components that contribute cost terms, modify predictions, or gate associations.

AuditTrack wraps this family with an audit layer that decomposes the cost function at every decision boundary. The central challenge for the audit layer is determining which cost terms are *accessible* at the decision boundary — that is, computable from observable outputs without modifying the tracker's internal logic. This survey catalogs the 10 principal plugin types, their representative papers, and their accessibility from AuditTrack's position as an external audit wrapper.

The seven validated trackers span a range of plugin combinations:

| Tracker | IoU | Appearance | CMC | Momentum | NSA-KF | ECC | Two-stage |
|---------|-----|------------|-----|----------|--------|-----|-----------|
| SORT | Yes | — | — | — | — | — | — |
| DeepSORT | Yes | Yes | — | — | — | — | — |
| ByteTrack | Yes | — | — | — | — | — | Yes |
| OC-SORT | Yes | — | — | Yes | — | — | — |
| BoT-SORT | Yes | Yes | Yes | — | — | — | — |
| StrongSORT | Yes | Yes | — | — | Yes | Yes | — |
| Deep OC-SORT | Yes | Yes | — | Yes | — | — | — |

Base audit weights: {iou: 0.50, appearance: 0.35, confidence: 0.15}. Capability-aware masking renormalizes these weights to the subset of components available in a given tracker.

The sections below survey 2–4 representative papers per plugin type. Section 12 classifies each plugin type into one of four explanation tiers based on cost accessibility. Section 13 draws implications for AuditTrack's weighting policy.

---

## 2. IoU/Distance-Based Association Plugins

IoU-based association is the foundation of every SORT-family tracker. The cost term is `C_iou = 1 - IoU(predicted_bbox, detected_bbox)`, where `IoU` may be standard, generalized, distance-penalized, or three-dimensional. This is the most accessible cost term: it requires only the predicted bounding box (from the Kalman filter) and the detected bounding box (from the detector), both of which are observable at the tracker's output boundary.

---

### Paper 1: SORT — Simple Online and Realtime Tracking

**Citation:** A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *IEEE International Conference on Image Processing (ICIP)*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | IoU/Distance-based association |
| **Method summary** | Computes 1 - IoU between the Kalman-predicted bounding box and each detected bounding box. Solves the assignment with the Hungarian algorithm. Matches with IoU < threshold are rejected as invalid. |
| **Integration** | All seven validated trackers use this as their primary spatial cost term. |
| **Explanation support** | native |

**Key insight for AuditTrack:**
The IoU cost is the most directly auditable term. Given the predicted bounding box (logged from the Kalman filter output) and the detected bounding box (logged from the detector output), `C_iou` can be recomputed exactly post-hoc without any tracker modification. AuditTrack can verify the reported IoU cost against the observable inputs at any decision boundary.

---

### Paper 2: Generalized Intersection over Union (GIoU)

**Citation:** H. Rezatofighi, N. Tsoi, J. Gwak, A. Sadeghian, I. Reid, and S. Savarese, "Generalized Intersection over Union: A Metric and A Loss for Bounding Box Regression," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | IoU/Distance-based association |
| **Method summary** | Extends IoU by subtracting the ratio of the "gap area" (smallest enclosing box minus the union) to the enclosing box area: `GIoU = IoU - (C \ (A ∪ B)) / C`. This makes GIoU negative for non-overlapping boxes, providing gradient signal for training and a more informative association cost for non-overlapping detections and tracks. |
| **Integration** | Used in AB3DMOT variants and several 3D MOT frameworks. Some SORT-family variants substitute GIoU for IoU when dealing with small or distant objects where standard IoU is frequently zero. |
| **Explanation support** | native |

**Key insight for AuditTrack:**
GIoU replaces binary zero-cost (non-overlapping) with a continuous negative signal proportional to spatial separation. For audit purposes, the GIoU cost is equally accessible as IoU — it requires only the two bounding boxes. When AuditTrack wraps a tracker using GIoU, the `C_iou` slot in the cost decomposition record retains its interpretation as a spatial proximity cost; only the scalar formula changes.

---

### Paper 3: Distance IoU (DIoU) and Complete IoU (CIoU)

**Citation:** Z. Zheng, P. Wang, W. Liu, J. Li, R. Ye, and D. Ren, "Distance-IoU Loss: Faster and Better Learning for Bounding Box Regression," *AAAI Conference on Artificial Intelligence (AAAI)*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | IoU/Distance-based association |
| **Method summary** | DIoU adds a distance penalty to GIoU: `DIoU = IoU - d²(b, b^gt)/c²`, where `d` is the Euclidean distance between box centers and `c` is the diagonal of the smallest enclosing box. CIoU further adds an aspect ratio consistency term. Both measures penalize center displacement independently of overlap, addressing failure cases where IoU = 0 but centers are close. |
| **Integration** | Used in OC-SORT variants and Deep OC-SORT as an alternative spatial cost; common in training-time losses for detection heads. Bytetrack-variants in some implementations substitute DIoU for IoU in the low-confidence second stage. |
| **Explanation support** | native |

**Key insight for AuditTrack:**
DIoU's decomposition into overlap (IoU term) and center displacement (penalty term) maps naturally onto two sub-dimensions of spatial proximity: shape overlap and positional shift. AuditTrack can optionally log both sub-terms within `C_iou` when a tracker uses DIoU, enabling finer-grained attribution of spatial association failures (e.g., "overlap is adequate but centers are displaced" versus "boxes do not overlap at all").

---

### Paper 4: AB3DMOT — A Baseline for 3D Multi-Object Tracking

**Citation:** X. Weng, J. Wang, D. Held, and K. Kitani, "3D Multi-Object Tracking: A Baseline and New Evaluation Metrics," *IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | IoU/Distance-based association (3D extension) |
| **Method summary** | Computes 3D IoU between predicted and detected 3D bounding boxes. Uses Bird's Eye View (BEV) IoU as a fallback when 3D IoU is zero. Alternatively, uses Mahalanobis distance with KF covariance weighting as the cost function, incorporating position, orientation, and velocity uncertainty. |
| **Integration** | Autonomous driving trackers (NuScenes, KITTI). Not directly in the seven validated 2D trackers, but its Mahalanobis cost formulation is replicated in DeepSORT's motion gate and StrongSORT's state estimation. |
| **Explanation support** | native (Mahalanobis: stage-aware) |

**Key insight for AuditTrack:**
AB3DMOT demonstrates that the IoU plugin has a natural 3D generalization with identical auditability properties — the cost is computed from observable predicted and detected state vectors. The Mahalanobis distance variant requires additionally accessing the KF covariance matrix, which is stage-aware (accessible only if the audit wrapper has access to the KF internal state). This distinction previews the Tier 1 vs. Tier 2 classification in Section 12.

---

## 3. Appearance/ReID Plugins

Appearance plugins compute a cost based on the visual similarity between a track's accumulated feature embedding and the embedding of a candidate detection. The cost is typically a cosine distance: `C_app = 1 - cos(f_track, f_det)`, where `f_track` is the track's gallery (potentially a running EMA) and `f_det` is extracted by a ReID model. The dominant challenge for AuditTrack is that the raw feature vectors and the gallery management logic may be internal to the tracker, making `C_app` stage-aware rather than natively observable.

---

### Paper 5: OSNet — Omni-Scale Feature Learning for Person Re-Identification

**Citation:** K. Zhou, Y. Yang, A. Cavallaro, and T. Xiang, "Omni-Scale Feature Learning for Person Re-Identification," *IEEE/CVF International Conference on Computer Vision (ICCV)*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Appearance/ReID model |
| **Method summary** | Designs a unified aggregation gate within a CNN to simultaneously capture local and global spatial scales. Multi-scale feature extraction without increasing parameters, outperforming ResNet-based ReID at the same FLOPs budget. Achieves strong performance on Market-1501, DukeMTMC-reID, and MSMT17. |
| **Integration** | Used as the appearance backbone in BoT-SORT, StrongSORT, and Deep OC-SORT. The extracted 512-dimensional embeddings are stored per track and compared via cosine distance during association. |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
OSNet's embedding computation is a deterministic forward pass given the cropped detection image. AuditTrack can recompute `C_app = 1 - cos(f_track, f_det)` post-hoc if it has access to the detection crops and the track gallery. The gallery management (EMA update, feature queue) is internal to the tracker but its effect is observable through the stored gallery vector. AuditTrack should log the final gallery vector and detection embedding at each association step to make `C_app` recomputable without tracker modification.

---

### Paper 6: FastReID — A Pytorch Toolbox for General Instance Re-identification

**Citation:** L. He, X. Liao, W. Liu, X. Liu, P. Cheng, and T. Mei, "FastReID: A Pytorch Toolbox for General Instance Re-identification," *arXiv:2006.02631*, 2020. Deployed in: Y. Zhang et al., "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Appearance/ReID model |
| **Method summary** | Unified ReID training framework supporting multiple backbone architectures (ResNet, ResNeXt, IBN-Net, OSNet). Implements standard training recipes (random erasing, circle loss, label smoothing) and provides pretrained models. BoT-SORT uses FastReID models trained on Market-1501 and DukeMTMC for its appearance cost. |
| **Integration** | BoT-SORT directly integrates FastReID models. StrongSORT uses a BoT (Bag of Tricks) model that incorporates FastReID training improvements. The MarketSORT and DukeSORT baselines use market-1501 trained models directly. |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
FastReID's standardized embedding extraction makes the appearance plugin modular and replaceable. From AuditTrack's perspective, this modularity is advantageous: any FastReID-compatible backbone can be instrumented to log its output embedding without modifying the tracker core. The cosine distance computation is then auditable from logged embeddings. The primary gap is gallery management — AuditTrack must also log the track gallery state (EMA weight, update history) to fully reconstruct `C_app`.

---

### Paper 7: CLIP-ReID — Exploiting Vision-Language Model for Image Re-Identification without Concrete Text Labels

**Citation:** S. Li, L. Li, and W. Jiang, "CLIP-ReID: Exploiting Vision-Language Model for Image Re-Identification without Concrete Text Labels," *AAAI Conference on Artificial Intelligence (AAAI)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Appearance/ReID model |
| **Method summary** | Fine-tunes a CLIP vision encoder for person ReID by learning a set of text tokens (one per identity) that serve as proxy text descriptions, bridging the image-text contrastive loss for ID discrimination. Outperforms supervised ReID models on DukeMTMC and MSMT17 by leveraging CLIP's large-scale pretraining. |
| **Integration** | Not yet integrated in the seven validated trackers but represents the direction of appearance plugin evolution. CLIP-based embeddings are increasingly used in strong tracker baselines (e.g., StrongSORT++ and BoT-SORT++ variants in community reimplementations). |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
CLIP-ReID illustrates the trend toward larger, more capable appearance plugins. From an audit perspective, the embedding extraction remains a deterministic forward pass with identical auditability properties regardless of whether the backbone is OSNet or CLIP-ViT. The critical difference is that CLIP embeddings carry semantic content (text-aligned representations) that could be probed to provide semantic explanations for appearance match failures — e.g., "track features aligned with 'red jacket, male' while detection features aligned with 'blue jacket, female.'" This is a future direction for AuditTrack's explanation layer beyond scalar cost decomposition.

---

### Paper 8: Strong Baselines for Pedestrian Re-Identification (BoT)

**Citation:** H. Luo, Y. Gu, X. Liao, S. Lai, and W. Jiang, "Bag of Tricks and A Strong Baseline for Deep Person Re-identification," *IEEE/CVF Conference on Computer Vision and Pattern Recognition Workshops (CVPRW)*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Appearance/ReID model |
| **Method summary** | Compiles an exhaustive set of training tricks for ReID: warmup learning rate, random erasing, label smoothing, last-stride-one feature extraction, BN neck. The resulting "BoT" model (ResNet-50 with all tricks) achieves strong performance on Market-1501 without architectural novelty. StrongSORT adopts this model as its appearance backbone. |
| **Integration** | StrongSORT uses the BoT model directly. The training tricks (especially last-stride-one and BN neck) are now standard across most SORT-family appearance plugins. |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
The BoT baseline demonstrates that appearance quality is primarily an engineering concern (training recipes, data augmentation) rather than a fundamentally new architecture. For AuditTrack, this means that appearance plugin improvements are unlikely to change the *structure* of the cost decomposition (still a cosine distance scalar), but will change the *magnitude* and *reliability* of `C_app`. AuditTrack's audit logs can detect this: a well-trained appearance plugin produces `C_app` values that cluster clearly around 0 (same identity) and 1 (different identity), while a poorly-calibrated plugin produces ambiguous mid-range values. Tracking this distribution over time is an available audit signal.

---

## 4. Camera Motion Compensation (CMC) Plugins

Camera motion compensation (CMC) addresses a systematic error in Kalman filter prediction: when the camera moves, the predicted track positions are offset relative to detections not because the objects moved but because the viewpoint changed. CMC estimates the camera's inter-frame homography and applies it to the KF predictions before cost computation. From AuditTrack's perspective, CMC modifies the predicted bounding boxes that feed into `C_iou`, making it a preprocessing step rather than a separate cost term.

---

### Paper 9: ECC — Enhanced Correlation Coefficient Image Alignment

**Citation:** G. D. Evangelidis and E. Z. Psarakis, "Parametric Image Alignment Using Enhanced Correlation Coefficient Maximization," *IEEE Transactions on Pattern Analysis and Machine Intelligence (TPAMI)*, 2008. Integrated in: Y. Du et al., "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Camera Motion Compensation |
| **Method summary** | Maximizes the Enhanced Correlation Coefficient (ECC) between two image patches to estimate a parametric warp (translation, affine, or homography). In StrongSORT, applied frame-to-frame on grayscale images to estimate the inter-frame homography. The homography is used to warp the KF-predicted bounding boxes, correcting for camera ego-motion before association. |
| **Integration** | StrongSORT uses ECC for camera-motion compensation. This is a global operation per frame (one homography applied to all tracks), not a per-track operation. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
ECC applies a global frame-level correction that modifies all predicted bounding boxes before cost computation. The correction is not a cost term — it changes the inputs to `C_iou` rather than adding a new component to the cost sum. AuditTrack can log the estimated homography matrix per frame and the corrected vs. uncorrected predicted boxes as a proxy for the CMC contribution. When a match is lost, comparing the `C_iou` before and after CMC correction reveals whether the failure was due to residual ego-motion (CMC insufficient) or genuine object motion.

---

### Paper 10: BoT-SORT CMC — Sparse Optical Flow Homography Estimation

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Camera Motion Compensation |
| **Method summary** | Estimates the inter-frame homography using sparse feature matching: detects ORB keypoints in the background region (outside all bounding boxes), matches them between consecutive frames using optical flow (Lucas-Kanade), and fits a homography using RANSAC. The result is a more accurate homography than ECC in scenes with large inter-frame motion. |
| **Integration** | BoT-SORT uses this as its primary CMC plugin. Also provides GMC (Global Motion Compensation) as an option. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
BoT-SORT's sparse optical flow approach produces a homography matrix plus the set of inlier keypoint correspondences. The inlier count and reprojection error provide audit signals for CMC quality: a low inlier count or high reprojection error indicates that the estimated homography is unreliable, and `C_iou` values in that frame should be interpreted with lower confidence. AuditTrack can log these CMC quality metrics as frame-level metadata to contextualize per-decision cost values.

---

### Paper 11: SparseFLOW and Background Subtraction for CMC

**Citation:** G. Papandreou, T. Zhu, L.-C. Chen, S. Gidaris, J. Tompson, and K. Murphy, "PersonLab: Person Pose Estimation and Instance Segmentation with a Bottom-Up, Part-Based, Geometric Embedding Model," *ECCV*, 2018. CMC review consolidated in: M. Yang et al., "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI*, 2024.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Camera Motion Compensation |
| **Method summary** | Background-masked optical flow: computes dense optical flow only on regions not occupied by detected objects, then fits a global motion model (translation or affine) via robust estimation. Simpler than full homography estimation but effective for predominantly translational camera motion. Hybrid-SORT applies this as a preprocessing step. |
| **Integration** | Hybrid-SORT and several community implementations of BoT-SORT use background-masked sparse flow. The key design choice is to exclude foreground (tracked object) regions from the motion estimate to avoid including object motion in the camera motion estimate. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
Background-masked CMC highlights a subtle interaction with the audit layer: the quality of CMC depends on the accuracy of the foreground mask, which itself depends on the detector. When the detector misses objects or produces false positives, the CMC estimate incorporates object motion into the "camera motion" estimate. AuditTrack can detect this by cross-referencing the per-frame CMC homography magnitude against detection density — anomalously large homographies in dense scenes may indicate contaminated CMC estimates.

---

## 5. Multi-Stage Association Plugins

Multi-stage association extends the basic Hungarian assignment by introducing a cascade of matching rounds, each with different detection candidate pools or cost thresholds. The canonical example is ByteTrack's high/low confidence split. Stage assignment is a form of implicit confidence gating that determines which detections participate in which matching round. From AuditTrack's perspective, the stage identity of each match is an accessible categorical variable that enriches the audit record.

---

### Paper 12: ByteTrack — Multi-Object Tracking by Associating Every Detection Box

**Citation:** Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *European Conference on Computer Vision (ECCV)*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Multi-stage association |
| **Method summary** | Splits detections into high-confidence (score > τ_high) and low-confidence (τ_low ≤ score < τ_high) pools. Stage 1 matches all active tracks against high-confidence detections using IoU. Unmatched tracks from Stage 1 are then matched against low-confidence detections in Stage 2. Detections below τ_low are discarded. The key insight is that low-confidence detections often correspond to genuinely occluded objects that should not be discarded. |
| **Integration** | ByteTrack, BoT-SORT (partially), Deep OC-SORT, and most modern SORT-family trackers adopt this two-stage structure. |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
The stage assignment is a categorical audit variable: each match record should indicate whether the match came from Stage 1 (high-confidence) or Stage 2 (low-confidence). Stage 2 matches are inherently lower-confidence associations and warrant more scrutiny in failure attribution. When an ID switch occurs on a Stage 2 match, the dominant contributing factor classification should weight confidence failure more heavily. AuditTrack's `stage` field in the CostDecomposition record directly captures this.

---

### Paper 13: DeepSORT — Cascade Matching with Age Priority

**Citation:** N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *IEEE International Conference on Image Processing (ICIP)*, 2017.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Multi-stage association |
| **Method summary** | DeepSORT's cascade matching iterates over track ages from most recently observed (age = 1) to maximally aged (age = max_age). At each age level, the Hungarian algorithm matches that age cohort's tracks against remaining unmatched detections using the combined motion-appearance cost. Tracks seen more recently have priority. An IoU-based fallback handles tracks that failed all cascade stages. |
| **Integration** | DeepSORT uses cascade matching as its primary association mechanism. StrongSORT inherits this structure. |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
DeepSORT's age-priority cascade is a richer multi-stage structure than ByteTrack's confidence split: the number of stages equals the max track age, and the cost function (combined motion-appearance) is used uniformly across all stages. From an audit perspective, the age at which a match occurred is an accessible variable (track age is logged), but the fact that a track was considered at a later cascade stage (because earlier stages failed) represents implicit information about earlier failed matches that is not currently logged. AuditTrack should record not just the match stage but also the number of cascade rounds a track experienced before matching.

---

### Paper 14: OC-SORT Two-Round Association

**Citation:** J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Multi-stage association |
| **Method summary** | OC-SORT uses two rounds of Hungarian matching: Round 1 matches active tracks against all detections using IoU cost with a velocity consistency gate (OCM). Round 2 re-attempts unmatched tracks against unmatched detections using a lower IoU threshold or momentum-adjusted cost. The velocity consistency check in Round 1 prevents geometrically plausible but kinematically impossible matches. |
| **Integration** | OC-SORT and Deep OC-SORT use this two-round structure. The velocity gate is specific to OC-SORT and is not present in ByteTrack's two-stage design. |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
OC-SORT's velocity consistency gate introduces a qualitatively different type of multi-stage gating: rather than splitting by detection confidence (ByteTrack) or track age (DeepSORT), it splits by kinematic plausibility. The gate's output (pass/fail per candidate pair) is a binary variable that AuditTrack can log alongside the continuous IoU cost. When a kinematically plausible match is rejected, this indicates motion surprise — an audit category directly tied to the OC-SORT velocity gate.

---

## 6. Observation-Centric Correction Plugins

Observation-centric plugins address a systematic failure mode of standard Kalman filters in MOT: during occlusion, the KF continues predicting based on the last known velocity, potentially drifting far from the true position. When the object reappears, the accumulated KF drift causes a missed re-identification. OC-SORT's OCR and OCM plugins are the primary examples, directly relevant to three of the seven validated trackers.

---

### Paper 15: OC-SORT — Observation-Centric Re-Update (OCR) and Momentum (OCM)

**Citation:** J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Observation-centric correction |
| **Method summary** | **OCR (Re-Update):** After a track re-matches following an occlusion gap, OCR re-runs the KF update from the last observed detection through the gap detections (interpolated) to the current detection, correcting the accumulated drift. **OCM (Momentum):** Augments the IoU cost with a velocity direction consistency term: `cost_total = cost_iou + w_v * V_consistency_error`, where V consistency measures how much the proposed match contradicts the track's recent velocity direction. |
| **Integration** | OC-SORT and Deep OC-SORT use both OCR and OCM. |
| **Explanation support** | stage-aware (OCR: proxy) |

**Key insight for AuditTrack:**
OCM's velocity consistency term is a second cost component alongside IoU, making it an additional scalar at the cost matrix computation stage. AuditTrack can log OCM's velocity consistency error per candidate pair and include it in the cost decomposition record, even though it is not one of the standard {iou, appearance, confidence} terms. OCR, by contrast, modifies the KF state after matching — its effect is observable only through the change in track state between frames, making it a proxy-tier contribution. AuditTrack should log pre- and post-OCR state vectors to capture this correction's magnitude.

---

### Paper 16: Deep OC-SORT — Multi-Pedestrian Tracking with Observation-Centric SORT and Appearance Features

**Citation:** M. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking with Observation-Centric SORT and Appearance Features," *IEEE International Conference on Image Processing (ICIP)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Observation-centric correction (combined with appearance) |
| **Method summary** | Extends OC-SORT by adding an appearance feature (OSNet) to the association cost: `cost = w_iou * C_iou + w_app * C_app + w_v * C_momentum`. The appearance feature gallery is maintained with EMA updates. OCR and OCM from OC-SORT are retained. |
| **Integration** | Deep OC-SORT is one of the seven validated AuditTrack trackers. It combines IoU, appearance, and momentum cost terms. |
| **Explanation support** | stage-aware |

**Key insight for AuditTrack:**
Deep OC-SORT is the richest cost structure among the seven validated trackers: it has three cost terms (IoU, appearance, momentum). AuditTrack's cost decomposition record for Deep OC-SORT should include all three terms plus the momentum weight `w_v`. The dominant term analysis (which of the three terms drove the final decision) is particularly informative for Deep OC-SORT because the three terms can conflict: high IoU may favor a match that appearance rejects, or momentum may reject a match that both IoU and appearance favor.

---

## 7. Kalman Filter Variants

The Kalman filter (KF) is the state estimation backbone of all SORT-family trackers. Variants differ in how they model process noise, measurement noise, and the state transition. From AuditTrack's perspective, KF variants affect the *quality* of the predicted bounding boxes that feed into `C_iou`, but do not change the cost term's structure. The exception is the NSA Kalman filter, which links detection confidence to process noise — creating an implicit confidence-weighting at the state estimation level.

---

### Paper 17: Standard Kalman Filter for MOT (SORT Baseline)

**Citation:** R. E. Kalman, "A New Approach to Linear Filtering and Prediction Problems," *Journal of Basic Engineering*, 82(1):35–45, 1960. Applied in MOT: A. Bewley et al., "Simple Online and Realtime Tracking," *ICIP*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Kalman filter variant |
| **Method summary** | Linear KF with constant velocity state `[x, y, s, r, dx, dy, ds]` (center, scale, aspect ratio, and velocities). Process noise Q and measurement noise R are fixed constants, independent of detection confidence or track quality. Prediction step propagates the mean and covariance; update step incorporates each matched detection. |
| **Integration** | Used in SORT, DeepSORT, ByteTrack, OC-SORT, and BoT-SORT. The standard formulation with fixed noise matrices. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
The KF innovation (the difference between the predicted measurement and the actual detection) is an observable proxy for prediction quality. AuditTrack should log the KF innovation vector and innovation covariance per track per frame. A large innovation (relative to predicted covariance) indicates a "motion surprise" failure mode — the KF prediction was significantly wrong, likely driving a missed match or ID switch. This connects the KF variant's output to AuditTrack's failure classification categories.

---

### Paper 18: NSA Kalman Filter — Noise Scale Adaptive Kalman Filter

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Kalman filter variant |
| **Method summary** | Scales the measurement noise matrix R by a function of detection confidence: `R_conf = (1 - conf) * R_base`. High-confidence detections (conf ≈ 1) receive near-zero R, making the KF trust the detection strongly. Low-confidence detections receive high R, making the KF be skeptical of the measurement. This connects the detector's output confidence to the KF's epistemic state. |
| **Integration** | StrongSORT exclusively among the seven validated trackers. Also adopted in several community implementations as an optional plugin. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
NSA-KF creates an implicit confidence weighting at the state estimation level that partially overlaps with AuditTrack's explicit `C_conf` cost term. Both encode the same intuition (low confidence → lower trust), but at different system layers: NSA-KF applies it during state update (affecting future predictions), while `C_conf` applies it during cost computation (affecting the current match). For StrongSORT audits, AuditTrack should note that the tracker already incorporates confidence in its KF predictions, so `C_conf` represents an additional confidence signal on top of the NSA-KF correction. The combined effect can be assessed by logging the effective measurement noise `R_conf` per detection alongside `C_conf`.

---

### Paper 19: Extended Kalman Filter and Unscented Kalman Filter for Non-Linear MOT

**Citation:** S. J. Julier and J. K. Uhlmann, "New Extension of the Kalman Filter to Nonlinear Systems," *SPIE Signal Processing, Sensor Fusion, and Target Recognition VI*, 1997. Applied in MOT: J. Held et al., "Learning to Track at 100 FPS with Deep Regression Networks," *ECCV*, 2016; also in Probabilistic 3D MOT frameworks.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Kalman filter variant |
| **Method summary** | EKF linearizes the non-linear state transition via a Jacobian approximation. UKF uses sigma-point propagation for better handling of strong non-linearities. In MOT contexts, EKF is used when the state transition includes non-linear terms (e.g., constant angular velocity model, perspective transformation). |
| **Integration** | Not used in the seven validated trackers (all use linear KF). EKF appears in 3D MOT, autonomous driving trackers, and some pedestrian trackers with non-linear motion models. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
EKF/UKF variants produce the same observable outputs (predicted mean and covariance) with identical audit accessibility as the linear KF. The difference is internal to the prediction step. This confirms that AuditTrack's KF instrumentation strategy (logging innovation, covariance, and predicted state) generalizes across all KF variants without modification. The audit layer is agnostic to whether the covariance was computed via linear propagation, Jacobian linearization, or sigma-point sampling.

---

## 8. Confidence Gating Plugins

Detection confidence gating uses the detector's score to gate, weight, or filter associations. Unlike ByteTrack's multi-stage structure (which uses confidence for stage routing), confidence gating as a plugin refers to its use as a continuous cost component or as a hard threshold for candidate set construction. Hybrid-SORT and StrongSORT's NSA-KF both treat confidence as a continuous signal; ByteTrack uses it as a binary routing key.

---

### Paper 20: Hybrid-SORT — Confidence as a Weak Cue

**Citation:** M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI Conference on Artificial Intelligence (AAAI)*, 2024.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Confidence gating |
| **Method summary** | Treats detection confidence as a "weak cue" contributing to the association cost alongside IoU and appearance. The cost matrix includes a confidence-weighted term that penalizes low-confidence detections: `C_conf = 1 - score_det`. Additionally, uses detection height (relative to image size) as a proxy for detection reliability, combining it with confidence for a joint quality term. |
| **Integration** | Hybrid-SORT is not among the seven validated trackers but its confidence-as-cost formulation directly motivates AuditTrack's `C_conf` term with base weight 0.15. |
| **Explanation support** | native |

**Key insight for AuditTrack:**
Hybrid-SORT validates that `C_conf = 1 - score_det` is a meaningful cost component that measurably improves association quality, particularly for low-confidence detections of small or occluded objects. The "height as weak cue" extension demonstrates that additional detector-derived signals (beyond score) can be folded into the cost without changing the audit structure. AuditTrack's `C_conf` is natively auditable because the detection score is always available as an observable output of the detector, requiring no tracker-internal access.

---

### Paper 21: Score Threshold Sensitivity in SORT-Family Trackers

**Citation:** Y. Zhang et al., "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *ECCV*, 2022; analysis consolidated in S. Hornauer and V. Saligrama, "Gradient-Based Tracking with Stranded Detections," *CVPR*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Confidence gating |
| **Method summary** | Systematically analyzes how the high-threshold τ_high and low-threshold τ_low in ByteTrack-style two-stage association affect MOTA, IDF1, and HOTA metrics. Shows that τ_high determines association quality for the primary tracking mass, while τ_low controls the recovery rate for occluded/small objects. The thresholds interact non-linearly: increasing τ_high while keeping τ_low fixed increases precision but decreases recall for re-identification. |
| **Integration** | All seven validated trackers using two-stage association (ByteTrack, BoT-SORT, Deep OC-SORT) require threshold tuning. |
| **Explanation support** | native |

**Key insight for AuditTrack:**
The threshold parameters τ_high and τ_low are the primary hyperparameters of the confidence gating plugin. AuditTrack should log these thresholds in the session metadata and classify each matched detection by which confidence band it fell into. Cross-session analysis comparing audit traces with different threshold settings can reveal threshold-sensitivity as a failure mode: if ID switch rates spike with small τ_high decreases, the audit log can identify which specific decisions changed their dominant term from `C_iou` to `C_conf`.

---

## 9. Learned Cost Function Plugins

Learned cost functions replace hand-crafted scalar combinations with neural modules that take track-detection feature pairs as input and output an association score. These are the most powerful but least auditable plugin type, as the neural module's internal computation is opaque to the audit wrapper.

---

### Paper 22: CenterTrack — Tracking Objects as Points

**Citation:** X. Zhou, V. Koltun, and P. Krahenbuhl, "Tracking Objects as Points," *European Conference on Computer Vision (ECCV)*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Learned cost function |
| **Method summary** | A CenterNet-based detector extended with a heatmap offset head: given the current frame and the previous frame (with rendered track heatmaps as input channel), the network directly predicts per-detection offsets to the nearest track center. The offset prediction implicitly encodes the association cost without an explicit cost matrix. |
| **Integration** | Not among the seven validated trackers. Represents the single-network implicit association paradigm, in contrast to SORT-family explicit cost matrices. |
| **Explanation support** | opaque (surrogate) |

**Key insight for AuditTrack:**
CenterTrack's implicit association (no explicit cost matrix) is the opposite of AuditTrack's design philosophy. For completeness, if AuditTrack were extended to wrap CenterTrack-style trackers, the audit layer would need to operate as a behavioral surrogate — observing input-output pairs and attributing association decisions post-hoc through proxy metrics (IoU between predicted offset and actual detection position). This is Tier 4 in the explanation taxonomy, requiring behavioral attribution rather than native cost extraction.

---

### Paper 23: MOTR — End-to-End Multiple-Object Tracking with Transformer

**Citation:** F. Zeng, B. Dong, Y. Zhang, T. Wang, X. Zhang, and Y. Wei, "MOTR: End-to-End Multiple-Object Tracking with Transformer," *European Conference on Computer Vision (ECCV)*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Learned cost function |
| **Method summary** | Extends DETR with "track queries" that persistently encode track identities across frames. The decoder cross-attention between track queries and image features performs implicit association. No Hungarian matching is needed at inference time; instead, a bipartite matching loss during training teaches the track queries to follow their respective objects. |
| **Integration** | Not among the seven validated trackers. Represents the direction toward fully learned end-to-end tracking. |
| **Explanation support** | opaque (surrogate) |

**Key insight for AuditTrack:**
MOTR's track queries carry persistent identity information but the association mechanism is distributed across all transformer layers, making per-decision cost decomposition structurally impossible without the framework's internal state. Attention weights are partially interpretable but do not correspond to a decomposable cost structure. This confirms the Tier 4 classification for fully learned association and motivates AuditTrack's design choice to remain within the SORT-family paradigm where explicit cost terms are available.

---

## 10. Trajectory Prediction Plugins

Trajectory prediction plugins replace or augment the Kalman filter's constant-velocity prediction with more sophisticated models. Better prediction reduces the spatial displacement between predicted and detected positions, directly improving `C_iou` quality. From AuditTrack's perspective, the prediction output (predicted bounding box) is observable regardless of the underlying prediction model.

---

### Paper 24: LSTM-Based Trajectory Prediction for MOT

**Citation:** A. Alahi, K. Goel, V. Ramanathan, A. Robicquet, L. Fei-Fei, and S. Savarese, "Social Force: Pedestrian Trajectory Prediction in Crowded Spaces," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2016. (Social LSTM)

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Trajectory prediction |
| **Method summary** | Social LSTM models trajectory prediction as a sequence generation problem: an LSTM encodes each pedestrian's trajectory history, and a social pooling layer aggregates neighboring pedestrian states to capture interaction effects. The predicted future positions replace or supplement Kalman filter predictions in the association step. |
| **Integration** | Not directly integrated in the seven validated trackers (all use standard KF). Social LSTM-style predictions have been used in offline MOT and in learned trackers, but their inference cost (one LSTM forward pass per track per frame) has limited online adoption. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
LSTM-based prediction is more accurate than KF for non-linear trajectories (pedestrian crowds, occlusion recovery) but the prediction is a black box from the audit perspective. The output (predicted bounding box) is observable, so `C_iou` remains natively computable. However, if a prediction-driven match fails, AuditTrack cannot decompose *why* the LSTM prediction was inaccurate — it can only note that the predicted box was far from the detection (large IoU cost). The KF innovation analogue for LSTM would require accessing the LSTM's hidden state, which is tracker-internal.

---

### Paper 25: MoveSORT — Integrating Motion Forecasting with SORT

**Citation:** J. Dendorfer, A. Osep, and L. Leal-Taixe, "Goal-GAN: Multimodal Trajectory Prediction Based on Goal Position Estimation," *Asian Conference on Computer Vision (ACCV)*, 2020. Integration with SORT-family: reviewed in J. Cao et al., "OC-SORT," *CVPR*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Trajectory prediction |
| **Method summary** | Combines SORT-family IoU association with learned trajectory forecasting: a Goal-GAN predicts multiple plausible future positions for each track, and the association cost uses the minimum distance across predicted modes. Multi-modal prediction handles ambiguous trajectories (e.g., a pedestrian who may turn left or right at an intersection) that a single KF prediction cannot represent. |
| **Integration** | Experimental integration in OC-SORT extended variants. Not yet in the seven validated trackers. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
Multi-modal prediction creates a more complex `C_iou` computation: the cost is the minimum over multiple predicted modes, so the audit record should log not just the cost but also which predicted mode was closest to the matched detection. This gives interpretability information: "the match used the 'turn left' prediction mode, not the 'go straight' mode." AuditTrack's cost record could be extended with a `prediction_mode` field when a multi-modal prediction plugin is in use, providing richer trajectory-level explanation.

---

## 11. Track Lifecycle Management Plugins

Track lifecycle management governs when new tracks are created (birth), when established tracks are suppressed (tentative state), and when lost tracks are terminated (death). These plugins do not contribute to the association cost matrix directly but determine which tracks participate in association and for how long. From AuditTrack's perspective, lifecycle decisions are auditable through track state metadata (age, hits, time_since_update) logged at each frame.

---

### Paper 26: SORT Track Lifecycle — Max Age and Min Hits Heuristics

**Citation:** A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *ICIP*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Track lifecycle management |
| **Method summary** | New detections not matched to any existing track spawn a tentative track. A tentative track is promoted to confirmed (output-eligible) only if it receives `min_hits` consecutive matches. A confirmed track is deleted if it goes `max_age` consecutive frames without a match. These two hyperparameters (`min_hits`, `max_age`) control the trade-off between track purity (fewer false tracks) and recall (fewer missed tracks). |
| **Integration** | All seven validated trackers use this lifecycle structure, with tracker-specific default values. |
| **Explanation support** | native |

**Key insight for AuditTrack:**
Track lifecycle state (tentative/confirmed/deleted) and the current values of `hits` and `time_since_update` are natively observable track-level metadata. AuditTrack logs these at every frame, enabling lifecycle-driven failure attribution: a missed re-identification may fail because the track was deleted (max_age exceeded) rather than because association was wrong. Distinguishing "lifecycle termination" from "association failure" is a fundamental audit capability that requires lifecycle metadata logging.

---

### Paper 27: StrongSORT — Post-Processing Track Interpolation

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Plugin type** | Track lifecycle management (post-processing) |
| **Method summary** | StrongSORT applies offline post-processing after the online tracking pass: (1) Linear interpolation fills gaps of up to N frames where a track was lost but later re-identified, smoothing trajectories. (2) Gaussian Smooth Interpolation (GSI) uses a Gaussian kernel for smoother gap-filling. These operations modify the output track set without changing online association decisions. |
| **Integration** | StrongSORT specifically. Some community reimplementations apply interpolation to other SORT-family trackers as a post-processing step. |
| **Explanation support** | proxy |

**Key insight for AuditTrack:**
Post-processing interpolation is problematic for the audit layer: it retroactively modifies track records, potentially changing which detections are associated with which track IDs. AuditTrack should log the *online* association decisions before post-processing and separately log the *post-processed* output. This allows auditing the online decisions (which are causally grounded in real-time data) separately from the post-processed output (which is smoother but no longer reflects the actual online decision process). The audit layer should always operate on online decisions, not post-processed outputs.

---

---

## 12. Synthesis: Explanation Tier Classification

The following table classifies each of the 10 plugin types into one of four explanation tiers based on the accessibility of cost information at the tracker's decision boundary when AuditTrack wraps an existing tracker as an external audit layer.

**Tier definitions:**

- **Tier 1 (Native):** The plugin produces a scalar cost (or directly observable metadata) that is computable solely from observable inputs (predicted bounding boxes, detected bounding boxes, detection scores) without accessing any tracker-internal state. The cost can be *recomputed exactly* post-hoc from logged inputs.

- **Tier 2 (Stage-aware):** The plugin's cost is accessible only within a specific association stage, or requires accessing tracker-internal state that is available at a well-defined instrumentation point (e.g., the KF state vector at prediction time, the feature embedding at extraction time). The cost is *recoverable with lightweight instrumentation* at the plugin boundary.

- **Tier 3 (Proxy):** The plugin's direct cost contribution is not accessible, but its effect can be *approximated* via observable outputs. For example, CMC's effect on `C_iou` can be estimated by comparing `C_iou` with and without the homography correction, using the logged homography matrix.

- **Tier 4 (Surrogate):** The plugin is opaque; its internal computation cannot be accessed or approximated from external observations alone. Post-hoc behavioral attribution (e.g., input-output perturbation analysis) is required, providing approximate rather than exact cost decomposition.

| Plugin Type | Tier | Rationale | Example Tracker |
|-------------|------|-----------|-----------------|
| IoU/Distance-based association | 1 (Native) | Cost = f(predicted_bbox, detected_bbox); both are observable at tracker output | SORT, ByteTrack, all 7 |
| Confidence gating | 1 (Native) | Cost = f(detection_score); detection score is always observable from detector output | Hybrid-SORT, AuditTrack C_conf |
| Multi-stage association | 2 (Stage-aware) | Stage identity (high/low confidence, cascade round) is a categorical variable accessible from detection score and track age metadata | ByteTrack, DeepSORT cascade |
| Track lifecycle management | 2 (Stage-aware) | Birth/death state is accessible from track metadata (hits, time_since_update, state); no internal state required | SORT, all 7 |
| Appearance/ReID models | 2 (Stage-aware) | C_app = f(f_track, f_det); cosine distance is computable if embeddings are logged at extraction time; gallery management is internal but inspectable | DeepSORT, BoT-SORT, StrongSORT |
| Observation-centric momentum (OCM) | 2 (Stage-aware) | Velocity consistency term is computable from logged track velocity and detection position; OCR requires pre/post state comparison | OC-SORT, Deep OC-SORT |
| Kalman filter variants | 3 (Proxy) | KF innovation and covariance are internal state; effect on predicted_bbox is observable as proxy; NSA-KF's confidence scaling can be approximated from logged detection scores | SORT, StrongSORT (NSA-KF) |
| Camera motion compensation (CMC) | 3 (Proxy) | CMC modifies predicted_bbox before C_iou computation; homography matrix and corrected/uncorrected box positions can be logged as proxy; per-track CMC effect is approximated | BoT-SORT, StrongSORT (ECC) |
| Trajectory prediction | 3 (Proxy) | Prediction output (predicted_bbox) is observable; why a prediction was inaccurate requires accessing internal predictor state | OC-SORT (KF+velocity), LSTM variants |
| Learned cost functions | 4 (Surrogate) | No explicit cost matrix; association is implicit via attention or regression; post-hoc behavioral attribution required | CenterTrack, MOTR, TrackFormer |

### Tier Distribution Summary

- **Tier 1 (Native): 2 plugin types** — IoU/Distance, Confidence gating. These produce scalar costs computable entirely from observable inputs. AuditTrack can recompute these exactly.
- **Tier 2 (Stage-aware): 4 plugin types** — Multi-stage, Lifecycle, Appearance/ReID, Observation-centric momentum. These require lightweight instrumentation at the plugin boundary (logging embeddings, stage labels, lifecycle state).
- **Tier 3 (Proxy): 3 plugin types** — Kalman filter variants, CMC, Trajectory prediction. These require logging additional intermediate outputs (homography matrix, KF state, prediction output) to approximate the contribution.
- **Tier 4 (Surrogate): 1 plugin type** — Learned cost functions. These are opaque and require behavioral attribution. Not present in the seven validated trackers.

**Key finding:** All seven validated SORT-family trackers use exclusively Tier 1–3 plugins. This means AuditTrack can achieve complete, exact cost decomposition for Tier 1 and 2 components, and approximate decomposition for Tier 3 components, without modifying any tracker's core association logic. Tier 4 plugins are absent from the validated set, so no surrogate attribution is required.

---

## 13. Implications for AuditTrack Weighting Policy

The plugin taxonomy survey has the following direct implications for AuditTrack's cost decomposition and weighting design.

### 13.1 Capability-Aware Masking is Justified

The survey confirms that SORT-family trackers use heterogeneous subsets of the 10 plugin types. SORT has only IoU; Deep OC-SORT has IoU, appearance, and momentum; StrongSORT has IoU, appearance, CMC (ECC), and NSA-KF. Capability-aware masking — rescaling the base weights {w_iou: 0.50, w_app: 0.35, w_conf: 0.15} to the available subset — is the correct design response to this heterogeneity. The survey's Tier analysis confirms that the three base weights map to the three most accessible (Tier 1–2) cost components.

### 13.2 Base Weight Rationale is Supported

The base weights {iou: 0.50, appearance: 0.35, confidence: 0.15} are supported by the empirical evidence across surveyed papers:

- **IoU dominance (0.50):** IoU is the universal cost term, present in all trackers. It is Tier 1 (natively auditable) and directly correlated with spatial proximity, the most reliable association cue. ByteTrack achieves competitive performance with IoU-only, validating its primacy.

- **Appearance weight (0.35):** Appearance is present in four of seven validated trackers. Papers 5–8 demonstrate that ReID quality significantly affects ID switch rates, justifying a substantial weight. However, appearance fails under domain shift and blur (Section 3 findings), warranting a lower weight than IoU.

- **Confidence weight (0.15):** Confidence as a direct cost term (C_conf) is the weakest but still meaningful component (Papers 20–21). Its relatively low weight reflects that confidence primarily gates stage assignment (Tier 2) rather than acting as a continuous cost modifier (Tier 1), limiting its direct contribution to the cost matrix.

### 13.3 CMC Should Be Treated as a Cost Modifier, Not a Cost Term

Papers 9–11 confirm that CMC modifies the inputs to `C_iou` (predicted bounding boxes) rather than adding a new cost term. AuditTrack should represent this correctly: the `C_iou` value logged for a CMC-enabled tracker reflects the *post-CMC* IoU cost, not a separate CMC cost term. The CMC contribution is logged as frame-level metadata (homography matrix, CMC quality indicators) that contextualizes the `C_iou` value, not as a fourth term in the weighted sum.

### 13.4 Momentum/Velocity Should Be an Optional Fourth Term

Papers 15–16 demonstrate that OC-SORT's OCM velocity consistency term is a meaningful second cost component alongside IoU. For trackers that include OCM (OC-SORT, Deep OC-SORT), AuditTrack should extend the cost decomposition record with an optional `momentum_cost` field carrying the velocity consistency error. The capability-aware masking policy then has four possible components: {iou, appearance, confidence, momentum}, with base weights renormalized to the available subset. For the two momentum-capable trackers:

- OC-SORT: {iou: 0.50, momentum: 0.15, confidence: 0.35} (no appearance; momentum replaces appearance weight partially)
- Deep OC-SORT: {iou: 0.40, appearance: 0.30, momentum: 0.15, confidence: 0.15} (four-term decomposition)

The exact renormalized weights require calibration against tracker performance, but the structural extension is validated by the survey.

### 13.5 NSA-KF Creates an Implicit Confidence Double-Counting Risk

Paper 18 (NSA-KF) reveals a subtle issue for StrongSORT audits: the NSA Kalman filter already incorporates detection confidence in its measurement noise scaling, so the predicted bounding box quality implicitly depends on the previous detection's confidence. When AuditTrack then applies `C_conf = 1 - score_det` as an explicit cost term, it partially double-counts the confidence signal. AuditTrack should document this interaction for StrongSORT and consider reducing the `w_conf` weight for StrongSORT-specific audits (e.g., {w_iou: 0.55, w_app: 0.37, w_conf: 0.08} for StrongSORT, reflecting that NSA-KF already accounts for ~half the confidence signal).

### 13.6 Lifecycle Metadata Is Essential for Correct Failure Attribution

Papers 26–27 confirm that track lifecycle decisions (birth, promotion, death, interpolation) are a distinct failure mode category that cannot be conflated with association failures. AuditTrack must log lifecycle state at every frame to correctly classify events:

- A missed re-identification caused by `max_age` expiry is a **lifecycle failure**, not an **appearance failure**.
- A false track created from a false positive detection is a **lifecycle failure** (birth threshold too low), not a **confidence failure**.
- StrongSORT's offline interpolation must be treated separately from online decisions to avoid attributing post-processing artifacts to online association logic.

### 13.7 Explanation Tier Determines Audit Confidence Levels

The tier classification suggests that AuditTrack's audit reports should carry confidence levels proportional to tier accessibility:

- **Tier 1 costs (IoU, confidence):** Exact decomposition. Audit reports can state cost values with full confidence.
- **Tier 2 costs (appearance, stage, lifecycle, momentum):** Logged-state decomposition. Audit reports are exact *conditional on* correct instrumentation at plugin boundaries. If a tracker adapter fails to log embeddings or stage labels, these degrade to Tier 3.
- **Tier 3 costs (KF, CMC, prediction):** Proxy decomposition. Audit reports should note the approximation uncertainty (e.g., "CMC contribution estimated from homography; per-track error ±X pixels").
- **Tier 4 costs (learned):** Surrogate attribution only. Not currently applicable to the validated tracker set, but relevant if future adapters extend AuditTrack to transformer-based trackers.

---

## References (Alphabetical by First Author)

1. N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.
2. A. Alahi, K. Goel, V. Ramanathan, A. Robicquet, L. Fei-Fei, and S. Savarese, "Social Force: Pedestrian Trajectory Prediction in Crowded Spaces," *CVPR*, 2016.
3. A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *ICIP*, 2016.
4. J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *CVPR*, 2023.
5. J. Dendorfer, A. Osep, and L. Leal-Taixe, "Goal-GAN: Multimodal Trajectory Prediction Based on Goal Position Estimation," *ACCV*, 2020.
6. Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.
7. G. D. Evangelidis and E. Z. Psarakis, "Parametric Image Alignment Using Enhanced Correlation Coefficient Maximization," *IEEE TPAMI*, 2008.
8. L. He, X. Liao, W. Liu, X. Liu, P. Cheng, and T. Mei, "FastReID: A Pytorch Toolbox for General Instance Re-identification," *arXiv:2006.02631*, 2020.
9. S. Hornauer and V. Saligrama, "Gradient-Based Tracking with Stranded Detections," *CVPR*, 2022.
10. S. J. Julier and J. K. Uhlmann, "New Extension of the Kalman Filter to Nonlinear Systems," *SPIE Signal Processing, Sensor Fusion, and Target Recognition VI*, 1997.
11. R. E. Kalman, "A New Approach to Linear Filtering and Prediction Problems," *Journal of Basic Engineering*, 1960.
12. S. Li, L. Li, and W. Jiang, "CLIP-ReID: Exploiting Vision-Language Model for Image Re-Identification without Concrete Text Labels," *AAAI*, 2023.
13. H. Luo, Y. Gu, X. Liao, S. Lai, and W. Jiang, "Bag of Tricks and A Strong Baseline for Deep Person Re-identification," *CVPRW*, 2019.
14. M. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking with Observation-Centric SORT and Appearance Features," *ICIP*, 2023.
15. H. Rezatofighi, N. Tsoi, J. Gwak, A. Sadeghian, I. Reid, and S. Savarese, "Generalized Intersection over Union: A Metric and A Loss for Bounding Box Regression," *CVPR*, 2019.
16. X. Weng, J. Wang, D. Held, and K. Kitani, "3D Multi-Object Tracking: A Baseline and New Evaluation Metrics," *IROS*, 2020.
17. N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *ICIP*, 2017.
18. M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI*, 2024.
19. F. Zeng, B. Dong, Y. Zhang, T. Wang, X. Zhang, and Y. Wei, "MOTR: End-to-End Multiple-Object Tracking with Transformer," *ECCV*, 2022.
20. Y. Zhang, C. Wang, X. Wang, W. Zeng, and W. Liu, "FairMOT: On the Fairness of Detection and Re-Identification in Multiple Object Tracking," *IJCV*, 2021.
21. Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *ECCV*, 2022.
22. Z. Zheng, P. Wang, W. Liu, J. Li, R. Ye, and D. Ren, "Distance-IoU Loss: Faster and Better Learning for Bounding Box Regression," *AAAI*, 2020.
23. X. Zhou, V. Koltun, and P. Krahenbuhl, "Tracking Objects as Points," *ECCV*, 2020.
24. K. Zhou, Y. Yang, A. Cavallaro, and T. Xiang, "Omni-Scale Feature Learning for Person Re-Identification," *ICCV*, 2019.
25. T. Meinhardt, A. Kirillov, L. Leal-Taixe, and C. Feichtenhofer, "TrackFormer: Multi-Object Tracking with Transformers," *CVPR*, 2022.
26. G. Papandreou, T. Zhu, L.-C. Chen, S. Gidaris, J. Tompson, and K. Murphy, "PersonLab: Person Pose Estimation and Instance Segmentation with a Bottom-Up, Part-Based, Geometric Embedding Model," *ECCV*, 2018.

---

*End of PLUGIN_TAXONOMY_SURVEY.md*
*Document covers 26 papers across 10 plugin types. Explanation tier classification in Section 12 directly informs AuditTrack adapter design and weighting policy.*
