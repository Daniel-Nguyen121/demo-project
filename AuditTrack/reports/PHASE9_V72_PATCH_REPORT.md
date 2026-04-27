# Phase 9 — AuditTrack v7.2 Patch Report

**Date:** 2026-04-25
**Source:** AUDITTRACK_FULL_LATEX_v7.1.tex (1531 lines)
**Output:** AUDITTRACK_FULL_LATEX_v7.2.tex
**Round 8 reviews applied:** XAI_REVIEW_R8, PLUGIN_HIERARCHY_REVIEW_R8, MOT_DOMAIN_REVIEW_R8, SYSTEMS_REVIEW_R8, MANUSCRIPT_REVIEW_R8

---

## Summary

v7.2 applies all critical text-only fixes identified in Round 8 reviews. Ten targeted fixes were applied, addressing internal contradictions in tier profiles, unqualified IS-the-decision claims, missing Mode 2, absent faithfulness gradient, Contribution 2 fidelity naming, weighting paragraph repetition, Modes 5/6 clarification, and ByteTrack cost configuration phrasing. No structural changes to sections, experiments, or tables were made.

---

## Fixes Applied

### FIX-A — Per-tracker plugin tier profile corrections (CRITICAL)
**Source:** XAI_REVIEW_R8 (New Issue A), SYSTEMS_REVIEW_R8 (New Issue), PLUGIN_HIERARCHY_REVIEW_R8 (New-2)

**Problem:** OC-SORT listed as "IoU (T1) only" at line 414, contradicting line 488 (Section 3.4) which correctly assigns OCM to OC-SORT as a Tier 3 proxy. DeepSORT and StrongSORT cascade matching was labelled "T2" which contradicts the Tier 2 definition (requires multi-stage tracker with different cost functions per stage) and the Table 1 "1*" annotation.

**Changes:**
- Split SORT/OC-SORT/ByteTrack bullet into two: SORT+ByteTrack (IoU T1/T2), OC-SORT (IoU T1; OCM T3 proxy)
- DeepSORT: cascade matching changed from T2 → T2$^*$
- StrongSORT: cascade matching changed from T2 → T2$^*$; CMC/ECC (T3 proxy) added
- Deep OC-SORT: "observation-centric momentum (T3 proxy)" renamed to "OCM (T3, proxy)" for consistency with OC-SORT bullet
- Added note after bullet list: "T2$^*$ denotes cascade matching (multiple rounds within a single assignment stage), which is architecturally distinct from two-stage assignment. Table~1 marks these with $^*$."

### FIX-B — Add qualifier for "IS the decision" at first two occurrences (CRITICAL)
**Source:** XAI_REVIEW_R8 (New Issue C), MANUSCRIPT_REVIEW_R8

**Problem:** Line 99 (Introduction Key Insight) and line 122 (Contributions item 2) presented "the explanation is the decision" without any qualifier before the reader reaches Section 3.4's scope discussion.

**Changes:**
- Line 99: Added parenthetical "(for Tier~1 and Tier~2 cost components; Tier~3 proxy components use observable approximations)"
- Line 122: Changed to "The explanation IS the decision---reading the actual costs the tracker computed (Tier~1/2 components) or closely observable proxies (Tier~3 components)."

### FIX-C — Unify failure category naming
**Source:** MOT_DOMAIN_REVIEW_R8

**Outcome:** No changes needed. The paper body already uses the canonical names defined in Section 3.3: `motion_surprise`, `confidence_drop`, `occlusion`, `appearance_ambiguity`. None of the non-canonical names (`appearance_confusion`, `occlusion_idsw`, `motion_ambiguity`, `low_confidence_suppression`) appear anywhere in v7.1 or v7.2. Naming is consistent across Section 3.3 definitions, Table 2 headers, Figure 2 caption, and the priority ordering sentence.

### FIX-D — Add Mode 2 to explanation hierarchy
**Source:** XAI_REVIEW_R8 (Issue 5 — NOT FIXED), PLUGIN_HIERARCHY_REVIEW_R8 (Issue 4)

**Problem:** Audit Engine section listed Modes 1, 3, 4, 5–6 with Mode 2 entirely absent, creating a visible numbered-sequence gap.

**Change:** Added Mode 2 sentence between Mode 1 and Mode 3:
"Mode~2 (\emph{feature contribution decomposition}) is active for trackers with ReID appearance features (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), providing per-dimension cosine-distance decomposition of the appearance cost into per-feature-dimension contributions---a Tier~1 structural decomposition requiring no surrogate."

### FIX-E — Add explicit faithfulness gradient sentence
**Source:** PLUGIN_HIERARCHY_REVIEW_R8 (Issue 5), XAI_REVIEW_R8 (Issue 6)

**Problem:** The four-tier framework defined each tier in isolation but no sentence tied the tiers into an explicit decreasing faithfulness gradient.

**Change:** Added after the four-tier bullet list:
"This tier ordering reflects a decreasing faithfulness gradient: Tier~1 and~2 explanations carry a structural guarantee (the explanation reads the actual cost values), Tier~3 explanations carry an approximation with a documented proxy and a \texttt{proxy: true} audit flag, and Tier~4 would require surrogate modeling (not required for any currently validated tracker)."

### FIX-F — Update Contribution 2 to name 4-tier taxonomy
**Source:** MANUSCRIPT_REVIEW_R8 (Contribution 2 not fixed from Round 7)

**Change:** Renamed Contribution 2 title from "Structurally faithful cost decomposition" to "Structurally faithful cost decomposition with graded explanation fidelity." Extended description to end with the tier guarantee hierarchy (Tier 1/2 structural guarantee; Tier 3 proxy; Tier 4 not required).

### FIX-G — Fix weighting paragraph repetition
**Source:** MANUSCRIPT_REVIEW_R8 (Pre-existing Issue 3)

**Problem:** Lines 352–354 stated the priority ordering IoU > appearance > confidence twice in consecutive sentences (with numerical values: 0.50 > 0.35 > 0.15), creating redundant text that reviewers would notice.

**Change:** Kept the sentence with the conceptual rationale; removed the duplicate numerical restatement. Added citations to `wojke2017deepsort` and `aharon2022botsort` to support the base weight values. Priority ordering now stated once without redundant repetition.

### FIX-H — Clarify Tier/Mode distinction for Modes 5 and 6
**Source:** SYSTEMS_REVIEW_R8 (Observation 1 in MANUSCRIPT), XAI_REVIEW_R8 (Issue 2)

**Problem:** "Modes~5 and~6 are reserved for future non-SORT trackers" at line 419 followed a four-tier list, making the mode/tier distinction unclear.

**Change:** Changed to: "Modes~5 and~6 (behavioral and surrogate attribution) correspond to Tier~4 in the cost-accessibility classification; they arise only for architectures beyond the current SORT-family scope and are out of scope for this paper."

### FIX-I — Fix ByteTrack "different cost configurations"
**Source:** MOT_DOMAIN_REVIEW_R8 (lines 438 and 446)

**Problem:** "different cost configurations in Stage~2" implies ByteTrack Stage 2 has a different cost function, which is incorrect (ByteTrack uses IoU-only in both stages; the distinction is detection confidence routing).

**Change:** "different cost configurations" → "different detection confidence pools" at the Audit Engine description passage.

### FIX-J — Update version header
**Change:** Updated `% Version:` comment from v7.1 to v7.2 with a concise description of all Round 8 fixes applied.

---

## Verification Results

| Check | Result |
|-------|--------|
| T2 for cascade matching without asterisk? | PASS — zero occurrences |
| "IS the decision" unqualified in Intro/Contributions? | PASS — both now carry qualifiers |
| "different cost configurations" for multi-stage trackers? | PASS — zero occurrences |
| Modes 5 and 6 Tier-4 correspondence sentence present? | PASS — line 425 |
| Tier 3 faithfulness gradient sentence in Section 3.4? | PASS — line 412 |
| Mode 2 in explanation hierarchy? | PASS — line 440 |

---

## Internal Consistency Status After v7.2

### Resolved in v7.2 (were inconsistent in v7.1)
- OC-SORT tier profile now matches Section 3.4 faithfulness text (both assign T3 proxy for OCM)
- StrongSORT tier profile now includes CMC/ECC (T3 proxy), matching Section 3.4 line 488
- DeepSORT and StrongSORT cascade matching correctly distinguished from two-stage T2 assignment
- Mode 2 numbered sequence gap (Mode 1 → Mode 3) is closed
- Contribution 2 now foreshadows the four-tier explanation fidelity framework

### Issues NOT addressed in v7.2 (out of scope for this text-only pass)
- Deep OC-SORT "direct attribute access" claim in Table S2 (requires implementation verification — SYSTEMS_REVIEW_R8)
- `get_cost_matrix()` return type annotation in ABC listing (medium priority — SYSTEMS_REVIEW_R8)
- Mahalanobis formulation precision for `motion_surprise` (medium priority — MOT_DOMAIN_REVIEW_R8)
- All TBD experimental tables (require real experiments — not a text fix)
- Permutation baseline scope ambiguity for single-component trackers (minor — XAI_REVIEW_R8 New Issue B)

---

## Output File

`/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.2.tex`

Line count: approximately 1545 lines (added ~14 lines from new content: faithfulness gradient sentence, T2* note, Mode 2 sentence, Modes 5/6 Tier-4 sentence, expanded Contribution 2 text).
