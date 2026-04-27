# WEIGHTING_DECISION_REPORT: Final Decision on Cost Weighting Strategy

**Document type:** Decision record
**Date:** 2026-04-23
**Status:** FINAL
**Decision owner:** AuditTrack framework design

---

## 1. Decision

**Mainline approach: Option B -- Capability-Aware Masking + Renormalization**

The AuditTrack framework uses capability-aware masking with renormalization as its cost weighting strategy for the main contribution.

---

## 2. What Was Decided

| Aspect | Decision |
|--------|----------|
| Mainline weighting | Option B: capability-aware masking + renormalization |
| Base weight vector | w = {iou: 0.50, appearance: 0.35, confidence: 0.15} |
| Weight computation | w_k^T = w_k * 1[k in S_T] / Z_T, where Z_T = sum of active base weights |
| Appendix extension | Option C: scene-adaptive heuristic adjustments (optional, not in main results) |
| Rejected approach | Option D: learned meta-weighting (contradicts structural faithfulness) |
| Rejected approach | Option A: fixed global weights (distorts metrics for trackers with missing components) |

---

## 3. Justification

### 3.1 Why Option B Is the Right Choice

**Alignment with design philosophy.** AuditTrack's core claim is structural faithfulness: explanations are faithful by construction because they read the tracker's actual cost matrices. The weighting policy must uphold this principle. Option B introduces zero learnable parameters and zero tunable thresholds. The weight vector is a deterministic function of the tracker's declared capability set.

**Interpretability.** The effective weight vector is included in every audit log record. A practitioner reading the log can immediately understand how components were weighted and verify the computation. The formula is a single line: divide each base weight by the sum of active base weights.

**Fairness in cross-tracker comparison.** When comparing failure profiles across trackers, the weighting must be consistent. Option B ensures that for any two trackers with the same component set, the effective weights are identical. For trackers with different component sets, the renormalization ensures that dominant-fraction metrics are computed over the active set only, preventing apples-to-oranges distortion.

**Zero data dependency.** Unlike Option D (which requires training data) or Option C (which requires scene statistics), Option B works out of the box. There is no cold-start problem, no training pipeline, no validation split. The weights are constants.

### 3.2 Why Option C Is Appendix-Only

Option C adds genuine value in extreme conditions (very dense crowds, very low-confidence detections). However, it introduces 4+ tunable parameters that are not grounded in theory and would need per-dataset validation. Including it in the mainline would:
- Weaken the "zero parameters" claim
- Complicate reproducibility (different threshold choices yield different audit outputs)
- Require additional experiments to validate the heuristic thresholds

As an appendix extension, Option C can be presented as a practical refinement for practitioners who have validated the thresholds on their specific domain.

### 3.3 Why Option D Is Rejected

Option D is fundamentally incompatible with AuditTrack's design. A learned weight predictor:
- Is itself a black box requiring explanation (who audits the auditor?)
- Requires labeled training data that does not naturally exist
- Introduces evaluation circularity if optimized against failure attribution labels
- Contradicts the "zero trainable parameters" property

The marginal accuracy gain from optimal weight adaptation does not justify the loss of interpretability, simplicity, and faithfulness.

### 3.4 Why Option A Is Rejected

Option A fails silently when a tracker lacks components. SORT with w_app = 0.35 produces misleading dominant-fraction values (the appearance contribution is always zero, artificially inflating IoU's fraction). This makes cross-tracker comparison unreliable, which is AuditTrack's primary use case.

---

## 4. Implications

### 4.1 For Implementation

- The audit engine must call `get_cost_component_names()` at initialization to determine S_T
- Effective weights are computed once per tracker instance (not per frame)
- The base weight dictionary is a framework-level configuration constant
- Adding new components requires only extending the base weight dictionary

### 4.2 For Evaluation

- All experimental results use Option B weights
- The weight vector is reported alongside every result table
- Sensitivity analysis: we report results with +/-10% perturbation of base weights to show that conclusions are robust to weight choice

### 4.3 For the Paper

- Section 3 (Method): describe Option B with the formula
- Section 4 (Experiments): use Option B throughout
- Appendix: present Option C as an extension; present Option D analysis to demonstrate why learned approaches are inappropriate for this problem

---

## 5. Risk Assessment

| Risk | Likelihood | Mitigation |
|------|-----------|-----------|
| Base weights (0.50/0.35/0.15) are suboptimal for some domains | Medium | Report sensitivity analysis; practitioners can adjust base weights |
| Reviewers ask "why not learn the weights?" | High | Explicitly discuss Option D rejection with structural faithfulness argument |
| Two-configuration collapse (IoU-only vs IoU+app) limits differentiation | Low | This reflects the actual tracker landscape; finer differentiation emerges from raw cost values, not weights |
| Future tracker with many components (5+) makes base weights insufficient | Low | Extensible by adding entries to the base weight dictionary |

---

## 6. Decision Trail

| Date | Action | Rationale |
|------|--------|-----------|
| 2026-04-23 | Options A-D formulated | Systematic evaluation of weighting strategies |
| 2026-04-23 | Option B selected as mainline | Best alignment with design philosophy |
| 2026-04-23 | Option C assigned to appendix | Valuable extension but introduces tunable parameters |
| 2026-04-23 | Options A, D rejected | A: silent failure; D: contradicts core claims |
| 2026-04-23 | Decision finalized | This document |

---

*End of decision report. This decision is final for the AuditTrack framework submission.*
