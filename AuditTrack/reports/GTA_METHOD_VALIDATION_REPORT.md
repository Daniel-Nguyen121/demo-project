# GTA_METHOD_VALIDATION_REPORT: AuditTrack Wave 1 Design Review

**Reviewer:** Method Validation Agent
**Date:** 2026-04-21
**Documents reviewed:** 5 (GTA_POSITIONING, GTA_METHOD_DESIGN, GTA_PIPELINE_SPEC, GTA_XAI_MECHANISM, GTA_EDGE_VARIANT)
**Independence checked against:** CSP_VERSION_STATE (v4), GMOT_VERSION_STATE (v4)

---

## TASK 1: Method Completeness Check

### Component Scoring (1-5)

#### 1. YOLOv11-m Detector -- Score: 5/5
- **Architecture:** Fully specified (YOLOv11-m, class-agnostic head, 640x640 input).
- **Parameters:** ~20M, INT8 ~5MB. Clear.
- **Training:** Pre-trained COCO, fine-tuned on MOT17+DanceTrack+BDD100K. Standard augmentation listed.
- **Data flow:** Input RGB frame -> output (bbox, confidence, class_id). Well-defined.
- **Interface:** Output feeds into cost matrix construction and KF update. Defined in pipeline spec.
- **Justification:** Explicit ("best trade-off between accuracy and edge-deployable speed. Not a contribution").
- **Gaps:** None blocking implementation.

#### 2. Standard Kalman Filter -- Score: 5/5
- **Architecture:** 8-state constant velocity model. State vector, transition matrix, predict/update equations all specified.
- **Parameters:** Fixed Q, R matrices (process/measurement noise).
- **Data flow:** Input active tracks -> output predicted bboxes + covariance. Update step takes matched detections.
- **Interface:** Predict output feeds into cost matrix (predicted bbox for IoU). Update receives match results.
- **Justification:** Explicit (linear model, no need for EKF, simpler and more interpretable).
- **Audit output:** Innovation, innovation covariance logged.
- **Gaps:** None. Q/R values not numerically specified (only "tuned per-domain"), but this is standard and not blocking.

#### 3. ByteTrack Two-Stage Association -- Score: 4/5
- **Architecture:** Stage 1 (high-conf, full cost) + Stage 2 (low-conf, IoU-only). Hungarian solver.
- **Parameters:** tau_high=0.6, tau_low=0.1, tau_match=0.8, tau_match_low=0.7, max_age=30, n_init=3.
- **Data flow:** Cost matrix -> Hungarian -> matches/unmatched. Clearly defined.
- **Interface:** Receives cost matrix from Component 4, outputs match lists to logger and KF update.
- **Justification:** Standard, deterministic, simpler than Sinkhorn.
- **Gap (minor):** Stage 2 is described as "IoU-only" in both METHOD_DESIGN and PIPELINE_SPEC, but the cost decomposition module defines the full weighted cost. The interface between the cost decomposition module and Stage 2 should clarify that Stage 2 bypasses the weighted cost and uses raw IoU cost. This is stated but could be made more explicit in the pipeline spec step-by-step.

#### 4. Cost Decomposition Module -- Score: 5/5
- **Architecture:** Weighted linear combination: w_iou*C_iou + w_app*C_app + w_conf*C_conf.
- **Parameters:** Per-configuration weights, clearly tabled (Full: 0.50/0.35/0.15; Edge: 1.0/0.0/0.0).
- **Data flow:** Takes predicted bboxes + detected bboxes + features -> outputs cost matrix + per-pair decomposition.
- **Interface:** Feeds into Hungarian solver. Each record is a CostDecomposition dataclass.
- **Justification:** Structurally inherent explanation -- cost IS the sum of named terms. Well-argued.
- **Audit output:** Full dataclass with dominant_term, dominant_fraction, margin, second_best_id. Comprehensive.
- **Gaps:** None blocking implementation.

#### 5. Failure Attribution Module -- Score: 4/5
- **Architecture:** Rule-based post-hoc classifier. Priority-ordered rules.
- **Parameters:** Classification thresholds (IoU>0.5 for detection miss, visibility<0.3 for occlusion, etc.).
- **Data flow:** Takes audit logs + ground truth -> outputs per-error cause labels + evidence.
- **Interface:** Offline-only. Consumes audit trail JSONL + GT annotations.
- **Justification:** Provides actionable diagnostics. Validated via cause-prediction AUC.
- **Gap:** INCONSISTENCY DETECTED. GTA_METHOD_DESIGN defines 6 root cause categories (Detection miss, Appearance ambiguity, Occlusion, Threshold mismatch, Motion surprise, Confidence drop). GTA_XAI_MECHANISM defines a DIFFERENT taxonomy: ID Switch categories (appearance_ambiguity, track_crossing, detector_noise, threshold_mismatch), Track Loss categories (detection_miss, prolonged_occlusion, scene_exit, confidence_drop), and False Positive categories (detector_hallucination, double_detection, background_confusion). The XAI document has 11 categories across 3 error types; the METHOD_DESIGN has 6 categories for all errors. **These must be reconciled before implementation.**
- **Gap:** The classification algorithm in XAI_MECHANISM is more detailed (pseudocode provided) but uses different thresholds (IoU>0.3 vs METHOD_DESIGN's IoU>0.5 for detection miss). Must be aligned.

#### 6. Audit Logger -- Score: 5/5
- **Architecture:** Three logging levels (Full/Compact/Off). Data structures fully specified as dataclasses.
- **Parameters:** Logging level, top_k for compact, output format (JSONL/msgpack).
- **Data flow:** Receives all match/unmatch records -> writes to file.
- **Interface:** Consumes outputs of association + cost decomposition. Outputs JSONL files.
- **Justification:** Enables offline analysis and failure attribution.
- **Overhead estimates:** Provided per scene density. Realistic.
- **Gaps:** None blocking implementation.

#### 7. Edge-Optimized Variant -- Score: 3/5
- **Architecture:** TensorRT INT8, no appearance head, compact logging.
- **Parameters:** Power modes, calibration config.
- **Data flow:** Same pipeline minus appearance extraction, with INT8 detector.
- **Interface:** Subset of full pipeline.
- **Justification:** Standard edge deployment practice.
- **CRITICAL INCONSISTENCY:** GTA_METHOD_DESIGN specifies the edge variant uses **YOLOv11-m** (same as full, just INT8). GTA_EDGE_VARIANT specifies the edge variant uses **YOLOv11-s** (smaller model). This is a significant discrepancy. METHOD_DESIGN says "Total trainable parameters (edge variant): ~20M (no appearance head)" which corresponds to YOLOv11-m. EDGE_VARIANT says "YOLOv11-s instead of -m: 30% fewer parameters." **Must be resolved: which model is the edge variant?**
- **Gap:** The EDGE_VARIANT document introduces a third deployment tier (Jetson Nano legacy, YOLOv11-n) that is not mentioned in METHOD_DESIGN, which explicitly says "Simplified to two: Full (server) + Edge (Jetson)." Either remove the legacy tier or update METHOD_DESIGN.
- **Gap:** Calibration image count differs: METHOD_DESIGN says 1000 images, EDGE_VARIANT says 500 images.

#### 8. Lightweight Appearance Head -- Score: 4/5
- **Architecture:** 2-layer MLP (backbone_dim -> 256 -> 128), BN+ReLU, L2-normalized output.
- **Parameters:** ~50K. Training with triplet/InfoNCE loss.
- **Data flow:** Detection crops -> MLP -> 128-d embedding. EMA update for track features.
- **Interface:** Feeds appearance cost term into cost decomposition module.
- **Justification:** Optional, only when appearance ambiguity expected.
- **Gap (minor):** Input method ambiguous: "RoI-pooled features from YOLOv11 backbone (or cropped + resized patches)." Implementation needs to commit to one approach. RoI pooling from backbone features is architecturally different from cropped+resized patches through a separate forward pass. The pipeline spec (Step 1, optional) says "crop and resize to 128x256" then "run through appearance MLP" -- suggesting the crop approach. This should be locked down.
- **Gap (minor):** Training details for triplet loss (margin, batch construction strategy) not fully specified but not blocking.

### Completeness Summary Table

| Component | Score | Blocking Gaps |
|-----------|:-----:|:------------:|
| 1. YOLOv11-m detector | 5/5 | None |
| 2. Kalman Filter | 5/5 | None |
| 3. ByteTrack association | 4/5 | Stage 2 cost interface clarity |
| 4. Cost decomposition | 5/5 | None |
| 5. Failure attribution | 4/5 | **Taxonomy mismatch between docs** |
| 6. Audit logger | 5/5 | None |
| 7. Edge variant | 3/5 | **Model mismatch (v11-m vs v11-s), calibration count, third tier** |
| 8. Appearance head | 4/5 | Input method ambiguity |
| **Average** | **4.4/5** | |

---

## TASK 2: Pipeline Consistency Check

### Data Flow Verification

The pipeline spec defines 7 steps (Detection -> KF Predict -> Cost Matrix -> Hungarian -> Audit Logging -> KF Update -> Track Lifecycle). Data structures flow correctly between stages:
- Detection output (bbox, confidence, features) feeds into cost matrix and KF update. CORRECT.
- KF predict output (predicted bbox, covariance) feeds into cost matrix. CORRECT.
- Cost matrix feeds into Hungarian. CORRECT.
- Hungarian output feeds into audit logger, KF update, and track lifecycle. CORRECT.
- Audit logger receives all necessary inputs (cost matrix, matches, timing). CORRECT.

### Input/Output Coverage

- All inputs are defined. All outputs are consumed. No orphaned data structures detected.
- The FrameAuditLog in PIPELINE_SPEC uses `MatchRecord` instead of `CostDecomposition` from METHOD_DESIGN. These are structurally equivalent but have different field names (`margin_over_second_best` vs `margin`, `second_best_track_id` vs `second_best_id`). **Minor inconsistency -- should use one canonical name.**

### Hyperparameter Consistency

| Parameter | METHOD_DESIGN | PIPELINE_SPEC | XAI_MECHANISM | EDGE_VARIANT | Consistent? |
|-----------|:------------:|:-------------:|:-------------:|:------------:|:-----------:|
| tau_high | 0.6 | 0.6 | -- | -- | YES |
| tau_low | 0.1 | 0.1 | -- | -- | YES |
| tau_match | 0.8 | 0.8 | -- | -- | YES |
| tau_match_low | 0.7 | 0.7 | -- | -- | YES |
| w_iou (full) | 0.50 | 0.50 | -- | -- | YES |
| w_app (full) | 0.35 | 0.35 | -- | -- | YES |
| w_conf (full) | 0.15 | 0.15 | -- | -- | YES |
| max_age | 30 | 30 | -- | -- | YES |
| n_init | 3 | 3 | -- | -- | YES |
| Edge model | **YOLOv11-m INT8** | -- | -- | **YOLOv11-s INT8** | **NO** |
| Calibration images | **1000** | -- | -- | **500** | **NO** |
| Server precision | **FP32** (METHOD) | **FP32** (PIPELINE) | -- | **FP16** (EDGE doc) | **NO** |

### Cost Function Consistency

The cost function `C[i,j] = w_iou * C_iou + w_app * C_app + w_conf * C_conf` is consistently defined across METHOD_DESIGN and PIPELINE_SPEC.

However, the XAI_MECHANISM document uses slightly different notation:
- `motion_cost` instead of `iou_cost`
- `confidence_weight` described as "multiplicative weight" in ExplanationRecord, but the actual formula uses additive `w_conf * (1 - conf)`.
- The XAI doc says `combined_cost: w_m * motion + w_a * appearance + w_c * (1 - conf)` using weight symbols `w_m, w_a, w_c` instead of `w_iou, w_app, w_conf`.

**This is a notation inconsistency that should be standardized across all documents.**

### Timing Estimates

| Component | PIPELINE_SPEC (server) | PIPELINE_SPEC (edge) | EDGE_VARIANT (edge) | Consistent? |
|-----------|:---------------------:|:-------------------:|:-------------------:|:-----------:|
| Detection | 8-15ms (FP32 A100) | 15-30ms (INT8 Orin) | -- | Plausible |
| Total | 12-25ms (server) | 16-35ms (edge) | 25-33ms (edge) | Roughly consistent |
| Server FPS | 40-80 (PIPELINE) | -- | 90-120 (EDGE doc) | **NO: 40-80 vs 90-120** |

The server FPS estimate differs: PIPELINE_SPEC implies 40-80 FPS, EDGE_VARIANT claims 90-120 FPS on A100. The pipeline spec's total latency of 12-25ms corresponds to 40-80 FPS. The edge document's 90-120 FPS implies 8-11ms total. **These cannot both be correct for the same pipeline.**

### Edge Variant as Subset

The edge variant IS conceptually a subset of the full pipeline (removes appearance head, reduces logging, quantizes detector). However, the edge document switches to a DIFFERENT detector model (YOLOv11-s vs YOLOv11-m), which makes it a **different system configuration, not a strict subset**. If this is intentional, it should be framed as such. If not, it must be corrected.

### Flagged Inconsistencies Summary

| # | Inconsistency | Severity | Location |
|---|--------------|:--------:|----------|
| 1 | Edge model: YOLOv11-m (METHOD) vs YOLOv11-s (EDGE) | **HIGH** | METHOD_DESIGN Sec 7.3 vs EDGE_VARIANT Sec 2.2 |
| 2 | Calibration images: 1000 (METHOD) vs 500 (EDGE) | MEDIUM | METHOD_DESIGN Sec 7.3 vs EDGE_VARIANT Sec 3.2 |
| 3 | Server FPS: 40-80 (PIPELINE) vs 90-120 (EDGE) | MEDIUM | PIPELINE_SPEC Sec 10 vs EDGE_VARIANT Sec 2.1 |
| 4 | Server precision: FP32 (METHOD/PIPELINE) vs FP16 (EDGE doc) | MEDIUM | Multiple |
| 5 | Failure taxonomy: 6 categories (METHOD) vs 11 categories (XAI) | **HIGH** | METHOD_DESIGN Sec 2.5 vs XAI_MECHANISM Sec 2 |
| 6 | Weight notation: w_iou/w_app/w_conf (METHOD) vs w_m/w_a/w_c (XAI) | LOW | Cosmetic but confusing |
| 7 | Dataclass names: CostDecomposition (METHOD) vs MatchRecord (PIPELINE) | LOW | Should be unified |
| 8 | Third deployment tier in EDGE doc not in METHOD design | LOW | EDGE_VARIANT Sec 2.3 |

---

## TASK 3: XAI Mechanism Clarity

### Is the cost decomposition truly inherent (not post-hoc)?

**YES, defensibly so.** The cost function is a weighted linear sum of named terms. The decomposition IS the computation -- there is no separate "explanation model" generating post-hoc rationales. The combined cost is literally `w_iou * C_iou + w_app * C_app + w_conf * C_conf`, and logging each term requires zero additional computation beyond what the tracker already performs.

This is a strong claim that holds up: the explanation is faithful by construction because it IS the decision function, not an approximation of it.

### Is the failure attribution algorithm well-defined?

**Partially.** The XAI document provides pseudocode for the classification algorithm, which is good. However:
- The priority ordering differs between documents (METHOD: Detection miss > Occlusion > Motion surprise > ...; XAI: detection_miss > detector_noise > margin check > occlusion > ...).
- Some thresholds are arbitrary (margin < 0.05 for threshold_mismatch, IoU > 0.2 for track_crossing within 5-frame window) without justification for the specific values.
- The "default" fallback to "track_crossing" in XAI_MECHANISM feels like a catch-all that could mask genuine failure modes.

### Are the faithfulness claims defensible?

**YES, with caveats.** The dominant-factor ablation test (zero the dominant term, check if match changes, target >60%) is a reasonable operational test of faithfulness. It is not a formal guarantee, but for a systems paper, it is sufficient.

The claim "the explanation is the computation" is honest and defensible for the linear cost function. It would NOT be defensible if the cost function had nonlinear interactions (e.g., a learned gating network), but the design deliberately avoids this.

**Caveat:** The Hungarian assignment is a global optimization that can produce non-local effects. Zeroing one cost term for one pair may change assignments for OTHER pairs through the combinatorial solver. The faithfulness claim should acknowledge this: the per-pair cost decomposition is faithful, but the global assignment effect is not decomposable into per-pair explanations. This is a real limitation that a savvy reviewer will identify.

### Is the "what this is NOT" section honest and complete?

**Yes, and unusually honest.** The XAI document explicitly rejects Grad-CAM, learned explanation models, post-hoc rationalization, SHAP/LIME, and GT-requiring-at-inference. Each rejection is justified. This preempts several reviewer objections.

**Missing from the "NOT" list:** The document does not address the relationship to cost-sensitive explanation methods in operations research (e.g., sensitivity analysis in linear programming). A reviewer with OR background might ask how this compares to standard LP sensitivity analysis. Adding a sentence acknowledging this would strengthen the section.

### Would a WACV reviewer accept this as genuine XAI, or dismiss it as "just logging"?

**Risk: 40% chance of "just logging" dismissal.** The strongest defense is the faithfulness evaluation (ablation rate, ECE, AUROC). Without these quantitative results, a reviewer WOULD dismiss this as logging. With them, the paper makes a defensible case that this is "operational XAI" -- not deep XAI, but genuinely useful and validated interpretability.

The failure attribution module adds real value beyond logging: it automatically classifies errors into actionable categories and validates those classifications with prediction AUC. This is substantive analysis, not just recording data.

### What distinguishes this from simply printing the cost matrix?

Three things:
1. **Structured decomposition:** Individual cost terms with their weights, not just the final scalar. Plus dominant factor identification.
2. **Decision margin:** Quantifies uncertainty of each assignment -- how close the second-best alternative was.
3. **Failure attribution:** Automatic root-cause classification that turns raw data into actionable diagnostics.

Printing the cost matrix gives you an NxM array of numbers. AuditTrack gives you "Track 5 was matched to Detection 7 primarily due to spatial proximity (IoU contributed 62% of cost), with a comfortable margin of 0.12 over the second-best candidate" plus, offline, "78% of ID switches in this sequence are caused by appearance ambiguity."

### Single Biggest Weakness in the XAI Story

**The Hungarian solver creates non-local assignment effects that the per-pair decomposition cannot explain.** When you zero the dominant cost term for pair (i,j) and re-run the Hungarian, the assignment for (i,j) might change -- but so might assignments for (k,l) where k!=i and l!=j. The faithfulness test captures whether (i,j) changes, but does not account for cascading reassignments. This means the per-pair explanation is locally faithful but globally incomplete. A reviewer could argue: "Your explanation says pair (5,7) was matched due to IoU, but the reason it was matched is actually that pair (3,7) was even worse, forcing the global assignment to pick (5,7)." The linear cost decomposition cannot capture this combinatorial interaction.

**Mitigation:** Acknowledge this limitation explicitly. Frame the per-pair explanation as a "local sufficient statistic" -- it tells you what drove this pair's cost, not why the global assignment chose this particular configuration. The margin metric partially addresses this (large margin means the global assignment was robust to perturbations).

---

## TASK 4: Edge Deployment Feasibility

### FPS Estimates for Jetson Orin Nano

**30-40 FPS target is plausible but aggressive.** Based on public benchmarks:
- YOLOv11-s INT8 on Orin Nano at 640x640: community reports suggest ~35-50 FPS for detection alone.
- Adding association overhead (IoU computation, Hungarian, logging): ~2-4ms.
- Total: ~25-35 FPS is more realistic. The 30 FPS minimum target is achievable but with little headroom.

**If the actual model is YOLOv11-m (per METHOD_DESIGN):** Detection alone may be 15-25 FPS on Orin Nano at INT8, making 30 FPS total impossible. This reinforces that the model inconsistency (m vs s) MUST be resolved. The FPS targets only work with YOLOv11-s.

### Quantization Pipeline

**Standard practice.** ONNX export -> TensorRT INT8 with entropy calibration is the canonical Jetson deployment pipeline. The calibration approach (500-1000 representative images, IInt8EntropyCalibrator2) is correct. Mentioning percentile calibration as fallback is good practice.

### Measurement Protocol Rigor

**Good for a systems paper.** The protocol includes:
- Warm-up (100 frames discarded) -- correct.
- 1000 timed frames with cuda synchronization -- correct.
- Percentile reporting (p50, p95, p99) -- correct.
- Thermal stability test (10 minutes continuous) -- correct and relatively rare in papers.
- Power profiling via tegrastats -- correct.
- With/without audit logging comparison -- good experimental control.
- Reproducibility checklist (exact software versions, SHA256 hashes) -- excellent and uncommon.

**Weakness:** No mention of running multiple trials (e.g., 3 runs) and reporting mean +/- std of FPS across runs. Single-run measurements are less robust. Should add: "All timing measurements are averaged over 3 independent runs."

### Claims Requiring Hardware Access

ALL edge performance claims require hardware access:
- FPS numbers (burst and sustained)
- Thermal throttling behavior
- Power consumption at 7W vs 15W
- Quantization HOTA drop
- Memory footprint
- Per-component latency on Orin Nano

None of these can be verified without the physical device. The document honestly marks all numbers as "TBD" in the accuracy/speed tradeoff table, which is correct.

### What If Measured FPS Is 20 Instead of 30-40?

The EDGE_VARIANT document does not have a contingency plan for this scenario. If FPS is 20:
- The "real-time" claim fails (real-time = 30 FPS for video).
- The paper must either: (a) switch to a smaller model (YOLOv11-n), (b) reduce input resolution to 480x480, (c) frame as "near-real-time," or (d) add frame skipping as the default edge mode.
- The positioning document says "Must exceed real-time threshold" -- so 20 FPS would be a problem.

**Recommendation:** Add a contingency table to EDGE_VARIANT specifying fallback strategies if FPS targets are not met.

---

## TASK 5: Independence Check

### vs CSP

| Question | Answer | Evidence |
|----------|--------|----------|
| Does GTA_Track use compositional prompts? | **NO** | METHOD_DESIGN Sec 3: "Compositional prompts" listed as removed. POSITIONING Sec 4: "Compositional adaptation = CSP territory." |
| Does GTA_Track use per-axis adaptation? | **NO** | No mention of per-axis adaptation, domain-specific prompts, or low-rank decomposition anywhere in GTA_Track documents. |
| Does GTA_Track claim composition theory? | **NO** | POSITIONING Sec 4: "Formal generalization bounds = Killed by mock reviews." No composition error bound or column-space overlap analysis. |
| ANY overlap in method components? | **MINIMAL** | Both use YOLOv11 as base detector and evaluate on similar datasets (MOT17, DanceTrack, BDD100K). This is shared infrastructure, not overlapping contributions. CSP contributes compositional prompts and per-axis adaptation; AuditTrack contributes auditability and edge deployment. Orthogonal. |

**Verdict: NONE.** The contribution boundaries are clean. CSP does adaptation; AuditTrack does auditability. No method component overlap.

### vs GMOT_Bench

| Question | Answer | Evidence |
|----------|--------|----------|
| Does GTA_Track use the 8-way factorial protocol? | **NO** | AuditTrack evaluates on standard benchmarks (MOT17, DanceTrack, BDD100K) with standard metrics (HOTA, MOTA, IDF1). No factorial condition design. |
| Does GTA_Track claim per-axis diagnostic metrics? | **NO** | AuditTrack's diagnostics are failure-type attribution (detection miss, appearance ambiguity, etc.), not per-axis generalization diagnostics (delta_k, interaction effects). Different analysis paradigm. |
| Does GTA_Track claim P(X,Y\|C,E,D) formulation? | **NO** | POSITIONING Sec 4: "P(X,Y\|C,E,D) probabilistic formulation = Killed by mock reviews as decorative theory. Deleted." GMOT_VERSION_STATE confirms GMOT_Bench owns this formulation. |
| Does GTA_Track evaluate on the same conditions? | **PARTIAL** | Both evaluate on MOT17 and DanceTrack. But AuditTrack uses standard train/val/test splits, while GMOT_Bench uses its own 8-condition factorial protocol. The evaluation methodology is different even when datasets overlap. |

**Verdict: NONE.** The contribution boundaries are clean. GMOT_Bench contributes the evaluation formulation and factorial protocol; AuditTrack contributes operational auditability. Dataset overlap (MOT17, DanceTrack) is expected and non-problematic -- they are public benchmarks.

### Independence Summary

| Pair | Overlap Rating | Notes |
|------|:-------------:|-------|
| AuditTrack vs CSP | **NONE** | Orthogonal contributions. Clean separation. |
| AuditTrack vs GMOT_Bench | **NONE** | Orthogonal contributions. Dataset overlap is standard (public benchmarks). |

---

## TASK 6: Missing Components

### Not Specified but Needed for Implementation

1. **Appearance head input method:** Must commit to either RoI-pooled backbone features or cropped+resized patches. The pipeline spec suggests crops; the method design mentions both. Lock one.
2. **KF process/measurement noise values:** Specific Q and R matrix diagonal values are not provided. "Same as SORT" is a reference, but the actual numbers should be in the spec.
3. **Appearance head training data construction:** How are triplets constructed from tracking annotations? What is the mining strategy? Batch size? This needs 1-2 paragraphs.
4. **Failure attribution threshold sensitivity:** The classification rules use specific thresholds (IoU>0.5, visibility<0.3, innovation norm>3x, cost gap<0.1). How sensitive are the results to these thresholds? Should include a sensitivity analysis in experiments.

### Not Specified but Needed for the Paper

5. **Baseline selection and configuration:** Which baselines will be compared? The positioning mentions ByteTrack, OC-SORT, BoT-SORT but does not specify: same detector? Same training data? Public checkpoints or retrained? This is critical for fair comparison.
6. **Evaluation protocol detail:** Which TrackEval metrics exactly? HOTA sub-metrics (DetA, AssA, LocA)? This matters for the XAI analysis (e.g., cost decomposition should correlate with AssA more than DetA).
7. **Visualization examples:** The paper needs qualitative examples of the audit trail (cost decomposition visualization, failure attribution timeline). No visualization spec exists.
8. **Faithfulness evaluation protocol:** The dominant-factor ablation test is described conceptually but not procedurally. How many pairs are tested? Random sample or all? What about pairs where the margin is large (ablation unlikely to change the match)?

### Mentioned but Not Developed Enough

9. **ECE computation:** "ECE < 0.12" is mentioned as a target but: ECE of what? Detector confidence calibration? Association confidence? How is the reliability diagram constructed for tracking?
10. **Uncertainty-IDSW correlation:** Mentioned in POSITIONING but not detailed in any method document. What is the exact procedure? Which uncertainty signal is correlated with IDSW?
11. **Decision margin analysis:** How is the margin computed when a track or detection has only one candidate? The "no second candidate -> margin = +inf" case needs handling in the faithfulness test.

---

## TASK 7: Weak Points (Top 5 WACV Reviewer Attacks)

### 1. "This is just ByteTrack with logging" -- Severity: HIGH

**Attack:** "The core tracker is ByteTrack with a standard Kalman filter. The only 'contribution' is logging cost matrix values and classifying errors post-hoc. Any practitioner could add similar logging to any tracker in a day."

**Fix:** The faithfulness evaluation is the key differentiator. Emphasize that (a) the cost decomposition is structurally inherent, not bolted on, (b) the faithfulness is quantitatively validated (>60% ablation rate), not assumed, and (c) the failure attribution with predictive AUC validation goes beyond what any existing tracker provides. Also show that applying this to another tracker (e.g., OC-SORT) as a generalizability demonstration would strengthen the paper significantly.

### 2. "Tracking accuracy is not competitive" -- Severity: MEDIUM-HIGH

**Attack:** "HOTA/MOTA numbers are below current SOTA. Why should I use a slower tracker that is also less accurate?"

**Fix:** (a) Compare only against deployment-practical baselines (ByteTrack, OC-SORT, BoT-SORT), not against heavyweight methods (MASA, etc.). (b) Show that accuracy is within 1-2 points of baselines while adding auditability at <5% overhead. (c) Frame the paper as "competitive accuracy + auditability" not "best accuracy." (d) If accuracy is significantly worse, investigate why and be honest about it.

### 3. "The failure attribution categories are ad-hoc" -- Severity: MEDIUM

**Attack:** "The 6 (or 11) failure categories are hand-designed with arbitrary thresholds. Different thresholds would give different distributions. How do we know these are meaningful?"

**Fix:** (a) The cause-prediction AUC validation (>0.65) partially addresses this -- if the categories predict IDSW, they capture real structure. (b) Add a threshold sensitivity analysis showing that the distribution is stable across reasonable threshold ranges. (c) Show inter-annotator agreement if possible (have two people manually label 50 errors and compare to automatic classification).

### 4. "Edge deployment is a separate paper" -- Severity: MEDIUM

**Attack:** "The paper tries to do two things: XAI for tracking AND edge deployment. Neither is deep enough. The edge section is a benchmark report, not a research contribution."

**Fix:** (a) Frame edge deployment as demonstrating that auditability is practical even on constrained hardware. The audit trail adds <1% FPS overhead on edge -- this is the contribution, not the deployment itself. (b) Keep the edge section concise (1 page in the paper, detailed results in supplementary). (c) The positioning document already frames this well: "verified edge deployment" not "novel edge deployment."

### 5. "The XAI evaluation lacks baselines" -- Severity: MEDIUM

**Attack:** "There are no XAI baselines. How does this compare to applying SHAP/LIME to the tracker? How does it compare to attention visualization from a transformer-based tracker?"

**Fix:** (a) The "what this is NOT" section explains why SHAP/LIME are inappropriate for combinatorial assignment. (b) Add a comparison: apply GradCAM to a detection+ReID pipeline and show it answers a different question (where the network looked vs. why a specific association was made). (c) Show that the audit trail answers questions that no other XAI method can answer for tracking (e.g., "what was the margin between the correct and incorrect assignment?").

---

## TASK 8: Unclear Claims

### Vague or Undefined

1. **"Competitive" accuracy:** POSITIONING says "we aim for competitive, not best." What does competitive mean? Within 2 HOTA points of ByteTrack? Within 5? Define a threshold.
2. **"Faithfulness > 60%":** The 60% target for dominant-factor ablation rate is stated without justification. Why 60%? What would 50% mean? What would 80% mean? Needs calibration against a baseline or theoretical expectation.
3. **"Per-domain tuning (optional)":** METHOD_DESIGN provides per-domain weights but marks them as "optional." The paper should commit: either tune per-domain and report the benefit, or use single weights and accept the cost.
4. **"< 2% HOTA drop from quantization":** Stated as target in METHOD_DESIGN but "< 3 points" in EDGE_VARIANT. Which is it? (2% vs 3 points is also a percentage vs absolute confusion.)

### Potentially Overclaiming for a Systems Paper

5. **"Quantitative XAI Evaluation":** Calling this a contribution is borderline. The ablation test is sensible but simple. The ECE computation is standard. The Spearman correlation is basic statistics. Individually none of these are novel; the combination applied to MOT is the contribution. Frame carefully.
6. **"Actionable insight: X% of errors are caused by Y; to improve, address Y":** This implies the failure categories directly map to improvement actions. But "78% of errors are detection misses" does not tell you HOW to improve the detector. The "actionable" claim should be softened to "diagnostic."
7. **"The explanation is the computation":** True for the linear cost function, but the Hungarian solver adds a non-local optimization layer that IS the computation but is NOT explained by the per-pair decomposition.

### Missing Evidence Requirements

8. **Cause-prediction AUC > 0.65:** Requires cross-validated logistic regression. The features (binary cause indicators) and target (IDSW) are defined, but: what if AUC < 0.65? Is the paper still viable? Need a contingency.
9. **ECE < 0.12:** Requires calibration analysis. But ECE of what probability? The tracker does not output a probability -- it outputs a cost. The mapping from cost to "probability of correct match" needs definition.
10. **"Real-time" on Orin Nano:** Requires measured FPS >= 30. If measured FPS is 25-29, the "real-time" claim fails. The paper should define what "real-time" means in context (e.g., for a 30 FPS camera vs. a 25 FPS camera).

---

## FINAL VERDICT

### Overall Method Design Quality: 7.5/10

**Strengths:**
- Exceptionally clear positioning. The paper knows what it is and what it is not.
- The cost decomposition XAI story is genuinely good -- structurally inherent, quantitatively evaluated, honestly scoped.
- Component specifications are detailed enough for implementation (dataclasses, pseudocode, hyperparameter tables).
- The "what we removed" and "what we do NOT claim" sections show disciplined scoping.
- Independence from CSP and GMOT_Bench is clean.

**Weaknesses:**
- Cross-document inconsistencies (edge model, failure taxonomy, server FPS, calibration count) indicate the documents were written somewhat independently and not cross-checked.
- The edge variant needs to be finalized (YOLOv11-m or -s? 2 tiers or 3?).
- The failure attribution taxonomy needs a single canonical version.
- Some XAI evaluation metrics (ECE, uncertainty-IDSW correlation) are mentioned but not fully specified.

### Is This Ready for Wave 2 (Experiments)?

**CONDITIONALLY YES.** The core pipeline is implementable. The experiments can begin for the main tracking pipeline and the cost decomposition logging. However, the following must be fixed before the edge experiments and XAI evaluation:

### Must Fix Before Proceeding (Blocking)

1. **Resolve edge model:** Commit to YOLOv11-m or YOLOv11-s for the edge variant. Update all documents to be consistent. If YOLOv11-s, update METHOD_DESIGN parameter counts.
2. **Unify failure attribution taxonomy:** Choose either the 6-category (METHOD) or 11-category (XAI) scheme. Reconcile priority ordering and thresholds. Produce a single canonical classification algorithm.
3. **Unify notation:** Standardize cost term names (iou_cost vs motion_cost, w_iou vs w_m) and dataclass names (CostDecomposition vs MatchRecord) across all documents.
4. **Fix server precision:** Is the server variant FP32 or FP16? Clarify and make consistent.
5. **Fix server FPS:** Reconcile 40-80 FPS (PIPELINE) vs 90-120 FPS (EDGE) for A100.
6. **Define "competitive" accuracy:** Set a concrete threshold (e.g., "within 2 HOTA points of ByteTrack on MOT17").

### Should Fix Before Paper Submission (Non-blocking for experiments)

7. Specify the faithfulness evaluation protocol in detail (sample size, procedure, contingency if <60%).
8. Define ECE computation precisely (what probability, what bins, what calibration target).
9. Add a contingency plan for edge FPS < 30.
10. Lock appearance head input method (crop vs RoI pool).
11. Add threshold sensitivity analysis to failure attribution experiment plan.

### Is the Paper Viable for WACV Applications Track?

**YES.** The paper is well-positioned for WACV Applications Track. The combination of auditable tracking + quantitative faithfulness evaluation + measured edge deployment is a coherent and valuable contribution. The positioning is honest, the scope is disciplined, and the engineering is thorough. The main risks are: (a) a reviewer dismissing it as "just logging" (mitigated by faithfulness evaluation), and (b) tracking accuracy being too far below baselines (mitigated by using the same detector and training data as baselines).

With the 6 blocking fixes above and strong experimental results, this paper has a good chance at WACV 2027 Applications Track.

---

*End of method validation report.*
