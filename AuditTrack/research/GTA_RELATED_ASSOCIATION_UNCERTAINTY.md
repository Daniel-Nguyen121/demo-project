# GTA_RELATED_ASSOCIATION_UNCERTAINTY: Domain F -- Association Methods and Uncertainty in MOT

**Document type:** Related work survey (Domain F)
**Scope:** Cost-based data association, uncertainty estimation, association ambiguity, and probabilistic methods in multi-object tracking
**Last updated:** 2026-04-22

---

## 1. Overview

AuditTrack builds on the SORT-family association paradigm: compute a multi-component cost matrix, solve with the Hungarian algorithm, and apply threshold gating. Its core contribution is making the cost structure explicit and auditable per decision. This survey covers the association methods AuditTrack builds upon, their cost structures, and their (lack of) interpretability, to position the cost decomposition and audit logging as a novel systems contribution.

---

## 2. Paper Summaries

---

### Paper F1: SORT -- Simple Online and Realtime Tracking

**Citation:** A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *ICIP*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Association method** | IoU-based: cost = 1 - IoU(predicted_bbox, detected_bbox) |
| **Uncertainty handling** | Kalman filter provides predicted bbox with covariance, but covariance is not used in the cost function |
| **Cost structure** | Single component: IoU only |
| **Interpretability** | High for single decisions (IoU is intuitive), but no logging or decomposition infrastructure |

**Strengths:**
- Extremely simple and fast; established the SORT paradigm.
- Kalman filter + Hungarian + IoU is the minimal viable tracker.
- Easy to understand why any single match was made (IoU is transparent).

**Weaknesses:**
- Single-cue (IoU) fails under occlusion and fast motion.
- No appearance information; cannot recover from drift.
- KF covariance is computed but not propagated into the cost -- uncertainty is wasted.

**Relevance to GTA_Track:** SORT is AuditTrack's direct ancestor. AuditTrack uses the same KF + Hungarian backbone but adds cost decomposition logging. SORT's IoU cost is already interpretable; AuditTrack's contribution begins when multiple cost terms are combined and the per-decision breakdown becomes non-obvious.

---

### Paper F2: DeepSORT -- Simple Online and Realtime Tracking with a Deep Association Metric

**Citation:** N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *ICIP*, 2017.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Two-cue: Mahalanobis distance (motion) gated with cosine distance (appearance) |
| **Uncertainty handling** | Mahalanobis distance uses KF covariance to weight the motion cost; gating threshold based on chi-squared distribution |
| **Cost structure** | Multi-component: `cost = lambda * d_motion + (1-lambda) * d_appearance`, gated by both thresholds |
| **Interpretability** | Lambda controls the balance, but the combined cost and gating logic are not logged or decomposed per decision |

**Strengths:**
- Introduced deep appearance features (ReID) into the SORT framework.
- Mahalanobis gating properly uses KF uncertainty for motion matching.
- Dramatically reduced ID switches compared to SORT.

**Weaknesses:**
- The gating logic (cascaded matching with age priority) is opaque: which detections are candidates for which tracks at which stage is not recorded.
- Lambda is fixed and never reported per-decision.
- When a match fails, there is no record of whether motion or appearance was the dominant cause.

**Relevance to GTA_Track:** DeepSORT introduced the multi-component cost that AuditTrack makes auditable. DeepSORT computes `lambda * motion + (1-lambda) * appearance` but does not log the individual terms per decision. AuditTrack's CostDecomposition record is the missing infrastructure: it records iou_cost, appearance_cost, confidence_cost, the weights, and the dominant factor for every candidate pair.

---

### Paper F3: ByteTrack -- Multi-Object Tracking by Associating Every Detection Box

**Citation:** Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *ECCV*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Two-stage IoU: Stage 1 matches high-confidence detections; Stage 2 matches remaining low-confidence detections with unmatched tracks |
| **Uncertainty handling** | Implicit: detection confidence determines which stage processes a detection. Low-confidence detections get IoU-only matching (no appearance) |
| **Cost structure** | Single component per stage: IoU only. Confidence is used for stage routing, not as a cost term |
| **Interpretability** | Stage assignment is interpretable ("this detection was low-confidence"), but no per-decision cost logging |

**Strengths:**
- Key insight: low-confidence detections are often correct and should not be discarded.
- Two-stage design recovers occluded/small objects that other trackers miss.
- Simple and effective; achieved state-of-the-art on MOT17/MOT20.

**Weaknesses:**
- IoU-only cost in both stages; no appearance term.
- Confidence is used as a binary routing signal, not as a continuous cost component.
- No record of which stage matched each detection or why.

**Relevance to GTA_Track:** AuditTrack uses ByteTrack's two-stage association as its base framework. AuditTrack adds three improvements: (1) the cost is a weighted sum of IoU, appearance, and confidence terms rather than IoU-only; (2) each decision records which stage it came from; (3) the full cost decomposition is logged. The `stage` field in AuditTrack's CostDecomposition record directly extends ByteTrack with auditability.

---

### Paper F4: OC-SORT -- Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking

**Citation:** J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *CVPR*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Association method** | IoU-based with observation-centric re-update (OCR) and observation-centric momentum (OCM) |
| **Uncertainty handling** | Addresses KF drift during occlusion by re-updating the KF state using the last observed position when a track is re-matched. Velocity consistency check gates associations |
| **Cost structure** | Primary: IoU. Additional: velocity direction consistency as a soft gate |
| **Interpretability** | OCR and OCM are mechanistic corrections, but their per-decision contribution is not logged |

**Strengths:**
- Directly addresses KF drift during long occlusion (a known failure mode).
- Velocity consistency prevents impossible matches (e.g., object moving left matched to detection on the right).
- Achieves strong results with minimal additional complexity.

**Weaknesses:**
- Velocity consistency is a binary gate, not a continuous cost term.
- No explicit uncertainty quantification; OCR is a heuristic correction.
- No logging of when OCR was triggered or how velocity consistency affected a decision.

**Relevance to GTA_Track:** OC-SORT's velocity consistency addresses the same failure mode that AuditTrack classifies as "motion_surprise" (KF innovation norm exceeding expectations). OC-SORT prevents the failure; AuditTrack diagnoses and logs it. These are complementary: OC-SORT's corrections could be integrated into AuditTrack's pipeline, and the audit trail would record when OCR was triggered and its effect on the cost.

---

### Paper F5: BoT-SORT -- Robust Associations Multi-Pedestrian Tracking

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Multi-cue: IoU + appearance (ReID) + camera motion compensation (CMC) |
| **Uncertainty handling** | Camera motion estimated via sparse optical flow (ORB features + homography); compensated before KF prediction |
| **Cost structure** | Multi-component: `cost = alpha * IoU_cost + (1-alpha) * appearance_cost`, with CMC applied as a preprocessing step |
| **Interpretability** | Alpha balances IoU and appearance, but the relative contribution per decision is not logged. CMC is applied globally per frame, not per track |

**Strengths:**
- Camera motion compensation removes a major source of KF prediction error.
- Combined IoU + appearance cost improves over single-cue methods.
- Achieves top performance on MOT17/MOT20.

**Weaknesses:**
- Alpha is fixed globally; no per-scene or per-track adaptation.
- CMC is a global transform; its per-track effect is not quantified.
- No per-decision cost decomposition: when a match fails, the operator cannot determine if it was IoU, appearance, or CMC failure.

**Relevance to GTA_Track:** BoT-SORT's multi-cue cost is structurally identical to AuditTrack's `w_iou * C_iou + w_app * C_app + w_conf * C_conf`. The difference is entirely in logging and auditability. BoT-SORT computes the decomposed cost internally but discards the per-term values after the Hungarian solver runs. AuditTrack retains them in the audit trail.

---

### Paper F6: Hybrid-SORT -- Weak Cues Matter for Online Multi-Object Tracking

**Citation:** M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI*, 2024.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Multi-cue with adaptive weighting: IoU, appearance, and "weak cues" (height, confidence) combined with learned or rule-based weights |
| **Uncertainty handling** | Confidence-based weighting: low-confidence detections receive lower weight in the cost computation |
| **Cost structure** | Multi-component with adaptive combination. Includes height-modulated IoU and confidence-weighted appearance |
| **Interpretability** | The adaptive weighting is more complex than fixed weights, making per-decision interpretation harder without logging |

**Strengths:**
- Demonstrates that "weak cues" (height, confidence) improve association when properly weighted.
- Achieves state-of-the-art on DanceTrack (where appearance ambiguity is high).
- Shows that multi-cue combination is not just IoU + appearance.

**Weaknesses:**
- Adaptive weighting makes the effective cost function input-dependent, complicating interpretation.
- No per-decision logging of which cues dominated.
- The "weak cues" concept is not formalized into a decomposable framework.

**Relevance to GTA_Track:** Hybrid-SORT validates AuditTrack's inclusion of confidence as a cost term (C_conf). Hybrid-SORT shows that detector confidence matters for association quality. AuditTrack uses fixed weights for interpretability (the weight is always 0.15, not input-dependent), trading some accuracy for full auditability of each decision.

---

### Paper F7: Joint Probabilistic Data Association (JPDA)

**Citation:** Y. Bar-Shalom and T. E. Fortmann, *Tracking and Data Association*, Academic Press, 1988. See also: T. E. Fortmann, Y. Bar-Shalom, and M. Scheffe, "Sonar Tracking of Multiple Targets Using Joint Probabilistic Data Association," *IEEE J. Oceanic Eng.*, 1983.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Probabilistic: computes association probabilities for all track-measurement pairs based on Gaussian likelihoods |
| **Uncertainty handling** | Explicit: association probabilities are derived from measurement likelihoods under the KF-predicted state. Innovation covariance directly modulates association confidence |
| **Cost structure** | Probabilistic: each track-detection pair has an association probability beta_{i,j}. Track state is updated as a weighted sum over all feasible measurements |
| **Interpretability** | High in principle: beta_{i,j} directly quantifies association confidence. In practice, the combinatorial explosion of hypotheses limits scalability |

**Strengths:**
- Theoretically principled: properly handles association uncertainty through Bayesian inference.
- Soft association (weighted update) avoids hard commitment to a single match.
- Association probabilities are inherently interpretable.

**Weaknesses:**
- Computational cost is exponential in the number of targets (combinatorial hypothesis space).
- Approximations (e.g., JPDA*) sacrifice the principled uncertainty handling.
- Not scalable to dense MOT scenes (50+ objects).

**Relevance to GTA_Track:** JPDA is the gold standard for principled association uncertainty. AuditTrack uses hard assignment (Hungarian) rather than soft probabilistic assignment, trading theoretical optimality for scalability and simplicity. However, AuditTrack's decision margin (cost difference between best and second-best match) provides a practical proxy for association confidence that is computable in O(1) per decision from the already-computed cost matrix.

---

### Paper F8: Multiple Hypothesis Tracking (MHT)

**Citation:** D. B. Reid, "An Algorithm for Tracking Multiple Targets," *IEEE Trans. Automatic Control*, 1979. Modern formulation: C. Kim, F. Li, A. Ciptadi, and J. M. Rehg, "Multiple Hypothesis Tracking Revisited," *ICCV*, 2015.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Graph-based / hypothesis tree: maintains multiple association hypotheses over a sliding window and selects the globally optimal track tree |
| **Uncertainty handling** | Explicit: each hypothesis has a probability based on accumulated likelihoods. Hypothesis pruning trades off optimality for tractability |
| **Cost structure** | Log-likelihood ratios accumulated over time; each hypothesis branch has a score |
| **Interpretability** | High: each hypothesis is an explicit "what if" scenario. The selected hypothesis can be compared against alternatives |

**Strengths:**
- Delayed decision-making avoids premature commitment (unlike frame-by-frame greedy methods).
- Multiple hypotheses capture association ambiguity explicitly.
- Can be made globally optimal within the hypothesis window.

**Weaknesses:**
- Exponential hypothesis growth requires aggressive pruning.
- Complex implementation; slower than SORT-family methods.
- Modern deep-learning trackers have largely matched MHT accuracy with simpler architectures.

**Relevance to GTA_Track:** MHT's "hypothesis tree" is the conceptual predecessor of AuditTrack's decision margin: where MHT maintains multiple hypotheses and selects the best, AuditTrack logs the best and second-best options per frame. The margin quantifies how confident the system is in its choice without the computational overhead of maintaining full hypothesis trees. AuditTrack can be viewed as a "one-hypothesis MHT with recorded alternatives."

---

### Paper F9: FairMOT -- On the Fairness of Detection and Re-Identification in Multi-Object Tracking

**Citation:** Y. Zhang, C. Wang, X. Wang, W. Zeng, and W. Liu, "FairMOT: On the Fairness of Detection and Re-Identification in Multiple Object Tracking," *IJCV*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Joint detection + ReID: CenterNet backbone produces both detection heatmap and ReID embeddings. Association uses cosine distance on embeddings, refined with IoU |
| **Uncertainty handling** | None explicit; detection heatmap peak value used as confidence |
| **Cost structure** | Multi-component: ReID cosine distance primary, IoU secondary |
| **Interpretability** | ReID-first association means most decisions are driven by appearance, but no per-decision logging of which cue dominated |

**Strengths:**
- Joint detection + ReID avoids the anchor-feature misalignment problem.
- Single-backbone efficiency (one forward pass for detection + appearance).
- Demonstrates that ReID quality is critical for association accuracy.

**Weaknesses:**
- Joint training creates entanglement between detection and ReID objectives.
- No mechanism to audit whether a match was driven by appearance or spatial proximity.
- Appearance-first association can fail when ReID features are unreliable (domain shift, blur).

**Relevance to GTA_Track:** FairMOT represents the joint-learning approach to detection + association. AuditTrack takes the opposite (modular) approach: separate detector and appearance head, with explicit cost terms. Modularity enables AuditTrack's per-component attribution -- when appearance matching fails, the audit trail isolates the appearance_cost term, which is not possible in FairMOT's entangled architecture.

---

### Paper F10: StrongSORT -- Make DeepSORT Great Again

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Trans. Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Enhanced DeepSORT: stronger ReID model (BoT), NSA Kalman filter, ECC camera alignment, EMA feature update |
| **Uncertainty handling** | NSA (Noise Scale Adaptive) Kalman filter: scales process noise based on detection confidence. Higher confidence -> lower noise -> tighter prediction |
| **Cost structure** | Multi-component: weighted combination of Mahalanobis (motion) and cosine (appearance) distances |
| **Interpretability** | NSA KF makes the confidence-uncertainty link explicit, but per-decision cost breakdown is not logged |

**Strengths:**
- NSA Kalman filter explicitly connects detection confidence to state estimation uncertainty.
- Achieves top results by upgrading each DeepSORT component systematically.
- Demonstrates that the SORT framework still has headroom with better components.

**Weaknesses:**
- Multiple enhancements make it harder to attribute performance gains to specific components.
- No per-decision audit trail despite having a multi-component cost.
- Post-processing (interpolation, GSI) further obscures the online tracker's decisions.

**Relevance to GTA_Track:** StrongSORT's NSA Kalman filter is the most principled approach to connecting detection confidence with tracking uncertainty in the SORT family. AuditTrack's C_conf term captures a similar intuition (low-confidence detections incur higher cost) but at the association level rather than the state estimation level. The two approaches are complementary and could be combined.

---

### Paper F11: Probabilistic 3D Multi-Object Tracking for Autonomous Driving

**Citation:** H. Weng, J. Wang, and K. Kitani, "AB3DMOT: A Baseline for 3D Multi-Object Tracking and New Evaluation Metrics," *ECCV Workshops*, 2020. Extended: H. Weng and K. Kitani, "Uncertainty-Aware 3D Multi-Object Tracking," *ICRA*, 2022 (unpublished / workshop).

| Dimension | Detail |
|-----------|--------|
| **Association method** | 3D IoU or GIoU on projected bounding boxes; Mahalanobis distance with KF covariance |
| **Uncertainty handling** | Explicit: Mahalanobis distance uses the full KF covariance to weight spatial displacement. Higher uncertainty -> larger gate -> more permissive matching |
| **Cost structure** | Single-component (3D IoU) or Mahalanobis with covariance weighting |
| **Interpretability** | Mahalanobis distance is interpretable (normalized displacement), but not decomposed or logged |

**Strengths:**
- Proper use of KF covariance for gating (unlike 2D SORT which ignores it).
- Clean baseline demonstrating that simple methods with proper uncertainty handling perform well in 3D MOT.
- Evaluation metrics (AMOTA, AMOTP) designed for 3D.

**Weaknesses:**
- 3D MOT operates in a different regime (LiDAR, ego-motion) than 2D camera-based MOT.
- Covariance-based gating helps but is still a scalar threshold on a scalar metric.
- No per-decision decomposition of the Mahalanobis distance into spatial vs. velocity components.

**Relevance to GTA_Track:** AB3DMOT demonstrates that KF covariance should be used, not ignored. AuditTrack logs the KF innovation and covariance per track per frame, enabling the "motion_surprise" failure category (innovation > 3x covariance). This is the same signal that AB3DMOT's Mahalanobis gating uses, but AuditTrack records it as an auditable diagnostic rather than consuming it silently in the cost function.

---

### Paper F12: Transformer-Based Multi-Object Tracking with Uncertainty Estimation

**Citation:** T. Meinhardt, A. Kirillov, L. Leal-Taixe, and C. Feichtenhofer, "TrackFormer: Multi-Object Tracking with Transformers," *CVPR*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Association method** | Learned (attention-based): transformer decoder queries represent tracks; attention between queries and image features performs implicit association |
| **Uncertainty handling** | Implicit: attention weights encode association confidence, but no explicit uncertainty estimate |
| **Cost structure** | No explicit cost matrix; association is performed implicitly via query-feature attention |
| **Interpretability** | Attention weights can be visualized but are high-dimensional and distributed across layers; no clean per-decision cost decomposition |

**Strengths:**
- End-to-end learning eliminates hand-crafted cost functions.
- Attention mechanism can capture complex relationships between tracks and detections.
- Joint detection and tracking in a single model.

**Weaknesses:**
- No explicit cost matrix means no decomposable cost terms.
- Attention-based association is a black box from an auditability perspective.
- Cannot answer "why was track i matched to detection j?" with a simple cost breakdown.

**Relevance to GTA_Track:** TrackFormer represents the opposite end of the interpretability spectrum from AuditTrack. TrackFormer achieves association through learned attention (opaque); AuditTrack achieves it through a linear cost function (transparent). AuditTrack deliberately uses the simpler approach to enable the per-decision cost decomposition that is impossible with transformer-based implicit association.

---

## 3. Comparative Summary

| Paper | Cost Components | Uncertainty | Logging | Per-Decision Decomposition |
|-------|----------------|-------------|---------|---------------------------|
| SORT (F1) | IoU | KF covariance (unused) | None | N/A (single term) |
| DeepSORT (F2) | Motion + Appearance | Mahalanobis (motion only) | None | Not logged |
| ByteTrack (F3) | IoU (both stages) | Confidence for routing | None | Not logged |
| OC-SORT (F4) | IoU + velocity gate | OCR heuristic | None | Not logged |
| BoT-SORT (F5) | IoU + Appearance + CMC | CMC preprocessing | None | Not logged |
| Hybrid-SORT (F6) | IoU + App + weak cues | Confidence weighting | None | Not logged |
| JPDA (F7) | Gaussian likelihood | Full probabilistic | Association probs | Inherent (but unscalable) |
| MHT (F8) | Log-likelihood | Hypothesis probabilities | Hypothesis tree | Inherent (but unscalable) |
| FairMOT (F9) | ReID + IoU | None | None | Not logged |
| StrongSORT (F10) | Motion + Appearance | NSA KF | None | Not logged |
| AB3DMOT (F11) | 3D IoU / Mahalanobis | KF covariance | None | Not logged |
| TrackFormer (F12) | Learned (attention) | Implicit | None | Not possible |

---

## 4. Gap Analysis

### What exists

1. **Multi-component cost functions are standard.** Every modern SORT-family tracker (DeepSORT, BoT-SORT, StrongSORT, Hybrid-SORT) computes association cost as a weighted combination of motion (IoU, Mahalanobis), appearance (cosine, ReID), and sometimes auxiliary cues (confidence, height, velocity). The multi-component structure is universal.

2. **Uncertainty is partially addressed.** DeepSORT uses Mahalanobis distance; StrongSORT's NSA KF scales noise by confidence; OC-SORT's OCR corrects for KF drift; JPDA/MHT are fully probabilistic. Uncertainty-aware association exists but is either principled-and-unscalable (JPDA/MHT) or heuristic-and-opaque (SORT family).

3. **Transformer trackers eliminate explicit costs.** TrackFormer and similar approaches perform association through learned attention, producing no explicit cost matrix. This makes per-decision auditing impossible by design.

### What is missing

**All SORT-family trackers compute multi-component costs but NONE log or decompose the cost per decision.**

Specifically:
- DeepSORT computes `lambda * motion + (1-lambda) * appearance` but discards the individual terms after the Hungarian solver runs.
- BoT-SORT computes `alpha * IoU + (1-alpha) * appearance` with CMC correction but does not record whether a match was driven by IoU or appearance.
- ByteTrack routes detections to Stage 1 or Stage 2 based on confidence but does not log the routing decision.
- StrongSORT's NSA KF links confidence to uncertainty internally but does not expose this per-decision.
- Hybrid-SORT adaptively weights cues but does not record the effective weight per decision.
- JPDA/MHT provide principled uncertainty but are computationally infeasible for dense real-time MOT.

The cost decomposition exists implicitly in every tracker's inner loop. It is computed, used to solve the assignment, and then thrown away. No tracker retains the per-decision breakdown for inspection, diagnosis, or auditing.

### How AuditTrack fills the gap

AuditTrack makes the implicit cost structure explicit and auditable:

1. **Per-decision CostDecomposition record:** For every candidate (track_i, detection_j) pair, AuditTrack logs `iou_cost`, `appearance_cost`, `confidence_cost`, the weights `w_iou`, `w_app`, `w_conf`, the `final_cost`, and the `dominant_term`. This is the information that every SORT-family tracker computes but discards.

2. **Decision margin:** For every matched pair, AuditTrack records the cost difference between the best and second-best candidate. This provides a practical, O(1)-per-decision proxy for association confidence -- achieving the interpretability benefit of JPDA's association probabilities without the combinatorial cost.

3. **Stage attribution:** Each decision records whether it came from ByteTrack's Stage 1 (high-confidence) or Stage 2 (low-confidence), making the confidence-based routing auditable.

4. **Failure connection:** The per-decision cost decomposition feeds directly into the Failure Attribution Module. When an ID switch occurs, the audit trail shows which cost term was dominant and whether the margin was narrow, enabling root-cause classification (appearance_ambiguity, motion_surprise, threshold_mismatch, etc.).

This is not a new association algorithm. It is a systems contribution: the infrastructure to retain, log, and analyze the cost structure that every tracker already computes. The gap is not algorithmic but engineering -- and AuditTrack fills it.

---

*End of Domain F survey.*
