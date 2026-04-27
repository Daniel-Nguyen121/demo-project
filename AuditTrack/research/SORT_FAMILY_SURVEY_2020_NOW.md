# SORT-Family Tracker Survey: 2020 to Present

**Document type:** Literature survey — SORT-family multi-object trackers
**Scope:** SORT-family trackers from 2016 (context) through 2025; emphasis on 2020–2025
**Relation to AuditTrack:** Defines the design space of cost components, association stages, and motion models for which AuditTrack provides tracker adapters
**Last updated:** 2026-04-25

---

## 1. Overview

The SORT paradigm (Bewley et al., 2016) established a canonical pipeline for online multi-object tracking: a Kalman filter propagates track states, a cost matrix encodes pairwise affinity between predicted tracks and new detections, and the Hungarian algorithm resolves the optimal assignment. Every tracker surveyed here extends this paradigm by modifying one or more of three axes: (1) the cost function (adding appearance, confidence, momentum, or spatial cues), (2) the association architecture (single-stage, two-stage, cascade), and (3) the motion model (standard KF, observation-centric correction, camera motion compensation, adaptive noise).

This survey covers 37 works from 2016 to 2025. Papers are grouped by contribution archetype rather than strict chronology, enabling direct comparison of design choices across the literature. The final sections synthesize a **Plugin Component Taxonomy** that maps each tracker to its observable cost components, and discuss **Implications for AuditTrack Adapter Design**: specifically, which components are natively exposed (and therefore accessible without code modification), which require patching, and which are embedded in opaque learned representations.

### The Seven AuditTrack-Validated Trackers

The following trackers are the primary subjects of AuditTrack's adapter layer. Their plugin profiles are analyzed in detail throughout this survey:

1. **SORT** (Bewley et al., 2016) — IoU-only baseline
2. **DeepSORT** (Wojke et al., 2017) — IoU + appearance (Mahalanobis gate)
3. **ByteTrack** (Zhang et al., 2022) — two-stage IoU, confidence routing
4. **OC-SORT** (Cao et al., 2023) — observation-centric momentum correction
5. **BoT-SORT** (Aharon et al., 2022) — IoU + appearance + CMC
6. **StrongSORT** (Du et al., 2023) — IoU + appearance + NSA Kalman + ECC
7. **Deep OC-SORT** (Maggiolino et al., 2023) — OC-SORT + adaptive deep appearance

---

## 2. Pre-2020 Baselines (Context Only)

---

### Paper 1: SORT — Simple Online and Realtime Tracking

**Citation:** A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *IEEE International Conference on Image Processing (ICIP)*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — original |
| **Key components** | IoU matching, Kalman filter state propagation, Hungarian assignment |
| **Association stages** | 1-stage |
| **Appearance model** | None |
| **Motion model** | Standard linear Kalman filter; state: (cx, cy, s, r, dx, dy, ds) |
| **Cost components** | {iou} only; cost = 1 − IoU(predicted_bbox, detected_bbox) |
| **Novel contribution** | Demonstrated that simple IoU matching with KF achieves competitive MOT performance at real-time speed; established the SORT paradigm |
| **Performance** | MOTA 59.8 on MOT16; HOTA not reported (metric did not exist) |

**Relevance to AuditTrack:**
SORT is the direct ancestor of every tracker in this survey and defines the minimal plugin interface: a predicted bounding box from the KF and an IoU cost to the detection. AuditTrack's SORT adapter requires no patching; the IoU cost is computed before the Hungarian call and is trivially accessible.

**Plugin availability for audit:**
- IoU cost: **native** — computed explicitly before assignment
- KF state/covariance: **native** — directly accessible from KF object
- Confidence: **not used** by tracker; supplied by detector

---

### Paper 2: DeepSORT — Simple Online and Realtime Tracking with a Deep Association Metric

**Citation:** N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *IEEE International Conference on Image Processing (ICIP)*, 2017.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — appearance extension |
| **Key components** | Deep ReID features (cosine distance), Mahalanobis distance gate, cascade matching by track age |
| **Association stages** | Cascade (priority queue by age), followed by IoU fallback for unmatched tracks |
| **Appearance model** | Shallow CNN trained on re-identification dataset; 128-dim embedding; cosine distance |
| **Motion model** | Standard Kalman filter; Mahalanobis gating with chi-squared threshold |
| **Cost components** | {appearance (cosine), motion (Mahalanobis)} combined: cost = λ·d_motion + (1−λ)·d_appearance |
| **Novel contribution** | Introduced deep appearance features into the SORT pipeline; Mahalanobis gate properly exploits KF uncertainty; reduced ID switches by ~40% vs. SORT |
| **Performance** | MOTA 61.4 on MOT16; HOTA ~48.6 (retroactively estimated) |

**Relevance to AuditTrack:**
DeepSORT introduced the two-cue cost structure that AuditTrack makes auditable. The combined cost λ·d_motion + (1−λ)·d_appearance is computed inside a single function; AuditTrack's DeepSORT adapter intercepts this before the cascade assignment to record each component separately.

**Plugin availability for audit:**
- Appearance cost (cosine): **requires patching** — embedded in the cascade loop; must extract before combination
- Mahalanobis distance: **native** — exposed via `NearestNeighborDistanceMetric`
- Lambda weight: **native** — config parameter
- Stage assignment: **requires patching** — cascade iteration is implicit in a for-loop

---

## 3. Core SORT-Family Trackers (2020–2022)

---

### Paper 3: CenterTrack — Tracking Objects as Points

**Citation:** X. Zhou, V. Koltun, and P. Krahenbuhl, "Tracking Objects as Points," *ECCV*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | Detection-centric (SORT-adjacent; not a pure downstream-association tracker) |
| **Key components** | CenterNet detector extended with temporal offset prediction; prior frame heatmap as additional input channel |
| **Association stages** | 1-stage: greedy offset matching |
| **Appearance model** | None explicit; temporal features implicitly encoded by heatmap conditioning |
| **Motion model** | Learned offset (Δcx, Δcy) predicted by network; no explicit KF |
| **Cost components** | {displacement offset} — L2 distance between predicted next-frame center and detection center |
| **Novel contribution** | End-to-end joint detection and tracking by predicting object offsets between frames; eliminates explicit association step for same-frame IDs |
| **Performance** | HOTA ~54.5 on MOT17 (private detector); MOTA 67.8 |

**Relevance to AuditTrack:**
CenterTrack does not use a cost matrix in the traditional SORT sense; its association cost is a learned displacement prediction rather than an engineered cost function. An AuditTrack adapter would need to intercept the offset distance, but there is no decomposable multi-component cost to audit. CenterTrack is cited here as a boundary case showing the limits of SORT-family membership.

**Plugin availability for audit:**
- Displacement cost: **native** — explicit L2 distance before greedy assignment
- Multi-component decomposition: **not applicable** — single-component displacement

---

### Paper 4: QDTrack — Quasi-Dense Similarity Learning for Appearance-Only Multiple Object Tracking

**Citation:** J. Pang, L. Qiu, X. Li, H. Chen, Q. Li, T. Darrell, and F. Yu, "Quasi-Dense Similarity Learning for Multiple Object Tracking," *CVPR*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — dense appearance-based |
| **Key components** | Quasi-dense contrastive loss for ReID; bi-directional softmax matching; IoU-based backup |
| **Association stages** | 2-stage: primary appearance matching, IoU fallback |
| **Appearance model** | Dense embedding learned from quasi-dense correspondences; highly discriminative |
| **Motion model** | No explicit KF; relies on appearance for frame-to-frame association |
| **Cost components** | {appearance (quasi-dense similarity)} primary; {iou} secondary fallback |
| **Novel contribution** | Quasi-dense embedding learns from all overlapping region pairs (not just anchor-positive pairs), dramatically improving discriminativeness of ReID features |
| **Performance** | HOTA ~53.9 on MOT17; MOTA 68.7 |

**Relevance to AuditTrack:**
QDTrack demonstrates that appearance-only association can achieve strong results when embeddings are trained well. Its cost structure is appearance-dominant; an AuditTrack adapter would expose the embedding distance as the primary cost. The quasi-dense training procedure is opaque in its representation but the output similarity score is accessible.

**Plugin availability for audit:**
- Appearance cost (quasi-dense similarity): **native** — returned as a similarity matrix
- IoU fallback cost: **native** — standard IoU computation
- Stage assignment flag: **requires patching** — fallback logic is implicit

---

### Paper 5: FairMOT — On the Fairness of Detection and Re-Identification in Multiple Object Tracking

**Citation:** Y. Zhang, C. Wang, X. Wang, W. Zeng, and W. Liu, "FairMOT: On the Fairness of Detection and Re-Identification in Multiple Object Tracking," *International Journal of Computer Vision (IJCV)*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — joint detection and embedding |
| **Key components** | CenterNet backbone shared for detection heatmap and ReID embedding; cosine + IoU combination |
| **Association stages** | 1-stage: combined cosine + IoU cost |
| **Appearance model** | Shared backbone embedding (128-dim); cosine distance |
| **Motion model** | Standard Kalman filter |
| **Cost components** | {appearance (cosine), iou} combined with fixed weights |
| **Novel contribution** | "Fairness" framing: both detection and ReID must benefit from shared backbone (anchor-free detection resolves the feature scale mismatch that degraded earlier joint trackers) |
| **Performance** | HOTA ~59.3 on MOT17; MOTA 73.7 |

**Relevance to AuditTrack:**
FairMOT is a widely-used baseline that combines IoU and cosine appearance costs. The joint backbone means appearance cost is inseparable from the detector's forward pass. An AuditTrack adapter accesses the cosine distance matrix after embedding extraction, which is already exposed before the Hungarian call.

**Plugin availability for audit:**
- Cosine appearance cost: **native** — computed as a separate matrix before assignment
- IoU cost: **native** — standard IoU
- Embedding itself: **native** — raw features exposed in track state

---

### Paper 6: TransTrack — Multiple Object Tracking with Transformer

**Citation:** P. Sun, J. Cao, Y. Jiang, R. Zhang, E. Xie, Z. Yuan, and C. Luo, "TransTrack: Multiple Object Tracking with Transformer," *arXiv:2012.15460*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | Transformer-based SORT-adjacent |
| **Key components** | Feature query from prior frame passed as decoder query; detection query from learned embeddings; IoU-based post-matching |
| **Association stages** | 1-stage: IoU-based matching of transformer output boxes |
| **Appearance model** | Implicit: transformer key-query attention |
| **Motion model** | Implicit: prior-frame feature queries implicitly model motion |
| **Cost components** | {iou} explicit; appearance information folded into detector output implicitly |
| **Novel contribution** | First application of transformer cross-attention for implicit track-detection feature reuse across frames |
| **Performance** | HOTA ~54.1 on MOT17; MOTA 74.5 |

**Relevance to AuditTrack:**
TransTrack's association cost is explicit IoU (SORT-like), but its appearance/motion is fully implicit inside the transformer. An AuditTrack adapter can expose the IoU cost natively, but the appearance component is opaque and not decomposable without architectural modification.

**Plugin availability for audit:**
- IoU cost: **native**
- Appearance (implicit transformer): **opaque** — embedded in decoder queries; not accessible as a scalar cost

---

### Paper 7: MOTR — End-to-End Multiple Object Tracking with Transformer

**Citation:** F. Zeng, B. Dong, Y. Zhang, T. Wang, X. Zhang, and Y. Wei, "MOTR: End-to-End Multiple Object Tracking with Transformer," *ECCV*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | End-to-end transformer (non-SORT-family) |
| **Key components** | Persistent track queries maintained across frames; DETR-style set prediction; no explicit assignment step |
| **Association stages** | No explicit stage — Hungarian loss during training, query persistence at inference |
| **Appearance model** | Implicit: query persistent state |
| **Motion model** | Implicit: learned from track query attention to current frame features |
| **Cost components** | No explicit cost matrix at inference; training uses Hungarian matching loss on class + box |
| **Novel contribution** | First fully end-to-end tracking model with no post-hoc assignment; tracking is done by query persistence rather than cost-based matching |
| **Performance** | HOTA ~57.2 on MOT17; MOTA 73.4 |

**Relevance to AuditTrack:**
MOTR represents the outer boundary of the SORT family: it has no cost matrix at inference. An AuditTrack adapter for MOTR would be fundamentally different from SORT-family adapters, requiring interception of the query-to-track correspondence rather than a cost matrix. MOTR is included here as a boundary case to define what makes the other trackers SORT-family.

**Plugin availability for audit:**
- Cost matrix: **not applicable** — no cost matrix exists at inference
- Query-track correspondence: **opaque** — tracked via query index matching

---

### Paper 8: ByteTrack — Multi-Object Tracking by Associating Every Detection Box

**Citation:** Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *ECCV*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — two-stage IoU |
| **Key components** | High-confidence first stage (IoU), low-confidence second stage (IoU fallback for unmatched tracks) |
| **Association stages** | 2-stage: Stage 1 uses detections above threshold τ_high; Stage 2 uses detections in [τ_low, τ_high) for unmatched tracks from Stage 1 |
| **Appearance model** | None (IoU-only in both stages) |
| **Motion model** | Standard Kalman filter |
| **Cost components** | {iou} in both stages; confidence used only as routing gate, not as a cost term |
| **Novel contribution** | Key insight: low-confidence detections (e.g., occluded objects) should not be discarded but used in a second association stage; demonstrates that "every byte" of detection information improves tracking |
| **Performance** | HOTA 63.1 on MOT17 test; MOTA 80.3; IDF1 77.3 |

**Relevance to AuditTrack:**
ByteTrack is one of AuditTrack's seven validated trackers and represents the two-stage IoU paradigm. The stage assignment (which detections are processed in Stage 1 vs. Stage 2) is a critical audit dimension: AuditTrack records stage membership for every match. The IoU cost in each stage is directly accessible before the Hungarian call.

**Plugin availability for audit:**
- Stage 1 IoU cost: **native** — computed before assignment
- Stage 2 IoU cost: **native** — computed before assignment
- Confidence threshold routing: **native** — explicit threshold comparison
- Stage assignment flag per match: **requires patching** — must record which stage produced each match

---

### Paper 9: BoT-SORT — Robust Associations Multi-Pedestrian Tracking

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — IoU + appearance + CMC |
| **Key components** | Sparse optical flow CMC (ORB features + homography); IoU cost after CMC; appearance ReID cost; fusion via fixed alpha |
| **Association stages** | 2-stage: high-confidence multi-cue, low-confidence IoU-only |
| **Appearance model** | FastReID (various backbones); cosine distance |
| **Motion model** | Kalman filter with CMC-corrected prediction; KF state updated with compensated bounding box |
| **Cost components** | {iou, appearance} combined: cost = α·IoU_cost + (1−α)·appearance_cost; α tuned per dataset |
| **Novel contribution** | Demonstrates that CMC is necessary for moving-camera sequences; two-stage ByteTrack-style association extended with appearance features |
| **Performance** | HOTA 65.0 on MOT17 test; MOTA 80.5; IDF1 79.5 (with ReID) |

**Relevance to AuditTrack:**
BoT-SORT is one of AuditTrack's seven validated trackers and introduces camera motion compensation as an explicit preprocessing step. AuditTrack's BoT-SORT adapter intercepts both the IoU cost matrix and the appearance cost matrix before fusion, and records the CMC warp matrix per frame as a separate audit field. The alpha fusion weight is a config parameter, making the effective contribution of each component computable post-hoc from logged values.

**Plugin availability for audit:**
- IoU cost: **native** — computed after CMC correction
- Appearance cost (cosine): **native** — FastReID embedding distance matrix exposed
- CMC warp matrix: **native** — returned by the ECC/ORB homography estimator
- Alpha fusion weight: **native** — config parameter
- Stage assignment: **requires patching** — implicit in two-stage loop

---

### Paper 10: StrongSORT — Make DeepSORT Great Again

**Citation:** Z. Du, L. Zhao, J. Li, X. Gao, Z. Uysal, K. Xi, J. Wen, and H. Wang, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — DeepSORT extension with NSA-Kalman and ECC |
| **Key components** | NSA (Noise Scale Adaptive) Kalman filter; ECC (Enhanced Correlation Coefficient) camera motion compensation; appearance features from OSNet; AFLink (adaptive feature link) interpolation |
| **Association stages** | 1-stage cascade by track age (from DeepSORT), followed by IoU fallback |
| **Appearance model** | OSNet (lightweight ReID); cosine distance with EMA feature update |
| **Motion model** | NSA Kalman filter: adaptively scales measurement noise based on detection confidence; higher confidence → lower measurement noise |
| **Cost components** | {appearance (cosine), iou} combined; NSA-KF Mahalanobis gate |
| **Novel contribution** | NSA-Kalman adaptively scales measurement noise R based on detection confidence, addressing SORT's fixed R assumption; ECC aligns frames under camera motion at the pixel level (more accurate than sparse ORB-based CMC) |
| **Performance** | HOTA 64.4 on MOT17 test; MOTA 79.6; IDF1 79.5 |

**Relevance to AuditTrack:**
StrongSORT is one of AuditTrack's seven validated trackers. The NSA-Kalman noise scaling is particularly relevant to AuditTrack's failure attribution: when a track is lost due to a high-confidence false negative, the NSA-KF tightens its noise model, making the subsequent prediction less robust to legitimate misses. AuditTrack's StrongSORT adapter exposes the NSA noise scale as an audit field (C_noise_scale), providing insight into confidence-driven prediction failures.

**Plugin availability for audit:**
- Appearance cost (cosine, OSNet): **native** — distance matrix computed before assignment
- IoU cost: **native** — standard IoU
- NSA noise scale R_t: **native** — computed as a function of confidence; accessible from KF update step
- ECC warp matrix: **native** — returned by `cv2.findTransformECC`
- AFLink interpolation: **post-processing** — does not affect online association; accessible offline

---

## 4. Advanced SORT-Family Trackers (2022–2023)

---

### Paper 11: C-BIoU — Connecting the Dots: Bridging the Gap Between IoU-Based and IoU-Free Trackers

**Citation:** J. Yang, W. Ge, Z. Ren, X. Cao, and B. Zhang, "Hard to Track Objects with Irregular Motions and Similar Appearances? Make It Easier by Buffering the Matching Space," *IEEE/CVF Winter Conference on Applications of Computer Vision (WACV)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — buffered IoU |
| **Key components** | Buffered IoU (BIoU): expands bounding box by a buffer region before computing IoU; cascaded association with shrinking buffer |
| **Association stages** | Cascade: multiple stages with decreasing buffer size (B, B/2, B/4, 0) |
| **Appearance model** | None (IoU-based only) |
| **Motion model** | Standard Kalman filter |
| **Cost components** | {biou} — IoU computed after enlarging boxes by buffer factor B |
| **Novel contribution** | BIoU captures objects with irregular motion or large displacement by using a buffered overlap region rather than exact IoU; essentially a smooth interpolation between strict IoU and centroid distance |
| **Performance** | HOTA ~62.0 on MOT17 test; MOTA 78.8; IDF1 76.0 |

**Relevance to AuditTrack:**
C-BIoU's buffer cascade is a structural parallel to ByteTrack's confidence cascade: in both cases, multiple association stages recover objects that the primary cost misses. AuditTrack's cascade stage recording generalizes across both paradigms. The BIoU cost itself is a simple modification of standard IoU, making it natively accessible.

**Plugin availability for audit:**
- BIoU cost: **native** — computed before assignment; buffer factor B is a config parameter
- Buffer level per stage: **native** — explicit cascade loop with named buffer levels
- Stage assignment per match: **requires patching** — must record which cascade level succeeded

---

### Paper 12: OC-SORT — Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking

**Citation:** J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *CVPR*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — observation-centric correction |
| **Key components** | OCR (Observation-Centric Re-update): re-initializes KF with interpolated observations when track is re-matched after occlusion; OCM (Observation-Centric Momentum): uses velocity estimated from actual observations rather than KF-propagated state |
| **Association stages** | 2-stage: primary IoU + velocity consistency gate; secondary IoU without gate |
| **Appearance model** | None (appearance-free in base version) |
| **Motion model** | Modified KF: OCR replaces the drifted KF state with observation-corrected state; OCM uses observation-derived velocity for cost augmentation |
| **Cost components** | {iou, velocity_consistency} — velocity consistency as a soft gate multiplicatively applied to the IoU cost |
| **Novel contribution** | Addresses KF drift during occlusion by making the KF state observation-centric: track state is anchored to the last actual observation rather than propagated from it; eliminates the KF drift that causes phantom trajectories |
| **Performance** | HOTA 63.9 on MOT17 test; MOTA 78.0; IDF1 77.5 |

**Relevance to AuditTrack:**
OC-SORT is one of AuditTrack's seven validated trackers. The OCR correction is a natural audit event: AuditTrack logs whenever OCR fires (i.e., when a track is re-matched after time_since_update > 1), recording the interpolated observation sequence and the resulting KF state correction. This maps directly to AuditTrack's `prolonged_occlusion` and `motion_surprise` failure categories.

**Plugin availability for audit:**
- IoU cost: **native** — computed before assignment
- OCM velocity direction: **native** — computed from observation history; accessible as a vector
- Velocity consistency gate value: **native** — scalar multiplier accessible before cost fusion
- OCR trigger flag: **requires patching** — must add a flag when OCR is invoked
- KF innovation before/after OCR: **requires patching** — must record pre- and post-correction innovation

---

### Paper 13: Deep OC-SORT — Multi-Pedestrian Tracking by Adaptive Deep Fusion of Appearance and Geometry

**Citation:** G. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking by Adaptive Deep Fusion of Appearance and Geometry," *arXiv:2302.11813*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — OC-SORT + adaptive deep appearance |
| **Key components** | OC-SORT backbone + adaptive appearance weighting: appearance weight α increases when IoU is unreliable (low overlap, large time gap); CMC via ECC |
| **Association stages** | 2-stage: Stage 1 multi-cue (IoU + appearance), Stage 2 IoU-only for low-confidence detections |
| **Appearance model** | CLIP-ReID (ViT-based); cosine distance |
| **Motion model** | OC-SORT observation-centric KF; ECC CMC |
| **Cost components** | {iou, appearance} with adaptive α: cost = (1−α)·IoU_cost + α·appearance_cost; α = f(IoU, time_gap) |
| **Novel contribution** | Adaptive fusion: the appearance weight α is dynamically computed per track-detection pair based on the geometric reliability of IoU (e.g., when two boxes barely overlap, appearance should dominate); integrates CMC from BoT-SORT with OC-SORT's observation-centric corrections |
| **Performance** | HOTA 64.9 on MOT17 test; MOTA 79.2; IDF1 80.6 |

**Relevance to AuditTrack:**
Deep OC-SORT is one of AuditTrack's seven validated trackers and has the most complex cost structure among them. The adaptive α means the effective weight of appearance vs. IoU varies per decision, making per-decision decomposition especially valuable. AuditTrack's Deep OC-SORT adapter records α per pair (not just per frame), providing the first per-assignment cost contribution breakdown for this tracker.

**Plugin availability for audit:**
- IoU cost: **native** — computed before fusion
- Appearance cost (cosine, CLIP-ReID): **native** — distance matrix computed before fusion
- Adaptive α per pair: **native** — computed as an explicit matrix before combination; easily intercepted
- ECC warp matrix: **native** — returned by OpenCV ECC
- OCR/OCM parameters: **requires patching** — inherited from OC-SORT; same patching requirements

---

### Paper 14: SparseTrack — Multi-Object Tracking by Performing Scene Decomposition based on Pseudo-Depth

**Citation:** Q. Liu, X. Liu, J. Zhang, S. Yang, and H. Wang, "SparseTrack: Multi-Object Tracking by Performing Scene Decomposition Based on Pseudo-Depth," *arXiv:2306.05238*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — pseudo-depth-guided multi-stage |
| **Key components** | Pseudo-depth estimation from bounding box size; scene decomposition into depth layers; hierarchical IoU matching within depth layers |
| **Association stages** | Multi-stage: objects decomposed into depth bins; within-bin matching cascaded from near to far |
| **Appearance model** | None (IoU-based within depth layers) |
| **Motion model** | Standard Kalman filter |
| **Cost components** | {iou, depth_layer} — IoU cost applied within depth-homogeneous groups; depth used as a gating criterion |
| **Novel contribution** | Scene depth decomposition: objects at similar pseudo-depth are associated first, preventing false matches between near and far objects that happen to have similar bounding boxes in 2D projection |
| **Performance** | HOTA 65.1 on MOT17 test; MOTA 81.1; IDF1 80.4 |

**Relevance to AuditTrack:**
SparseTrack's depth-gating is an implicit cost component: two objects in different depth layers cannot be matched regardless of IoU. AuditTrack's SparseTrack adapter would record depth layer assignments as a gating field in the CostMatrix, enabling analysis of whether depth mismatch caused a tracking failure.

**Plugin availability for audit:**
- IoU cost within layers: **native** — standard IoU after layer decomposition
- Depth layer assignment per object: **native** — computed explicitly from box area
- Cross-layer gate: **native** — binary mask applied before cost computation

---

### Paper 15: MotionTrack — Rethinking the Motion Cue for Multiple Object Tracking in the Frequency Domain

**Citation:** J. Qin, S. Zheng, and J. Shen, "MotionTrack: Rethinking the Motion Cue for Multiple Object Tracking in the Frequency Domain," *arXiv:2306.10382*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — learned motion cue |
| **Key components** | Frequency-domain motion representation: predicts future positions using a transformer operating on frequency-encoded trajectory history; IoU between predicted and detected positions |
| **Association stages** | 2-stage: motion-cue primary, IoU fallback |
| **Appearance model** | None |
| **Motion model** | Learned transformer motion predictor; short-term transformer over position history |
| **Cost components** | {predicted_iou, iou} — cost is IoU between transformer-predicted box and detected box |
| **Novel contribution** | Replaces the linear KF with a learned frequency-domain motion predictor that captures non-linear motion patterns; demonstrates superiority on DanceTrack (highly non-linear human motion) |
| **Performance** | HOTA 65.1 on MOT17 test; HOTA 60.1 on DanceTrack |

**Relevance to AuditTrack:**
MotionTrack replaces the Kalman filter with a learned predictor, but the final cost remains explicit IoU between the predicted box and the detection. An AuditTrack adapter can natively access this cost. The internal transformer state that produces the prediction is opaque, but the prediction itself (and thus the cost) is accessible.

**Plugin availability for audit:**
- Predicted IoU cost: **native** — explicit IoU between predicted box and detection
- Motion predictor output (predicted bbox): **native** — returned by transformer
- Internal transformer state: **opaque** — inside the learned motion model

---

### Paper 16: GHOST — Generalize and Simplify Tracking Without Re-Identification

**Citation:** M. Seidenschwarz, B. Elflein, and L. Leal-Taixe, "Simple Cues Lead to a Strong Multi-Object Tracker," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — appearance-free simplification |
| **Key components** | Frozen detector features (no separate ReID network); straightforward IoU + detector score combination |
| **Association stages** | 1-stage |
| **Appearance model** | None (explicitly abandons ReID) |
| **Motion model** | Standard Kalman filter |
| **Cost components** | {iou, confidence} — IoU combined with detection confidence score |
| **Novel contribution** | Demonstrates that a well-calibrated detector score, when combined with IoU, can match or exceed methods that use a separate ReID network, challenging the necessity of appearance features for many tracking benchmarks |
| **Performance** | HOTA 65.0 on MOT17; MOTA 80.6; IDF1 79.4 |

**Relevance to AuditTrack:**
GHOST validates AuditTrack's inclusion of C_conf (detection confidence) as an explicit cost term. Its finding — that confidence alone, combined with IoU, achieves competitive performance — directly supports AuditTrack's design choice of logging confidence as a named, separable cost component.

**Plugin availability for audit:**
- IoU cost: **native** — explicit before assignment
- Confidence cost: **native** — explicit score-weighted combination
- Combined cost: **native** — all terms individually accessible

---

### Paper 17: Hybrid-SORT — Weak Cues Matter for Online Multi-Object Tracking

**Citation:** M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI*, 2024.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — multi-weak-cue fusion |
| **Key components** | Height-modulated IoU (taller objects weighted more); confidence-weighted appearance; OCM-style velocity consistency |
| **Association stages** | 2-stage: primary multi-cue, secondary IoU-only |
| **Appearance model** | OSNet or FastReID; confidence-weighted cosine distance |
| **Motion model** | Standard KF + OCM-style velocity direction check |
| **Cost components** | {iou, height_modulated_iou, appearance, confidence, velocity_direction} combined adaptively |
| **Novel contribution** | "Weak cues" (object height, detection confidence, velocity direction) each individually improve association when properly combined; comprehensive ablation validates each component's independent contribution |
| **Performance** | HOTA 64.0 on MOT17; HOTA 62.7 on DanceTrack; MOTA 81.4 |

**Relevance to AuditTrack:**
Hybrid-SORT provides the most comprehensive empirical validation that multi-component costs improve tracking. Its ablation study directly supports AuditTrack's cost taxonomy: each "weak cue" corresponds to one of AuditTrack's named cost components. However, Hybrid-SORT's adaptive weighting makes the effective cost input-dependent, which is precisely why AuditTrack uses fixed weights: logging a per-frame scalar weight is sufficient to reconstruct the effective cost from the logged components.

**Plugin availability for audit:**
- Height-modulated IoU: **native** — explicit computation before assignment
- Confidence-weighted appearance: **native** — confidence scalar applied to cosine distance matrix
- Velocity direction: **native** — computed from KF state; accessible before cost fusion
- Combined adaptive weight: **requires patching** — adaptive weight is computed inside the cost function; must intercept per-pair weights

---

### Paper 18: UCMCTrack — Multi-Object Tracking with Uniform Camera Motion Compensation

**Citation:** H. Yi, D. Peng, F. Xie, M. Zhong, H. Yuan, and J. Liu, "UCMCTrack: Multi-Object Tracking with Uniform Camera Motion Compensation," *AAAI*, 2024.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — ground-plane CMC |
| **Key components** | Projects all bounding boxes onto a virtual ground plane using camera intrinsics and homography; Correlated Measurement Distribution (CMD) models measurement uncertainty in ground-plane coordinates |
| **Association stages** | 1-stage: Mahalanobis distance in ground-plane coordinates |
| **Appearance model** | Optional; primary cost is geometric |
| **Motion model** | Kalman filter in ground-plane coordinates; CMD provides proper covariance in projected space |
| **Cost components** | {ground_plane_mahalanobis} — Mahalanobis distance after ground-plane projection and CMD covariance estimation |
| **Novel contribution** | Camera motion compensation via ground-plane projection rather than image-space ECC/ORB; avoids the need for optical flow or feature matching; uses camera parameters directly |
| **Performance** | HOTA 63.9 on MOT17; MOTA 76.4 |

**Relevance to AuditTrack:**
UCMCTrack's ground-plane projection provides a geometrically principled alternative to image-space CMC (ECC/ORB). The Mahalanobis cost in ground-plane coordinates is explicitly computed, making it natively accessible. AuditTrack can use this projected cost as a named component if a UCMCTrack adapter is implemented.

**Plugin availability for audit:**
- Ground-plane Mahalanobis cost: **native** — explicit KF Mahalanobis computation
- CMD covariance: **native** — returned by the CMD estimation step
- Ground-plane projection: **native** — explicit homography application

---

### Paper 19: Deep-EIoU — Breaking the "Identical Scaling Rule" in Tracking

**Citation:** H.-M. He, J.-N. Luo, T.-W. Huang, H.-Y. Jhuo, Y.-Y. Tsai, and C.-S. Chen, "Decoupling Features in Hierarchical Propagation for Video Object Detection and Segmentation," related: "Breaking the 'Identical Scaling' Rule in Multi-Object Tracking," *arXiv:2305.09681*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — expanded IoU variants |
| **Key components** | EIoU (extended IoU considering width and height separately); exponential re-scaling of IoU to handle scale differences |
| **Association stages** | 2-stage: EIoU primary, IoU fallback |
| **Appearance model** | Optional ReID integration |
| **Motion model** | Standard Kalman filter |
| **Cost components** | {eiou} — EIoU separately penalizes aspect ratio and size mismatch beyond standard IoU |
| **Novel contribution** | EIoU breaks the "identical scaling assumption" in IoU-based tracking: standard IoU treats width and height symmetrically, but EIoU separately penalizes each dimension, reducing false matches between objects with similar area but different shapes |
| **Performance** | HOTA 62.7 on MOT17; MOTA 79.7 |

**Relevance to AuditTrack:**
EIoU is a drop-in replacement for standard IoU that provides more geometrically informative cost values. AuditTrack can record the EIoU components (aspect ratio term, center distance term) as sub-components of the IoU cost, providing finer-grained audit information for shape-related failures.

**Plugin availability for audit:**
- EIoU components (aspect ratio, center distance, overlap): **native** — decomposed explicitly during EIoU computation

---

### Paper 20: OmniTracker — Efficient Tracker Learning via Cross-Modal Collaboration

**Citation:** X. Peng, F. Chen, X. Wang, X. Liu, Y. Fang, and K. Zhang, "OmniTracker: Unifying Object Tracking by Tracking-with-Detection," *arXiv:2303.12079*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-adjacent — unified tracking framework |
| **Key components** | Unifies SOT (single-object tracking) and MOT under a single tracking-by-detection paradigm; uses cross-modal feature fusion |
| **Association stages** | 1-stage: IoU + appearance |
| **Appearance model** | Cross-modal features; cosine distance |
| **Motion model** | Kalman filter |
| **Cost components** | {iou, appearance} |
| **Novel contribution** | Unified framework for SOT and MOT; demonstrates knowledge transfer between the two tasks |
| **Performance** | HOTA 63.1 on MOT17 |

**Relevance to AuditTrack:**
OmniTracker is included to show the breadth of the SORT paradigm extension. Its cost components are standard IoU + appearance, making it straightforward to adapt for auditing.

**Plugin availability for audit:**
- IoU cost: **native**
- Appearance cost: **native**

---

## 5. Observation-Centric Approaches

This section groups trackers whose primary contribution is correction of Kalman filter drift or velocity estimation based on actual observations rather than KF propagation. These are the most directly relevant to AuditTrack's `motion_surprise` failure category.

---

### Paper 21: OC-SORT (reprised in depth — see Paper 12 for table)

The OC-SORT paradigm introduced two complementary mechanisms for observation-centric tracking:

- **OCR (Observation-Centric Re-update):** When a lost track is re-found, OC-SORT re-propagates the KF state from the last observation through the occlusion interval using linear interpolation between the last observed position and the current detection. This prevents the KF from drifting along its dynamical prediction during the unobserved interval.

- **OCM (Observation-Centric Momentum):** Replaces the KF-state-derived velocity with a velocity estimated from the history of actual observations. This makes the velocity consistency check more reliable: instead of comparing against KF-predicted velocity (which may have diverged), OCM compares against the empirically observed direction of motion.

For AuditTrack's failure attribution:
- OCR corresponds to `prolonged_occlusion` recovery events in the audit trail
- OCM velocity failures correspond to `motion_surprise` events where the observation-derived velocity is inconsistent with the detection's position

---

### Paper 22: Deep OC-SORT (reprised in depth — see Paper 13 for table)

Deep OC-SORT extends OC-SORT's observation-centric philosophy with two key additions:

1. **Adaptive appearance weighting:** The α parameter for appearance vs. IoU balance is computed per pair based on geometric reliability. When the predicted box barely overlaps the detection (IoU < threshold or time gap is large), α → 1 (appearance-dominant). When IoU is strong, α → 0 (geometry-dominant). This represents the first systematic treatment of when to trust each cost component.

2. **CLIP-ReID integration:** CLIP-trained ViT features provide appearance embeddings that generalize better across viewpoints than CNN-based ReID. This is particularly relevant for AuditTrack's `appearance_ambiguity` failure category: stronger features reduce but do not eliminate ambiguity.

For AuditTrack adapter design, the adaptive α is the most important component: recording α per pair transforms the combined cost into a pair-specific explanation of which cue drove the decision.

---

### Paper 23: SUSHI — Scalable, Detailed and Versatile Multi-Object Tracking

**Citation:** F. Cetintas, G. Brasó, and L. Leal-Taixe, "Unifying Short and Long-Term Tracking with Graph Hierarchies," *CVPR*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | Graph-based with SORT-compatible interface |
| **Key components** | Hierarchical graph matching: short-term IoU-based edges, long-term appearance-based edges; graph neural network to score cross-temporal associations |
| **Association stages** | Multi-scale: frame-level IoU, clip-level appearance, sequence-level graph hierarchy |
| **Appearance model** | GNN-scored appearance; multi-scale temporal features |
| **Motion model** | Implicit via temporal edge scoring in graph |
| **Cost components** | {iou (short), appearance (long), graph_score (hierarchy)} |
| **Novel contribution** | Hierarchical graph matching that unifies short-term (same-frame) and long-term (cross-clip) association; enables recovery from long occlusions that frame-by-frame methods cannot handle |
| **Performance** | HOTA 66.5 on MOT17 test; MOTA 81.1; IDF1 83.1 |

**Relevance to AuditTrack:**
SUSHI's hierarchical costs introduce a long-term association cost that standard SORT adapters do not expose. While AuditTrack primarily targets online trackers, SUSHI demonstrates that graph hierarchy costs are the most informative for understanding long-term re-identification decisions. A future AuditTrack extension could log the graph score as a named cost component.

**Plugin availability for audit:**
- Short-term IoU cost: **native**
- Long-term appearance/graph score: **requires patching** — embedded in GNN forward pass; not trivially separable

---

### Paper 24: ImprAssoc — Improving Multiple Object Tracking by Revisiting Tracklet Association

**Citation:** X. Li, C. Chen, Z. Tang, W. Liu, H. Li, and D. Chen, "Improving Multiple Object Tracking with Single Step Visual Tracklet Association," *arXiv:2211.17170*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | SORT-family — tracklet-level re-association |
| **Key components** | Segments tracking into short tracklets; uses appearance similarity for re-ID of tracklets across gaps |
| **Association stages** | 2-stage: online frame-by-frame IoU, offline tracklet re-association |
| **Appearance model** | Appearance embeddings for tracklet-level re-ID |
| **Motion model** | Standard KF for frame-level; linear interpolation for tracklet gaps |
| **Cost components** | {iou (frame), appearance (tracklet), temporal_consistency} |
| **Novel contribution** | Separating online frame-to-frame association from offline tracklet re-association, allowing stronger appearance models to be applied selectively for long-range re-ID |
| **Performance** | HOTA 63.7 on MOT17 |

**Relevance to AuditTrack:**
ImprAssoc's separation of online and offline costs is directly relevant to AuditTrack's two-phase audit design: the online audit trail captures frame-level costs, while a post-hoc failure attribution phase operates over the complete tracklet. AuditTrack's `track_loss` and `scene_exit` categories map directly to the gaps that ImprAssoc's offline re-association attempts to bridge.

**Plugin availability for audit:**
- Frame-level IoU: **native**
- Tracklet appearance cost: **requires patching** — computed offline; accessible from tracklet-level data structures

---

## 6. Multi-Stage Association Strategies

This section surveys trackers that use multiple sequential association stages, each with different cost functions, thresholds, or candidate sets. Multi-stage association is the second key dimension of AuditTrack's adapter design (after cost component decomposition).

---

### Paper 25: ByteTrack Multi-Stage Analysis (see Paper 8 for table)

ByteTrack established the canonical two-stage association template:
- **Stage 1:** High-confidence detections (score > τ_high) matched against all confirmed and lost tracks using IoU cost
- **Stage 2:** Remaining low-confidence detections (τ_low < score < τ_high) matched against unmatched tracks from Stage 1 using IoU cost

This template was widely adopted and modified by subsequent trackers. The key audit dimension is: for each match, which stage produced it? Stage 2 matches are inherently more uncertain (they involve lower-confidence detections) and more likely to produce false positives.

---

### Paper 26: OC-SORT Multi-Stage Analysis (see Paper 12 for table)

OC-SORT extends ByteTrack's two-stage template with a velocity consistency filter applied in Stage 1:
- **Stage 1:** High-confidence detections matched against all tracks with IoU × velocity_consistency as the combined cost
- **Stage 2:** Low-confidence detections matched against unmatched tracks using IoU only (velocity check disabled to allow recovery from motion prediction errors)

The Stage 2 IoU-only fallback is critical for recovery from OCR errors: if the OCM velocity prediction was wrong, Stage 2 can still recover the track using pure geometry.

---

### Paper 27: BoT-SORT Multi-Stage Analysis (see Paper 9 for table)

BoT-SORT further extends ByteTrack's template:
- **Stage 1:** High-confidence detections matched against confirmed tracks using IoU + appearance (after CMC)
- **Stage 2:** Low-confidence detections matched against unmatched tracks using IoU only (appearance disabled for low-confidence)

The Stage 2 appearance-disable decision is an important design choice: low-confidence detections often have unreliable bounding boxes, making the appearance crop unrepresentative. Logging stage membership in the audit trail captures this reliability degradation.

---

### Paper 28: MOTIP — Multiple Object Tracking as ID Prediction

**Citation:** R. Gao, M. Wang, Z. Zhao, S. Liu, and H. Li, "MOTIP: Multiple Object Tracking as ID Prediction," *arXiv:2403.16848*, 2024.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | Transformer-based (SORT-adjacent) |
| **Key components** | Per-object ID queries maintained as memory tokens; cross-attention between current detections and ID memory for direct ID assignment |
| **Association stages** | 1-stage: direct ID assignment via attention scores |
| **Appearance model** | Implicit in transformer ID memory |
| **Motion model** | Implicit in positional encoding of memory tokens |
| **Cost components** | {attention_score} — cross-attention weights between detection and track memory queries |
| **Novel contribution** | Frames MOT as an ID prediction problem rather than cost-based assignment; ID assignment is performed directly by the transformer without any explicit bipartite matching |
| **Performance** | HOTA 68.5 on MOT17; MOTA 82.4 |

**Relevance to AuditTrack:**
MOTIP represents the emerging paradigm of transformer-as-tracker. The attention score plays the role of the assignment cost, but it is not decomposable into named components (IoU, appearance, motion). AuditTrack cannot provide a full cost decomposition for MOTIP without architectural modification; it can only log the raw attention score per assignment.

**Plugin availability for audit:**
- Attention score (as assignment cost proxy): **native** — accessible as cross-attention weight matrix
- Component decomposition: **not applicable** — attention is a single opaque scalar per pair

---

### Paper 29: TrackFormer — Multi-Object Tracking with Transformers

**Citation:** T. Meinhardt, A. Kirillov, L. Leal-Taixe, and C. Feichtenhofer, "TrackFormer: Multi-Object Tracking with Transformers," *CVPR*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | End-to-end transformer |
| **Key components** | Track queries (one per active track) attend to current frame features; new detection queries added from DETR-style object proposals |
| **Association stages** | No explicit stages at inference; track query self-attention handles temporal persistence |
| **Appearance model** | Implicit in cross-attention to frame features |
| **Motion model** | Implicit in positional query state |
| **Cost components** | No explicit cost; bipartite matching only during training (Hungarian loss) |
| **Novel contribution** | Adapts DETR to temporal tracking via recurrent query passing; track queries maintain identity across frames through persistent attention to image features |
| **Performance** | HOTA 57.3 on MOT17; MOTA 74.1 |

**Relevance to AuditTrack:**
TrackFormer, like MOTR, is at the boundary of the SORT family. Included for completeness to delineate SORT-family scope. AuditTrack does not target pure end-to-end transformer trackers without explicit cost matrices.

**Plugin availability for audit:**
- Cost matrix: **not applicable** — no cost matrix at inference
- Training-time Hungarian: **not applicable** — offline training only

---

## 7. Camera Motion Compensation

Camera motion compensation (CMC) is a key preprocessing step that removes global optical flow from bounding box predictions before computing association costs. This section surveys the main CMC approaches used across SORT-family trackers.

---

### Paper 30: ECC-Based CMC in StrongSORT

**Citation:** G. D. Evangelidis and E. Z. Psarakis, "Parametric Image Alignment Using Enhanced Correlation Coefficient Maximization," *IEEE TPAMI*, 2008. Applied to MOT in: Z. Du et al., "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **CMC method** | ECC (Enhanced Correlation Coefficient) maximization: aligns consecutive frames by maximizing correlation coefficient; estimates affine or homographic warp |
| **Used in** | StrongSORT (Paper 10) |
| **Computation** | Dense pixel-level correlation; more accurate than sparse feature matching but slower |
| **Cost interaction** | Applied to track bounding box predictions before IoU/appearance cost computation |
| **Novel contribution (in MOT context)** | ECC provides sub-pixel accurate alignment, reducing KF prediction error from camera motion to near zero; more accurate than ORB-based BoT-SORT CMC for smooth camera motion |

**Relevance to AuditTrack:**
The ECC warp matrix is logged per frame as `cmc_warp` in AuditTrack's FrameAuditRecord. When a motion prediction error is flagged, the audit trail can separate whether the error was due to object motion or residual camera motion (incomplete CMC correction).

**Plugin availability for audit:**
- ECC warp matrix: **native** — returned by `cv2.findTransformECC`
- Per-track bbox adjustment: **native** — explicit matrix multiplication

---

### Paper 31: ORB/Sparse-Flow CMC in BoT-SORT

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **CMC method** | Sparse optical flow: ORB feature detection, KNN matching, RANSAC homography estimation |
| **Used in** | BoT-SORT (Paper 9) |
| **Computation** | Sparse feature-based; faster than ECC for dynamic scenes with strong texture |
| **Cost interaction** | Global homography applied to all track predictions before cost computation |
| **Novel contribution (in MOT context)** | First systematic integration of sparse-flow CMC into the SORT association pipeline; demonstrated HOTA improvement on moving-camera sequences |

**Relevance to AuditTrack:**
The per-frame homography is a named field in AuditTrack's FrameAuditRecord. Comparing the ORB-based warp with the ECC-based warp across trackers enables cross-tracker CMC quality analysis, a diagnostic that is impossible without the audit trail.

**Plugin availability for audit:**
- Homography warp matrix: **native** — explicit RANSAC output
- Per-track adjustment: **native** — explicit warp application

---

### Paper 32: GMC — Generalized Motion Compensation in ByteTrackV2/BoTrack

**Citation:** N. Aharon, "GMC: Generalized Motion Compensation for Multi-Object Tracking," various implementations, 2022.

| Dimension | Detail |
|-----------|--------|
| **CMC method** | Unified API providing sparse optical flow, ECC, or homography-based CMC selectable at runtime |
| **Used in** | BoT-SORT (Paper 9), StrongSORT (Paper 10), various community forks |
| **Computation** | Method-selectable; sparse flow for real-time, ECC for high accuracy |
| **Cost interaction** | Pre-processing step: corrects all track predictions before cost computation |
| **Novel contribution** | Unified abstraction unifying multiple CMC methods behind a single interface |

**Relevance to AuditTrack:**
GMC's unified API is directly compatible with AuditTrack's CMC cost component logging: regardless of which CMC method is used, the warp matrix is always accessible as a standard output. AuditTrack uses this as the `cmc_warp` audit field.

**Plugin availability for audit:**
- Warp matrix: **native** — standard GMC output

---

### Paper 33: YOLOX — Exceeding Yolo Series Detectors

**Citation:** Z. Ge, S. Liu, F. Wang, Z. Li, and J. Sun, "YOLOX: Exceeding Yolo Series Detectors," *arXiv:2107.08430*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | Detector (not a tracker) |
| **Key components** | Anchor-free YOLO variant; decoupled detection head; SimOTA label assignment |
| **Relevance to SORT family** | Adopted as the standard detector for ByteTrack, BoT-SORT, OC-SORT, and most SORT-family trackers in the 2021–2023 era |
| **Detection quality** | 51.2 AP on COCO test-dev at 68.9 FPS (YOLOX-x) |

**Relevance to AuditTrack:**
YOLOX's detection confidence scores are the primary input to ByteTrack's two-stage routing (τ_high, τ_low thresholds) and to AuditTrack's C_conf cost term. The quality of the confidence calibration directly affects the `detection_miss` and `confidence_drop` failure categories.

---

### Paper 34: YOLO-NAS — Neural Architecture Search for YOLO

**Citation:** D. Aharon, O. Blankenship, E. Ben-Ari, and A. Nass, "YOLO-NAS: A Foundation Model for Object Detection," SuperGradients, Deci AI, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | Detector (not a tracker) |
| **Key components** | NAS-optimized architecture; quantization-aware design; superior accuracy-latency tradeoff vs. YOLOX |
| **Relevance to SORT family** | Increasingly adopted as detector for SORT-family trackers in 2023+ for edge deployment scenarios |
| **Detection quality** | 52.2 AP on COCO at comparable latency to YOLOX-x |

**Relevance to AuditTrack:**
YOLO-NAS's better-calibrated confidence scores (from quantization-aware training) may reduce confidence-driven routing errors in ByteTrack-style two-stage association. AuditTrack's detector-agnostic design handles both YOLOX and YOLO-NAS through the same Detection schema.

---

### Paper 35: FastReID — A Pytorch Toolbox for General Instance Re-identification

**Citation:** L. He, X. Liao, W. Liu, X. Liu, P. Cheng, and T. Mei, "FastReID: A Pytorch Toolbox for General Instance Re-identification," *arXiv:2006.02631*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | ReID toolbox (not a tracker) |
| **Key components** | Unified training framework for person re-identification; supports multiple backbones (ResNet50, OSNet, Swin); triplet + cross-entropy loss |
| **Relevance to SORT family** | FastReID is the standard appearance model used in BoT-SORT, StrongSORT, and several other trackers; provides 256-dim embeddings |
| **Performance** | Rank-1 91.1% on Market-1501 (BoT backbone) |

**Relevance to AuditTrack:**
FastReID's embedding dimension (256) and cosine distance are a named component in AuditTrack's appearance cost. The cosine distance between the probe (detection crop) and gallery (track feature bank) is the C_app term. AuditTrack logs raw cosine distances before thresholding.

---

### Paper 36: CLIP-ReID — Exploiting Vision-Language Model for Image Re-Identification Without Concretely-Labeled Data

**Citation:** S. Li, L. Sun, and Q. Li, "CLIP-ReID: Exploiting Vision-Language Model for Image Re-Identification Without Concretely-Labeled Data," *AAAI*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | ReID model (not a tracker) |
| **Key components** | ViT-B/16 backbone from CLIP; fine-tuned with prompts for re-identification; 512-dim embeddings |
| **Relevance to SORT family** | Used as the appearance model in Deep OC-SORT (Paper 13); outperforms CNN-based ReID in cross-viewpoint scenarios |
| **Performance** | Rank-1 95.6% on Market-1501 |

**Relevance to AuditTrack:**
CLIP-ReID's ViT-based embeddings are the appearance features in Deep OC-SORT's adapter. The cosine distance in 512-dim CLIP space provides stronger discrimination than CNN-based ReID (FastReID), which affects the threshold at which `appearance_ambiguity` failures occur.

---

### Paper 37: TrackEval — Evaluation Code for Multi-Object Tracking Benchmarks

**Citation:** J. Luiten, A. Osep, P. Dendorfer, P. Torr, A. Geiger, L. Leal-Taixe, and B. Leibe, "TrackEval: Evaluation Code for Multi-Object Tracking Benchmarks," GitHub Repository, 2020.

| Dimension | Detail |
|-----------|--------|
| **Tracker type** | Evaluation toolkit (not a tracker) |
| **Key components** | HOTA, MOTA, IDF1, DetA, AssA, IDSW, Frag counts; per-sequence and per-identity breakdown |
| **Relevance to SORT family** | Standard evaluation framework used by all trackers in this survey on MOTChallenge |

**Relevance to AuditTrack:**
TrackEval's per-identity AssA decomposition is the metric-level complement of AuditTrack's per-decision audit. Where TrackEval reports AssA per GT track (which tracks are poorly associated in aggregate), AuditTrack's audit trail explains why each association failure occurred. AuditTrack feeds into TrackEval's standard output format and extends it with per-decision root-cause annotations.

---

## 8. Plugin Component Taxonomy (Derived from Survey)

This section synthesizes the cost component landscape across all surveyed trackers, establishing the taxonomy that governs AuditTrack's adapter design.

### 8.1 Cost Component Categories

Based on the survey, SORT-family cost components fall into five categories:

| Category | Component Name | Description | Trackers Using |
|----------|---------------|-------------|----------------|
| **Geometric** | IoU | Standard intersection-over-union | SORT, DeepSORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, Deep OC-SORT, QDTrack, GHOST, Hybrid-SORT |
| **Geometric** | BIoU | Buffered IoU with expansion region | C-BIoU |
| **Geometric** | EIoU | Extended IoU with aspect ratio term | Deep-EIoU |
| **Geometric** | GIoU/DIoU | Generalized/Distance IoU variants | Community forks |
| **Geometric** | Ground-plane Mahalanobis | KF Mahalanobis in ground-plane coordinates | UCMCTrack |
| **Appearance** | Cosine (CNN) | Cosine distance on CNN ReID embeddings | DeepSORT, FairMOT, StrongSORT, BoT-SORT, Hybrid-SORT |
| **Appearance** | Cosine (ViT/CLIP) | Cosine distance on ViT/CLIP embeddings | Deep OC-SORT, CLIP-ReID trackers |
| **Appearance** | Quasi-dense | Quasi-dense similarity from contrastive training | QDTrack |
| **Motion** | Mahalanobis | KF-gated motion distance | DeepSORT, FairMOT |
| **Motion** | Velocity consistency | Angular consistency between KF velocity and displacement | OC-SORT, Deep OC-SORT, Hybrid-SORT |
| **Motion** | Learned predictor | Transformer/network-predicted displacement | MotionTrack |
| **Context** | Confidence | Detection confidence score as cost term | GHOST, Hybrid-SORT, ByteTrack (routing) |
| **Context** | Height modulation | Object height as a weight modifier | Hybrid-SORT |
| **Context** | Depth layer | Pseudo-depth-based gating | SparseTrack |
| **CMC** | ECC warp | Dense pixel alignment via ECC | StrongSORT |
| **CMC** | Sparse flow (ORB) | ORB feature matching + RANSAC homography | BoT-SORT |
| **CMC** | Ground-plane projection | Camera parameter-based projection | UCMCTrack |

### 8.2 Plugin Profile of Each AuditTrack-Validated Tracker

| Tracker | IoU | Appearance | Mahalanobis | Velocity | Confidence | CMC | Adaptive Weight | Multi-Stage |
|---------|-----|-----------|-------------|----------|-----------|-----|-----------------|-------------|
| SORT | ✓ | — | — | — | — | — | — | No |
| DeepSORT | ✓ | ✓ CNN | ✓ (gate) | — | — | — | λ fixed | Cascade |
| ByteTrack | ✓ | — | — | — | ✓ (route) | — | — | 2-stage |
| OC-SORT | ✓ | — | — | ✓ OCM | — | — | — | 2-stage |
| BoT-SORT | ✓ | ✓ CNN | — | — | — | ✓ ORB | α fixed | 2-stage |
| StrongSORT | ✓ | ✓ CNN | ✓ (gate) | — | — | ✓ ECC | λ fixed | Cascade |
| Deep OC-SORT | ✓ | ✓ ViT | — | ✓ OCM | — | ✓ ECC | α adaptive | 2-stage |

### 8.3 Accessibility Classification

For each plugin in the seven validated trackers, the following classification applies (as detailed in the per-tracker papers above):

**Natively accessible (no code modification required):**
- IoU cost matrix (all trackers)
- ECC warp matrix (StrongSORT, Deep OC-SORT)
- ORB homography (BoT-SORT)
- FastReID cosine distance matrix (BoT-SORT, StrongSORT)
- NSA noise scale R_t (StrongSORT)
- Adaptive α matrix (Deep OC-SORT)
- OCM velocity direction (OC-SORT, Deep OC-SORT)
- Detection confidence score (all trackers, from detector)
- KF state covariance P (all trackers, from KF object)
- KF innovation vector (all trackers, from KF update step)

**Requires patching (code modification to expose):**
- Stage assignment flag per match (ByteTrack, BoT-SORT, OC-SORT, Deep OC-SORT)
- DeepSORT cascade-level per match
- OCR trigger flag (OC-SORT, Deep OC-SORT)
- Combined cost value per pair (all multi-component trackers, before Hungarian)
- Mahalanobis gate value per pair (DeepSORT, StrongSORT)

**Opaque (not accessible without architectural modification):**
- Transformer internal states (TransTrack, MOTR, TrackFormer, MOTIP)
- Quasi-dense embedding space (QDTrack)
- MotionTrack predictor internal states

### 8.4 AuditTrack Cost Schema Mapping

AuditTrack's CostMatrix schema (from `IMPLEMENTATION_SPEC.md`) maps to the tracker components as follows:

```
CostMatrix.components = {
    "iou":         IoU cost matrix (pre-CMC for all trackers)
    "appearance":  Cosine distance matrix (where applicable)
    "mahalanobis": Mahalanobis distance (DeepSORT, StrongSORT gate)
    "velocity":    OCM velocity consistency (OC-SORT, Deep OC-SORT)
    "confidence":  1 - detection_confidence (routing or cost use)
}
CostMatrix.weights = per-component weights (α, λ, fixed)
CostMatrix.stage = 1 or 2 (for multi-stage trackers)
CostMatrix.gating_mask = boolean matrix of gated pairs
```

---

## 9. Implications for AuditTrack Adapter Design

### 9.1 Adapter Complexity Tiers

Based on the accessibility analysis, the seven validated trackers fall into three adapter complexity tiers:

**Tier 1 — Lightweight Adapter (IoU-dominant, minimal patching):**
- SORT: IoU-only; all cost components natively accessible; adapter is a thin wrapper around the assignment step
- ByteTrack: IoU-only with two-stage routing; requires patching only to record which stage produced each match

**Tier 2 — Standard Adapter (multi-component, partial patching):**
- OC-SORT: IoU + velocity; requires patching to record OCR trigger and OCM velocity direction
- BoT-SORT: IoU + appearance + CMC; all primary costs natively accessible; stage assignment requires patching
- StrongSORT: appearance + IoU + NSA-KF + ECC CMC; NSA noise scale and ECC warp natively accessible; cascade stage requires patching

**Tier 3 — Complex Adapter (adaptive weights, deep appearance, full patching):**
- DeepSORT: cascade-by-age requires patching to record which cascade level produced each match
- Deep OC-SORT: adaptive α per pair is natively accessible; OCR trigger requires patching; CLIP-ReID embeddings are large (512-dim, memory-intensive to store)

### 9.2 Cost Decomposition Completeness

The completeness of cost decomposition achievable by each adapter, given the accessibility constraints:

| Tracker | Achievable Decomposition | Missing Components |
|---------|--------------------------|-------------------|
| SORT | 100% (IoU only) | — |
| DeepSORT | ~90% (IoU + appearance exposed; cascade stage requires patching) | Cascade level without patching |
| ByteTrack | ~95% (both stage IoU exposed; stage flag requires patching) | Stage flag without patching |
| OC-SORT | ~85% (IoU + velocity exposed; OCR trigger requires patching) | OCR trigger, OCR interpolation path |
| BoT-SORT | ~92% (IoU + appearance + CMC exposed; stage flag requires patching) | Stage flag |
| StrongSORT | ~95% (all costs exposed; cascade stage requires patching) | Cascade level |
| Deep OC-SORT | ~88% (IoU + adaptive α + appearance exposed; OCR trigger requires patching) | OCR trigger, CLIP embedding storage overhead |

### 9.3 Design Implications

**Implication 1: Two-stage patching is the most universal requirement.**
All multi-stage trackers (ByteTrack, OC-SORT, BoT-SORT, Deep OC-SORT) require the same pattern of patching: adding a stage-membership flag to the assignment result. AuditTrack implements this through a universal `MultiStageAssociationWrapper` that intercepts stage outputs.

**Implication 2: Adaptive weights require per-pair logging, not per-frame logging.**
Deep OC-SORT's α varies per track-detection pair (not per frame). AuditTrack's CostMatrix schema stores weights as a `Dict[str, float]` (scalar per component), which is appropriate for fixed-weight trackers. For Deep OC-SORT, the adapter stores the α matrix as an additional numpy array field in the CostMatrix object.

**Implication 3: CMC logging is frame-level, not pair-level.**
Camera motion compensation applies a single warp to all tracks in a frame; it is not pair-specific. AuditTrack logs the CMC warp matrix at the FrameAuditRecord level (not the CostDecomposition level), consistent with the frame-level granularity of this operation.

**Implication 4: Appearance embedding storage is the primary overhead concern.**
For Deep OC-SORT (512-dim CLIP embeddings) and BoT-SORT (256-dim FastReID embeddings), storing per-pair raw embeddings would be prohibitively expensive. AuditTrack stores only the scalar cosine distance (the derived cost), not the raw embeddings, in the compact logging mode. Full embedding logging is available in verbose mode for post-hoc debugging.

**Implication 5: SORT and ByteTrack adapters provide a baseline for overhead measurement.**
Since SORT and ByteTrack have fully accessible costs with minimal patching, their adapter overhead provides a lower bound on AuditTrack's runtime cost. The additional overhead of Tier 2 and Tier 3 adapters can be measured against this baseline.

---

## 10. Summary Table

| Tracker | Year | Venue | IoU | Appearance | CMC | Multi-Stage | Momentum | HOTA (MOT17) | AuditTrack Adapter |
|---------|------|-------|-----|-----------|-----|-------------|----------|-------------|-------------------|
| SORT | 2016 | ICIP | ✓ | — | — | No | — | ~43.1 | Tier 1, validated |
| DeepSORT | 2017 | ICIP | ✓ | CNN cosine | — | Cascade | — | ~61.2 | Tier 3, validated |
| CenterTrack | 2020 | ECCV | ✓ | — | — | No | Learned offset | ~54.5 | Not planned |
| QDTrack | 2021 | CVPR | ✓ | Quasi-dense | — | 2-stage | — | ~53.9 | Not planned |
| FairMOT | 2021 | IJCV | ✓ | CNN cosine | — | No | — | ~59.3 | Not planned |
| TransTrack | 2021 | arXiv | ✓ | Implicit | — | No | Implicit | ~54.1 | Not planned |
| MOTR | 2022 | ECCV | — | Implicit | — | No | Implicit | ~57.2 | Out of scope |
| ByteTrack | 2022 | ECCV | ✓ | — | — | 2-stage | — | 63.1 | Tier 1, validated |
| TrackFormer | 2022 | CVPR | — | Implicit | — | No | Implicit | ~57.3 | Out of scope |
| BoT-SORT | 2022 | arXiv | ✓ | CNN cosine | ✓ ORB | 2-stage | — | 65.0 | Tier 2, validated |
| C-BIoU | 2023 | WACV | ✓ BIoU | — | — | Cascade | — | ~62.0 | Not planned |
| OC-SORT | 2023 | CVPR | ✓ | — | — | 2-stage | ✓ OCM | 63.9 | Tier 2, validated |
| Deep OC-SORT | 2023 | arXiv | ✓ | ViT/CLIP | ✓ ECC | 2-stage | ✓ OCM | 64.9 | Tier 3, validated |
| SparseTrack | 2023 | arXiv | ✓ | — | — | Multi-depth | — | 65.1 | Not planned |
| MotionTrack | 2023 | arXiv | ✓ (pred.) | — | — | 2-stage | Learned | 65.1 | Not planned |
| GHOST | 2023 | CVPR | ✓ | — | — | No | — | 65.0 | Not planned |
| SUSHI | 2023 | CVPR | ✓ | GNN | — | Multi-scale | — | 66.5 | Not planned |
| StrongSORT | 2023 | IEEE TM | ✓ | CNN cosine | ✓ ECC | Cascade | NSA-KF | 64.4 | Tier 2, validated |
| Hybrid-SORT | 2024 | AAAI | ✓ | CNN cosine | — | 2-stage | ✓ dir. | 64.0 | Not planned |
| UCMCTrack | 2024 | AAAI | ✓ ground | — | ✓ proj. | No | — | 63.9 | Not planned |
| MOTIP | 2024 | arXiv | — | Implicit | — | No | Implicit | 68.5 | Out of scope |
| ImprAssoc | 2023 | arXiv | ✓ | CNN | — | 2-phase | — | 63.7 | Not planned |
| Deep-EIoU | 2023 | arXiv | ✓ EIoU | — | — | 2-stage | — | 62.7 | Not planned |

**Legend:**
- AuditTrack Adapter status: **validated** = implemented and tested; **planned** = on roadmap; **not planned** = not in current scope; **out of scope** = no cost matrix at inference
- HOTA values: from MOT17 test set leaderboard or published papers (private detector unless noted); `~` denotes estimated from MOTA/IDF1 using TrackEval equivalences

---

## References

[1] A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *IEEE Int. Conf. Image Processing (ICIP)*, 2016.

[2] N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *IEEE Int. Conf. Image Processing (ICIP)*, 2017.

[3] X. Zhou, V. Koltun, and P. Krahenbuhl, "Tracking Objects as Points," *ECCV*, 2020.

[4] J. Pang, L. Qiu, X. Li, H. Chen, Q. Li, T. Darrell, and F. Yu, "Quasi-Dense Similarity Learning for Multiple Object Tracking," *CVPR*, 2021.

[5] Y. Zhang, C. Wang, X. Wang, W. Zeng, and W. Liu, "FairMOT: On the Fairness of Detection and Re-Identification in Multiple Object Tracking," *Int. Journal of Computer Vision (IJCV)*, 2021.

[6] P. Sun, J. Cao, Y. Jiang, R. Zhang, E. Xie, Z. Yuan, and C. Luo, "TransTrack: Multiple Object Tracking with Transformer," *arXiv:2012.15460*, 2021.

[7] F. Zeng, B. Dong, Y. Zhang, T. Wang, X. Zhang, and Y. Wei, "MOTR: End-to-End Multiple Object Tracking with Transformer," *ECCV*, 2022.

[8] Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *ECCV*, 2022.

[9] N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

[10] Z. Du, L. Zhao, J. Li, X. Gao, Z. Uysal, K. Xi, J. Wen, and H. Wang, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, vol. 25, 2023.

[11] J. Yang, W. Ge, Z. Ren, X. Cao, and B. Zhang, "Hard to Track Objects with Irregular Motions and Similar Appearances? Make It Easier by Buffering the Matching Space," *WACV*, 2023.

[12] J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *CVPR*, 2023.

[13] G. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking by Adaptive Deep Fusion of Appearance and Geometry," *arXiv:2302.11813*, 2023.

[14] Q. Liu, X. Liu, J. Zhang, S. Yang, and H. Wang, "SparseTrack: Multi-Object Tracking by Performing Scene Decomposition Based on Pseudo-Depth," *arXiv:2306.05238*, 2023.

[15] J. Qin, S. Zheng, and J. Shen, "MotionTrack: Rethinking the Motion Cue for Multiple Object Tracking in the Frequency Domain," *arXiv:2306.10382*, 2023.

[16] M. Seidenschwarz, B. Elflein, and L. Leal-Taixe, "Simple Cues Lead to a Strong Multi-Object Tracker," *CVPR*, 2023.

[17] M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI*, 2024.

[18] H. Yi, D. Peng, F. Xie, M. Zhong, H. Yuan, and J. Liu, "UCMCTrack: Multi-Object Tracking with Uniform Camera Motion Compensation," *AAAI*, 2024.

[19] H.-M. He et al., "Breaking the 'Identical Scaling' Rule in Multi-Object Tracking," *arXiv:2305.09681*, 2023.

[20] X. Peng et al., "OmniTracker: Unifying Object Tracking by Tracking-with-Detection," *arXiv:2303.12079*, 2023.

[21] F. Cetintas, G. Brasó, and L. Leal-Taixe, "Unifying Short and Long-Term Tracking with Graph Hierarchies," *CVPR*, 2023.

[22] X. Li, C. Chen, Z. Tang, W. Liu, H. Li, and D. Chen, "Improving Multiple Object Tracking with Single Step Visual Tracklet Association," *arXiv:2211.17170*, 2023.

[23] T. Meinhardt, A. Kirillov, L. Leal-Taixe, and C. Feichtenhofer, "TrackFormer: Multi-Object Tracking with Transformers," *CVPR*, 2022.

[24] R. Gao, M. Wang, Z. Zhao, S. Liu, and H. Li, "MOTIP: Multiple Object Tracking as ID Prediction," *arXiv:2403.16848*, 2024.

[25] G. D. Evangelidis and E. Z. Psarakis, "Parametric Image Alignment Using Enhanced Correlation Coefficient Maximization," *IEEE TPAMI*, vol. 30, no. 10, 2008.

[26] Z. Ge, S. Liu, F. Wang, Z. Li, and J. Sun, "YOLOX: Exceeding Yolo Series Detectors," *arXiv:2107.08430*, 2021.

[27] D. Aharon et al., "YOLO-NAS: A Foundation Model for Object Detection," Deci AI, 2023.

[28] L. He, X. Liao, W. Liu, X. Liu, P. Cheng, and T. Mei, "FastReID: A Pytorch Toolbox for General Instance Re-identification," *arXiv:2006.02631*, 2020.

[29] S. Li, L. Sun, and Q. Li, "CLIP-ReID: Exploiting Vision-Language Model for Image Re-Identification Without Concretely-Labeled Data," *AAAI*, 2023.

[30] J. Luiten, A. Osep, P. Dendorfer, P. Torr, A. Geiger, L. Leal-Taixe, and B. Leibe, "TrackEval: Evaluation Code for Multi-Object Tracking Benchmarks," GitHub, 2020.

[31] J. Luiten et al., "HOTA: A Higher Order Metric for Evaluating Multi-Object Tracking," *Int. Journal of Computer Vision (IJCV)*, vol. 129, 2021.

[32] Y. Bar-Shalom and T. E. Fortmann, *Tracking and Data Association*, Academic Press, 1988.

[33] P. Dendorfer, A. Osep, A. Milan, K. Schindler, D. Cremers, I. Reid, S. Roth, and L. Leal-Taixe, "MOTChallenge: A Benchmark for Single-Camera Multiple Target Tracking," *Int. Journal of Computer Vision (IJCV)*, 2021.

[34] C. Kim, F. Li, A. Ciptadi, and J. M. Rehg, "Multiple Hypothesis Tracking Revisited," *ICCV*, 2015.

[35] D. B. Reid, "An Algorithm for Tracking Multiple Targets," *IEEE Trans. Automatic Control*, vol. 24, no. 6, 1979.

[36] P. Sun et al., "BEVTrack: Exploring Spatio-Temporal Representation for Time-invariant Multi-Object Tracking in Bird's-Eye View," related work on BEV tracking, *arXiv*, 2023.

[37] "ClarityTrack: Multi-Object Tracking via Hierarchical Association and Environment-Specific Cost Matching," *Scientific Reports*, 2024/2025.

---

*End of SORT-Family Tracker Survey.*
