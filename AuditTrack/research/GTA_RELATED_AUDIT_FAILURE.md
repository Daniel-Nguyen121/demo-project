# GTA_RELATED_AUDIT_FAILURE: Domain E -- Failure Analysis and Auditing in ML Systems

**Document type:** Related work survey (Domain E)
**Scope:** Failure attribution, error analysis, model auditing, MLOps observability, and failure mode analysis for vision and tracking systems
**Last updated:** 2026-04-22

---

## 1. Overview

AuditTrack's Failure Attribution Module classifies every tracking error into one of 11 root-cause categories using rule-based post-hoc analysis over the audit trail. This survey covers prior work on failure analysis, error diagnosis, and audit logging in ML systems -- from slice-level error discovery to production monitoring -- to position AuditTrack's contribution within the landscape.

---

## 2. Paper Summaries

---

### Paper E1: TIDE -- A General Toolbox for Identifying Object Detection Errors

**Citation:** D. Bolya, S. Foley, J. Hays, and J. Hoffman, "TIDE: A General Toolbox for Identifying Object Detection Errors," *ECCV*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Object detection (not tracking) |
| **Method** | Rule-based taxonomy: 6 error types (classification, localization, both, duplicate, background, missed) |
| **Attribution granularity** | Per-detection error classification; aggregated per-model summary |
| **Evaluation** | Applied to COCO and LVIS; compared error profiles of Faster R-CNN, RetinaNet, DETR, etc. |
| **Key contribution** | Decomposes mAP loss into additive contributions from each error type, enabling principled comparison of detector failure modes |

**Strengths:**
- Clean, interpretable decomposition of detection errors into orthogonal categories.
- Additive structure: contributions of each error type sum to the total mAP loss.
- Publicly available toolbox; widely adopted for detector diagnostics.

**Weaknesses:**
- Restricted to single-frame detection; does not address temporal association errors (ID switches, track fragmentation).
- Cannot attribute errors to specific pipeline components (motion model, cost function, threshold).
- No per-decision cost-level explanation -- operates only on final outputs.

**Relevance to GTA_Track:** TIDE is the closest methodological precedent for AuditTrack's failure attribution. AuditTrack extends the decomposition idea from detection to tracking association, adding 11 categories that cover IDSW, track loss, and false positive subtypes. TIDE's additive error decomposition inspires AuditTrack's goal of summing failure contributions per category.

---

### Paper E2: Domino -- Discovering Systematic Errors with Cross-Modal Embeddings

**Citation:** S. Eyuboglu, M. Varma, K. Saab, J.-B. Delbrouck, C. Lee-Messer, J. Dunnmon, J. Zou, and C. Re, "Domino: Discovering Systematic Errors with Cross-Modal Embeddings," *ICLR*, 2023.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Image classification, NLP, medical imaging |
| **Method** | Learned: trains a mixture model over CLIP embeddings of misclassified examples to discover coherent error slices |
| **Attribution granularity** | Per-slice (groups of semantically similar failures) |
| **Evaluation** | Discovered known and novel failure slices on CelebA, Waterbirds, CIFAR-10, and chest X-ray datasets; validated against human-annotated slices |
| **Key contribution** | Automated discovery of coherent failure clusters without requiring predefined error categories |

**Strengths:**
- Discovers failure patterns that human annotators miss.
- Works across modalities via CLIP embedding space.
- Does not require predefined failure taxonomy.

**Weaknesses:**
- Requires a large embedding model (CLIP) as a dependency.
- Slices are semantically described but not causally attributed to pipeline components.
- Not designed for sequential/temporal data like video tracking.

**Relevance to GTA_Track:** Domino demonstrates the value of structured failure analysis beyond aggregate metrics. AuditTrack differs fundamentally: instead of discovering slices post-hoc from embeddings, it uses the audit trail's causal structure (cost terms, thresholds, KF innovations) to deterministically classify each error. AuditTrack's taxonomy is predefined and mechanistically grounded, while Domino's is emergent and semantic.

---

### Paper E3: Slice Discovery via Hypothesis Testing

**Citation:** S. Eyuboglu, M. Varma, K. Saab, J. Dunnmon, C. Re, and J. Zou, "No Subclass Left Behind: Fine-Grained Robustness in Coarse-Grained Classification Problems," *NeurIPS*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Image classification |
| **Method** | Statistical: hypothesis testing on embedding clusters to identify underperforming subgroups |
| **Attribution granularity** | Per-subclass / per-slice |
| **Evaluation** | Evaluated on Waterbirds, CelebA, Living-17, Entity-30; demonstrated improved worst-group accuracy |
| **Key contribution** | Framing slice discovery as a statistical testing problem, controlling for multiple comparisons |

**Strengths:**
- Principled statistical framework avoids spurious slice discoveries.
- Identifies actionable subgroups where model underperforms.

**Weaknesses:**
- Classification-only; no extension to detection or tracking.
- Does not explain why a slice fails, only that it fails.

**Relevance to GTA_Track:** AuditTrack's failure attribution goes beyond slice identification. It not only identifies where errors occur (which sequence, which density bin) but also classifies why (detection miss, appearance ambiguity, motion surprise). The "why" comes from the mechanistic audit trail, not from embedding clustering.

---

### Paper E4: Understanding Black-box Predictions via Influence Functions

**Citation:** P. W. Koh and P. Liang, "Understanding Black-box Predictions via Influence Functions," *ICML*, 2017.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | General (classification, regression) |
| **Method** | Statistical/gradient-based: computes the influence of each training example on a test prediction using Hessian-vector products |
| **Attribution granularity** | Per-training-sample influence on per-test-sample prediction |
| **Evaluation** | Demonstrated on logistic regression, CNN classifiers; identified mislabeled training examples and explained misclassifications |
| **Key contribution** | Provides per-sample attribution of model behavior to training data |

**Strengths:**
- Theoretically grounded (robust statistics, influence curves).
- Can identify poisoned or mislabeled training examples.
- Provides fine-grained per-sample explanations.

**Weaknesses:**
- Computationally expensive for large models (requires Hessian approximation).
- Assumes convexity or near-convexity of the loss landscape.
- Not applicable to non-differentiable pipeline components (Hungarian assignment, Kalman filter).

**Relevance to GTA_Track:** Influence functions attribute failures to training data; AuditTrack attributes failures to runtime pipeline decisions. AuditTrack's approach is complementary and more directly actionable for a systems paper: the audit trail tells an operator which component (detector, motion model, cost threshold) caused a specific error, without requiring access to training data or gradients.

---

### Paper E5: HOTA -- A Higher Order Metric for Evaluating Multi-Object Tracking

**Citation:** J. Luiten, A. Osep, P. Dendorfer, P. Torr, A. Geiger, L. Leal-Taixe, and B. Leibe, "HOTA: A Higher Order Metric for Evaluating Multi-Object Tracking," *IJCV*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Multi-object tracking evaluation |
| **Method** | Statistical decomposition: HOTA = sqrt(DetA * AssA), further decomposed into localization, detection, and association sub-metrics |
| **Attribution granularity** | Per-metric-component; aggregate per-sequence |
| **Evaluation** | Re-evaluated all MOTChallenge results; showed that MOTA conflates detection and association quality |
| **Key contribution** | Cleanly decomposes tracking performance into detection accuracy and association accuracy |

**Strengths:**
- Orthogonal decomposition of detection vs. association quality.
- DetA and AssA independently quantify two distinct failure dimensions.
- Adopted as the standard metric for MOTChallenge and TAO.

**Weaknesses:**
- Decomposes at the metric level, not at the per-decision level.
- Cannot tell you why a specific ID switch happened (appearance? motion? threshold?).
- Does not provide actionable guidance beyond "improve detection" or "improve association."

**Relevance to GTA_Track:** HOTA's DetA/AssA decomposition is the metric-level analogue of AuditTrack's per-decision decomposition. HOTA tells you "association is the bottleneck" but not "association failed because appearance features were ambiguous for tracks 5 and 8 at frame 142." AuditTrack provides the finer-grained, per-decision attribution that HOTA cannot.

---

### Paper E6: Diagnosing Object Detectors with Structural Causal Models

**Citation:** M. Manhardt, A. Diaz-Ruiz, and F. Tombari, "Explaining the Ambiguity of Object Detection and 6D Pose Estimation Using Stochastic Analysis," *CVPR*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Object detection and 6D pose estimation |
| **Method** | Statistical: stochastic analysis of detection ambiguity using probabilistic outputs |
| **Attribution granularity** | Per-detection uncertainty analysis |
| **Evaluation** | Analyzed on LINEMOD and Occlusion datasets; demonstrated correlation between ambiguity and detection failures |
| **Key contribution** | Connects detection uncertainty to downstream failure modes |

**Strengths:**
- Explicitly models detection ambiguity rather than treating detections as point estimates.
- Links uncertainty to specific failure modes (symmetric objects, occlusion).

**Weaknesses:**
- Focuses on 6D pose, which has different ambiguity structure than 2D tracking.
- Does not propagate uncertainty through the full tracking pipeline.

**Relevance to GTA_Track:** AuditTrack captures detection confidence as the C_conf cost term and logs it per-decision. When confidence drops cause errors, the failure attribution module classifies them as "confidence_drop." This is a simpler but operationally effective approach compared to full stochastic analysis.

---

### Paper E7: WhyLogs -- An Open-Source Library for Logging ML Data and Model Metrics

**Citation:** A. Galarneau et al., "WhyLogs: An Open Standard for Data Logging," WhyLabs, 2021. (Open-source library, technical report.)

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | General ML production monitoring |
| **Method** | Statistical profiling: computes lightweight statistical summaries (distributions, drift metrics) of model inputs and outputs |
| **Attribution granularity** | Per-feature distribution; aggregate per-batch |
| **Evaluation** | Deployed in production MLOps pipelines; benchmarked logging overhead |
| **Key contribution** | Lightweight, zero-config data profiling for ML pipelines with minimal runtime overhead |

**Strengths:**
- Extremely low overhead (~1ms per batch for statistical profiles).
- Detects distribution drift, data quality issues, and prediction anomalies.
- Open standard; integrates with major ML frameworks.

**Weaknesses:**
- Monitors distributions, not individual decisions.
- Cannot explain why a specific prediction failed.
- Designed for tabular/classification; not adapted for video tracking.

**Relevance to GTA_Track:** WhyLogs represents the MLOps approach to monitoring: track aggregate statistics and flag drift. AuditTrack's Audit Logger operates at a fundamentally different granularity -- per-decision cost breakdowns -- but shares the design goal of minimal runtime overhead. AuditTrack's compact logging mode (~0.5-1ms/frame) is comparable to WhyLogs' overhead.

---

### Paper E8: Evidently AI -- ML Model Monitoring and Testing

**Citation:** E. Samuylova et al., "Evidently: An Open-Source Framework for ML Model Monitoring," 2022. (Open-source framework, technical documentation.)

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Classification, regression, ranking models in production |
| **Method** | Rule-based + statistical: predefined test suites for data drift, prediction drift, data quality, model performance |
| **Attribution granularity** | Per-feature, per-class, per-segment |
| **Evaluation** | Adopted in production environments; provides dashboard-based monitoring |
| **Key contribution** | Structured test suites for model monitoring that go beyond aggregate accuracy |

**Strengths:**
- Comprehensive test suite approach: data quality, drift, performance, fairness.
- Interactive dashboards for root cause investigation.
- Supports segmented analysis (per-class, per-cohort).

**Weaknesses:**
- Designed for batch inference on tabular/structured data.
- No support for temporal/sequential models like trackers.
- Monitors aggregate performance degradation, not individual decision failures.

**Relevance to GTA_Track:** Evidently's philosophy of structured, testable monitoring aligns with AuditTrack's design. Both aim to make ML system behavior inspectable. AuditTrack adapts this philosophy to the specific domain of multi-object tracking, where "monitoring" means logging per-association cost decompositions and classifying per-error root causes.

---

### Paper E9: Deconstructing Distributions -- A Pointwise Framework for Error Analysis

**Citation:** T. Miller, "Explanation in Artificial Intelligence: Insights from the Social Sciences," *Artificial Intelligence*, 2019.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | General AI systems |
| **Method** | Conceptual framework: contrastive explanations (why event P rather than event Q?) |
| **Attribution granularity** | Per-decision contrastive |
| **Evaluation** | Survey of social science literature applied to AI explanation |
| **Key contribution** | Establishes that good explanations are contrastive, selected, and social -- not just feature-importance lists |

**Strengths:**
- Theoretically rigorous grounding from social science.
- Argues for contrastive explanations: "why this match and not that one?"
- Directly applicable to association decisions.

**Weaknesses:**
- Conceptual framework, not an implemented system.
- Does not provide specific methods for tracking or detection.

**Relevance to GTA_Track:** AuditTrack's decision margin and second-best candidate logging directly implement contrastive explanations: "Track 5 was matched to Detection 9 (cost 0.187) rather than Detection 12 (cost 0.195) because IoU cost was 0.03 lower." This is exactly the contrastive structure Miller advocates.

---

### Paper E10: Model Assertions for Monitoring and Improving ML Models

**Citation:** D. Kang, D. Raber, P. Bailis, and M. Zaharia, "Model Assertions for Monitoring and Improving ML Models," *MLSys*, 2020.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Video analytics pipelines (object detection, tracking) |
| **Method** | Rule-based runtime assertions: user-defined predicates that flag suspicious predictions (e.g., "a car should not teleport 500 pixels in one frame") |
| **Attribution granularity** | Per-prediction assertion violation |
| **Evaluation** | Applied to autonomous driving and video surveillance; detected label errors and model failures |
| **Key contribution** | Runtime assertion framework for ML predictions, analogous to software engineering assertions |

**Strengths:**
- Directly applicable to tracking and detection pipelines.
- Low runtime overhead for simple assertions.
- Catches obvious failures (teleporting objects, impossible speeds).

**Weaknesses:**
- Assertions must be manually defined; no automated failure discovery.
- Binary (pass/fail) rather than graded attribution.
- Cannot explain why a failure occurred, only that an assertion was violated.

**Relevance to GTA_Track:** Model assertions are a coarse precursor to AuditTrack's failure attribution. AuditTrack's 11-category taxonomy can be viewed as a set of "soft assertions" with causal attribution: instead of just flagging "this track teleported," AuditTrack diagnoses "this was a motion_surprise failure because the KF innovation norm exceeded 3x the covariance." The audit trail provides the evidence behind each assertion.

---

### Paper E11: Automated Error Analysis in Multi-Object Tracking

**Citation:** J. Luiten, A. Osep, P. Dendorfer, P. Torr, A. Geiger, L. Leal-Taixe, and B. Leibe, "TrackEval: Evaluation Code for Multi-Object Tracking Benchmarks," 2020. (Open-source evaluation toolkit.)

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Multi-object tracking |
| **Method** | Rule-based metric computation: HOTA, MOTA, IDF1, ID switches, fragmentations |
| **Attribution granularity** | Per-sequence aggregate; per-identity (AssA computed per GT track) |
| **Evaluation** | Standard evaluation toolkit for MOTChallenge, TAO, KITTI |
| **Key contribution** | Unified evaluation framework with per-identity association quality |

**Strengths:**
- Per-identity AssA allows identifying which GT tracks are poorly tracked.
- Standardized; ensures reproducibility across papers.
- Computes comprehensive error statistics (IDSW, Frag, FP, FN counts).

**Weaknesses:**
- Counts errors but does not classify them by root cause.
- Cannot distinguish between an ID switch caused by appearance ambiguity vs. one caused by occlusion.
- No connection to internal pipeline state (cost matrix, thresholds).

**Relevance to GTA_Track:** TrackEval is the evaluation layer that AuditTrack builds upon. TrackEval counts ID switches; AuditTrack's Failure Attribution Module classifies each ID switch into one of 11 root causes by cross-referencing the error event with the audit trail. TrackEval answers "how many errors?" while AuditTrack answers "why each error?"

---

### Paper E12: Failure Modes and Error Analysis for Object Detection in Autonomous Driving

**Citation:** P. Dendorfer, A. Osep, A. Milan, K. Schindler, D. Cremers, I. Reid, S. Roth, and L. Leal-Taixe, "MOTChallenge: A Benchmark for Single-Camera Multiple Target Tracking," *IJCV*, 2021.

| Dimension | Detail |
|-----------|--------|
| **Failure analysis target** | Multi-object tracking benchmarks |
| **Method** | Statistical: analysis of common failure patterns across MOTChallenge submissions (occlusion-driven failures, dense-scene failures) |
| **Attribution granularity** | Per-sequence, per-scenario |
| **Evaluation** | Aggregated analysis across 100+ tracker submissions on MOT15/16/17/20 |
| **Key contribution** | Identified systematic failure patterns: dense crowds, camera motion, and occlusion are the dominant sources of tracking errors across all methods |

**Strengths:**
- Large-scale empirical analysis across many trackers.
- Identifies benchmark-level failure patterns (not just per-model).
- Provides sequence-level difficulty characterization.

**Weaknesses:**
- Analysis is at the benchmark level, not per-decision.
- Does not provide per-tracker failure decomposition.
- Cannot attribute failures to specific pipeline components.

**Relevance to GTA_Track:** MOTChallenge's empirical analysis shows that occlusion, density, and camera motion are the dominant failure drivers. AuditTrack's 11-category taxonomy is designed to capture these exact patterns at per-decision granularity: `prolonged_occlusion`, `track_crossing` (density), and `motion_surprise` (camera motion) are direct categories.

---

## 3. Comparative Summary

| Paper | Target | Method | Granularity | Temporal | Per-Decision | Causal |
|-------|--------|--------|-------------|----------|-------------|--------|
| TIDE (E1) | Detection | Rule-based | Per-detection | No | No | Partial |
| Domino (E2) | Classification | Learned | Per-slice | No | No | No |
| Slice Discovery (E3) | Classification | Statistical | Per-subclass | No | No | No |
| Influence Functions (E4) | General | Gradient-based | Per-sample | No | No | Partial |
| HOTA (E5) | Tracking | Statistical | Per-metric | Partial | No | No |
| Stochastic Detection (E6) | Detection/Pose | Statistical | Per-detection | No | No | Partial |
| WhyLogs (E7) | General ML | Statistical | Per-feature dist. | No | No | No |
| Evidently (E8) | General ML | Rule+Statistical | Per-segment | No | No | No |
| Miller XAI (E9) | General AI | Conceptual | Per-decision | N/A | Yes (theory) | Yes (theory) |
| Model Assertions (E10) | Video analytics | Rule-based | Per-prediction | Partial | Binary only | No |
| TrackEval (E11) | Tracking | Rule-based | Per-identity | Yes | No | No |
| MOTChallenge (E12) | Tracking | Statistical | Per-sequence | Yes | No | No |

---

## 4. Gap Analysis

### What exists

1. **Detection error decomposition:** TIDE provides a clean 6-category taxonomy for detection errors with additive mAP loss attribution. However, it operates on single-frame detection outputs and has no notion of temporal association.

2. **Slice-level failure discovery:** Domino and related work can discover coherent failure groups in classification, but these methods are not designed for sequential multi-object tracking and cannot attribute errors to specific pipeline components.

3. **Metric-level tracking decomposition:** HOTA decomposes tracking quality into DetA and AssA, clearly separating detection failures from association failures. But this decomposition is at the metric level: it cannot tell you that a specific ID switch at frame 142 was caused by appearance ambiguity between tracks 5 and 8.

4. **MLOps monitoring:** WhyLogs, Evidently, and similar tools provide distribution-level monitoring for production ML. They detect drift and degradation but do not provide per-decision explanations for video tracking systems.

5. **Tracking evaluation tools:** TrackEval counts ID switches, fragmentations, FP, and FN per sequence. It reports how many errors, but not why each error occurred.

### What is missing

**No existing tool provides per-decision association failure attribution with a root-cause taxonomy for multi-object tracking.**

Specifically:
- TIDE decomposes detection errors but not tracking association errors.
- HOTA decomposes metrics but not individual decisions.
- TrackEval counts errors but does not classify them by cause.
- Domino discovers error slices but is not applicable to temporal association.
- MLOps tools monitor aggregate statistics but not per-frame tracking decisions.
- Model Assertions flag violations but do not diagnose root causes.

### How AuditTrack fills the gap

AuditTrack's Failure Attribution Module provides:

1. **11-category root-cause taxonomy** covering three error types:
   - ID switch causes (4 categories): appearance_ambiguity, track_crossing, detector_noise, threshold_mismatch
   - Track loss causes (4 categories): detection_miss, prolonged_occlusion, scene_exit, confidence_drop
   - False positive causes (3 categories): detector_hallucination, double_detection, background_confusion

2. **Per-decision attribution:** Each error is classified individually by cross-referencing the error event with the audit trail (cost decomposition, KF innovation, detection confidence, second-best candidate).

3. **Mechanistic grounding:** Attribution rules are based on pipeline internals (cost terms, thresholds, covariance), not on post-hoc embedding analysis. This makes the attribution causally connected to the pipeline's actual decision process.

4. **Actionable diagnostics:** The failure distribution directly indicates which component to improve (e.g., "47% of errors are detection_miss -- improve detector recall" or "23% are appearance_ambiguity -- improve ReID features").

This fills a clear gap between metric-level decomposition (HOTA) and per-sample error analysis (TIDE/Domino), bringing structured failure attribution to the multi-object tracking domain for the first time.

---

*End of Domain E survey.*
