# GTA_LITERATURE_SYNTHESIS: Cross-Domain Literature Synthesis for AuditTrack

**Date:** 2026-04-22
**Sources:** 6 domain surveys, ~75 papers total
**Purpose:** Synthesize findings across all domains to build the argument for AuditTrack's novelty and positioning

---

## 1. Grouped Themes

### Theme 1: MOT Generalization Methods (13 papers)

**What exists:** Substantial work on making trackers generalize across domains.
- **Cross-domain generalization:** GeneralTrack (CVPR 2024) adapts association cue weighting per scenario; MASA (CVPR 2024) learns universal matching from SAM; IP-MOT uses vision-language prompts; UniTrack shares a single appearance model across five tracking tasks.
- **Domain adaptation:** DAUMOT alternates pseudo-labeling with adversarial alignment; SIA_Track (1st place, BMTT 2022) combines pseudo-labeling + model soups + mixed sampling for synthetic-to-real transfer; DCTrack uses DA-BIN normalization + ground-plane CMC.
- **Robustness under adversity:** OC-SORT corrects KF drift during occlusion; LTrack handles low-light degradation; BoT-SORT compensates camera motion via sparse optical flow.
- **Evaluation methodology:** DomainBed (ICLR 2021) showed ERM is competitive with DG algorithms under fair comparison; SportsMOT exposes cross-scenario failures in sports; Z-GMOT benchmarks zero-shot tracking from textual descriptions.

**What fails under shift:** Every paper reports improved aggregate metrics but NONE diagnoses per-decision failures. When GeneralTrack or MASA produces an ID switch on a new domain, neither system can determine whether the failure stems from motion surprise, appearance ambiguity, or detection miss.

### Theme 2: Edge Deployment for Tracking (14 papers)

**What exists:** Diverse strategies for real-time MOT on edge hardware.
- **Lightweight architectures:** LightTrack (NAS-discovered, 12x faster on mobile), MobileTrack (33+ FPS on TX2), MobileNet-JDE (13 FPS on embedded), Polarmask-Tracker (polar mask for vehicular edge).
- **Optimization strategies:** EMO (window/similarity/frame-skip heuristics), channel pruning via DepGraph (70% parameter reduction on Orin Nano).
- **Benchmarking:** YOLOv8 variants on Orin NX (TensorRT INT8 gives ~2x speedup with 1-3% mAP drop), multi-device detection benchmark (Jetson consistently fastest), energy efficiency review (YOLO 2-3x more energy-efficient than RT-DETR).
- **Industrial pipelines:** DeepStream SDK (multi-stream, PVA offloading), real-time LDM generation (YOLOv4 + DeepSORT on Jetson).

**Speed vs. accuracy trade-offs:** INT8 quantization provides 2x speedup with 1-3% detection mAP drop. Thermal throttling reduces sustained FPS by 10-20%. Keyframe-only detection reduces compute but introduces latency. No paper measures quantization impact on tracking metrics (HOTA, IDSW) -- only detection mAP.

### Theme 3: XAI Approaches for Vision (13 papers)

**Post-hoc spatial methods:**
- Grad-CAM (ICCV 2017, 14K+ citations): gradient-weighted heatmaps for CNN classification. Explains "where" a detector looks, not "why" a match was made.
- SHAP (NeurIPS 2017): game-theoretic feature attribution. Strong theory but computationally infeasible for structured decisions like bipartite matching.
- LIME (KDD 2016): perturbation-based local linear approximation. Fundamentally inapplicable to combinatorial assignment (Hungarian is non-differentiable).

**Concept-based methods:**
- Concept Bottleneck Models (ICML 2020): structurally faithful (concepts ARE the intermediate representation). Closest philosophical alignment with AuditTrack but requires concept annotations and targets classification.
- TCAV (ICML 2018): concept activation vectors with statistical testing. Cannot handle relational/combinatorial decisions.
- CRAFT (CVPR 2023): recursive concept discovery via NMF + Sobol indices. Single-image classification only.

**Transformer-specific:**
- Chefer et al. (CVPR 2021, ICCV 2021): relevance propagation for ViTs and encoder-decoder transformers (DETR). Explains detection queries but not downstream association.
- Attention Rollout / Flow (ACL 2020): information flow through transformer layers. Explains feature computation, not matching logic.

**Evaluation:**
- Sanity Checks (NeurIPS 2018): Guided Backprop and Guided Grad-CAM fail basic diagnostic tests. Raises the bar for valid explanations.
- F-Fidelity (2024): robust faithfulness evaluation framework. Exposes fragilities in existing metrics.
- ViT XAI survey (2024): minimal correlation among faithfulness metrics; no single method dominates.

**Tracking-specific:**
- ClarityTrack (Scientific Reports 2024/2025): environment-specific cost matching with rule-based hierarchical association. Most directly relevant prior work but provides environment-level transparency, NOT per-assignment cost decomposition. No user studies or faithfulness metrics.

### Theme 4: Failure Analysis Tools (12 papers)

**Detection-level:**
- TIDE (ECCV 2020): 6-category detection error taxonomy with additive mAP loss decomposition. Clean, interpretable, widely adopted. Stops at single-frame detection.
- Stochastic detection analysis (CVPR 2019): links detection uncertainty to failure modes for 6D pose.

**Slice-level:**
- Domino (ICLR 2023): discovers coherent error slices via CLIP embeddings. Automated but semantic (not causal).
- Slice Discovery via hypothesis testing (NeurIPS 2022): statistical framework for identifying underperforming subgroups.

**Training-data-level:**
- Influence Functions (ICML 2017): per-sample attribution to training data. Not applicable to non-differentiable pipeline components (Hungarian, KF).

**Tracking-metric-level:**
- HOTA (IJCV 2021): decomposes tracking into DetA x AssA. Metric-level, not decision-level.
- TrackEval: counts IDSW, Frag, FP, FN per sequence. Reports "how many" but not "why."
- MOTChallenge analysis (IJCV 2021): identifies occlusion, density, and camera motion as dominant failure drivers across 100+ submissions. Per-sequence, not per-decision.

**MLOps monitoring:**
- WhyLogs: lightweight statistical profiling (~1ms/batch). Distribution-level, not decision-level.
- Evidently AI: structured test suites for drift and performance. Batch inference on tabular data.
- Model Assertions (MLSys 2020): runtime predicates for video analytics ("car should not teleport"). Binary pass/fail, no root-cause diagnosis.

**Conceptual:**
- Miller (AI 2019): contrastive explanations from social science ("why P rather than Q?"). Directly implemented by AuditTrack's decision margin and second-best candidate logging.

### Theme 5: Association Cost Structures (12 papers)

**SORT family evolution:**
- SORT (ICIP 2016): IoU only. KF covariance computed but unused in cost.
- DeepSORT (ICIP 2017): lambda * motion + (1-lambda) * appearance. Mahalanobis gating. Individual terms NOT logged.
- ByteTrack (ECCV 2022): IoU only, two-stage by confidence routing. Routing decision NOT logged.
- OC-SORT (CVPR 2023): IoU + velocity gate. OCR trigger NOT logged.
- BoT-SORT (2022): alpha * IoU + (1-alpha) * appearance + CMC. Per-decision terms NOT logged.
- StrongSORT (TMM 2023): motion + appearance with NSA KF (confidence -> noise scaling). NOT logged.
- Hybrid-SORT (AAAI 2024): adaptive weighting of IoU + appearance + weak cues (height, confidence). NOT logged.

**Probabilistic methods:**
- JPDA (1983/1988): full Bayesian association probabilities. Inherently interpretable but exponentially expensive. Unscalable to dense MOT.
- MHT (1979/2015): hypothesis trees with accumulated log-likelihoods. Each hypothesis is an explicit "what if." Unscalable.

**Joint/learned methods:**
- FairMOT (IJCV 2021): joint CenterNet detection + ReID. Single forward pass, but entangled objectives prevent component-level attribution.
- TrackFormer (CVPR 2022): attention-based implicit association. No explicit cost matrix. Per-decision auditing impossible by design.

**3D tracking:**
- AB3DMOT (2020): Mahalanobis with full KF covariance for 3D IoU/GIoU. Proper uncertainty usage but not decomposed or logged.

### Theme 6: Compression/Deployment Pipeline (11 papers)

**Knowledge distillation:**
- Hinton et al. (2015): foundational soft-target KD. Ensemble -> single model.
- FitNets (ICLR 2015): intermediate feature hints. Up to 10x parameter reduction.
- CRD (ICLR 2020): contrastive KD preserving structural relationships. +1-3% over vanilla KD.
- Chen et al. (NeurIPS 2017): detection-specific KD with weighted cross-entropy and teacher-bounded regression.
- CrossKD (CVPR 2024): cross-head prediction mimicking for detection. +3.5 AP with no inference overhead. SOTA detection KD.
- PointDistiller (CVPR 2023): structured 3D KD. 4x compression, exceeds teacher.

**NAS:**
- LightTrack (CVPR 2021): one-shot NAS for SOT. 13x fewer params, 38x fewer FLOPs, 12x faster on mobile.

**Quantization:**
- YOLOv6+ (2025): architecture optimized for INT8 quantization friendliness. Regression normalization for detection head.

**Pruning:**
- RGP (iScience 2024): rigorous gradation pruning using Taylor approximation. Iterative reassessment prevents over-pruning.

**Deployment runtime:**
- TensorRT (NVIDIA 2024): FP16/INT8 with calibration. 2-4x (FP16), 3-6x (INT8) speedup. <1% loss with proper calibration.
- TensorRT Model Optimizer (NVIDIA 2024): unified QAT + pruning + sparsity. 4-8x combined speedup.

---

## 2. Key Findings (Cross-Domain Insights)

### Finding 1: All SORT-family trackers compute multi-component costs but never expose them

Every modern SORT-family tracker (DeepSORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, Hybrid-SORT) internally computes association cost as a weighted combination of motion, appearance, and auxiliary terms. In every case, these per-term values are computed, fed to the Hungarian solver, and then discarded. No tracker retains the per-decision cost breakdown.

**Evidence:** Domain F survey (Papers F1-F6, F9-F10) documents the cost structure of 10 trackers. All use multi-component costs; none log them. The comparative table in Domain F Section 3 shows "None" under the "Logging" column for every SORT-family tracker.

### Finding 2: XAI for tracking is entirely post-hoc -- no structural explanations exist

The entire XAI-for-vision literature (Grad-CAM, SHAP, LIME, TCAV, CRAFT, attention-based methods) provides post-hoc explanations of perception (what image regions matter for a classification/detection). No method provides structural explanations of the association decision (why detection X was matched to track Y).

**Evidence:** Domain C survey (Papers 1-11) documents 11 XAI methods. All target classification or detection. None address bipartite matching or data association. ClarityTrack (Paper C12) is the closest, providing environment-level parameter transparency, but not per-assignment decomposition.

**Exception:** Concept Bottleneck Models (ICML 2020) share AuditTrack's philosophy (the explanation IS the computation), but they target classification and require concept annotations.

### Finding 3: TIDE decomposes detection errors but association errors remain a black box

TIDE (ECCV 2020) provides a clean 6-category taxonomy for detection errors with additive mAP loss decomposition. This is the methodological precedent for AuditTrack. However, TIDE operates on single-frame detection outputs and has no notion of temporal association. HOTA separates DetA from AssA at the metric level but cannot classify individual association errors by root cause. TrackEval counts IDSW and fragmentations but does not classify them.

**Evidence:** Domain E survey (Papers E1, E5, E11, E12). TIDE decomposes detection errors; HOTA decomposes metrics; TrackEval counts errors. None classify association errors by cause.

### Finding 4: Edge MOT papers optimize for speed but never address auditability

14 papers on edge/efficient MOT (Domain B) focus exclusively on the speed-accuracy trade-off. Optimization strategies include lightweight architectures, NAS, channel pruning, TensorRT quantization, frame skipping, and multi-stream batching. Not a single paper considers whether the edge-deployed tracker's decisions can be inspected, explained, or debugged.

**Evidence:** Domain B gap analysis table shows "No" for every edge MOT paper under "Per-decision cost decomposition," "Failure attribution on edge," and "Decision audit trail at edge speeds."

### Finding 5: No existing work combines edge deployment + XAI + failure attribution for tracking

Across all 6 domains and ~75 papers, no single system provides:
1. Real-time MOT on edge hardware (>25 FPS on Jetson)
2. Per-decision cost decomposition (structural XAI)
3. Root-cause failure attribution (11-category taxonomy)
4. Quantitative faithfulness evaluation for association explanations

These capabilities exist in isolation (ByteTrack for edge MOT, TIDE for failure analysis, Concept Bottleneck Models for structural XAI) but have never been integrated into a single system for tracking.

---

## 3. Contradictions

### Contradiction 1: DomainBed vs. MOT generalization claims
DomainBed (ICLR 2021) shows that domain generalization algorithms do not clearly outperform ERM under fair comparison for classification. Yet MOT papers (GeneralTrack, MASA, IP-MOT) report substantial cross-domain gains. This may be because MOT's multi-task structure (detection + association) creates more room for targeted improvements than single-task classification, or because MOT generalization papers have not yet undergone DomainBed-style rigorous evaluation.

### Contradiction 2: Attention as explanation
Chefer et al. (CVPR 2021, ICCV 2021) propose attention-based explanations for transformers, while Abnar & Zuidema (ACL 2020) show that raw attention in deep transformers is misleading (Attention Rollout needed). Meanwhile, Adebayo et al. (NeurIPS 2018) show that Guided Grad-CAM fails basic sanity checks. The ViT XAI survey (2024) finds minimal correlation among faithfulness metrics. The field lacks consensus on whether any post-hoc vision explanation method is genuinely faithful.

### Contradiction 3: Joint vs. modular architectures
FairMOT argues that joint detection+ReID is better (avoids anchor-feature misalignment), while the entire SORT family demonstrates that modular (separate detection + association) architectures achieve top performance. StrongSORT explicitly shows that upgrading modular components systematically achieves state-of-the-art. AuditTrack's modularity is a deliberate design choice enabling per-component attribution, aligning with the SORT-family evidence.

### Contradiction 4: Pruning aggressiveness
Channel pruning paper (Domain B, Paper 5) removes 70% of parameters while "maintaining high accuracy," yet YOLOv6+ (Domain D, Paper 8) shows that even moderate INT8 quantization requires architecture-specific fixes (regression normalization) to avoid detection head degradation. This suggests that compression tolerance is highly architecture- and task-dependent; claims of accuracy maintenance should be scrutinized per-pipeline-component.

---

## 4. Research Gaps (The Core Argument for AuditTrack)

### Gap 1: Per-decision cost decomposition for MOT association
**Current state:** Every SORT-family tracker computes multi-component costs internally but discards per-term values after assignment.
**AuditTrack's contribution:** CostDecomposition record logging iou_cost, appearance_cost, confidence_cost, weights, final_cost, dominant_term, and decision_margin for every candidate pair.

### Gap 2: Association failure attribution with root-cause taxonomy
**Current state:** TIDE provides detection error taxonomy (6 categories). HOTA separates DetA/AssA at the metric level. TrackEval counts IDSW/Frag. No tool classifies individual association errors by cause.
**AuditTrack's contribution:** 11-category taxonomy (4 IDSW, 4 track loss, 3 false positive causes) with per-error attribution using audit trail evidence (cost terms, KF innovation, confidence, second-best candidate).

### Gap 3: Quantitative XAI evaluation for MOT association
**Current state:** Faithfulness evaluation exists for classification saliency (Sanity Checks, F-Fidelity) but not for MOT association explanations. ClarityTrack claims interpretability but provides no faithfulness metrics.
**AuditTrack's contribution:** Quantitative evaluation with ablation rate (>60%), ranking AUC (>0.65%), and consistency metrics, establishing the first faithfulness evaluation framework for MOT association explanations.

### Gap 4: Edge-deployed tracker with built-in auditability
**Current state:** Edge MOT papers (ByteTrack, DeepStream, EMO) achieve real-time tracking but provide no decision transparency. XAI methods are applied to server-side models, never to edge-deployed trackers.
**AuditTrack's contribution:** Compact audit logging at <1ms overhead per frame on Jetson Orin Nano, maintaining >25 FPS sustained with full auditability.

### Gap 5: End-to-end quantization impact on tracking (not just detection)
**Current state:** Benchmarking papers measure INT8 impact on detection mAP but not on tracking metrics (HOTA, IDSW, IDF1).
**AuditTrack's contribution:** End-to-end measurement of FP32 vs. FP16 vs. INT8 impact on tracking metrics, revealing whether detection mAP drops amplify or attenuate through the association pipeline.

---

## 5. AuditTrack Positioning Matrix

| Gap | Prior Work | What's Missing | AuditTrack's Solution |
|-----|-----------|----------------|----------------------|
| Per-decision cost decomposition | DeepSORT, BoT-SORT, Hybrid-SORT compute multi-component costs internally | Per-term values discarded after Hungarian solver; no logging | CostDecomposition record: iou_cost, appearance_cost, confidence_cost, weights, dominant_term, decision_margin per candidate pair |
| Association failure attribution | TIDE (detection, 6 categories), HOTA (metric-level DetA/AssA), TrackEval (counts IDSW/Frag) | No root-cause classification for individual association errors | 11-category taxonomy: 4 IDSW causes, 4 track loss causes, 3 FP causes; per-error attribution from audit trail |
| Quantitative XAI for MOT | Sanity Checks, F-Fidelity for classification saliency; ClarityTrack for MOT (no metrics) | No faithfulness evaluation framework for association explanations | Ablation rate >60%, ranking AUC >0.65, consistency metrics; first quantitative XAI eval for MOT association |
| Edge auditability | ByteTrack, DeepStream, EMO achieve real-time edge MOT | No edge tracker provides decision explanations or failure diagnosis | Compact logging <1ms/frame on Jetson Orin Nano; >25 FPS sustained with audit trail |
| Structural XAI for matching | Grad-CAM/SHAP/LIME for perception; Concept Bottleneck for classification | All post-hoc or architecture-specific; none for combinatorial assignment | Cost decomposition IS the decision input; faithfulness by construction, not approximation |
| Quantization impact on tracking | YOLOv8 benchmarks measure INT8 mAP drop | No measurement of INT8 impact on HOTA, IDSW, IDF1 | End-to-end FP32/FP16/INT8 tracking metric comparison |
| Contrastive decision explanations | Miller (AI 2019) advocates "why P not Q?" | No tracker implements contrastive explanations | Decision margin + second-best candidate: "Track 5 matched Det 9 (cost 0.187) not Det 12 (cost 0.195)" |
| MLOps for tracking | WhyLogs, Evidently for tabular; Model Assertions for video | Distribution-level monitoring; no per-decision tracking audit | Per-frame JSONL audit trail with cost decomposition, failure attribution, and aggregate diagnostics |

---

*Synthesis complete. 6 domains, ~75 papers, 5 gaps, 8 positioning entries.*
