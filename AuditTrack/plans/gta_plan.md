# GTA_Track Plan: Systems / XAI / Edge Deployment Paper

**Status:** PLANNING -- Conditional branch (Go/No-Go gate at Milestone 3)
**Date:** 2026-04-21
**Planner:** AGENT_GTA_TRACK_PLANNER

---

## 0. Strategic Premise

GTA-Track (23-component version) was rejected by mock CVPR/ICCV review as over-engineered with decorative theory and insufficient empirical evidence. The top-venue algorithmic novelty path is dead for this version.

**Pivot strategy:** Reframe GTA-Track as a **systems/XAI/deployment** paper. The contribution is NOT algorithmic novelty. The contribution IS:

1. **Auditable tracking:** Every association decision decomposes into interpretable cost terms with a quantitative faithfulness evaluation -- not just visualizations.
2. **Real edge deployment:** Measured (not estimated) FPS on Jetson hardware with honest accuracy-latency tradeoff analysis.
3. **Practical multi-domain tracker engineering:** Honest analysis of which components matter, which are unnecessary, and where the system breaks.

**What this paper is NOT claiming:**
- NOT claiming the multi-axis evaluation protocol (that belongs to GMOT-Bench)
- NOT claiming compositional/selective adaptation (that belongs to CSP)
- NOT claiming top-tier algorithmic novelty over MASA, GeneralTrack, etc.
- NOT claiming a generalization bound (the mock reviews killed this)

---

## 1. Paper Narrative (Systems Story)

### Title candidates
- "GTA-Track: Auditable Multi-Domain Tracking with Cost-Decomposition Explanations and Edge Deployment Profiling"
- "Towards Auditable Multi-Object Tracking: Cost Decomposition, Faithfulness Evaluation, and Real-Time Edge Deployment"

### One-paragraph pitch
> Modern multi-object trackers are black boxes: when an identity switch occurs, there is no audit trail explaining why. We present GTA-Track, a multi-domain tracker whose every association decision decomposes into four named cost terms (motion, appearance, relational, uncertainty) with explicit adaptive weights. We introduce a quantitative XAI evaluation framework: (1) dominant-factor ablation to measure explanation faithfulness, (2) uncertainty calibration via ECE and reliability diagrams, (3) failure attribution with predictive validation (AUC of cause-features predicting IDSW). We deploy on Jetson Orin Nano and Jetson Nano with TensorRT INT8, reporting measured FPS under sustained load with thermal profiling. We evaluate on MOT17, DanceTrack, and BDD100K, providing honest analysis of where the system helps and where simpler alternatives suffice.

### Narrative structure (systems paper format)
1. **Problem:** Tracking decisions are opaque; deployment claims are theoretical
2. **System design:** Modular tracker with inherently interpretable association
3. **XAI evaluation:** Quantitative faithfulness, not decorative visualization
4. **Edge profiling:** Real hardware, real thermal curves, real accuracy-latency tradeoffs
5. **Honest analysis:** Which components matter? Where does the system break?

---

## 2. Method Simplification: From 23 to 12 Components

The 23-component version is over-engineered. For a systems paper, we need a **clean, understandable system** that reviewers can evaluate. Strip to essential components that serve the auditable-tracking narrative.

### Components KEPT (12)

| # | Component | Justification for keeping |
|---|-----------|--------------------------|
| 1 | YOLOv11 backbone (class-agnostic) | Detection foundation; standard, not a claim |
| 2 | DIF head (contrastive distillation from Grounding DINO) | Appearance cost term for audit trail |
| 3 | Uncertainty head (heteroscedastic) | Uncertainty cost term + calibration evaluation |
| 4 | EKF motion predictor | Motion cost term for audit trail |
| 5 | 4-term cost matrix (motion + appearance + relational + uncertainty) | **Core contribution:** decomposable association decisions |
| 6 | Adaptive weight gating (entropy + shift-aware) | Enables "why did the weights change?" explanations |
| 7 | Sinkhorn OT solver (Full/Standard) / Hungarian (Lite) | Assignment with soft probabilities for audit |
| 8 | Cost decomposition logger | Runtime instrumentation for audit trail |
| 9 | Domain Shift Detector (MMD-based) | Shift-score provides context for explanations |
| 10 | BN-recalibration TTA (Standard tier only) | Zero-cost adaptation; honest about scope |
| 11 | TensorRT INT8 export pipeline | Edge deployment |
| 12 | Failure attribution pipeline (offline, with GT) | Post-hoc IDSW forensics |

### Components REMOVED (11)

| Component | Why removed |
|-----------|-------------|
| RAH / TRG (Graph Attention Network) | Over-engineered for the contribution claim; adds custom CUDA complexity; marginal benefit on most benchmarks |
| SNL (Instance Normalization layers) | Marginal effect; standard technique (IBN-Net); not worth the narrative overhead |
| Domain-adversarial training loss (GRL) | Not needed if we are not claiming domain invariance as a contribution |
| Masked RAH distillation loss | Removed with RAH |
| Entropy-minimization TTA (gradient steps) | Too complex for edge; keep only BN-recalib |
| Multi-axis generalization "bound" | Mock reviews killed this; decorative theory |
| IDSW heuristic formula | Same; decorative |
| Three-tier complexity (Full/Standard/Lite) | Simplify to TWO tiers: Server (A100) and Edge (Jetson Orin Nano). Drop Jetson Nano Lite as marginal. |
| Tracklet Relational Graph state maintenance | Removed with RAH |
| Domain-balanced sampling | Keep multi-domain training but do not claim the sampling strategy |
| Sinkhorn epsilon adaptation | Fix epsilon; adaptive epsilon adds complexity with unclear benefit |

### Simplified cost matrix

The 4-term cost becomes 3-term (without relational cost from RAH):

```
C[i,j] = w_m * C_motion(i,j) + w_a * C_appearance(i,j) + w_u * C_uncertainty(i,j)
```

Wait -- dropping relational cost reduces to 3 terms. We can keep a simple relational/spatial consistency term (IoU overlap of neighborhoods) WITHOUT the full GAT/TRG machinery. This keeps the 4-term story clean.

**Decision:** Replace RAH relational cost with a **simple spatial consistency score** (no learned parameters, just geometric):
```
C_spatial[i,j] = spatial_consistency(predicted_neighborhood_i, detection_neighborhood_j)
```
This is a handcrafted feature (not learned), which is actually better for the XAI narrative because it requires no post-hoc explanation.

**Final cost:**
```
C[i,j] = w_m * C_motion + w_a * C_appearance + w_s * C_spatial + w_u * C_uncertainty
```

Four named, interpretable terms. Each with a physical meaning. The dominant-factor label is exact.

---

## 3. Milestones and Timeline

### Milestone 1: Systems Narrative Design (Week 1)
**Deliverable:** Final paper outline, title, contribution bullets, related work positioning
**Agents:** AGENT_GTA_SYSTEMS_NARRATIVE, AGENT_GTA_TRACK_RESEARCH_1
**Tasks:**
- [ ] Draft 1-page paper outline (systems paper format, not methods paper)
- [ ] Position against existing XAI-in-tracking work (survey what exists)
- [ ] Position against existing edge-tracking work (survey what exists)
- [ ] Identify 3 strongest related works that we must differentiate from
- [ ] Draft contribution statement (3 bullets, no overclaiming)

### Milestone 2: Method Simplification (Weeks 1-2)
**Deliverable:** Clean codebase with 12 components, runnable on server GPU
**Agents:** AGENT_GTA_TRACK_METHOD_1, AGENT_GTA_TRACK_METHOD_2, AGENT_GTA_ENGINEERING_OPTIMIZER
**Tasks:**
- [ ] Strip RAH, TRG, SNL, domain-adversarial loss, masked RAH loss from codebase
- [ ] Implement simple spatial consistency cost (no learned parameters)
- [ ] Implement cost decomposition logger (AssociationLog dataclass)
- [ ] Verify end-to-end pipeline runs on MOT17 val
- [ ] Measure baseline HOTA/MOTA/IDF1 on MOT17 val (FP32, server)
- [ ] Run simplicity baseline: YOLOv11 class-agnostic + ByteTrack (same training data). This is CRITICAL -- if GTA-Track does not beat this by > 3% HOTA, the system has no value.

### Milestone 3: Go/No-Go Gate (End of Week 2)
**Decision criteria -- see Section 8**

### Milestone 4: XAI Framework Finalization (Weeks 2-4)
**Deliverable:** Complete XAI evaluation code + quantitative metrics on validation set
**Agents:** AGENT_GTA_XAI_EVALUATOR, AGENT_GTA_FAILURE_MINING, AGENT_GTA_TRACK_METHOD_3
**Tasks:**
- [ ] Implement dominant-factor ablation test (zero the dominant cost term, re-run Sinkhorn, check if assignment changes)
- [ ] Compute explanation faithfulness rate: % of assignments that change when dominant factor is ablated
- [ ] Implement uncertainty calibration: ECE computation + reliability diagram
- [ ] Implement uncertainty-IDSW correlation: Spearman correlation + AUROC
- [ ] Implement failure attribution pipeline (Section 4.2 of xai_design.md)
- [ ] Implement IDSW cause prediction: logistic regression on cause features -> IDSW prediction AUC
- [ ] Generate cost decomposition case studies for 10+ IDSW events
- [ ] Validate: does adaptive gating beat fixed weights? (If not, report honestly)

### Milestone 5: Edge Deployment Pipeline (Weeks 3-5)
**Deliverable:** Measured FPS on real Jetson hardware + accuracy-latency tradeoff table
**Agents:** AGENT_GTA_EDGE_SYSTEMS, AGENT_GTA_ENGINEERING_OPTIMIZER
**Tasks:**
- [ ] ONNX export of full pipeline (backbone + DIF + uncertainty heads)
- [ ] TensorRT INT8 conversion with calibration dataset (1000 images)
- [ ] Mixed precision: backbone INT8, DIF head FP16 (preserve cosine similarity quality)
- [ ] Deploy on Jetson Orin Nano: measure sustained FPS over 5+ minutes (capture thermal throttling)
- [ ] Deploy on Jetson Orin Nano: measure HOTA with INT8 vs FP32 (quantify accuracy loss)
- [ ] Thermal profiling: FPS vs. time curve showing sustained vs. burst performance
- [ ] Power profiling: FPS at 7W vs. 15W power modes
- [ ] Memory profiling: peak GPU memory, peak system memory
- [ ] Compare on same hardware: GTA-Track vs. ByteTrack (YOLOv8 INT8) -- FPS and HOTA
- [ ] (Optional) Jetson Nano deployment if hardware available; otherwise drop this tier

**Hardware requirement:** Access to Jetson Orin Nano is MANDATORY. If not available, this paper CANNOT be written (see Go/No-Go).

### Milestone 6: Experiments (Weeks 4-7)
**Deliverable:** All result tables for the paper
**Agents:** AGENT_GTA_TRACK_EXPERIMENT_1, AGENT_GTA_TRACK_EXPERIMENT_2, AGENT_GTA_FAILURE_MINING
**Tasks:**

#### 6A. Multi-domain tracking results
- [ ] MOT17 val/test (pedestrian domain)
- [ ] DanceTrack val/test (non-rigid motion, appearance ambiguity)
- [ ] BDD100K MOT val (driving domain, weather/lighting variation)
- [ ] (Optional 4th) SportsMOT or UAVDT
- [ ] Report HOTA, MOTA, IDF1, IDSW for each
- [ ] Compare against: ByteTrack, OC-SORT, BoT-SORT (same detector where possible)
- [ ] Honest note: we are NOT comparing against GeneralTrack/MASA/Z-GMOT because we are NOT claiming algorithmic superiority. We compare against deployment-practical baselines.

#### 6B. XAI evaluation results
- [ ] Table: Explanation faithfulness (dominant-factor ablation rate) across benchmarks
- [ ] Table: ECE (detection uncertainty calibration) across benchmarks
- [ ] Table: Uncertainty-IDSW Spearman correlation and AUROC
- [ ] Table: IDSW cause prediction AUC (failure features -> IDSW)
- [ ] Table: Adaptive gating HOTA gain vs. fixed weights
- [ ] Figure: Reliability diagram (uncertainty calibration)
- [ ] Figure: Failure attribution pie chart per domain
- [ ] Figure: Cost decomposition case study (2-3 IDSW events with full audit trail)
- [ ] Figure: Shift-score timeline with TTA trigger events

#### 6C. Edge deployment results
- [ ] Table: FPS (burst and sustained) on Jetson Orin Nano for GTA-Track vs. ByteTrack vs. OC-SORT
- [ ] Table: HOTA at FP32 / FP16 / INT8 (quantization impact)
- [ ] Table: FPS vs. object count (scaling analysis)
- [ ] Figure: FPS vs. time (thermal profiling, 5-minute sustained run)
- [ ] Figure: Accuracy-latency Pareto curve (GTA-Track at different configs vs. baselines)
- [ ] Table: Memory footprint (model size, peak runtime memory)
- [ ] Table: Per-component latency breakdown (measured, not estimated)

#### 6D. Ablation study
- [ ] Bottom-up ablation: start from ByteTrack association, add components one at a time
  - +DIF appearance cost
  - +Uncertainty cost
  - +Spatial consistency cost
  - +Adaptive gating
  - +Sinkhorn (vs. Hungarian)
  - +DSD + BN-recalib TTA
- [ ] Report cumulative HOTA gain for each addition
- [ ] Identify the 2-3 components with the largest marginal gain -- these are the honest contributions

### Milestone 7: Writing (Weeks 6-9)
**Deliverable:** Complete paper draft
**Agents:** AGENT_GTA_TRACK_WRITER_1, AGENT_GTA_TRACK_WRITER_2, AGENT_GTA_SYSTEMS_NARRATIVE
**Tasks:**
- [ ] Write in systems paper format:
  - Introduction: "tracking decisions should be auditable" + "deployment claims should be measured"
  - Related Work: XAI in tracking (sparse), edge tracking (growing), multi-domain tracking
  - System Design: clean modular description, 12 components, design rationale
  - XAI Evaluation Framework: the metrics, not just the visualizations
  - Edge Deployment: the pipeline, not just the numbers
  - Experiments: results with honest analysis
  - Failure Analysis: where the system breaks and why
  - Conclusion: what we learned, not what we claim
- [ ] Page budget: 8 pages (WACV/ACCV/BMVC) or 14 pages (TITS/PR journal)
- [ ] Supplementary: full cost decomposition logs, additional case studies, thermal curves

### Milestone 8: Review Loops (Weeks 8-10)
**Deliverable:** Revised paper passing internal review
**Agents:** AGENT_GTA_TRACK_REVIEWER_1, AGENT_GTA_TRACK_REVIEWER_2, AGENT_GTA_TRACK_REVIEWER_3
**Tasks:**
- [ ] Internal review round 1: systems paper checklist (see Section 10)
- [ ] Internal review round 2: XAI claims audit (is every claim backed by a metric?)
- [ ] Internal review round 3: deployment claims audit (is every number measured?)
- [ ] Address all review comments
- [ ] Final proofread

---

## 4. Agent Assignment

### 20 Agents Mapped to Roles

| Agent | Role | Primary Milestone | Key Deliverable |
|-------|------|-------------------|-----------------|
| **AGENT_GTA_TRACK_PLANNER** | Overall coordination, timeline management | All | This plan; weekly status |
| **AGENT_GTA_TRACK_PROGRESS_AUDITOR** | Track milestone completion, flag delays | All | Weekly progress reports |
| **AGENT_GTA_TRACK_RESEARCH_1** | Related work survey: XAI in tracking | M1 | Related work section on XAI-tracking |
| **AGENT_GTA_TRACK_RESEARCH_2** | Related work survey: edge deployment in tracking | M1 | Related work section on edge-tracking |
| **AGENT_GTA_TRACK_RESEARCH_3** | Related work survey: multi-domain trackers | M1 | Related work section on cross-domain MOT |
| **AGENT_GTA_TRACK_METHOD_1** | Method simplification: strip codebase to 12 components | M2 | Clean runnable codebase |
| **AGENT_GTA_TRACK_METHOD_2** | Cost matrix + adaptive gating implementation | M2 | 4-term cost matrix with logging |
| **AGENT_GTA_TRACK_METHOD_3** | XAI instrumentation code | M4 | AssociationLog, failure attribution code |
| **AGENT_GTA_XAI_EVALUATOR** | Quantitative XAI evaluation | M4 | Faithfulness metrics, ECE, AUROC, cause-prediction AUC |
| **AGENT_GTA_EDGE_SYSTEMS** | TensorRT export, Jetson deployment, hardware profiling | M5 | Measured FPS tables, thermal curves |
| **AGENT_GTA_ENGINEERING_OPTIMIZER** | Code optimization, latency profiling, memory profiling | M2, M5 | Per-component latency breakdown, memory table |
| **AGENT_GTA_FAILURE_MINING** | IDSW forensics, failure case studies, failure attribution | M4, M6 | Case study figures, failure pie charts |
| **AGENT_GTA_SYSTEMS_NARRATIVE** | Paper story, framing, contribution positioning | M1, M7 | Paper outline, introduction draft, conclusion |
| **AGENT_GTA_TRACK_EXPERIMENT_1** | Multi-domain tracking experiments (MOT17, DanceTrack) | M6 | HOTA/MOTA/IDF1 tables for 2 benchmarks |
| **AGENT_GTA_TRACK_EXPERIMENT_2** | BDD100K experiments + ablation study | M6 | BDD100K results + bottom-up ablation table |
| **AGENT_GTA_TRACK_REVIEWER_1** | Internal review: systems paper quality | M8 | Review report with actionable fixes |
| **AGENT_GTA_TRACK_REVIEWER_2** | Internal review: XAI claims audit | M8 | Audit: every claim has a metric? |
| **AGENT_GTA_TRACK_REVIEWER_3** | Internal review: deployment claims audit | M8 | Audit: every number is measured? |
| **AGENT_GTA_TRACK_WRITER_1** | Paper writing: method + experiments sections | M7 | Draft of sections 3-5 |
| **AGENT_GTA_TRACK_WRITER_2** | Paper writing: introduction + related work + conclusion | M7 | Draft of sections 1-2, 6-7 |

### Agent Dependencies

```
M1: RESEARCH_1/2/3 + SYSTEMS_NARRATIVE --> paper outline
M2: METHOD_1/2 + ENGINEERING_OPTIMIZER --> clean codebase
M3: PLANNER (Go/No-Go decision based on M1+M2 outputs)
M4: XAI_EVALUATOR + FAILURE_MINING + METHOD_3 --> XAI code + metrics
M5: EDGE_SYSTEMS + ENGINEERING_OPTIMIZER --> hardware measurements
M6: EXPERIMENT_1/2 + FAILURE_MINING --> all result tables
M7: WRITER_1/2 + SYSTEMS_NARRATIVE --> paper draft
M8: REVIEWER_1/2/3 --> review reports --> WRITER_1/2 revisions
```

---

## 5. Critical Deliverables

### Deliverable 1: Real FPS Measurements on Jetson Orin Nano
**Owner:** AGENT_GTA_EDGE_SYSTEMS
**Acceptance criteria:**
- Sustained FPS measured over 5+ minutes (not burst)
- Thermal curve showing FPS degradation over time
- At least 3 different configurations profiled (FP32, FP16, INT8)
- Power consumption measured at each config
- Per-component latency breakdown (backbone, DIF, cost matrix, solver, overhead)
- All numbers are MEASURED on physical hardware, not estimated

**Format:**
```
| Config | FPS (burst, 0-60s) | FPS (sustained, 3-5min) | HOTA (MOT17) | Power (W) | Peak Memory (MB) |
|--------|--------------------|-----------------------|--------------|-----------|------------------|
| FP32   | ...                | ...                   | ...          | ...       | ...              |
| FP16   | ...                | ...                   | ...          | ...       | ...              |
| INT8   | ...                | ...                   | ...          | ...       | ...              |
```

### Deliverable 2: XAI Faithfulness Metrics
**Owner:** AGENT_GTA_XAI_EVALUATOR
**Acceptance criteria:**
- Dominant-factor ablation rate computed on 1000+ association decisions across 3 benchmarks
- ECE computed with reliability diagram on 3 benchmarks
- Uncertainty-IDSW Spearman correlation with p-value
- IDSW cause prediction AUC with 5-fold cross-validation
- Adaptive vs. fixed gating HOTA comparison with statistical test
- ALL metrics must be numbers, not visualizations. Visualizations are supplementary.

**Format:**
```
| Metric | MOT17 | DanceTrack | BDD100K |
|--------|-------|------------|---------|
| Faithfulness (ablation change rate) | ... | ... | ... |
| ECE | ... | ... | ... |
| Uncertainty-IDSW Spearman rho | ... | ... | ... |
| Uncertainty-IDSW AUROC | ... | ... | ... |
| Cause prediction AUC | ... | ... | ... |
| Gating: adaptive HOTA - fixed HOTA | ... | ... | ... |
```

### Deliverable 3: Multi-domain Tracking Results
**Owner:** AGENT_GTA_TRACK_EXPERIMENT_1/2
**Acceptance criteria:**
- Results on MOT17, DanceTrack, BDD100K (minimum 3 benchmarks)
- Comparison against ByteTrack, OC-SORT, BoT-SORT with same detector
- CRITICAL: simplicity baseline (YOLOv11 + ByteTrack, same training) included
- Bottom-up ablation showing marginal contribution of each component
- Honest reporting: if GTA-Track barely beats ByteTrack, say so

### Deliverable 4: Cost Decomposition Audit Trail with Failure Case Studies
**Owner:** AGENT_GTA_FAILURE_MINING
**Acceptance criteria:**
- 5+ fully annotated IDSW case studies with cost decomposition
- Each case study shows: cost breakdown, dominant factor, margin, root cause
- Aggregate failure attribution across each benchmark (pie chart)
- "Why matched" and "why NOT matched" examples
- Demonstrate the audit trail is actionable: "because 78% of IDSW are caused by X, the developer should do Y"

---

## 6. Venue Analysis

### Primary targets (ranked by fit)

#### 1. WACV Applications Track (BEST FIT)
- **Deadline:** Typically September (for March conference)
- **Fit:** Excellent. The Applications Track explicitly values deployment, practical systems, and real-world analysis. Systems papers with honest evaluation are welcomed. XAI angle adds novelty.
- **Risk:** Low. WACV Applications is not looking for algorithmic breakthroughs.
- **Page limit:** 8 pages + references
- **Strategy:** Emphasize deployment + XAI. De-emphasize tracking accuracy (we will not beat SOTA).

#### 2. IEEE Transactions on Intelligent Transportation Systems (TITS)
- **Deadline:** Rolling (journal)
- **Fit:** Very good. TITS values deployment on real hardware for transportation applications. BDD100K results + Jetson profiling directly relevant.
- **Risk:** Reviewers may want more transportation-specific evaluation (intersections, highways, etc.)
- **Page limit:** ~14 pages
- **Strategy:** Expand with more BDD100K analysis, traffic-specific failure modes, power consumption analysis for roadside deployment. Frame as "auditable tracker for intelligent transportation infrastructure."

#### 3. ACCV
- **Deadline:** Typically July (for December conference)
- **Fit:** Good. ACCV accepts well-executed systems work. Less competitive than CVPR/ECCV.
- **Risk:** Moderate. Some ACCV reviewers still expect novelty.
- **Page limit:** 14 pages (Springer LNCS)
- **Strategy:** Similar to WACV but with more method detail given the page budget.

#### 4. BMVC
- **Deadline:** Typically May (for November conference)
- **Fit:** Good. BMVC has a track record of accepting practical systems papers.
- **Risk:** Moderate. Quality varies by year.
- **Page limit:** 9 pages + references
- **Strategy:** Tight, focused paper. XAI + edge as dual contributions.

#### 5. Pattern Recognition (journal)
- **Deadline:** Rolling (journal)
- **Fit:** Good for thoroughness. PR values comprehensive evaluation and analysis.
- **Risk:** Long review cycle (6-12 months).
- **Page limit:** No strict limit (~15-20 pages typical)
- **Strategy:** Most thorough version. Include all ablations, all case studies, all hardware configs.

### Venue decision timeline
- By end of Week 2 (after Go/No-Go): select primary and backup venues
- If WACV deadline is September 2026: target that as primary
- If TITS is preferred (journal route): start submission process in Week 9

---

## 7. Experiments Specification

### 7.1 Benchmarks

| Benchmark | Domain | Why included | Shift type |
|-----------|--------|-------------|------------|
| MOT17 | Pedestrian, urban | Standard MOT benchmark; reviewer expectation | Baseline (minimal shift) |
| DanceTrack | Dancers, non-rigid | Appearance ambiguity, fast motion; tests association quality | Appearance shift, motion shift |
| BDD100K MOT | Driving, weather variation | Weather/lighting variation; tests robustness | Environment shift |
| (Optional) SportsMOT | Sports players, fast | High speed, similar appearance | Motion + appearance shift |

### 7.2 Baselines

| Baseline | Why included | How run |
|----------|-------------|---------|
| ByteTrack | Simplest competitive tracker; deployment reference | Same detector (YOLOv11 class-agnostic, same training data) |
| OC-SORT | Observation-centric; strong on DanceTrack | Same detector |
| BoT-SORT | Motion + appearance; strong overall | Same detector |
| YOLOv11 + ByteTrack (simplicity baseline) | Tests whether GTA-Track's added complexity is justified | Same training data, same augmentation, ByteTrack association |

**NOT including:** GeneralTrack, MASA, Z-GMOT. These are architecturally different systems targeting algorithmic novelty. We are NOT competing on that axis. If a reviewer requests them, we respond: "Our contribution is auditability and deployment, not algorithmic superiority over foundation-model-based trackers."

### 7.3 Metrics

**Tracking:** HOTA, MOTA, IDF1, IDSW, FP, FN
**XAI:** Faithfulness rate, ECE, Spearman rho, AUROC, cause-prediction AUC
**Deployment:** FPS (burst/sustained), latency per component, power (W), memory (MB), model size (MB)

### 7.4 Ablation Design (Bottom-Up)

Start from: YOLOv11 class-agnostic + IoU-only + Hungarian (= simplified SORT)

| Step | Added component | Expected HOTA gain | Narrative |
|------|----------------|-------------------|-----------|
| 0 | Baseline (IoU + Hungarian) | -- | Starting point |
| +1 | + DIF appearance cost | +2-5% | Appearance matching helps |
| +2 | + EKF motion (W2 cost) | +1-3% | Better motion model |
| +3 | + Spatial consistency cost | +0.5-1% | Geometric context helps in dense scenes |
| +4 | + Uncertainty cost + adaptive gating | +0.5-2% | Uncertainty-aware association |
| +5 | + Sinkhorn (replace Hungarian) | +0-1% | Soft assignment may help in ambiguous cases |
| +6 | + DSD + BN-recalib TTA | +0.5-2% on shift sequences | Adaptation to distribution shift |

**If total gain over baseline is < 3% HOTA:** the system has no value. Report honestly and focus the paper on the XAI + deployment contributions.

**If gain is concentrated in 2-3 components:** focus the narrative on those and present the rest as optional modules.

---

## 8. Go/No-Go Decision (End of Week 2)

### GO conditions (ALL must be met)

| Criterion | How to verify | Owner |
|-----------|---------------|-------|
| Jetson Orin Nano hardware is physically accessible | Can SSH into the device and run a test inference | AGENT_GTA_EDGE_SYSTEMS |
| Simplified 12-component pipeline runs end-to-end on server | HOTA on MOT17 val is computed | AGENT_GTA_TRACK_METHOD_1 |
| GTA-Track beats simplicity baseline by > 3% HOTA on at least 1 benchmark | Compare HOTA: GTA-Track vs. YOLOv11 + ByteTrack | AGENT_GTA_TRACK_EXPERIMENT_1 |
| XAI instrumentation produces non-trivial output | Cost decomposition logs are generated; at least 1 faithfulness metric is computable | AGENT_GTA_XAI_EVALUATOR |
| CSP paper does NOT already cover the XAI/deployment angle | Confirm no overlap with CSP direction | AGENT_GTA_TRACK_PLANNER |

### NO-GO conditions (ANY triggers NO-GO)

| Criterion | Consequence |
|-----------|------------|
| No Jetson hardware access within 2 weeks | Cannot write deployment paper; redirect effort to CSP |
| GTA-Track does not beat simplicity baseline by > 3% HOTA | System adds complexity without benefit; redirect effort to CSP |
| XAI metrics are all decorative (no faithfulness, no calibration) | XAI contribution is fake; not publishable |
| CSP paper already covers deployment/XAI | Overlap; this branch has no unique contribution |
| Team capacity is insufficient (< 2 people available) | Better to focus on CSP |

### CONDITIONAL-GO
If hardware is available but HOTA gain is marginal (1-3%):
- Pivot to pure XAI + deployment paper
- Contribution becomes: "how to make ANY tracker auditable" + "honest edge profiling methodology"
- Apply framework to ByteTrack and OC-SORT as well (not just GTA-Track)
- This becomes a toolkit/methodology paper rather than a tracker paper

---

## 9. Risk Registry

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| No Jetson hardware | Medium | Fatal | Borrow/rent from lab; cloud GPU with Jetson container (less credible) |
| INT8 quantization destroys DIF features | Medium | High | Mixed precision (backbone INT8, DIF FP16); QAT |
| Simplicity baseline matches GTA-Track | Medium | High | Pivot to CONDITIONAL-GO plan (toolkit paper) |
| DanceTrack results are weak (RAH removed) | Medium | Medium | Increase DIF dim; add spatial consistency; accept honest results |
| Thermal throttling makes sustained FPS below target | Low-Medium | Medium | Active cooling; report both burst and sustained honestly |
| XAI faithfulness rate is too low (< 50%) | Low | High | Debug cost matrix; check for numerical issues; report honestly with analysis |
| ECE is too high (> 0.15) | Medium | Medium | Apply post-hoc calibration (temperature scaling); report both raw and calibrated |
| Reviewer demands GeneralTrack/MASA comparison | High | Medium | Prepare response: "different contribution axis (systems, not algorithms)" |
| BDD100K annotations are too sparse for meaningful eval | Low | Medium | Use BDD100K val with dense annotation subset |

---

## 10. Review Loop Policy (Systems/Deployment Paper)

### Internal Review Checklist

#### Review Round 1: Systems Paper Quality (AGENT_GTA_TRACK_REVIEWER_1)
- [ ] Does the paper tell a clear systems story (not a methods story)?
- [ ] Is the system diagram clear and does it show all components?
- [ ] Is the design rationale explicit for every component? (Why THIS component for THIS purpose?)
- [ ] Does the paper acknowledge what it does NOT do?
- [ ] Is the related work positioned correctly? (We are not competing with MASA/GeneralTrack on algorithms)
- [ ] Are the contribution bullets accurate and modest?

#### Review Round 2: XAI Claims Audit (AGENT_GTA_TRACK_REVIEWER_2)
- [ ] Is every XAI claim backed by a quantitative metric?
- [ ] Is there a faithfulness evaluation (not just visualization)?
- [ ] Are the visualizations necessary for understanding, or decorative?
- [ ] Does the paper avoid vague XAI language ("transparent," "interpretable," "explainable") without operational definition?
- [ ] Does the paper pass the "so what?" test for every explanation? (What would the user DO with this information?)
- [ ] Are failure cases shown alongside success cases?
- [ ] Is the audit trail actionable? (Does it tell a developer where to improve?)

#### Review Round 3: Deployment Claims Audit (AGENT_GTA_TRACK_REVIEWER_3)
- [ ] Is every FPS number measured on real hardware (not estimated)?
- [ ] Are sustained FPS numbers reported (not just burst)?
- [ ] Is thermal behavior reported?
- [ ] Is power consumption reported?
- [ ] Is quantization impact on accuracy reported?
- [ ] Are memory requirements reported?
- [ ] Is there a fair comparison on the same hardware against baselines?
- [ ] Does the paper avoid saying "real-time" without defining the FPS threshold?
- [ ] Is the TensorRT export pipeline described clearly enough to reproduce?

### External Review Anticipation

**Likely reviewer objection 1:** "This is just ByteTrack with a few extra heads. Where is the novelty?"
**Prepared response:** The contribution is not the tracking algorithm. The contribution is the auditable association framework (with quantitative faithfulness evaluation) and the honest edge deployment analysis. ByteTrack produces opaque association decisions; GTA-Track produces auditable ones. We quantify this difference with faithfulness metrics.

**Likely reviewer objection 2:** "The tracking results are not SOTA."
**Prepared response:** We do not claim SOTA tracking. We claim auditable tracking with deployment profiling. The tracking accuracy is competitive with deployment-practical baselines (ByteTrack, OC-SORT) while adding auditability and domain-shift awareness.

**Likely reviewer objection 3:** "The XAI evaluation is application-specific. Does it generalize?"
**Prepared response:** The cost-decomposition audit trail and faithfulness evaluation are applicable to ANY cost-based tracker. We demonstrate on GTA-Track but the methodology extends to DeepSORT, OC-SORT, BoT-SORT, or any method with a decomposable cost matrix.

---

## 11. File Structure

```
GTA_Track_bad-results/GTA_Track/
  plans/
    gta_plan.md                    <-- THIS FILE
  code/
    tracker/
      gta_track.py                 # Main tracker (12 components)
      cost_matrix.py               # 4-term decomposable cost
      adaptive_gating.py           # Entropy/shift-aware weights
      sinkhorn.py                  # Sinkhorn OT solver
      dsd.py                       # Domain Shift Detector
      tta.py                       # BN-recalibration TTA
    xai/
      association_logger.py        # AssociationLog dataclass + logging
      faithfulness_eval.py         # Dominant-factor ablation test
      calibration_eval.py          # ECE, reliability diagram
      failure_attribution.py       # IDSW forensics, cause labeling
      cause_prediction.py          # Logistic regression on cause features
    deployment/
      onnx_export.py               # ONNX export script
      tensorrt_build.py            # TensorRT INT8 conversion
      jetson_benchmark.py          # FPS measurement with thermal logging
      power_profile.py             # Power consumption logging
    experiments/
      run_mot17.py
      run_dancetrack.py
      run_bdd100k.py
      run_ablation.py
      run_simplicity_baseline.py
  paper/
    main.tex                       # Systems paper format
    figures/
      system_diagram.pdf
      cost_decomposition_example.pdf
      reliability_diagram.pdf
      thermal_curve.pdf
      failure_case_studies.pdf
    tables/
      tracking_results.tex
      xai_metrics.tex
      edge_profiling.tex
      ablation.tex
```

---

## 12. Timeline Summary

| Week | Milestone | Key Output |
|------|-----------|------------|
| 1 | M1: Narrative + M2 start | Paper outline, contribution bullets |
| 2 | M2: Simplification + M3: Go/No-Go | Clean codebase, simplicity baseline result, GO/NO-GO decision |
| 3 | M4 start + M5 start | XAI instrumentation code, ONNX export |
| 4 | M4 complete + M5 in progress | XAI metrics on val set, TensorRT deployment in progress |
| 5 | M5 complete + M6 start | Measured FPS tables, experiments starting |
| 6 | M6 in progress + M7 start | Results coming in, paper writing starts |
| 7 | M6 complete | All result tables finalized |
| 8 | M7 in progress + M8 round 1 | Full draft, first internal review |
| 9 | M8 rounds 2-3 | Revised draft after XAI and deployment audits |
| 10 | Final revision | Camera-ready or submission |

**Total timeline:** 10 weeks from start to submission.

---

## 13. Success Criteria for the Paper

The paper is successful if:

1. **Every tracking decision has an auditable cost decomposition** with a dominant-factor label that is faithful (changes the assignment when ablated) in > 60% of cases.
2. **Detection uncertainty is calibrated** with ECE < 0.12 on at least 2 benchmarks.
3. **Failure attribution is predictive:** IDSW cause features predict IDSW events with AUC > 0.65.
4. **Real FPS is measured** on Jetson Orin Nano: sustained > 25 FPS with INT8.
5. **GTA-Track beats the simplicity baseline** by > 3% HOTA on at least 1 benchmark.
6. **Honest analysis is provided** for cases where GTA-Track does NOT beat baselines.
7. **No overclaiming:** no "state-of-the-art," no "novel algorithm," no "generalization bound."

---

## 14. What This Paper Does NOT Do (Explicit Scope Boundaries)

| Out of scope | Why | Where it belongs |
|-------------|-----|-----------------|
| Multi-axis evaluation protocol (7-way experiment) | That is GMOT-Bench's contribution | GMOT-Bench paper |
| Compositional selective prediction | That is CSP's contribution | CSP paper |
| Algorithmic novelty over GeneralTrack/MASA | We are not competing on that axis | Not our paper |
| Formal generalization bound | Mock reviews killed this; decorative theory | Deleted |
| IDSW heuristic formula | Same | Deleted |
| Jetson Nano Lite tier | Marginal value; nearly equivalent to ByteTrack | Dropped unless easy to include |
| Open-vocabulary tracking | Requires text conditioning; not our architecture | Not our paper |
| Training recipe contribution | Domain-balanced sampling, augmentation are standard | Not claimed |

---

*End of GTA_Track Plan. This document is the single source of truth for the GTA_Track systems/XAI/edge deployment paper direction.*
