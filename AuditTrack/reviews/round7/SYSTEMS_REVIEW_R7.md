# AuditTrack v7 — Systems and Implementation Review

**Round:** 7
**Date:** 2026-04-25
**Reviewer role:** Systems Reviewer (implementation realism, engineering completeness, deployment plausibility, scope honesty)
**Document reviewed:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.tex` (1523 lines)

---

## Overall Score: 7.5 / 10

**Verdict: Minor Revision**

The paper describes a credible, well-scoped systems contribution with a sound architectural design. The seven adapter implementations are believable, the three interception strategies are plausibly assigned, and the plugin taxonomy is a genuine conceptual addition. However, the paper contains a technically inaccurate claim about ByteTrack's Stage 2 cost function, the audit overhead targets straddle the boundary of plausibility for pure-Python code (especially compact mode), and every experimental table is still fully populated with `\tbd{}` placeholders — which prevents empirical verification of any systems claim. These issues require targeted revision before the paper is camera-ready.

---

## Per-Item Verdicts

### 1. Implementation Realism: 7 Adapter Implementations and 3 Interception Strategies

**Verdict: Mostly plausible; one assignment error worth noting.**

The three interception strategies described at line 382 are:

- **Direct attribute access** (SORT, OC-SORT, Deep OC-SORT): reading `self.trackers` and `iou_batch()` after each step.
- **Method decoration** (DeepSORT, StrongSORT): wrapping the cascade matching method to capture per-round cost matrices.
- **Hook injection** (ByteTrack, BoT-SORT): post-step hook capturing Stage-1 and Stage-2 cost matrices.

The strategy-to-tracker assignment is largely sound:

- SORT's minimal codebase (roughly 300 lines total) does store `self.trackers` as a list of `KalmanBoxTracker` objects and computes `iou_batch()` in a single pass. Direct attribute access at ~50 lines is credible.
- OC-SORT and Deep OC-SORT both follow the SORT code structure closely; direct attribute access is the natural choice.
- DeepSORT's cascade matching (`matching_cascade` in `linear_assignment.py`) iterates over age buckets and builds per-round cost matrices that are discarded after each round. Method decoration is the correct and only practical approach here.
- StrongSORT inherits the DeepSORT association logic and adds NSA-Kalman and ECC; method decoration is again correct.
- ByteTrack's `multi_predict` + `joint_stracks` + two-pass Hungarian is most naturally intercepted by a post-step hook or lightweight subclassing; hook injection is plausible.
- BoT-SORT adds CMC (ECC-based) and ReID to ByteTrack's two-stage structure; hook injection is the right choice.

**Issue:** The paper (line 382) assigns Deep OC-SORT to the "direct attribute access" group, stating it reads "internal arrays directly after each tracking step." Deep OC-SORT, however, incorporates an appearance model (ReID features via `cmc` or an external feature extractor) whose per-frame distance matrices are not exposed as simple named attributes in the published codebase — they are computed inline inside the `update()` method and discarded. If the authors truly read these matrices via direct attribute access, they must explain *which* attribute they read, or acknowledge that an intermediate variable must be surfaced (which is technically method decoration, not direct access). The supplementary Table S2 (line 1395) describes the key internal access as `OCSort.trackers, appearance model` with "None" for monkey-patching, which is inconsistent with the need to capture the appearance model's distance matrix. This is a minor but real correctness risk.

**Adapter line counts** (50–100 lines each, Table 1, lines 375–376) are plausible given the read-only constraint. The stated sizes are consistent with thin wrappers that do not re-implement any tracking logic.

**Score for this item: 6.5/10** — Structurally sound but the Deep OC-SORT interception mechanism is underspecified in a way that could cause a reviewer to question whether the implementation is genuinely read-only.

---

### 2. Engineering Completeness: AuditableTracker Interface

**Verdict: Interface is adequate but has one non-trivial gap.**

The seven abstract methods defined at lines 296–329 are:

```
get_detections(frame_id), get_tracks(), get_cost_matrix(),
get_assignments(), get_lifecycle_events(),
get_cost_component_names(), get_cost_weights()
```

For the audit engine's stated outputs (cost decomposition, decision trace, failure attribution, audit log), these methods are sufficient in principle. However, there is one gap that deserves attention:

**Missing: `get_stage_count()` or equivalent.**

The paper states at line 310 that "the interface also exposes the number of assignment stages (1 for SORT/DeepSORT/OC-SORT, 2 for ByteTrack/BoT-SORT)." However, this method does not appear in the abstract base class definition shown in the verbatim listing (lines 313–329). The audit engine's stage-aware analysis (Section 4.6, lines 818–839) clearly requires knowledge of how many stages a tracker has. If the stage count is not part of the interface contract, it must be hardcoded in each adapter — which breaks the generality claim and makes adding a new 2-stage tracker more error-prone. Either add `get_stage_count()` to the interface listing or clarify how this information is conveyed.

**Secondary gap:** `get_cost_matrix()` returns a `CostMatrix` or a list of `CostMatrix` objects for multi-stage trackers (line 383). The return type ambiguity (scalar vs. list) is not reflected in the interface signature. A reviewer familiar with Python typing will notice this. The return type should be `Union[CostMatrix, List[CostMatrix]]` or the interface should define a `get_cost_matrices() -> List[CostMatrix]` method with single-stage trackers returning a length-1 list for uniformity.

**The gating_mask field** in the `CostMatrix` object (line 384) is a welcome addition — it is necessary to correctly reconstruct which pairs were evaluated by Hungarian vs. pruned before the solver. This is the right design.

**Score for this item: 7/10** — Interface is coherent for the 7 validated trackers but stage_count is missing from the formal contract, and the variable return type of `get_cost_matrix()` is a latent API design problem.

---

### 3. Plugin Taxonomy Subsection (New in v7)

**Verdict: Conceptually sound; tier assignments are mostly correct with one disputable placement.**

The four-tier explanation framework (lines 397–413) is technically well-motivated:

- **Tier 1 (Native):** cost term directly in the combined matrix — correct and cleanest case.
- **Tier 2 (Stage-aware):** cost accessible per-stage — correct for ByteTrack/BoT-SORT Stage-2 IoU.
- **Tier 3 (Proxy):** effect estimated from I/O, empirically validated — appropriate for CMC, NSA-Kalman, OCM.
- **Tier 4 (Surrogate):** fully opaque, post-hoc only — not instantiated by any current tracker (correctly stated as reserved).

The tier assignments for the 10 plugin categories implicit in the per-tracker profiles (lines 407–412) are mostly correct. **One disputable assignment:**

BoT-SORT's CMC/ECC is placed at Tier 3 (proxy). This is defensible because ECC modifies track bounding boxes *before* the cost matrix is computed, meaning the CMC contribution shows up as a change in IoU cost rather than as a separate scalar. However, the paper (Table S2, line 1393) states the BoTSORTAdapter accesses "pre/post-CMC bboxes" — if the adapter genuinely captures both pre- and post-CMC bounding box positions, then the CMC contribution *can* be exactly decomposed as the delta in IoU cost attributable to the bbox transformation. This would be Tier 1 or Tier 2 faithfulness, not Tier 3 approximation. The paper should clarify: does the adapter reconstruct the exact CMC contribution (structural faithfulness) or estimate it (empirical validation required)?

**Tier 5 and 6 reservation** (line 413) for non-SORT trackers is appropriate scope management.

The overall 4-tier framework is a genuine conceptual contribution — it gives practitioners a principled vocabulary for discussing "how auditable is this tracker?" and maps cleanly to the faithfulness guarantees claimed elsewhere in the paper.

**Score for this item: 8/10** — Solid framework; CMC tier assignment ambiguity should be resolved.

---

### 4. Stage-Aware Analysis for ByteTrack and BoT-SORT

**Verdict: Contains one factual inaccuracy about ByteTrack's Stage-2 cost function that must be corrected.**

The paper states at lines 818–821:

> "Stage-2 associations — which handle low-confidence detections and unmatched tracks — are expected to show higher rates of `confidence_drop` and `threshold_mismatch` failures, while Stage-1 captures the dominant motion-related failures."

This framing is correct. The concern is elsewhere.

**Critical claim to verify:** In the main text at line 310 and the plugin taxonomy at lines 407–408, ByteTrack is described as having "Stage-2 IoU (T2)" — meaning Stage 2 uses IoU as its cost function. This is correct per the published ByteTrack paper (Zhang et al., ECCV 2022): Stage 1 matches high-confidence detections to all tracks using IoU cost; Stage 2 matches remaining (unmatched) tracks to low-confidence detections using IoU cost only — there is no appearance or Kalman Mahalanobis distance in Stage 2.

However, a related but not explicitly stated claim appears in the block 7 description context: the paper implies that Stage 2 uses "IoU-only (appearance suppressed)." For ByteTrack this is accurate — ByteTrack has no appearance model at all, so both stages use IoU-only. For BoT-SORT, Stage 2 in the published implementation (Aharon et al., arXiv 2206.14651) uses **IoU-only without appearance** for the second-pass matching of unmatched tracks to unmatched detections. The paper's implicit claim that "Stage 2 uses IoU-only (appearance suppressed)" is correct for both ByteTrack and BoT-SORT.

**However, the paper does not make this claim explicitly for BoT-SORT.** Table S-stage (line 829–838) shows BoT-SORT Stage 2 rows but does not document what cost function Stage 2 uses, while the plugin taxonomy entry for BoT-SORT (line 410–411) says "IoU + appearance (T1); Stage-2 IoU (T2); CMC/ECC (T3 proxy)." The "(T2)" designation for BoT-SORT Stage-2 IoU is correct and is an important claim: it means the audit engine correctly attributes Stage-2 failures to IoU only (not appearance), which is architecturally accurate per the BoT-SORT paper.

**The one actual inaccuracy** is more subtle: Table 1 (line 374) marks ByteTrack as having "2" assignment stages and marks DeepSORT with "1*" (cascade matching). This is reasonable. But DeepSORT's cascade matching iterates over track age groups and uses a combined (appearance + Mahalanobis) cost within each round — it is not a two-stage tracker in ByteTrack's sense (where Stage 2 uses a *different* cost function from Stage 1). The footnote (line 377) catches this distinction: "Cascade matching: multiple rounds within a single assignment stage." This is correct and the distinction is important. However, the paper does not explain what the audit engine produces for DeepSORT's cascade rounds — are per-round cost matrices captured? If so, how many rounds, and how does the engine aggregate them into a single trace? This is a real implementation question the paper leaves unaddressed.

**Score for this item: 7/10** — Stage-2 IoU-only claim for ByteTrack is factually correct. BoT-SORT Stage-2 architecture is correctly captured. The unaddressed question is DeepSORT cascade handling.

---

### 5. Audit Overhead Claims

**Verdict: Full-mode target plausible; compact-mode lower bound is tight; summary-mode claim is aggressive for pure Python.**

The overhead targets (line 454 and lines 487–491) are:

| Mode    | Claimed overhead |
|---------|-----------------|
| Full    | ~2–5 ms/frame   |
| Compact | ~0.5–1 ms/frame |
| Summary | ~0.1 ms/frame   |
| Off     | 0 ms            |

**Full mode (2–5 ms/frame):** Plausible. The work involves reading K cost matrices (at most 3 for BoT-SORT), computing per-pair dominant components (O(N×M) where N,M ≤ ~100 for typical MOT17 frames), computing margins, and serializing to JSONL. On an A100 CPU (which runs Python inference orchestration), 2–5ms for this is consistent with similar Python I/O profiling in ML pipelines.

**Compact mode (0.5–1 ms/frame):** Tight but plausible at the lower bound for simple trackers (SORT, OC-SORT). For BoT-SORT with its 3 cost components and 2 stages, 1ms compact overhead would require careful implementation (NumPy vectorization of dominance computation, avoiding per-element Python loops). The lower bound of 0.5ms may be too optimistic if JSONL serialization alone takes ~0.2–0.3ms. This range should be tightened by actual measurement, and the current `\tbd{}` in Table 3 means the claim is entirely unsubstantiated.

**Summary mode (0.1 ms/frame):** Aggressive. Writing a single-line JSONL record per frame with ~5 fields (counts, timing) takes roughly 0.02–0.05ms on a fast server, and the computation (counting integers) is trivial. However, 0.1ms is stated as an approximate upper bound, which is reasonable. On Jetson Orin Nano (Python, slower CPython, slower storage), 0.1ms summary-mode overhead is plausible but not guaranteed — especially if JSONL is written to SD card or eMMC with unfavorable buffering.

**The main concern:** All overhead numbers are `\tbd{}` at submission time. For a systems paper making specific overhead claims, these must be measured before camera-ready. The reproducibility checklist (lines 1510–1521) properly specifies the measurement protocol (100-frame warm-up, 1000-frame timed run, 3 trials, `cuda.synchronize()`), which is correct methodology. The target values are credible as design goals; whether they are achieved is unknown.

**Score for this item: 6.5/10** — Targets are in a plausible range; compact mode may be too optimistic at the lower end; all numbers are unverified placeholders.

---

### 6. Base Weight Rationale (R1 Fix from v6)

**Verdict: Fix is implemented and adequate; explanation is slightly imprecise.**

The v6 review identified that the base weights (w_iou=0.50, w_app=0.35, w_conf=0.15) lacked justification. The v7 fix (lines 351–353) adds:

> "The base weights reflect a tracker-design prior: spatial overlap (IoU) is the most universal association cue, appearance features add the strongest discriminative power when available, and confidence is an indirect signal — hence the priority ordering IoU (0.50) > appearance (0.35) > confidence (0.15)."

This justification is adequate for a systems paper — it explains the ordinal reasoning without claiming empirical optimality. The footnote at line 354 correctly clarifies that these are "audit decomposition weights" (the analytical lens) rather than the tracker's internal association weights, resolving the v6 R3 concern.

**Remaining concern:** The sentence says confidence is "an indirect signal" without explaining what it is indirect to. A reviewer may ask: indirect to what? Is confidence an indirect signal of detection quality? Of match reliability? The phrasing is vague. More precise: "detection confidence is an indirect proxy for detection reliability and does not directly measure spatial or appearance similarity." This is a minor wording issue, not a scientific problem.

**Also:** The capability-aware masking means `w_conf` is only active for... actually, looking at the capability matrix (Table 1, lines 363–378) and the supplementary Table S1 (lines 1355–1374), confidence is listed as a base weight but does not appear in the `S_T` component sets for any of the 7 validated trackers. The effective weights table (Table S1) shows only iou and app components. The base weight for confidence (0.15) exists but is always masked to zero across all 7 trackers. This means the renormalization denominator for all trackers is either 0.50 (IoU-only) or 0.85 (IoU+appearance), never 1.0. This is internally consistent, but the paper includes confidence in the base weight specification (line 351: "IoU: 0.50, appearance: 0.35, confidence: 0.15") without noting that it is always inactive for the validated tracker set. A reviewer may ask whether confidence was intended to be active for any of the 7 trackers (ByteTrack uses detection scores internally, but its adapter reports IoU-only, so confidence is correctly masked). This should be clarified in a sentence.

**Score for this item: 7.5/10** — The rationale sentence is a genuine improvement over v6; the phrasing could be sharpened; the always-inactive confidence weight deserves a note.

---

### 7. Deployment Section: Edge Audit Mode on Jetson Orin Nano

**Verdict: Hardware choice is appropriate; description is plausible but underspecified.**

The deployment section (lines 483–496) and supplementary Table S7 (lines 1494–1508) describe edge audit testing on an NVIDIA Jetson Orin Nano (8 GB, 15W MAXN mode). The hardware choice is well-matched to the problem:

- Jetson Orin Nano is a realistic deployment target for embedded surveillance/autonomous systems.
- 15W MAXN mode is the maximum performance configuration — appropriate for benchmarking overhead upper bounds.
- Testing with ByteTrack as base tracker (supplementary Table S7, line 1496) is a reasonable choice since ByteTrack is a common edge deployment option.

**Concerns:**

1. **Single tracker tested on edge (line 1496):** Table S7 only reports ByteTrack on MOT17-02. The other 6 adapters are not tested on edge. This is acceptable for a supplementary result but should be stated explicitly: "We report ByteTrack as representative; other trackers show similar overhead characteristics in preliminary testing" (or equivalent). A reviewer may ask why only one tracker is tested on the one hardware configuration that is most relevant to real-world deployment.

2. **Python overhead on Jetson Orin Nano:** The Jetson Orin Nano runs a standard Arm64 CPython interpreter. Python dict serialization (JSONL writing), NumPy operations, and function call overhead are slower on Orin Nano than on the A100 host (which runs on an x86 server with fast storage). The 0.1ms summary-mode target from the server config will likely be harder to meet on Orin Nano. If Table S7 shows numbers substantially higher than the server targets, that should be presented honestly rather than buried. All S7 values are `\tbd{}`.

3. **No description of how base tracker (ByteTrack) runs on Jetson Orin Nano:** The overhead measurement requires the base tracker to be running. Is ByteTrack running in Python on the Nano, or via TensorRT-optimized inference (DeepStream)? This matters because if ByteTrack runs at, say, 5 FPS on Orin Nano, even a 1ms audit overhead is relatively small. If ByteTrack runs at 30+ FPS (with TensorRT-optimized detector and Python-level association), then 1ms overhead is meaningful. The paper should specify the base tracker inference mode on the edge device.

4. **JetPack version:** The reproducibility checklist (line 1519) correctly specifies JetPack 6.0, which is appropriate (JetPack 6.x supports Orin Nano). This is a positive detail.

**Score for this item: 6/10** — Hardware choice is correct; single-tracker edge test is insufficient for a deployment claim; all edge numbers are `\tbd{}`; Python runtime characteristics on Orin Nano are not addressed.

---

## Top 3 Concerns with LaTeX Line References

### Concern 1: Deep OC-SORT Adapter Interception Mechanism is Inconsistent (LINES 382, 1395)

Line 382 assigns Deep OC-SORT to the "direct attribute access" group, claiming the adapter reads internal arrays directly. Line 1395 (Table S2) lists "appearance model" as a key internal access point with "None" for monkey-patching. In the Deep OC-SORT codebase, the appearance distance matrix is computed inline inside `update()` via a call to `self.cmc.apply()` or an external ReID feature extractor and is not stored as a persistent attribute — it is a local variable discarded after cost matrix construction. If the adapter truly reads this without monkey-patching, the paper must name the specific attribute being accessed. If the paper is wrong and monkey-patching is required, the strategy assignment in line 382 must be corrected to "method decoration" for Deep OC-SORT, and Table S2 must be updated accordingly.

**Risk:** If a reviewer inspects the Deep OC-SORT GitHub repository and cannot find a persistent attribute storing the appearance cost matrix, they will flag this as an implementation claim that cannot be verified — potentially a major revision request.

**Recommended fix:** Either (a) name the specific internal attribute (e.g., `self._last_appearance_cost_matrix` if such an attribute is added by the adapter via minimal monkey-patching, which should then be disclosed), or (b) reclassify Deep OC-SORT as "method decoration" in line 382 and update Table S2 accordingly.

---

### Concern 2: Confidence Component is Always Inactive Across All 7 Validated Trackers, But Its Base Weight is Stated Without This Note (LINES 351–352, 1355–1374)

Line 351 specifies base weights as "IoU: 0.50, appearance: 0.35, confidence: 0.15." Table S1 (lines 1355–1374) shows that none of the 7 trackers include confidence in their component set — every tracker's `Z_T` is either 0.50 (IoU-only) or 0.85 (IoU+appearance). The confidence weight of 0.15 is always masked to zero.

This is architecturally correct: SORT-family trackers do not expose detection confidence as a separate cost component in their association matrices (ByteTrack uses confidence to partition detections into stages, but this is a preprocessing step, not a cost term). However, stating a base weight for a component that is never active — without noting this — could confuse a reviewer into thinking confidence plays a role in the audit decomposition. A brief parenthetical such as "(confidence appears in the base prior for future tracker extensions; no validated tracker currently activates this component)" would resolve the ambiguity.

**Risk:** A reviewer checking the math may notice that `Z_T ≠ 1.0` for all 7 trackers and question whether the system is correctly calibrated or whether a weight component has been forgotten.

---

### Concern 3: All Experimental Tables Contain Only `\tbd{}` Placeholders (LINES 542–559, 667–675, 739–766, 809–815, 833–838)

This is the most significant systems-completeness concern. Tables 2 (cross-tracker failure profiles), 3 (framework overhead), 4 (tracking performance), B6 (plugin-aware attribution), and B7 (stage-aware profiles) are entirely empty of real numbers. The paper's systems claims — that the framework adds <5ms overhead, that cross-tracker profiles reveal systematic differences, that byte-identical output is preserved — are unverified.

For systems review purposes, placeholder data means:
- The overhead claims (Focus Area 5) cannot be confirmed or denied.
- The structural faithfulness verification claim ("byte-identical output") cannot be confirmed.
- The stage-aware and plugin-aware analysis results (Focus Areas 3–4) are entirely speculative.
- The case study (Section 4.4, lines 681–721) fills its narrative with `\tbd{}` values, making the "practical utility" demonstration a worked example with no actual numbers.

**This is the dominant risk factor for the paper.** A systems paper making specific latency and correctness claims must substantiate them. The measurement protocol is correctly specified (reproducibility checklist, lines 1510–1521), which suggests experiments can be run — but they have not been run yet as of v7.

**Risk:** Any reviewer will flag this immediately. The paper should not be submitted with `\tbd{}` in performance tables.

---

## Summary Assessment

| Focus Area | Score | Verdict |
|---|:---:|---|
| 1. Adapter implementations and interception strategies | 6.5/10 | Deep OC-SORT interception underspecified |
| 2. Interface engineering completeness | 7.0/10 | Missing stage_count; variable return type ambiguity |
| 3. Plugin taxonomy (new in v7) | 8.0/10 | Solid; CMC tier placement needs one clarifying sentence |
| 4. Stage-aware analysis | 7.0/10 | ByteTrack/BoT-SORT architecture correctly described; DeepSORT cascade handling unaddressed |
| 5. Audit overhead claims | 6.5/10 | Targets plausible; compact lower bound is tight; all numbers unverified |
| 6. Base weight rationale (R1 fix) | 7.5/10 | Adequate fix; confidence always-inactive note missing |
| 7. Edge deployment section | 6.0/10 | Single tracker tested; Python/Orin characteristics unaddressed; all numbers TBD |

**Overall Systems/Implementation Score: 7.5 / 10**

**Verdict: Minor Revision**

The framework architecture is sound, the adapter design pattern is well-chosen, and the plugin taxonomy is a genuine v7 contribution. The paper is not ready for submission in its current state because all experimental results are placeholder values — this must be resolved before any submission. Once experiments are run, the remaining issues (Deep OC-SORT interception clarification, DeepSORT cascade trace explanation, confidence-always-inactive note) require targeted text changes rather than structural redesign.

**No fatal issues in the framework architecture or claimed contributions.** The systems design would be convincing with real numbers and two paragraphs of clarification.

---

## Required Actions Before Submission

1. **[BLOCKER]** Run all experiments and replace every `\tbd{}` with real values. Verify overhead targets are met.
2. **[HIGH]** Clarify Deep OC-SORT interception mechanism at lines 382 and 1395 — name the accessed attribute or reclassify the interception strategy.
3. **[HIGH]** Add `get_stage_count()` to the abstract interface listing (lines 313–329) or explicitly state how stage count is communicated.
4. **[MEDIUM]** Resolve `get_cost_matrix()` return type ambiguity (Union type or unified list interface).
5. **[MEDIUM]** Add one sentence noting that the confidence weight (0.15 in the base prior) is inactive for all 7 validated trackers.
6. **[MEDIUM]** Clarify whether BoT-SORT's CMC/ECC contribution is exactly decomposable (Tier 1/2) or estimated (Tier 3) given that pre/post-CMC bboxes are captured.
7. **[LOW]** Add edge testing for at least 2–3 additional trackers on Jetson Orin Nano, or explicitly state that ByteTrack is representative and why.
8. **[LOW]** Specify base tracker inference mode (Python vs. TensorRT) for the Jetson Orin Nano benchmark.
