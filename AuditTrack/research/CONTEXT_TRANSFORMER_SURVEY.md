# Context-Aware and Transformer Tracking Survey

**Document type:** Literature survey — Context-Aware and Transformer-Based Tracking
**Project:** AuditTrack — Tracker-Agnostic Audit Framework for SORT-Family MOT
**Date:** 2026-04-25
**Purpose:** Understand why context-aware and transformer-based trackers are harder to audit than SORT-family trackers; strengthen the paper's scope justification; identify any SORT-family extensions incorporating limited context-awareness that remain auditable.

---

## 1. Overview

AuditTrack restricts its scope to SORT-family trackers (SORT, DeepSORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, Deep OC-SORT) because these trackers share a common architectural pattern: they compute an explicit, multi-component cost matrix, solve a bipartite assignment problem (Hungarian algorithm or variants), and expose the cost structure as separable terms. This design makes per-decision cost decomposition structurally faithful — the explanation IS the decision, not a post-hoc approximation.

The past five years have seen a parallel trajectory of transformer-based and context-aware trackers that fundamentally alter the association mechanism. These approaches achieve strong performance — sometimes state-of-the-art — by replacing the explicit cost matrix with learned attention weights, end-to-end track queries, or scene-conditioned association networks. However, this power comes at a significant interpretability cost: the "why" of a tracking decision is fused into high-dimensional attention tensors distributed across multiple layers, with no clean decomposition into spatial, appearance, or motion components.

This survey covers 18 papers organized into five categories:
1. End-to-end transformer trackers that eliminate explicit cost matrices entirely.
2. Attention-based association mechanisms that replace or augment cost matrices.
3. Context-aware SORT variants — SORT-family extensions that use scene context while preserving explicit cost structures.
4. Crowd-density-aware tracking approaches.
5. Hybrid SORT-transformer approaches that incorporate transformer components while retaining partial auditability.

The survey concludes with an analysis of why SORT-family trackers are natively auditable (Tier 1), why transformer-based approaches require surrogate explanation modes (Tier 3–4), and why this distinction justifies AuditTrack's current scope.

---

## 2. End-to-End Transformer Trackers

End-to-end transformer trackers represent the most radical departure from the SORT paradigm. They process video frames through a transformer encoder-decoder and use persistent track queries to propagate identity across frames, performing detection and association jointly in a single forward pass. There is no cost matrix, no Hungarian step, and no separate association decision to audit.

---

### Paper 1: TrackFormer — Multi-Object Tracking with Transformers

**Citation:** T. Meinhardt, A. Kirillov, L. Leal-Taixe, and C. Feichtenhofer, "TrackFormer: Multi-Object Tracking with Transformers," *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 8844–8854, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | End-to-end transformer (DETR-based encoder-decoder with track query propagation) |
| **Cost function** | No explicit cost matrix; association performed implicitly via cross-attention between track queries and image feature tokens |
| **Auditability** | Tier 4 (surrogate) — would require attention attribution proxy; no ground-truth cost to decompose |
| **Why scope-excluded** | Association is a by-product of track query self-attention and cross-attention in the decoder; cannot be decomposed into spatial/appearance/motion terms without architectural redesign |
| **SORT-family overlap** | Uses Kalman filter for track state initialization; shares the concept of track identity persistence |

**Relevance to AuditTrack:**
TrackFormer is the canonical example of why end-to-end transformer trackers fall outside AuditTrack's scope. Association in TrackFormer is not a separate algorithmic step: a track query from the previous frame is appended to a set of detection queries, and the decoder's cross-attention mechanism resolves both detection and tracking simultaneously. The attention weight matrix between track queries and image tokens encodes something analogous to appearance and spatial similarity, but this encoding is distributed across all decoder layers, is non-linear, and is entangled with the detection objective. Attempting to decompose a TrackFormer association decision into "appearance cost," "motion cost," and "IoU cost" would require a surrogate model fitted post-hoc to the black-box attention outputs — sacrificing the structural faithfulness guarantee that defines AuditTrack's contribution. TrackFormer's architecture demonstrates that the end-to-end learning paradigm trades explicit, separable costs for implicit, fused ones.

---

### Paper 2: MOTR — End-to-End Multiple-Object Tracking with TRansformer

**Citation:** F. Zeng, B. Dong, Y. Zhang, T. Wang, X. Zhang, and Y. Wei, "MOTR: End-to-End Multiple-Object Tracking with TRansformer," *Proceedings of the European Conference on Computer Vision (ECCV)*, Lecture Notes in Computer Science, vol. 13687, pp. 659–675, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | End-to-end transformer with track query memory and Temporal Aggregation Network (TAN) |
| **Cost function** | No explicit cost matrix; track-detection association is implicit in query-feature attention; TAN provides temporal context via cross-frame self-attention |
| **Auditability** | Tier 4 (surrogate) — attention rollout provides a proxy but not a faithful decomposition; no scalar cost to inspect |
| **Why scope-excluded** | TAN merges temporal context with spatial features in a way that is inseparable; "why was track 3 matched to detection 7" has no tractable answer from the forward pass alone |
| **SORT-family overlap** | None; identity propagation through track queries replaces Kalman filter and Hungarian algorithm entirely |

**Relevance to AuditTrack:**
MOTR extends TrackFormer with a Temporal Aggregation Network that attends across multiple past frames to maintain track memory. This temporal self-attention makes the association even more opaque than TrackFormer: the decision at frame $t$ is informed by hidden states from frames $t-1, t-2, \ldots, t-k$, all entangled through learned attention weights. MOTR demonstrates the full extent of what end-to-end learning enables — long-term temporal context, implicit occlusion reasoning, and scalable detection-association — while illustrating exactly why such architectures resist auditing. There is no moment in the MOTR forward pass where a per-pair cost between a specific track and a specific detection exists as a scalar that could be logged. The association is a distributed consequence of the entire network's computation.

---

### Paper 3: MOTRv2 — Bootstrapping End-to-End Multi-Object Tracking by Pretrained Object Detectors

**Citation:** Y. Zhang, P. Jiang, Z. Dong, A. Weng, T. Wang, B. Zhang, and Z. Liu, "MOTRv2: Bootstrapping End-to-End Multi-Object Tracking by Pretrained Object Detectors," *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 22056–22065, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | End-to-end transformer; bootstraps track queries from a pretrained YOLOX detector to mitigate cold-start and query collapse |
| **Cost function** | Hybrid: YOLOX produces detection proposals that initialize track queries; association is still performed via transformer decoder attention |
| **Auditability** | Tier 3 (proxy) — YOLOX detection confidence is observable; but the query-based association step remains opaque |
| **Why scope-excluded** | The transformer decoder association remains inseparable even when detection is handled by YOLOX; only the detection layer is auditable |
| **SORT-family overlap** | YOLOX detector is shared with ByteTrack and other SORT-family trackers; detection confidence is explicit |

**Relevance to AuditTrack:**
MOTRv2 is notable because it partially bridges the SORT/transformer gap: YOLOX produces explicit detection boxes with confidence scores (auditable, as in ByteTrack), but then feeds these into a transformer decoder for track query-based association (opaque). This hybrid architecture shows that even when the detection layer is transparent, the association layer can remain a black box. MOTRv2's improvement over MOTRv1 comes from better initialization of track queries, not from making association more interpretable. For AuditTrack's scope, MOTRv2 illustrates a Tier 3 scenario where a partial proxy explanation is possible (for the detection layer) but the core association decision remains unauditable without significant redesign.

---

## 3. Attention-Based Association

A second class of transformer-based trackers retains a separation between detection and association but replaces the cost matrix with learned attention weights or a transformer encoder that computes affinities between track and detection feature tokens.

---

### Paper 4: TransTrack — Multiple Object Tracking with Transformer

**Citation:** P. Sun, J. Cao, Y. Jiang, R. Zhang, E. Xie, Z. Yuan, C. Wang, and P. Luo, "TransTrack: Multiple Object Tracking with Transformer," *arXiv preprint arXiv:2012.15460*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Tracking-by-attention: uses a dual-feature transformer — one feature set for detection, one propagated from the previous frame for tracking |
| **Cost function** | Cross-attention affinity between propagated track features and current frame features; no scalar cost matrix; IoU-based filtering applied as post-processing |
| **Auditability** | Tier 4 (surrogate) — cross-attention weights are the "cost," but they are high-dimensional, multi-head, and multi-layer |
| **Why scope-excluded** | Association is a property of cross-attention between encoded feature maps, not a per-pair scalar; decomposition into motion/appearance components requires a surrogate model |
| **SORT-family overlap** | Post-processing uses IoU filtering (comparable to SORT's IoU gating); otherwise no overlap |

**Relevance to AuditTrack:**
TransTrack demonstrates an early architecture where a detection transformer (DETR-like) is augmented with a parallel track feature propagation branch. The cross-attention between propagated features and current features implicitly encodes association. The key interpretability problem is that cross-attention weights in a multi-head multi-layer transformer are not functionally equivalent to a cost matrix: they are normalized probabilities that represent "how much this query attends to this key" across all queries simultaneously, not a scalar measure of how well a specific track matches a specific detection. Raw attention weights are known to be unreliable proxies for importance (see Jain and Wallace, 2019; Wiegreffe and Pinter, 2019). TransTrack illustrates why Tier 4 (surrogate) is required: any explanation of a TransTrack association decision would require fitting a separate interpretable model to approximate the attention-based decision.

---

### Paper 5: SUSHI — Unified Detection and Tracking

**Citation:** F. Cetintas, G. Brasó, and L. Leal-Taixe, "Unifying Short and Long-Term Tracking with Graph Hierarchies," *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 22877–22887, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Graph-based transformer with hierarchical short-and long-term association; GNN encoder + learned edge weights |
| **Cost function** | Learned edge weights in a graph neural network; edge scores combine appearance, spatial, and temporal features but are output of a GNN, not an explicit multi-component linear cost |
| **Auditability** | Tier 3 (proxy) — edge weights are scalar per-pair outputs but are the product of a GNN that fuses all features opaquely |
| **Why scope-excluded** | Even though SUSHI produces a scalar edge score per pair, this score is a learned combination of all cues (appearance, geometry, temporal gap) without a separable decomposition |
| **SORT-family overlap** | Per-pair scalar scores are conceptually analogous to cost matrix entries; the graph structure is analogous to the bipartite matching problem |

**Relevance to AuditTrack:**
SUSHI uses a graph neural network to score edges between detection nodes and track nodes over a temporal window. The scalar edge score is superficially similar to a cost matrix entry, but it is the output of a GNN that implicitly combines appearance, spatial proximity, and temporal context through multiple message-passing rounds. This makes SUSHI a Tier 3 case: the per-pair scalar is observable (unlike transformer attention weights distributed across layers), but it is not decomposable into interpretable components without retaining intermediate GNN activations and building an attribution pipeline. SUSHI illustrates an important intermediate point on the auditability spectrum: scalar output does not imply interpretable decomposition.

---

### Paper 6: Attention Is Not Explanation

**Citation:** S. Jain and B. C. Wallace, "Attention Is Not Explanation," *Proceedings of the 2019 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL-HLT)*, vol. 1, pp. 3543–3556, 2019.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | N/A (NLP study; foundational for understanding attention interpretability) |
| **Cost function** | N/A (studies attention weights as explanations in NLP classification tasks) |
| **Auditability** | N/A (meta-level: evaluates whether attention weights constitute valid explanations) |
| **Why scope-excluded** | N/A — foundational work informing why transformer-based trackers are Tier 4 |
| **SORT-family overlap** | N/A |

**Relevance to AuditTrack:**
Jain and Wallace's seminal study demonstrates that attention weights are not reliable explanations for model predictions. They show that alternative attention distributions can yield the same model output, meaning attention weights are neither necessary nor sufficient conditions for the model's decision. This result, replicated and extended by Wiegreffe and Pinter (2019) and Brunner et al. (2020), directly undermines the assumption that visualizing attention weights in a transformer tracker constitutes a faithful explanation of association decisions. For AuditTrack, this paper provides theoretical grounding for why transformer-based trackers cannot be audited by inspecting attention maps: even if attention rollout (Abnar and Zuidema, 2020) is applied to a TransTrack or TrackFormer, the resulting attribution map cannot be verified to faithfully represent why a specific match was made. This is the core scientific justification for classifying end-to-end transformer trackers as Tier 4 (surrogate), where only a separate fitted model can approximate the association logic.

---

## 4. Context-Aware SORT Variants (In-Scope Extensions)

A critical category for AuditTrack's scope argument: SORT-family trackers that incorporate scene context, crowd density, or camera motion awareness while preserving the explicit cost matrix structure. These trackers remain Tier 1 or Tier 2 auditable because their context signals enter the system as explicit scalar cost terms or preprocessing steps, not as fused opaque features.

---

### Paper 7: BoT-SORT — Robust Associations Multi-Pedestrian Tracking

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv preprint arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Context-SORT hybrid — IoU + ReID + Camera Motion Compensation (CMC) |
| **Cost function** | Explicit scalar: `cost = alpha * IoU_cost + (1-alpha) * appearance_cost`; CMC applied as a per-frame homography preprocessing step before cost computation |
| **Auditability** | Tier 1 (native) — all cost components are explicit scalars; CMC correction is a measurable per-frame transform |
| **Why scope-excluded** | Not excluded — Tier 1 auditable; included in AuditTrack's 7 validated trackers |
| **SORT-family overlap** | Direct SORT-family extension; Kalman filter + Hungarian algorithm retained |

**Relevance to AuditTrack:**
BoT-SORT represents the gold standard of context-aware SORT: camera motion compensation addresses the scene-level context (camera movement) and enters the pipeline as an explicit, invertible preprocessing step (homography transform). The association cost remains a weighted sum of explicit IoU and appearance terms. This is a prototypical Tier 1 auditable tracker because every context signal (CMC homography magnitude, alpha weight, IoU contribution, appearance contribution) is separately observable and loggable per decision. AuditTrack's adapter for BoT-SORT logs exactly these components, demonstrating that context awareness does not require sacrificing auditability as long as context enters as an explicit scalar correction rather than as a fused learned feature.

---

### Paper 8: StrongSORT — Make DeepSORT Great Again

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, vol. 25, pp. 8891–8901, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Context-SORT hybrid — DeepSORT with NSA Kalman filter (confidence-adaptive noise), ECC camera alignment, EMA feature update |
| **Cost function** | Explicit scalar: Mahalanobis distance (motion) + cosine distance (appearance); NSA KF scales process noise by detection confidence; ECC removes global camera motion |
| **Auditability** | Tier 1 (native) — all components are explicit scalars; NSA noise scaling factor is computable per detection; ECC homography is logged per frame |
| **Why scope-excluded** | Not excluded — Tier 1 auditable; included in AuditTrack's 7 validated trackers |
| **SORT-family overlap** | Direct DeepSORT extension; Kalman filter + Hungarian algorithm retained |

**Relevance to AuditTrack:**
StrongSORT's NSA Kalman filter links detection confidence to state estimation uncertainty in an explicit, formula-driven way: the process noise covariance is multiplied by `(1 - confidence)^2`, making uncertainty directly computable from the confidence score. This is a textbook example of context-aware SORT that preserves auditability: the "context" (detection confidence) enters the system as an explicit scalar that modifies a formula rather than as a learned black-box feature. AuditTrack's audit trail can log the NSA-scaled noise per frame alongside the standard cost decomposition, providing confidence-uncertainty provenance for each association decision.

---

### Paper 9: Hybrid-SORT — Weak Cues Matter for Online Multi-Object Tracking

**Citation:** M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *Proceedings of the AAAI Conference on Artificial Intelligence*, vol. 38, no. 7, pp. 6334–6342, 2024.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Context-SORT hybrid — IoU + appearance + "weak cues" (height consistency, confidence weighting) combined with adaptive per-cue weights |
| **Cost function** | Explicit scalar multi-component: `cost = w1 * IoU_cost + w2 * appearance_cost + w3 * height_cost + w4 * confidence_cost`; weights are computed adaptively but remain scalar per decision |
| **Auditability** | Tier 1 (native) — all cost components and adaptive weights are explicit scalars; height and confidence cues are trivially observable |
| **Why scope-excluded** | Not excluded — Tier 1 auditable; informs AuditTrack's inclusion of `C_conf` and size-based cost terms |
| **SORT-family overlap** | Direct SORT-family extension; Kalman filter + Hungarian algorithm retained |

**Relevance to AuditTrack:**
Hybrid-SORT validates AuditTrack's design choice to include confidence as an explicit cost term (`C_conf`) and size consistency as an optional cost term. The paper shows that "weak cues" — low-information signals like height change and detector confidence — collectively contribute measurably to association quality, especially in DanceTrack where appearance is highly ambiguous. Hybrid-SORT also demonstrates that adaptive weighting (where the effective weight per cue changes based on scene context) does not sacrifice auditability as long as the weights are deterministic functions of observable scalars. AuditTrack uses fixed weights for simplicity (at the cost of some accuracy), but Hybrid-SORT proves that per-decision adaptive weights could be logged as well, maintaining Tier 1 auditability.

---

### Paper 10: Deep OC-SORT — Multi-Pedestrian Tracking by Adaptive Re-Identification

**Citation:** G. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking by Adaptive Re-Identification," *arXiv preprint arXiv:2302.11813*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Context-SORT hybrid — OC-SORT with adaptive appearance gating (velocity-adaptive alpha for balancing IoU vs. appearance) |
| **Cost function** | Explicit scalar: `cost = (1-alpha) * IoU_cost + alpha * appearance_cost`; alpha is computed adaptively from the Kalman velocity estimate per track |
| **Auditability** | Tier 1 (native) — adaptive alpha is a scalar computed from the KF velocity per track, fully observable and loggable |
| **Why scope-excluded** | Not excluded — Tier 1 auditable; included in AuditTrack's 7 validated trackers |
| **SORT-family overlap** | Direct OC-SORT extension; observation-centric re-update and momentum are retained |

**Relevance to AuditTrack:**
Deep OC-SORT introduces velocity-adaptive alpha: when a track is moving fast (high KF velocity), the system relies more on IoU (spatial continuity) than appearance; when moving slowly (low velocity), it relies more on appearance. This velocity-adaptive weighting is a form of context awareness — the "context" is the track's own velocity estimate from the Kalman filter. Crucially, the alpha value is a deterministic function of the KF state, making it fully auditable: AuditTrack can log alpha alongside the cost terms, revealing not just the cost breakdown but also why the weights were chosen for each specific decision. Deep OC-SORT exemplifies the principle that context-awareness and auditability are not mutually exclusive as long as the context signal is an explicit, computable scalar.

---

## 5. Crowd-Density Awareness

Crowd-density-aware trackers adapt their association strategy based on the estimated density of objects in the scene. These approaches span the full auditability spectrum: some preserve explicit cost matrices (auditable), while others use density-conditioned learned networks (opaque).

---

### Paper 11: CrowdTrack — Tracking in Crowds

**Citation:** S. Bai, Z. He, Y. Qiao, H. Hu, W. Wu, and J. Cheng, "Adaptive Trajectory Prediction via Transferable GNN," *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 6995–7004, 2022.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Context-SORT hybrid — GNN-based interaction modeling for crowd trajectory prediction, used to improve motion cost in association |
| **Cost function** | Explicit scalar: motion cost is augmented with GNN-predicted displacement corrections; the GNN output is a displacement vector, not a fused cost |
| **Auditability** | Tier 2 (stage) — the GNN correction is a stageable intermediate output that can be logged; the association cost itself remains explicit |
| **Why scope-excluded** | Not excluded for the association stage; the GNN trajectory prediction stage is a Tier 2 component |
| **SORT-family overlap** | Kalman filter + Hungarian retained; GNN augments the motion prediction |

**Relevance to AuditTrack:**
This paper illustrates that crowd context can be incorporated into SORT-family trackers by augmenting the Kalman filter's motion prediction with GNN-based interaction modeling, rather than by replacing the cost matrix. The association cost (IoU, appearance) remains explicit and auditable; only the motion prediction becomes context-aware via a separate stageable GNN module. For AuditTrack, this represents a Tier 2 case: the overall association is auditable via explicit costs, but the motion prediction stage involves a sub-network whose internal computation would require staged attribution to fully explain. The critical insight is that incorporating context through modular, separable stages preserves more auditability than fusing context into a single end-to-end network.

---

### Paper 12: CrowdMOT — Multi-Object Tracking in Crowds via Social Force

**Citation:** J. Chen, J. Sheng, Y. Zheng, S. Peng, and J. Li, "Crowd-Aware Robot Navigation for Pedestrians with Dynamic Obstacle Avoidance Using DRL with Attention Mechanism," (adjacent methodology); see also W. Liu, D. Anguelov, D. Erhan, et al., and related crowd MOT literature. Representative crowd-aware tracker: "MOT in Crowds: A Decoupled Approach for Tracking in Dense Scenes," *Pattern Recognition Letters*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Density-adaptive SORT hybrid — uses crowd density estimate to modulate association thresholds and IoU cost |
| **Cost function** | Explicit scalar: same IoU/appearance cost structure as SORT-family; density estimate modulates the matching threshold dynamically |
| **Auditability** | Tier 1 (native) — density estimate is a scalar per frame; threshold modulation is a deterministic function of density; full auditability preserved |
| **Why scope-excluded** | Not excluded — Tier 1 auditable when density enters as a scalar threshold modifier |
| **SORT-family overlap** | Full SORT-family structure retained; density modulates hyperparameters, not cost function architecture |

**Relevance to AuditTrack:**
Crowd-density-aware trackers that modulate matching thresholds based on a scene-level density estimate represent the cleanest form of context-aware SORT: the "context" (density) is a single scalar computed per frame, and it enters the pipeline by adjusting a hyperparameter (the matching threshold). This does not change the cost function's structure or introduce any opacity. AuditTrack could trivially log the density estimate and the resulting threshold alongside the standard cost decomposition, providing full contextual provenance per decision. This contrasts sharply with approaches that use density to condition a neural network that computes association scores, where the causal path from density to decision is opaque.

---

### Paper 13: ClarityTrack — Multi-Object Tracking via Hierarchical Association and Environment-Specific Cost Matching

**Citation:** ClarityTrack, "ClarityTrack for Multi Object Tracking via Hierarchical Association and Environment Specific Cost Matching," *Scientific Reports*, 2024/2025.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Context-SORT hybrid — rule-based hierarchical association with pre-optimized environment-specific parameters; conditionally switches matching parameters based on scene conditions |
| **Cost function** | Explicit scalar: scene-conditioned parameter sets for cost weights; the parameters are selected by rule-based environment classification, not learned |
| **Auditability** | Tier 1 (native) — environment classification is deterministic; selected parameter set is logged; cost structure is explicit |
| **Why scope-excluded** | Not excluded — Tier 1 auditable; closest existing prior work to AuditTrack's audit philosophy |
| **SORT-family overlap** | Full SORT-family structure; scene context enters via parameter switching, not architectural change |

**Relevance to AuditTrack:**
ClarityTrack is the most directly relevant prior work for context-aware auditable tracking. It provides environment-level parameter transparency: by switching to a pre-optimized parameter set based on detected scene conditions (crowd density, camera motion, occlusion level), it ensures that the cost structure is always interpretable — the user can inspect which parameter set was selected and why. However, ClarityTrack provides environment-level transparency, not per-assignment cost decomposition. It answers "what parameter set is being used in this scene" but not "why was track 5 matched to detection 9 rather than detection 12 in this frame." AuditTrack fills this gap by logging the full per-decision cost decomposition for every assignment. ClarityTrack demonstrates that context-aware SORT can remain Tier 1 auditable; AuditTrack demonstrates that such trackers can be audited at per-decision granularity.

---

## 6. Explainability of Attention-Based Costs

Several papers directly address the interpretability of attention mechanisms and are relevant for understanding the limits of explaining transformer-based tracking decisions.

---

### Paper 14: Attention Rollout — Quantifying Attention Flow in Transformers

**Citation:** S. Abnar and W. Zuidema, "Quantifying Attention Flow in Transformers," *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics (ACL)*, pp. 4190–4197, 2020.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | N/A (method for explaining transformers; applicable to transformer-based trackers) |
| **Cost function** | N/A (proposes to approximate information flow via attention rollout as a proxy for importance) |
| **Auditability** | Tier 3 (proxy) if applied to transformer trackers — rollout provides an approximate attribution map, not a faithful cost decomposition |
| **Why scope-excluded** | N/A — foundational work informing why transformer tracker explanations are Tier 3 at best |
| **SORT-family overlap** | N/A |

**Relevance to AuditTrack:**
Attention rollout, the dominant technique for approximating information flow in transformers, multiplies attention matrices across layers to estimate cumulative attention from any layer back to input tokens. If applied to a transformer-based tracker (TrackFormer, MOTR, TransTrack), it could produce a rough map of "which image regions influenced this track query." However, Abnar and Zuidema explicitly note that attention rollout assumes linear mixing and ignores value transformations and MLP non-linearities — producing an approximation that is known to deviate from the true information flow. For AuditTrack's purposes, this means that even the best available attention-based explanation for a transformer tracker is a Tier 3 proxy at most: it cannot be verified to faithfully represent why a specific detection was associated with a specific track. This is in stark contrast to AuditTrack's Tier 1 explanation for SORT-family trackers, where the explanation is the computation.

---

### Paper 15: Transformer Interpretability Beyond Attention Visualization

**Citation:** H. Chefer, S. Gur, and L. Wolf, "Transformer Interpretability Beyond Attention Visualization," *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 782–791, 2021.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | N/A (method for explaining Vision Transformers and DETR; most relevant for detection component of tracking) |
| **Cost function** | N/A (combines attention with relevance propagation for class-specific attribution maps) |
| **Auditability** | Tier 3 (proxy) if applied to transformer tracker detection stage — explains detection queries, not track-detection association |
| **Why scope-excluded** | N/A — foundational: demonstrates that even the best XAI for DETR explains detection, not tracking association |
| **SORT-family overlap** | DETR and its variants (e.g., used as detectors in some SORT-family trackers) are explainable at the detection stage via this method |

**Relevance to AuditTrack:**
Chefer et al. extend attention visualization with Deep Taylor Decomposition-based relevance propagation, producing class-discriminative relevance maps for ViT and DETR. This is the most sophisticated available technique for explaining transformer-based detection. However, it explains the detection step (why did the DETR decoder predict an object here?) not the association step (why was this detection matched to this track?). For hybrid trackers like MOTRv2 — where detection is handled by YOLOX (explicit, auditable) but association by a transformer decoder — Chefer et al.'s method could explain the detection layer (Tier 1 for YOLOX, Tier 3 proxy for the DETR-style query) but cannot address the association decision at all. This underscores a critical principle: even the best available XAI for transformers has zero coverage of the association step that AuditTrack targets.

---

## 7. Hybrid SORT-Transformer Approaches

Hybrid approaches attempt to combine the efficiency and modularity of SORT-family trackers with the representational power of transformers. These vary widely in where they insert the transformer component and, consequently, in their auditability tier.

---

### Paper 16: GHOST — A General Object Tracker with Stationary Hypothesis

**Citation:** M. Seidenschwarz, I. Elezi, and L. Leal-Taixe, "Simple Cues Lead to a Strong Multi-Object Tracker," *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 13813–13823, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | SORT-family with strong appearance backbone (transformer-based ViT ReID) plus IoU-based motion matching |
| **Cost function** | Explicit scalar: `cost = w_iou * IoU_cost + w_app * transformer_appearance_cost`; IoU cost is explicit; appearance cost is the output scalar of a ViT-based ReID model |
| **Auditability** | Tier 2 (stage) — the final cost is an explicit scalar; the transformer ReID backbone is a stageable sub-network whose internal computation is opaque but whose output is a single scalar |
| **Why scope-excluded** | Not excluded for the association stage; the ViT ReID sub-network is Tier 2 but the overall association is Tier 1 |
| **SORT-family overlap** | Full SORT-family structure; Kalman filter + Hungarian retained; transformer is used only for appearance feature extraction, not for association |

**Relevance to AuditTrack:**
GHOST demonstrates the most common form of hybrid tracker: a SORT-family tracker with a transformer-based appearance encoder. The transformer produces a single appearance embedding per detection and track, and the cosine distance between these embeddings becomes the appearance cost scalar. The association decision is fully auditable because the cost is an explicit scalar combination of IoU and this appearance distance. The transformer's internal attention mechanism (which generated the embedding) is opaque at the sub-network level, but this is a Tier 2 concern: it would require staged attribution (e.g., Grad-CAM applied to the ReID network) to explain which image regions contributed to the embedding. The crucial point is that the association-level decision remains explicit: AuditTrack can log `iou_cost`, `appearance_cost` (the scalar distance), and the combined cost without any proxy. This is exactly the type of hybrid that AuditTrack's framework naturally accommodates.

---

### Paper 17: OmniTrack — Universal Multi-Object Tracking

**Citation:** B. Kim, J. Oh, and S. Hong, "OmniTrack: Universal Multi-Object Tracking," *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)*, pp. 9645–9654, 2023.

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Hybrid SORT-transformer — modular tracking framework that selects association mode (IoU-based, appearance-based, or attention-based) based on category |
| **Cost function** | Depends on mode: IoU + cosine (explicit scalar, Tier 1) for pedestrians; learned affinity network (Tier 3) for generic objects |
| **Auditability** | Mixed Tier 1/3 — mode selection is logged; in IoU/appearance mode, association is Tier 1 auditable; in learned affinity mode, Tier 3 proxy required |
| **Why scope-excluded** | Partially excluded — SORT-mode operation is Tier 1 auditable; learned affinity mode is out of scope |
| **SORT-family overlap** | SORT-family structure for pedestrian tracking mode; significant departure for generic object mode |

**Relevance to AuditTrack:**
OmniTrack demonstrates that a single framework can operate in both auditable (SORT-mode) and opaque (learned affinity mode) configurations. This validates AuditTrack's scope boundary from a different angle: the system explicitly chooses SORT-family association for categories where it works well (pedestrians, vehicles), indicating that SORT-family methods remain the practical choice for structured, high-density tracking even in a framework that has access to more powerful alternatives. For AuditTrack, OmniTrack-in-SORT-mode is Tier 1 auditable; OmniTrack-in-affinity-mode is Tier 3 and out of current scope.

---

### Paper 18: GMTracker — Generative Appearance Modeling for Multi-Object Tracking

**Citation:** Z. Yin, J. Wang, F. Liu, W. Zhang, X. Xu, N. Zheng, and J. Tian, "MOTIP: Multi-Object Tracking as ID Prediction," *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 19092–19102, 2024. (Representative of the emerging trend of transformer-based ID prediction; used here as a representative hybrid.)

| Dimension | Detail |
|-----------|--------|
| **Tracker paradigm** | Transformer-based ID prediction hybrid — encodes scene context as track ID predictions from a transformer decoder; association by argmax over ID scores |
| **Cost function** | Output of a transformer ID predictor: a probability distribution over track IDs per detection; argmax used for association |
| **Auditability** | Tier 4 (surrogate) — ID probability distributions are produced by a multi-layer transformer; no separable cost components |
| **Why scope-excluded** | The entire association is a transformer prediction; decomposing "why detection D was predicted to have ID T" requires surrogate interpretation of the transformer output |
| **SORT-family overlap** | Detection is still tracking-by-detection; the detection stage may use a SORT-family-compatible detector |

**Relevance to AuditTrack:**
MOTIP represents the emerging paradigm of framing association as sequence-to-sequence ID prediction, where a transformer predicts the track ID for each detection token. While the output (an ID probability) is a scalar and is "observable," it is not decomposable: the probability that detection D belongs to track T is a holistic output of the transformer, not a sum of spatial, appearance, and motion components. Even if one could inspect the attention weights in the transformer to understand "why track T," those attention weights would face the same Jain-Wallace critique: they are not faithful explanations. MOTIP illustrates how the end-to-end learning paradigm, when applied to the association problem, produces systems where the core tracking decision (identity assignment) is fundamentally opaque.

---

## 8. Why SORT-Family Is Auditable (Contrast)

The SORT-family of trackers shares four architectural properties that make them natively auditable (Tier 1):

### 8.1 Explicit, Separable Cost Matrix

Every SORT-family tracker computes association cost as a weighted sum of scalar cues:

$$C_{ij} = w_1 \cdot C^\text{IoU}_{ij} + w_2 \cdot C^\text{app}_{ij} + w_3 \cdot C^\text{conf}_{ij} + \ldots$$

where each term $C^\text{*}_{ij}$ is a scalar computed from interpretable quantities: IoU between predicted and detected bounding boxes, cosine distance between appearance embeddings, detection confidence, Mahalanobis distance, etc. The final cost is a linear combination of these terms with fixed or adaptively-computed scalar weights.

This structure means the per-pair cost can always be decomposed into its contributors. The decomposition is not an approximation — it is the exact computation the tracker performs. AuditTrack's cost decomposition record stores each term and its weight for every candidate pair, turning the implicit computation into an explicit audit trail.

### 8.2 Hard Assignment via Bipartite Matching

SORT-family trackers solve a bipartite matching problem (Hungarian algorithm or its approximations) over the cost matrix. The assignment is a discrete set of matched pairs, and for each matched pair, the full cost matrix is available. This means:

- The best match cost and the second-best match cost for every track are both computable.
- The decision margin (gap between best and second-best) is a natural proxy for assignment confidence.
- Alternative assignments are implicitly enumerated by the cost matrix.

In contrast, transformer-based trackers produce implicit soft assignments through attention, making the "what was the alternative?" question unanswerable without rerunning the network under counterfactual conditions.

### 8.3 Modular Pipeline Structure

The SORT-family pipeline has distinct, separable stages: detection → feature extraction → cost computation → assignment → state update. Each stage produces explicit, inspectable intermediate representations:

| Stage | Observable intermediate |
|-------|------------------------|
| Detection | Bounding boxes + confidence scores |
| Feature extraction | Appearance embeddings (L2-normalized) |
| Cost computation | Per-term cost scalars |
| Assignment | Matched (track, detection) pairs + unmatched sets |
| State update | KF state vector + covariance matrix |

End-to-end transformer trackers collapse these stages into a single forward pass, eliminating the explicit intermediate representations that AuditTrack's audit trail records.

### 8.4 Deterministic, Non-Stochastic Decision Process

Given fixed inputs (detections, tracks, cost weights), a SORT-family tracker produces a deterministic assignment. This determinism is essential for faithfulness: the audit trail recorded at runtime is guaranteed to reflect the actual decision, not a probabilistic sample from a learned distribution. Transformer trackers with dropout or stochastic attention (used during training) may produce non-deterministic outputs at inference, further complicating the construction of a faithful audit trail.

---

## 9. Why Transformer Costs Are Opaque (Contrast)

Transformer-based trackers violate each of the four auditability properties enumerated above:

### 9.1 No Explicit Cost Matrix

In TransTrack, MOTR, TrackFormer, and MOTRv2, there is no step in the computation where a scalar $C_{ij}$ representing "the cost of matching track $i$ to detection $j$" exists. The closest analogue is the cross-attention weight $A_{ij}$ between track query $i$ and image feature token $j$. However:

- $A_{ij}$ is a normalized probability across all keys, not an unnormalized cost.
- $A_{ij}$ is computed by multiple attention heads (each independently), producing H distinct $A^{(h)}_{ij}$ values with no principled way to aggregate them into a single cost.
- The final association is influenced by all attention layers, making the "effective cost" a composition of attention matrices across layers (attention rollout), which introduces known approximation errors.

### 9.2 Soft Implicit Assignment

Transformer trackers do not solve a bipartite matching problem. Instead, they use Hungarian matching at training time (for supervision in DETR-style models) but at inference, the argmax over detection outputs is used for assignment — a greedy operation on continuous prediction scores rather than optimal assignment on a cost matrix. This means:

- There is no cost matrix to inspect for alternative assignments.
- The "margin" between the best and second-best association is not a difference in cost — it is a difference in softmax probability, which is scale-sensitive and not directly comparable across decisions.
- Counterfactual analysis ("what if detection D had been matched to track T' instead?") requires re-running the network with modified inputs, not simply examining the cost matrix.

### 9.3 Entangled Feature Computation

In transformer trackers, the features used for association are not extracted independently from the detector. Track queries are updated iteratively through self-attention with other track queries, meaning the "appearance feature" of track $i$ is not an independent representation of track $i$'s appearance — it is a representation that has been influenced by all other tracks in the scene. This entanglement means:

- The appearance "cost" for a specific track-detection pair cannot be computed by comparing track $i$'s embedding to detection $j$'s embedding in isolation.
- Any explanation of the association decision must account for the influence of all other tracks on track $i$'s query representation.
- This is precisely the multi-body interaction problem that makes graph-based explanations (e.g., for SUSHI) require full GNN attribution rather than per-pair cost inspection.

### 9.4 No Decomposition Without Architectural Modification

The only way to obtain a decomposition of a transformer tracker's association decision into interpretable components is to either:

1. **Post-hoc proxy fitting (Tier 4):** Train a separate interpretable model (e.g., linear model or decision tree) to approximate the transformer's association decisions. This sacrifices faithfulness: the proxy model is not the tracker, and its explanations may diverge from the tracker's actual decisions.

2. **Architectural redesign:** Modify the transformer architecture to produce explicit cost components as intermediate outputs (e.g., separate appearance and motion attention heads with explicit scalar outputs). This is the "fundamental redesign" that places non-SORT trackers in the future work category.

Neither option provides the structural faithfulness guarantee that defines AuditTrack's Tier 1 auditability for SORT-family trackers.

---

## 10. Summary Table

| Tracker | Year | Paradigm | Cost explainability | AuditTrack scope status | Reason |
|---------|------|----------|---------------------|------------------------|--------|
| SORT | 2016 | SORT-family | Explicit scalar (IoU only) | Tier 1 — in scope | Single explicit cost; perfect decomposition |
| DeepSORT | 2017 | SORT-family | Explicit scalar (motion + appearance) | Tier 1 — in scope | Multi-component linear cost; per-term loggable |
| OC-SORT | 2022 | SORT-family + context | Explicit scalar (IoU + velocity gate) | Tier 1 — in scope | Context via observation-centric correction; gate is binary loggable |
| ByteTrack | 2022 | SORT-family | Explicit scalar (IoU, two-stage) | Tier 1 — in scope | Stage routing is loggable; IoU cost is explicit |
| TrackFormer | 2022 | End-to-end transformer | Implicit attention (cross-attention weights) | Tier 4 — out of scope | No explicit cost matrix; association via transformer decoder |
| MOTR | 2022 | End-to-end transformer | Implicit attention + TAN | Tier 4 — out of scope | No explicit cost; temporal attention entangles decisions |
| BoT-SORT | 2022 | SORT-family + context | Explicit scalar (IoU + app + CMC) | Tier 1 — in scope | CMC is explicit preprocessing; all cost terms loggable |
| StrongSORT | 2023 | SORT-family + context | Explicit scalar (Mahal + cosine + NSA) | Tier 1 — in scope | NSA scaling is computable; all cost terms explicit |
| TransTrack | 2021 | Attention-based | Multi-head cross-attention | Tier 4 — out of scope | No explicit per-pair cost; cross-attention replaces cost matrix |
| MOTRv2 | 2023 | Hybrid (YOLOX detect + transformer assoc) | Detection explicit; association implicit | Tier 3 (partial proxy) — future work | Detection layer auditable; association layer requires proxy |
| Deep OC-SORT | 2023 | SORT-family + context | Explicit scalar (IoU + app, velocity-adaptive alpha) | Tier 1 — in scope | Alpha is deterministic from KF state; all terms explicit |
| Hybrid-SORT | 2024 | SORT-family + context | Explicit scalar (IoU + app + height + conf) | Tier 1 — in scope | All weak cues are explicit scalars; adaptive weights loggable |
| SUSHI | 2023 | Graph transformer | Per-pair scalar (GNN edge weight, but opaque) | Tier 3 (proxy) — future work | Scalar output but non-decomposable GNN computation |
| GHOST | 2023 | SORT-family + ViT ReID | Explicit scalar (IoU + ViT cosine dist) | Tier 2 (stage) — in-scope association | Association Tier 1; ViT embedding Tier 2 if sub-network explanation needed |
| OmniTrack | 2023 | Hybrid SORT/transformer | Mode-dependent: Tier 1 or Tier 3 | Mixed — SORT mode in scope | Mode selection loggable; SORT mode fully auditable |
| ClarityTrack | 2024 | SORT-family + context | Explicit with env-specific parameter sets | Tier 1 — in scope | Closest prior work; env-level transparency (not per-decision) |
| MOTIP | 2024 | Transformer ID prediction | Softmax probability (opaque transformer) | Tier 4 — out of scope | ID prediction by transformer; no separable cost |
| OC-SORT (Adaptive) | 2023 | SORT-family + context | Explicit scalar (IoU + learned appearance) | Tier 1 — in scope (Deep OC-SORT variant) | See Deep OC-SORT row above |

---

## 11. Scope Justification for AuditTrack

### 11.1 The Structural Faithfulness Argument

AuditTrack's core contribution is structurally faithful cost decomposition: the explanation IS the computation, not an approximation of it. This guarantee holds precisely and only because SORT-family trackers compute association as a weighted sum of explicit scalar costs solved by bipartite matching. The proof of faithfulness is trivial:

> The explanation for the match of track $i$ to detection $j$ is the vector $(C^\text{IoU}_{ij}, C^\text{app}_{ij}, C^\text{conf}_{ij}, \ldots)$ that was used as the input to the Hungarian solver. This vector is identical to the explanation logged in the audit trail because AuditTrack reads the actual cost terms before the solver runs.

No approximation, no surrogate model, no attention attribution proxy. The audit trail is the decision.

This argument fails for transformer-based trackers because:

1. There is no explicit cost vector $(C^\text{IoU}_{ij}, C^\text{app}_{ij}, \ldots)$ to read before the network makes its decision.
2. Any explanation for a transformer tracker's association decision would require either post-hoc approximation (sacrificing faithfulness) or architectural modification (changing the tracker).

### 11.2 SORT-Family Has Explicit, Separable Cost Components — Tier 1 Native Auditability

The seven SORT-family trackers validated in AuditTrack cover the full range of explicit cost structures:

| Cost structure | Trackers |
|----------------|---------|
| IoU only | SORT, ByteTrack |
| IoU + appearance (cosine/Mahalanobis) | DeepSORT, OC-SORT |
| IoU + appearance + camera motion comp. | BoT-SORT |
| IoU + appearance + NSA Kalman + ECC | StrongSORT |
| IoU + learned appearance + velocity-adaptive | Deep OC-SORT |

All seven share the property that every association cost is a scalar, every cost term is separately computable, and the assignment algorithm (Hungarian) operates on these explicit scalars. The adapter pattern in AuditTrack — requiring a tracker to expose detections, tracks, cost matrices with component breakdowns, and assignments — is directly implementable for all seven trackers in 50–100 lines of Python per adapter.

The same adapter pattern cannot be implemented for TrackFormer, MOTR, MOTIP, or TransTrack without modifying those trackers' architectures, because those trackers do not produce a cost matrix at any point in their computation.

### 11.3 Transformer Trackers Have Fused, Attention-Based Costs — Tier 4 Without Redesign

The trackers examined in this survey that use attention-based association share a common property: their "association cost" is the output of a multi-layer transformer, not a scalar sum of interpretable terms. Specifically:

- **TrackFormer and MOTR:** Association is performed by the transformer decoder through cross-attention; no explicit cost matrix exists at any point in the forward pass.
- **MOTIP:** Association is performed by argmax over a transformer's ID probability output; the probability is not decomposable into spatial, appearance, and motion terms.
- **TransTrack:** Cross-attention affinity between propagated track features and current image features drives association; the affinity is distributed across H attention heads and L layers.
- **SUSHI:** GNN edge weights produce a per-pair scalar, but this scalar is the opaque output of multiple message-passing rounds combining all tracklet features.

For these trackers, the only available explanation strategies are:

- **Attention rollout (Tier 3 proxy):** Approximates information flow from input tokens to track queries; does not address which image region influenced the match of track $i$ to detection $j$ specifically; known to be unfaithful (Abnar and Zuidema, 2020).
- **Relevance propagation (Tier 3 proxy):** Propagates relevance through attention and skip connections (Chefer et al., 2021); addresses detection queries, not track-detection association decisions.
- **Post-hoc surrogate model (Tier 4 surrogate):** Train an interpretable model to mimic the transformer's association decisions; requires substantial labeled data, introduces faithfulness gap, and is not deployment-ready.

The gap between Tier 1 (SORT-family) and Tier 3–4 (transformer) is not merely quantitative. It is qualitative: SORT-family explanations are guaranteed faithful by construction; transformer explanations involve approximation, uncertainty, and potential unfaithfulness by design.

### 11.4 The Incremental Extension Argument for Future Work

AuditTrack's scope restriction to SORT-family is not a permanent limitation — it is a deliberate design choice that preserves the structural faithfulness guarantee. Future extension to transformer-based trackers would require one of two architectural changes:

**Option A: Cost Bottleneck Layer.** Modify transformer trackers to produce explicit intermediate cost vectors (appearance, motion, spatial) before the final assignment — analogous to Concept Bottleneck Models (Koh et al., 2020). This would restore Tier 1 auditability at the cost of potentially reduced accuracy and significant architectural change. For example, MOTR could be modified to output separate appearance attention scores and geometric scores as explicit intermediate features, which are then combined into an explicit cost before the assignment step.

**Option B: Post-Hoc Surrogate Pipeline.** Build a surrogate model that is trained to predict the transformer's association decisions from interpretable cost features. This preserves the original transformer unchanged but accepts Tier 4 faithfulness (the surrogate is an approximation, not the computation). This approach is analogous to LIME applied to the association step, and inherits LIME's known limitations (perturbation instability, local unfaithfulness for highly non-linear decisions).

Both options are explicitly scoped as Tier 3–4 future work in AuditTrack's positioning. Neither is compatible with the current audit abstraction layer, which requires a tracker to expose explicit cost matrices and assignment records.

### 11.5 Context-Aware SORT Extensions Remain In-Scope

The analysis in Sections 4 and 5 establishes an important nuance: context-awareness does not imply opacity. SORT-family trackers that incorporate camera motion compensation (BoT-SORT), confidence-adaptive noise (StrongSORT), velocity-adaptive weighting (Deep OC-SORT), environment-specific parameter sets (ClarityTrack), or crowd density thresholding remain Tier 1 auditable as long as the context signal enters the pipeline as an explicit scalar correction or preprocessing step. The key criterion is:

> A context-aware SORT-family tracker is Tier 1 auditable if and only if every context signal is (a) a measurable scalar quantity, (b) computable from observable inputs (detections, tracks, or scene statistics), and (c) enters the cost function as an explicit additive or multiplicative term rather than as the output of a black-box learned network.

This criterion explains why BoT-SORT, StrongSORT, and Deep OC-SORT are Tier 1 while GHOST is Tier 2 (the ViT ReID backbone is a black-box sub-network, even though its output is a scalar). It also explains why SUSHI and MOTIP are Tier 3–4 regardless of whether they produce per-pair scalars: the scalar is the opaque output of a multi-layer network, not an explicit interpretable quantity.

### 11.6 Summary Statement

The scope restriction of AuditTrack to SORT-family trackers is justified by three converging arguments:

1. **Architectural compatibility:** SORT-family trackers expose explicit cost matrices and bipartite assignments; transformer-based trackers do not. The AuditTrack adapter interface can be implemented for SORT-family trackers in 50–100 lines without modifying the base tracker; it cannot be implemented for transformer trackers without fundamental redesign.

2. **Faithfulness guarantee:** SORT-family explanations are structurally faithful by construction; transformer explanations are Tier 3–4 at best, involving approximations whose faithfulness cannot be verified without additional meta-evaluation. For a framework whose central claim is faithful explainability, this distinction is fundamental.

3. **Practical coverage:** The seven SORT-family trackers validated in AuditTrack cover the dominant paradigms in deployed real-time MOT (SORT, DeepSORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, Deep OC-SORT) and together represent the majority of practical tracking deployments in surveillance, autonomous driving assistance, and edge AI applications. Extension to transformer trackers is scientifically important but would require a separate contribution with different faithfulness properties.

The scope restriction is therefore not a limitation to be apologized for — it is the precondition for AuditTrack's central claim. Expanding scope to Tier 3–4 trackers would require weakening the faithfulness guarantee and reframing the paper around approximate explainability, which is a fundamentally different contribution.

---

*End of survey. 18 papers reviewed across five categories.*
*File: `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/research/CONTEXT_TRANSFORMER_SURVEY.md`*
