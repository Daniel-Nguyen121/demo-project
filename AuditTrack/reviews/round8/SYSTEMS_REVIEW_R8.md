# AuditTrack v7.1 — Systems and Implementation Review

**Round:** 8
**Date:** 2026-04-25
**Reviewer role:** Systems Reviewer (implementation realism, engineering completeness, deployment plausibility, scope honesty)
**Document reviewed:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.1.tex` (1531 lines)
**Previous score:** 7.5/10 (Round 7)

---

## Overall Score: 7.8 / 10

**Verdict: Minor Revision**

Three of the four targeted issues from Round 7 are fixed. The confidence weight disclosure is clean, `get_stage_count()` is correctly integrated into the ABC listing, and the ByteTrack Stage 2 characterization is now accurate. However, the Deep OC-SORT "direct attribute access" claim remains unresolved — the same unsubstantiated "None" for monkey-patching is still in Table S2. Additionally, v7.1 introduces a new category inconsistency: cascade matching for DeepSORT/StrongSORT is now labelled "T2" in the plugin tier profiles, which contradicts the Tier 2 definition in the framework. All experimental tables remain fully populated with `\tbd{}`, which continues to be the dominant submission blocker.

---

## Per-Issue Verdicts from Round 7

### FIX-1: `get_stage_count()` added to ABC listing

**Verdict: FIXED**

The interface now explicitly lists eight abstract methods (line 294: "The `AuditableTracker` interface defines eight abstract methods"). The verbatim Python code block at line 329 includes:

```
@abstractmethod
def get_stage_count(self) -> int
```

Figure 1's architecture caption (line 274) also enumerates all 8 methods: `get_detections()`, `get_tracks()`, `get_cost_matrix()`, `get_assignments()`, `get_lifecycle_events()`, `get_cost_component_names()`, `get_cost_weights()`, `get_stage_count()`.

The fix is complete and consistent across the main text, the verbatim listing, and the figure caption. The interface contract is now unambiguous and a reviewer cannot question whether stage count is part of the API.

---

### IC-5: Confidence weight always inactive — disclosure added

**Verdict: FIXED**

Lines 356–357 add an explicit disclosure paragraph immediately after the base weight equation:

> "Note that $w_{\text{conf}} = 0.15$ is masked to zero for all seven currently validated trackers, since none uses detection confidence as an explicit association cost term. This weight is reserved for future trackers that incorporate confidence-based cost."

This directly addresses the R7 concern. The disclosure is placed correctly (immediately after the weight specification at line 352) and uses the right framing: it acknowledges the current state without invalidating the base weight design. A reviewer checking the math will now find the explanation before they reach Table S1, removing the ambiguity about whether the system is miscalibrated.

The fix is sufficient. No further action required on this item.

---

### IC-4: ByteTrack Stage 2 characterization corrected

**Verdict: FIXED**

Lines 833–834 now provide a technically accurate description of both ByteTrack and BoT-SORT Stage 2:

> "For ByteTrack (IoU-only throughout both stages), the stage distinction reflects detection confidence routing: Stage 1 matches active tracks against high-confidence detections ($\tau_{\text{high}}$), while Stage 2 matches remaining tracks against low-confidence detections. For BoT-SORT, Stage 2 additionally restricts to IoU-only matching (appearance is not applied to low-confidence detections)."

This is factually correct per the published ByteTrack paper (Zhang et al., ECCV 2022): ByteTrack uses IoU-only in both stages, with Stage 2 handling the low-confidence detection pool. The BoT-SORT clarification (appearance suppressed in Stage 2) is also correct per Aharon et al., arXiv 2206.14651. The prior ambiguity about whether Stage 2 had a different cost function has been resolved.

The Stage 2 entry in Table S stage-analysis (lines 847–850) now correctly marks `conf_drop` as applicable only for Stage 2 of both ByteTrack and BoT-SORT (`--` for Stage 1), which is architecturally consistent with the routing description.

The fix is complete and correct.

---

### Deep OC-SORT "direct attribute access" interception claim

**Verdict: NOT FIXED**

The v7.1 paper retains the original problematic claim unchanged.

**Main text (line 385)** still reads:

> "(1) direct attribute access (SORT, OC-SORT, Deep OC-SORT): the adapter reads internal arrays (`self.trackers`, `iou_batch()`) directly after each tracking step"

**Table S2 (line 1403)** still shows:

| Adapter | Key Internal Access | Monkey-patching | Quirks |
|---|---|---|---|
| DeepOCSORTAdapter | `OCSort.trackers`, appearance model | None | Dynamic weight per frame |

The R7 concern stands without any mitigation: Deep OC-SORT's appearance distance matrix is computed inline inside `update()` via external ReID feature computation and is a local variable that is discarded after cost matrix construction. It is not stored as a persistent named attribute on the object. The claim that the adapter accesses the "appearance model" via "None" (no monkey-patching) is inconsistent with how Deep OC-SORT's published codebase operates.

Specifically:
- The claim of "direct attribute access" implies reading a persistent object attribute (as with `self.trackers` in SORT).
- The "appearance model" in Deep OC-SORT refers to a ReID feature extractor whose per-frame pairwise distance matrix is a temporary local variable inside `update()`.
- Reading this variable without some form of method decoration or hook injection is not possible without first adding a storage attribute — which is itself a form of patching.
- Listing monkey-patching as "None" while relying on a local variable that does not exist as a persistent attribute is an implementation claim that cannot be verified from the published codebase.

No new clarification has been added in v7.1. The paper does not name the specific attribute accessed, does not acknowledge that temporary variable surfacing may be required, and does not correct the interception strategy to "method decoration." The risk identified in R7 (a reviewer who inspects the Deep OC-SORT GitHub repository cannot verify this claim) remains fully present.

**Required action:** Either (a) name the specific persistent attribute accessed on the Deep OC-SORT object that stores the appearance cost data (if such an attribute exists in the adapter's modified tracker object), or (b) reclassify Deep OC-SORT's interception strategy from "direct attribute access" to "method decoration" in line 385 and update the monkey-patching column in Table S2 from "None" to an appropriate description. The current state is a verifiable factual gap.

---

## New Inconsistency Introduced in v7.1

### Tier 2 category applied incorrectly to DeepSORT/StrongSORT cascade matching (LINE 415)

**Verdict: New issue, requires correction**

The plugin tier profiles at line 415 now read:

> "DeepSORT, StrongSORT: IoU + appearance (T1); cascade matching (T2)."

This represents a change from v7 and introduces a category error. The Tier 2 definition at line 407 is:

> "Tier 2 (Stage-aware): Component appears in a specific association stage of a multi-stage tracker; cost is accessible per-stage. Structurally faithful per stage."

Tier 2 is defined as a component that belongs to a specific stage of a **multi-stage tracker** where each stage uses a **different cost function**. ByteTrack Stage 2 (IoU-only after Stage 1 IoU) and BoT-SORT Stage 2 (IoU-only after Stage 1 IoU+appearance) correctly qualify because the cost function composition changes between stages.

DeepSORT and StrongSORT use cascade matching: multiple rounds over track age groups, each applying the **same** combined cost function (appearance + Mahalanobis distance). This is not a multi-stage tracker in the sense of Tier 2. The table at lines 377–380 correctly notes "Cascade matching: multiple rounds within a single assignment stage" with a footnote marker for DeepSORT and StrongSORT, distinguishing them from true 2-stage trackers.

Assigning cascade matching to "T2" directly contradicts:
1. The Tier 2 definition (requires a multi-stage tracker with stage-specific cost composition).
2. The assignment stages row of Table 1 (DeepSORT is marked "1*", not "2").
3. The footnote at line 380 that explicitly states cascade matching operates within a single assignment stage.

This is a self-contradiction introduced by v7.1 that did not exist in v7. A reviewer will note the inconsistency between "1*" in Table 1, the footnote on line 380, and the "T2" label in the plugin profile at line 415.

**Required action:** Change line 415 to remove the "(T2)" designation for cascade matching in DeepSORT/StrongSORT. Cascade matching is a structural property of the adapter's implementation (captured under interception strategy "method decoration"), not an explanation tier assignment. The corrected line should read: "DeepSORT, StrongSORT: IoU + appearance (T1); cascade matching (method decoration, structurally faithful per round)." Alternatively, define a distinct tier (or sub-tier) for cascade-within-stage matching that is distinguished from the true multi-stage Tier 2.

---

## Status of Persistent Issues Carried from Round 7

### Experimental tables still fully TBD

All performance tables remain entirely populated with `\tbd{}` placeholders:

- Table 2 (cross-tracker failure profiles): all cells TBD (lines 554–572)
- Table 3 (framework overhead): all cells TBD (lines 680–688)
- Table 4 (tracking performance): all cells TBD (lines 753–778)
- Table S3 (cause-prediction AUROC): all cells TBD (lines 1419–1424)
- Table S4 (per-sequence results): all cells TBD (lines 1439–1441)
- Table S5 (MOT20/DanceTrack profiles): all cells TBD (lines 1457–1459)
- Table S6 (threshold sensitivity): all cells TBD (lines 1475–1480)
- Table S7 (Jetson Orin Nano edge overhead): all cells TBD (lines 1510–1513)
- Abstract overhead claim (line 65): `\tbd{}ms`
- Abstract faithfulness claim (line 64): `\tbd{}%`

This remains the single dominant submission blocker. The paper must not be submitted while all results tables are placeholders. This concern is unchanged from R7 and R6; it is not a v7.1-introduced problem, but it must be resolved before any submission.

### get_cost_matrix() return type ambiguity

This issue from R7 (the return type ambiguity between a single `CostMatrix` and a list of `CostMatrix` objects for multi-stage trackers) is **partially addressed** in v7.1. Line 386 now explicitly states: "For multi-stage trackers, `get_cost_matrix()` returns a list of per-stage `CostMatrix` objects." However, the verbatim ABC listing at line 319 still shows `def get_cost_matrix(self) -> CostMatrix` with a single return type — it does not reflect the `Union[CostMatrix, List[CostMatrix]]` signature. The return type annotation in the interface definition remains inconsistent with the prose description. This is a lower-priority issue (medium, not high) but remains unfixed.

---

## Summary Assessment

| Issue | R7 Status | R8 Verdict |
|---|---|---|
| FIX-1: `get_stage_count()` in ABC | Missing | **Fixed** |
| IC-5: Confidence weight always-inactive disclosure | Missing | **Fixed** |
| IC-4: ByteTrack Stage 2 characterization | Incorrect | **Fixed** |
| Deep OC-SORT direct attribute access claim | Unverifiable | **Not fixed** |
| New: Tier 2 / cascade matching contradiction (v7.1) | N/A (new) | **New issue** |
| Experimental tables with TBD placeholders | Blocker | **Unchanged (still blocker)** |
| `get_cost_matrix()` return type ambiguity | Partial | **Partially addressed** |

| Focus Area | R7 Score | R8 Score | Change |
|---|:---:|:---:|:---:|
| 1. Adapter implementations and interception strategies | 6.5/10 | 6.5/10 | No change (Deep OC-SORT unresolved) |
| 2. Interface engineering completeness | 7.0/10 | 8.5/10 | +1.5 (get_stage_count fixed) |
| 3. Plugin taxonomy tiers | 8.0/10 | 7.0/10 | -1.0 (new T2/cascade contradiction) |
| 4. Stage-aware analysis | 7.0/10 | 8.0/10 | +1.0 (ByteTrack/BoT-SORT Stage 2 corrected) |
| 5. Audit overhead claims | 6.5/10 | 6.5/10 | No change (all TBD) |
| 6. Base weight rationale | 7.5/10 | 9.0/10 | +1.5 (confidence disclosure added cleanly) |
| 7. Edge deployment section | 6.0/10 | 6.0/10 | No change (single-tracker, all TBD) |

**Overall Systems/Implementation Score: 7.8 / 10**

**Verdict: Minor Revision**

---

## Required Actions Before Submission

1. **[BLOCKER]** Run all experiments and replace every `\tbd{}` placeholder with real values. Verify that overhead targets are met and that tracking outputs are byte-identical with/without audit layer.

2. **[HIGH — UNRESOLVED FROM R7]** Clarify Deep OC-SORT interception mechanism at line 385 and Table S2 (line 1403). Either name the specific persistent attribute accessed on the Deep OC-SORT object, or reclassify the interception strategy from "direct attribute access" to "method decoration" and update the monkey-patching column in Table S2 accordingly.

3. **[HIGH — NEW IN V7.1]** Correct the Tier 2 designation for DeepSORT/StrongSORT cascade matching at line 415. Cascade matching (multiple rounds within one assignment stage, same cost function) is not Tier 2 (stage-specific cost in a multi-stage tracker). This contradicts Table 1 line 377 ("1*"), the footnote at line 380, and the Tier 2 definition at line 407. Remove the "(T2)" label for cascade matching or define a separate tier/sub-tier.

4. **[MEDIUM]** Fix the `get_cost_matrix()` return type annotation in the verbatim ABC listing (line 319) to reflect `Union[CostMatrix, List[CostMatrix]]` or a unified list interface, consistent with the prose description at line 386.

5. **[LOW]** Add edge testing for at least 2–3 additional trackers on Jetson Orin Nano, or explicitly state that ByteTrack is representative and give a brief justification.

6. **[LOW]** Specify base tracker inference mode (Python vs. TensorRT) for the Jetson Orin Nano benchmark in Section~\ref{app:edge} or Table S7.
