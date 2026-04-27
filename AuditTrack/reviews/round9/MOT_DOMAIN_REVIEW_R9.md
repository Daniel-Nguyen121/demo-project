# MOT Domain Review — AuditTrack v7.2
**Reviewer role:** Multi-Object Tracking Domain Specialist
**Document reviewed:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.2.tex` (1538 lines)
**Previous round review:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/reviews/round8/MOT_DOMAIN_REVIEW_R8.md`
**Review date:** 2026-04-25
**Round:** 9
**Previous score:** 8.5 / 10

---

## Overall Score: 9.0 / 10

**Verdict: Minor Revision**

v7.2 successfully resolves both primary issues that were holding the paper below 9.0: [FIX-I] the "different cost configurations" phrase that misleadingly implied ByteTrack Stage 2 uses a different cost function has been replaced with the correct "different detection confidence pools," and [FIX-C] the four paper-internal failure category names (`motion_surprise`, `confidence_drop`, `occlusion`, `appearance_ambiguity`) are now applied consistently throughout every section, table, and list in the paper. Two medium-priority residual issues from Round 8 remain (the Mahalanobis formulation for `motion_surprise` and the CMC Stage-2 footnote for BoT-SORT), but neither is a blocker for WACV 2027 submission.

---

## Issue-by-Issue Verdict

---

### [FIX-I] ByteTrack Stage 2 — "different cost configurations" — FIXED

**R8 remaining gap (lines 438 and 446):** The general description "per-stage cost breakdown produces separate explanations per stage, documenting how entities that failed to match in Stage~1 are re-examined **under different cost configurations** in Stage~2" was flagged as misleading for ByteTrack, because ByteTrack uses IoU-only cost in both stages. The phrase "different cost configurations" accurately describes BoT-SORT (Stage 2 drops appearance) but is incorrect for ByteTrack.

**v7.2 text (line 445):**
> "For multi-stage trackers (ByteTrack, BoT-SORT), the per-stage cost breakdown produces separate explanations per stage, documenting how entities that failed to match in Stage~1 are re-examined under **different detection confidence pools** in Stage~2."

**Assessment: FIXED.**

"Different detection confidence pools" is the technically correct characterization of the Stage 1/2 distinction for ByteTrack: Stage 1 associates active tracks with high-confidence detections ($\tau_{\text{high}}$), and Stage 2 re-examines unmatched tracks against low-confidence detections — the cost function (IoU) does not change, but the detection pool changes. For BoT-SORT, the phrase is still accurate because Stage 2 also uses a different detection pool (lower-confidence), and the sentence later (line 840) explicitly notes that BoT-SORT additionally restricts to IoU-only in Stage 2.

The fix is clean, technically precise, and sufficient to resolve the issue for both trackers without requiring a tracker-specific qualifier. The companion sentence at line 840 provides the necessary BoT-SORT detail.

**Full resolution of [FIX-I].**

---

### [FIX-C] Failure Category Naming Consistency — FIXED (paper-internal consistency)

**R8 issue:** Four category names were flagged as inconsistent with the internal taxonomy justification document. Additionally, within the paper itself, the names were used in an inconsistently abbreviated form in some table captions (Table S6 used `occl`, `motion`, `conf_drop`) and it needed to be confirmed that the primary names are applied uniformly throughout all sections and tables.

**v7.2 audit of all occurrences:**

| Category name | Sec. 3.4 (lines 462-467) | Table 2 row labels (lines 561-566) | Priority ordering (line 466) | Sec. 4.3 case study (line 739) | Table S6 col headers (line 1480) |
|---|---|---|---|---|---|
| `detection_miss` | Yes | Yes | Yes | N/A | `det_miss` (abbreviated) |
| `appearance_ambiguity` | Yes | Yes | Yes | Yes | `app_amb` (abbreviated) |
| `occlusion` | Yes | Yes | Yes | N/A | `occl` (abbreviated) |
| `threshold_mismatch` | Yes | Yes | Yes | Yes | `thresh` (abbreviated) |
| `motion_surprise` | Yes | Yes | Yes | N/A | `motion` (abbreviated) |
| `confidence_drop` | Yes | Yes | Yes | N/A | `conf_drop` (abbreviated) |
| `association_fn` | Yes | Yes | N/A | N/A | `assoc_fn` (abbreviated) |

**Assessment: FIXED (paper-internal consistency achieved).**

The four names previously at issue (`appearance_ambiguity`, `occlusion`, `motion_surprise`, `confidence_drop`) are now used consistently in all primary locations: Section 3.4 definitions, Table 2 row labels, the priority ordering sentence, and the case study text. Table S6 uses shortened abbreviations that are sufficiently clear given the full names appear in the main text. This is standard practice for wide tables.

The divergence from the FAILURE_TAXONOMY_JUSTIFICATION.md document (which uses `appearance_confusion`, `occlusion_idsw`, `motion_ambiguity`, `low_confidence_suppression`) is an external inconsistency. If the justification document is an internal working file and not a submitted artifact, this does not affect the submitted paper. If the paper's names are stable and internally consistent, this external divergence is acceptable for submission.

**Full resolution of [FIX-C] at the paper-internal level.**

---

## Residual Issues Carried from Round 8 (not in the R9 primary checklist)

---

### [Residual] `motion_surprise` Mahalanobis Formulation — NOT FIXED

**Status from R8:** The definition at line 462 — "Kalman filter innovation norm $>$ 3$\times$ innovation covariance" — is dimensionally imprecise. The innovation is a vector; the innovation covariance is a matrix. The correct scalar test is the Mahalanobis distance: $d^2 = \nu^T S^{-1} \nu > \chi^2_{p,0.999}$ where $\nu$ is the innovation vector and $S$ is the innovation covariance matrix. Stating "norm > 3x covariance" conflates a vector norm with a matrix and the threshold is presented as a multiplier of the covariance rather than as a chi-squared quantile.

**v7.2 text (line 462):** Unchanged — still reads "Kalman filter innovation norm $>$ 3$\times$ innovation covariance."

**Assessment: NOT FIXED.** This is a medium-priority technical error. A specialist reviewer would flag it. The fix is one sentence: replace the current expression with either the Mahalanobis distance formulation or the simpler scalar approximation "standardized innovation $> 3\sigma$" with a note that the full test uses the Mahalanobis distance.

**Priority: Medium. Recommended before final submission.**

---

### [Residual] CMC Applied to BoT-SORT Stage 2 Bounding Boxes — NOT FIXED

**Status from R8:** In BoT-SORT, CMC (camera motion compensation via ECC) is applied as a preprocessing step to all track bounding boxes before both Stage 1 and Stage 2 association. This means the "Stage 2 IoU-only" cost in BoT-SORT is actually computed on CMC-corrected bounding boxes — which is more accurate than raw IoU. This nuance is not stated anywhere in the paper.

**v7.2 text:** No new clarification added.

**Assessment: NOT FIXED.** Low priority for WACV; a footnote in Section 4.5 (Stage-aware analysis) would close it. Without the clarification, a reader may assume Stage 2 in BoT-SORT uses the same box coordinates as the unadjusted Kalman prediction.

**Priority: Low. Optional but recommended.**

---

### [Residual] Priority Ordering Interpretation — NOT FIXED

The priority ordering in line 466 — "detection\_miss $>$ occlusion $>$ motion\_surprise $>$ appearance\_ambiguity $>$ threshold\_mismatch $>$ confidence\_drop" — places motion above appearance ambiguity. From a causal primacy standpoint, occlusion and detection miss are correctly placed first (they determine whether a match was possible at all), but placing motion surprise above appearance ambiguity is debatable: an ID switch can be simultaneously appearance-ambiguous and motion-surprising, and the relative priority should be justified. No justification is provided in the paper.

**Priority: Low. A one-sentence justification would address reviewer curiosity.**

---

## New Issues in v7.2

---

### [NEW-1] "Modes 5 and 6" Terminology — Partially Improved but Still Inconsistent

**Line 425:** "Modes~5 and~6 (behavioral and surrogate attribution) correspond to Tier~4 in the cost-accessibility classification; they arise only for architectures beyond the current SORT-family scope and are out of scope for this paper."

In v7.1, the corresponding text (Observation 1 from R8) read: "Modes~5 and~6 are reserved for future non-SORT trackers with partially or fully learned cost functions." The v7.2 text is an improvement: it now links "Modes 5 and 6" to "Tier 4" explicitly, clarifying the relationship. However, the framework's primary taxonomy in Section 3.4 uses "Tier" language (Tier 1, 2, 3, 4), and "Modes" appears only here as a different labeling scheme without a clear mapping table. The sentence would be cleaner as: "Tier~4 (surrogate) attribution arises only for architectures beyond the current SORT-family scope and is out of scope for this paper," eliminating the "Modes 5 and 6" terminology entirely.

**Assessment: Minor inconsistency. Low priority.**

---

### [NEW-2] Stage-2 Description for ByteTrack — "unmatched tracks" vs. "remaining tracks"

**Line 840:** "...Stage~2 matches **remaining tracks** against low-confidence detections."

ByteTrack's Stage 2 specifically targets tracks that did not match in Stage 1. "Remaining tracks" is correct but slightly ambiguous — "unmatched tracks from Stage 1" would be more precise and more consistent with the broader paper's language ("entities that failed to match in Stage~1" at line 445). This is a minor stylistic inconsistency.

**Assessment: Very low priority. One-word fix if desired.**

---

## Summary of All Open Issues

| Priority | Issue | Status | Action Required |
|----------|-------|--------|-----------------|
| CRITICAL | ByteTrack Stage 2 "different cost configurations" | FIXED in v7.2 | None |
| CRITICAL | Category naming consistency (paper-internal) | FIXED in v7.2 | None |
| MEDIUM | `motion_surprise` Mahalanobis formulation dimensionally imprecise | NOT FIXED | Replace definition with Mahalanobis distance $d^2 = \nu^T S^{-1} \nu$ |
| LOW | CMC applied to BoT-SORT Stage 2 bboxes before IoU computation | NOT FIXED | Add footnote in stage-aware section |
| LOW | Priority ordering justification absent | NOT FIXED | Add one-sentence justification |
| LOW | "Modes 5 and 6" terminology inconsistent with "Tier" framework | NEW, minor | Replace with "Tier 4" language |
| VERY LOW | "remaining tracks" vs. "unmatched tracks from Stage 1" (line 840) | NEW, very minor | Optional wording improvement |

---

## Positive Observations

The following aspects of v7.2 are well-executed:

1. **[FIX-I] Line 445 patch:** "Different detection confidence pools" is exactly the right phrase. It is accurate, informative, and applies equally to both ByteTrack (confidence pool changes, cost function does not) and BoT-SORT (confidence pool changes, and cost function also changes in Stage 2 per line 840). A single unified description that is accurate for both trackers is superior to a tracker-conditional phrasing.

2. **Category naming (FIX-C):** The four previously flagged names are now internally consistent throughout the paper. This was the highest-impact consistency issue and its resolution meaningfully improves the paper's technical precision as read by a MOT specialist.

3. **Stage-aware and plugin-aware analysis (Sections 4.5–4.6):** The distinction between ByteTrack (IoU-only throughout, confidence-pool distinction) and BoT-SORT (IoU+appearance in Stage 1, IoU-only in Stage 2) is now clearly and correctly stated at multiple locations (lines 416, 840, 853). This is a technically accurate and complete characterization of SORT-family two-stage tracking.

4. **Tracker exclusion rationale (line 427):** FairMOT and Hybrid-SORT exclusion justifications remain technically sound and are appropriately brief.

5. **Structural faithfulness scoping (lines 488–495):** The distinction between Tier 1/2 structural guarantee and Tier 3 proxy attribution with `proxy: true` flag is technically precise and unchanged from v7.1 — still the paper's strongest technical contribution from a domain standpoint.

---

## Conclusion

v7.2 resolves both critical open issues from Round 8 within the MOT domain review scope. The paper is now technically accurate in its characterization of multi-stage trackers and internally consistent in its failure category naming. The two remaining medium/low issues (Mahalanobis formulation, CMC footnote) are not blockers for WACV 2027 submission but should be addressed before the camera-ready deadline.

**Score: 9.0 / 10**

**Verdict: Minor Revision**

Required before resubmission:
1. Correct `motion_surprise` definition from "innovation norm > 3x covariance" to Mahalanobis distance formulation (medium — specialist reviewers will flag this).

Recommended before final camera-ready:
2. Add CMC Stage-2 footnote for BoT-SORT (low).
3. Add one-sentence justification for the priority ordering placement of `motion_surprise` above `appearance_ambiguity` (low).
4. Replace "Modes 5 and 6" with "Tier 4" in line 425 (low).

---

*Review authored by: MOT Domain Reviewer (AuditTrack R9)*
*Date: 2026-04-25*
*Previous score: 8.5/10 → Current score: 9.0/10*
