# Plugin Taxonomy and Explanation Hierarchy Review — Round 8
**Reviewer role:** Plugin and Explanation Hierarchy Reviewer
**Paper:** AuditTrack v7.1 — `AUDITTRACK_FULL_LATEX_v7.1.tex`
**Previous score (Round 7):** 5.0 / 10
**Review date:** 2026-04-25

---

## Score: 6.5 / 10

Three of the six Round 7 issues were fixed clearly; one was partially fixed; two remain unaddressed. The version header on line 5 of the LaTeX source confirms that v7.1 targeted the IC fixes from Round 7. The fixes that landed are consequential: the single most damaging issue (IC-2, the false "only Tier 1 and Tier 2" claim) is now corrected, and the "Tier 5 and Tier 6" terminology error (IC-5) is fixed. The stage-aware weight claim (previously described as scattered and implicit) has been consolidated into a named paragraph. However, Mode 2 remains absent, the faithfulness gradient sentence remains absent, and the bridging language between the "two levels" passage and the four-tier framework is not present.

---

## Per-Issue Verdict

### Issue 1 — [IC-2] "All seven trackers use only Tier 1 and Tier 2" (Round 7 finding: High severity, factual error)

**Status: FIXED**

The v7 text (line 406 in v7) read: "All seven validated trackers use only Tier 1 and Tier 2 components---structural faithfulness is preserved across the full tracker set."

In v7.1 (line 412), this has been replaced with: "All seven validated trackers require only Tiers~1, 2, and~3; Tier~4 (surrogate) is not required for any currently validated SORT-family tracker."

This is the correct fix. The new sentence now includes Tier 3, which is consistent with the per-tracker bullets that follow immediately (BoT-SORT lists CMC/ECC as T3 proxy; Deep OC-SORT lists observation-centric momentum as T3 proxy). The factual contradiction between the summary sentence and the per-tracker bullets has been eliminated. Additionally, line 488 (in the Structural Faithfulness subsection) reinforces this correctly: "Structural faithfulness applies to Tier~1 and Tier~2 components... Tier~3 components use proxy attribution, which carries an approximation."

The fix is complete and internally consistent.

---

### Issue 2 — [IC-5] "Tier 5 and Tier 6 modes" (Round 7 finding: High severity, terminology error)

**Status: FIXED**

The v7 text (line 413 in v7) read: "Tier 5 and Tier 6 modes are reserved for future non-SORT trackers..."

In v7.1 (line 419), this now reads: "Modes~5 and~6 are reserved for future non-SORT trackers with partially or fully learned cost functions."

This is correct. The terminology is now consistent with the Audit Engine section (line 436): "Modes~5--6 for non-SORT trackers are reserved for future work." Both occurrences now use "Modes" rather than the non-existent "Tiers 5/6." The four-tier, six-mode distinction is no longer conflated in a single phrase. The fix is complete.

---

### Issue 3 — [Stage-aware claim] Explicit per-stage weight claim for BoT-SORT Stage 2

**Status: FIXED**

The Round 7 review noted that the per-stage weight claim ("Stage 1 uses full capability-aware weights, Stage 2 is IoU-only") was distributed across multiple sections but never stated as a unified declarative claim.

In v7.1 (lines 393–394), a named paragraph has been added under "Adapter correctness":

> **Stage-aware weights for BoT-SORT.**
> For BoT-SORT Stage~2 specifically, the capability set reduces from $\mathcal{S}_T = \{\text{iou}, \text{app}\}$ to $\mathcal{S}_{T}^{(2)} = \{\text{iou}\}$, yielding $w_{\text{iou}}^{T,2} = 1.000$. This is the only tracker in the validated set where effective weights differ by stage.

This paragraph is precise, mathematically grounded, and clearly states the claim. It resolves the implicit/scattered presentation from v7. The placement within the Adapter section (Section 3.3) is appropriate since it directly follows the capability-aware weighting equation and the correctness verification statement.

One minor residual: the footnote on line 355 (about weights collapsing to "two configurations: IoU-only and IoU+appearance") is not updated to acknowledge that the two-configuration statement is a per-tracker-level view and that stage-aware trackers have per-stage vectors. This footnote is now in mild tension with the Stage-aware paragraph added at line 393, but the tension is less damaging than in v7 because the Stage-aware paragraph exists and is close in proximity. This is a low-severity residual.

---

### Issue 4 — [Mode 2 absence] Mode 2 (feature contribution) not mentioned in the explanation hierarchy

**Status: NOT FIXED**

The Audit Engine section (lines 433–436) still describes only Mode 1, Mode 3, Mode 4, and Modes 5–6. Mode 2 (feature contribution — the mathematical decomposition of cosine distance into per-dimension contributions, Tier 1 structural faithfulness) remains completely absent from the paper text.

The text reads:
> Mode~1 (direct cost decomposition) is always active for all trackers.
> Mode~3 (stage-aware decomposition) is active for multi-stage trackers...
> Mode~4 (plugin attribution) is available for trackers with CMC/NSA-Kalman/OCM plugins...
> Modes~5--6 for non-SORT trackers are reserved for future work.

Mode 2 is not mentioned anywhere in the paper. For a reader encountering Mode numbers 1, 3, 4, 5–6, the absence of Mode 2 in the list creates an implicit gap. A reader will notice the numbered sequence skips directly from Mode 1 to Mode 3. This either signals an omission or raises the question of whether Mode 2 was intentionally excluded without explanation.

The design document EXPLANATION_HIERARCHY.md defines Mode 2 as a Tier 1 structural decomposition of appearance cost available for DeepSORT, BoT-SORT, StrongSORT, and Deep OC-SORT. This is scientifically novel (per-dimension cosine distance decomposition without any surrogate model) and its absence from the paper remains a missed contribution claim. No change has been made from v7.

---

### Issue 5 — [Faithfulness gradient] Decreasing faithfulness from Tier 1 to Tier 3 (or Tier 4) clearly communicated

**Status: NOT FIXED**

The Round 7 review identified the absence of any sentence explicitly stating that Tier 1 through Tier 4 represents a decreasing gradient of structural faithfulness.

In v7.1, the four-tier framework (lines 403–410) defines each tier in isolation with a brief faithfulness qualifier ("Structurally faithful by construction," "Structurally faithful per stage," "Empirically validated estimation," "Approximation only"), but no sentence ties these qualifiers together into an explicit gradient. The word "decreasing" does not appear anywhere in the paper. The word "progressively" does not appear. No sentence of the form "Moving from Tier 1 to Tier 4, explanations become progressively less structurally faithful" exists in the paper.

The faithfulness distinction is partially recoverable from Structural Faithfulness subsection (line 488): "Structural faithfulness applies to Tier~1 and Tier~2 components... Tier~3 components use proxy attribution, which carries an approximation." However, this is a two-group statement (T1/T2 = structural; T3 = proxy) rather than a gradient across four tiers.

For the WACV audience (predominantly tracking practitioners, not XAI specialists), the gradient framing is important for understanding why the tier ordering matters. A single sentence in the four-tier framework paragraph would close this gap without adding space cost. The fix is absent.

---

### Issue 6 — [IC-1 bridge] Bridging language between Section 3.3 "two levels of fidelity" and Section 3.4 "four-tier framework"

**Status: PARTIALLY FIXED**

The Round 7 review identified that Section 3.3 Structural Faithfulness (now Section 3.6 in v7.1) says "We distinguish two levels of explanation fidelity," while the Plugin Taxonomy section (Section 3.4 in v7.1) introduces a four-tier framework — creating an apparent contradiction without bridging text.

**What changed in v7.1:** The section ordering has been restructured. In v7, the sequence was: Adapters (3.3) → Plugin Taxonomy (3.4) → Audit Engine (3.5). In v7.1, the Structural Faithfulness subsection (formerly Section 3.3 in v7) has moved to become Section 3.6, appearing AFTER Plugin Taxonomy (3.4) and Audit Engine (3.5). This reordering partially addresses the issue: a reader now encounters the four-tier framework (3.4) before the "two levels" statement (3.6), so the four-tier framework has primacy.

**What was not added:** There is still no bridging sentence that explicitly maps the two frameworks onto each other. Line 488 in Section 3.6 partially serves this function: "Structural faithfulness applies to Tier~1 and Tier~2 components... Tier~3 components use proxy attribution." This maps Tiers 1/2 to structural faithfulness and Tier 3 to empirical faithfulness (proxy), implicitly connecting the two-level binary to the four-tier spectrum. However, the mapping is incomplete: Tier 4 (Surrogate) is not explicitly mapped to either fidelity level in this sentence, and no sentence says "The four tiers in Section 3.4 refine the two fidelity levels described here: Tiers 1–2 map to structural faithfulness, Tier 3 to empirical, Tier 4 to approximation-only."

The reordering reduces the apparent contradiction but does not eliminate it. A reader who reads Section 3.6 in isolation (or who skipped 3.4) will still encounter "two levels" without understanding how those two levels relate to the four tiers already described. The partial credit is for the reordering; the full fix (an explicit bridging sentence) is absent.

---

## Summary Table

| Issue ID | Description | Round 7 Severity | Round 8 Status |
|----------|-------------|-----------------|----------------|
| IC-2 | "Only T1 and T2" false claim | High | **Fixed** |
| IC-5 | "Tier 5 and Tier 6 modes" terminology | High | **Fixed** |
| Stage | Per-stage weight claim for BoT-SORT Stage 2 | Medium | **Fixed** |
| Mode 2 | Feature contribution mode absent | Medium | **Not fixed** |
| FG-1 | Decreasing faithfulness gradient absent | Medium | **Not fixed** |
| IC-1 bridge | Bridging between "two levels" and "four tiers" | Medium | **Partially fixed** |

---

## New Issues Identified in v7.1

### New-1: Section ordering creates a forward-reference problem (Low severity)

In v7.1, line 488 of the Structural Faithfulness subsection (Section 3.6) refers to Tier 3 components: "Tier~3 components (CMC/ECC for BoT-SORT and StrongSORT; observation-centric momentum for OC-SORT and Deep OC-SORT) use proxy attribution." The Tier 3 concept was introduced in the Plugin Taxonomy subsection (Section 3.4, line 408). The cross-reference is directionally correct (the Tiers are defined before they are used in Section 3.6). However, Section 3.6 references Tier 3 without a cross-reference to Section 3.4, leaving the reader to recall the tier definition. A parenthetical "(see Sec.~\ref{sec:plugin_taxonomy})" would close this minor gap.

### New-2: StrongSORT CMC listed in line 488 but not in per-tracker bullets (Low severity)

Line 488 states: "Tier~3 components (CMC/ECC for BoT-SORT and StrongSORT; ...)" — this correctly reflects the design documents. However, the per-tracker bullet in the Plugin Taxonomy (line 415) for StrongSORT reads only: "IoU + appearance (T1); cascade matching (T2)." CMC/ECC for StrongSORT is mentioned in line 488 but absent from the per-tracker profile in line 415. This internal inconsistency within the paper (first identified as IC-3a in Round 7, still present in v7.1) should be corrected.

### New-3: Stage-aware paragraph placement (Low severity)

The "Stage-aware weights for BoT-SORT" paragraph (lines 393–394) is placed between the "Adapter correctness" paragraph and the Plugin Taxonomy subsection heading. Logically, stage-aware weight information belongs either in the Plugin Taxonomy (with the BoT-SORT profile) or in the Capability-aware weighting paragraph (after Eq. 2). Its current placement as a named paragraph within the Adapter section is serviceable but slightly disjointed — it feels like an afterthought appended after the correctness discussion rather than a primary claim. This is a presentation issue, not a factual error, and was not introduced by v7.1 (v7 lacked the paragraph entirely, so any placement is an improvement).

---

## Comparison with Round 7

| Dimension | Round 7 (v7) | Round 8 (v7.1) |
|-----------|-------------|----------------|
| Critical factual errors (IC-2, IC-5) | 2 present | 0 present |
| Stage-aware claim | Absent | Present, well-formed |
| Mode 2 | Absent | Absent |
| Faithfulness gradient | Absent | Absent |
| Bridging language (two levels ↔ four tiers) | Absent | Partially present via reordering |
| New issues introduced | IC-3a (StrongSORT CMC) | IC-3a persists; two new low-severity items |

The two fixes of highest impact (IC-2 and IC-5) have been applied correctly. The paper no longer contains a sentence that is directly falsifiable by the reader looking at the next paragraph, and the Tier/Mode terminology is now consistent throughout the framework section. These were the changes most likely to trigger rejection by a diligent reviewer, and their resolution accounts for the score increase from 5.0 to 6.5.

---

## Remaining Actions Required Before Submission

The following items must be addressed in Round 9. They are ordered by priority:

**Priority 1 (required before submission):**
1. **Add Mode 2** to the Audit Engine section's mode list. A single sentence is sufficient: "Mode~2 (feature contribution) is available for trackers with appearance cost components (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), decomposing the cosine distance into per-feature-dimension contributions — a Tier~1 structural decomposition requiring no surrogate." This closes the numbered sequence gap (Mode 1, then Mode 3) and adds a genuine contribution claim.

2. **Add CMC/ECC (T3) to StrongSORT's per-tracker bullet** (line 415) to resolve the inconsistency with line 488. The bullet should read: "IoU + appearance (T1); cascade matching (T2); CMC/ECC (T3 proxy)."

**Priority 2 (recommended before submission):**

3. **Add one faithfulness gradient sentence** in the four-tier framework paragraph. After the four bullet points, add: "Moving from Tier~1 to Tier~4, explanations become progressively less structurally faithful: Tiers~1 and~2 read actual computed costs (structural guarantee), Tier~3 estimates plugin contribution via observable I/O (empirical validation), and Tier~4 requires post-hoc behavioral attribution (approximation only)." This is one sentence and materially improves XAI positioning for a non-XAI audience.

4. **Add explicit bridging sentence** in the Structural Faithfulness subsection, after the "two levels" paragraph. After line 486, add: "The four-tier framework (Sec.~\ref{sec:plugin_taxonomy}) refines this binary: Tiers~1 and~2 carry structural faithfulness guarantees; Tier~3 carries empirical faithfulness; Tier~4 provides approximation-only attribution." This resolves the reader's need to mentally reconcile "two levels" with "four tiers."

**Priority 3 (polish, low urgency):**

5. Fix the Stage-aware paragraph placement or add a forward reference to it from the BoT-SORT per-tracker bullet.
6. Add cross-reference in line 488 to Section 3.4 for the Tier definitions.
7. Update the footnote on line 355 to acknowledge that the two-configuration simplification is a per-tracker view and that stage-aware trackers have per-stage vectors.

---

## Overall Verdict

**Minor revision.**

The paper is no longer in the state it was at Round 7, where two high-severity errors (one factual, one terminological) would have been caught immediately by a careful reviewer. Those errors are fixed. The stage-aware claim is now a first-class paragraph rather than a scattered implicit observation. These changes represent meaningful progress.

However, three issues from Round 7 remain open (Mode 2 absence, faithfulness gradient absent, bridging language absent), and a pre-existing internal inconsistency (StrongSORT CMC absent from per-tracker bullet) persists. None of the three open issues would cause outright rejection, but Mode 2's absence creates a numbered-sequence gap (Mode 1 → Mode 3) that any attentive reviewer will query. The faithfulness gradient and bridging language gaps are important for the XAI positioning argument with a non-specialist audience.

With the Priority 1 and Priority 2 fixes applied, the plugin taxonomy and explanation hierarchy would be at a submission-ready level. The framework is conceptually sound and the round 8 version is significantly cleaner than round 7; the remaining gaps are presentation and completeness issues rather than correctness errors.
