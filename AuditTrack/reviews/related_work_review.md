# Related Work Section: 4-Perspective Review

**Date:** 2026-04-22
**File Reviewed:** `latex/sections/related_work.tex`
**Target Venue:** WACV (Applications Track)

---

## PART 1: 4-Perspective Review

---

### Reviewer 1: Related Work Quality

**Depth:** The section is appropriately deep for a WACV paper. Five subsections cover the major relevant areas with sufficient granularity. The MOT subsection (2.1) surveys 16 papers across the SORT family, generalization methods, domain adaptation, and challenging benchmarks. The XAI subsection (2.2) covers post-hoc spatial methods, concept-based methods, transformer-specific methods, and faithfulness concerns -- a strong four-group taxonomy. The failure analysis subsection (2.4) bridges detection error decomposition (TIDE), metric-level decomposition (HOTA), slice discovery, and MLOps monitoring with a clear progression.

**Synthetic vs. Descriptive:** The section is genuinely synthetic. Each subsection groups papers by theme and draws analytical conclusions rather than listing papers sequentially. For example, the XAI subsection groups methods into four coherent categories (post-hoc spatial, concept-based, transformer-specific, faithfulness evaluation) and shows why each category fails to address association-level explanation. The MOT subsection identifies the common thread ("every tracker computes a multi-component cost internally... and discards the per-term values") rather than simply summarizing each tracker.

**Gap Building:** Each subsection ends with a clear gap statement that builds toward AuditTrack's contribution. The progression is logical: MOT trackers lack diagnostic capability (2.1) -> XAI methods cannot explain association (2.2) -> edge trackers lack auditability (2.3) -> failure tools stop at detection or aggregate metrics (2.4) -> AuditTrack fills these four gaps (2.5).

**Transitions:** Transitions between subsections are generally smooth. The closing paragraph of 2.1 ("This diagnostic gap motivates examining whether explainable AI methods can address the opacity of association decisions") flows naturally into 2.2. The transition from 2.2 to 2.3 is implicit (section boundary) -- an explicit bridge sentence could improve flow, but this is minor.

**Minor Issues:**
- The DomainBed paragraph (end of Sec 2.1, second paragraph) feels slightly tangential. While the methodological caution is valid, it interrupts the MOT-to-generalization flow and its connection to AuditTrack's gap is indirect. Consider trimming or moving this to a parenthetical remark.
- The ClarityTrack paragraph at the end of Sec 2.2 is well-placed but the "three orders of magnitude in granularity" claim should be substantiated or softened (how is this quantified?).

**Score: 8.0/10**

---

### Reviewer 2: Novelty Positioning

**Overclaiming Check:** The section is commendably honest about what is reused vs. new. Section 2.5 explicitly states "None of these components is claimed as a contribution" for all base components (YOLOv11, Kalman filter, ByteTrack, Hungarian, TensorRT). The fourfold contribution list is scoped precisely: cost decomposition, failure taxonomy, XAI evaluation metrics, and edge auditability.

**Borrowed vs. New Distinction:** The CBM parallel is used appropriately -- it is framed as a "philosophical precedent" rather than claiming to be a CBM. The TIDE extension is honest: "extends TIDE's error decomposition from detection to tracking association." The section does not claim a novel tracking algorithm or SOTA accuracy.

**Section 2.5 Positioning:** This subsection is well-crafted. The opening paragraph lists reused components transparently. The fourfold contribution is clearly scoped. The closing disclaimer ("does not claim a novel tracking algorithm, state-of-the-art accuracy, or domain adaptation capability") preemptively addresses reviewer concerns. The framing as "a systems and evaluation contribution that is orthogonal to, and compatible with, advances in tracking algorithms" is both honest and strategically smart.

**Gap Argument Convincingness:** The gap argument is convincing because it is built from specific, verifiable claims:
1. No tracker retains per-decision cost decomposition (verifiable by checking SORT-family codebases).
2. No XAI method handles bipartite matching (verifiable by checking the XAI literature).
3. No failure tool classifies individual association errors (verifiable against TIDE, HOTA, TrackEval).
4. No edge tracker provides audit trails (verifiable against edge MOT literature).

A reviewer might push back on (1) by arguing that retaining cost terms is "trivial engineering." The positioning subsection partially addresses this by framing the contribution as the evaluation framework, not just the logging. This could be strengthened slightly.

**Minor Issues:**
- The "three orders of magnitude" claim (Sec 2.2, ClarityTrack comparison) could draw reviewer skepticism without justification. Either quantify it or soften to "much finer granularity."
- The reference to `Table~\ref{tab:positioning}` in Sec 2.5 is good practice but the table must exist elsewhere in the manuscript.

**Score: 8.5/10**

---

### Reviewer 3: Venue Fit (WACV Applications)

**Systems/Applications Appropriateness:** The related work strikes a good balance for a WACV applications paper. It covers practical systems (DeepStream SDK, edge hardware benchmarks, energy efficiency) alongside algorithmic contributions. The edge deployment subsection (2.3) is particularly appropriate for an applications venue, citing concrete FPS numbers, hardware platforms (Jetson Orin Nano), and deployment frameworks.

**Theory vs. Practice Balance:** The balance is right. The XAI subsection is the most theoretical but remains grounded in practical limitations (computational infeasibility of SHAP for structured decisions, non-differentiability of Hungarian algorithm for perturbation-based methods). The failure analysis subsection bridges academic tools (TIDE, HOTA) with industrial monitoring (WhyLogs, Evidently, Model Assertions), which is exactly the right tone for applications track.

**Citation Recency:** Good coverage of recent work. Citations span 2016-2026, with strong representation from 2023-2025: Hybrid-SORT (2024), GeneralTrack (2024), MASA (2024), IP-MOT (2024), CRAFT (2023), F-Fidelity (2024), ViT XAI survey (2024), ClarityTrack (2025), DepGraph pruning (2024), energy review (2026), YOLOv8 Jetson benchmarks (2025). The section is current.

**Minor Issues:**
- The `energyreview2026` citation is dated 2026, which is the current year -- this is fine if it is a published/accepted paper, but should be verified. If it is a preprint, it should be cited as such.
- The MLOps tools (WhyLogs, Evidently) are niche but appropriate for the applications angle. Good inclusion.

**Score: 8.5/10**

---

### Reviewer 4: Manuscript Quality

**Prose Quality:** The prose is professional and clean. Sentences are well-constructed with appropriate technical precision. The use of em-dashes, parenthetical clarifications, and inline math is consistent. The section reads well in a single pass.

**Passive Voice:** Passive voice is used judiciously but not overused. Active constructions dominate ("SORT established," "DeepSORT introduced," "ByteTrack proposed," "AuditTrack adds"). Good balance.

**Awkward Sentences:**
- "All three methods explain the perception layer (detection) but not the association layer (matching)." -- Clean.
- "Because the decomposed costs are the actual inputs to the Hungarian solver, faithfulness is guaranteed by construction, paralleling the structural faithfulness of Concept Bottleneck Models~\cite{koh2020concept} but for bipartite matching rather than classification." -- This sentence is long (38 words) but readable. Consider splitting for clarity.
- "the information that every SORT-family tracker computes but discards" -- This phrase appears essentially twice: once in Sec 2.1 (line 18-19) and once in Sec 2.5 (line 125). The repetition is intentional (bookending) but could be flagged by a careful reviewer as redundant.

**Citation Commands:** All citations use `\cite{}` correctly. No `\citep{}` or `\citet{}` needed since the section uses numerical citation style consistently. The reference to `Table~\ref{tab:positioning}` uses correct cross-referencing.

**Integration:** The section refers forward to the positioning table and backward to the gap analysis. The five-axis structure announced in the opening paragraph is delivered faithfully. The labels (`sec:rw_mot`, `sec:rw_xai`, etc.) are consistent with the opening paragraph's forward references.

**Minor Issues:**
- Line 27: The DomainBed sentence is 48 words long and contains a nested clause. Consider splitting.
- Line 62: "three orders of magnitude in granularity" -- this metaphor mixing magnitude with granularity is slightly awkward. "Three orders of magnitude finer in granularity" or simply "far finer granularity" would be cleaner.
- Line 115: The 11-category description (4+4+3) is information-dense for a related work section. This is borderline -- it previews the method, which is acceptable in a positioning subsection but could be trimmed.

**Score: 8.0/10**

---

## Score Summary

| Reviewer | Focus | Score |
|----------|-------|-------|
| Reviewer 1 | Related Work Quality | 8.0/10 |
| Reviewer 2 | Novelty Positioning | 8.5/10 |
| Reviewer 3 | Venue Fit (WACV Applications) | 8.5/10 |
| Reviewer 4 | Manuscript Quality | 8.0/10 |
| **Average** | | **8.25/10** |

**All scores >= 7.5. SECTION IS ACCEPTED.**

---

## PART 2: Required Changes

Since all scores are >= 7.5, no mandatory revision is required. However, the following **recommended improvements** were identified across reviewers:

### Recommended (Not Required) Fixes

1. **Soften "three orders of magnitude" claim** (Sec 2.2, line 62): Either provide a concrete justification (e.g., "from N scene types to M per-assignment decisions per sequence") or soften to "far finer granularity." This phrase also appears conceptually in the NOVELTY_CLARIFICATION doc, so the claim is intentional, but reviewers may question it without quantification.

2. **Trim or integrate the DomainBed sentence** (Sec 2.1, line 27): The 48-word sentence about DomainBed is tangential to AuditTrack's contribution. Consider shortening to a parenthetical remark: "...though DomainBed~\cite{gulrajani2021domainbed} has shown that domain generalization gains over ERM are not always robust under fair comparison."

3. **Split the long CBM sentence in Sec 2.5** (line 126): "Because the decomposed costs are the actual inputs to the Hungarian solver, faithfulness is guaranteed by construction, paralleling the structural faithfulness of Concept Bottleneck Models..." could be two sentences for readability.

4. **Verify `energyreview2026` citation** (Sec 2.3, line 83): Ensure this 2026-dated citation is a published or accepted work, not just a preprint. If preprint, cite accordingly.

5. **Ensure `tab:positioning` exists** (Sec 2.5, line 133): The forward reference to `Table~\ref{tab:positioning}` must be satisfied somewhere in the manuscript.

6. **Minor repetition** (Sec 2.1 line 18-19 vs. Sec 2.5 line 125): The phrase about trackers computing and discarding cost terms appears in both locations. This is an acceptable bookend but could be varied slightly in wording to avoid exact repetition.

---

## PART 3: Verdict

**ACCEPTED.** All four reviewers scored the section >= 7.5. No revision is produced.

The related work section is well-structured, synthetic rather than descriptive, honest about novelty boundaries, appropriate for WACV applications track, and written with professional quality prose. The five-subsection organization with a dedicated positioning subsection is a strong rhetorical strategy that preemptively addresses likely reviewer concerns about novelty.

The recommended improvements above are optional polish items that could elevate the section further but are not blocking issues.
