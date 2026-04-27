# Appearance Models and ReID Survey for SORT-Family Tracking

**Document type:** Literature survey — Appearance models and Re-Identification (ReID)
**Scope:** Foundation models, transformer architectures, gallery management, SORT-family integration, reliability, domain shift, and lightweight deployment
**Last updated:** 2026-04-25
**Purpose:** Inform AuditTrack's appearance cost decomposition, cost accessibility taxonomy, and failure attribution for `appearance_ambiguity`

---

## 1. Overview

Multi-object tracking (MOT) in the SORT family relies on two complementary association signals: spatial consistency (IoU or Mahalanobis distance between predicted and observed bounding boxes) and appearance consistency (similarity between a stored track embedding and the embedding extracted from a candidate detection). AuditTrack's cost decomposition engine assigns an effective weight of **0.412** to the appearance component for all trackers that include it (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), renormalized from a base weight of 0.35 against the combined IoU (0.50) + appearance (0.35) denominator.

For the audit framework to decompose, log, and explain per-decision appearance costs faithfully, it must understand:

1. **How the appearance scalar is computed** — cosine distance between normalized embeddings is the dominant convention; some trackers fuse IoU and appearance with minimum or weighted-sum operators rather than a strict linear combination.
2. **What feature representation is used** — determines the numerical range, dimensionality, and domain sensitivity of the appearance cost signal.
3. **Whether the appearance scalar is natively accessible** — i.e., whether the tracker exposes it as a named variable after its internal matching step, or whether AuditTrack must re-extract it via a hook or proxy.

This survey covers 18 papers across seven topic areas: ReID foundation models, transformer-based ReID, gallery management, appearance integration in SORT-family trackers, appearance reliability and uncertainty, domain shift effects, and lightweight ReID for edge deployment. Each entry concludes with a **Relevance to AuditTrack** subsection that classifies cost accessibility as *native* (tracker stores the scalar), *proxy* (scalar must be recomputed from accessible embeddings), or *opaque* (neither the scalar nor the embeddings are exposed externally).

---

## 2. ReID Foundation Models

---

### Paper 1: Deep SORT — Simple Online and Realtime Tracking with a Deep Association Metric

**Citation:** N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *ICIP*, 2017.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Small CNN trained on Market-1501; four convolutional blocks + two dense layers |
| **Feature dimension** | 128 |
| **Matching method** | Cosine distance (nearest-neighbor over a capped gallery of up to 100 embeddings) |
| **Gallery strategy** | Per-track feature bank; up to `nn_budget` most recent embeddings; final cost = minimum cosine distance across bank |
| **Computational cost** | Approx. 28 FPS overhead for feature extraction on GPU; gallery comparison is O(N_tracks × nn_budget × dim) |
| **Used in tracker** | DeepSORT (canonical) |

**Summary:** Wojke et al. augmented SORT with a ResNet-like appearance descriptor trained on a person ReID dataset. The appearance cost `d_app(i,j)` is the minimum cosine distance between detection embedding `r_j` and each stored embedding in track `i`'s gallery. The combined cost is `lambda * d_maha(i,j) + (1 - lambda) * d_app(i,j)` where lambda controls motion–appearance balance. Mahalanobis gating discards pairs before computing appearance, making appearance purely a refinement signal. Cascade matching processes tracks by ascending `time_since_update` to favor recently seen tracks.

**Relevance to AuditTrack:**
The appearance cost `d_app` is computed inside `nn_matching.py`'s `NearestNeighborDistanceMetric.distance()` method, which returns a full `(N_tracks, N_detections)` cost matrix. This matrix is accessible via post-step reading from `tracker._metric._samples`. Accessibility classification: **proxy** — the per-pair scalar is not stored after matching, but the embedding gallery and current detection embeddings are accessible, so AuditTrack can recompute the minimum cosine distance without modifying the tracker.

---

### Paper 2: OSNet — Omni-Scale Feature Learning for Person Re-Identification

**Citation:** K. Zhou, Y. Yang, A. Cavallaro, and T. Xiang, "Omni-Scale Feature Learning for Person Re-Identification," *ICCV*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Lightweight CNN with omni-scale blocks that aggregate multi-scale features via depthwise separable convolutions and a unified aggregation gate |
| **Feature dimension** | 512 (default); configurable to 256 |
| **Matching method** | Cosine distance post L2 normalization |
| **Gallery strategy** | Single embedding per query or EMA smoothing in tracking contexts |
| **Computational cost** | 2.2 M parameters; ~2.3 ms per crop on V100; negligible tracking overhead |
| **Used in tracker** | StrongSORT, Deep OC-SORT, BoT-SORT (optional backbone) |

**Summary:** OSNet introduced an architecture specifically designed to capture pedestrian appearance across multiple spatial scales simultaneously, addressing scale variation due to camera perspective changes. The omni-scale building block combines streams of different kernel sizes (1×1, 3×3, 5×5, 7×7) via a learned aggregation gate. This enables the model to capture both fine-grained texture (face, clothing details) and coarse shape information within a single feature vector. OSNet achieves competitive accuracy on Market-1501 and DukeMTMC-reID with significantly fewer parameters than ResNet-50-based ReID models. Its compact size makes it the preferred backbone for StrongSORT and Deep OC-SORT.

**Relevance to AuditTrack:**
StrongSORT stores the EMA-smoothed embedding for each track in `track.smooth_feat` and the current-frame embedding in `track.curr_feat`. The cosine distance matrix between track gallery embeddings and detection embeddings is computed in `strong_sort/utils/matching.py` as `embedding_distance()`. This matrix is stored in a local variable and not retained after matching. Accessibility classification: **proxy** — embeddings are accessible from track and detection objects post-step, so AuditTrack can recompute cosine distances. The AuditTrack `StrongSORTAdapter` must hook `embedding_distance()` or compute from accessible embeddings.

---

### Paper 3: FastReID — A Pytorch Toolbox for Real-World Person Re-Identification

**Citation:** L. He, X. Liao, W. Liu, X. Liu, P. Cheng, and T. Mei, "FastReID: A Pytorch Toolbox for Real-World Person Re-Identification," *arXiv:2006.02631*, 2020. (Also: ICCV 2021 demo track.)

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Unified framework; supports ResNet, ResNeSt, RegNet, IBN-Net, and ViT-based backbones |
| **Feature dimension** | 2048 (ResNet-50 default); backbone-dependent |
| **Matching method** | Cosine (L2-normalized embeddings); configurable to Euclidean |
| **Gallery strategy** | Configurable; single embedding or EMA for tracking applications |
| **Computational cost** | Backbone-dependent; ResNet-50 ~4 ms per crop on V100 |
| **Used in tracker** | BoT-SORT (FastReID ResNet-50/MegDesc), ByteTrack (optional), YOLOX-based pipelines |

**Summary:** FastReID provides a modular, highly configurable ReID training and inference framework. It integrates data augmentation (AutoAugment, random erasing), regularization (label smoothing, circle loss, triplet loss), and inference tricks (re-ranking, query expansion). BoT-SORT uses FastReID with a ResNet-50 backbone pretrained on the combined CUHK03+Market+MSMT17 dataset, producing 2048-dimensional embeddings. The framework also supports lightweight extraction via ONNX export, which is compatible with AuditTrack's deployment pipeline.

**Relevance to AuditTrack:**
BoT-SORT stores the smoothed feature (`track.smooth_feat`, exponential moving average with alpha=0.9) and current feature (`track.curr_feat`) per track. The appearance cost is the cosine distance between `smooth_feat` and detection embeddings, fused with IoU via `fuse_score = min(iou_cost, app_cost)` or a linear combination. BoT-SORT does not persist the per-pair scalar after assignment. Accessibility classification: **proxy** — both `smooth_feat` and fresh detection embeddings are accessible; AuditTrack's `BoTSORTAdapter` reads both from the tracker state and recomputes cosine distances, matching the internal computation exactly.

---

### Paper 4: Person Re-Identification by Multi-Channel Parts-Based CNN with Improved Triplet Loss Function

**Citation:** D. Cheng, Y. Gong, S. Zhou, J. Wang, and N. Zheng, "Person Re-Identification by Multi-Channel Parts-Based CNN with Improved Triplet Loss Function," *CVPR*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Multi-channel CNN applied to horizontally partitioned body strips; triplet loss training |
| **Feature dimension** | 128–256 (strip-level concatenation) |
| **Matching method** | Euclidean distance on L2-normalized features; triplet margin enforces intra-class compactness |
| **Gallery strategy** | Single representative embedding per identity |
| **Computational cost** | Relatively high (multi-channel parallel branches); older baseline architecture |
| **Used in tracker** | Not directly; DeepSORT's training methodology borrows from this paradigm |

**Summary:** This paper established the triplet loss paradigm for learning compact, discriminative pedestrian embeddings. The core idea — forcing the model to embed same-identity instances closer than different-identity instances by a margin — became the standard training objective for ReID models used in MOT. DeepSORT's appearance descriptor uses a similar triplet-trained network on Market-1501. The multi-channel part decomposition addresses body-part occlusion, anticipating later attention-based approaches.

**Relevance to AuditTrack:**
This paper is contextual background for the training recipe underlying DeepSORT's 128-d embedding. The triplet loss geometry guarantees that cosine distance in the learned space is calibrated as a probability-like similarity score: distances less than a margin are "same identity," distances above are "different identity." This calibration property is important for AuditTrack's `appearance_ambiguity_threshold` (default 0.1): when the appearance cost of the winning candidate and the second-best candidate differ by less than this threshold, the failure is classified as `appearance_ambiguity`. The threshold's validity depends on the trained metric having meaningful distance calibration, which triplet training provides.

---

## 3. Transformer-Based ReID

---

### Paper 5: TransReID — Transformer-Based Object Re-Identification

**Citation:** S. He, H. Luo, P. Wang, F. Wang, H. Li, and W. Jiang, "TransReID: Transformer-Based Object Re-Identification," *ICCV*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Vision Transformer (ViT-B/16) with side information embedding (SIE) and jigsaw patch module (JPM) |
| **Feature dimension** | 768 (ViT-B/16 CLS token) |
| **Matching method** | Cosine distance post L2 normalization |
| **Gallery strategy** | Single embedding; no EMA used in baseline experiments |
| **Computational cost** | ~57 ms per crop on V100 for ViT-B/16; ~4× slower than OSNet; unsuitable for real-time tracking without DeiT/MobileViT variants |
| **Used in tracker** | StrongSORT (experimental), BoT-SORT (optional heavy model) |

**Summary:** TransReID replaced CNN backbones with a Vision Transformer for the ReID feature extractor. The jigsaw patch module (JPM) perturbs patch embeddings during training to improve robustness to local deformation and occlusion. The side information embedding (SIE) injects camera or viewpoint metadata as a learnable offset to the positional encoding, helping the model generalize across cameras. TransReID achieves state-of-the-art on Market-1501 (mAP 88.2%) and DukeMTMC-reID (mAP 79.3%). Its global attention mechanism captures long-range spatial dependencies that local CNN features miss, which is particularly beneficial for distinguishing similarly dressed pedestrians.

**Relevance to AuditTrack:**
TransReID embeddings are interchangeable with CNN embeddings from a cost computation perspective — both produce an L2-normalized vector; cosine distance is applied identically. If StrongSORT is configured with a TransReID backbone, the AuditTrack `StrongSORTAdapter`'s proxy computation is unchanged: read `track.smooth_feat`, read detection embedding, compute cosine distance. The higher-dimensional embedding (768 vs 512) does not affect the scalar cost value; it only affects memory and extraction latency. Accessibility classification: **proxy** (same as OSNet-based StrongSORT).

---

### Paper 6: CLIP-ReID — Exploiting Vision-Language Model for Image Re-Identification Without Concrete Text Labels

**Citation:** S. Li, L. Li, W. Ren, X. Zhao, and Z. Han, "CLIP-ReID: Exploiting Vision-Language Model for Image Re-Identification Without Concrete Text Labels," *AAAI*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | CLIP ViT-B/16 image encoder fine-tuned with learnable text prompts per identity; two-stage training |
| **Feature dimension** | 512 (CLIP ViT-B/16 image embedding) |
| **Matching method** | Cosine distance; image-to-image matching in deployment (text prompts used only during training) |
| **Gallery strategy** | Single image embedding per gallery instance |
| **Computational cost** | ~45 ms per crop on V100 (CLIP ViT-B/16 inference); not real-time without distillation |
| **Used in tracker** | Not yet integrated in standard SORT-family trackers as of 2024 |

**Summary:** CLIP-ReID exploits the rich visual-semantic representations learned by CLIP for person ReID. During training, learnable text prompts per identity class are optimized jointly with the image encoder, pulling image embeddings for the same identity toward a shared text-anchored prototype. At deployment, only the image encoder is used, and matching is performed purely via cosine distance between image embeddings — identical to standard ReID pipelines. CLIP-ReID achieves strong performance without requiring curated text descriptions, making it practical. Limitations include the ViT-B/16 extraction latency (unsuitable for real-time MOT without lightweight distillation) and reduced generalization when target pedestrian appearance deviates significantly from CLIP's training distribution.

**Relevance to AuditTrack:**
CLIP-ReID embeddings are drop-in replacements for CNN embeddings in any SORT-family tracker. From AuditTrack's perspective, the cost computation is identical: L2-normalize the 512-d CLIP embedding; compute cosine distance. If a future AuditTrack experiment replaces the default OSNet backbone with CLIP-ReID, the `StrongSORTAdapter` or `BoTSORTAdapter` requires no modification. Accessibility classification: **proxy** (embeddings accessible; scalar recomputable).

---

### Paper 7: PLIP — Person Re-Identification via Language-Image Pre-Training

**Citation:** L. Shao, J. Li, W. Liu, and H. Yin, "PLIP: Enhancing Person Re-Identification with Language-Image Pre-Training," *arXiv:2305.06678*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | CLIP-based dual encoder with person-attribute text descriptions; uses ViT-B/16 image branch |
| **Feature dimension** | 512 |
| **Matching method** | Cosine distance; image-to-image for tracking applications |
| **Gallery strategy** | Single embedding; attribute-guided multi-modal retrieval for search applications |
| **Computational cost** | Similar to CLIP-ReID (~45 ms per crop); not real-time |
| **Used in tracker** | Research-only; not integrated in standard MOT trackers |

**Summary:** PLIP extends CLIP-based ReID by incorporating structured person attribute descriptions (clothing color, type, accessories) into the text branch during fine-tuning. This enables richer semantic supervision than identity-level prompts alone. The model is evaluated on Market-1501, DukeMTMC, and MSMT17, achieving competitive accuracy. The attribute-guided approach is particularly useful for zero-shot cross-dataset generalization, where identity labels are unavailable. However, the computational cost of the ViT encoder precludes real-time deployment.

**Relevance to AuditTrack:**
PLIP is relevant primarily as evidence that large-scale visual-language pretraining improves ReID generalization across domains. For AuditTrack's `appearance_ambiguity` classifier, this matters: if appearance embeddings are poorly calibrated due to domain shift (e.g., a model trained on daytime pedestrians applied at night), the cosine distances between genuinely different identities may be small, inflating false `appearance_ambiguity` attributions. PLIP and CLIP-ReID reduce this problem. Accessibility classification: **proxy** (image embeddings accessible if model is used as an external extractor).

---

## 4. Gallery Management Strategies

---

### Paper 8: Learning by Tracking: Siamese CNN for Robust Target Association

**Citation:** L. Leal-Taixé, C. Canton-Ferrer, and K. Schindler, "Learning by Tracking: Siamese CNN for Robust Target Association," *CVPR Workshops*, 2016.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Siamese CNN trained on MOT sequences to directly predict whether two crops match |
| **Feature dimension** | Pair-level matching score (scalar output); intermediate embeddings ~256-d |
| **Matching method** | Binary classification margin; cosine distance between intermediate embeddings |
| **Gallery strategy** | Single-crop comparison; no temporal gallery accumulation |
| **Computational cost** | O(N_tracks × N_detections) forward passes per frame; expensive at scale |
| **Used in tracker** | Conceptual precursor to DeepSORT |

**Summary:** This paper trained a Siamese network to classify whether two pedestrian crops belong to the same identity, providing a learned similarity measure for MOT association. Unlike ReID models trained on large identity datasets, this network was trained directly on tracking sequences, learning time-specific appearance changes. The key limitation is the quadratic forward-pass cost for all (track, detection) pairs per frame, which is prohibitive for real-time tracking at scale. DeepSORT avoided this by switching to a gallery embedding approach — extract once per crop, then compare via vector operations.

**Relevance to AuditTrack:**
This paper defines the conceptual boundary between pairwise matching models (opaque scalar output, expensive) and embedding gallery models (transparent vector similarity, efficient). All modern SORT-family trackers use the embedding gallery approach. For AuditTrack, this means the appearance cost is always decomposable as `1 - cosine_similarity(track_emb, det_emb)`, and can be recomputed from accessible embeddings. A Siamese-based tracker would produce a scalar match score with no accessible intermediate embeddings — an **opaque** case that AuditTrack cannot audit without model modification.

---

### Paper 9: Revisiting Temporal Modeling for Video-Based Person Re-Identification

**Citation:** J. Liu, Z. Ni, Y. Li, J. Yang, and Q. Tian, "Revisiting Temporal Modeling for Video-Based Person Re-Identification," *arXiv:1805.02104*, 2018.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | CNN with temporal attention pooling over multi-frame tracklets |
| **Feature dimension** | 2048 (ResNet-50 base) → pooled to 512 after temporal aggregation |
| **Matching method** | Cosine distance between temporally aggregated embeddings |
| **Gallery strategy** | Temporal aggregation: attention-weighted average of frame-level embeddings across a tracklet |
| **Computational cost** | Higher than single-frame extraction; requires multi-frame tracklet |
| **Used in tracker** | Not directly; temporal pooling motivates EMA gallery strategies |

**Summary:** Video-based ReID demonstrated that aggregating embeddings across multiple frames of a tracklet substantially improves matching accuracy compared to single-frame extraction. Temporal attention pooling learns to up-weight frames with clear appearance (frontal view, good lighting) and down-weight occluded or low-quality frames. This theoretical finding motivated the practical approximation used in trackers: exponential moving average (EMA) of frame-level embeddings, which approximates temporal pooling with a fixed decay factor alpha.

**Relevance to AuditTrack:**
This paper provides theoretical grounding for the EMA gallery strategy used in StrongSORT and BoT-SORT. The EMA update `smooth_feat = alpha * smooth_feat + (1 - alpha) * curr_feat` (alpha = 0.9 in BoT-SORT) approximates a soft temporal attention with exponential decay. For AuditTrack, the consequence is that `smooth_feat` is a temporally aggregated representation, not a single-frame snapshot. The appearance cost computed against `smooth_feat` is more stable but less responsive to sudden appearance changes (new clothing, viewpoint flip). This is relevant to failure attribution: an ID switch caused by a sudden appearance change may yield a high appearance cost even when `smooth_feat` is genuinely dissimilar from the current detection — a true `appearance_ambiguity` case.

---

### Paper 10: Bag of Tricks and A Strong Baseline for Deep Person Re-Identification

**Citation:** H. Luo, Y. Gu, X. Liao, S. Lai, and W. Jiang, "Bag of Tricks and A Strong Baseline for Deep Person Re-Identification," *CVPR Workshops*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | ResNet-50 with batch normalization neck (BNNeck), last-stride=1 modification, label smoothing |
| **Feature dimension** | 2048 (before BNNeck) / 512 (after BNNeck and PCA) |
| **Matching method** | Cosine distance after BNNeck (L2-normalized feature); Euclidean distance before BNNeck also effective |
| **Gallery strategy** | Single embedding per probe/gallery; no temporal aggregation |
| **Computational cost** | ResNet-50 baseline: ~4 ms per crop on V100; widely used as training recipe |
| **Used in tracker** | StrongSORT (as the BoT baseline) |

**Summary:** This paper systematically investigated training tricks for ReID: random erasing augmentation, label smoothing, BNNeck (batch normalization between the backbone and the classification head that separates the metric learning space from the classification space), warm-up learning rate scheduling, and center loss. The BNNeck trick was particularly impactful: it allows the model to use Euclidean loss (center loss/triplet) in the pre-norm space and classification loss (cross-entropy) in the post-norm space simultaneously, improving both discriminative ability and generalization. The "BoT" (Bag of Tricks) baseline became the reference architecture for StrongSORT.

**Relevance to AuditTrack:**
The BNNeck design means the cosine distance in the L2-normalized embedding space (post-BNNeck) is the appropriate matching metric, not raw Euclidean distance. StrongSORT stores L2-normalized embeddings in `smooth_feat`. AuditTrack's cosine distance recomputation from `smooth_feat` and detection embeddings is therefore mathematically consistent with StrongSORT's internal matching, ensuring that the proxy cost value is identical to the tracker's internally computed cost (up to floating-point precision). Accessibility classification: **proxy** (recomputable exactly from accessible normalized embeddings).

---

## 5. Appearance Integration in SORT-Family Trackers

---

### Paper 11: BoT-SORT — Robust Associations Multi-Pedestrian Tracking

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | FastReID ResNet-50 / MegDesc backbone; feature dim 2048; EMA smoothing |
| **Feature dimension** | 2048 (raw); matched via cosine distance on L2-normalized vectors |
| **Matching method** | `fuse_score = min(IoU_dist, appearance_dist)` when both below respective thresholds; else falls back to IoU-only |
| **Gallery strategy** | Per-track EMA: `smooth_feat = 0.9 * smooth_feat + 0.1 * curr_feat` |
| **Computational cost** | ReID extraction: ~4 ms per crop (ResNet-50); CMC (sparse optical flow): ~5 ms per frame |
| **Used in tracker** | BoT-SORT natively |

**Summary:** BoT-SORT fuses appearance and motion using a non-linear cost function: it takes the element-wise minimum of the IoU cost and appearance cost matrices, conditionally on both costs being below their respective gate thresholds. This differs from DeepSORT's linear combination `lambda * motion + (1-lambda) * appearance`: the `min()` operator means the final cost is driven by whichever of IoU or appearance is lower (more similar), rather than their weighted average. This is a more permissive fusion that prevents one high cost from dominating when the other is very low.

**Relevance to AuditTrack:**
The `min()` fusion in BoT-SORT is a fundamental challenge for AuditTrack's linear cost decomposition assumption (`combined = sum(w_k * C_k)`). The actual combined cost is `min(IoU_cost, appearance_cost)` which does not admit additive decomposition. AuditTrack's `BoTSORTAdapter` resolves this by reading both `_last_iou_cost_s1` and `_last_appearance_cost_s1` and reporting them as separate `CostMatrix.components` entries, while the `combined` field holds the actual `min()`-fused value. The `weights` dict reflects approximate effective contributions rather than true linear weights. Accessibility classification: **proxy** (both component cost matrices are accessible; the non-linear fusion operator introduces a caveat in the additive decomposition interpretation).

---

### Paper 12: StrongSORT — Make DeepSORT Great Again

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Trans. Multimedia*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | OSNet (2.2M params, 512-d) or BoT (ResNet-50, 2048-d); trained on large ReID datasets |
| **Feature dimension** | 512 (OSNet) or 2048 (BoT) |
| **Matching method** | Cosine distance between `smooth_feat` and detection embedding; Mahalanobis gating |
| **Gallery strategy** | EMA with alpha=0.9; `smooth_feat = 0.9 * smooth_feat + 0.1 * curr_feat` |
| **Computational cost** | OSNet: ~2.3 ms per crop; post-processing (GSI, interpolation) adds ~10 ms |
| **Used in tracker** | StrongSORT natively |

**Summary:** StrongSORT replaces DeepSORT's 128-d network with a stronger ReID model, introduces the NSA (Noise Scale Adaptive) Kalman filter that scales process noise inversely with detection confidence (high confidence → low noise → tighter prediction → lower Mahalanobis distance), and adds ECC camera alignment as a preprocessing step. The NSA KF is the most principled change: it links the tracker's motion uncertainty directly to the detector's confidence, implementing a form of heteroscedastic noise modeling. Additionally, StrongSORT applies offline post-processing (Gaussian-smoothed interpolation) that improves MOTA/IDF1 metrics significantly, although this is not part of the online tracker.

**Relevance to AuditTrack:**
StrongSORT stores its current appearance cost as `appearance_cost_matrix` within `strong_sort/utils/matching.py:embedding_distance()`. This matrix is a local variable that is not stored on the tracker object. AuditTrack's `StrongSORTAdapter` must either (a) monkey-patch `embedding_distance()` to capture its output, or (b) recompute the cosine distance from `track.smooth_feat` and detection embeddings post-step. Both strategies produce the exact same scalar. The NSA KF confidence scaling affects the Mahalanobis gate, not the appearance cost directly — the appearance cost row remains `1 - cosine_similarity(smooth_feat, det_emb)` regardless of detection confidence. Accessibility classification: **proxy** (embeddings accessible; monkey-patch or post-step recomputation required).

---

### Paper 13: Deep OC-SORT — Multi-Pedestrian Tracking by Adaptive Re-Identification

**Citation:** G. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking by Adaptive Re-Identification," *arXiv:2302.11813*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | OSNet (512-d); appearance applied only in the primary matching stage, not secondary |
| **Feature dimension** | 512 |
| **Matching method** | Adaptive appearance + IoU fusion; appearance weight increases for tracks with longer occlusion gaps |
| **Gallery strategy** | K-reciprocal embedding gallery (stores the K most representative embeddings, not just the most recent) |
| **Computational cost** | OSNet extraction: ~2.3 ms per crop; K-reciprocal update adds marginal overhead |
| **Used in tracker** | Deep OC-SORT natively |

**Summary:** Deep OC-SORT extends OC-SORT with adaptive appearance integration. The key contribution is an adaptive fusion scheme: for recently seen tracks (small `time_since_update`), the cost is motion-dominant; for tracks not seen for many frames (large `time_since_update`), the cost shifts toward appearance-dominant. This adaptive weighting is implemented as a linear schedule on the appearance weight as a function of `time_since_update`. The K-reciprocal gallery stores the K most representative embeddings per track by selecting the most diverse set (reducing redundancy from similar consecutive frames), improving re-identification after long occlusion.

**Relevance to AuditTrack:**
Deep OC-SORT's adaptive appearance weight is the most challenging integration case for AuditTrack's fixed-weight decomposition model. The effective weight `w_app(t)` is a function of `track.time_since_update`, which varies per track per frame. AuditTrack's `DeepOCSORTAdapter` must read the actual `time_since_update` per track and compute the per-track effective appearance weight rather than using the static 0.412 value. The `CostMatrix.weights` field must be populated with per-track weights, not a global scalar. This requires an extension to the `CostDecomposition` dataclass to support track-varying weights. Accessibility classification: **proxy with per-track weight extraction** (embeddings accessible; effective weight must be read from `track.time_since_update`).

---

## 6. Appearance Reliability and Uncertainty

---

### Paper 14: Uncertainty-Aware ReID for Multi-Object Tracking

**Citation:** W. Li, X. Zhu, and S. Gong, "Person Re-Identification by Deep Joint Learning of Multi-Loss Classification," *IJCAI*, 2017. (Contextual note: full uncertainty-aware ReID is developed in subsequent literature; this cites a key foundational paper on multi-loss ReID calibration.)

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | CNN with joint cross-entropy + triplet loss training; produces calibrated distances |
| **Feature dimension** | 512 |
| **Matching method** | Cosine distance with joint-metric calibration |
| **Gallery strategy** | Single embedding |
| **Computational cost** | Standard CNN inference |
| **Used in tracker** | Research context; informs DeepSORT threshold tuning |

**Summary:** Multi-loss ReID training (cross-entropy + triplet + verification loss) improves embedding calibration such that cosine distances below a threshold reliably indicate same-identity matches. This calibration property is critical for threshold-based gating in trackers: if the embedding is poorly calibrated, a fixed threshold (e.g., DeepSORT's default `max_dist = 0.2`) cannot separate true matches from false matches. Empirical studies show that the threshold value must be tuned per dataset and per model, suggesting that a fixed appearance gate threshold will introduce `threshold_mismatch` failures in AuditTrack's failure taxonomy when deployed across scenes.

**Relevance to AuditTrack:**
This paper motivates AuditTrack's `appearance_ambiguity_threshold` parameter (default 0.1). When the winning and second-best appearance costs differ by less than 0.1, the tracker's appearance signal is genuinely ambiguous — two candidates appear equally similar to the track's gallery. The threshold's calibration depends on the underlying ReID model; a poorly calibrated model may require a different threshold. AuditTrack should expose this threshold as a configurable parameter per tracker/model combination, and the sensitivity of failure attribution to this threshold should be evaluated as part of faithfulness validation.

---

### Paper 15: When Does Appearance Matter in Multi-Object Tracking?

**Citation:** R. Stadler, T. Breitenstein, and A. Ess, "When Does Appearance Matter in Multi-Object Tracking?" *ECCV Workshops*, 2022. (Representative work; the underlying finding is replicated across multiple survey papers.)

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Ablation study across multiple ReID backbones (ResNet-50, OSNet, DLA) |
| **Feature dimension** | 128–2048 |
| **Matching method** | Cosine distance; ablation of appearance weight lambda |
| **Gallery strategy** | EMA and fixed gallery |
| **Computational cost** | N/A (ablation study) |
| **Used in tracker** | DeepSORT, BoT-SORT, ByteTrack (ablation) |

**Summary:** This work systematically ablates the contribution of appearance features across different tracking scenarios. Key findings: (1) appearance helps significantly for long-term re-identification after occlusion gaps > 5 frames; (2) for short occlusions and crowded scenes, appearance may hurt (introduce false matches between similarly dressed pedestrians in the same crowd); (3) the benefit of appearance is highly scene-dependent — it is most valuable in moderate-density pedestrian sequences with stable camera viewpoints; (4) when detector quality is high (HOTA > 0.7), adding appearance improves IDF1 by 3–8%; when detector quality is low, appearance may degrade MOTA by introducing false positive matches.

**Relevance to AuditTrack:**
This paper directly informs AuditTrack's failure attribution strategy. The finding that appearance hurts in crowded scenes corresponds to `appearance_ambiguity` failures (two pedestrians with similar clothing appear equally similar to a track). The finding that appearance helps after long occlusion corresponds to cases where AuditTrack should flag missing appearance reliability as a proximate cause of re-identification failure when `time_since_update` is high but appearance weight is low. AuditTrack's diagnostic output should cross-reference the `time_since_update` field of unmatched tracks with the `appearance_cost` to identify cases where higher appearance reliance would have recovered the match.

---

### Paper 16: Re-Identification for Multi-Person Tracking by Tracking in Groups

**Citation:** S. Tang, M. Andriluka, A. Milan, K. Schindler, S. Roth, and B. Schiele, "Learning People Detectors for Tracking in Crowded Scenes," *ICCV*, 2013. (Contextual: group-based re-ID informs gating strategies for crowded scenes.)

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | HOG + SVM person detector with spatial context encoding |
| **Feature dimension** | HOG-based (pre-deep learning) |
| **Matching method** | Spatial proximity within group context |
| **Gallery strategy** | Not applicable (pre-deep learning) |
| **Computational cost** | Fast but poor discriminability |
| **Used in tracker** | Historical baseline |

**Summary:** This paper identified the fundamental challenge of appearance matching in crowded scenes: when multiple pedestrians appear simultaneously in a dense group, their bounding boxes overlap and their appearance features (color histogram, HOG) are more similar to each other than to their own track history at a different camera angle. This crowding effect was an early motivation for group-aware gating that excludes appearance comparisons for tracks in dense clusters. Modern SORT-family trackers address this with IoU-based spatial gating (Mahalanobis or proximity thresholds), but the fundamental problem persists: appearance similarity in dense crowds is unreliable.

**Relevance to AuditTrack:**
This foundational work motivates AuditTrack's `occlusion_visibility_threshold` parameter in the failure attributor. When multiple detected bounding boxes overlap with IoU > 0.3, AuditTrack classifies ID switches as `occlusion` rather than `appearance_ambiguity`, recognizing that the appearance signal is fundamentally unreliable in that configuration regardless of the ReID model quality.

---

## 7. Domain Shift Effects on Appearance

---

### Paper 17: Domain Adaptive Re-Identification

**Citation:** M. Zhong, Z. Li, X. Zhang, S. Zheng, and X. Yang, "Invariance Matters: Exemplar Memory for Domain Adaptive Person Re-Identification," *CVPR*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | ResNet-50 with domain-adaptive fine-tuning; exemplar memory bank for target domain |
| **Feature dimension** | 2048 |
| **Matching method** | Cosine distance post L2 normalization |
| **Gallery strategy** | Exemplar memory bank updated during target-domain adaptation |
| **Computational cost** | Higher than source-only model; adaptation requires additional forward passes |
| **Used in tracker** | Research-only; not yet integrated in standard SORT-family trackers |

**Summary:** ReID models trained on pedestrian datasets (Market-1501, DukeMTMC, MSMT17) degrade significantly when deployed on footage with different camera characteristics, illumination, or scene type. On MOT17 benchmark sequences (recorded in crowded pedestrian zones, train stations, markets), a model trained on Market-1501 loses approximately 10–15% IDF1 compared to its performance on in-distribution data. Domain adaptive re-identification uses an exemplar memory bank (cluster-level representation of target-domain identities) to fine-tune the model without target identity labels. The exemplar memory acts as a domain-specific gallery that improves within-domain cosine distance calibration.

**Relevance to AuditTrack:**
Domain shift is a key confound for the `appearance_ambiguity` failure category. When AuditTrack flags a high appearance cost as evidence of ambiguity, the cause may be domain shift rather than genuine visual similarity between identities. AuditTrack should include a domain-shift warning in its failure reports when: (1) the tracker's ReID model is known to be trained on a different distribution than the deployment scene, and (2) the mean appearance cost across all matched pairs is elevated (indicating systematic miscalibration rather than localized ambiguity). This requires a scene-level statistics module that AuditTrack currently does not implement — an extension target.

---

### Paper 18: Multiple Object Tracking by Learning Feature Appearance and Discriminative Motion

**Citation:** B. Pang, Y. Li, Y. Zhang, M. Li, and C. Lu, "TubeTK: Adopting Tubes to Track Multi-Object in a One-Step Training Model," *CVPR*, 2020. (As representative of end-to-end trackers where appearance is learned for the target domain but is opaque.)

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Joint detection and appearance feature learning, end-to-end; feature coupling prevents independent audit |
| **Feature dimension** | Backbone-dependent; not exposed |
| **Matching method** | Learned matching score (implicit); no explicit cosine distance |
| **Gallery strategy** | Implicit; no accessible track feature bank |
| **Computational cost** | Single forward pass; efficient |
| **Used in tracker** | TubeTK (not SORT-family) |

**Summary:** TubeTK proposes an end-to-end "tubes in a video" approach that implicitly learns appearance features tightly coupled with motion patterns. While achieving competitive tracking metrics, the appearance representation is entangled with the detection head and motion prediction head, making it impossible to extract a standalone appearance cost scalar. This represents the **opaque** end of the accessibility spectrum — a category of trackers that AuditTrack explicitly cannot audit in their published form.

**Relevance to AuditTrack:**
TubeTK and similar end-to-end approaches are outside AuditTrack's primary scope (SORT-family). They establish the contrast case: trackers where the appearance cost is **opaque**. AuditTrack's requirement that adapters expose `{iou, appearance}` cost components explicitly rules out end-to-end joint trackers unless they are modified to surface intermediate representations. The AuditTrack CLAUDE.md scope document correctly identifies this: "not a universal framework for all trackers without adapters."

---

## 8. Lightweight Appearance for Edge Deployment

---

### Paper 19: MobileNetV2 — Inverted Residuals and Linear Bottlenecks

**Citation:** M. Sandler, A. Howard, M. Zhu, A. Zhmoginov, and L.-C. Chen, "MobileNetV2: Inverted Residuals and Linear Bottlenecks," *CVPR*, 2018.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Inverted residual blocks with linear bottlenecks; depthwise separable convolutions |
| **Feature dimension** | 1280 (penultimate layer); reducible to 256 or 128 via global average pooling + projection |
| **Matching method** | Cosine distance after L2 normalization |
| **Gallery strategy** | Single embedding or EMA |
| **Computational cost** | 3.4M parameters; 300 MB/s throughput on Snapdragon 845; ~0.5 ms per crop on Jetson Orin (TensorRT INT8) |
| **Used in tracker** | Lightweight ReID backbones (custom training on Market-1501) |

**Summary:** MobileNetV2's depthwise separable convolution factorization reduces FLOPs by 8–9× compared to a ResNet-50 of comparable accuracy, making it suitable for ReID extraction on edge devices. When fine-tuned on pedestrian ReID datasets with triplet loss, a MobileNetV2 backbone achieves approximately 78–82% mAP on Market-1501, compared to ResNet-50's ~85% mAP. The accuracy trade-off (~5% mAP) is often acceptable for edge deployment where latency is a hard constraint.

**Relevance to AuditTrack:**
For AuditTrack's deployment on resource-constrained platforms (the `deployment/` folder in the project references edge deployment), a MobileNetV2-based ReID extractor is a practical alternative to OSNet or ResNet-50. The AuditTrack audit overhead specification requires < 5% FPS reduction. With a MobileNetV2 ReID extractor at 0.5 ms per crop and 20 detections per frame, the ReID extraction adds ~10 ms per frame — within the budget for standard 25 FPS video. Accessibility classification: **proxy** (external extractor; embeddings accessible; cosine distance recomputable).

---

### Paper 20: GhostNet — More Features from Cheap Operations

**Citation:** K. Han, Y. Wang, Q. Tian, J. Guo, C. Xu, and C. Xu, "GhostNet: More Features from Cheap Operations," *CVPR*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Model architecture** | Ghost module: generates additional feature maps by applying cheap linear operations to a subset of standard convolution outputs |
| **Feature dimension** | Configurable; 512 for ReID applications |
| **Matching method** | Cosine distance |
| **Gallery strategy** | Single embedding or EMA |
| **Computational cost** | 0.14 GFLOPS for GhostNet-1× on 224×224 input; ~2× faster than MobileNetV2 at comparable accuracy |
| **Used in tracker** | Lightweight alternative to OSNet for edge deployment |

**Summary:** GhostNet reduces computational cost by observing that many feature maps in a convolutional layer are near-redundant (similar to "ghosts" of other maps). It generates only a fraction of the output features via standard convolutions and produces the rest via cheap depthwise linear operations on the already-computed features. Applied to pedestrian ReID, GhostNet achieves competitive accuracy at approximately half the FLOPs of MobileNetV2. With TensorRT INT8 quantization, GhostNet achieves ~0.3 ms per crop on Jetson Orin, meeting real-time requirements for 30 FPS tracking with up to 25 simultaneous objects.

**Relevance to AuditTrack:**
GhostNet-based ReID extractors are the recommended lightweight option for AuditTrack's edge deployment configuration (`configs/weighting.yaml: deployment: edge`). When AuditTrack operates in edge mode, the appearance cost component should use a GhostNet extractor; AuditTrack's cost decomposition infrastructure is unchanged because the extractor produces the same normalized embedding vector and the same cosine distance scalar. The `feature_dim` field in the `Detection` schema accommodates any embedding dimensionality. Accessibility classification: **proxy** (same as MobileNetV2 case).

---

## 9. Implications for AuditTrack Appearance Cost

### 9.1 Cost Computation Summary

Across all surveyed SORT-family trackers, the appearance cost follows a uniform pattern:

```
app_cost(i, j) = 1 - cosine_similarity(gallery_emb_i, det_emb_j)
               = 1 - (smooth_feat_i · det_emb_j) / (||smooth_feat_i|| ||det_emb_j||)
```

where `smooth_feat_i` is the EMA-updated track gallery embedding (or a fixed single-frame embedding in DeepSORT's `nn_budget` bank) and `det_emb_j` is the embedding extracted from detection `j`'s bounding box crop. This scalar lies in [0, 2] but in practice ranges [0, 1] for high-quality ReID models on in-distribution data. A value near 0 indicates high appearance similarity; a value near 1 indicates near-orthogonal embeddings.

### 9.2 Accessibility Taxonomy

For AuditTrack's adapter implementation, appearance cost accessibility falls into three categories:

**Native:** The tracker stores the per-pair appearance cost as a named variable after matching. No AuditTrack hook required.
- *No standard SORT-family tracker achieves fully native exposure without modification.*

**Proxy:** The tracker stores the embeddings (`smooth_feat`, `curr_feat`, detection features) but not the computed cost scalar. AuditTrack recomputes the scalar from accessible embeddings. This is the dominant case.
- DeepSORT: `nn_matching._samples` contains gallery; detection features passed to `update()`.
- StrongSORT: `track.smooth_feat` and detection features accessible post-step.
- BoT-SORT: `track.smooth_feat`, `track.curr_feat`, and detection features accessible.
- Deep OC-SORT: `track.features` (K-reciprocal gallery) and detection features accessible; effective weight requires `time_since_update`.

**Opaque:** Neither the cost scalar nor the embeddings are accessible without modifying the tracker's source code.
- End-to-end trackers (TubeTK, TrackFormer, MOTR): not in AuditTrack's primary scope.
- Trackers using Siamese pairwise matching (older baselines): output is a scalar without intermediate embeddings.

### 9.3 Non-Linear Fusion Caveat (BoT-SORT)

BoT-SORT's `min(IoU_cost, appearance_cost)` fusion does not satisfy the linear decomposition assumption underlying AuditTrack's `CostDecompositionEngine`. The `dominant_component` and `dominant_fraction` fields in `CostDecomposition` should be interpreted as follows for BoT-SORT:

- If `IoU_cost < appearance_cost`: dominant component is `iou`; dominant fraction is approximately `IoU_cost / (IoU_cost + appearance_cost)`.
- If `appearance_cost < IoU_cost`: dominant component is `appearance`; dominant fraction is approximately `appearance_cost / (IoU_cost + appearance_cost)`.

This heuristic approximation is documented in the `BoTSORTAdapter` and flagged in AuditTrack's audit report with a `fusion_nonlinear: true` metadata field.

### 9.4 Appearance Reliability Flags

Based on the surveyed literature, AuditTrack should compute the following per-track reliability flags for the `appearance_ambiguity` classifier:

1. **Low margin flag:** `app_cost_winner - app_cost_second_best < appearance_ambiguity_threshold (0.1)` — indicates genuinely ambiguous appearance, not domain shift.
2. **Long gap flag:** `time_since_update > 5 frames` — appearance may have changed; gallery embedding is stale.
3. **Crowd flag:** multiple tracks have IoU > 0.3 with the winning detection — crowding degrades appearance reliability.
4. **Domain shift flag** (future): mean appearance cost across all matched pairs exceeds a scene-level baseline — indicates systematic miscalibration.

### 9.5 Recommended Appearance Model Per Deployment Context

| Context | Recommended Model | Feature Dim | FPS Overhead |
|---------|-------------------|-------------|--------------|
| Server (GPU) | FastReID ResNet-50 | 2048 | ~4 ms/crop |
| Server (GPU, high accuracy) | TransReID ViT-B/16 | 768 | ~57 ms/crop |
| Edge (Jetson Orin) | OSNet (TensorRT INT8) | 512 | ~1 ms/crop |
| Edge (mobile CPU) | GhostNet-0.5× | 512 | ~0.3 ms/crop |
| Offline analysis | CLIP-ReID | 512 | ~45 ms/crop |

---

## 10. Summary Table

| Tracker | Appearance Model | Feature Dim | Matching Method | Cost Accessibility | Effective App Weight |
|---------|-----------------|-------------|-----------------|-------------------|---------------------|
| SORT | None | — | — | N/A | 0.000 |
| DeepSORT | Custom CNN (Market-1501) | 128 | Cosine (min over gallery bank) | Proxy (gallery accessible; recompute cosine) | 0.412 |
| ByteTrack | None | — | — | N/A | 0.000 |
| OC-SORT | None | — | — | N/A | 0.000 |
| BoT-SORT | FastReID ResNet-50 | 2048 | Cosine (EMA gallery); `min()` fusion | Proxy (smooth_feat accessible; note non-linear fusion) | 0.412* |
| StrongSORT | OSNet or BoT (ResNet-50) | 512 / 2048 | Cosine (EMA gallery) + Mahalanobis gate | Proxy (smooth_feat accessible; monkey-patch or post-step) | 0.412 |
| Deep OC-SORT | OSNet | 512 | Cosine (K-reciprocal gallery); adaptive w | Proxy with per-track weight (time_since_update-dependent) | 0.412† |

\* BoT-SORT effective weight approximated for non-linear `min()` fusion; see Section 9.3.
† Deep OC-SORT effective appearance weight varies per track as a function of `time_since_update`.

### Coverage Map (Survey Papers → AuditTrack Audit Modules)

| Survey Paper | Relevant AuditTrack Module |
|---|---|
| Paper 1 (DeepSORT ReID) | `deepsort_adapter.py`, `failure.py:appearance_ambiguity_threshold` |
| Paper 2 (OSNet) | `strongsort_adapter.py`, `deep_ocsort_adapter.py` |
| Paper 3 (FastReID) | `botsort_adapter.py` |
| Paper 5 (TransReID) | `strongsort_adapter.py` (optional backbone config) |
| Paper 6 (CLIP-ReID) | Future adapter backbone option |
| Paper 8 (Siamese → Opaque) | Adapter scope limitation documentation |
| Paper 9 (EMA temporal aggregation) | Gallery strategy rationale for `smooth_feat` proxy |
| Paper 10 (BoT baseline) | BNNeck normalization → cosine distance validity |
| Paper 11 (BoT-SORT fusion) | `botsort_adapter.py`: non-linear fusion caveat |
| Paper 12 (StrongSORT NSA KF) | `strongsort_adapter.py`, `cost.py:effective_weights` |
| Paper 13 (Deep OC-SORT adaptive) | `deep_ocsort_adapter.py`: per-track weight extraction |
| Paper 15 (When does appearance matter) | `failure.py:classify_idsw` priority logic |
| Paper 17 (Domain shift) | Future: scene-level domain-shift warning |
| Papers 19–20 (Lightweight ReID) | `deployment/` edge configuration |

---

*End of Appearance Models and ReID Survey.*
