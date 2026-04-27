# Plugin Taxonomy and Explanation Hierarchy Review — Round 9
**Reviewer role:** Plugin and Explanation Hierarchy Reviewer
**Paper:** AuditTrack v7.2 — `AUDITTRACK_FULL_LATEX_v7.2.tex`
**Previous score (Round 8):** 6.5 / 10
**Review date:** 2026-04-25

---

## Score: 8.5 / 10

All five targeted fixes have been applied in v7.2. The numbered-mode sequence is complete, the faithfulness gradient sentence exists and is explicit, the Mode 5/6 to Tier 4 correspondence is now stated precisely, and the StrongSORT CMC/ECC omission from per-tracker bullets has been corrected. The bridging between the "two levels of fidelity" and the "four-tier framework" is substantially improved over v7.1 through the addition of an explicit mapping sentence at line 495. One residual weakness remains: the bridging sentence at line 495 does not map Tier 4 into the two-level binary, leaving a small gap that an XAI-specialized reviewer might probe. Additionally, two carry-forward issues from Round 8 (New-1 and New-3) persist at low severity. The paper has crossed the threshold from "minor revision required" to "conditionally acceptable," with only polish-level items remaining.

---

## Per-Issue Verdict

### FIX-A — Per-tracker plugin profiles: OC-SORT has OCM (T3); StrongSORT has CMC/ECC (T3); cascade = T2*

**Status: FIXED — Complete**

Lines 416–422 (Plugin Taxonomy subsection, per-tracker profile list):

- OC-SORT: "IoU (T1); OCM (T3, proxy)." — correct. The OCM plugin (observation-centric momentum) is now present with its Tier 3 annotation.
- StrongSORT: "IoU + appearance (T1); cascade matching (T2$^*$); CMC/ECC (T3 proxy)." — correct. This is the fix that resolves the Round 8 New-2 inconsistency: CMC/ECC was mentioned in line 495 but absent from the StrongSORT per-tracker bullet. It is now present in both locations. Internal consistency between the per-tracker bullets (lines 416–422) and the Structural Faithfulness bridging sentence (line 495) is achieved.
- Cascade matching notation: T2$^*$ with an immediate definitional sentence at line 423 ("T2$^*$ denotes cascade matching (multiple rounds within a single assignment stage), which is architecturally distinct from two-stage assignment"). This is precise and prevents conflation with ByteTrack-style two-stage assignment.
- Deep OC-SORT: "IoU + appearance (T1); OCM (T3, proxy)." — correct.
- BoT-SORT: "IoU + appearance (T1); Stage-2 IoU (T2); CMC/ECC (T3 proxy)." — correct.

The only omission is that DeepSORT's cascade matching is labeled T2$^*$ in the bullet but the footnote at line 423 does not repeat the T2$^*$ label inline for DeepSORT (it is listed in the BoT-SORT bullet as plain T2 without asterisk, correctly distinguishing true two-stage from cascade). This is internally consistent.

Table 1 (Tab.~\ref{tab:adapters}, lines 366–381) is consistent with the per-tracker bullets: CMC/ECC is marked for BoT-SORT and StrongSORT, Obs. momentum for OC-SORT and Deep OC-SORT, Assignment stages row shows 1* for DeepSORT and StrongSORT with the footnote explanatory. No inconsistency between the table and the per-tracker bullets.

**This issue is fully resolved.**

---

### FIX-D — Mode 2 (feature contribution) now present in the explanation hierarchy

**Status: FIXED — Complete**

Line 440 (Audit Engine section, cost decomposition modes):

> "Mode~2 (\emph{feature contribution decomposition}) is active for trackers with ReID appearance features (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), providing per-dimension cosine-distance decomposition of the appearance cost into per-feature-dimension contributions---a Tier~1 structural decomposition requiring no surrogate."

The mode sequence is now 1 → 2 → 3 → 4 → 5–6, with no gaps. The Round 8 finding that a reader would notice the jump from Mode 1 directly to Mode 3 is resolved. The description is technically precise and correctly classifies Mode 2 as Tier 1 (structural, no surrogate). The trackers for which Mode 2 activates (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT) match the set of trackers with ReID appearance features as listed in Table 1.

One minor observation: Mode 2 is described as "per-dimension cosine-distance decomposition" but the paper does not specify the dimension count or how dimension-level attributions are aggregated or surfaced in the audit log. This is a completeness gap at the level of technical detail, not a structural error, and is acceptable for a conference paper with a code release. The audit log example in Appendix A7 (line 1496) does not include a Mode 2 example record. A single additional JSONL example for Mode 2 would strengthen the supplementary, but this is optional polish.

**This issue is fully resolved.**

---

### FIX-E — Faithfulness gradient sentence added after tier list

**Status: FIXED — Complete**

Line 412 (immediately following the four-tier framework bullet list, lines 405–410):

> "This tier ordering reflects a decreasing faithfulness gradient: Tier~1 and~2 explanations carry a structural guarantee (the explanation reads the actual cost values), Tier~3 explanations carry an approximation with a documented proxy and a \texttt{proxy: true} audit flag, and Tier~4 would require surrogate modeling (not required for any currently validated tracker)."

The word "decreasing" now appears. The sentence covers all four tiers in a single pass and maps each to its faithfulness level. This is precisely the sentence recommended in Round 8 Priority 2 item 3, with equivalent content.

Two positive observations: (1) The sentence also introduces the `proxy: true` audit flag, which is a concrete implementation detail that validates the gradient claim (T3 is explicitly flagged in the output, not just described in prose). (2) The parenthetical "not required for any currently validated tracker" correctly contextualizes Tier 4, preventing the reader from assuming Tier 4 is live in the current system.

**This issue is fully resolved.**

---

### FIX-H — Mode 5/6 clarification with Tier 4 correspondence

**Status: FIXED — Substantially improved over v7.1**

Line 425 (immediately after the per-tracker profile list, within the Plugin Taxonomy subsection):

> "Modes~5 and~6 (behavioral and surrogate attribution) correspond to Tier~4 in the cost-accessibility classification; they arise only for architectures beyond the current SORT-family scope and are out of scope for this paper."

In v7.1, the equivalent text was: "Modes~5 and~6 are reserved for future non-SORT trackers with partially or fully learned cost functions." The v7.2 version is strictly better: it names what Mode 5 and 6 represent (behavioral and surrogate attribution), explicitly maps them to Tier 4, and provides the scoping rationale. This directly satisfies the requirement that Mode 5/6 correspondence to Tier 4 be stated.

Additionally, line 443 (Audit Engine section) maintains consistency: "Modes~5--6 for non-SORT trackers are reserved for future work." The two occurrences are now consistent in substance.

One minor issue: "behavioral and surrogate attribution" as labels for Mode 5 and Mode 6 individually is not defined anywhere else in the paper. The reader knows that Mode 5 = behavioral and Mode 6 = surrogate (or vice versa) only by inference from Tier 4's definition ("Component is fully opaque; post-hoc behavioral attribution is the only option"). The EXPLANATION_HIERARCHY.md design document presumably defines these, but the paper does not disambiguate Mode 5 from Mode 6 in terms of which is behavioral vs. surrogate. This is a very low-severity gap since both are labeled out of scope.

**This issue is fully resolved for the current SORT-family scope.**

---

### Bridging language — Between "two levels of fidelity" (Section 3.3) and "four-tier framework" (Section 3.4)

**Status: FIXED — Substantially complete; one residual gap at low severity**

The Round 8 assessment was "Partially fixed" (via reordering only). In v7.2, an explicit bridging sentence has been added.

Line 495 (Structural Faithfulness subsection, immediately after the "Two levels of explanation fidelity" paragraph at lines 489–493):

> "Structural faithfulness applies to Tier~1 and Tier~2 components---those that directly contribute scalar costs to the association matrix. Tier~3 components (CMC/ECC for BoT-SORT and StrongSORT; observation-centric momentum for OC-SORT and Deep OC-SORT) use proxy attribution, which carries an approximation; these are flagged with a \texttt{proxy: true} field in the audit log."

This sentence maps the two-level binary (structural / empirical) onto the tier system: Tiers 1–2 = structural faithfulness, Tier 3 = empirical / proxy. It also mentions the `proxy: true` implementation artifact, which is a concrete anchor.

**Residual gap (low severity):** The sentence at line 495 maps Tiers 1–3 to fidelity levels but does not map Tier 4. A reader encountering "two levels of fidelity" and then reading line 495 will still need to infer that Tier 4 (surrogate) maps to something below empirical faithfulness — perhaps a third level, or an out-of-scope regime. The Round 8 recommendation was: "Tier 4 provides approximation-only attribution." This qualifier was not added to the bridging sentence. However, the faithfulness gradient sentence at line 412 (FIX-E) partially compensates by stating that Tier 4 "would require surrogate modeling," so a careful reader can reconstruct the mapping. The gap is reduced to low severity.

**Residual gap (low severity, carry-forward from Round 8 New-1):** The sentence at line 495 still does not contain a cross-reference to Sec.~\ref{sec:plugin_taxonomy} where the four tiers are defined. A reader encountering "Tier~1 and Tier~2 components" in Section 3.4 (Structural Faithfulness) without having read Section 3.3 (Plugin Taxonomy) would need to search back. A parenthetical "(see Sec.~\ref{sec:plugin_taxonomy})" costs zero space and zero effort.

**Overall assessment of bridging fix:** The v7.2 bridging is substantially better than v7.1. The v7.1 approach (reordering only, no explicit cross-mapping sentence) has been replaced with an explicit sentence that names tiers in the context of the two-level binary. The upgrade from "partially fixed" to "substantially fixed with minor residual" is warranted.

---

## Carry-Forward Issues from Round 8 (Not New in This Review)

### Carry-1 (Round 8 New-1): Missing cross-reference in Section 3.4 for Tier definitions

**Status: Still present (low severity)**

Line 495 references "Tier~1 and Tier~2 components" and "Tier~3 components" without a cross-reference to Sec.~\ref{sec:plugin_taxonomy} where these tiers are defined. The forward-reference direction is correct (the tiers are defined before they are used), but the backward reference from Section 3.4 (Structural Faithfulness) back to Section 3.3 (Plugin Taxonomy) is absent. This is a readability issue, not a correctness error.

### Carry-2 (Round 8 New-3): Stage-aware paragraph placement

**Status: Still present (low severity)**

The "Stage-aware weights for BoT-SORT" paragraph (lines 393–394) remains placed between "Adapter correctness" and the Plugin Taxonomy subsection heading. The content is correct and the paragraph is well-formed; its placement is slightly disjointed relative to the BoT-SORT per-tracker profile (which appears later in Plugin Taxonomy). This is a presentation issue only.

### Carry-3 (Round 8 Issue 6 residual): Footnote on line 355

**Status: Still present (low severity)**

The footnote at line 355 states that weights collapse to "two configurations: IoU-only and IoU+appearance." This is correct at the per-tracker level but does not acknowledge that BoT-SORT Stage 2 has a distinct per-stage weight vector. The Stage-aware paragraph at lines 393–394 is nearby but the footnote itself is not updated. This is a minor internal tension.

---

## New Issues Identified in v7.2

### New-1: Mode 2 audit log example absent from supplementary

**Severity: Low**

The supplementary Appendix A7 (line 1496) provides a representative full-mode JSONL record for a (track, detection) match (Mode 1 cost decomposition). No Mode 2 example record is included. Given that Mode 2 now has a dedicated sentence in the paper and is claimed as a Tier 1 structural decomposition, the absence of a representative JSONL example for Mode 2 is a minor gap. This is not a correctness issue but would be useful to practitioners who intend to use the framework.

### New-2: Mode 2 description uses "per-dimension" without specifying aggregation for the dominant-component determination

**Severity: Low**

Mode 2 provides "per-dimension cosine-distance decomposition of the appearance cost." The cost decomposition record (line 436) defines the dominant component as `D = argmax_k(w_k * C_k)`. For Mode 2 (within the appearance component), it is not stated how the per-dimension decomposition relates to the dominant-component concept: is there a per-dimension dominant dimension? Is this a sub-decomposition of the appearance cost term only? The description is sufficient for understanding the concept but would benefit from one clarifying phrase, e.g., "producing a per-dimension contribution vector for the appearance cost sub-term."

### New-3: Introduction (line 99) references Tiers 1/2/3 but not the four-tier framework section

**Severity: Low**

Line 99 (Introduction, Key Insight paragraph): "...the explanation is the decision (for Tier~1 and Tier~2 cost components; Tier~3 proxy components use observable approximations)." This sentence preemptively references the tier system before it is formally defined in Section 3.3 (Plugin Taxonomy). No forward reference (e.g., "(Sec.~\ref{sec:plugin_taxonomy})") is provided. A reader encountering this in the introduction will not know the tier system has four levels or what Tier 4 means until they reach Section 3.3. A forward reference would contextualize the preview.

---

## Consistency Check: Table 1 vs. Per-Tracker Bullets vs. Line 495

| Tracker | Table 1 CMC/ECC | Table 1 Obs. Momentum | Per-tracker bullet T3 | Line 495 T3 mention |
|---------|-----------------|----------------------|----------------------|---------------------|
| OC-SORT | -- | checkmark | OCM (T3, proxy) | observation-centric momentum |
| StrongSORT | checkmark | -- | CMC/ECC (T3 proxy) | CMC/ECC |
| BoT-SORT | checkmark | -- | CMC/ECC (T3 proxy) | CMC/ECC |
| Deep OC-SORT | -- | checkmark | OCM (T3, proxy) | observation-centric momentum |

All four Tier 3 components are now internally consistent across Table 1, the per-tracker profile bullets, and the bridging sentence at line 495. The Round 8 New-2 inconsistency (StrongSORT CMC absent from per-tracker bullet) is fully resolved.

---

## Comparison with Previous Rounds

| Dimension | R7 (v7) | R8 (v7.1) | R9 (v7.2) |
|-----------|---------|-----------|-----------|
| IC-2: "Only T1 and T2" false claim | Present | Fixed | Fixed |
| IC-5: "Tier 5/6" terminology | Present | Fixed | Fixed |
| Stage-aware BoT-SORT paragraph | Absent | Present | Present |
| Mode 2 in audit engine | Absent | Absent | **Present** |
| Faithfulness gradient sentence | Absent | Absent | **Present** |
| Mode 5/6 Tier 4 correspondence | Absent | Partial | **Explicit** |
| StrongSORT CMC in per-tracker bullet | Absent | Absent | **Present** |
| Bridging: two levels <-> four tiers | Absent | Partial (reorder only) | **Substantially present** |
| Tier 4 mapped in bridging sentence | Absent | Absent | Still absent (low severity) |
| Cross-reference T3 def -> Sec 3.3 | Absent | Absent | Absent (low severity) |
| Stage-aware paragraph placement | N/A | Low issue | Low issue |

---

## Overall Verdict

**Accept with minor revisions (final polishing only)**

v7.2 resolves all five targeted issues from Round 8, and independently resolves the Round 8 New-2 issue (StrongSORT CMC absent from per-tracker bullets). The paper's plugin taxonomy and explanation hierarchy section is now internally consistent, complete in its mode enumeration, and correctly communicates the faithfulness gradient to a non-XAI-specialist audience.

The remaining issues are all low severity:
- Tier 4 is not mapped into the "two levels of fidelity" bridging sentence (a single clause addition would close this).
- Cross-references for Tier definitions are missing in two places (one in Section 3.4, one in Introduction line 99).
- Mode 2 has no JSONL example in the supplementary.
- Stage-aware paragraph placement is mildly disjointed but content-correct.

None of these residual items rise to the level of required revision before submission. They are polish items that could be addressed in a camera-ready pass. The plugin taxonomy and explanation hierarchy is now at a submission-ready standard for WACV 2027.

The score increase from 6.5 to 8.5 reflects the resolution of five targeted issues including the two that were previously rated as "not fixed" (Mode 2 absence, faithfulness gradient absence) and the upgrade of the bridging fix from partial to substantially complete. The 1.5-point gap from a perfect score is attributable to the remaining Tier 4 bridging gap, the carry-forward cross-reference issues, and the outstanding TBD experimental results that prevent verification of the complete paper's accuracy claims (this is a global paper status issue shared across all reviewer roles, not specific to the plugin hierarchy section).

---

## Actions Required Before Submission (Final Pass)

**Optional polish (no new major revision needed):**

1. Add "Tier~4 (surrogate) falls outside both structural and empirical faithfulness, requiring post-hoc approximation" to the bridging sentence at line 495, to complete the four-tier to two-level mapping.

2. Add "(Sec.~\ref{sec:plugin_taxonomy})" to the Tier reference in line 99 (Introduction) and to line 495 (Structural Faithfulness subsection).

3. Add a Mode 2 JSONL example record to Appendix A7 alongside the existing Mode 1 example.

4. Relocate or forward-reference the "Stage-aware weights for BoT-SORT" paragraph from its current position (between Adapter correctness and Plugin Taxonomy) to the BoT-SORT per-tracker profile bullet or to a dedicated sub-item within the Plugin Taxonomy.

5. Update the footnote at line 355 to acknowledge that the "two configurations" simplification is the per-tracker-level view, and that BoT-SORT has a distinct per-stage weight vector documented in the Stage-aware paragraph.
