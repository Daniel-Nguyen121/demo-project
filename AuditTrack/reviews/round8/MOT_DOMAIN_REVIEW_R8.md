# MOT Domain Review — AuditTrack v7.1
**Reviewer role:** Multi-Object Tracking Domain Specialist
**Document reviewed:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.1.tex` (1531 lines)
**Previous round review:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/reviews/round7/MOT_DOMAIN_REVIEW_R7.md`
**Review date:** 2026-04-25
**Round:** 8
**Previous score:** 7.5 / 10

---

## Overall Score: 8.5 / 10

**Verdict: Minor Revision**

v7.1 addresses the two highest-priority issues from Round 7 (IC-1 Tier claim and FIX-8 exclusion rationale) and partially addresses IC-4 (ByteTrack Stage 2). The category naming inconsistency ([Category naming]) remains unresolved in the paper body and is the primary open issue blocking a higher score. Several secondary issues from Round 7 also remain (motion_surprise vs. motion_ambiguity, CMC Stage 2 footnote, priority ordering divergence), but the paper is now closer to publication-ready than in v7.

---

## Issue-by-Issue Verdict

---

### [IC-1] Tier 1/2/3 False Claim — FIXED

**R7 issue:** Section 3.3 incorrectly stated "All seven validated trackers use only Tier 1 and Tier 2 components — structural faithfulness is preserved across the full tracker set." This directly contradicted the per-tracker tier assignments which correctly assigned CMC (BoT-SORT) and observation-centric momentum (Deep OC-SORT) to Tier 3 (proxy).

**v7.1 text (line 412):**
> "All seven validated trackers require only Tiers~1, 2, and~3; Tier~4 (surrogate) is not required for any currently validated SORT-family tracker."

**Assessment: FIXED.**

The corrected text accurately distinguishes the three tiers in use from the surrogate tier that is not required. The per-tracker summaries (lines 413–418) now align with the overarching claim:

- SORT, OC-SORT, ByteTrack: IoU (T1); ByteTrack adds Stage-2 IoU (T2).
- DeepSORT, StrongSORT: IoU + appearance (T1); cascade matching (T2).
- BoT-SORT: IoU + appearance (T1); Stage-2 IoU (T2); CMC/ECC (T3 proxy).
- Deep OC-SORT: IoU + appearance (T1); observation-centric momentum (T3 proxy).

The Structural Faithfulness section (line 488) also correctly scopes the structural guarantee: "Structural faithfulness applies to Tier~1 and Tier~2 components... Tier~3 components... use proxy attribution, which carries an approximation; these are flagged with a `proxy: true` field in the audit log."

This is a complete and technically accurate fix.

---

### [FIX-8] Tracker Exclusion Rationale — FIXED

**R7 issue:** FairMOT and Hybrid-SORT were excluded from the validated set without explanation, despite FairMOT being one of the most-cited trackers in the covered era and Hybrid-SORT being cited in Section 2.1 of the paper itself.

**v7.1 text (lines 421–422):**
> "**Tracker exclusion rationale.** FairMOT~\cite{zhang2021fairmot} and similar joint detection-ReID approaches are excluded because their detection and appearance costs are jointly optimized and cannot be separably decomposed into a linear cost matrix. Hybrid-SORT~\cite{yang2024hybridsort} is excluded from the validated set (though cited in related work) because its adaptive weighting module prevents deterministic cost attribution; adapting it is future work."

**Assessment: FIXED.**

Both exclusions are now stated and justified with technically accurate rationales:

- FairMOT: The joint optimization argument is correct. FairMOT's anchor-free detection backbone fuses the ReID embedding head, so the association cost is not decomposable into independent IoU and appearance terms in the SORT-family sense. The rationale is architecturally sound.
- Hybrid-SORT: The adaptive weighting module argument is correct. Hybrid-SORT's weak-cue matching module dynamically adjusts per-cue weights based on scene state; this prevents the deterministic weight assignment required for the audit layer's capability-aware weighting (Eq. 2). Classifying it as future work is appropriate.

C-BIoU was also flagged in R7 as an omission worth noting. It is not mentioned in v7.1. Given that C-BIoU is a purely IoU-variant tracker and less prominent than FairMOT or Hybrid-SORT, its omission from the exclusion rationale is acceptable for a WACV paper under page pressure. The two most-cited omissions are now covered.

---

### [IC-4] ByteTrack Stage 2 Characterization — PARTIALLY FIXED

**R7 issue:** The paper implied a cost-function contrast between ByteTrack Stage 1 (richer cost) and Stage 2 (IoU-only), when in fact ByteTrack uses IoU-only cost in **both** stages. The diagnostic distinction is in the detection confidence pool and track state pool, not in the cost function.

**v7.1 text (lines 832–833), Block 7, Stage-aware analysis:**
> "For ByteTrack (IoU-only throughout both stages), the stage distinction reflects detection confidence routing: Stage~1 matches active tracks against high-confidence detections ($\tau_{\text{high}}$), while Stage~2 matches remaining tracks against low-confidence detections. For BoT-SORT, Stage~2 additionally restricts to IoU-only matching (appearance is not applied to low-confidence detections)."

**Assessment: PARTIALLY FIXED.**

The key diagnostic phrase "IoU-only throughout both stages" has been added for ByteTrack, and the explanation correctly identifies the distinction as detection confidence routing rather than cost function complexity. This directly addresses the R7 recommendation. The contrast with BoT-SORT (where Stage 2 genuinely introduces a cost function restriction to IoU-only) is also now explicit and correct.

**Remaining gap — misleading framing persists elsewhere in the paper:**

1. **Lines 438 and 446 (Audit Engine section):** The general description "per-stage cost breakdown produces separate explanations per stage, documenting how entities that failed to match in Stage~1 are re-examined **under different cost configurations** in Stage~2" still implies ByteTrack Stage 2 has a different cost configuration, which is not true for ByteTrack. The phrase "different cost configurations" accurately describes BoT-SORT but is misleading when applied to ByteTrack.

2. **Plugin tier profile (line 414):** "ByteTrack adds Stage-2 IoU (T2)" correctly lists Stage-2 IoU as T2, consistent with the IoU-only framing, but does not explicitly state that Stage-1 and Stage-2 share the same cost function. A reader may still infer a functional distinction.

3. **Table caption for tab:stage_analysis (line 839):** "Stage-2 isolation reveals how second-pass association handles **residual failures**" — this framing is acceptable but does not reinforce the IoU-invariance point.

**The fix at lines 832–833 is accurate and should satisfy most WACV reviewers.** The residual ambiguity in lines 438 and 446 is secondary but should be addressed to fully close the issue. The primary characterization is now correct.

---

### [Category naming] Failure Category Name Inconsistency — NOT FIXED

**R7 issue:** Four failure category names are used inconsistently between the paper's Section 3.4, Table 2 column headers, and the canonical FAILURE_TAXONOMY_JUSTIFICATION.md document:

| Paper Section 3.4 name | Justification doc canonical name |
|------------------------|----------------------------------|
| `appearance_ambiguity` | `appearance_confusion` (IS-1) |
| `occlusion` | `occlusion_idsw` (IS-2) |
| `motion_surprise` | `motion_ambiguity` (IS-4) |
| `confidence_drop` | `low_confidence_suppression` (TL-4) |

**v7.1 text — no change detected.**

The failure attribution categories in Section 3.4 (lines 454–460) still read:
- `appearance_ambiguity` (not `appearance_confusion`)
- `occlusion` (not `occlusion_idsw`)
- `motion_surprise` (not `motion_ambiguity`)
- `confidence_drop` (not `low_confidence_suppression`)

Table 2 (tab:failure_profiles) column headers (lines 554–568) use the same paper-internal names, consistent with Section 3.4 but diverging from the justification document.

The priority ordering (line 459) — "detection\_miss $>$ occlusion $>$ motion\_surprise $>$ appearance\_ambiguity $>$ threshold\_mismatch $>$ confidence\_drop" — is also unchanged and does not match the justification document's ordering.

**Assessment: NOT FIXED.**

This is the primary remaining gap in the paper's internal consistency. From a WACV reviewer's perspective, naming inconsistency between a paper and a cited justification document is a technical presentation error that signals incomplete revision. For the paper itself (independent of the external justification document), the naming is internally consistent within the paper — Section 3.4, Table 2, and Figure 2 captions all use the same four names. The problem becomes visible only when comparing across the paper and the taxonomy justification file.

**Impact assessment:** If FAILURE_TAXONOMY_JUSTIFICATION.md is not a submitted supplementary file but rather an internal working document, the naming discrepancy may not be directly visible to external reviewers. However, the inconsistency within the paper is real:
- `occlusion` is an ambiguous shorthand (occlusion of what? with respect to what?) where `occlusion_idsw` is precise.
- `confidence_drop` does not convey the suppression mechanism as clearly as `low_confidence_suppression`.
- `motion_surprise` vs. `motion_ambiguity` represents a conceptual distinction that remains unresolved (see below).

**This issue must be fixed before submission.**

---

## Additional Issues Carried from R7 (not in the primary checklist)

### [Residual] `motion_surprise` vs. `motion_ambiguity` Conceptual Ambiguity — NOT FIXED

The R7 review flagged that `motion_surprise` (Kalman innovation norm > 3x innovation covariance, a filter-surprise test) and `motion_ambiguity` (IS-4, IoU margin < 0.05, a cost-discrimination test) are two genuinely different failure modes. The paper still uses `motion_surprise` with the Kalman innovation definition, while the justification document uses `motion_ambiguity` with an IoU margin definition.

The v7.1 paper has not resolved whether these are one category or two. The definition in line 455 — "Kalman filter innovation norm $>$ 3$\times$ innovation covariance" — is still dimensionally imprecise (innovation is a vector, covariance is a matrix; the correct formulation is the Mahalanobis distance).

**Status: NOT FIXED.** This is a medium-priority issue that should be corrected, but it is not a blocker if the reviewer reading the paper does not specialize in Kalman filtering.

### [Residual] CMC Applied to BoT-SORT Stage 2 Bounding Boxes — NOT EXPLICITLY NOTED

The R7 review recommended a footnote clarifying that CMC in BoT-SORT is applied as a preprocessing step to all track bounding boxes before stage assignment, so Stage 2 IoU in BoT-SORT is computed on CMC-corrected boxes (not raw boxes). This clarification is not present in v7.1.

**Status: NOT FIXED.** Low priority for WACV; a footnote addition would close it.

### [Residual] Priority Ordering Divergence from Justification Doc — NOT FIXED

Section 3.4's priority ordering places `motion_surprise` above `appearance_ambiguity`. The justification document places `occlusion_idsw` before `appearance_confusion` before `motion_ambiguity`. These orderings are not equivalent and the paper-internal ordering is less well-justified from a causal primacy perspective.

**Status: NOT FIXED.** Low priority if category naming is unified (the ordering would need to be re-evaluated anyway after renaming).

---

## Assessment of What Was Changed vs. Not Changed in v7.1

Based on the v7.1 header comment (lines 5–7):
> "v7.1 -- Critical IC fixes from Round 7 review: fixed Tier/Mode numbering, ByteTrack stage characterization, faithfulness qualifier, ABC interface, ablation baseline description."

The changelog confirms that the Tier/Mode numbering fix (IC-1) and ByteTrack stage characterization (IC-4) were addressed. The changelog does not mention category naming, which is consistent with it remaining unfixed.

The exclusion rationale (FIX-8) is present in the paper body (lines 421–422) and does not appear in the v7.1 changelog, suggesting it may have been added in an earlier sub-revision or was present in v7 in a different form. Based on the R7 review text, it was absent from v7, so it was added in v7.1 regardless of whether it appears in the changelog.

---

## Remaining Issues Summary

| Priority | Issue | Status | Action Required |
|----------|-------|--------|-----------------|
| CRITICAL | Category naming (4 names inconsistent with taxonomy doc and imprecise) | NOT FIXED | Unify to canonical names: `appearance_confusion`, `occlusion_idsw`, `motion_ambiguity` (or resolve vs. `motion_surprise`), `low_confidence_suppression` |
| MEDIUM | ByteTrack Stage 2 residual ambiguity in lines 438/446 ("different cost configurations") | PARTIALLY FIXED | Add qualifier: "different cost configurations (for BoT-SORT) or detection confidence stratification (for ByteTrack)" |
| MEDIUM | `motion_surprise` Mahalanobis formulation dimensionally imprecise | NOT FIXED | Replace "innovation norm > 3x innovation covariance" with Mahalanobis distance definition |
| LOW | CMC applied to BoT-SORT Stage 2 bboxes before IoU computation | NOT FIXED | Add footnote in stage-aware section |
| LOW | Priority ordering in Section 3.4 diverges from justification doc | NOT FIXED | Align after category naming unification |

---

## Positive Observations

The following aspects of v7.1 are well-executed and require no changes:

1. **Structural faithfulness scoping (lines 482–488):** The two-level fidelity distinction (structural faithfulness for T1/T2, empirical faithfulness for T3 and failure attribution) is clear, technically precise, and new to v7.1. This is a genuine improvement over v7.

2. **Exclusion rationale (lines 421–422):** The FairMOT and Hybrid-SORT justifications are technically accurate and appropriately brief.

3. **Stage-aware analysis for ByteTrack (line 833):** "IoU-only throughout both stages" is the correct characterization, and the contrast with BoT-SORT is informative.

4. **Tier claim correction (line 412):** The corrected "Tier 1, 2, and 3 only; no Tier 4" formulation is precise and consistent with the per-tracker breakdowns.

5. **Capability-aware weighting note (lines 354–357):** The footnote distinguishing audit decomposition weights from the tracker's internal association weights is technically sound and addresses a potential reviewer confusion about weight semantics.

---

## Conclusion

v7.1 successfully resolves two of the four primary issues from Round 7 (IC-1 and FIX-8) and partially resolves the third (IC-4). The fourth issue — category naming inconsistency — is the remaining blocker. Resolving it requires approximately 10 text replacements across Section 3.4, Table 2 headers, Table S5, Figure 2 captions, and the priority ordering sentence. No new experiments or structural changes are required.

The paper is now substantially closer to WACV submission quality. With the category naming fix and the minor ByteTrack phrasing correction in lines 438/446, the paper will be technically consistent and accurate throughout.

**Score: 8.5 / 10**

**Verdict: Minor Revision**

Required before resubmission:
1. Unify failure category names to canonical set (critical).
2. Qualify "different cost configurations" in lines 438/446 to not mislead on ByteTrack (medium).
3. Correct Mahalanobis formulation for `motion_surprise`/`motion_ambiguity` (medium).

Optional but recommended:
4. Add CMC Stage 2 footnote for BoT-SORT.
5. Align priority ordering with justification document after (1) is complete.

---

*Review authored by: MOT Domain Reviewer (AuditTrack R8)*
*Date: 2026-04-25*
*Previous score: 7.5/10 → Current score: 8.5/10*
