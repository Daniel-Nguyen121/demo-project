# AuditTrack v6 Review: 6-Perspective Assessment

**Date:** 2026-04-23
**Reviewer:** Automated Multi-Perspective Review Agent
**Document:** AUDITTRACK_FULL_LATEX_v6.tex

---

## R1: Systems -- Is weighting policy clean?

**Score: 8/10**

The capability-aware masking + renormalization (Eq. 2) is clean, interpretable, and zero-parameter. The formulation $w_k^T = w_k \cdot \mathbbm{1}[k \in \mathcal{S}_T] / Z_T$ is easy to verify and reproduce. The effective weights table (Table 3) is a useful quick reference. The base weights (0.50, 0.35, 0.15) are hand-chosen but clearly documented, and the policy is deterministic given the tracker's declared capability set.

**Top concern:** The base weight values (0.50, 0.35, 0.15) lack empirical or theoretical justification in the paper itself. A brief sentence explaining the rationale (spatial > appearance > confidence, following standard tracker design priors) would preempt reviewer questions.

---

## R2: Baseline Fairness -- Is comparison now fair and clear?

**Score: 9/10**

The v6 experiment setup now explicitly states: published default hyperparameters, shared detector (YOLOX-X), byte-identical output verification, and hyperparameter sensitivity analysis at +/-20%. This triple isolation (detector, ReID, hyperparameters) is well-documented and defensible. The sensitivity analysis in Appendix Table S5 addresses concerns about threshold fragility.

**Top concern:** The setup paragraph mentions YOLOX-X but the tracker table caption still references YOLOv11-m. This inconsistency should be resolved -- either use YOLOX-X consistently (matching the BASELINE_TUNING_PROTOCOL) or explain the detector change.

---

## R3: XAI -- Does capability-aware masking strengthen or weaken faithfulness?

**Score: 8/10**

Capability-aware masking strengthens faithfulness. By masking unavailable components to zero, the framework avoids attributing cost to non-existent components -- a form of explanation corruption. The renormalization ensures that dominant-fraction metrics are computed only over the active component set, making cross-tracker comparisons meaningful. The structural faithfulness claim is preserved because masking is applied at the audit layer (reading what exists) rather than fabricating what does not exist.

**Top concern:** The paper should clarify that AuditTrack's effective weights may differ from the tracker's internal weights (e.g., DeepSORT uses lambda_ ~0.0 internally, while AuditTrack uses w_iou=0.588). The distinction between "tracker's decision weights" and "audit's analytical lens" is stated in WEIGHTING_FORMULAS.md Section 8 but not in the paper. A brief footnote would prevent reviewer confusion about faithfulness.

---

## R4: Theory -- Is the analysis sufficient without being overclaimed?

**Score: 8/10**

The theory-motivated analysis subsection (Section 4.x) is well-calibrated. It presents three specific, testable predictions (motion-only in dense, appearance-assisted under degradation, observation-centric under occlusion) as hypotheses rather than proven claims. The connection to empirical validation (chi-squared test, cross-dataset comparison) is explicit. The framing as "design fingerprints" is compelling and novel.

**Top concern:** The predictions are qualitative ("should show higher/lower"). Adding one quantitative prediction (e.g., "we expect the IDSW ratio between SORT and DeepSORT to invert on DanceTrack relative to MOT17") would strengthen the section without overclaiming, since it remains falsifiable.

---

## R5: Manuscript Quality -- Is the paper coherent after all updates?

**Score: 7/10**

The paper is generally coherent. The four updates integrate without contradicting existing content. The flow from method (capability-aware weighting) to experiments (baseline fairness) to analysis (theory-motivated predictions) to limitations (non-SORT scope) is logical. However, the v6 additions add approximately 0.5 pages of content to a paper already at 8 pages, which may exceed the WACV page limit.

**Top concern:** Page budget. The effective weights table (Table 3), the theory-motivated analysis subsection, and the expanded limitation paragraph collectively add ~0.5 columns. The paper may now exceed 8 pages. Consider moving the effective weights table to the appendix if space is tight (the equation alone conveys the key idea).

---

## R6: Scope -- Is the non-SORT limitation honestly stated?

**Score: 9/10**

The updated limitation paragraph is honest, specific, and constructive. It names the technical challenge (intercepting implicit attention-based associations), identifies a near-term extension target (graph-based trackers with linear edge scoring), and explicitly states that these remain unvalidated. The language avoids both underselling (hiding the limitation) and overselling (promising future extensions). The boundary enforcement is consistent with the abstract, introduction, and related work sections.

**Top concern:** The mention of MPNTrack as a "minor adapter modification" target could be tested by a reviewer. If the authors have not actually prototyped this extension, softening to "may be feasible" rather than "may preserve structural faithfulness with minor adapter modifications" would be safer.

---

## Summary

| Perspective | Score | Top Concern |
|-------------|:-----:|-------------|
| R1: Systems | 8 | Base weight rationale not stated in paper |
| R2: Baseline Fairness | 9 | YOLOX-X vs YOLOv11-m detector inconsistency |
| R3: XAI Faithfulness | 8 | Audit weights vs tracker internal weights distinction missing |
| R4: Theory | 8 | Predictions are qualitative only |
| R5: Manuscript Quality | 7 | Page budget risk (~0.5 pages added) |
| R6: Scope | 9 | MPNTrack claim slightly ahead of validation |

**Average Score: 8.2 / 10**

**Fatal Issues: None.**

All four resolved issues are integrated cleanly. The main risk is page budget (R5), which is addressable by moving the effective weights table to the appendix. No fundamental inconsistencies or overclaims detected.
