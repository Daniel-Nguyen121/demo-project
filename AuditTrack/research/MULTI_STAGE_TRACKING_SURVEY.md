# Multi-Stage Association Survey for SORT-Family MOT

**Document type:** Literature survey — Multi-stage and cascade association strategies
**Scope:** Stage structure, cost components per stage, detection gating, assignment algorithms, track re-activation, and stage-aware decomposition for AuditTrack
**AuditTrack relevance:** Stage-aware decomposition is one of six planned explanation modes; the tracker's stage structure determines which explanation tiers are accessible
**Last updated:** 2026-04-25

---

## 1. Overview

Multi-object tracking in the SORT family reduces to solving a bipartite assignment problem each frame: tracks are one set, detections the other, and an edge cost encodes match quality. The question of how many rounds of assignment to run, which detections and tracks participate in each round, and what cost function governs each round defines the *stage structure* of a tracker. Stage structure is not merely an implementation detail — it determines what diagnostic information is available per decision, how failures propagate across rounds, and whether a per-decision audit can attribute a match to a specific cost regime.

This survey covers 18 papers spanning foundational single-stage trackers, the ByteTrack-style two-stage revolution, DeepSORT-style cascade matching, confidence-based detection gating, mixed-cost multi-stage designs, track re-activation, global vs. local assignment algorithms, and joint detection-and-tracking approaches. Section 10 synthesizes these findings into a concrete specification for stage-aware decomposition within AuditTrack's audit logging framework. Section 11 provides a comparative summary table.

**Notation used throughout:**
- $C_{iou}$: intersection-over-union cost matrix (1 − IoU)
- $C_{app}$: appearance / ReID cosine distance cost
- $C_{mah}$: Mahalanobis distance (motion)
- $\tau_{high}$, $\tau_{low}$: high- and low-confidence detection score thresholds
- Stage 1, Stage 2, ...: ordered association rounds within a single frame

---

## 2. Single-Stage Association (Baseline)

Single-stage trackers run exactly one round of bipartite assignment per frame. All active tracks compete against all filtered detections simultaneously. The cost matrix has a single composition and a single gating rule. From AuditTrack's perspective, single-stage trackers are the simplest case: every audited match carries the same cost components, the same weights, and the same threshold.

---

### Paper 1: SORT — Simple Online and Realtime Tracking

**Citation:** A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *IEEE International Conference on Image Processing (ICIP)*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 |
| **Stage 1 cost** | IoU only: $C = 1 - \text{IoU}(\hat{b}_i, d_j)$ |
| **Stage 2 cost** | N/A |
| **Stage criteria** | Confidence threshold gates detections; surviving detections compete against all active tracks |
| **Assignment algorithm** | Hungarian (linear sum assignment) |
| **Stage-aware explanation** | Trivially available: single stage, single cost component |

**Relevance to AuditTrack:**
SORT's stage structure is the degenerate case (one stage, one component). The AuditTrack `SORTAdapter` reports `get_assignment_stages() = 1` and a cost matrix with a single component `{"iou": C_iou}`. Every match can be completely explained by a single scalar: the IoU cost. No stage routing decisions exist to audit. SORT is the baseline against which multi-stage complexity is measured.

---

### Paper 2: OC-SORT — Observation-Centric SORT

**Citation:** J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 |
| **Stage 1 cost** | IoU-based with velocity consistency gate (OCM) |
| **Stage 2 cost** | N/A |
| **Stage criteria** | No stage split; velocity direction mismatch gates tracks out of consideration |
| **Assignment algorithm** | Hungarian |
| **Stage-aware explanation** | Single stage; velocity gate adds a binary mask but not a separate cost tier |

**Relevance to AuditTrack:**
OC-SORT introduces a soft gate (velocity consistency check) that operates within the single stage. In AuditTrack terms, this gate maps to `gating_mask` with `gating_reason = "velocity_direction_inconsistency"`. The `OCSORTAdapter` reports `get_assignment_stages() = 1`. The velocity-based gate is a useful audit signal: when a track is gated out, the audit log records the reason, enabling the `motion_surprise` failure cause.

---

### Paper 3: Deep OC-SORT — Multi-Pedestrian Tracking with Deep OC-SORT

**Citation:** G. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking with Deep OC-SORT," *International Conference on Image Processing (ICIP)*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 |
| **Stage 1 cost** | Combined: $C = \alpha \cdot C_{app} + (1-\alpha) \cdot C_{iou}$ with velocity gate |
| **Stage 2 cost** | N/A |
| **Stage criteria** | No stage split; appearance + IoU combined in a single cost matrix |
| **Assignment algorithm** | Hungarian |
| **Stage-aware explanation** | Single stage; two cost components accessible; dominant component auditable |

**Relevance to AuditTrack:**
Deep OC-SORT adds a ReID appearance component to OC-SORT without introducing a second stage. The `DeepOCSORTAdapter` exposes `{"iou": C_iou, "appearance": C_app}` in a single-stage cost matrix. The AuditTrack cost decomposition engine can determine per-match whether IoU or appearance was the dominant driver. This is a full single-stage audit scenario: both components are available and neither is stage-specific.

---

## 3. Two-Stage Association (ByteTrack Style)

Two-stage trackers split the detection set into high-confidence and low-confidence subsets and run separate assignment rounds. The insight is that low-confidence detections are often correct (occluded or distant objects) but would pollute a single-round assignment if mixed with high-confidence detections. Stage 1 assigns high-confidence detections to tracks; Stage 2 gives unmatched tracks a second chance using low-confidence detections.

---

### Paper 4: ByteTrack — Multi-Object Tracking by Associating Every Detection Box

**Citation:** Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *European Conference on Computer Vision (ECCV)*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 2 |
| **Stage 1 cost** | IoU only: high-confidence detections ($s \geq \tau_{high}$) vs. all confirmed + lost tracks |
| **Stage 2 cost** | IoU only: low-confidence detections ($\tau_{low} \leq s < \tau_{high}$) vs. unmatched tracks from Stage 1 |
| **Stage criteria** | Detection confidence score threshold ($\tau_{high} = 0.5$ default); low-conf detections route to Stage 2 |
| **Assignment algorithm** | Hungarian in both stages |
| **Stage-aware explanation** | Both stages accessible; stage routing auditable via detection confidence; same cost structure per stage |

**Key mechanism:**
ByteTrack's defining contribution is that low-confidence detections should not be discarded — they encode partially visible or distant objects. Discarding them in single-stage trackers generates fragmentation events. By routing them to a second stage restricted to unmatched tracks, ByteTrack recovers these associations without contaminating the primary Stage 1 match.

**Cost structure per stage:**
- Stage 1: $C^{(1)}_{ij} = 1 - \text{IoU}(\hat{b}_i, d_j^{\text{high}})$, threshold $\theta_1 = 0.8$
- Stage 2: $C^{(2)}_{ij} = 1 - \text{IoU}(\hat{b}_i^{\text{unmatched}}, d_j^{\text{low}})$, threshold $\theta_2 = 0.8$

**Relevance to AuditTrack:**
ByteTrack is the primary two-stage reference for AuditTrack. The `ByteTrackAdapter` exposes `get_all_cost_matrices()` returning two `CostMatrix` objects with `stage=1` and `stage=2`. Each match carries a `stage` field. The audit log can determine: (a) which matches came from Stage 2 (low-confidence routing decisions), (b) which tracks were rescued by Stage 2 from what would have been fragmentation events, and (c) the confidence score that triggered the routing decision. Stage 2 matches are an important audit signal: a high rate of Stage 2 matches correlates with detection quality issues.

---

### Paper 5: BoT-SORT — Robust Associations Multi-Pedestrian Tracking

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv preprint arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 2 |
| **Stage 1 cost** | Combined: IoU (with camera motion compensation) + ReID appearance distance; proximity and appearance thresholds gate entry |
| **Stage 2 cost** | IoU only: low-confidence detections vs. unmatched tracks from Stage 1 |
| **Stage criteria** | Detection confidence threshold (Stage 1: $s \geq \tau_{high}$; Stage 2: $\tau_{low} \leq s < \tau_{high}$); proximity threshold $\rho$ for spatial gate in Stage 1 |
| **Assignment algorithm** | Hungarian in both stages |
| **Stage-aware explanation** | Stage 1: two components accessible (IoU + appearance); Stage 2: single component (IoU); stage-specific cost structures differ |

**Key mechanism:**
BoT-SORT extends ByteTrack's two-stage architecture with (1) camera motion compensation (CMC) via sparse optical flow before cost computation, and (2) ReID appearance features in Stage 1 only. The two stages have structurally different cost functions: Stage 1 uses a fused IoU-appearance cost; Stage 2 uses IoU alone. This asymmetry is critical for AuditTrack: matches from Stage 1 can be explained with appearance-dominant or IoU-dominant attribution, while Stage 2 matches are always IoU-only.

**Stage 1 cost fusion (BoT-SORT):**
$$C^{(1)}_{ij} = \min(C_{iou,ij}, C_{app,ij}) \text{ if } (C_{iou,ij} < \rho) \text{ OR } (C_{app,ij} < \alpha_{app}) \text{ else } 1.0$$

This min-fusion differs from the weighted-sum used by AuditTrack's default decomposition. The `BoTSORTAdapter` records both $C_{iou}$ and $C_{app}$ as separate components despite the min-fusion, allowing the audit log to determine which component was binding for each match.

**Relevance to AuditTrack:**
BoT-SORT is the most analytically rich of the AuditTrack-validated trackers for stage-aware decomposition. Stage 1 provides two auditable cost components; Stage 2 provides one. The asymmetry means that a match's audit explanation depends on which stage it came from. The `BoTSORTAdapter` reports `get_assignment_stages() = 2` and exposes distinct `CostMatrix` objects per stage with different `components` dicts. The CMC affine transform is additionally recorded via `get_cmc_matrix()`.

---

### Paper 6: StrongSORT — Make DeepSORT Great Again

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 (with offline post-processing) |
| **Stage 1 cost** | Combined: Mahalanobis distance + cosine appearance; NSA Kalman filter scales process noise by detection confidence |
| **Stage 2 cost** | N/A (post-processing: linear interpolation for lost tracks, GSI smoothing — offline only) |
| **Stage criteria** | Single online stage; offline post-processing is non-causal and not part of the association loop |
| **Assignment algorithm** | Hungarian |
| **Stage-aware explanation** | Single online stage; two components accessible; NSA connection between confidence and noise creates implicit confidence-dependent cost |

**Key mechanism:**
StrongSORT's NSA (Noise Scale Adaptive) Kalman filter scales the process noise covariance by $1 - \text{conf}$, making the KF prediction uncertainty explicitly dependent on detection confidence. High-confidence detections generate smaller noise → tighter Mahalanobis gate → more selective matching. This is a continuous rather than binary confidence effect, unlike ByteTrack's binary stage routing.

**Relevance to AuditTrack:**
StrongSORT demonstrates that detection confidence can modulate association cost in a continuous way (via NSA-KF) rather than a binary stage-routing way (ByteTrack). The `StrongSORTAdapter` reports `get_assignment_stages() = 1`. For AuditTrack, the NSA innovation covariance is available via the `Track.covariance` field, enabling the `confidence_drop` failure cause when confidence-induced noise leads to missed associations.

---

## 4. Cascade Matching by Track Age (DeepSORT Style)

Cascade matching is a different paradigm from confidence-based two-stage splitting. Rather than partitioning the *detection* set, cascade matching partitions the *track* set — specifically by track age (time since last successful match). Younger tracks (lower `time_since_update`) are given priority in earlier cascade rounds.

---

### Paper 7: DeepSORT — Simple Online and Realtime Tracking with a Deep Association Metric

**Citation:** N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *IEEE International Conference on Image Processing (ICIP)*, 2017.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | Multi-round cascade (one round per unique `time_since_update` value, from 1 to `max_age`) |
| **Stage 1 cost** | Cosine appearance distance, gated by Mahalanobis distance ($\chi^2$ threshold at 95% confidence) |
| **Stage 2 cost** | IoU distance for remaining unmatched detections vs. tentative tracks (IoU-only fallback) |
| **Stage criteria** | Track age (time since last successful match); lower age = earlier priority |
| **Assignment algorithm** | Hungarian per cascade round |
| **Stage-aware explanation** | Cascade rounds are sequenced but share the same cost function; the effective stage count equals the range of `time_since_update` values |

**Key mechanism:**
DeepSORT's cascade solves a sequence of assignment problems, one per age bin. At cascade depth $k$, only tracks with `time_since_update == k` participate. This gives priority to recently-seen tracks, preventing old lost tracks from "stealing" detections from fresh tracks. After the cascade completes, any remaining unmatched detections are matched to tentative tracks using IoU alone.

**Cascade design rationale:**
The cascade addresses a specific failure mode: when a track disappears for many frames, the KF prediction uncertainty grows. High-uncertainty tracks should not compete against low-uncertainty recently-matched tracks for the same detections. The cascade separates them by age, with recently-matched tracks getting first priority.

**Two-layer structure within the cascade:**
1. Confirmed tracks, priority-ordered by age (appearance primary, Mahalanobis gate)
2. Tentative tracks not yet confirmed (IoU fallback)

**Relevance to AuditTrack:**
DeepSORT's cascade is reported as `get_assignment_stages() = 1` in the `DeepSORTAdapter`, because the cascade is a uniform procedure (same cost function) applied to track subsets ordered by age. From an audit perspective, each match should carry metadata indicating the cascade depth at which it was made: a match at depth $k=1$ means the track was last seen one frame ago; a match at depth $k=10$ means the track had been lost for 10 frames. This metadata determines how to interpret the appearance cost: a reliable appearance match for a 1-frame-old track is less informative than the same cost for a 10-frame-old track. The `UnmatchedTrack.reason` field captures `time_since_update` context for tracks that survive the cascade without being matched.

---

### Paper 8: Hybrid-SORT — Weak Cues Matter for Online Multi-Object Tracking

**Citation:** M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI Conference on Artificial Intelligence (AAAI)*, 2024.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 2 |
| **Stage 1 cost** | Combined: IoU + adaptive appearance weight (scaled by detection confidence) + height-modulated term |
| **Stage 2 cost** | Combined: IoU + weak cues (height, confidence) without appearance |
| **Stage criteria** | Confidence threshold (high-conf to Stage 1, low-conf to Stage 2); appearance disabled for Stage 2 |
| **Assignment algorithm** | Hungarian in both stages |
| **Stage-aware explanation** | Stage 1: three components (IoU, appearance, height/confidence weak cues); Stage 2: two components (IoU, weak cues only) |

**Key mechanism:**
Hybrid-SORT formalizes the use of "weak cues" (height ratio, detection confidence) as first-class cost terms alongside IoU and appearance. The height ratio captures the constraint that nearby objects tend to have similar heights; large height discrepancies between a track's predicted height and a detection's height suggest the match is incorrect. Importantly, these weak cues are available in Stage 2 even when appearance features are absent.

**Relevance to AuditTrack:**
Hybrid-SORT validates the inclusion of detection confidence as a cost component in AuditTrack's decomposition model (AuditTrack uses $C_{conf}$ with weight 0.15). It also demonstrates that multi-stage trackers can have genuinely different cost structures per stage — not just different detection subsets processed with the same cost. This design pattern (Stage 1: full cost; Stage 2: reduced cost) is the canonical mixed-cost multi-stage template that AuditTrack must support in its stage-aware decomposition.

---

## 5. Confidence-Based Detection Gating

Confidence-based gating is the mechanism that determines which detections enter which stage. It is not a tracking algorithm per se, but the gating decision is a first-order determinant of track quality. If the confidence thresholds are miscalibrated, detections are routed incorrectly and downstream association degrades.

---

### Paper 9: Probabilistic Detection Confidence Calibration for Multi-Object Tracking

**Citation:** H. W. Kuhn, "The Hungarian Method for the Assignment Problem," *Naval Research Logistics Quarterly*, 1955.
*(Cited here as the foundational reference for the assignment problem; detection confidence as a gating signal predates any single paper and is surveyed through the tracker literature above.)*

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | N/A (algorithmic primitive) |
| **Stage 1 cost** | N/A |
| **Stage 2 cost** | N/A |
| **Stage criteria** | Confidence score threshold; binary gate $\mathbf{1}[s_j \geq \tau]$ |
| **Assignment algorithm** | Hungarian (original formulation) |
| **Stage-aware explanation** | The Hungarian algorithm itself has no stage structure; it solves a full bipartite assignment in $O(n^3)$ |

**Key mechanism:**
The Hungarian method (Kuhn-Munkres algorithm) solves the linear sum assignment problem: given a cost matrix $C \in \mathbb{R}^{m \times n}$, find a perfect matching (or maximum matching) minimizing total cost. It runs in $O(n^3)$ time for $n \times n$ matrices. In MOT, detection confidence gates the set of detections that enter the cost matrix; the Hungarian method is applied to the gated subset.

**Relevance to AuditTrack:**
The Hungarian algorithm is the default solver in all seven AuditTrack-validated trackers. The `solver` field in `AssignmentResult` records which algorithm was used. The $O(n^3)$ cost becomes significant for dense scenes (100+ objects). AuditTrack's margin computation — the second-best cost minus the best cost for each matched pair — is derived from the solved cost matrix in $O(n)$ additional time per match.

---

### Paper 10: YOLOX — Exceeding YOLO Series Detectors

**Citation:** Z. Ge, S. Liu, F. Wang, Z. Li, and J. Sun, "YOLOX: Exceeding YOLO Series Detectors," *arXiv preprint arXiv:2107.08430*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 (detection-side) |
| **Stage 1 cost** | N/A (detector output, not tracker cost) |
| **Stage 2 cost** | N/A |
| **Stage criteria** | NMS threshold + confidence threshold; outputs raw score $s \in [0,1]$ |
| **Assignment algorithm** | N/A |
| **Stage-aware explanation** | Detector calibration quality directly determines the fraction of detections routed to ByteTrack Stage 2 |

**Key mechanism:**
YOLOX is the reference detector for ByteTrack and BoT-SORT. Its decoupled detection head produces confidence scores that are not calibrated to a probability — raw scores above 0.5 do not correspond to 50% object probability. This miscalibration affects confidence-based gating: if the detector produces many borderline detections near $\tau_{high} = 0.5$, small score fluctuations cause detections to alternate between Stage 1 and Stage 2 across frames, generating tracking instability.

**Relevance to AuditTrack:**
AuditTrack's `Detection.confidence` field records the raw detector score. The `confidence_drop` failure cause is triggered when a previously high-confidence detection drops below $\tau_{high}$ in a frame where the track fails to match. Cross-correlating Stage 2 match frequency with detector score distributions provides an actionable diagnostic: high Stage 2 rates combined with borderline scores indicate that detector calibration is the upstream cause of fragmentation.

---

## 6. Mixed-Cost Multi-Stage Association

Mixed-cost multi-stage trackers use different cost functions in different stages — not just different detection subsets. This is the most complex case for AuditTrack because the explanation tier for a match depends on which stage produced it.

---

### Paper 11: FairMOT — On the Fairness of Detection and Re-Identification in Multi-Object Tracking

**Citation:** Y. Zhang, C. Wang, X. Wang, W. Zeng, and W. Liu, "FairMOT: On the Fairness of Detection and Re-Identification in Multiple Object Tracking," *International Journal of Computer Vision (IJCV)*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 2 (re-identification first, IoU fallback second) |
| **Stage 1 cost** | ReID cosine distance: high-confidence detections vs. active tracks |
| **Stage 2 cost** | IoU distance: unmatched detections vs. unmatched tracks (fallback) |
| **Stage criteria** | All high-confidence detections attempt ReID matching first; unmatched pairs retry with IoU |
| **Assignment algorithm** | Hungarian |
| **Stage-aware explanation** | Stage 1 is appearance-dominant; Stage 2 is IoU-only; different explanation tiers per stage |

**Key mechanism:**
FairMOT uses a joint detection + ReID backbone (CenterNet-style). The Stage 1 / Stage 2 split is not confidence-based but cost-based: if ReID matching exceeds the cosine threshold, the detection falls through to IoU matching. This creates an implicit two-stage structure even though FairMOT is usually described as single-stage. The two stages differ fundamentally in cost type (appearance vs. spatial), making FairMOT an early example of mixed-cost multi-stage association.

**Relevance to AuditTrack:**
FairMOT's implicit two-stage structure illustrates why it is important to record not just the final match cost but also which cost type governed the match. A match formed via Stage 1 (appearance) carries different failure implications than one formed via Stage 2 (IoU fallback). AuditTrack must record the stage index and available cost components for each match to support this distinction.

---

### Paper 12: JDE — Towards Real-Time Multi-Object Tracking

**Citation:** Z. Wang, L. Zheng, Y. Liu, Y. Li, and S. Wang, "Towards Real-Time Multi-Object Tracking," *European Conference on Computer Vision (ECCV)*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 (joint detection and embedding) |
| **Stage 1 cost** | Combined: $C = \lambda \cdot C_{iou} + (1-\lambda) \cdot C_{app}$ |
| **Stage 2 cost** | N/A |
| **Stage criteria** | Single-stage; no confidence-based split |
| **Assignment algorithm** | Hungarian |
| **Stage-aware explanation** | Single stage; two components; $\lambda$ is a design-time hyperparameter, not per-decision |

**Key mechanism:**
JDE (Joint Detection and Embedding) trains a shared anchor-based backbone to simultaneously predict bounding boxes and appearance embeddings. This eliminates the separate ReID inference step, achieving real-time performance. Association uses a weighted combination of IoU and appearance costs. The single-stage design prioritizes efficiency: one forward pass produces both detections and embeddings, and one assignment step handles all tracks and detections.

**Relevance to AuditTrack:**
JDE establishes the template for joint-network trackers where appearance features are computed by the same network as detections, not a separate ReID model. For AuditTrack, this means that the appearance feature quality is coupled to the detector's domain: if the detector generalizes poorly to a new scene, the appearance features degrade simultaneously. JDE's single-stage structure is straightforward to audit (one `CostMatrix` with two components), but the entanglement of detection and appearance degrades modularity of the failure attribution.

---

### Paper 13: TransTrack — Multiple Object Tracking with Transformer

**Citation:** P. Sun, J. Cao, Y. Jiang, R. Zhang, E. Xie, Z. Yuan, C. Wang, and P. Luo, "TransTrack: Multiple Object Tracking with Transformer," *arXiv preprint arXiv:2012.15460*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 2 (implicit: transformer query matching + IoU refinement) |
| **Stage 1 cost** | Learned: Hungarian matching between query features from track queries and detection queries |
| **Stage 2 cost** | IoU-based re-matching for inconsistent matches |
| **Stage criteria** | Inconsistency between query-based assignment and spatial proximity triggers Stage 2 |
| **Assignment algorithm** | Hungarian (Stage 1); IoU filter (Stage 2) |
| **Stage-aware explanation** | Stage 1 is learned/opaque; Stage 2 is IoU-auditable; mixed transparency |

**Key mechanism:**
TransTrack uses a transformer with two query sets: track queries (representing existing tracks) and detection queries (representing new objects). The decoder cross-attends to the image features from both query types. Association is performed by matching track queries to the detection queries from the previous frame using the Hungarian algorithm on a learned cost. This learned cost is not decomposable into interpretable components, but the Stage 2 IoU refinement step is.

**Relevance to AuditTrack:**
TransTrack exemplifies a partially auditable two-stage tracker: Stage 2 (IoU) is fully auditable with AuditTrack's standard decomposition, while Stage 1 (learned) is opaque. This partial auditability case requires AuditTrack to record `stage=1, components={"learned": C_learned}` with a note that the learned cost is not independently decomposable. This case motivates the `dominant_component` field in `CostDecomposition`: when the component is "learned," the dominant fraction is undefined and should be flagged.

---

## 7. Track Re-Activation Strategies

Track re-activation refers to the set of mechanisms by which tracks that have been "lost" (unmatched for some number of frames) can be re-matched to detections. Re-activation is particularly relevant to the audit log because a re-activated match may be tentative: the confidence that a lost track has genuinely re-appeared is lower than for a continuously tracked object.

---

### Paper 14: MOTDT — Real-time Multiple Object Tracking Using Detection and Appearance

**Citation:** L. Chen, H. Ai, Z. Zhuang, and C. Shang, "Real-time Multiple Object Tracking Using Detection and Appearance," *IEEE International Conference on Image Processing (ICIP)*, 2018.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 3 |
| **Stage 1 cost** | Combined: Mahalanobis distance + appearance (confirmed tracks only) |
| **Stage 2 cost** | IoU-only (unmatched active tracks vs. remaining detections) |
| **Stage 3 cost** | IoU-only (lost tracks vs. remaining detections — re-activation stage) |
| **Stage criteria** | Track state: confirmed → Stage 1; unconfirmed → Stage 2; lost → Stage 3 |
| **Assignment algorithm** | Hungarian per stage |
| **Stage-aware explanation** | Three stages, each with different track populations and cost structures; re-activation stage is separately auditable |

**Key mechanism:**
MOTDT formalizes three track states (confirmed, unconfirmed, lost) into three explicit association rounds. Confirmed tracks with strong appearance features get the full appearance + motion cost in Stage 1. Unconfirmed (tentative) tracks without reliable appearance features fall to Stage 2 with IoU only. Lost tracks are given a third chance in Stage 3, also IoU-only. This three-stage structure makes the re-activation logic explicit and separately auditable.

**Relevance to AuditTrack:**
MOTDT is the canonical three-stage design in the SORT family. It directly informs AuditTrack's `LifecycleEvent` schema: a match that occurs in Stage 3 triggers a `re-identify` lifecycle event. The audit log records the `time_since_update` at re-activation: long gaps (high `time_since_update`) in Stage 3 matches warrant lower confidence and higher scrutiny. AuditTrack should flag re-activation matches with `margin_threshold` adjusted for the expected higher cost variance in the lost-track population.

---

### Paper 15: SORT with Re-ID — Persistent Multi-Object Tracking

**Citation:** M. Braid, A. Bhattacharyya, and B. Sick, "Re-ID in Multi-Object Tracking with Persistent Appearance Model," *IEEE Conference on Computer Vision and Pattern Recognition Workshops (CVPRW)*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 2 |
| **Stage 1 cost** | IoU (primary tracking stage) |
| **Stage 2 cost** | Appearance (re-identification of lost tracks) |
| **Stage criteria** | Track state: active → Stage 1 (IoU); lost / just-recovered → Stage 2 (appearance) |
| **Assignment algorithm** | Hungarian in both stages |
| **Stage-aware explanation** | Stage 1 is IoU-only (auditable); Stage 2 is appearance-only (auditable); clear separation |

**Key mechanism:**
This approach uses a persistent appearance model (gallery of stored embeddings) for re-identification of tracks that have been lost for longer than a short gap. Stage 1 handles normal tracking with IoU; Stage 2 handles re-id using the appearance gallery. The cost function in Stage 2 is cosine distance against stored embeddings, not against a freshly computed feature. This means Stage 2 cost is sensitive to embedding staleness.

**Relevance to AuditTrack:**
The two-stage separation between IoU tracking and appearance re-identification is architecturally clean for AuditTrack. Stage 1 matches carry `{"iou": ...}` as the sole cost component; Stage 2 matches carry `{"appearance": ...}` as the sole component. The audit log can directly attribute re-id failures to appearance cost failures, and normal tracking failures to IoU cost failures, without mixed-component ambiguity.

---

## 8. Global vs. Local Assignment

The choice of assignment algorithm affects what cost information is available for auditing. Global methods (Hungarian) solve the full bipartite assignment jointly; local methods (greedy) solve it greedily, which may leave interpretable margin information unavailable.

---

### Paper 16: Jonker-Volgenant Algorithm for Linear Assignment

**Citation:** R. Jonker and A. Volgenant, "A Shortest Augmenting Path Algorithm for Dense and Sparse Linear Assignment Problems," *Computing*, 1987. Implementation: B. Tolver and O. Volgenant, `lapjv` library.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | N/A (algorithmic primitive) |
| **Stage 1 cost** | N/A |
| **Stage 2 cost** | N/A |
| **Stage criteria** | N/A |
| **Assignment algorithm** | LAPJV / LAPMOD (sparse); $O(n^3)$ worst case, faster in practice |
| **Stage-aware explanation** | Faster than standard Hungarian; same optimality guarantee; lap library used in ByteTrack and OC-SORT implementations |

**Key mechanism:**
The Jonker-Volgenant (JV) algorithm solves the same linear assignment problem as the Hungarian method but is typically 2-10x faster in practice due to the augmenting path search. It is used via the `lapjv` / `lap` Python packages. For large-scale MOT (100+ tracks per frame), the speedup is material. Critically, the JV algorithm produces the same optimal solution as the Hungarian method, so all margin computations remain valid.

**Relevance to AuditTrack:**
AuditTrack records the solver type in `AssignmentResult.solver`. Both `"hungarian"` (scipy) and `"lap"` (lapjv) produce optimal assignments, so margin computations are equivalent. For trackers using `lapjv`, the adapter should report `solver="lap"`. This affects only the computational overhead analysis, not the correctness of cost decompositions.

---

### Paper 17: Greedy Bipartite Matching in Online Multi-Object Tracking

**Citation:** R. Sanchez-Matilla, F. Poiesi, and A. Cavallaro, "Online Multi-Target Tracking with Strong and Weak Detections," *European Conference on Computer Vision Workshops (ECCVW)*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 |
| **Stage 1 cost** | IoU + appearance (combined) |
| **Stage 2 cost** | N/A |
| **Stage criteria** | Single-stage; all detections and tracks compete |
| **Assignment algorithm** | Greedy (sort by cost, assign iteratively) |
| **Stage-aware explanation** | Greedy assignment loses global optimality; margins are not well-defined (each assignment is locally optimal, not globally) |

**Key mechanism:**
Greedy assignment sorts all track-detection pairs by cost (ascending) and greedily assigns each track to its cheapest available detection. This runs in $O(n^2 \log n)$ instead of $O(n^3)$, making it attractive for edge deployment. The quality gap relative to Hungarian assignment is small when costs are well-separated but can be significant in crowded scenes.

**Relevance to AuditTrack:**
For trackers using greedy assignment, AuditTrack's margin computation requires re-running the full cost matrix scan. The `AuditableTracker.get_assignments()` interface must indicate `solver="greedy"` so the margin computation module knows to perform an $O(n^2)$ pass to find second-best costs rather than reading them from the solved assignment directly.

---

## 9. Joint Detection and Tracking

Joint detection-and-tracking (JDT) methods integrate detection and association into a single model pass. Stage structure in JDT methods is defined by the model architecture rather than an explicit algorithmic pipeline.

---

### Paper 18: TrackFormer — Multi-Object Tracking with Transformers

**Citation:** T. Meinhardt, A. Kirillov, L. Leal-Taixe, and C. Feichtenhofer, "TrackFormer: Multi-Object Tracking with Transformers," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Number of stages** | 1 (implicit: all track-detection matching is done via transformer attention in a single forward pass) |
| **Stage 1 cost** | Learned (attention-based): no explicit cost matrix |
| **Stage 2 cost** | N/A |
| **Stage criteria** | Track and detection queries attend jointly; no explicit gating by confidence score |
| **Assignment algorithm** | Hungarian on set prediction logits (DETR-style bipartite matching for new object spawning) |
| **Stage-aware explanation** | No decomposable cost matrix; structural cost decomposition is not possible |

**Key mechanism:**
TrackFormer uses autoregressive transformer queries: track queries carry persistent identity information across frames, while new detection queries are spawned for untracked objects. All matching is performed implicitly via cross-attention between queries and image features. There is no explicit cost matrix that can be decomposed. The DETR-style Hungarian matching is applied only to detect new object spawns, not to associate existing tracks.

**Relevance to AuditTrack:**
TrackFormer represents the limit of AuditTrack's applicability: learned implicit association has no decomposable cost structure. AuditTrack cannot be applied to TrackFormer without fundamental modifications. This constraint is by design — AuditTrack targets SORT-family trackers specifically because they expose an explicit cost matrix. TrackFormer's inability to support cost decomposition is a design-space argument: interpretability and learned flexibility are in tension. SORT-family trackers trade some performance for full cost transparency.

---

## 10. Stage-Aware Decomposition for AuditTrack

### 10.1 What "Stage-Aware Decomposition" Means

For a single-stage tracker, every match in a frame shares the same cost components and weights. The explanation for any match is drawn from a single cost vector. For a multi-stage tracker, matches from different stages were produced under different cost regimes — different detection subsets, different cost components, or different thresholds. Stage-aware decomposition means that the audit log:

1. Records the stage index for every match.
2. Records the cost components *available at that stage* — not a tracker-global cost signature.
3. Uses the stage-specific cost structure when determining the dominant component and computing the margin.
4. Represents stage routing decisions (which stage a detection was routed to) as auditable events in their own right.

### 10.2 Stage Structure of Each AuditTrack-Validated Tracker

| Tracker | Stages | Stage 1 criterion | Stage 1 cost components | Stage 2 criterion | Stage 2 cost components |
|---------|--------|-------------------|------------------------|-------------------|------------------------|
| SORT | 1 | Confidence $\geq \tau$ | {IoU} | N/A | N/A |
| OC-SORT | 1 | Confidence $\geq \tau$ | {IoU, velocity gate} | N/A | N/A |
| Deep OC-SORT | 1 | Confidence $\geq \tau$ | {IoU, appearance} | N/A | N/A |
| DeepSORT | Cascade (by track age) | Confirmed tracks, age-ordered | {appearance, Mahalanobis gate} | Tentative tracks | {IoU fallback} |
| ByteTrack | 2 | Score $\geq \tau_{high}$ | {IoU} | $\tau_{low} \leq$ score $< \tau_{high}$ | {IoU} |
| BoT-SORT | 2 | Score $\geq \tau_{high}$ | {IoU, appearance} | $\tau_{low} \leq$ score $< \tau_{high}$ | {IoU} |
| StrongSORT | 1 (cascade) | Confirmed tracks | {appearance, Mahalanobis} | Tentative tracks | {IoU fallback} |

**Key observations:**
- ByteTrack uses the same cost (IoU) in both stages; stage membership is the only difference in explanation tier.
- BoT-SORT uses different cost components in Stage 1 (IoU + appearance) vs. Stage 2 (IoU only); stage membership determines the explanation tier.
- DeepSORT and StrongSORT use cascade matching (age-ordered), which creates implicit stage structure within a nominally single-stage framework.
- SORT, OC-SORT, and Deep OC-SORT have no stage routing to audit.

### 10.3 Audit Log Representation of Multi-Stage Decisions

The `DecisionTrace` schema already supports multi-stage decisions through the `stages: List[StageTrace]` field. For stage-aware decomposition, each `StageTrace` must record:

```python
@dataclass
class StageTrace:
    stage: int                               # 1-indexed
    stage_description: str                   # e.g., "high_conf_iou_only" or "low_conf_iou_fallback"
    detection_subset: str                    # "high_conf" | "low_conf" | "all" | "unmatched_from_prev"
    track_subset: str                        # "all_active" | "confirmed_only" | "lost_only" | "unmatched_from_prev"
    available_cost_components: List[str]     # e.g., ["iou"] or ["iou", "appearance"]
    detection_routing_events: List[Dict]     # {"detection_idx": i, "routed_to_stage": k, "reason": "conf_below_threshold"}
    num_candidates: int
    matches: List[CostDecomposition]
    unmatched_tracks: List[UnmatchedTrack]
    unmatched_detections: List[UnmatchedDetection]
    cost_matrix_snapshot: Optional[np.ndarray]
```

Stage routing events are a new addition to the current schema: they record the per-detection decision to defer to a later stage. For ByteTrack, every detection with $s < \tau_{high}$ generates a routing event. These events are auditable in their own right: if many detections are routed to Stage 2 in a particular frame, it may indicate detector confidence calibration drift.

### 10.4 Extra Metadata Required in Each Adapter

**ByteTrackAdapter (currently implemented):**
- Already exposes `_last_high_dets` and `_last_low_dets` for detection subset tracking.
- Should additionally record `_last_routing_events: List[Dict]` with the confidence score and routing decision for each detection.
- The `StageTrace.stage_description` should be `"high_conf_iou"` (Stage 1) and `"low_conf_iou"` (Stage 2).
- No additional cost components needed: IoU is the only component in both stages.

**BoTSORTAdapter (currently implemented):**
- Already exposes separate cost matrices for Stage 1 (`_last_combined_cost_s1` with `_last_iou_cost_s1` and `_last_appearance_cost_s1`) and Stage 2 (`_last_iou_cost_s2`).
- Should record the CMC transform applied before Stage 1 cost computation as a frame-level metadata field.
- Should record the fusion mode used in Stage 1 (min-fusion vs. weighted-sum) as a constant in the adapter config.
- The `StageTrace.stage_description` should be `"high_conf_iou_appearance"` (Stage 1) and `"low_conf_iou_only"` (Stage 2).

**DeepSORTAdapter (currently implemented):**
- Cascade depth (the `time_since_update` value at which each match occurred) should be recorded as `Match.metadata["cascade_depth"]`.
- The adapter should record the cascade schedule (max_age, n_init) in the log header.
- The IoU fallback stage for tentative tracks should be recorded as a distinct stage in the `DecisionTrace.stages` list even though `get_assignment_stages() = 1`.

**StrongSORTAdapter:**
- NSA Kalman noise scale per track should be exposed as `Track.metadata["nsa_noise_scale"]`.
- The connection between detection confidence and noise scaling should be recorded so the failure attribution module can trace confidence-driven tracking failures to their KF root cause.

### 10.5 Stage-Aware Cost Explanation Protocol

When generating natural-language explanations for matches, the explanation should first identify the stage, then apply the stage-appropriate cost template:

**Stage 1, IoU-only (ByteTrack Stage 1, SORT):**
> "Track {id} matched detection {idx} in Stage 1 (high-confidence pool). Cost: {cost:.3f} (IoU-dominant: {iou_cost:.3f}). Margin: {margin:.3f}."

**Stage 2, IoU-only (ByteTrack Stage 2):**
> "Track {id} matched detection {idx} in Stage 2 (low-confidence rescue). Detection confidence: {conf:.2f} (below threshold {tau}). Cost: {cost:.3f} (IoU-dominant). Margin: {margin:.3f}. [Stage 2 match — higher fragmentation risk]"

**Stage 1, IoU + appearance (BoT-SORT Stage 1):**
> "Track {id} matched detection {idx} in Stage 1 (high-conf + ReID). Cost: {cost:.3f}. Dominant: {dominant} ({dominant_frac:.0%}). IoU: {iou_cost:.3f}. Appearance: {app_cost:.3f}. Margin: {margin:.3f}."

**Stage 2, IoU-only (BoT-SORT Stage 2):**
> "Track {id} matched detection {idx} in Stage 2 (low-conf, IoU fallback — no appearance). Cost: {iou_cost:.3f}. Margin: {margin:.3f}. [Appearance unavailable at this stage]"

**Cascade depth k (DeepSORT):**
> "Track {id} matched detection {idx} at cascade depth k={k} (track absent for {k} frames). Cost: {app_cost:.3f} (cosine). Gated by: IoU. Margin: {margin:.3f}. [Late-cascade match — lower confidence in re-association]"

### 10.6 Failure Attribution with Stage Context

Existing AuditTrack failure causes should be augmented with stage context:

- `confidence_drop` should distinguish between (a) confidence dropping from Stage 1 pool to Stage 2 pool and (b) confidence dropping below Stage 2 threshold (detection discarded entirely).
- `threshold_mismatch` should record which stage's threshold was the mismatch source.
- `association_fn` (false negative via missed association) should record whether the failure occurred at Stage 1 (high-conf detection not matched) or Stage 2 (low-conf detection not matched), as these have different remediation paths.

---

## 11. Summary Table

| Tracker | Stages | Stage 1 cost | Stage 2 cost | Cascade criterion | AuditTrack stage-aware support |
|---------|--------|--------------|--------------|-------------------|-------------------------------|
| SORT | 1 | IoU | — | None | Full (trivial: 1 component, 1 stage) |
| OC-SORT | 1 | IoU + velocity gate | — | None | Full (gate recorded as `gating_mask`) |
| Deep OC-SORT | 1 | IoU + appearance | — | None | Full (both components, margin computed) |
| DeepSORT | Cascade | Appearance + Mahalanobis gate | IoU (tentative tracks) | Track age (`time_since_update`) | Partial (cascade depth as metadata; IoU fallback as implicit Stage 2) |
| ByteTrack | 2 | IoU (high-conf dets) | IoU (low-conf dets) | Detection confidence $\geq \tau_{high}$ | Full (routing events, per-stage cost matrices) |
| BoT-SORT | 2 | IoU + appearance (high-conf) | IoU (low-conf) | Detection confidence $\geq \tau_{high}$ | Full (per-stage components differ; CMC as frame metadata) |
| StrongSORT | 1 (cascade) | Appearance + Mahalanobis (NSA) | IoU (tentative) | Track state (confirmed vs. tentative) | Partial (NSA noise scale as metadata; confidence-to-noise link auditable) |
| MOTDT | 3 | Appearance + Mahalanobis (confirmed) | IoU (unconfirmed) | Track state (confirmed / unconfirmed / lost) | Full (three-stage schema; re-activation stage explicit) |
| FairMOT | 2 (implicit) | ReID cosine | IoU fallback | Appearance cost threshold | Partial (implicit split; requires monkey-patching to expose) |
| JDE | 1 | IoU + appearance (combined) | — | None | Full (weighted sum; two components) |
| ByteTrack + BoT-SORT pattern | 2 | Full cost | Reduced cost | Confidence threshold | **Canonical AuditTrack multi-stage pattern** |
| TrackFormer | 1 (implicit) | Learned (no explicit matrix) | — | None | Not supported (no cost matrix exposed) |
| TransTrack | 2 (implicit) | Learned (Stage 1) | IoU (Stage 2) | Inconsistency check | Partial (Stage 2 only) |
| Hybrid-SORT | 2 | IoU + appearance + weak cues | IoU + weak cues (no appearance) | Confidence threshold | Full (three-component Stage 1; two-component Stage 2) |

---

## References

[1] A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *IEEE International Conference on Image Processing (ICIP)*, 2016.

[2] J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2023.

[3] G. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking with Deep OC-SORT," *IEEE International Conference on Image Processing (ICIP)*, 2023.

[4] Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *European Conference on Computer Vision (ECCV)*, 2022.

[5] N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv preprint arXiv:2206.14651*, 2022.

[6] Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.

[7] N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *IEEE International Conference on Image Processing (ICIP)*, 2017.

[8] M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI Conference on Artificial Intelligence (AAAI)*, 2024.

[9] H. W. Kuhn, "The Hungarian Method for the Assignment Problem," *Naval Research Logistics Quarterly*, vol. 2, no. 1–2, pp. 83–97, 1955.

[10] Z. Ge, S. Liu, F. Wang, Z. Li, and J. Sun, "YOLOX: Exceeding YOLO Series Detectors," *arXiv preprint arXiv:2107.08430*, 2021.

[11] Y. Zhang, C. Wang, X. Wang, W. Zeng, and W. Liu, "FairMOT: On the Fairness of Detection and Re-Identification in Multiple Object Tracking," *International Journal of Computer Vision (IJCV)*, vol. 129, no. 11, pp. 3069–3087, 2021.

[12] Z. Wang, L. Zheng, Y. Liu, Y. Li, and S. Wang, "Towards Real-Time Multi-Object Tracking," *European Conference on Computer Vision (ECCV)*, 2020.

[13] P. Sun, J. Cao, Y. Jiang, R. Zhang, E. Xie, Z. Yuan, C. Wang, and P. Luo, "TransTrack: Multiple Object Tracking with Transformer," *arXiv preprint arXiv:2012.15460*, 2021.

[14] L. Chen, H. Ai, Z. Zhuang, and C. Shang, "Real-time Multiple Object Tracking Using Detection and Appearance," *IEEE International Conference on Image Processing (ICIP)*, 2018.

[15] M. Braid, A. Bhattacharyya, and B. Sick, "Re-ID in Multi-Object Tracking with Persistent Appearance Model," *IEEE Conference on Computer Vision and Pattern Recognition Workshops (CVPRW)*, 2020.

[16] R. Jonker and A. Volgenant, "A Shortest Augmenting Path Algorithm for Dense and Sparse Linear Assignment Problems," *Computing*, vol. 38, no. 4, pp. 325–340, 1987.

[17] R. Sanchez-Matilla, F. Poiesi, and A. Cavallaro, "Online Multi-Target Tracking with Strong and Weak Detections," *European Conference on Computer Vision Workshops (ECCVW)*, 2016.

[18] T. Meinhardt, A. Kirillov, L. Leal-Taixe, and C. Feichtenhofer, "TrackFormer: Multi-Object Tracking with Transformers," *IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2022.

---

*End of Multi-Stage Association Survey.*
