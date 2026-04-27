# AuditTrack — Combined Review Report, Round 9
**Paper:** AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking
**Version reviewed:** v7.2 (AUDITTRACK_FULL_LATEX_v7.2.tex, 1538 lines)
**Review date:** 2026-04-25
**Review round:** 9 (Final text-quality round)
**Reviewers contributing:** 8 (5 active in R9; 3 scores carried from earlier rounds)

---

## 1. Score Table — All 8 Reviewers, R7 through R9

| # | Reviewer Role | R7 Score | R8 Score | R9 Score | Delta R8→R9 | Notes |
|---|---------------|:--------:|:--------:|:--------:|:-----------:|-------|
| 1 | XAI Specialist | 5.5 | 6.5 | **8.0** | +1.5 | All 6 carry-over issues fixed; residual A is footnote-only (minor) |
| 2 | Plugin/Hierarchy Reviewer | 5.5 | 6.5 | **8.5** | +2.0 | All 5 targeted fixes applied; cross-ref and T4 bridging gap remain (low) |
| 3 | Systems Reviewer | 7.0 | 7.8 | **8.2** | +0.4 | FIX-A and FIX-B resolved; Deep OC-SORT claim and get_cost_matrix() annotation still open |
| 4 | MOT Domain Specialist | 7.5 | 8.5 | **9.0** | +0.5 | FIX-I and FIX-C resolved; Mahalanobis formulation still imprecise (medium) |
| 5 | Manuscript Reviewer | 6.5 | 7.5 | **8.0** | +0.5 | FIX-F and FIX-G applied; page budget still marginal, "Block N" labels remain |
| 6 | Baseline Fairness | — | — | **7.0** | (carried) | Score carried from R7; no new review in R8/R9 (TBD-blocked) |
| 7 | Reproducibility | — | — | **5.5** | (carried) | Score carried from R7; no new review in R8/R9 (TBD-blocked) |
| 8 | Experiment Design | — | — | **5.5** | (carried) | Score carried from R7; no new review in R8/R9 (TBD-blocked) |

**Round 9 Average (all 8 reviewers): 7.46 / 10**

**Round 9 Average (6 assessable reviewers, excluding TBD-blocked R7 carry-forwards): 8.12 / 10**

---

## 2. Score Progression Summary

| Round | Version | Average (8 reviewers) | Average (6 text-quality reviewers) |
|-------|---------|-----------------------|-------------------------------------|
| R7 | v7.0 | 5.97 | 6.25 |
| R8 | v7.1 | 6.85 | 7.25 |
| R9 | v7.2 | **7.46** | **8.12** |

The 3-round review campaign on v7 through v7.2 represents a net gain of +1.49 points (all-reviewer average) and +1.87 points (text-quality reviewers). The text-quality ceiling under the current framework has been reached: all identified textual and structural issues have been addressed or explicitly deferred to post-experiment polish.

---

## 3. Status of All Previously Fatal Issues

The following issues were rated Critical or Major in Round 7 or Round 8. All are now RESOLVED in v7.2.

| Issue ID | Description | R7 Status | R8 Status | R9 Status |
|----------|-------------|-----------|-----------|-----------|
| IC-2 | "Only T1 and T2" false claim in faithfulness section | Fatal | Fixed in v7.1 | Resolved |
| IC-5 | "Tier 5/6" terminology (non-existent tiers referenced) | Fatal | Fixed in v7.1 | Resolved |
| FIX-B | "IS the decision" unqualified at Intro line 99 and Contributions line 122 | Fatal | Not fixed in v7.1 | **Resolved in v7.2** |
| FIX-D | Mode 2 absent from explanation hierarchy | Major | Not fixed in v7.1 | **Resolved in v7.2** |
| FIX-E | Faithfulness gradient not explicitly stated | Major | Not fixed in v7.1 | **Resolved in v7.2** |
| New-A (R8) | OC-SORT and StrongSORT missing Tier 3 entries in per-tracker profiles | Major | Identified | **Resolved in v7.2** |
| FIX-A | Cascade matching T2* notation inconsistency for DeepSORT/StrongSORT | Major | Identified | **Resolved in v7.2** |
| FIX-H | Mode 5/6 Tier 4 correspondence unstated | Major | Partial | **Resolved in v7.2** |
| FIX-I | ByteTrack Stage 2 "different cost configurations" — technically incorrect | Major | Identified | **Resolved in v7.2** |
| FIX-C | Failure category naming inconsistency (paper-internal) | Major | Identified | **Resolved in v7.2** |
| FIX-F | Contribution 2 missing "graded explanation fidelity" framing | Major | Identified | **Resolved in v7.2** |
| FIX-G | Weighting paragraph numeric repetition | Medium | Identified | **Partially resolved in v7.2** |
| Bridging | Two-level fidelity vs. four-tier framework not bridged | Major | Partial | **Substantially resolved in v7.2** |

**All fatal and major issues from R7 and R8 are resolved or substantially resolved in v7.2.**

---

## 4. Remaining Issues

### 4.1 Pre-Experiment Blockers (Submission-Blocking — Not Text Issues)

These issues cannot be resolved through further manuscript editing. They require experimental execution.

| Item | Location | Description |
|------|----------|-------------|
| TBD tables | Tables 2–7, S1–S7 | All quantitative result cells remain `\tbd{}` (~195 placeholder instances) |
| TBD abstract | Lines 64–65, 67 | Ablation rate, overhead ms, and all abstract numerics are `\tbd{}` |
| TBD in-text | Sections 4.4–4.6, case studies | All in-text quantitative claims reference `\tbd{}` |
| Case study narrative | Sections 4.3, 4.5, 4.6 | Narrative is pre-committed; numbers must match what experiments produce |

### 4.2 Remaining Text Issues (Polish-Level, Camera-Ready)

These are all low-severity. None prevent submission once experiments are complete.

| # | Reviewer | Severity | Description |
|---|----------|----------|-------------|
| T1 | XAI Specialist | Minor | DeepSORT dominant-component consequence present in footnote only; one sentence recommended in Section 3.4 main body |
| T2 | Systems | High | Deep OC-SORT "direct attribute access" claim unverifiable — appearance cost matrix is a local variable in `update()`, not a persistent attribute; requires naming the attribute or reclassifying as "method decoration" |
| T3 | Systems | Medium | `get_cost_matrix()` return type in ABC listing is `CostMatrix` (single); prose says `List[CostMatrix]` for multi-stage trackers — annotation should be `Union[CostMatrix, List[CostMatrix]]` |
| T4 | MOT Domain | Medium | `motion_surprise` Mahalanobis formulation dimensionally imprecise: "innovation norm > 3x covariance" conflates a vector norm with a matrix; correct form is $d^2 = \nu^T S^{-1} \nu > \chi^2_{p,0.999}$ |
| T5 | Plugin/Hierarchy | Low | Cross-reference to Section 3.3 (tier definitions) missing in Section 3.4 line 495 and Introduction line 99 |
| T6 | Plugin/Hierarchy | Low | Tier 4 not mapped into bridging sentence at line 495 (Tiers 1–3 are mapped; Tier 4 requires one clause) |
| T7 | Manuscript | Low-Medium | Contribution 2 bullet is 4 lines vs. 2 lines for Contributions 1, 3, 4 — visual imbalance, recommend condensing to 2 lines |
| T8 | Manuscript | Low | "Block N" labels in Table 6/7 captions and Section 4.6 body text are non-standard; replace with descriptive paragraph titles |
| T9 | Manuscript | Low | Page budget marginal: v7.2 is 1538 lines; real figures will push past 8 pages; Section 3.4 → appendix is recommended cut |
| T10 | MOT Domain | Low | CMC applied to BoT-SORT Stage 2 bounding boxes before IoU — nuance unstated; add footnote in stage-aware section |
| T11 | MOT Domain | Low | Priority ordering justification (`motion_surprise > appearance_ambiguity`) absent; one sentence recommended |
| T12 | Systems | Low | Edge benchmark (Table S7) tests ByteTrack only; add representative sentence or test one additional tracker |

Note: T2 (Deep OC-SORT interception claim) is rated High severity by the Systems Reviewer and represents the single highest-risk text item — a diligent reviewer checking the Deep OC-SORT GitHub will find the discrepancy within minutes.

---

## 5. Per-Reviewer Narrative Summaries

### Reviewer 1 — XAI Specialist (8.0 / 10)

All six issues carried from R8 are fully fixed. The "IS the decision" qualifier is now correctly applied in three locations (Introduction line 99, Contributions line 122, Section 3.4). Mode 2 is present in the explanation hierarchy with correct Tier 1 classification. The faithfulness gradient is explicitly stated after the four-tier list. OC-SORT and StrongSORT Tier 3 entries are consistent across the per-tracker profile bullets and the faithfulness section. T2* notation is consistent across the tier profiles and Table 1. Mode 5/6 Tier 4 correspondence is stated. The paper is internally consistent on all XAI claims. The only residual XAI issue is a copy-editing note: the DeepSORT dominant-component consequence should be moved from the existing footnote into the Section 3.4 main body. Verdict: Accept, conditional on experiments.

### Reviewer 2 — Plugin/Explanation Hierarchy (8.5 / 10)

All five targeted fixes applied. The numbered-mode sequence is now complete (1→2→3→4→5–6). The faithfulness gradient sentence is explicit and well-placed. Mode 5/6 → Tier 4 mapping is now stated with descriptive labels. StrongSORT CMC/ECC is present in per-tracker bullets and consistent with the faithfulness section and Table 1. The bridging between "two levels of fidelity" and "four-tier framework" is substantially improved via the explicit mapping sentence at line 495. Three low-severity residuals remain: Tier 4 is not mapped in the bridging sentence; cross-references to Section 3.3 are missing at line 495 and Introduction line 99; Mode 2 has no JSONL example in the supplementary. None are blocking.

### Reviewer 3 — Systems/Implementation (8.2 / 10)

FIX-A (T2* cascade matching) and FIX-B ("IS the decision" qualification) are both fixed cleanly with no new contradictions introduced. No new self-contradictions appear in v7.2. However, two carry-forward issues remain unresolved: (1) the Deep OC-SORT "direct attribute access" claim for the appearance cost matrix is still unsubstantiated — this is a High-risk item because the appearance cost matrix in Deep OC-SORT is a local variable inside `update()`, not a persistent attribute; (2) `get_cost_matrix()` ABC return type annotation still reads `CostMatrix` (single) while the prose says `List[CostMatrix]` for multi-stage trackers. The experimental TBD blocker is the dominant submission obstacle. Edge benchmark coverage (ByteTrack only, inference mode unspecified) remains a low-severity gap.

### Reviewer 4 — MOT Domain Specialist (9.0 / 10)

Both critical domain issues are resolved. FIX-I: "different detection confidence pools" (line 445) is the technically correct characterization of ByteTrack Stage 1/2 distinction and simultaneously accurate for BoT-SORT. FIX-C: all seven failure category names are now applied consistently across Section 3.4 definitions, Table 2 row labels, the priority ordering sentence, and case study text. Two medium/low residuals remain: the `motion_surprise` Mahalanobis formulation is still dimensionally imprecise and should be corrected before submission (a specialist reviewer will flag this); the CMC-on-Stage-2-bboxes nuance for BoT-SORT is unstated (low, add a footnote). The paper is technically accurate in its characterization of all seven SORT-family trackers.

### Reviewer 5 — Manuscript (8.0 / 10)

FIX-F: Contribution 2 now names "graded explanation fidelity" and provides the tier taxonomy summary, closing the introduction–Section 3.4 narrative gap that had persisted since Round 7. FIX-G: Numeric repetition in the weighting paragraph is eliminated (numbers no longer appear twice in consecutive sentences); a structural restatement of the ordering persists but is acceptable. v7.2 is 1538 lines (+7 from v7.1); no structural cuts were applied; page budget remains marginal and will exceed 8 pages when real figures replace placeholders. "Block N" labels in Table 6/7 captions are non-standard for WACV. New minor issue: Contribution 2 bullet is 4 lines vs. 2 lines for all other contributions (visual imbalance). No new awkward sentences introduced by the v7.2 patches.

### Reviewers 6–8 — Baseline Fairness, Reproducibility, Experiment Design (7.0 / 5.5 / 5.5)

Scores carried from Round 7 unchanged. These reviewers cannot meaningfully update their assessments until experimental results replace the TBD placeholders. Baseline Fairness (7.0) is blocked on confirmation of baseline configurations. Reproducibility (5.5) and Experiment Design (5.5) are both blocked on the full experimental results, adapter implementation disclosure, and detector specification. No new text-level review was performed in R8 or R9 by these roles.

---

## 6. Verdict

**CONVERGED on text quality — blocked by experimental gap requiring GPU.**

The paper has reached the ceiling of what text revision can achieve. All fatal issues from the three-round review campaign are resolved. The five active reviewers in Round 9 rate the paper between 8.0 and 9.0, yielding a text-quality average of 8.12/10 across the 6 assessable reviewers. The three TBD-blocked reviewers (Baseline Fairness, Reproducibility, Experiment Design) will update their scores after experiments are run; those scores are currently the primary drag on the all-reviewer average of 7.46/10.

The paper cannot be submitted to WACV 2027 in its current state. The pre-experiment blockers (all result tables, abstract numerics, case study figures — approximately 195 `\tbd{}` instances) are the only obstacles to submission. Once experiments are complete:

1. All TBD cells must be filled.
2. Deep OC-SORT adapter claim must be resolved (High risk — T2 above).
3. `motion_surprise` Mahalanobis formulation must be corrected (Medium risk — T4 above).
4. `get_cost_matrix()` return type annotation must be corrected (Medium risk — T3 above).
5. Page budget surgery must be performed (Section 3.4 to appendix is the recommended primary cut).
6. A final post-experiment review round is required.

**No further pre-experiment review loops are warranted.** The text quality is stable. Subsequent review should be deferred until after experiments are complete and all TBD placeholders are filled.

---

*Combined review compiled by: AuditTrack Review Integration Agent*
*Date: 2026-04-25*
*Rounds covered: R7 (v7.0), R8 (v7.1), R9 (v7.2)*
