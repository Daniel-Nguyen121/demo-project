# GTA_RELATED_WORK_BLUEPRINT: LaTeX Related Work Section Design

**Date:** 2026-04-22
**Purpose:** Exact structure, key citations, transitions, and narrative flow for the Related Work section of the AuditTrack paper.

---

## Narrative Flow

The related work builds a four-stage argument:

1. **Tracking is effective** -- SORT-family trackers achieve strong performance across domains.
2. **But opaque** -- every tracker computes multi-component costs internally but never exposes them.
3. **Existing XAI doesn't help** -- all XAI methods target perception (detection), not association (matching).
4. **Existing error analysis stops at detection** -- TIDE decomposes detection errors; nothing decomposes association errors.
5. **AuditTrack fills the gap** -- structural cost decomposition + failure attribution + edge deployment + quantitative evaluation.

Each subsection ends with a transition that narrows the remaining gap, funneling the reader toward AuditTrack's contribution.

---

## Section 2.1: Multi-Object Tracking and Generalization

### Purpose
Establish that MOT is a mature field with powerful trackers, but that all operate as black boxes at the association level.

### Key Papers to Cite

**SORT family evolution (establish the paradigm):**
- SORT [Bewley et al., ICIP 2016] -- IoU + KF + Hungarian. The minimal viable tracker.
- DeepSORT [Wojke et al., ICIP 2017] -- Added deep appearance (ReID). Multi-component cost: lambda * motion + (1-lambda) * appearance.
- ByteTrack [Zhang et al., ECCV 2022] -- Two-stage association recovering low-confidence detections. IoU-only but with confidence routing.
- OC-SORT [Cao et al., CVPR 2023] -- Observation-centric correction for KF drift under occlusion. Velocity consistency gate.
- BoT-SORT [Aharon et al., 2022] -- IoU + appearance + camera motion compensation. Multi-cue cost.
- StrongSORT [Du et al., TMM 2023] -- NSA Kalman filter linking confidence to uncertainty. Enhanced DeepSORT.
- Hybrid-SORT [Yang et al., AAAI 2024] -- Adaptive weighting of IoU + appearance + weak cues (height, confidence).

**Generalization approaches (show breadth, then expose the gap):**
- GeneralTrack [Qin et al., CVPR 2024] -- Single model across five benchmarks. Scenario-attribute-driven cue selection.
- MASA [Li et al., CVPR 2024 Highlight] -- Zero-shot universal matching via SAM.
- IP-MOT [Luo et al., 2024] -- Vision-language prompts for cross-domain MOT.
- UniTrack [Wang et al., NeurIPS 2021] -- Shared appearance model across five tracking tasks.
- DomainBed [Gulrajani & Lopez-Paz, ICLR 2021] -- ERM is competitive with DG algorithms.

**Domain adaptation:**
- DAUMOT [Xu et al., INRIA 2023] -- Unsupervised adaptation via pseudo-labeling + adversarial alignment.
- SIA_Track [Chiu et al., 2022] -- Bag of tricks for synthetic-to-real transfer. 1st place BMTT 2022.
- DCTrack [Electronics 2025] -- DA-BIN + ground-plane CMC.

**Challenging benchmarks:**
- SportsMOT [Cui et al., ICCV 2023] -- Fast motion + similar appearance stress-tests.
- LTrack [Wang et al., CVPR 2024] -- Low-light degradation benchmark.

### Transition to Section 2.2
> "Despite remarkable progress in tracking accuracy and generalization, a fundamental limitation persists: when a tracker fails -- whether under domain shift, occlusion, or challenging motion -- no existing system can explain *why* the association decision went wrong. The tracker produces an ID switch, but the root cause (appearance ambiguity? motion surprise? detection miss?) remains hidden inside an opaque cost computation. This motivates examining whether explainable AI methods can address this opacity."

### Connection to AuditTrack
- All SORT-family trackers compute multi-component costs but discard per-term values after the Hungarian solver.
- Generalization methods improve aggregate metrics but provide no per-decision failure diagnosis.
- AuditTrack retains and logs the cost decomposition that every tracker already computes but throws away.

---

## Section 2.2: Explainability in Visual Tracking

### Purpose
Show that existing XAI methods explain perception (detection) but not association (matching). Establish that structural explanations are superior to post-hoc ones, and that no structural explanation exists for MOT association.

### Key Papers to Cite

**Post-hoc spatial methods (show these don't apply to association):**
- Grad-CAM [Selvaraju et al., ICCV 2017] -- Gradient-weighted spatial heatmaps. Explains "where" a detector looks. Cannot explain "why detection X was matched to track Y."
- SHAP [Lundberg & Lee, NeurIPS 2017] -- Game-theoretic feature attribution. Strong theory but designed for scalar predictions, not bipartite matching.
- LIME [Ribeiro et al., KDD 2016] -- Perturbation-based local linear approximation. Inapplicable to combinatorial assignment (Hungarian is non-differentiable).

**Concept-based methods (show philosophical alignment but domain mismatch):**
- Concept Bottleneck Models [Koh et al., ICML 2020] -- Structurally faithful: concepts ARE the intermediate representation. Key philosophical precedent for AuditTrack. But targets classification with concept annotations.
- TCAV [Kim et al., ICML 2018] -- Concept activation vectors. Cannot handle relational/combinatorial decisions.
- CRAFT [Fel et al., CVPR 2023] -- Recursive concept discovery. Single-image classification only.

**Transformer-specific (show these explain features, not matching):**
- Chefer et al. [CVPR 2021] -- Relevance propagation for ViTs.
- Chefer et al. [ICCV 2021] -- Extended to DETR encoder-decoder. Closest to explaining detection in tracking pipeline, but not the association step.
- Attention Rollout [Abnar & Zuidema, ACL 2020] -- Information flow approximation. Explains feature computation, not matching logic.

**XAI evaluation (show the evaluation gap):**
- Sanity Checks [Adebayo et al., NeurIPS 2018] -- Guided Backprop and Guided Grad-CAM fail basic diagnostic tests.
- F-Fidelity [Karimi et al., 2024] -- Robust faithfulness evaluation framework. Classification saliency only.
- ViT XAI survey [Kashefi et al., Electronics 2024] -- Minimal correlation among faithfulness metrics.

**Tracking-specific XAI (closest prior work):**
- ClarityTrack [Scientific Reports 2024/2025] -- Environment-specific cost matching with rule-based hierarchical association. Most directly relevant prior work. Provides environment-level parameter transparency but NOT per-assignment cost decomposition. No faithfulness evaluation.

### Transition to Section 2.3
> "Since existing XAI methods cannot explain tracking association decisions, and ClarityTrack provides only environment-level transparency, a gap remains: no tracker offers per-decision structural explanations that are faithful by construction. Before addressing this gap, we consider whether it can be bridged through efficient deployment -- perhaps edge constraints naturally simplify the tracking pipeline enough to make decisions interpretable."

### Connection to AuditTrack
- AuditTrack's cost decomposition is analogous to Concept Bottleneck Models (the explanation IS the computation) but for matching rather than classification, without concept annotations.
- AuditTrack's faithfulness is guaranteed by construction: the decomposed costs ARE the inputs to the Hungarian solver.
- AuditTrack provides the first quantitative faithfulness evaluation for MOT association explanations.

---

## Section 2.3: Edge Deployment for Tracking

### Purpose
Show that edge MOT is mature but that no edge tracker provides auditability. Establish the specific deployment constraints AuditTrack operates under.

### Key Papers to Cite

**Edge MOT systems:**
- ByteTrack [Zhang et al., ECCV 2022] -- 20-25 FPS on Jetson Orin Nano with TensorRT INT8. Base framework for AuditTrack.
- DeepStream SDK [NVIDIA 2023-2024] -- Industrial multi-stream edge MOT. NvSORT, NvDeepSORT, NvDCF. Proprietary; no custom audit logging.
- EMO [Georgia Tech, 2023] -- Edge-specific optimizations (window, similarity, frame-skip). Heuristic shortcuts, not principled compression.
- Channel pruning [2024] -- DepGraph-based pruning of JDE networks. 70% parameter reduction on Orin Nano.

**Lightweight architectures:**
- LightTrack [Yan et al., CVPR 2021] -- NAS for SOT. 12x faster on Snapdragon 845 but SOT only.
- MobileTrack [JVCI 2024] -- 33+ FPS on Jetson TX2. SOT only.
- MobileNet-JDE [Multimedia Tools 2022] -- 13 FPS on embedded. Below real-time.
- Polarmask-Tracker [IEEE 2021] -- Polar mask for vehicular edge MOTS.

**Deployment benchmarking:**
- YOLOv8 on Jetson [Computers 2025] -- Systematic INT8 benchmarks. YOLOv8n INT8 at 23ms on Orin Nano.
- Multi-device benchmark [Han et al., 2024] -- Jetson + RPi comparison. Jetson Orin Nano consistently fastest.
- Energy efficiency review [Scientific Reports 2026] -- YOLOv8 2-3x more energy-efficient than RT-DETR. Thermal throttling reduces FPS 10-20%.
- Real-time LDM generation [Electronics 2024] -- YOLOv4 + DeepSORT on Jetson for roadside deployment.

### Transition to Section 2.4
> "Edge deployment introduces stringent resource constraints that existing trackers handle through architectural simplification and hardware-specific optimization. However, even the most efficient edge tracker provides no mechanism for operators to inspect, verify, or debug its association decisions. In safety-critical deployments (autonomous driving, infrastructure monitoring), this opacity creates a trust deficit. This motivates examining failure analysis tools -- can existing error diagnosis methods fill the auditability gap?"

### Connection to AuditTrack
- AuditTrack achieves >25 FPS sustained on Jetson Orin Nano with YOLOv11-m INT8 + compact audit logging (<1ms overhead).
- First edge tracker to provide per-decision explanations.
- Comprehensive edge profiling: sustained FPS, thermal curves, power modes, per-component latency.
- Measures quantization impact on tracking metrics (HOTA, IDSW), not just detection mAP.

---

## Section 2.4: Failure Analysis and Operational Monitoring

### Purpose
Show that existing failure analysis decomposes detection errors (TIDE) but not association errors. MLOps tools monitor distributions but not per-decision tracking behavior. AuditTrack fills the gap with a 11-category taxonomy grounded in the audit trail.

### Key Papers to Cite

**Detection error decomposition:**
- TIDE [Bolya et al., ECCV 2020] -- 6-category detection error taxonomy with additive mAP loss decomposition. Methodological precedent for AuditTrack. Stops at detection.
- Stochastic detection analysis [Manhardt et al., CVPR 2019] -- Links detection uncertainty to failure modes.

**Tracking evaluation:**
- HOTA [Luiten et al., IJCV 2021] -- DetA x AssA decomposition. Metric-level, not decision-level.
- TrackEval [Luiten et al., 2020] -- Standardized evaluation toolkit. Counts errors but does not classify by cause.
- MOTChallenge analysis [Dendorfer et al., IJCV 2021] -- Identifies occlusion, density, camera motion as dominant failure drivers. Per-sequence, not per-decision.

**Slice-level failure discovery:**
- Domino [Eyuboglu et al., ICLR 2023] -- Automated error slice discovery via CLIP embeddings.
- Slice Discovery [Eyuboglu et al., NeurIPS 2022] -- Hypothesis testing for underperforming subgroups.

**MLOps monitoring:**
- WhyLogs [WhyLabs, 2021] -- Lightweight statistical profiling for ML pipelines. ~1ms/batch overhead.
- Evidently AI [Samuylova et al., 2022] -- Structured test suites for production monitoring.
- Model Assertions [Kang et al., MLSys 2020] -- Runtime predicates for video analytics. Binary pass/fail.

**Conceptual foundations:**
- Miller [AI 2019] -- Contrastive explanations ("why P not Q?"). AuditTrack's decision margin implements this.
- Influence Functions [Koh & Liang, ICML 2017] -- Per-training-sample attribution. Not applicable to non-differentiable components.

### Transition to AuditTrack (end of Related Work)
> "In summary, existing failure analysis tools decompose detection errors (TIDE) but not association errors, provide metric-level tracking decomposition (HOTA) but not per-decision attribution, and monitor aggregate distributions (WhyLogs, Evidently) but not individual tracking decisions. This leaves a critical gap: when a deployed tracker produces an ID switch, no existing tool can determine the root cause -- whether it was appearance ambiguity between specific tracks, motion surprise from non-linear movement, a detection miss, or a threshold mismatch. AuditTrack addresses this gap with an 11-category association failure taxonomy, grounded in the per-decision cost decomposition that forms its audit trail."

### Connection to AuditTrack
- AuditTrack extends TIDE's decomposition philosophy from detection to tracking association.
- 11-category taxonomy: 4 IDSW causes (appearance_ambiguity, track_crossing, detector_noise, threshold_mismatch), 4 track loss causes (detection_miss, prolonged_occlusion, scene_exit, confidence_drop), 3 FP causes (detector_hallucination, double_detection, background_confusion).
- Per-decision attribution using audit trail evidence (cost terms, KF innovation, detection confidence, second-best candidate).
- Actionable diagnostics: failure distributions directly indicate which component to improve.

---

## Section-by-Section Paper Count

| Section | Topic | Papers | Key Citations |
|---------|-------|--------|---------------|
| 2.1 | MOT & Generalization | ~20 | SORT, DeepSORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, Hybrid-SORT, GeneralTrack, MASA, DomainBed, SportsMOT |
| 2.2 | XAI for Tracking | ~13 | Grad-CAM, SHAP, LIME, CBM, TCAV, CRAFT, Chefer (x2), Sanity Checks, F-Fidelity, ClarityTrack |
| 2.3 | Edge Deployment | ~12 | ByteTrack, DeepStream, EMO, LightTrack, YOLOv8 bench, energy review, TensorRT |
| 2.4 | Failure Analysis | ~10 | TIDE, HOTA, TrackEval, MOTChallenge, Domino, WhyLogs, Evidently, Model Assertions, Miller |
| **Total** | | **~55** | Unique papers across sections (some cited in multiple) |

---

## Writing Guidelines

1. **Each subsection should be 0.75-1 page** in the final LaTeX paper (2-column format). Total Related Work: 3-4 pages.

2. **Citation density:** 5-8 citations per subsection paragraph. Group related citations rather than discussing each paper individually (except for the most relevant: ByteTrack, TIDE, ClarityTrack, Concept Bottleneck Models).

3. **Gap statement pattern:** Each subsection should end with a clear gap statement in the form: "However, [existing work] does not provide [capability]. AuditTrack addresses this by [specific mechanism]."

4. **Avoid overclaiming:** AuditTrack does NOT claim to improve tracking accuracy over ByteTrack/BoT-SORT. It claims to provide auditability, failure attribution, and quantitative XAI evaluation that no existing tracker offers. The framing is complementary, not competitive.

5. **Use active voice for gap statements:** "No existing tracker logs..." rather than "It has been observed that logging is not performed..."

---

*Blueprint complete. Ready for LaTeX drafting.*
