# AuditTrack v7.2 — Remaining Risks and Next Actions
**Date:** 2026-04-25
**Version:** v7.2 (AUDITTRACK_FULL_LATEX_v7.2.tex, 1538 lines)
**Status:** Text converged — blocked by experimental gap

---

## 1. Pre-Experiment Blockers (CRITICAL PATH)

These issues cannot be resolved by any text editing. They are the sole obstacles to submission once experiments are complete.

### 1.1 All Primary Result Tables — TBD (~195 placeholder instances)

Every quantitative result in the paper is currently a `\tbd{}` placeholder. This includes:

- **Abstract** (lines 64–65, 67): ablation rate `\tbd{}\%`, overhead `\tbd{}ms per frame` (two mentions)
- **Table 2** (cross-tracker failure profiles, MOT17): 77 cells TBD
- **Table 3** (framework overhead, compact and full mode, 7 trackers): 42 cells TBD
- **Table 4** (tracking performance with/without audit layer): 105 cells TBD
- **Table 5** (XAI faithfulness — ablation rate, cause-prediction AUROC): all cells TBD except Uniform AR = 0.00
- **Table 6** (plugin-aware failure attribution): all cells TBD
- **Table 7** (stage-aware failure profiles, multi-stage trackers): all cells TBD
- **Tables S1–S7** (supplementary): all cells TBD
- **Figure 3** (cost decomposition visualization): all values TBD
- **Figure 4** (case study): all values TBD; both case studies contain only pre-committed narrative with `\tbd{}` numbers
- **Section 4.5** (ByteTrack on MOT17-05): all quantitative claims TBD
- **Section 4.6** (StrongSORT on MOT20): all quantitative claims TBD

Estimated fill-in effort: 52 A100-hours (per ADVANCED_EXPERIMENT_PLAN.md, Blocks 1–8).

### 1.2 YOLOX-X Detector Specification Unresolved

The experiment plan specifies YOLOX-X as the detector for all cross-tracker evaluations, but the paper's method section does not include the detector specification. The following details are unspecified in the current manuscript:

- Checkpoint source (which training dataset, which release)
- Input resolution (typically 800x1440 for MOT17 public detections; or custom re-detection)
- NMS threshold used during detection
- Whether public detections or private re-detections are used for each tracker

A reviewer attempting to reproduce results cannot do so without this information. This must be added to Section 3 (or the experimental setup) before submission.

### 1.3 ByteTrack and BoT-SORT Adapter Hook Mechanism Undisclosed

The paper claims at line 385 that SORT, OC-SORT, and Deep OC-SORT use "direct attribute access" while DeepSORT, ByteTrack, BoT-SORT, and StrongSORT use "method decoration / hook-based interception." The specific patching mechanism for ByteTrack and BoT-SORT is not described with sufficient detail for a practitioner to implement an equivalent adapter. The paper does not specify:

- Which method(s) are decorated
- Whether monkey-patching modifies the tracker class at import time or at instantiation
- Whether the decoration is reversible (important for the "zero overhead when disabled" claim)

This is a reproducibility risk. The adapter code release will partially address it, but the paper's implementation section should state the mechanism at a level of precision sufficient for a non-code reader to understand the interception strategy.

Additionally, the Deep OC-SORT adapter claims "direct attribute access" with no monkey-patching (Table S2), but the Deep OC-SORT appearance cost matrix is a local variable inside `update()`, not a persistent object attribute. This specific claim is the highest-risk technical statement in the paper (see Section 2, T2 below).

### 1.4 Case Study Narrative Pre-Committed Before Experiments

Sections 4.3, 4.5, and 4.6 contain narrative case studies that describe specific tracker behaviors (ByteTrack failure on MOT17-05, StrongSORT behavior on MOT20) with `\tbd{}` numbers embedded in pre-written prose. The narrative assumptions must be validated against actual experimental results. If the experiments produce qualitatively different patterns from those assumed in the case study prose, the narrative must be rewritten, not just the numbers filled in.

This is a risk specifically because the case study framing is detailed: "In sequence MOT17-05, ByteTrack produces a cascade of `\tbd{}` identity switches over `\tbd{}` frames, all attributable to a single dominant cause: `motion_surprise`." If the actual dominant cause differs from `motion_surprise`, the entire framing of the case study must change.

---

## 2. Minor Remaining Text Issues (Polish-Level, Camera-Ready)

These are all addressable through text editing. None prevent submission on their own, but they should be resolved before the paper is finalized.

### T1 — `motion_surprise` Mahalanobis Formulation (Dimensionally Imprecise)

**Location:** Line 462, Section 3.4
**Current text:** "Kalman filter innovation norm $> 3\times$ innovation covariance"
**Problem:** The innovation is a vector; the innovation covariance is a matrix. "Norm > 3x covariance" conflates a vector norm with a scalar multiple of a matrix. The correct formulation is the Mahalanobis distance: $d^2 = \nu^T S^{-1} \nu > \chi^2_{p,0.999}$ where $\nu$ is the innovation vector and $S$ is the innovation covariance matrix.
**Fix:** Replace with either the full Mahalanobis distance formula, or the simplified "standardized innovation $> 3\sigma$" with a note that the full test uses the Mahalanobis distance.
**Risk if not fixed:** A specialist MOT reviewer will flag this. It does not invalidate the framework but signals imprecision in the failure category definition.

### T2 — `get_cost_matrix()` Return Type Ambiguity in ABC

**Location:** Line 319, abstract base class listing
**Current text:** `def get_cost_matrix(self) -> CostMatrix`
**Problem:** Line 386 states "For multi-stage trackers, `get_cost_matrix()` returns a list of per-stage `CostMatrix` objects." The return type annotation in the verbatim code listing and the prose description are inconsistent. A Python reviewer will note that the interface contract as written does not compile consistently with the described behavior.
**Fix:** Change the annotation to `Union[CostMatrix, List[CostMatrix]]` or adopt a unified `List[CostMatrix]` interface where single-stage trackers return a one-element list.
**Risk if not fixed:** Will be caught by a systems-aware reviewer. Low probability of reviewer rejection, but it undermines confidence in the implementation precision claims.

### T3 — Deep OC-SORT Direct Attribute Access Claim Unverifiable

**Location:** Line 385, Section 3.3; Table S2, line 1410
**Current text:** "(1) direct attribute access (SORT, OC-SORT, Deep OC-SORT): the adapter reads internal arrays (`self.trackers`, `iou_batch()`) directly after each tracking step" with "None" in the monkey-patching column for Deep OC-SORT
**Problem:** Deep OC-SORT computes its appearance distance matrix as a temporary local variable inside `update()`. The named attributes `self.trackers` and `iou_batch()` from SORT/OC-SORT do not store the pairwise appearance distance matrix used in Deep OC-SORT's association. Claiming "direct attribute access" with no monkey-patching is not verifiable from the published codebase (maggiolino/deep_oc_sort).
**Fix options:** (a) Name the specific persistent attribute that stores the Deep OC-SORT appearance cost (if adapter instrumentation added this attribute, state so explicitly), or (b) reclassify Deep OC-SORT's interception strategy from "direct attribute access" to "method decoration" and update Table S2.
**Risk if not fixed:** HIGH. A diligent reviewer who checks the Deep OC-SORT repository will find the discrepancy within minutes and will flag it as a factual error in the implementation claims.

### T4 — Contribution 2 Bullet Length Imbalance

**Location:** Lines 121–125, Contributions list
**Problem:** Contribution 2 is 4 lines (title + 3-sentence body) while Contributions 1, 3, and 4 are each 2 lines (title + 1-sentence body). The visual imbalance may suggest over-emphasis on one contribution or poor editing.
**Fix:** Condense Contribution 2 to 2 lines: "Structurally faithful cost decomposition with graded explanation fidelity. The explanation IS the decision for Tier~1/2 components (structural guarantee); Tier~3 uses proxy attribution; Tier~4 is not required for any validated tracker."
**Risk if not fixed:** LOW. A manuscript reviewer may flag the asymmetry; it does not affect scientific content.

### T5 — Page Budget: Section 3.4 Should Move to Appendix Before Submission

**Location:** Section 3.4 (Plugin Taxonomy and Explanation Tiers), approximately 0.6 columns
**Problem:** v7.2 is 1538 LaTeX lines with placeholder figures. When real figures replace the current 2cm placeholder boxes, the paper will exceed the WACV 8-page limit. The Section 3.4 detailed tier taxonomy table (~0.6 columns) is the recommended cut for the main body; a compact forward reference to the appendix would replace it.
**Fix:** Move Section 3.4 detailed tier taxonomy to Appendix (already has content in supplementary). Add one-sentence summary with appendix cross-reference in its place. Optionally also collapse Tables 6 and 7 into one table (saves ~0.3 columns) and convert Figure 1 to single-column (saves ~0.4–0.5 columns).
**Risk if not fixed:** Page budget overrun will cause desk rejection or forced revision at WACV 2027. This is a near-certain blocker if not addressed before submission.

---

## 3. Risk Table

| Risk | Severity | Owner | Estimated Effort | Blocks Submission? |
|------|----------|-------|-----------------|-------------------|
| All TBD placeholders unfilled | Critical | Experimentalist | 52 A100-hours | YES |
| Case study narrative pre-committed (may need rewrite) | High | Author | 2–4 hours if rewrite needed | Conditional |
| YOLOX-X detector spec missing from paper | High | Author | 1 hour | YES (reproducibility) |
| ByteTrack/BoT-SORT hook mechanism undisclosed | High | Author/Engineer | 2–3 hours | YES (reproducibility) |
| Deep OC-SORT attribute access claim unverifiable (T3) | High | Engineer | 4–8 hours | YES (factual risk) |
| Page budget overrun (Section 3.4 in main body) | High | Author | 1–2 hours | YES |
| `motion_surprise` Mahalanobis formulation (T1) | Medium | Author | 30 minutes | No (but will be flagged) |
| `get_cost_matrix()` return type annotation (T2) | Medium | Author | 15 minutes | No (but will be flagged) |
| Contribution 2 bullet length imbalance (T4) | Low | Author | 15 minutes | No |
| Cross-references missing in Sec. 3.4 and Intro (T5) | Low | Author | 30 minutes | No |
| Tier 4 missing from bridging sentence at line 495 | Low | Author | 15 minutes | No |
| "Block N" labels in Table 6/7 captions | Low | Author | 30 minutes | No |
| DeepSORT dominant-component consequence in footnote only | Low | Author | 15 minutes | No |
| CMC on BoT-SORT Stage 2 boxes unstated | Low | Author | 15 minutes | No |
| Edge benchmark: single-tracker coverage (ByteTrack only) | Low | Experimentalist | 4–6 hours | No |
| Mode 2 JSONL example absent from supplementary | Low | Author | 30 minutes | No |
| Priority ordering justification absent | Low | Author | 15 minutes | No |

---

## 4. Current Submission Readiness

**NOT ready — blocked by experiments.**

The paper has reached the ceiling of text quality achievable without experimental results. The text-quality score is 8.12/10 across the 6 assessable reviewers. This is sufficient for WACV 2027 submission once the experiments are complete.

The all-reviewer average of 7.46/10 includes three TBD-blocked reviewers (Baseline Fairness 7.0, Reproducibility 5.5, Experiment Design 5.5) whose scores reflect the absence of experimental validation. These scores will improve after experiments are complete and adapters are verified, but the improvement depends entirely on the actual experimental results and whether they support the paper's hypotheses.

The text quality ceiling has been reached with the current approach. No further pre-experiment review loops are warranted. Any additional text revision before experiments risks introducing new issues without the anchor of real experimental numbers.

---

## 5. Next Actions (Priority Order)

### Priority 1 — Run Experiments (Blocks 1–10, 52 A100-hours) — HIGHEST PRIORITY

Execute all experiment blocks specified in `ADVANCED_EXPERIMENT_PLAN.md`. This is the gating action for all subsequent steps. No other action meaningfully advances submission readiness until experiments are complete.

Experiment block order (recommended for dependency management):
1. Block 3 (tracking performance baseline — byte-identical verification first)
2. Block 2 (framework overhead — depends on audit layer running on all trackers)
3. Block 1 (cross-tracker failure profiles — depends on all 7 trackers running correctly)
4. Block 4 (XAI faithfulness — depends on failure profiles)
5. Block 5 (plugin-aware and stage-aware attribution — depends on Blocks 1 and 4)
6. Blocks 6–8 (supplementary: MOT20/DanceTrack, threshold sensitivity, edge deployment)

### Priority 2 — Fix `get_cost_matrix()` Return Type (15 minutes)

Change the ABC listing at line 319 from `-> CostMatrix` to `-> Union[CostMatrix, List[CostMatrix]]`. This is the lowest-effort medium-severity fix in the paper and should be applied immediately.

### Priority 3 — Add YOLOX-X Detector Specification to Method Section (1 hour)

Add a paragraph to Section 3 (or experimental setup) specifying the YOLOX-X checkpoint, input resolution, NMS threshold, and whether public or private detections are used. This is required for reproducibility.

### Priority 4 — Implement and Verify Real ByteTrack/BoT-SORT Adapter Hooks (2–3 hours)

Verify or implement the actual patching mechanism for ByteTrack and BoT-SORT adapters. Confirm which methods are decorated, whether the decoration is reversible, and update Section 3.3 and Table S2 to state the mechanism precisely. This must be done before Priority 1 experiments to ensure the audit layer actually intercepts the correct cost matrices.

### Priority 5 — Resolve Deep OC-SORT Adapter Claim (4–8 hours)

Investigate the Deep OC-SORT codebase to determine whether a persistent attribute storing the appearance distance matrix exists or can be introduced via adapter instrumentation. Either name the attribute explicitly in the paper, or reclassify the adapter strategy as "method decoration" and update line 385 and Table S2. This should be resolved before or during Priority 1 experiments.

### Priority 6 — Page Budget Surgery (1–2 hours)

Apply at least two of the three recommended cuts before submission:
(a) Move Section 3.4 detailed tier taxonomy to appendix (saves ~0.6 columns) — recommended primary cut
(b) Collapse Tables 6 and 7 into one table (saves ~0.3 columns)
(c) Convert Figure 1 to single-column (saves ~0.4–0.5 columns)

This step should be performed after experiments are complete and real figures are substituted, so the final page count can be measured accurately.

### Priority 7 — Fix `motion_surprise` Mahalanobis Formulation (30 minutes)

Replace "Kalman filter innovation norm $> 3\times$ innovation covariance" with the correct Mahalanobis distance formulation at line 462.

### Priority 8 — Fill All TBD Placeholders from Experiment Results

After experiments are complete, fill all `\tbd{}` instances (approximately 195) with actual numbers. Verify that the case study narrative (Sections 4.3, 4.5, 4.6) is consistent with the actual experimental findings; rewrite if the dominant failure causes differ from the pre-committed narrative assumptions.

### Priority 9 — Final Review Round After Experiments (R10)

After all TBD placeholders are filled and the text issues above are resolved, conduct a final review round (R10) with all 8 reviewer roles. The TBD-blocked reviewers (Baseline Fairness, Reproducibility, Experiment Design) should now be able to provide substantive assessments. Target: all-reviewer average above 8.0/10 before submission.

---

*Report written by: AuditTrack Advanced Refactor Sprint Integration Agent*
*Date: 2026-04-25*
*Based on: Round 9 Combined Review (COMBINED_REVIEW_R9.md) and all R9 individual reviews*
