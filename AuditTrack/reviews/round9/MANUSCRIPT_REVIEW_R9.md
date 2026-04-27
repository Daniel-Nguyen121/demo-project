# AuditTrack v7.2 Manuscript Review

**Date:** 2026-04-25
**Reviewer:** Manuscript Review Agent (Round 9)
**Document:** AUDITTRACK_FULL_LATEX_v7.2.tex (1538 lines)
**Previous score:** 7.5/10 (Round 8, v7.1)
**Target venue:** WACV 2027 Applications Track (8-page limit + references)

---

## Overall Score: 8.0 / 10

**Delta from v7.1:** +0.5 points. Both targeted manuscript fixes for Round 9 are addressed: Contribution 2 now names "graded explanation fidelity" and includes tier-level detail, and the numerical repetition in the weighting paragraph has been removed from the second sentence. These changes meaningfully sharpen the introduction-to-body alignment and clean up the most redundant passage in Section 3.3. The score advances more than in prior rounds because these fixes address a reader-visible structural gap (C2/Section 3.4 alignment) that had been flagged since Round 7.

**Page budget:** Still marginal. v7.2 is 1538 lines (+7 lines from v7.1's 1531). No structural cuts were applied. All page-budget risks from previous rounds persist.

**Overall verdict: MINOR REVISION**

The paper's conceptual foundations, contribution structure, and related-work positioning are strong and unchanged. The two Round 9 targeted fixes are clean and effective. The remaining issues are structural (page budget, "Block N" labels, section ordering) rather than conceptual.

---

## Per-Issue Verdict

---

### [FIX-F] Contribution 2 — "graded explanation fidelity" — FIXED

**R8 status:** Contribution 2 (line 122, v7.1) read only: "Structurally faithful cost decomposition." The Round 8 review recommended updating it to name the 4-tier taxonomy ("with graded explanation fidelity") so that Section 3.4's tier classification would be foreshadowed in the introduction.

**v7.2 text (line 122):**
> "\textbf{Structurally faithful cost decomposition with graded explanation fidelity.} For every (track, detection) pair in every frame, the framework decomposes the association cost into its constituent terms by reading the tracker's actual cost matrix---not a reconstruction or surrogate. The explanation IS the decision---reading the actual costs the tracker computed (Tier~1/2 components) or closely observable proxies (Tier~3 components). Tier~1 and~2 components carry a structural faithfulness guarantee; Tier~3 components use proxy attribution; Tier~4 (surrogate) is not required for any validated tracker."

**Assessment: FIXED.**

The title of Contribution 2 now includes "with graded explanation fidelity," exactly as recommended. More importantly, the bullet body now explicitly states the tier taxonomy outcome — Tier 1/2 carry a structural guarantee, Tier 3 uses proxy attribution, Tier 4 is not required — so a reader finishing the introduction is fully prepared for Section 3.4's four-tier discussion. The introduction–Section 3.4 narrative gap identified in Rounds 7 and 8 is now closed.

The expanded bullet is 3 sentences vs. the prior 2 sentences, which costs a small amount of page real estate (~4 lines). The density is acceptable given the added precision.

**Full resolution of [FIX-F].**

---

### [FIX-G] Weighting Paragraph Repetition — PARTIALLY FIXED

**R8 issue (lines 352–354):** The two back-to-back sentences stated the priority ordering IoU > appearance > confidence twice:
- Sentence 1: "...reflecting default relative importance (**IoU: 0.50, appearance: 0.35, confidence: 0.15**)"
- Sentence 2: "...hence the priority ordering **IoU > appearance > confidence**"

The numerical values (0.50, 0.35, 0.15) and the ordering itself were both stated twice in consecutive sentences, making the passage redundant.

**v7.2 text (lines 352–353):**
> "...where $\mathcal{S}_T$ is the set of cost components available in tracker~$T$ and $w_k$ are the base (prior) weights reflecting default relative importance (IoU: 0.50, appearance: 0.35, confidence: 0.15)~\cite{...}.
> The base weights reflect a tracker-design prior: spatial overlap (IoU) is the most universal association cue, appearance features add the strongest discriminative power when available, and confidence is an indirect signal---hence the priority ordering IoU $>$ appearance $>$ confidence."

**Assessment: PARTIALLY FIXED.**

The most egregious part of the repetition — the numerical values (0.50, 0.35, 0.15) appearing twice in consecutive sentences — has been eliminated. The second sentence no longer re-states the numbers; it only names the ordering conceptually (IoU > appearance > confidence). This is a genuine improvement.

However, the underlying structural redundancy persists: two consecutive sentences both state that the ordering is IoU > appearance > confidence, just in different registers (numeric weight values vs. natural language rationale). The first sentence establishes the ordering by listing the weights; the second sentence explains the rationale and then restates the same ordering as a conclusion ("hence the priority ordering...").

The cleanest version would merge these two sentences:

> "The base weights ($w_{\text{iou}} = 0.50$, $w_{\text{app}} = 0.35$, $w_{\text{conf}} = 0.15$) reflect a tracker-design prior: IoU is the most universal association cue, appearance adds the strongest discriminative power when available, and confidence is an indirect signal."

This single sentence states the values, gives the rationale, and implicitly conveys the ordering — without repeating it. The current v7.2 two-sentence version is acceptable but not optimally tight.

**Status: Partially fixed. The numeric duplication is eliminated; the conceptual restatement remains. Acceptable for WACV submission but an additional tightening pass is recommended.**

---

### Page Budget Assessment — UNCHANGED (marginal)

**Status:** v7.2 is 1538 lines (+7 lines from v7.1's 1531). The page-budget risk is marginally worse than v7.1.

No structural cuts were applied:
- Section 3.4 (Plugin Taxonomy and Explanation Tiers, ~0.6 columns) remains in the main body.
- Tables 6 and 7 (Block 6 and Block 7, ~0.8 columns combined) remain as separate tables.
- Figure 1 remains full-width with 2.5cm top and bottom padding (placeholder, ~1.0 column estimated).
- Figures 2, 3, and 4 remain as 2cm placeholder boxes; real figures will be taller.

Estimated main body total: ~7.5–8.0 pages with placeholder figures. Will exceed 8 pages when real figures are substituted unless structural cuts are made.

**This is not a new issue but is a pre-submission blocker.** The three cuts recommended since Round 7 remain actionable:
(a) Move Section 3.4 to appendix: saves ~0.6 columns.
(b) Collapse Tables 6 and 7 into one: saves ~0.3 columns.
(c) Convert Figure 1 to single-column: saves ~0.4–0.5 columns.

Any two of these three would likely bring the paper within the 8-page limit.

---

### New Awkward Sentences Introduced by v7.2 Patches — None Identified

The two patches in v7.2 are clean:

**Patch 1 (FIX-F, line 122):** The expanded Contribution 2 bullet reads naturally. "The explanation IS the decision" is an intentional stylistic choice for emphasis; it is slightly informal but this phrasing was already present in the paper body (Section 3.5) and is now consistent with the introduction. The tier listing in the contribution bullet ("Tier~1 and~2 components carry a structural faithfulness guarantee; Tier~3 components use proxy attribution; Tier~4 (surrogate) is not required for any validated tracker") is a clean parallel list. No awkwardness introduced.

**Patch 2 (FIX-G, lines 352–353):** Removing the numerical values from the second sentence makes the transition less abrupt than in v7.1. The second sentence now provides rationale rather than repeating numbers, which is the intended reading order. No new awkwardness introduced; the remaining structural redundancy is pre-existing, not patch-induced.

No other text appears to have been modified in v7.2 relative to v7.1 based on the line count (+7 lines) and the scope of the two targeted fixes.

---

## Pre-Existing Issues from Round 8 — Status in v7.2

---

### TBD Placeholders in Abstract and Body — UNCHANGED

Lines 64–65: "ablation rate \tbd{}\%" and "adds less than \tbd{}ms overhead per frame" remain.
Line 67 (abstract): "\tbd{}ms overhead" remains.
Line 185 (Section 2.3): "\tbd{}ms overhead" remains.
All experiment result tables (Tables 2–7): all cells remain \tbd{}.

**Status: Unchanged.** This is expected pre-experiment; not a blocker for the current round. These must all be filled before submission.

---

### "Block N" Labels in Table Captions — UNCHANGED

Table 6 caption: "Block~6: Plugin-aware failure attribution."
Table 7 caption: "Block~7: Stage-aware failure profiles for multi-stage trackers."
Section 4.6 body text: "Block~6: Plugin-aware cost analysis" and "Block~7: Stage-aware decomposition."

**Status: Unchanged.** The "Block N" nomenclature is non-standard in WACV papers and should be replaced with standard bold paragraph titles before submission. Recommended replacement: "Plugin-aware cost attribution." and "Stage-aware decomposition for multi-stage trackers." Also, Section 4.6 still uses "Block~6" and "Block~7" as subsection identifiers in the running text (lines 814, 838). Replace all four occurrences.

---

### Section 4.6 Ordering — UNCHANGED

Section 4.6 (plugin-aware and stage-aware analysis) still appears after the theory-motivated analysis (Section 4.5), which breaks the logical flow: plugin-aware analysis is a specialization of the failure profiles and would read more naturally after Section 4.3 (Failure Profile Insights). This structural issue was identified in Round 7 and remains.

**Status: Unchanged. Low priority.** A reader following the current ordering can understand the paper without difficulty. This is a polish issue rather than a comprehension issue.

---

### "Modes 5 and 6" Terminology — PARTIALLY IMPROVED (see MOT Domain Review)

Line 425 now reads: "Modes~5 and~6 (behavioral and surrogate attribution) correspond to Tier~4 in the cost-accessibility classification."

The linking of "Modes 5 and 6" to "Tier 4" is an improvement. However, the "Modes" terminology is still inconsistent with the "Tier" taxonomy throughout the rest of Section 3.4. The simplest fix is to eliminate "Modes 5 and 6" entirely and write: "Tier~4 (surrogate attribution) is not required for any currently validated SORT-family tracker."

**Status: Partially improved. Low priority.**

---

## New Issues Identified in v7.2

---

### [NEW-1] Contribution 2 bullet length relative to peers

In the Contributions list (lines 121–125), Contribution 2 is now 4 lines (one title line + three body lines), while Contributions 1, 3, and 4 are each 2 lines (one title + one body sentence). This asymmetry is noticeable and may read as over-emphasis on one contribution at the cost of the list's visual balance.

**Recommendation:** Condense the Contribution 2 bullet to 2 lines by moving the tier details to a parenthetical or shortening the description. For example:
> "Structurally faithful cost decomposition with graded explanation fidelity. The explanation IS the decision for Tier~1/2 components (structural guarantee); Tier~3 uses proxy attribution with documented approximation; Tier~4 is not required for any validated tracker."

This fits in 2 lines and preserves the new tier content. The current 4-line version risks making the contribution appear disproportionately complex.

**Priority: Low to medium. Would improve visual balance and reduce page cost.**

---

### [NEW-2] Contribution 3 vs. Contribution 4 — Missing "11-category" echo in Contribution 4

Contribution 3 introduces the "11-category failure attribution taxonomy" and Contribution 4 introduces "cross-tracker failure profile analysis." Contribution 4's body sentence (line 124) says "we reveal tracker-specific failure profiles" — but it does not reference the 11-category taxonomy that produces those profiles, leaving the connection between C3 and C4 implicit. A reviewer might ask: what produces these profiles? Adding "using the 11-category taxonomy" in Contribution 4 would make the contribution chain explicit.

**Priority: Very low. Cosmetic only.**

---

## Persistent Pre-Submission Blocklist

All of the following must be resolved before submission:

1. **TBD values in abstract and body** (lines 64–65, 67, 185 and all experiment tables): Must be filled with real experimental numbers.
2. **Page budget**: Will exceed 8 pages with real figures. Cuts required: any two of (a) move Section 3.4 to appendix, (b) collapse Tables 6+7, (c) convert Figure 1 to single-column.
3. **"Block N" labels**: Replace with standard descriptive titles in both table captions and running text.

---

## Issues to Address in Next Revision (Round 10 targets)

1. **(Recommended)** Merge or tighten the two weighting sentences at lines 352–353 into one sentence to eliminate the remaining conceptual restatement of the IoU > appearance > confidence ordering.
2. **(Recommended)** Trim Contribution 2 bullet to 2 lines to match the visual balance of the other three bullets.
3. **(Recommended)** Replace "Modes 5 and 6" (line 425) with "Tier 4" language.
4. **(Optional)** Add "using the 11-category taxonomy" to Contribution 4 body sentence.
5. **(Optional)** Reorder Section 4.6 to follow Section 4.3 for logical flow.

---

## Score Summary

| Focus Area | R8 Score | R9 Score | Change | Status |
|------------|:--------:|:--------:|:------:|--------|
| Contribution clarity | 8/10 | 9/10 | +1 | C2 now names tier taxonomy; tier details explicit |
| Introduction–body alignment | 9/10 | 9.5/10 | +0.5 | C2/Section 3.4 gap closed |
| Writing quality (overall) | 7/10 | 8/10 | +1 | Weighting repetition reduced; no new issues |
| Page budget | 5/10 | 5/10 | — | Still marginal; no structural cuts applied |
| Abstract accuracy | 7/10 | 7/10 | — | TBD placeholders remain (pre-experiment) |
| Related work (Sections 2.1–2.4) | 9/10 | 9/10 | — | Unchanged; clean |
| Appendix cross-references | 9/10 | 9/10 | — | Unchanged; clean |
| Section 4.6 fit | 6/10 | 6/10 | — | "Block N" labels and position unchanged |

**Composite: 8.0/10** (up from 7.5/10)

---

## WACV 2027 Applications Track Fit

The paper is approaching submission-ready. The two Round 9 manuscript fixes close the most important structural gap (C2 / Section 3.4 alignment). The paper's "just logging" counterargument (Section 5) is now well-supported from the introduction: a reader who encounters the "just logging" objection will have been primed in the contributions list with the tier taxonomy framing, which is the strongest evidence that the abstraction layer design is non-trivial.

The primary remaining risks are:
- Page budget (structural, requires cuts)
- TBD values (experimental, requires running experiments)
- "Block N" labels (presentational, requires 4 text replacements)

None of these are conceptual issues. The paper's argument is sound, the contribution structure is clear, and the framing against related work (TIDE, HOTA, ClarityTrack, Grad-CAM) is well-calibrated. With the above issues resolved, the paper will be ready for WACV 2027 submission.

---

*End of Review — Round 9*
*Date: 2026-04-25*
*Previous score: 7.5/10 → Current score: 8.0/10*
