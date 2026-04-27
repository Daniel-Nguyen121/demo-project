# AuditTrack v4 Full Paper Review: 7-Perspective Analysis

**Reviewed document:** `AUDITTRACK_FULL_LATEX_v4.tex`
**Supporting documents:** `AUDITTRACK_SCOPE_BOUNDARY.md`, `AUDITTRACK_LATEX_REFACTOR_LOG.md`
**Date:** 2026-04-22
**Review round:** 4 (post framework-rewrite)

---

## R1: Systems Reviewer

**Score: 7.5/10**

**Top strength:** The 3-layer architecture (abstraction -> adapters -> engine) is clean and follows well-known software engineering patterns (Adapter pattern, explicitly cited via Gamma et al.). The separation of concerns is genuine: the abstraction layer defines what signals are needed, adapters extract them per-tracker, and the engine is tracker-agnostic. The variable-width cost decomposition (K components, varying by tracker) is an elegant design choice that avoids forcing all trackers into a fixed schema.

**Top weakness:** The paper describes the architecture textually but all figures are placeholder boxes. For a framework paper, the architecture diagram (Figure 1) is absolutely critical and its absence (even as a placeholder description) makes it impossible to evaluate the visual clarity of the system design. Additionally, the paper does not discuss failure modes of the framework itself---what happens if an adapter is implemented incorrectly? There is no validation beyond byte-identical output checking; the framework lacks self-diagnostic capabilities (e.g., detecting when an adapter returns inconsistent cost matrices).

**Notes:**
- The 7-tracker coverage spanning 2016 (SORT) to 2023 (Deep OC-SORT) is convincing for the SORT-family claim.
- The adapter line counts (50-100 lines) are credible and suggest genuinely thin wrappers.
- The `AuditableTracker` interface with 7 abstract methods is well-scoped---not too many (over-specified) or too few (under-specified).
- The cost component availability matrix (Table 1) is an excellent addition that makes the variable-width design concrete.
- Monkey-patching requirements (mentioned in supplementary Table S1) could be a maintenance burden; this deserves a brief discussion in the main paper.

---

## R2: XAI Reviewer

**Score: 7.0/10**

**Top strength:** The "structural faithfulness" argument is philosophically well-grounded. The CBM analogy---"the explanation IS the decision"---is precise and well-articulated. The distinction from post-hoc methods (Grad-CAM, SHAP, LIME) is sharp: those methods approximate; AuditTrack reads actual values. The four-point argument in Section 3.5 (actual cost matrix, actual per-component matrices, actual weights, no surrogate) is compelling. The positioning table (Table 1) effectively highlights the gap.

**Top weakness:** The "structural faithfulness" claim, while compelling for the per-pair cost decomposition, does NOT extend cleanly to the failure attribution taxonomy. The 11-category taxonomy uses heuristic thresholds (IoU > 0.5, cosine distance < 0.1, visibility < 0.3, innovation norm > 3x, margin < 0.05) that are hand-tuned. This is a different kind of explanation---rule-based classification, not structural readout. The paper conflates these two levels of faithfulness. The cost decomposition is structurally faithful; the failure attribution is a heuristic layer on top. This distinction should be made explicit.

**Can this still be dismissed as "just logging"?** Partially resolved but not fully. The Discussion section addresses this proactively (good), but the defense relies heavily on the cross-tracker analysis capability, which has no results yet (all TBD). If the cross-tracker failure profiles turn out to be uninteresting (e.g., all trackers fail the same way because the shared detector dominates), the "just logging" criticism regains force. The paper needs the experimental results to complete this defense.

**Faithfulness metrics adequacy:**
- Ablation rate: Well-designed. Zeroing the dominant component and re-running Hungarian is the right test. Stratification by margin is a good addition.
- Consistency: Trivially 1.0 for deterministic systems (acknowledged). Perturbation consistency is a reasonable extension but somewhat weak---Gaussian noise on input frames affects the detector, not the association, so this tests detector robustness more than explanation consistency.
- Completeness: This metric (fraction with dominant > 50%) is informative but simplistic. A tracker with 3 roughly equal components would score low on completeness but still have faithful explanations.
- AUROC for cause-prediction: Good validation approach. Logistic regression on binary failure features is the right level of simplicity.

---

## R3: Edge Reviewer

**Score: 6.0/10**

**Top strength:** The demotion of edge deployment from a primary contribution to a subsection and supplementary table is the right call. The three audit modes (full/compact/summary) are a sensible design for resource-constrained settings.

**Top weakness:** The overhead analysis is entirely TBD. There are no numbers whatsoever---not even order-of-magnitude estimates. The paper claims "<TBD ms overhead per frame" in the abstract, which is meaningless without data. Furthermore, the overhead table (Table 4) tests only on A100 (server GPU), with edge numbers relegated to the supplementary on a single tracker (ByteTrack) on a single sequence (MOT17-02). For a paper that claims edge compatibility, testing one tracker on one sequence on one edge device is insufficient. At minimum, 3-4 trackers on the Jetson would be needed.

**Are edge claims realistic?** The compact mode design (top-3 candidates per track, margins only) is plausible for low overhead. Reading already-computed cost matrix entries should indeed be cheap. The claim of <1ms for compact mode is architecturally plausible given the data is already in memory. However, JSONL serialization to disk could be a bottleneck on edge devices with slow storage---this is not discussed.

---

## R4: Manuscript Quality

**Score: 7.0/10**

**Top strength:** The framework-consistent language is well-maintained throughout. "Our framework" replaces "our tracker" systematically. The column header "Tracker (wrapped by AuditTrack)" in Table 5 is a good example of attribution discipline. The paper never claims tracking accuracy as its own. The abstract, introduction, and conclusion all consistently frame AuditTrack as a framework.

**Top weakness:** The paper is structurally front-heavy: the Related Work section is extremely thorough (5 subsections, ~2.5 pages estimated) while the Experiments section is entirely placeholder numbers. The Related Work reads as if it were written for a longer venue (journal, not WACV 8-page). Sections 2.1 and 2.3 could be trimmed significantly---the generalization/robustness discussion (GeneralTrack, MASA, IP-MOT, DomainBed) is interesting but tangential to the audit framework contribution. Similarly, the edge MOT literature review (LightTrack, MobileTrack, FairMOT, DeepStream) is disproportionate given that edge is no longer a primary contribution.

**Additional issues:**
- Several bibliography entries use "Authors" as placeholders (e.g., "ClarityTrack Authors", "MobileTrack Authors", "EMO Authors"). These must be resolved before submission.
- The supplementary material is sparse---Table S3 has a single row with "[remaining sequences and trackers follow same format]". This needs to be fully populated.
- Figure 3 caption says "Same frame from MOT17, same (track, detection) pair"---but this requires both SORT and BoT-SORT to be run on the exact same detections for the same frame. This should be stated explicitly (it is implied by the shared detector but not stated at the figure level).
- The paper does not have a BDD100K experiment despite the scope boundary document listing it. The scope document says "MOT17/DanceTrack/BDD100K" but the paper uses MOT17/MOT20/DanceTrack. This inconsistency should be resolved.

---

## R5: Novelty Reviewer

**Score: 6.5/10**

**Top strength:** The claim "first audit framework for multi-object tracking" is defensible as stated. The paper thoroughly surveys the space (TIDE for detection errors, HOTA for aggregate metrics, TrackEval for counting, ClarityTrack for environment-level transparency) and correctly identifies that none provides per-decision association audit with cross-tracker comparison. The positioning table makes this gap visible.

**Top weakness:** The scope is genuinely narrow. SORT-family only, offline failure attribution only, heuristic-based classification only. A reviewer could reasonably ask: "Is this enough for a full paper at a top venue, or is this a workshop/demo paper?" The answer depends entirely on the quality of the cross-tracker failure profile results (all TBD). If the profiles reveal genuinely surprising and actionable insights, the paper justifies itself. If they confirm what experts already expect (e.g., "SORT fails more on appearance-related cases than DeepSORT"), the novelty is thin.

**Specific concerns:**
- ClarityTrack is the closest competitor and is only briefly discussed. The paper should more explicitly quantify the granularity difference ("three orders of magnitude" is claimed but not demonstrated).
- TIDE is the methodological ancestor. The paper should discuss what is genuinely new beyond applying TIDE's philosophy to association. Answer: the cost decomposition itself (TIDE does not decompose costs) and the cross-tracker comparison (TIDE does not compare methods).
- The "first" claim is strong. The paper should hedge: "To our knowledge, the first audit framework..." (it already says this in the abstract but should be consistent elsewhere).
- Hybrid-SORT and C-BIoU-Track are mentioned as future extensions but not validated. With 7 trackers already covered, this is acceptable, but reviewers from the tracking community may ask why Hybrid-SORT (which explicitly has adaptive weighting---a natural fit for cost decomposition) was excluded.

---

## R6: Baseline Fairness

**Score: 8.0/10**

**Top strength:** The shared detector policy (YOLOv11-m, FP16, 80 epochs, pre-computed detections stored to disk) is excellent experimental design. By controlling the detector, all differences in tracking metrics are attributable to association---exactly what the framework analyzes. This is explicitly stated and well-motivated. The "byte-identical output" verification is a strong claim that proves the framework is truly non-invasive.

**Top weakness:** All tracking performance numbers are TBD, making it impossible to verify that the shared detector does not disadvantage specific trackers. Some trackers (e.g., ByteTrack) were designed to work with specific detectors (YOLOX). Running all 7 trackers with YOLOv11-m is fair for the audit comparison but may produce tracking numbers that differ from published results. The paper should include a brief note acknowledging this and clarifying that absolute tracking performance is not the contribution.

**Additional notes:**
- The experiment design correctly showcases the FRAMEWORK, not any single tracker. Table 2 (cross-tracker failure profiles) is the central table, not Table 5 (tracking performance).
- The case study (Section 4.5) focuses on ByteTrack only. A second case study on a different tracker (e.g., SORT or DeepSORT) would strengthen the framework claim by showing the workflow generalizes.
- The XAI evaluation (Table 3) averages across all 7 trackers, which is appropriate for a framework evaluation.
- DanceTrack inclusion is important because it specifically tests appearance similarity, which should stress-test the appearance-based trackers differently from MOT17/MOT20.

---

## R7: Architecture Reviewer

**Score: 7.5/10**

**Top strength:** The adapter abstraction is well-defined. The 7 abstract methods are specific enough to implement (not vague) and general enough to cover all 7 trackers (not over-fitted to one tracker). The cost component availability matrix (Table 1) is the right way to communicate variable-width decomposition. The graceful degradation principle (return None for unavailable components) is practical and well-thought-out.

**Top weakness:** The paper describes the interface at a high level but does not provide enough implementation detail for someone to reproduce it from the paper alone. Key missing details:
1. **CostMatrix object structure:** What exactly does `get_cost_matrix()` return? The text says "CostMatrix object containing the combined matrix, per-component matrices, weights, and gating mask" but does not define the schema precisely.
2. **Monkey-patching:** Table S1 mentions "Cascade capture" for DeepSORT and StrongSORT, "Stage-2 capture" for ByteTrack, "CMC matrix capture" for BoT-SORT. These imply non-trivial interception of internal state. The mechanism (e.g., subclass method override, function decoration, global hook) is not described.
3. **Multi-stage handling:** The paper says multi-stage trackers produce separate per-stage traces, but the abstraction layer has a single `get_assignments()` method. How are multiple stages represented? Does the method return a list of per-stage assignments?
4. **Lifecycle events:** `get_lifecycle_events()` is listed but its return type and how it integrates with the failure attribution is not described.

**Cost component availability differences:** Adequately discussed. The paper explicitly notes that SORT has K=1, DeepSORT has K=2, BoT-SORT has K=3+, and that this means explanations are "richer for trackers with more components." This is honest and correctly framed as an analytical advantage rather than a limitation. The N/A markers in the failure attribution table (e.g., appearance_ambiguity is "--" for SORT) correctly handle the asymmetry. One gap: the paper does not discuss whether the framework's failure attribution quality degrades for low-K trackers. With K=1 (SORT), the cost decomposition is trivially "100% IoU"---which is true but uninformative. The failure attribution must carry most of the diagnostic value for these trackers, but this point is not made.

---

## Aggregate Assessment

### Average Score: **7.07/10**

| Reviewer | Score |
|----------|-------|
| R1: Systems | 7.5 |
| R2: XAI | 7.0 |
| R3: Edge | 6.0 |
| R4: Manuscript | 7.0 |
| R5: Novelty | 6.5 |
| R6: Baseline Fairness | 8.0 |
| R7: Architecture | 7.5 |

### Fatal Issues

**One near-fatal issue:**
- **All experimental results are TBD.** Every single number in the paper is a red placeholder. This makes the paper currently unsubmittable and means every experimental claim is unvalidated. The entire defense against "just logging" rests on the cross-tracker failure profiles being interesting---which cannot be evaluated without data.

No other fatal issues. The framework design is sound, the positioning is clear, and the scope boundaries are well-defined.

### Top 3 Required Changes

1. **Run all experiments and fill in every TBD value.** This is non-negotiable and far more important than any writing change. Priority order: (a) cross-tracker failure profiles (Table 2)---this is the paper's centerpiece; (b) XAI faithfulness metrics (Table 3); (c) overhead measurements (Table 4); (d) tracking performance verification (Table 5). The paper lives or dies on whether the cross-tracker profiles reveal genuinely different failure patterns across the 7 trackers.

2. **Trim Related Work by ~1 page.** Sections 2.1 (generalization/robustness) and 2.3 (edge MOT) are over-developed for an 8-page WACV paper. The generalization paragraph (GeneralTrack, MASA, IP-MOT, UniTrack, DAUMOT, SIA_Track, DomainBed) is interesting but tangential---AuditTrack is not a generalization method. Similarly, the edge literature is disproportionate now that edge is a secondary capability. Reclaim ~1 page for a more detailed framework architecture description (addressing R7's concerns about reproducibility) and a second case study (addressing R6's concern about single-tracker case study).

3. **Explicitly separate the two levels of faithfulness.** The cost decomposition is structurally faithful (by construction). The failure attribution taxonomy is rule-based and heuristic (by design). Currently, the paper's faithfulness discussion (Section 3.5) covers only the cost decomposition and then transitions to failure attribution in Section 3.4 without clearly marking the boundary. Add a sentence in Section 3.5: "This structural faithfulness guarantee applies to the cost decomposition layer. The failure attribution taxonomy (Section 3.4) is a separate, rule-based classification layer whose validity is established empirically via cause-prediction AUROC (Section 4.3), not by structural argument."

### Is the "just logging" concern resolved?

**Partially.** The framework design makes a strong case that this is more than logging: the abstraction layer accommodates variable-width cost schemas, the adapter pattern handles 7 architecturally different trackers, and the failure attribution provides root-cause classification. However, the defense is currently theoretical---it requires the experimental results to be compelling. If the cross-tracker failure profiles reveal genuinely differentiated patterns and the ablation rate exceeds 60%, the "just logging" criticism is effectively countered. If the profiles are flat (all trackers fail similarly because the shared detector dominates) or the ablation rate is low (dominant component does not actually influence assignment), the concern resurfaces. The proactive Discussion paragraph addressing this is well-written but ultimately needs numbers to close the argument.

### Is this paper now clearly a FRAMEWORK paper, not a tracker paper?

**Yes, unambiguously.** The v3-to-v4 rewrite succeeded on this front. Every section consistently presents AuditTrack as a framework: the title says "Audit Framework," the abstract says "tracker-agnostic audit framework," the method section is structured as layers/adapters/engine rather than a pipeline, the experiments evaluate across 7 trackers, the contributions list framework capabilities rather than tracking innovations, and the paper explicitly disclaims tracking accuracy as a contribution. There is no "our tracker" language. The positioning table (Table 1) and the explicit non-claims in the conclusion reinforce this framing. A reviewer would have to be reading a different paper to confuse this with a tracker paper.

### Estimated WACV Acceptance Probability

**45-55% (conditional on strong experimental results)**

**Factors favoring acceptance:**
- Clean framework design with clear positioning
- Genuine gap identified (no per-decision association audit exists)
- 7-tracker validation across 3 benchmarks is thorough
- Shared detector policy is sound experimental design
- Cross-tracker failure profiles are a novel analytical capability
- Well-written prose with disciplined scope

**Factors against acceptance:**
- Novelty is narrow (SORT-family only, offline attribution only)
- The core technique (reading cost matrices) is architecturally simple despite the framework engineering
- If cross-tracker profiles are unsurprising, the contribution feels incremental
- No user study to demonstrate practical utility beyond the case study
- Edge deployment claims are thin (single tracker, single sequence, supplementary only)
- The "systems" nature of the contribution may not resonate with all WACV reviewers, who tend to favor algorithmic novelty

**If experimental results are strong (differentiated failure profiles, ablation rate > 65%, clear case study improvement):** 55% acceptance.
**If experimental results are mediocre (flat profiles, low ablation rate):** 30% acceptance.

The paper is well-positioned for WACV's applications track (if available) or as a solid workshop/oral if a full paper is too narrow. For the main conference, the cross-tracker analysis must deliver genuinely actionable insights that practitioners cannot obtain from existing tools.

---

*End of 7-perspective review. All assessments are conditional on experimental results, which are currently entirely placeholder.*
