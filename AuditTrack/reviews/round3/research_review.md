# Research Foundation Review: AuditTrack v3

**Date:** 2026-04-22
**Reviewer:** Automated multi-perspective review
**Document:** GTA_FULL_LATEX_v3.tex
**Changes from v2:** Rewritten Related Work (4 subsections following blueprint), strengthened Introduction with literature-backed claims, updated Method positioning, updated Discussion with TIDE/MLOps connections, expanded bibliography from 46 to 85 references.

---

## Perspective 1: Systems Reviewer

**Question:** Is the systems contribution now well-motivated by literature?

**Score: 8/10**

**Top Strength:** The introduction now explicitly states the key insight -- that every SORT-family tracker (DeepSORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, Hybrid-SORT) computes multi-component costs internally but discards per-term values after the Hungarian solver. This is backed by specific citations for each tracker. The argument that AuditTrack retains what existing systems already compute (rather than adding a new architecture) is compelling and well-supported.

**Top Weakness:** The paper still lacks a direct empirical comparison of AuditTrack's logging overhead against an alternative approach (e.g., a naive full cost matrix dump vs. the compact top-3 scheme). The systems contribution would be stronger with a micro-benchmark showing the engineering trade-offs of different logging strategies.

---

## Perspective 2: XAI Reviewer

**Question:** Is the XAI gap clearly established?

**Score: 8/10**

**Top Strength:** Section 2.2 now provides a thorough taxonomy of XAI methods organized by type (post-hoc spatial, concept-based, transformer-specific, faithfulness evaluation, tracking-specific), with clear explanations of why each class fails for association decisions. The argument progresses logically: Grad-CAM/SHAP/LIME explain perception not association; CBMs are philosophically aligned but domain-mismatched; ClarityTrack provides only environment-level transparency. The identification of Concept Bottleneck Models as the philosophical precedent is insightful and well-articulated.

**Top Weakness:** The paper could more explicitly address the counter-argument that one could simply apply SHAP to the cost matrix entries (treating each cost component as a feature and the Hungarian output as the prediction). A brief paragraph explaining why game-theoretic attribution over a linear cost function is redundant (since the linear decomposition already IS the attribution) would preempt this reviewer concern.

---

## Perspective 3: Novelty Reviewer

**Question:** Is the novelty vs prior work now clear?

**Score: 8/10**

**Top Strength:** The paper now draws three clear differentiators from the closest prior works: (1) vs. ClarityTrack -- per-assignment vs. per-environment granularity; (2) vs. TIDE -- association vs. detection error decomposition; (3) vs. CBMs -- bipartite matching vs. classification domain. The method section (Sec. 3.2) explicitly references the literature gap with the sentence about making implicit cost structures explicit. The Discussion connects to TIDE and MLOps monitoring frameworks, further positioning the contribution.

**Top Weakness:** The novelty of the 11-category failure taxonomy itself is not yet validated in the paper (all experimental values remain TBD). Without results showing that the taxonomy produces meaningful, non-trivial distributions across datasets, a reviewer could argue the categories are ad hoc. The taxonomy validation (logistic regression AUC) is described but results are placeholders.

---

## Perspective 4: Manuscript Quality

**Question:** Is the related work strong enough for WACV?

**Score: 8/10**

**Top Strength:** The related work is now structured as a coherent four-stage argument (tracking is effective but opaque; XAI does not help; edge deployment ignores auditability; failure analysis stops at detection). Each subsection ends with a clear gap statement and transition. The citation density is appropriate (85 references total), with good coverage of SORT-family evolution, XAI methods, edge deployment, and failure analysis tools. The narrative flow is logical and builds toward AuditTrack's contribution.

**Top Weakness:** Some references use placeholder-style author names (e.g., "MobileTrack Authors", "Channel Pruning Authors", "EMO Authors", "Energy Efficiency Review Authors"). These need to be replaced with actual author names and proper bibliographic information before submission. Additionally, a few references may be difficult for reviewers to verify (e.g., energyreview2026 dated in the future).

---

## Perspective 5: Edge Reviewer

**Question:** Is edge deployment well-contextualized?

**Score: 7/10**

**Top Strength:** Section 2.3 now provides concrete context for edge MOT: LightTrack's NAS approach, DeepStream's industrial pipeline, INT8 benchmarking results (2x speedup, 1-3% mAP drop), thermal throttling effects (10-20% FPS reduction), and the critical observation that no paper measures quantization impact on tracking metrics. The claim that AuditTrack is the first edge tracker with built-in auditability is now well-supported by the literature survey.

**Top Weakness:** The edge-related literature coverage could be stronger on the deployment side. The paper mentions TensorRT and DeepStream but does not discuss ONNX Runtime, OpenVINO, or other deployment frameworks that practitioners might consider as alternatives. The quantization impact discussion (Sec. 4.5) correctly identifies the gap but the actual measurement is still TBD. A stronger edge contribution would also compare AuditTrack's edge performance against at least one other edge tracker (e.g., ByteTrack on the same Orin Nano hardware) as a controlled comparison.

---

## Overall Assessment

**Overall Score: 7.8/10**

The v3 paper represents a substantial improvement over v2 in literature grounding and argumentation structure. The related work is now comprehensive, well-organized, and builds a convincing case for AuditTrack's novelty across all four axes (tracking, XAI, edge, failure analysis). The bibliography has grown from 46 to 85 references with good coverage of the relevant literature.

### Remaining Issues (Priority-Ordered)

1. **[Critical] All experimental results remain TBD.** The paper's argument is well-constructed but unvalidated. No review score can be finalized until experiments fill in the placeholder values.

2. **[High] Placeholder author names in bibliography.** References like "MobileTrack Authors", "EMO Authors", "Energy Efficiency Review Authors" must be replaced with real bibliographic entries before submission. At least 8 references use placeholder names.

3. **[Medium] SHAP-on-cost-matrix counter-argument.** Add a brief explanation (1-2 sentences in Sec. 2.2 or 3.2) addressing why applying SHAP to the cost matrix is unnecessary given the linear decomposition.

4. **[Medium] Future-dated references.** The reference energyreview2026 is dated 2026. If this is a real publication, verify the date; if projected, consider citing available work instead.

5. **[Low] Edge framework comparison.** Briefly mentioning that AuditTrack's approach is framework-agnostic (could work with ONNX Runtime, OpenVINO, etc., not just TensorRT) would strengthen the edge contribution.

6. **[Low] User study absence.** Acknowledged in limitations, but a WACV reviewer may still flag this. Consider adding a small-scale informal evaluation if time permits before submission.

### What Changed v2 to v3

| Aspect | v2 | v3 |
|--------|----|----|
| Related Work structure | 4 subsections, loosely organized | 4 subsections following blueprint with clear narrative arc |
| Introduction XAI gap | Brief mention of Grad-CAM/SHAP/LIME | Detailed argument covering post-hoc, concept-based, and transformer-specific methods |
| SORT-family coverage | ByteTrack, OC-SORT, BoT-SORT mentioned | Full evolution: SORT through Hybrid-SORT with cost structure analysis |
| Generalization literature | Not covered | GeneralTrack, MASA, IP-MOT, UniTrack, DomainBed, DAUMOT, SIA_Track |
| Edge literature | Generic compression citations | LightTrack, MobileTrack, DeepStream, INT8 benchmarks, thermal/energy studies |
| Failure analysis literature | Brief HOTA mention | TIDE, HOTA, TrackEval, MOTChallenge analysis, Domino, Slice Discovery, WhyLogs, Evidently, Model Assertions, Miller |
| Method positioning | Cost function described without literature context | Explicit reference to SORT-family implicit costs being made explicit |
| Discussion connections | Generic | Explicit TIDE and MLOps connections |
| Bibliography | 46 references | 85 references |
| Novelty framing | Implicit | CBM parallel, TIDE extension, ClarityTrack differentiation all explicit |
