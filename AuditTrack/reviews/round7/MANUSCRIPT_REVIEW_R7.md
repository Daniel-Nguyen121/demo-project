# AuditTrack v7 Manuscript Review

**Date:** 2026-04-25
**Reviewer:** Manuscript Review Agent (Round 7)
**Document:** AUDITTRACK_FULL_LATEX_v7.tex (1523 lines)
**Target venue:** WACV 2027 Applications Track (8-page limit + references)

---

## Overall Score: 7.2 / 10

**Page budget:** MARGINAL — the main body almost certainly exceeds 8 pages as-is; requires targeted cuts before submission.

**Overall verdict: MINOR REVISION** (with mandatory page-budget surgery)

The paper has strong conceptual foundations, a well-defended positioning, and a coherent 4-contribution structure. The v7 additions (Section 3.4, Section 4.6) strengthen the technical depth but push the paper past a safe page budget. No fatal scientific claims, no fundamental inconsistencies, no overclaims. The revisions needed are structural and presentational, not conceptual.

---

## 1. Contribution Clarity

### Score: 8/10

**Assessment:** The four contributions stated in Section 1 are crisp, defensible, and correctly scoped:

1. Tracker-agnostic audit abstraction (7 adapters)
2. Structurally faithful cost decomposition
3. 11-category failure attribution taxonomy
4. Cross-tracker failure profile analysis

All four are consistently echoed in Related Work (Section 2.5), the conclusion, and the abstract. No internal contradiction exists between what is claimed and what the framework delivers.

**The implicit 5th contribution problem:** v7 adds Section 3.4 (Plugin Taxonomy and Explanation Tiers) and Section 4.6 (Plugin-Aware and Stage-Aware Analysis). Together, these constitute a new technical layer: a 4-tier explanation fidelity framework that goes beyond the original "cost decomposition is structurally faithful" claim. This material:
- Introduces a Tier 1–4 (and reserved Tier 5–6) classification of component observability
- Defines proxy and surrogate modes for Tier-3/Tier-4 components
- Adds per-tracker plugin tier profiles

This is meaningful new methodology, but it is not named as a contribution. The paper currently smuggles it into Section 3.4 as if it were merely a design detail of the adapter layer. Two options:

**Option A (recommended):** Fold it into Contribution 2: rename from "Structurally faithful cost decomposition" to "Structurally faithful cost decomposition with graded explanation fidelity (4-tier taxonomy)." Requires one sentence addition to the contribution bullet and minor rewording in Section 3.5 (Structural Faithfulness).

**Option B:** Add a crisp 5th contribution bullet: "A 4-tier plugin explanation taxonomy characterizing the fidelity level of each cost component across the SORT-family, demonstrating that all seven validated trackers achieve Tier-1 or Tier-2 fidelity." This is defensible but makes the contribution list longer and may dilute the paper's focus.

Option A is clearly preferable for WACV: tighter narrative, same technical content.

---

## 2. Page Budget

### Score: 5/10 — MARGINAL (likely over 8 pages)

**Approximate column-inch accounting of main body (Sections 1–6, excluding references and appendix):**

| Section | Approximate content | Est. columns |
|---------|-------------------|-------------|
| Abstract | 9 lines text | 0.4 |
| S1: Introduction | ~65 lines text + Eq.1 + 4-item list | 1.8 |
| S2: Related Work | ~100 lines text + Table 1 (positioning, ~15 rows) | 2.8 |
| S3: Framework | ~130 lines text + code block + Eq.2 + Table 1 (adapters) + **new Section 3.4 (~55 lines text + 2 lists)** | 3.5 |
| S4: Experiments | ~180 lines text + Table 2* (full-width, 13 rows) + Table 3* (full-width, 21 rows tracked) + Table 4 (XAI, 4 rows) + Table 5 (overhead, 7 rows) + **new Table 6 (plugin, 5 rows) + new Table 7 (stage, 4 rows)** + Figs 2–4 (placeholders) | 5.5–6.0 |
| S5: Discussion | ~55 lines text across 5 discussion points | 1.3 |
| S6: Conclusion | ~12 lines | 0.4 |

*Full-width (table*) tables span two columns and consume significant vertical space.

**Total estimate: approximately 15–16 column-inches = roughly 7.5–8.0 pages.**

This is marginal. Two full-width tables (Table 2, failure profiles; Table 3, tracking performance) each consume approximately 0.5 pages. With placeholder figures (three 2cm placeholder boxes at Figure 2, 3, 4), the layout may balloon further when actual figures replace the placeholders. Real figures will almost certainly be taller than the 2cm placeholder height.

**Specific page-budget risks:**
1. Figure 1 (architecture, full-width with 2.5cm top + 2.5cm bottom padding) = ~1.0 column on its own.
2. Section 3.4 adds ~0.6 columns that were not in v6.
3. Section 4.6 with Tables 6 and 7 adds ~0.8 columns.
4. When placeholder Figures 2, 3, 4 are replaced with real figures, each will likely consume 0.8–1.2 columns rather than the ~0.5 columns of the placeholder box.

**Bottom line:** The paper is technically at the limit with placeholder figures. With real figures it will exceed 8 pages. The v6 review already flagged ~0.5-page risk; v7 adds another ~1.4 columns of new content without removing anything.

**Recommended cuts (in priority order):**
1. **Move Section 3.4 (Plugin Taxonomy) entirely to the appendix** — fold the key Tier-1/Tier-2 observation into one paragraph in Section 3.3 (Adapter section) and one sentence in Section 3.5 (Faithfulness). Saves ~0.6 columns. The tier profiles (per-tracker bullet list) can become Table S8 in the appendix.
2. **Collapse Tables 6 and 7 into a single merged table** — "Plugin-aware and stage-aware failure attribution" can be one compact table rather than two. Saves ~0.3 columns.
3. **Replace Figure 1 (full-width architecture diagram) with a single-column version** — The three-layer architecture can be described in a single-column figure at the cost of some visual elegance. Saves ~0.4 columns.

If all three cuts are applied, the estimated main body drops to ~6.5–7.0 pages, giving adequate margin for real figures.

---

## 3. Abstract Accuracy

### Score: 7/10

**What the abstract correctly states:**
- Seven trackers, three benchmarks: accurate
- Zero trainable parameters, does not modify base tracker: accurate
- Per-decision cost decomposition, failure attribution, decision traces: accurate
- "First audit framework for MOT": defensible given the ClarityTrack distinction made in Section 2.2
- Plugin-aware cost attribution and stage-aware decomposition: new last sentence, correctly describes Section 4.6

**Problems:**

**Problem A (critical): Two TBD placeholders remain in the abstract.**
Line 65: `ablation rate \tbd{}\%`
Line 66: `adds less than \tbd{}ms overhead per frame`

These are the two most reader-visible claims in the abstract. A submitted paper with `\tbd{}` in the abstract will be desk-rejected or viewed as incomplete by reviewers. These must be filled before submission. (This is expected since experiments are not yet run, but it is flagged as a critical pre-submission issue.)

**Problem B (structural): Last sentence of abstract is tacked on.**
The sentence "The framework additionally provides plugin-aware cost attribution and stage-aware decomposition for multi-stage trackers, revealing how each tracker plugin drives different failure types" reads as an afterthought appended to the abstract. It does not integrate naturally with the three enumerated validation claims. If the authors adopt the recommendation to fold the tier taxonomy into Contribution 2, this sentence should be integrated into the existing enumeration as claim (4), or restructured as part of the framework description sentence.

**Problem C (minor): Abstract does not mention cross-tracker failure profiles as a finding.**
The abstract enumerates three validation claims (cross-tracker profiles, faithful explanations, overhead). Finding (1) mentions cross-tracker failure profiles correctly. No change needed here — this is actually fine.

**Recommended fix:** Restructure the last sentence as: "We additionally demonstrate plugin-aware cost attribution and stage-aware decomposition for multi-stage trackers (ByteTrack, BoT-SORT), revealing how individual algorithmic plugins drive distinct failure types." This makes it a fourth enumerated finding rather than a tacked-on sentence.

---

## 4. Introduction–Body Alignment

### Score: 9/10

**Assessment:** This is the strongest aspect of the v7 paper. The four contribution bullets in the introduction are:
1. Tracker-agnostic audit abstraction → delivered by Section 3.1–3.3
2. Structurally faithful cost decomposition → delivered by Section 3.5, validated in Section 4.3
3. 11-category failure attribution taxonomy → delivered by Section 3.3 (audit engine), validated in Section 4.3
4. Cross-tracker failure profile analysis → delivered by Section 4.2 and Section 4.7 (theory analysis)

All four are delivered. The section references in the body match the promises in the intro. The key insight paragraph (lines 97–101) correctly sets up the CBM analogy, which is then formally stated in Section 3.5.

**Minor misalignment:** Contribution 1 mentions "Seven concrete adapters demonstrate that this interface covers the SORT-family design space from SORT (2016) to Deep OC-SORT (2023)." The body delivers this in Table 1, Section 3.3, and Table S2. However, Table S2 is in the appendix, meaning the detailed adapter specifications are not in the main paper. This is acceptable (the adapter count and line sizes are summarized in the main Table 1), but reviewers expecting per-adapter details in the main body may feel the claim is thinly supported. A one-line forward reference to Table S2 in Section 3.3 would help.

**The plugin taxonomy gap:** As noted in Section 1 above, Section 3.4's tier taxonomy is introduced in the body but not claimed in the introduction. A reviewer reading the intro will not expect a 4-tier fidelity classification to appear in Section 3.4. This creates a slight narrative discontinuity: the intro promises a "structurally faithful cost decomposition" and then Section 3.4 complicates this with "actually some components are Tier-3 proxy, some are Tier-4 surrogate." This should be foreshadowed in the introduction's Contribution 2 bullet.

---

## 5. Related Work Completeness

### Score: 8/10

**SparseTrack, MotionTrack, UCMCTrack (new in v7):**
All three are correctly positioned in Section 2.1 as SORT-family extensions that "continue to expand the family." The integration is grammatically smooth: they appear after the existing list ending with "(Hybrid-SORT)" as a separate clause. The positioning is accurate — none of these three is cited as a target for AuditTrack adapters, which is honest (they are not in the validated 7-tracker set). The additions correctly demonstrate awareness of the expanding family without overclaiming coverage.

**Minor grammatical issue in the SparseTrack/MotionTrack sentence:** Line 140 reads:
> "...and adaptive cue weighting (Hybrid-SORT), SparseTrack~\cite{liu2023sparsetrack}, MotionTrack~\cite{qin2023motiontrack}, and UCMCTrack~\cite{yi2024ucmctrack} continue to expand the family."

The transition from a parenthetical list "(Hybrid-SORT)" to a new subject "SparseTrack...continue" is syntactically jarring. The sentence structure implies SparseTrack/MotionTrack/UCMCTrack are in a different grammatical unit from the earlier list, but the comma after "(Hybrid-SORT)" makes it ambiguous whether these three are appositives or a new main clause. **This is one of the top-3 writing issues (see Section 8 below).**

**HOTA factorization sentence:**
Line 198–199 contains a near-verbatim repetition:
- Line 198: "HOTA~\cite{luiten2021hota} factorizes tracking quality into DetA $\times$ AssA, separating detection from association accuracy---but this decomposition is aggregate, not per-decision."
- Line 199: "The HOTA factorization into $\text{DetA} \times \text{AssA}$ provides aggregate-level separation but cannot classify individual association errors by root cause~\cite{luiten2021hota}."

These two consecutive sentences say essentially the same thing with different wording. This is likely an artifact of v7 adding line 199 without removing or editing line 198. One of these sentences should be deleted. **This is one of the top-3 writing issues (see Section 8 below).**

**ClarityTrack positioning:** Still strong — the "three orders of magnitude in granularity" distinction is clear and defensible.

**Missing citation:** The paper cites TIDE's "decomposition philosophy from detection to association" in multiple places but never cites its extension to association-level tools by TrackEval and MOTChallenge analysis. This is fine — the existing coverage is adequate. No new citations are needed.

---

## 6. Section 4.6 (Plugin-Aware and Stage-Aware Analysis — Blocks 6–7)

### Score: 6/10

**Does it fit naturally?**
Partially. The two blocks (Blocks 6 and 7) logically follow from Section 3.4 (Plugin Taxonomy) and represent the experimental validation of the tier taxonomy. The sequencing makes intellectual sense: introduce the taxonomy in Section 3.4, validate it experimentally in Section 4.6.

**Problems:**

**Problem A: The section feels tacked on rather than integrated.**
The experiment section flows: Setup (4.1) → Cross-Tracker Failure Profiles (4.2) → Failure Profile Insights (4.3) → XAI Faithfulness (4.4) → Overhead (4.5) → Case Study (4.6, in v6) → Standard Tracking Performance (4.7) → Theory-Motivated Analysis (4.8) → **Plugin-Aware and Stage-Aware Analysis (4.9, new in v7).**

This ordering puts the plugin-specific analysis after the general tracking performance table, after the theory analysis, which breaks the logical progression. Plugin-aware analysis is a specialization of the failure profiles (Section 4.2), so Section 4.6 should logically follow Section 4.2/4.3 rather than being appended at the end of experiments.

**Recommended reordering:** Move Section 4.6 (Blocks 6–7) to immediately after Section 4.3 (Failure Profile Insights). The new sequence would be: 4.2 (Cross-tracker profiles) → 4.3 (Insights) → **4.4 (Plugin-Aware and Stage-Aware, formerly 4.6)** → 4.5 (XAI Faithfulness) → 4.6 (Overhead) → 4.7 (Case Study) → 4.8 (Standard Performance) → 4.9 (Theory Analysis). This would position the plugin taxonomy validation directly after the failure profiles it deepens.

**Problem B: Both tables (Table 6, Table 7) are entirely TBD.**
Every cell in both tables is `\tbd{}`. While this is consistent with the paper's pre-experiment status, the section therefore makes descriptive claims about what the analysis "reveals" without any actual data. Sentences like "This reveals, for example, whether appearance or IoU drives ID switches in high-density scenes for BoT-SORT vs. StrongSORT" are vacuous without the data. The text around TBD-filled tables needs to be written as hypotheses or expected findings rather than declarative results.

**Problem C: "Block 6" and "Block 7" labels are unusual for a vision paper.**
The bolded labels `\textbf{Block~6: Plugin-aware cost analysis.}` and `\textbf{Block~7: Stage-aware decomposition}` use non-standard nomenclature. WACV reviewers may find these labels odd — "Block" is not standard subsection framing in this field. Recommend replacing with standard bold paragraph titles: "Plugin-aware cost attribution." and "Stage-aware decomposition for multi-stage trackers."

---

## 7. Appendix

### Score: 8/10

**Structure:**
The appendix is well-structured with 8 numbered sections (S1–S8 effectively), each with a table:
- S1: Effective weights per tracker (Table S1) — moved from main body in v7
- S2: Adapter implementation details (Table S2)
- S3: Cause-prediction validation (Table S3)
- S4: Per-sequence tracking results (Table S4)
- S5: Cross-tracker failure profiles on MOT20 and DanceTrack (Table S5)
- S6: Threshold sensitivity matrix (Table S6)
- S7: Audit log examples (JSONL example)
- S8: Edge overhead on Jetson Orin Nano (Table S7 — note: this is labeled Table S7 in the paper, which is correct)
- S9: Reproducibility checklist

**Table S1 move (from v6 main body):**
The move of Table S1 (effective weights per tracker) to the appendix is correctly executed. The main body Section 3.3 retains the key result as a sentence: "the key result is that weights collapse to two configurations: IoU-only ($w_{\text{iou}}^T = 1.0$) and IoU+appearance ($w_{\text{iou}}^T = 0.588$, $w_{\text{app}}^T = 0.412$)." The forward reference "Table~S1 (supplementary)" is in place. This move is clean and appropriate.

**Numbering inconsistency:**
The appendix sections are labeled with `\section{}` commands (producing Section A, B, C... or numbered Section 1, 2... depending on the WACV style). The tables inside are manually labeled "Table S1", "Table S2", etc. in their captions, but the LaTeX `\label{tab:effective_weights}` (Table S1), `\label{tab:adapter_details_supp}` (Table S2) etc. do not automatically produce "S1" numbers in LaTeX. Verify that the WACV style's appendix numbering produces the "Table S1" labels as expected, or add manual `S` prefixes consistently.

**Table S5 caption inconsistency:**
Table S5's caption says "Same format as Table~\ref{tab:failure_profiles} in the main paper" but Table~\ref{tab:failure_profiles} in the main paper is labeled Tab. 2 (cross-tracker failure profiles on MOT17). The caption should say "Table~2" rather than using the ref macro, or use the ref macro and verify it resolves correctly.

**Missing appendix entry:** There is no appendix section explicitly discussing the hyperparameter sensitivity analysis (Table S6 is the sensitivity matrix). The main body Section 4.1 references "Table~S5" for the sensitivity analysis: "We additionally report a hyperparameter sensitivity analysis (Appendix, Table~S5)." However, in the appendix, Table S5 is "Cross-tracker failure profiles on MOT20 and DanceTrack" and Table S6 is the "Threshold Sensitivity Matrix." The cross-reference is wrong: the main body should say "Table~S6" for the sensitivity analysis. This is a factual cross-reference error.

---

## 8. Writing Quality — Top 3 Issues

### Issue 1 (CRITICAL): Duplicate HOTA sentences in Section 2.4

**Location:** Lines 198–199, Section 2.4 (Failure Analysis and Operational Monitoring)

**Current text:**
> "HOTA~\cite{luiten2021hota} factorizes tracking quality into DetA $\times$ AssA, separating detection from association accuracy---but this decomposition is aggregate, not per-decision. The HOTA factorization into $\text{DetA} \times \text{AssA}$ provides aggregate-level separation but cannot classify individual association errors by root cause~\cite{luiten2021hota}."

These two consecutive sentences convey identical information with near-identical structure. This is clearly an editing artifact: the second sentence was added in v7 without removing or properly merging with the first. It will immediately strike reviewers as a copy-paste error.

**Fix:** Delete lines 199 entirely. The first sentence is more concise and sufficient.

---

### Issue 2 (SIGNIFICANT): Syntactically broken run-on sentence introducing SparseTrack/MotionTrack/UCMCTrack in Section 2.1

**Location:** Lines 140–141, Section 2.1

**Current text:**
> "The SORT-family tracking-by-detection paradigm~\cite{...} has evolved from IoU-only matching (SORT) through multi-component costs incorporating appearance (DeepSORT, StrongSORT), camera motion compensation (BoT-SORT), observation-centric momentum (OC-SORT), two-stage association (ByteTrack), and adaptive cue weighting (Hybrid-SORT), SparseTrack~\cite{liu2023sparsetrack}, MotionTrack~\cite{qin2023motiontrack}, and UCMCTrack~\cite{yi2024ucmctrack} continue to expand the family."

The grammatical problem: the main clause "has evolved from...through...and adaptive cue weighting (Hybrid-SORT)" ends without a period. What follows — "SparseTrack...continue to expand" — is a new independent clause but is joined by only a comma, creating a comma splice. Additionally, the three new trackers are syntactically ambiguous: a reader cannot tell whether they are the final items in the "through..." list or a separate grammatical unit.

**Fix:** End the first sentence at "(Hybrid-SORT)." and begin a new sentence: "More recent additions including SparseTrack~\cite{liu2023sparsetrack}, MotionTrack~\cite{qin2023motiontrack}, and UCMCTrack~\cite{yi2024ucmctrack} continue to expand the family's coverage of motion and spatial association strategies."

---

### Issue 3 (MODERATE): Awkward capability-aware weighting paragraph in Section 3.3

**Location:** Lines 351–354, Section 3.3 (Tracker Adapters)

**Current text:**
> "where $\mathcal{S}_T$ is the set of cost components available in tracker~$T$ and $w_k$ are the base (prior) weights reflecting default relative importance (IoU: 0.50, appearance: 0.35, confidence: 0.15). The base weights reflect a tracker-design prior: spatial overlap (IoU) is the most universal association cue, appearance features add the strongest discriminative power when available, and confidence is an indirect signal --- hence the priority ordering IoU (0.50) $>$ appearance (0.35) $>$ confidence (0.15). This ensures fair cost decomposition regardless of tracker capabilities: weights always sum to unity, unavailable components receive zero weight, and the relative ordering among active components is preserved."

The awkwardness has two sources:
1. The base weight rationale (IoU: 0.50, appearance: 0.35, confidence: 0.15) is stated twice: once in the equation description and once in the follow-on sentence. The priority ordering "IoU (0.50) > appearance (0.35) > confidence (0.15)" is a verbatim repeat of what was just said in the equation description sentence.
2. The footnote at line 354 (about AuditTrack's effective weights vs. tracker's internal weights) is important and correctly placed, but the main paragraph should not need to repeat the numerical values that the footnote also discusses.

**Fix:** Merge the two sentences into one and remove the repeated values: "where $\mathcal{S}_T$ is the set of cost components available in tracker~$T$ and $w_k$ are the base (prior) weights reflecting default relative importance---spatial overlap (IoU: 0.50) is the most universal cue, appearance (0.35) provides the strongest discriminative power when available, and confidence (0.15) is an indirect signal. This ensures fair cost decomposition: weights always sum to unity, unavailable components receive zero weight, and the relative ordering among active components is preserved."

---

## 9. Per-Item Assessment Summary

| Focus Area | Score | Status |
|------------|:-----:|--------|
| Contribution clarity (4 contributions) | 8/10 | Good; implicit 5th contribution needs folding into C2 |
| Page budget | 5/10 | MARGINAL — v7 adds ~1.4 columns without cuts; risk of overrun when real figures replace placeholders |
| Abstract accuracy | 7/10 | TBD placeholders are pre-submission blockers; last sentence awkwardly appended |
| Introduction–body alignment | 9/10 | Strong; minor foreshadowing gap for tier taxonomy |
| Related work completeness | 8/10 | New citations placed correctly; HOTA duplication error must be fixed |
| Section 4.6 fit | 6/10 | Logically sound but placed in wrong position in experiment sequence; "Block" labels non-standard |
| Appendix quality | 8/10 | Clean structure; Table S5/S6 cross-reference in main body is wrong (S5 vs S6 mismatch) |
| Writing quality | 6/10 | Three identified issues; two are editing artifacts (duplication, run-on) |

---

## 10. Pre-Submission Blocklist

These issues MUST be resolved before submission:

1. **TBD in abstract** (lines 65–66): Fill ablation rate and overhead numbers, or rewrite claims conditionally.
2. **HOTA duplicate sentences** (lines 198–199): Delete one. Immediate desk-rejection risk if a reviewer spots this as negligent editing.
3. **Table S5/S6 cross-reference error** (Section 4.1 setup paragraph): Main body says "Table~S5" for sensitivity analysis but Table S5 is failure profiles; sensitivity is Table S6. Fix the reference.
4. **Section 3.4 page budget**: If not moved to appendix, the paper will likely exceed 8 pages with real figures. Must decide before layout-checking.

---

## 11. Issues to Address in Minor Revision

These are important but not pre-submission blockers:

1. Fold the tier taxonomy into Contribution 2 in the intro (one sentence addition, one sentence edit).
2. Fix run-on sentence introducing SparseTrack/MotionTrack/UCMCTrack (Issue 2 above).
3. Fix capability-aware weighting paragraph repetition (Issue 3 above).
4. Reorder Section 4.6 to follow Section 4.3 (not at end of experiments).
5. Replace "Block 6" / "Block 7" labels with standard paragraph titles.
6. Add forward reference to Table S2 in Section 3.3 for detailed adapter specifications.
7. Verify appendix table LaTeX labels produce correct "Table S1..." numbering under WACV style.

---

## 12. Issues Carried Forward from v6 (Not Fully Resolved)

| v6 Issue | v7 Status |
|----------|-----------|
| R1: Base weight rationale not stated | RESOLVED — Eq. 2 paragraph now explains the priority ordering, footnote clarifies audit vs. internal weights |
| R2: YOLOX-X vs. YOLOv11-m detector inconsistency | CHECK NEEDED — Section 4.1 correctly says YOLOX-X, but Table 3 caption (standard tracking performance) says "All trackers use the same YOLOX-X detector" — consistent. The v6 concern about YOLOv11-m in the tracker table caption appears resolved. |
| R3: Audit weights vs. tracker internal weights distinction | RESOLVED — footnote at line 354 explicitly addresses this |
| R4: Qualitative predictions only (theory analysis) | PARTIALLY RESOLVED — a falsifiable quantitative prediction is now included in the theory analysis (2x ratio claim for DeepSORT on DanceTrack vs. MOT17) |
| R5: Page budget risk | WORSENED — v7 adds ~1.4 columns; original risk was ~0.5 columns |
| R6: MPNTrack "minor adapter modification" claim | RETAINED — language is "may be feasible...but remain unvalidated" which is appropriately hedged |

---

## 13. WACV 2027 Applications Track Fit

**Overall: Good fit, contingent on page budget fix.**

The Applications Track specifically values: (1) practical utility demonstrated on real tasks, (2) clear deployment pathway, (3) zero-overhead or minimal-overhead framing. AuditTrack scores well on all three:
- Case study (Section 4.6) demonstrates a closed-loop diagnostic workflow
- Edge-aware audit modes (Section 3.6) and Jetson Orin testing directly address deployment
- Zero-parameter, zero-accuracy-change framing is a clean applications story

The main fit concern is that the paper has a strong systems/methodology flavor that may sit better in a Research Track than Applications Track. The applications justification needs the case studies and EU AI Act motivation to be prominent — both are present. The EU AI Act framing (lines 85–86) is well-executed and directly relevant to why practitioners need this.

A reviewer who views the paper as "just logging" is the primary rejection risk. Section 5's first discussion point directly addresses this ("The contribution is the systematic framework..."). This preemption is appropriate, but the response could be strengthened by quantifying the abstraction layer's non-triviality more concretely — for example, stating that naive logging would require ~700 lines of tracker-specific code vs. the 7 adapters averaging 74 lines each with zero shared boilerplate.

---

*End of Review — Round 7*
