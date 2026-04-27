# AuditTrack: Combined Round 1 Reviews

**Paper:** AuditTrack: Auditable Multi-Object Tracking with Per-Decision Cost Decomposition and Verified Edge Deployment
**Target venue:** WACV 2027 Applications Track
**Draft version:** v1 (all results TBD)
**Review date:** 2026-04-21

---

## Review 1: Systems Reviewer (WACV Applications Track)

### Score: 6/10

### Summary

The paper proposes AuditTrack, a tracking-by-detection system that wraps standard components (YOLOv11, Kalman filter, ByteTrack two-stage Hungarian assignment) with an auditable instrumentation layer. The system logs per-decision cost decompositions, classifies failures into 11 root-cause categories, and provides a verified edge deployment profile on Jetson Orin Nano. The framing is explicitly as a systems paper rather than a methods paper.

### Strengths

1. **Clear problem identification.** The transparency gap in MOT is real. Practitioners do spend significant time debugging ID switches through frame-by-frame visual inspection. The paper identifies a genuine deployment pain point that no existing tracker addresses systematically.

2. **Well-structured system design.** The two deployment variants (Full/Edge) are practical. The three logging levels (Full/Compact/Off) show engineering awareness of the overhead-auditability trade-off. The seven-stage pipeline is cleanly articulated with each component's role well-defined.

3. **Comprehensive benchmarking plan.** Seven deployment configurations (Table 4) covering edge vs. server, logging levels, and power modes. The measurement protocol (100-frame warm-up, 1000-frame timed run, cuda.synchronize, 3 trials, thermal stability) is rigorous. Per-component latency breakdown is valuable and rarely reported in MOT papers.

4. **Reproducibility commitment.** The reproducibility checklist (SHA256 checksums for model files, exact software versions, benchmark scripts) goes beyond what most systems papers provide. This is commendable.

5. **Honest scope declaration.** Section 3.1 explicitly states "the novelty is not in the components themselves but in the auditable instrumentation," and Section 5 acknowledges limitations clearly. This sets correct expectations.

### Weaknesses

1. **No results.** Every numerical cell in the paper is [TBD]. It is impossible to evaluate whether the system actually works. The paper is currently a research plan, not a research paper. This is the single most critical issue.

2. **The core "system" is thin.** Stripping away the audit logging, AuditTrack-Full is ByteTrack with a 3-term weighted linear cost (IoU + cosine appearance + confidence). This is not architecturally novel; similar weighted cost functions appear in DeepSORT and BoT-SORT. The audit logging itself is structured printf-style recording of values that already exist in any cost-based tracker's inner loop. The engineering contribution needs stronger justification for why this required a paper rather than a well-documented open-source release.

3. **Missing end-to-end system evaluation.** A systems paper should demonstrate the system being used. Where is the use case where a practitioner used the audit trail to diagnose and fix a real tracking failure? A case study -- even synthetic -- showing "audit trail identified appearance ambiguity as root cause -> we increased w_app -> IDSW dropped by X%" would make the system contribution tangible. Currently the paper describes the tool but does not show it being used.

4. **Baseline selection lacks depth.** ByteTrack, OC-SORT, and BoT-SORT are strong baselines, but they are all tracking-by-detection with hand-crafted association. No learning-based tracker (e.g., QDTrack, UniTrack, or transformer-based trackers like MOTRv2) is included. For a 2027 submission, the baseline set feels dated.

5. **Edge variant is underspecified for real deployment.** The edge variant disables appearance and uses IoU-only cost. The "audit" on edge reduces to logging a single IoU value per match, which provides minimal diagnostic value. The paper should address: what does "auditability" mean when the cost function has only one term?

### Required Changes

1. **Complete all experiments and fill in every [TBD] cell.** No exceptions. A systems paper with no measured numbers is not reviewable.
2. **Add an end-to-end diagnostic use case** demonstrating the audit trail being used to identify a problem and guide a fix. This should be a concrete worked example, not a hypothetical.
3. **Add at least one learning-based tracker baseline** (e.g., QDTrack or a transformer-based tracker) to demonstrate that the transparency gap exists even in modern systems.
4. **Discuss what "auditability" means for the edge variant** where cost decomposition reduces to a single term.

---

## Review 2: XAI Reviewer

### Score: 5/10

### Summary

The paper claims an XAI contribution via per-decision cost decomposition and quantitative faithfulness evaluation. Four metrics (ablation rate, consistency, completeness, failure-prediction AUROC) are proposed, and the comparison includes Grad-CAM, random attribution, and uniform attribution baselines. The XAI evaluation protocol is detailed in the supporting GTA_XAI_EVAL document.

### Strengths

1. **Quantitative XAI evaluation is valuable.** Most XAI papers in vision rely on qualitative saliency maps. Proposing four quantitative metrics (AR, EC, CP, AUROC) for evaluating tracking explanations is a genuine methodological contribution. The metrics are well-defined with clear mathematical formulations.

2. **Honest Grad-CAM comparison framing.** The paper acknowledges explicitly that the Grad-CAM comparison is "deliberately asymmetric" -- Grad-CAM explains detection (spatial), while AuditTrack explains association (cost decomposition). This intellectual honesty is appreciated.

3. **Failure attribution taxonomy is well-structured.** The 11-category taxonomy with 4 IDSW + 4 Loss + 3 FP categories is comprehensive. The rule-based classification with fixed priority ordering ensures reproducibility. The validation via cause-prediction logistic regression (AUC target > 0.65) is a reasonable check.

4. **Stratified analysis planned.** The XAI evaluation protocol includes stratification by margin bins and dominant fraction, which will provide nuanced insights rather than just aggregate numbers.

### Weaknesses

1. **Cost decomposition is "just logging," not explanation.** The central claim -- "the explanation IS the computation" -- is philosophically interesting but scientifically weak. Any weighted linear combination can be decomposed into its terms; this is arithmetic, not explanatory AI. A weighted sum of interpretable features has been standard practice since linear regression. The paper needs to articulate what makes this an XAI contribution beyond structured logging of intermediate values that any engineer could add to any cost-based tracker in 50 lines of code.

2. **The faithfulness metrics are partially tautological.** Ablation Rate measures whether removing a cost component changes the assignment. But in a weighted linear cost, removing the largest-weighted term *should* change the output -- this tests the arithmetic of weighted sums, not the explanatory power of the decomposition. Completeness measures whether one term dominates -- but with weights (0.50, 0.35, 0.15), IoU will almost always dominate by construction. The metrics validate the cost function's structure, not the value of explaining it. The paper conflates "faithful to the computation" with "useful as an explanation."

3. **No user study or downstream utility evaluation.** XAI is ultimately about helping humans understand decisions. There is no user study asking practitioners whether the audit trail helped them diagnose failures faster than manual inspection. There is no measurement of time-to-diagnosis with vs. without the audit trail. Without human evaluation, the XAI claim remains unvalidated in the dimension that matters most.

4. **Failure attribution thresholds are arbitrary.** The 11-category taxonomy uses hardcoded thresholds (cosine distance < 0.15, IoU > 0.2, margin < 0.05, confidence < tau_high, boundary < 20px). These are not justified empirically. Different thresholds would produce different failure distributions. No sensitivity analysis is planned for these thresholds. The priority ordering (e.g., detector_noise before threshold_mismatch before appearance_ambiguity for IDSW) is also unjustified -- why should detector noise take priority over threshold mismatch?

5. **AUROC target of 0.65 is low.** A logistic regression achieving AUC 0.65 on a binary prediction task means the features are weakly predictive. The paper frames this as "confirming that the categories capture real failure structure," but AUC 0.65 is barely above chance for a structured prediction task. If the explanations were genuinely capturing failure mechanisms, AUC > 0.80 would be expected.

6. **Missing comparison to post-hoc XAI on the association itself.** The paper compares to Grad-CAM on the detector, which is acknowledged as an apples-to-oranges comparison. A fairer comparison would be SHAP or LIME applied directly to the association cost function (treating it as a function from features to match decisions). This comparison is absent.

### Required Changes

1. **Articulate the XAI contribution beyond structured logging.** Explain precisely what AuditTrack provides that adding print statements to ByteTrack's cost matrix loop would not. If the answer is "the taxonomy and quantitative evaluation methodology," then reframe the contribution accordingly.
2. **Add a sensitivity analysis for failure attribution thresholds.** Vary the 11-category thresholds by +/-50% and report how the failure distribution changes. If it is highly sensitive, acknowledge this as a limitation.
3. **Either add a user study or explicitly de-scope the XAI claim.** If a user study is infeasible, reframe the contribution as "structured failure diagnostics" rather than "explainability."
4. **Consider adding SHAP/LIME applied to the association cost** as a more direct XAI comparison than Grad-CAM on the detector.

---

## Review 3: Edge Deployment Reviewer

### Score: 6/10

### Summary

The paper targets deployment on Jetson Orin Nano (8 GB) with INT8 quantization, claiming real-time FPS with compact audit logging overhead. The edge pipeline specification (GTA_EDGE_PIPELINE) is detailed and the measurement protocol is well-defined.

### Strengths

1. **Rigorous measurement protocol.** 100-frame warm-up, 1000-frame timed run with cuda.synchronize(), 3 independent trials, nanosecond-resolution timing, and reporting of p50/p95/p99 latency percentiles. This is how edge deployment should be measured, and it exceeds the rigor of most MOT papers that report only burst FPS.

2. **Thermal stability testing.** A 10-minute continuous run with tegrastats logging at 1 Hz is excellent practice. Reporting sustained FPS vs. burst FPS and logging throttling events is critical for real deployment but rarely done in research papers.

3. **Comprehensive metrics.** Reporting FPS (mean, p50, p95, p99), per-component latency breakdown, peak GPU memory, RSS, mean/peak power draw, and thermal behavior provides a complete deployment profile. The audit logging overhead is isolated by comparing configs A (compact logging) vs B (no logging).

4. **Well-designed contingency plans.** The fallback strategies for FPS < 30 (resolution reduction, frame-skip, model downgrade) and INT8 accuracy drop > 1.5 points (re-calibration, mixed precision) show engineering maturity.

5. **Memory budget is realistic.** The estimated < 200 MB runtime footprint on an 8 GB device is comfortable. The breakdown by component (engine, context, tensors, buffers) is useful.

### Weaknesses

1. **No measured results.** All performance numbers in the edge section are targets/estimates. The paper cannot be evaluated on its edge claims until actual measurements are provided. The distinction between "target" and "measured" is the entire point of the paper's deployment contribution.

2. **FPS targets may be optimistic for dense scenes.** The target table (Section 4 of GTA_EDGE_PIPELINE) projects 28-45 FPS for very dense scenes (100+ objects). MOT20 has >100 objects/frame. The Hungarian algorithm is O(n^3), and with 120 tracks x 150 detections, the assignment step alone could exceed the budget. The paper needs to report per-component latency broken down by scene density, not just aggregate FPS.

3. **What happens if measured FPS is 25 instead of 40?** The contingency plan says "frame as near-real-time." But the abstract and introduction frame the edge contribution as "real-time" deployment. If the system cannot sustain 30 FPS in representative scenes, the claims need significant revision. The paper should present results at multiple density levels and be explicit about which scenarios achieve real-time and which do not.

4. **INT8 quantization pipeline is entirely standard.** ONNX export + TensorRT INT8 with entropy calibration is the default pipeline provided by Ultralytics and NVIDIA documentation. The calibration uses 500 images, which is standard practice. There is no quantization-aware training, no custom calibration strategy, no novel compression technique. The deployment contribution is measurement, not methodology -- which is valid but should be stated more clearly.

5. **Single edge device tested.** Only Jetson Orin Nano is tested. For a deployment paper, testing on at least two edge platforms (e.g., Orin Nano + Orin NX, or Orin Nano + Raspberry Pi with Hailo-8) would strengthen the generalization claim. As-is, the results are specific to one hardware configuration.

6. **Benchmarking on a single sequence.** MOT17-02 (moderate density, ~30 objects) is the benchmarking sequence. This is not representative of MOT20 (very dense) or BDD100K (driving, different object sizes/speeds). FPS should be reported on sequences from each benchmark dataset to show how performance scales.

### Required Changes

1. **Complete all hardware measurements** and replace every target/estimate with actual measured values.
2. **Report FPS across multiple scene densities** -- at minimum one sparse, one moderate, and one dense sequence. Do not claim "real-time" if dense scenes fall below 30 FPS.
3. **Report per-component latency breakdown by scene density** to show where the bottleneck is as the number of objects increases (detection vs. association vs. logging).
4. **Clearly distinguish the deployment contribution as measurement/profiling** rather than a novel deployment methodology.

---

## Review 4: Manuscript Quality Reviewer

### Score: 5/10

### Summary

The paper is well-organized with clear section structure, but it is fundamentally incomplete -- every experimental result is [TBD]. The writing quality is strong at the sentence level, but several structural and conceptual issues need attention.

### Strengths

1. **Clear narrative arc.** The Introduction flows logically: transparency gap -> consequences for deployment -> existing XAI insufficient -> AuditTrack solution -> four contributions. The reader knows what to expect and why each section exists.

2. **Well-organized experimental plan.** The experiment section is structured with clear tables, defined metrics, fair comparison protocols (shared detections), and variance reporting (3 seeds). The supporting experiment pipeline document is exceptionally detailed.

3. **Honest limitations section.** Section 5 discusses five concrete limitations: Hungarian non-locality, GT-dependence of failure attribution, edge appearance trade-off, fixed cost weights, and scope. This is more thorough than most submitted papers.

4. **Strong reproducibility provisions.** Software versions, SHA256 checksums, power mode specifications, and benchmark script hashes. The supplementary plan includes per-sequence results, thermal curves, and a failure gallery. This level of reproducibility detail is excellent.

### Weaknesses

1. **Entirely placeholder results.** This is not a reviewable paper -- it is an extended research proposal. Every table, every figure, and every quantitative claim is [TBD]. The Discussion section (4.2) contains statements like "AuditTrack-Full is expected to achieve..." which is speculation, not science. No reviewer can assess whether the contributions are validated.

2. **Overclaiming in the abstract.** The abstract states "AuditTrack achieves tracking accuracy competitive with standard baselines while providing auditable decisions that no existing tracker offers." This is stated as fact, but no results support it. Phrases like "all measurements, audit logs, and deployment profiles will be released publicly" belong in a camera-ready, not a draft with zero measurements.

3. **Related work has notable gaps.**
   - No discussion of interpretable-by-design systems in other domains (e.g., interpretable neural networks, concept bottleneck models). The "explanation IS the computation" framing has antecedents in the interpretable ML literature.
   - No discussion of operational monitoring / MLOps tools that log model decisions (e.g., model cards, datasheets, logging frameworks). AuditTrack's audit logging resembles MLOps monitoring infrastructure.
   - Missing recent tracking papers (2024-2025): no mention of tracking-with-anything approaches, foundation-model-based trackers, or recent transformer-based MOT methods.
   - The reference list stops at 2024 entries, but the paper targets WACV 2027. Two years of literature is missing.

4. **Unbalanced section lengths.** Section 3 (System description) is appropriately detailed. Section 4 (Experiments) is extensive but empty. Section 5 (Discussion) is half a page. Section 2 (Related Work) has only three short subsections. For an 8-page paper, the Related Work needs expansion and the Discussion needs substance once results are available.

5. **Figures are all placeholders.** Five figures are promised (system architecture, cost decomposition example, failure distribution, deployment bars, ablation curves) but none exist. Figures are critical for a systems paper -- the system architecture diagram alone could significantly improve readability.

6. **The title is too long.** "Auditable Multi-Object Tracking with Per-Decision Cost Decomposition and Verified Edge Deployment" is 13 words. Conference titles should be 8-10 words maximum. Consider: "AuditTrack: Auditable Multi-Object Tracking with Cost Decomposition" or "AuditTrack: Transparent Multi-Object Tracking for Edge Deployment."

7. **Internal inconsistency: training epochs.** The experiment pipeline specifies 300 epochs for detector training, but the edge pipeline specifies 80 epochs. This discrepancy needs resolution.

### Required Changes

1. **Complete all experiments before resubmission.** This is non-negotiable. Replace every [TBD] with measured values.
2. **Expand Related Work** to cover: (a) interpretable-by-design ML systems, (b) MLOps decision logging, (c) 2024-2025 tracking methods.
3. **Create all figures.** At minimum: system architecture diagram and one concrete cost decomposition example with real data.
4. **Resolve the training epochs inconsistency** (300 in experiment pipeline vs. 80 in edge pipeline).
5. **Remove or qualify all unsupported claims** -- especially in the abstract. Replace "achieves" with "targets" or "aims to achieve" until results are available.

---

## Meta-Assessment

### 1. Average Score Across 4 Reviews

| Reviewer | Score |
|----------|:-----:|
| Systems Reviewer | 6/10 |
| XAI Reviewer | 5/10 |
| Edge Deployment Reviewer | 6/10 |
| Manuscript Quality Reviewer | 5/10 |
| **Average** | **5.5/10** |

### 2. Fatal Issues

**YES -- one fatal issue:**

- **FATAL: No experimental results.** Every quantitative cell in the paper is [TBD]. This is not a reviewable paper in its current state. No venue will accept a paper where all results are placeholders. This single issue makes the paper unsubmittable regardless of all other qualities.

**Near-fatal issues:**

- **The XAI contribution may be viewed as trivial.** Logging a weighted linear combination's terms is arithmetic decomposition, not a novel XAI method. If reviewers perceive this as "just logging," the paper's primary novelty claim collapses. The failure attribution taxonomy and quantitative faithfulness evaluation methodology are the stronger XAI contributions and should be foregrounded.

- **The edge contribution is measurement, not method.** Running a standard TensorRT INT8 pipeline on a Jetson is well-documented engineering. The contribution is the thorough measurement profile and audit overhead quantification, which is legitimate for an applications track paper but needs to be framed precisely.

### 3. Top 3 Required Changes (Priority Order)

1. **Complete ALL experiments and replace every [TBD] with measured values.** This includes tracking performance (Table 1), XAI faithfulness (Table 2), failure attribution (Table 3), edge deployment (Table 4), and ablations (Table 5). Create all placeholder figures with real data.

2. **Strengthen the XAI contribution.** Either (a) add a user study demonstrating that the audit trail helps practitioners diagnose failures faster, (b) add SHAP/LIME on the association cost as a direct XAI comparison, or (c) reframe the contribution as "structured failure diagnostics with quantitative validation" rather than "explainability." Add sensitivity analysis for the 11-category taxonomy thresholds.

3. **Add an end-to-end diagnostic use case.** Show the audit trail being used to identify a root cause and guide a system improvement (e.g., "audit trail reveals 78% of DanceTrack IDSW are appearance ambiguity -> increase w_app -> IDSW reduced by X%"). This transforms the paper from describing a tool to demonstrating its value.

### 4. Is This Viable for WACV 2027 Applications Track?

**Conditionally YES.** The paper targets the right venue. WACV Applications Track values practical systems with clear deployment stories over algorithmic novelty. The paper's strengths -- rigorous edge measurement protocol, reproducibility provisions, practical failure attribution -- align well with the track's priorities. However:

- The paper must have complete results. A resubmission with all [TBD] cells filled is a prerequisite.
- The XAI framing needs careful calibration. Overclaiming "explainability" for what is essentially structured logging will draw reviewer skepticism. Framing it as "auditable tracking with quantitative diagnostics" is safer and more defensible.
- The competitive tracking performance claim must hold. If AuditTrack-Full drops more than 2-3 HOTA points below ByteTrack/OC-SORT, the "competitive accuracy" narrative fails, and the paper becomes "we added logging but it made tracking worse."
- If the edge variant cannot sustain 30 FPS, the "real-time edge deployment" narrative needs honest revision.

### 5. Estimated Acceptance Probability if Experiments Succeed

| Scenario | Probability | Conditions |
|----------|:-----------:|-----------|
| Best case | 40-50% | All targets met (HOTA competitive within 1pt, AR > 0.60, edge FPS > 35, AUROC > 0.70), strong figures, end-to-end use case added, XAI framing refined |
| Expected case | 25-35% | Most targets met, some metrics slightly below target (e.g., AUROC 0.62, edge FPS 28-32), adequate figures, no user study |
| Worst case | 10-15% | Several targets missed (HOTA drops 3+ pts, AR < 0.50, edge FPS < 25), reviewers perceive XAI as trivial logging, no use case demonstration |

**Key risk factors for acceptance:**
- WACV acceptance rates are typically 35-40%. An applications track paper needs to demonstrate clear practical value.
- The paper combines three contributions (systems/XAI/edge), which is ambitious. If any one leg fails (e.g., XAI metrics below target), the paper's narrative weakens significantly.
- The strongest competitive advantage is the failure attribution taxonomy and its validation -- this is genuinely novel for MOT. Foregrounding this over the cost decomposition logging would strengthen the paper.
- The lack of a user study or downstream utility demonstration is a significant gap for an XAI-claiming paper. Adding even a small-scale study (N=5-10 practitioners) would substantially improve acceptance odds.

---

*End of Round 1 Combined Review.*
