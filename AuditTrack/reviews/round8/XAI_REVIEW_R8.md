# XAI Specialist Review — AuditTrack v7.1
**Review type:** XAI Quality and Claims Review (Round 8 — Follow-up to Round 7)
**Reviewer role:** XAI Specialist
**Paper:** AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking (WACV 2027 target)
**Version reviewed:** v7.1 (AUDITTRACK_FULL_LATEX_v7.1.tex, 1531 lines)
**Previous version:** v7 — Score 5.5/10, Major revision
**Review date:** 2026-04-25

---

## Overall Score: 6.5 / 10

**Overall verdict: Minor revision required**

v7.1 addresses several of the Round 7 critical issues substantively. The most important fix — resolving the "Tier 5 and Tier 6" mode/tier terminology confusion — is cleanly done, and the permutation baseline for the ablation faithfulness evaluation has been added. The qualifier for "IS the decision" has been moved into the main text of Section 3.4, which is a real improvement in prominence. However, two significant problems remain: (1) a new internal contradiction was introduced in v7.1 by an inconsistent Tier 3 assignment for OC-SORT between the plugin tier profile bullet (line 414, Tier 1 only) and the structural faithfulness paragraph (line 488, Tier 3); and (2) Mode 2 (Feature Contribution) is still entirely absent from the main body, despite applying to 4 of 7 trackers. The "IS the decision" qualifier, while now in the main text, remains technically imprecise in ways that could invite reviewer challenge. These are fixable issues that do not require structural revision of the paper, but they must be resolved before submission.

---

## Per-Issue Verdicts — Round 7 Issues

---

### Issue 1 — [IC-3] Faithfulness claim contradiction: Section 3.3 claimed full structural faithfulness while Tier 3 proxy components exist for BoT-SORT and Deep OC-SORT

**Verdict: PARTIALLY FIXED — the old "all seven maintain structural faithfulness" line is gone, but a new inconsistency was introduced**

The original v7 problem was that line 406 claimed "all seven validated trackers use only Tier 1 and Tier 2 components" while the tier profiles explicitly listed Tier 3 entries for BoT-SORT and Deep OC-SORT.

In v7.1, the three-way faithfulness hierarchy is now articulated correctly in Section 3.4 (lines 482–488):

> "Structural faithfulness applies to Tier 1 and Tier 2 components... Tier 3 components (CMC/ECC for BoT-SORT and StrongSORT; observation-centric momentum for OC-SORT and Deep OC-SORT) use proxy attribution, which carries an approximation..."

The old contradictory sweeping claim ("structural faithfulness is preserved across the full tracker set") has been removed. This is a genuine fix.

However, a **new internal contradiction** was introduced. The plugin tier profile bullet at line 414 states:

> "SORT, OC-SORT, ByteTrack: IoU (T1); ByteTrack adds Stage-2 IoU (T2)."

This assigns OC-SORT to Tier 1 only, with no Tier 3 component. But line 488 lists "observation-centric momentum for OC-SORT and Deep OC-SORT" as Tier 3. The two statements are directly contradictory. Either OC-SORT has a Tier 3 proxy component (as stated in Sec. 3.4) or it does not (as stated in the tier profile bullet). The correct answer based on architecture is that OC-SORT uses observation-centric momentum (OCM) that transforms bounding box inputs to the cost matrix — this is a Tier 3 proxy, not captured in the Tier 1 bullet. The tier profile for OC-SORT needs to be amended to read "IoU (T1); observation-centric momentum (T3 proxy)" to match the Sec. 3.4 statement.

Additionally, the StrongSORT tier profile bullet (line 415) lists only "IoU + appearance (T1); cascade matching (T2)" — but line 488 also assigns CMC/ECC to StrongSORT as a Tier 3 component. This is a second new inconsistency of the same type: the per-tracker profile bullet omits StrongSORT's Tier 3 entry.

In summary: the old contradiction (false claim of full structural faithfulness) is fixed, but the fix introduced two new tracker/tier mismatches in the process. The inconsistency is now the reverse of what it was in v7: the per-tracker bullets understate the proxy components, while the faithfulness section correctly acknowledges them.

---

### Issue 2 — [IC-2] "Tier 5 and Tier 6 modes" — text now correctly says "Modes 5 and 6"

**Verdict: FIXED**

In v7, line 413 read "Tier~5 and Tier~6 modes are reserved for future non-SORT trackers," confusing tier numbers with mode numbers. In v7.1, the text at lines 419 and 436 now reads:

- Line 419: "Modes~5 and~6 are reserved for future non-SORT trackers with partially or fully learned cost functions."
- Line 436: "Modes~5--6 for non-SORT trackers are reserved for future work."

This is a clean fix. The four-tier framework (Tiers 1–4) and six-mode hierarchy (Modes 1–6) are now terminologically consistent. No more tier/mode number conflation in the main text.

---

### Issue 3 — [FIX-6] "IS the decision" overclaim — qualifier added explaining audit weights differ from tracker internal weights

**Verdict: PARTIALLY FIXED — qualifier promoted to main text, but still technically imprecise**

In v7, the only qualification for the "IS the decision" claim was buried in a footnote at line 354. The core assertion "the explanation IS the decision" appeared five times in the main text with no qualification near any of the five occurrences.

In v7.1, Section 3.4 now includes a substantive qualifier immediately after the "IS the decision" assertion (lines 473–475):

> "Therefore, the explanation IS the decision. Precisely: the cost decomposition reads the actual costs computed by the tracker---the explanation is the tracker's computation, not AuditTrack's analytical reweighting. The base weights $w_k$ in Eq. (2) define an audit-layer analysis lens; they are not the tracker's own optimization weights (which vary internally per implementation and are not exposed by the SORT-family API)."

This is a meaningful improvement. The qualifier is now in the main text of the faithfulness section and is more prominent than a footnote. The footnote at line 355 also remains, providing additional context.

However, the qualifier remains technically imprecise in one way that will invite challenge. The text says the base weights "are not the tracker's own optimization weights" — but the more fundamental issue, raised in Round 7, is that the "dominant component" label produced by AuditTrack could differ from the "dominant factor in the tracker's actual decision" for trackers with strong weighting asymmetries (e.g., DeepSORT with λ ≈ 0). The current text says the explanation "reflects the per-component cost magnitudes, not the tracker's own weighting decision" (from the footnote), which is correct. But the main text qualifier does not explicitly state the consequence: for DeepSORT, AuditTrack might identify IoU as dominant (under its 0.588 audit weight) while the tracker's own λ ≈ 0 means appearance drove the decision with near-exclusive weight.

The qualifier needs one additional sentence: "As a consequence, for trackers with strong internal weighting asymmetries (e.g., DeepSORT where $\lambda \approx 0$ places near-full weight on appearance internally), the dominant component identified by AuditTrack may differ from the component that dominated the tracker's own decision process." Without this sentence, the qualifier says the weights differ but does not tell the reader what that means for interpretation.

The claim appears unqualified in two other locations that were not updated:
- Line 99 (Introduction, Key Insight): "the explanation is the decision: reading the actual cost components provides structurally faithful explanations"
- Line 122 (Contributions item 2): "The explanation IS the decision"

These should carry a brief parenthetical qualifier referring to the Section 3.4 discussion, or a footnote equivalent to the one at line 355.

---

### Issue 4 — [FIX-7] Ablation permutation baseline — description added for IoU-only trackers

**Verdict: FIXED**

In v7, no permutation baseline was described, and the degenerate behavior for single-component trackers was not acknowledged. In v7.1, line 634 now reads:

> "For trackers with a single cost component (SORT, ByteTrack, OC-SORT), ablation trivially yields AR = 1.0 as a mathematical identity; we report this alongside a permutation baseline (ablate a randomly chosen component rather than the claimed dominant component) to confirm that dominance identification adds information beyond the trivial single-component case."

This addresses both sub-issues: (a) single-component degenerate cases are explicitly flagged and their AR = 1.0 is correctly characterized as a mathematical identity rather than evidence of faithfulness; (b) a permutation baseline is described, confirming that dominance identification must add information beyond the trivial case. The fix is clean and correctly positioned.

One note: the permutation baseline description says "randomly chosen component rather than the claimed dominant component." For single-component trackers (SORT, ByteTrack, OC-SORT), there is only one component, so there is no "randomly chosen non-dominant component" to compare against. The sentence should clarify that the permutation baseline applies to multi-component trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT) where dominance identification is non-trivial. As written, the permutation baseline rationale is slightly ambiguous for the single-component case it is intended to accompany. This is a minor textual clarification, not a conceptual error.

---

### Issue 5 — [Mode 2] Feature contribution mode — Mode 2 mentioned in explanation hierarchy paragraph

**Verdict: NOT FIXED**

The explanation hierarchy paragraph in the Audit Engine section (lines 433–436) lists:

- Mode 1 (direct cost decomposition)
- Mode 3 (stage-aware decomposition)
- Mode 4 (plugin attribution)
- Modes 5–6 (future work)

Mode 2 (Feature Contribution — algebraic cosine-distance decomposition for ReID feature attribution, applying to DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT) is entirely absent from the main text. This was identified as a gap in Round 7 and has not been addressed. Mode 2 is not listed in the tier profiles, not mentioned in the audit engine description, and not discussed anywhere in the framework section.

This omission remains significant. Mode 2 is defined in the EXPLANATION_HIERARCHY.md spec as applying to 4 of 7 validated trackers — the majority of appearance-capable trackers. It provides per-dimension ReID feature attribution beyond the aggregate cosine distance, which is a genuine additional explanatory capability. Its absence from the main text means a reader cannot determine from the paper alone what explanation capability exists for per-dimension feature attribution in DeepSORT or StrongSORT.

The minimum fix is one sentence in the Audit Engine section: "Mode 2 (feature contribution) is active for trackers with ReID appearance features (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), providing per-dimension cosine-distance decomposition of the appearance cost." This is a factual description of existing capability and should not require new implementation.

---

### Issue 6 — [Tier 3 boundary] Boundary between Tier 1/2 (structurally faithful) and Tier 3 (proxy, approximate) clearly communicated

**Verdict: PARTIALLY FIXED — boundary is clearer in Section 3.4 but the per-tracker profiles are inconsistent with it**

As assessed under Issue 1 above, the three-level faithfulness hierarchy is now explicitly stated in Section 3.4 (lines 482–488), which is a real improvement over v7. The text now correctly distinguishes:

1. Structural faithfulness: cost component values are read directly (Tier 1 and Tier 2 components)
2. Proxy attribution: plugin effects are estimated from I/O (Tier 3 components)
3. Empirical faithfulness: failure attribution validated via AUROC (taxonomy layer)

This three-level structure is a genuine conceptual clarification. The text also correctly notes that Tier 3 components are flagged with `proxy: true` in the audit log, which is an important practical affordance.

However, the Tier 3 boundary remains inconsistently communicated because the per-tracker plugin profiles (lines 413–418) now conflict with the Section 3.4 text (line 488), as detailed in Issue 1. The profiles omit Tier 3 entries for OC-SORT and StrongSORT that appear in the faithfulness section. A reader comparing the two locations will find contradictory information about which trackers have Tier 3 components.

The fix is a direct amendment of the plugin tier profile bullets: OC-SORT should include "(T3 proxy)" for its observation-centric momentum, and StrongSORT should include "(T3 proxy)" for its CMC/ECC, to match the statement in Section 3.4.

---

## New Issues Found (v7.1 Specific)

---

### New Issue A — Internal inconsistency: OC-SORT and StrongSORT Tier 3 assignments

**Severity: Major (consistency)**

This is the central new issue introduced by v7.1. It has been fully analyzed under Issues 1 and 6 above.

**Summary:** Line 488 (Sec. 3.4) correctly assigns Tier 3 proxy status to "observation-centric momentum for OC-SORT and Deep OC-SORT" and "CMC/ECC for BoT-SORT and StrongSORT." However, the per-tracker plugin tier profiles (lines 413–418) do not reflect these assignments for OC-SORT and StrongSORT:

- OC-SORT bullet (line 414): "IoU (T1)" — missing T3 for observation-centric momentum
- StrongSORT bullet (line 415): "IoU + appearance (T1); cascade matching (T2)" — missing T3 for CMC/ECC

Only BoT-SORT and Deep OC-SORT correctly list their Tier 3 entries in the profile bullets. OC-SORT and StrongSORT are contradicted by the Sec. 3.4 statement. Any careful reviewer comparing the two sections will flag this immediately.

**Required fix:** Update the tier profile bullets:
- OC-SORT: "IoU (T1); observation-centric momentum (T3 proxy)"
- StrongSORT: "IoU + appearance (T1); cascade matching (T2); CMC/ECC (T3 proxy)"

---

### New Issue B — Permutation baseline scope ambiguity for single-component trackers

**Severity: Minor (clarification)**

Described under Issue 4 above. The permutation baseline sentence (line 634) is grammatically attached to the single-component tracker case, but the permutation baseline can only meaningfully apply to multi-component trackers. The sentence structure implies the permutation baseline will be reported "alongside" the trivial AR = 1.0 for single-component trackers, which is logically incoherent (there is no non-dominant component to ablate when only one component exists). The text should clarify that the permutation baseline applies to multi-component trackers separately.

---

### New Issue C — "The explanation IS the decision" remains unqualified in Introduction and Contributions

**Severity: Moderate**

Described under Issue 3 above. The qualifier added in Section 3.4 is a genuine improvement but the phrase still appears without qualification at line 99 (Introduction, Key Insight) and line 122 (Contributions item 2). These are the first places a reviewer encounters the claim, before they reach the Section 3.4 qualification. The Introduction should reference the Section 3.4 qualification with at least a parenthetical "(see Sec. 3.4 for the precise scope of this claim)" or by integrating the key qualifier directly.

---

### New Issue D — Qualifier for "IS the decision" does not state the consequential implication for DeepSORT

**Severity: Moderate**

Described under Issue 3 above. The Section 3.4 qualifier correctly states that audit weights may differ from tracker internal weights, but does not explain what this means for interpretation. For DeepSORT, this means the dominant component identified by AuditTrack (likely appearance, at audit weight 0.412, or potentially IoU at 0.588 depending on cost magnitudes) could differ from the component that dominated the tracker's actual decision (appearance, since λ ≈ 0 gives near-full weight to appearance internally). The qualifier needs one sentence making this consequence concrete and tracker-specific.

---

## Assessment of v7.1 Fix Consistency

The v7.1 revision successfully fixed the mode/tier numbering confusion and added the permutation baseline — these are clean, unambiguous fixes. The "IS the decision" qualifier was promoted to the main text, which improves its prominence. However, in attempting to resolve the Tier 3 boundary contradiction from Round 7, the authors introduced new inconsistencies: the per-tracker plugin tier profiles now disagree with the faithfulness section on which trackers have Tier 3 components. This is the primary quality control gap in v7.1 — the fix was applied in Section 3.4 but the corresponding updates were not propagated back to the plugin tier profiles in Section 3.3.

---

## Summary Assessment

| Issue | Source | Verdict | Severity |
|---|---|---|---|
| IC-3: Faithfulness / Tier 3 contradiction | Round 7 | Partially fixed (new inconsistency introduced) | Moderate |
| IC-2: "Tier 5 and 6" → "Modes 5 and 6" | Round 7 | Fixed | — |
| FIX-6: "IS the decision" qualifier prominence | Round 7 | Partially fixed (in Sec. 3.4; not in Intro/Contributions; consequence unstated) | Moderate |
| FIX-7: Ablation permutation baseline | Round 7 | Fixed (with minor scope ambiguity) | — |
| Mode 2: Feature contribution in hierarchy | Round 7 | Not fixed | Moderate |
| Tier 3 boundary communication | Round 7 | Partially fixed (Sec. 3.4 clear; profile bullets contradictory) | Moderate |
| New A: OC-SORT and StrongSORT Tier 3 mismatch | v7.1 new | Not fixed (introduced by v7.1) | Major |
| New B: Permutation baseline scope ambiguity | v7.1 new | Minor clarification needed | Minor |
| New C: "IS the decision" unqualified in Intro/Contributions | v7.1 new | Not fixed | Moderate |
| New D: Qualifier lacks consequential implication for DeepSORT | v7.1 new | Not fixed | Moderate |

**Score: 6.5 / 10**

The v7.1 revision shows real progress on the round 7 issues: two issues are cleanly fixed (mode/tier numbering; permutation baseline) and two others are partially addressed (faithfulness qualifier; Tier 3 boundary). The remaining issues are all fixable in a targeted revision without restructuring the paper. The highest priority fix is the OC-SORT and StrongSORT Tier 3 mismatch (New Issue A), which is a direct internal contradiction that any careful reviewer will catch. Second priority is adding Mode 2 to the explanation hierarchy, which is a factual omission affecting 4 of 7 trackers. Third priority is strengthening the "IS the decision" qualification in the Introduction and Contributions sections and adding the consequential implication for DeepSORT.

**Verdict: Minor revision required.**

The paper is not ready for submission in the current state due to the OC-SORT/StrongSORT Tier 3 contradiction, the Mode 2 omission, and the incomplete "IS the decision" qualification in the Introduction. However, all remaining issues are localized edits that do not require reconceptualizing the contribution. With a focused revision addressing the five items above (New A, New C, New D, Issue 5, and Issue 3 conclusion), the paper could plausibly reach 7.5/10 XAI quality and be submission-ready.
