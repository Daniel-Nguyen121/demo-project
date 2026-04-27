# AuditTrack v7.2 — Systems and Implementation Review (Final)

**Round:** 9 (Final)
**Date:** 2026-04-25
**Reviewer role:** Systems Reviewer (implementation realism, engineering completeness, deployment plausibility, scope honesty)
**Document reviewed:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.2.tex` (1538 lines)
**Previous score:** 7.8/10 (Round 8, v7.1)

---

## Overall Score: 8.2 / 10

**Verdict: Minor Revision**

Both targeted Round-8 issues are now fixed cleanly. FIX-A resolves the Tier 2 / cascade-matching contradiction that was a self-introduced inconsistency in v7.1. FIX-B resolves the unqualified "IS the decision" claim throughout Introduction and Contributions. Neither fix introduces new self-contradictions. However, two issues remain unresolved from prior rounds: the Deep OC-SORT "direct attribute access" claim is still unsubstantiated (carried forward from R7/R8 without correction), the `get_cost_matrix()` return-type annotation in the verbatim ABC listing is still inconsistent with the prose, and all experimental tables continue to contain only `\tbd{}` placeholders. The TBD-table blocker is the single largest obstacle to submission; the Deep OC-SORT adapter claim remains a verifiable factual gap that a sufficiently diligent reviewer will find.

---

## Per-Issue Verdicts

### FIX-A: Cascade matching now labeled T2* (not T2) — per-tracker profiles updated

**Verdict: FIXED — clean and internally consistent**

The v7.1 problem was that `(T2)` appeared next to "cascade matching" for DeepSORT/StrongSORT at line 415, directly contradicting the Tier-2 definition (which requires a genuinely multi-stage tracker with stage-specific cost composition), Table 1's "1*" notation, and the footnote at line 380.

v7.2 resolves this as follows:

- **Line 418–419:** "DeepSORT: IoU + appearance (T1); cascade matching (T2$^*$)." and "StrongSORT: IoU + appearance (T1); cascade matching (T2$^*$); CMC/ECC (T3 proxy)."
- **Line 423:** An explicit clarifying sentence: "T2$^*$ denotes cascade matching (multiple rounds within a single assignment stage), which is architecturally distinct from two-stage assignment. Table~\ref{tab:adapters} marks these with $^*$."
- **Line 377 / Table 1:** DeepSORT and StrongSORT remain marked "1$^*$" (not "2"), fully consistent with the T2* label.
- **Line 380 / Table footnote:** The footnote "Cascade matching: multiple rounds within a single assignment stage" remains, now aligned with the T2* paragraph.

The fix is complete and self-consistent. A reviewer reading the tier definitions at lines 406–410 will find Tier-2 ("multi-stage tracker; cost accessible per-stage") is clearly not the same as T2* ("within a single assignment stage"), and the superscript notation makes the distinction unambiguous.

Additionally, the per-tracker profiles now include OC-SORT OCM T3 (line 417) and Deep OC-SORT OCM T3 (line 421), which were absent in v7.1. StrongSORT CMC/ECC T3 (line 419) is also present. These additions complete the profile set with accurate tier assignments and are internally consistent with the Tier-3 definition at line 408.

**No remaining action required on FIX-A.**

---

### FIX-B: "IS the decision" now qualified at Introduction and Contributions

**Verdict: FIXED — qualified correctly in all three locations**

The R8 concern was that the "IS the decision" claim appeared without qualification in several places (Key Insight paragraph, Contributions item 2, Structural Faithfulness section), creating an overstatement for Tier-3 proxy components (CMC/ECC, OCM) that use observable approximations, not the tracker's actual cost.

v7.2 applies qualifications at all three relevant locations:

**Location 1 — Key Insight (line 99):**
> "the explanation *is* the decision (for Tier~1 and Tier~2 cost components; Tier~3 proxy components use observable approximations)"

The parenthetical scopes the claim precisely: Tier-1/2 carry the structural guarantee; Tier-3 explicitly does not.

**Location 2 — Contribution 2 (line 122):**
> "The explanation IS the decision---reading the actual costs the tracker computed (Tier~1/2 components) or closely observable proxies (Tier~3 components). Tier~1 and~2 components carry a structural faithfulness guarantee; Tier~3 components use proxy attribution; Tier~4 (surrogate) is not required for any validated tracker."

This is the most complete statement in the paper. It is technically accurate and clearly ranks the fidelity levels.

**Location 3 — Structural Faithfulness section (lines 480–495):**
Line 480 retains the strong "the explanation IS the decision" with a "Precisely:" clarification at line 481 that ties it to actual tracker costs. Lines 491–495 then explicitly define two levels of explanation fidelity (structural faithfulness for Tier-1/2 cost decomposition; empirical faithfulness for failure attribution), and line 495 states:
> "Structural faithfulness applies to Tier~1 and Tier~2 components---those that directly contribute scalar costs to the association matrix. Tier~3 components (CMC/ECC for BoT-SORT and StrongSORT; observation-centric momentum for OC-SORT and Deep OC-SORT) use proxy attribution..."

The qualification is now applied consistently at Introduction, Contributions, and the dedicated faithfulness section. A reviewer will find a coherent tiered claim rather than an absolute one.

**No remaining action required on FIX-B.**

---

## New Inconsistencies Introduced in v7.2?

No new structural contradictions are introduced by the v7.2 patches. The T2* notation, the tier-profile bullet list, Table 1's "1*" footnote, and the Structural Faithfulness section all read consistently.

One minor observation: the verbatim ABC listing at line 319 continues to show `def get_cost_matrix(self) -> CostMatrix` (single return type), while line 386 states "For multi-stage trackers, `get_cost_matrix()` returns a list of per-stage `CostMatrix` objects." This is a carry-forward from R8 (medium priority, partially addressed in v7.1 prose but still not fixed in the annotation itself). It is not a new v7.2 inconsistency, but it remains unfixed.

---

## Status of All Carried-Forward Issues

### [UNRESOLVED — HIGH] Deep OC-SORT "direct attribute access" claim

**Verdict: NOT FIXED (unchanged from R7 and R8)**

Line 385 still reads:
> "(1) *direct attribute access* (SORT, OC-SORT, Deep OC-SORT): the adapter reads internal arrays (`self.trackers`, `iou_batch()`) directly after each tracking step"

Table S2 (line 1410) still shows:

| Adapter | Key Internal Access | Monkey-patching | Quirks |
|---|---|---|---|
| DeepOCSORTAdapter | `OCSort.trackers`, appearance model | None | Dynamic weight per frame |

The R7/R8 concern is fully intact: Deep OC-SORT computes its appearance distance matrix as a temporary local variable inside `update()`, not as a persistent object attribute. Claiming "direct attribute access" with "None" for monkey-patching is not verifiable from the published Deep OC-SORT codebase. The same named attributes `self.trackers` and `iou_batch()` that exist in OC-SORT/SORT do not also contain the per-frame pairwise appearance distance matrix of Deep OC-SORT—that matrix is local to the update loop.

This is the most concrete technical verification risk in the paper. A reviewer who checks the Deep OC-SORT GitHub (maggiolino/deep_oc_sort) will find the discrepancy within a few minutes.

**Required action (still outstanding):** Either (a) name the specific persistent attribute that the adapter reads on the Deep OC-SORT object that stores the appearance cost (if this attribute was added as part of the adapter instrumentation, state that explicitly), or (b) reclassify Deep OC-SORT's interception strategy from "direct attribute access" to "method decoration" at line 385 and update Table S2 accordingly.

---

### [UNRESOLVED — MEDIUM] `get_cost_matrix()` return type annotation

**Verdict: PARTIALLY ADDRESSED — verbatim listing still inconsistent**

The verbatim ABC listing at line 319 shows:
```
def get_cost_matrix(self) -> CostMatrix
```

The prose at line 386 states:
> "For multi-stage trackers, `get_cost_matrix()` returns a list of per-stage `CostMatrix` objects."

These are inconsistent. A Python reviewer will note that the interface contract as written does not compile consistently with the described behavior for multi-stage trackers (ByteTrack, BoT-SORT). The correct annotation should be `Union[CostMatrix, List[CostMatrix]]` or a unified `List[CostMatrix]` with single-element lists for single-stage trackers.

This issue is lower priority than the Deep OC-SORT claim but is still a verifiable inconsistency in the formal interface specification.

---

### [PERSISTENT BLOCKER] Experimental tables fully TBD

**Verdict: Unchanged — still the dominant submission blocker**

All performance tables remain entirely populated with `\tbd{}` placeholders:

- Abstract: ablation rate `\tbd{}\%`, overhead `\tbd{}ms` (lines 64–65)
- Table 2 (cross-tracker failure profiles, MOT17): all 77 cells TBD (lines 561–578)
- Table 3 (framework overhead): all 42 cells TBD (lines 687–694)
- Table 4 (tracking performance): all 105 cells TBD (lines 760–785)
- Table 5 (XAI faithfulness): all cells TBD except one (Uniform AR = 0.00) (lines 628–633)
- Table 6 (plugin-aware attribution): all cells TBD (lines 829–833)
- Table 7 (stage-aware analysis): all cells TBD (lines 854–857)
- Table S3 (cause-prediction AUROC): all cells TBD (lines 1427–1430)
- Table S4 (per-sequence results): all cells TBD (lines 1446–1448)
- Table S5 (MOT20/DanceTrack profiles): all cells TBD (line 1464)
- Table S6 (threshold sensitivity): all cells TBD (lines 1482–1486)
- Table S7 (Jetson Orin Nano edge overhead): all cells TBD (lines 1517–1520)
- Figure 3 (cost decomposition): all values TBD (lines 663–665)
- Figure 4 (case study): all values TBD (lines 708–712, 719, 722, 729–730)
- Second case study percentages: all TBD (lines 739–740)

The paper also includes multiple in-text quantitative claims (e.g., Section 4.5 ByteTrack on MOT17-05, Section 4.6 StrongSORT on MOT20) that use `\tbd{}` for every number.

This is not a v7.2 introduction; it is the fundamental gap that has persisted since R6. The paper cannot be submitted to WACV 2027 in this state. No amount of textual fixing resolves this blocker.

---

### [LOW — EDGE BENCHMARK COVERAGE] Single-tracker edge test

**Verdict: Unchanged**

Table S7 tests only ByteTrack on the Jetson Orin Nano. The paper wraps 7 trackers, and a reviewer will reasonably ask whether the overhead figures generalize. At minimum, a sentence in Section~\ref{app:edge} noting that ByteTrack is a representative mid-range tracker for the SORT family (no ReID, single-stage) and that full-featured trackers (BoT-SORT, StrongSORT) may incur higher compact-mode overhead would adequately address this concern.

Additionally, the inference mode (Python vs. TensorRT) for the base tracker on Jetson is still not specified in Table S7 caption or Section~\ref{app:edge}.

---

## Summary Assessment

| Issue | R8 Status | R9 Verdict |
|---|---|---|
| FIX-A: Tier 2 / cascade matching contradiction (v7.1) | New issue | **Fixed** |
| FIX-B: "IS the decision" overstatement | Unresolved | **Fixed** |
| Deep OC-SORT direct attribute access claim | High / Not fixed | **Still not fixed** |
| `get_cost_matrix()` return type annotation | Medium / Partial | **Still not fixed** |
| Experimental tables (all TBD) | Blocker | **Unchanged (still blocker)** |
| Edge benchmark: single-tracker coverage | Low | **Unchanged** |
| Edge benchmark: inference mode unspecified | Low | **Unchanged** |

| Focus Area | R8 Score | R9 Score | Change |
|---|:---:|:---:|:---:|
| 1. Adapter implementations and interception strategies | 6.5/10 | 6.5/10 | No change (Deep OC-SORT unresolved) |
| 2. Interface engineering completeness | 8.5/10 | 8.5/10 | No change |
| 3. Plugin taxonomy tiers | 7.0/10 | 9.0/10 | +2.0 (T2* fix is clean and consistent) |
| 4. Stage-aware analysis | 8.0/10 | 8.0/10 | No change |
| 5. Audit overhead claims | 6.5/10 | 6.5/10 | No change (all TBD) |
| 6. Base weight rationale and faithfulness claims | 9.0/10 | 9.5/10 | +0.5 (IS-the-decision qualified at all sites) |
| 7. Edge deployment section | 6.0/10 | 6.0/10 | No change |

**Overall Systems/Implementation Score: 8.2 / 10**

**Verdict: Minor Revision**

---

## Required Actions Before Submission (Priority Order)

### [BLOCKER — Must fix before submission]
1. **Run all experiments and populate every `\tbd{}` placeholder.** This encompasses all 12 result tables, the abstract claims, all in-text quantitative statements in Sections 4.4, 4.5, 4.6, and all case-study figures. Verify byte-identical tracking output with and without the audit layer. Verify that compact-mode overhead is below the claimed threshold.

### [HIGH — Risk of reviewer rejection]
2. **Resolve the Deep OC-SORT interception strategy discrepancy (line 385, Table S2).** The current claim of "direct attribute access" + "None" monkey-patching for Deep OC-SORT's appearance cost matrix is unverifiable. Either identify the specific persistent attribute by name, or reclassify the strategy as "method decoration" and update Table S2's monkey-patching column.

### [MEDIUM — Will be flagged but not fatal]
3. **Fix the `get_cost_matrix()` return type annotation in the verbatim ABC listing (line 319)** to `Union[CostMatrix, List[CostMatrix]]` or a unified list interface, consistent with the prose at line 386.

### [LOW — Should be addressed in a camera-ready pass]
4. **Expand edge benchmark to at least one additional tracker** (or justify ByteTrack as representative with a brief sentence). Add inference mode specification (Python/TensorRT) to Table S7 caption or Section~\ref{app:edge}.
