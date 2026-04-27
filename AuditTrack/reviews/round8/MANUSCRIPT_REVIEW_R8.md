# AuditTrack v7.1 Manuscript Review

**Date:** 2026-04-25
**Reviewer:** Manuscript Review Agent (Round 8)
**Document:** AUDITTRACK_FULL_LATEX_v7.1.tex (1531 lines)
**Previous score:** 7.2/10 (Round 7, v7)
**Target venue:** WACV 2027 Applications Track (8-page limit + references)

---

## Overall Score: 7.5 / 10

**Delta from v7:** +0.3 points. The three critical writing fixes (HOTA duplication, Table S5/S6 cross-reference, comma-splice) are all cleanly resolved. These were the most reader-visible defects and their removal meaningfully improves the paper's professional presentation. The score does not advance further because two substantive recommendations from Round 7 remain unaddressed: (1) Contribution 2 was not updated to name the 4-tier taxonomy, and (2) the capability-aware weighting paragraph still contains the repetition identified in R7 Issue 3.

**Page budget:** MARGINAL (unchanged from v7). v7.1 is 1531 lines vs. v7's 1523 lines — essentially the same. All the page-budget risks flagged in Round 7 remain.

**Overall verdict: MINOR REVISION**

The paper continues to have strong conceptual foundations, a well-defended positioning, and a coherent four-contribution structure. The v7.1 patches remove the three cleanest defects. The remaining issues are presentational and structural, not conceptual. The paper is closer to submission-ready than v7 but still requires one more targeted revision pass before it is ready.

---

## Per-Issue Verdict

### [FIX-3] Duplicate HOTA sentences (Section 2.4)
**Status: FIXED**

The duplicate second HOTA sentence ("The HOTA factorization into DetA × AssA provides aggregate-level separation but cannot classify individual association errors by root cause") has been deleted. Line 197 now reads as a single, merged sentence:

> "HOTA~\cite{luiten2021hota} factorizes tracking quality into DetA × AssA, separating detection from association accuracy---but this decomposition is aggregate, not per-decision, and cannot classify individual association errors by root cause."

This is the correct fix. The merged sentence is more concise and complete than either original sentence alone. The near-verbatim duplication that would have flagged the paper as carelessly edited is gone.

---

### [FIX-5] Table S5/S6 cross-reference (Section 4.1 Setup)
**Status: FIXED**

Section 4.1 (line 523) now correctly reads:

> "We additionally report a hyperparameter sensitivity analysis (Appendix, Table~S6) showing how the audit-derived failure profiles change as critical parameters..."

In the appendix, Table S5 is "Cross-tracker failure profiles on MOT20 and DanceTrack" and Table S6 is "Sensitivity of the 11-category failure taxonomy to threshold perturbations." The cross-reference now matches the content. The factual error flagged in Round 7 — the main body previously said "Table~S5" for sensitivity when sensitivity was actually Table S6 — is corrected.

---

### [MINOR] SparseTrack/MotionTrack/UCMCTrack comma-splice (Section 2.1)
**Status: FIXED**

Line 139 now reads:

> "...and adaptive cue weighting (Hybrid-SORT). More recent additions including SparseTrack~\cite{liu2023sparsetrack}, MotionTrack~\cite{qin2023motiontrack}, and UCMCTrack~\cite{yi2024ucmctrack} continue to expand the family's coverage of motion and spatial association strategies."

The comma splice is resolved. The first sentence now ends cleanly at "(Hybrid-SORT)." and the three new trackers are introduced as a new sentence with a clear subject ("More recent additions including..."). The additional phrase "coverage of motion and spatial association strategies" is also an improvement over the vaguer "continue to expand the family" from the v7 recommendation — it is more informative about what these trackers contribute.

---

### Page Budget Assessment
**Status: UNCHANGED (marginal)**

v7.1 is 1531 lines vs. v7's 1523 lines — a net increase of 8 lines. No content was removed; no sections were moved to the appendix. All page-budget risks identified in Round 7 remain in full:

- Section 3.4 (Plugin Taxonomy, ~0.6 columns) remains in the main body.
- Tables 6 and 7 ("Block 6" and "Block 7", ~0.8 columns combined) remain as separate tables.
- Figure 1 is still full-width with 2.5cm top and bottom padding (~1.0 column).
- Figures 2, 3, and 4 remain as 2cm placeholder boxes; real figures will be taller.

The estimated main body total remains ~7.5–8.0 pages with placeholder figures, and will exceed 8 pages when real figures are substituted.

The recommended cuts from Round 7 (move Section 3.4 to appendix, collapse Tables 6+7 into one, convert Figure 1 to single-column) were not applied. These are still strongly recommended before layout-checking with real figures.

**This is not a blocker for the current round — it was labeled a recommendation rather than a critical fix — but it remains a pre-submission risk that must be resolved before the camera-ready deadline or even before submitting for review if the venue enforces strict page limits at initial submission.**

---

### Writing Quality — Are v7.1 patches clean? Any new issues introduced?
**Status: No new issues introduced. One pre-existing issue (R7 Issue 3) remains unaddressed.**

The three patches applied in v7.1 are clean — no new awkwardness was introduced in the fixed passages.

**Pre-existing Issue 3 (capability-aware weighting paragraph) — still present:**

Lines 352–354 still contain the repetition flagged in Round 7:

> "...and $w_k$ are the base (prior) weights reflecting default relative importance (IoU: 0.50, appearance: 0.35, confidence: 0.15). The base weights reflect a tracker-design prior: spatial overlap (IoU) is the most universal association cue, appearance features add the strongest discriminative power when available, and confidence is an indirect signal --- hence the priority ordering IoU (0.50) > appearance (0.35) > confidence (0.15)."

The numerical priority ordering IoU (0.50) > appearance (0.35) > confidence (0.15) is stated twice in back-to-back sentences. The Round 7 fix recommendation was not applied. This is a moderate writing issue — not a blocker, but it will read as redundant to reviewers who notice it.

**Section 4.6 / "Block" label issue — still present:**

The section 4.6 content (Tables 6 and 7) still uses "Block~6" and "Block~7" as labels in both the running text and table captions (e.g., caption for Table 6: "Block~6: Plugin-aware failure attribution"; caption for Table 7: "Block~7: Stage-aware failure profiles"). The Round 7 recommendation to replace these with standard bold paragraph titles ("Plugin-aware cost attribution." and "Stage-aware decomposition for multi-stage trackers.") was not applied. The "Block N" nomenclature is non-standard in vision venues and may draw reviewer comment.

---

### Contribution 2 — "4-tier explanation fidelity" naming
**Status: NOT FIXED**

Contribution 2 in the introduction (line 122) still reads:

> "\textbf{Structurally faithful cost decomposition.} For every (track, detection) pair in every frame, the framework decomposes the association cost into its constituent terms by reading the tracker's actual cost matrix---not a reconstruction or surrogate. The explanation IS the decision."

The Round 7 recommendation (Option A) was to rename this: "Structurally faithful cost decomposition with graded explanation fidelity (4-tier taxonomy)" and add one sentence about the tier framework in the contribution bullet, so that Section 3.4's content is foreshadowed in the introduction. This was not done.

The impact: a reviewer reading the introduction will encounter "structurally faithful" as the key claim, then encounter Section 3.4's tier taxonomy (which qualifies and complicates that claim for Tier-3 proxy components) without having been prepared for it. The introduction–Section 3.4 narrative gap identified in Round 7 remains.

The fix is still straightforward — one sentence addition and one label change in the Contributions list — and is recommended for the next revision.

---

## New Issues Identified in v7.1

No significant new issues were introduced by the v7.1 patches. Two small observations:

**Observation 1: "Modes~5 and~6 are reserved" language (line 419)**
Section 3.4 contains: "Modes~5 and~6 are reserved for future non-SORT trackers with partially or fully learned cost functions." The preceding tier list defines Tier~1 through Tier~4; "Modes 5 and 6" appears without a clear referent. This is likely a residual inconsistency from an earlier numbering scheme where tiers were called "modes." The term "Tier 5 and Tier 6" would be internally consistent. This was flagged implicitly in Round 7 ("Tier 1–4 and reserved Tier 5–6") but remains in v7.1. It is a minor inconsistency in terminology.

**Observation 2: Section 4.6 ordering still sub-optimal**
As noted in Round 7, the plugin-aware and stage-aware analysis (Section 4.6, lines 804–853) appears after the theory-motivated analysis (lines 786–799), which breaks the logical flow. Plugin analysis is a specialization of the failure profiles and should follow Section 4.3 (Failure Profile Insights). This structural issue was not addressed. It is a moderate presentation problem but not a fatal one.

---

## Persistent Pre-Submission Blocklist (carried from Round 7)

These issues must still be resolved before submission:

1. **TBD in abstract (lines 64–65):** "ablation rate \tbd{}\%" and "adds less than \tbd{}ms overhead per frame" are still present. This is expected given the pre-experiment status of the paper, but the paper cannot be submitted with `\tbd{}` in the abstract.
2. **TBD in abstract (line 67):** "less than \tbd{}ms overhead" also appears in Section 2.3 (edge tracking section).
3. **Page budget:** Will exceed 8 pages with real figures unless cuts are made. Priority cuts: (a) move Section 3.4 to appendix (saves ~0.6 columns), (b) collapse Tables 6+7 into one (saves ~0.3 columns), (c) convert Figure 1 to single-column (saves ~0.4 columns).
4. **"Block N" labels in table captions:** Non-standard; should be replaced with descriptive titles before submission.

---

## Issues to Address in Next Revision

These are not pre-submission blockers but should be resolved in Round 9 to bring the paper to submission-ready state:

1. **(Recommended)** Update Contribution 2 to name the 4-tier taxonomy: "Structurally faithful cost decomposition with graded explanation fidelity (4-tier taxonomy)." Add one sentence to the contribution bullet foreshadowing Section 3.4's tier classification. (Round 7 Option A — still unimplemented.)
2. **(Recommended)** Fix capability-aware weighting paragraph repetition (R7 Issue 3): merge the two back-to-back sentences that both state the priority ordering IoU > appearance > confidence with numerical values.
3. **(Recommended)** Fix "Modes 5 and 6" → "Tiers 5 and 6" in Section 3.4 (line 419) for internal terminology consistency.
4. **(Optional)** Reorder Section 4.6 to follow Section 4.3 for better logical flow.
5. **(Optional)** Add forward reference to Table S2 in Section 3.3 for per-adapter implementation details (Round 7 minor misalignment item — still applicable).

---

## Score Summary

| Focus Area | R7 Score | R8 Score | Change | Status |
|------------|:--------:|:--------:|:------:|--------|
| Contribution clarity | 8/10 | 8/10 | — | Good; C2 still missing tier taxonomy naming |
| Page budget | 5/10 | 5/10 | — | Unchanged; marginal with placeholder figures |
| Abstract accuracy | 7/10 | 7/10 | — | TBD placeholders remain (pre-experiment) |
| Introduction–body alignment | 9/10 | 9/10 | — | Still minor gap at C2/Section 3.4 junction |
| Related work (Section 2.1) | 8/10 | 9/10 | +1 | Comma-splice fixed; SparseTrack sentence now clean |
| Related work (Section 2.4) | 6/10 | 9/10 | +3 | HOTA duplicate removed; significant improvement |
| Appendix cross-references | 7/10 | 9/10 | +2 | Table S5/S6 reference corrected |
| Writing quality (overall) | 6/10 | 7/10 | +1 | Issue 1 (HOTA) and Issue 2 (comma-splice) fixed; Issue 3 (weighting) remains |
| Section 4.6 fit | 6/10 | 6/10 | — | Position and "Block N" labels unchanged |

**Composite: 7.5/10** (up from 7.2/10)

---

## WACV 2027 Applications Track Fit

Still a good fit, contingent on the page budget fix. The three Round 7 blocker-level writing defects that could have triggered desk-rejection or sharply negative reviewer reactions are now resolved. The remaining issues are presentational rather than substantive.

The primary acceptance risk remains the "just logging" objection. Section 5's first paragraph addresses this correctly, but the response would be stronger if Contribution 2 were updated to explicitly name the tier taxonomy, since the 4-tier observability characterization is the strongest evidence that the abstraction layer design is non-trivial.

---

*End of Review — Round 8*
