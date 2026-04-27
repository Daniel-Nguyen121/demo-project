# DOMAIN_AWARE_ATTACK_REVIEW_R2.md

**Reviewer:** Attack Reviewer (Adversarial — Domain-Aware Sprint, Round 2)
**Date:** 2026-04-27
**Scope:** Post-R1-fix state of domain-aware extension: all implementation files, tests, experiment plan. Focus on (a) verifying R1 fixes were done correctly, (b) finding new issues R1 missed, (c) deeper probing of analysis correctness and experiment claims.
**Files reviewed:** `recommend.py`, `extractors.py`, `analysis.py`, `failure.py`, `explainer.py`, `schemas.py` (domain + core), `PARAMETER_RECOMMENDATION_POLICY.md`, `DOMAIN_AWARE_EXPERIMENT_PLAN.md`, `smoke_test_results.txt`, all test files.

---

## Summary Verdict (Read This First)

R1 fixes were mostly applied correctly, but one was **only half-applied** (FATAL-class severity: `np.linalg.inv` was replaced in `extractors.py` but the identical bug in `failure.py:classify_idsw` was left untouched). Several R1 fixes contain new secondary problems introduced by the fix itself. New issues found in this round include: a denominator semantics error in `stratify_by_feature()` that corrupts every P(F_k | bin) computation when multiple failures occur on the same frame; a crash path in `stratify_by_feature()` when all feature values are identical; a key-coupling fragility in `summarize_with_recommendations()`; a subsampling-flag test gap that leaves the N>200 path untested; and multiple experiment-plan overclaims that go beyond what synthetic experiments support.

**Round 2 verdict: 1 FATAL, 5 MAJOR, 7 MINOR. System is converging but is not yet publishable — the denominator error in `stratify_by_feature()` is the most serious new finding because it silently corrupts the primary analytical output.**

---

## Section 1: R1 Fix Verification

### 1.1 — FATAL — MAJOR-7 fix (pinv) was NOT applied to `failure.py:classify_idsw`

**File:** `src/audittrack/core/failure.py`, line 189

The defense report (DEFENSE_R1.md) states under MAJOR-7:

> "Fix: `src/audittrack/domain/extractors.py` — fixed in two locations."

The two locations named are both inside `extractors.py`. The **identical `np.linalg.inv` call in `failure.py:classify_idsw`** at line 189 was never touched:

```python
inn_norm = float(np.sqrt(inn @ np.linalg.inv(inn_cov) @ inn))
```

This is not a new occurrence. R1 (issue MAJOR-7) explicitly identified the pattern at "lines 158–168" and "lines 222–229" in `extractors.py`, and the defense fixed those two sites. However the exact same pattern also exists in `failure.py:classify_idsw`, step 3 (motion surprise classification), and was not listed as a fix target. The MAJOR-7 description in R1 said "This also applies to `extract_track_local_contexts` at lines 222–229, same pattern" — but it overlooked the third occurrence in `failure.py`.

**Consequence:** Near-singular innovation covariance matrices in `classify_idsw()` will silently produce near-zero `inn_norm` values via the `inv` path (or raise `LinAlgError` which is caught, causing the motion_surprise branch to be skipped entirely). The fix is demonstrably incomplete: `extractors.py` uses `pinv`, `failure.py` still uses `inv`. Anyone reading both files will see an inconsistency.

**Impact on claims:** The MAJOR-7 fix is only 67% complete (2 of 3 occurrences fixed). If the paper claims "Mahalanobis-based motion surprise classification uses numerically stable pseudoinverse," this is false for the failure attribution path.

**Specific fix required:** Line 189 of `failure.py` must replace `np.linalg.inv(inn_cov)` with `np.linalg.pinv(inn_cov)` and add `max(0.0, ...)` guard on the inner product, consistent with the `extractors.py` fix.

---

### 1.2 — MAJOR (new variant) — FATAL-1 fix introduced a policy trigger mismatch that persists

**File:** `src/audittrack/domain/recommend.py`, lines 73–74

**Status of original FATAL-1:** The direction fix is correct. `suggested_value` now reads `"decrease by 0.05-0.10 (loosen the gate)"`, which matches the policy.

**New problem introduced by the fix:** The R1 fix corrected the direction string but did NOT fix the trigger condition. Policy Rule 1 specifies two sub-conditions (1A: `crowding_score > 0.10`, 1B: motion trigger using `mean_bbox_side_length`). The current implementation fires only on `mean_detection_count > 30`:

```python
if (profile.mean_detection_count is not None and
        profile.mean_detection_count > self.HIGH_DENSITY_THRESHOLD):
```

This uses `detection_count`, not `crowding_score`. Policy Rule 1 specifies trigger on `mean_crowding_score > 0.10`. The policy's Sub-condition 1A explicitly states `profile.mean_crowding_score > 0.10`, not `profile.mean_detection_count > 30`. These are different features: `detection_count` is the raw count, while `crowding_score` is the mean pairwise IoU. A scene with 35 well-separated detections (crowding_score ≈ 0) would fire Rule 1 on `detection_count` but the policy's trigger (crowding_score) would not fire. The MAJOR-1 fix in R1 documented the Rule 3/4 deviations but did not note this Rule 1 trigger mismatch, which is older than R1 (it existed before R1) and was not corrected.

**Consequence:** Rule 1 with its current trigger `mean_detection_count > 30` was never the correct trigger per the policy, and the fix in R1 did not address this. The `evidence_level="THEORETICALLY_GROUNDED"` label claims theoretical grounding via the crowding mechanism, but the trigger fires on a feature (raw count) that is only a proxy for crowding. Two additional sub-conditions (1B: speed > 20% bbox size) are not implemented at all; `mean_bbox_side_length` is never computed in `SequenceDomainProfile` (the field exists as `None` because `compute_sequence_profile` has no code to aggregate it from `TrackLocalContext`).

**Check:** `SequenceDomainProfile.mean_bbox_side_length` is declared in `schemas.py` line 543 but `analysis.py:compute_sequence_profile` never assigns it. It is permanently `None`. The motion sub-condition of Rule 1 is therefore permanently untriggerable.

---

### 1.3 — MINOR — FATAL-2 fix: risk field wording is compliant but uses a different phrase than the policy mandates

**File:** `src/audittrack/domain/recommend.py`, all 8 rules; `PARAMETER_RECOMMENDATION_POLICY.md` Implementation Contracts item 5

Policy contract item 5 states:
> "The `risk` field of every recommendation must include the phrase 'Domain-conditioned recommendation; validate empirically per dataset.'"

The R1 fix added the phrase "Validate empirically per dataset before applying." to all 8 rules. This is close but not identical to the policy-mandated phrase. The policy says:

- Required: "Domain-conditioned recommendation; validate empirically per dataset."
- Implemented: "Validate empirically per dataset before applying."

The first half of the required phrase — "Domain-conditioned recommendation;" — is absent from all 8 risk fields. A strict reading of the policy (which says "must include the phrase") means the fix is compliant in spirit but not in exact wording. Minor issue for most uses, but if the policy wording is cited verbatim in the paper or supplemental, there is a discrepancy.

---

### 1.4 — VERIFIED CORRECT — FATAL-2 trigger_condition hedging

**All 8 trigger_condition strings** now contain hedged language ("suggests", "may indicate", "correlates with"). Spot-checked Rules 1, 3, 5, 8. All compliant. FATAL-2 is properly fixed.

---

### 1.5 — VERIFIED CORRECT — MAJOR-8 fix: domain_context propagation

`failure.py:classify_error()` now accepts `domain_context: object = None` and passes it to `FailureRecord(domain_context=domain_context)`. The test `test_domain_context_propagates_to_failure_record` verifies this. The fix is correct and the test covers the propagation path.

**Remaining gap (not a fix failure, but a documentation gap):** The fix enables propagation, but no code in the pipeline actually calls `classify_error(domain_context=dc)` with a domain context. The engine (`engine.py`) and the analysis pipeline still call `classify_error` without the `domain_context` parameter. `explain_failure_with_domain` can now be reached (it is no longer dead code), but only if the caller explicitly passes `domain_context` to `classify_error`. In practice, within the existing smoke-test and integration-test pipelines, `domain_context` will still be `None` in every `FailureRecord`. This means the fix is technically correct but functionally still dormant.

---

### 1.6 — VERIFIED CORRECT — MAJOR-4 fix: O(N²) subsampling guard

The guard `_MAX_PAIRWISE_DET = 200` and `pairwise_iou_subsampled` flag are correctly implemented. The test `test_pairwise_iou_subsampled_flag_not_set_for_small_n` verifies the non-subsampled path.

**Remaining gap:** There is NO test for the case where `n_det > 200` actually triggers subsampling. The test only verifies the `n_det=5` path where the flag remains False. A test with `n_det=201` is needed to verify: (a) the flag is set True, (b) `n_sampled=200`, (c) `crowding_score` is a float (not None or error). Without this test, a regression that breaks the subsampling branch (e.g., an off-by-one in the `iou_batch` call) would be invisible.

---

### 1.7 — VERIFIED CORRECT — MAJOR-6 fix: fog_haze_proxy sharpness divisor

Changed from 0.01 to 500.0. The calibration comment is reasonable. The formula now correctly avoids permanent saturation for normalized images. Fix is structurally sound.

**Minor residual:** The defense report's m-3 resolution notes that a uniform noise image still scores fog_haze_proxy = 0.50 under the new divisor (because noise has near-zero Laplacian). This is acknowledged and accepted. However the exact derivation in the defense (0.4×0.5 + 0.3×0 + 0.3×1.0 = 0.50) is worth noting: the contrast term `0.3 * max(0, 0.05 - rms_contrast) / 0.05` contributes 0 for noise because rms_contrast ≈ 0.29 >> 0.05. So the formula reduces to `0.4 × 0.5 + 0.3 × 1.0 = 0.50` for uniform noise, still exactly at the HIGH_FOG_THRESHOLD. This boundary-case behavior is undocumented in the schema or the threshold documentation.

---

## Section 2: New Issues — Analysis Module (DomainConditionedAnalyzer)

### 2.1 — MAJOR — `stratify_by_feature()` denominator is frames-per-bin, but failure records can stack multiple failures per frame, corrupting P(F_k | bin)

**File:** `src/audittrack/domain/analysis.py`, lines 261–269

The rate computation is:

```python
n_frames = bin_frame_counts[bin_idx]
...
if n_frames > 0:
    for cause in FAILURE_CAUSES:
        count = bin_cause_counts[bin_idx].get(cause, 0)
        rates[cause] = count / n_frames
```

`count` is the total number of `FailureRecord` objects for this cause in this bin. `n_frames` is the number of frames in this bin. If multiple failure records occur on the same frame (which is common — one IDSW and one FP can both occur in frame 42), then `count > n_frames` is possible, and `rates[cause]` can exceed 1.0. A value like `rates["detection_miss"] = 1.75` is not a probability and is not a meaningful rate. It is a fractional failure events per frame, which is a valid metric only if documented as such.

**The docstring says:** "Returns dict: bin_label -> {cause: rate, 'n_frames': int, 'faithfulness': str}" — implying `rate` is a probability P(F_k | bin) in [0, 1]. The method comment at line 201 says "Compute P(F_k | feature_bin)". Values that exceed 1.0 are not probabilities.

**Concrete scenario:** In a crowded scene bin with 50 frames where 30 frames each have 3 failures (IDSW + FP + FN), `count("detection_miss") = 30` and `n_frames = 50`, giving `rate = 0.6` — reasonable. But if 20 frames each have 5 IDSW failures, `count("detection_miss") = 100` and `n_frames = 50`, giving `rate = 2.0`. This is not a probability.

**Correct denominator choices:**
- If P(F_k | bin) means "probability a randomly chosen frame in this bin has at least one F_k failure": denominator should be `n_frames`, numerator should be `count of distinct frame_ids with cause=F_k in this bin`.
- If the metric is "mean failure events per frame": denominator is `n_frames`, numerator is total failure count — but this should not be called `P(F_k | bin)`.

The current implementation mixes these: it uses total-failure-count numerator with frames denominator, which is neither a probability nor a properly labeled rate.

**Impact:** Any paper figure or table derived from `stratify_by_feature()` output that labels columns as "failure rates" or "P(F_k | bin)" is potentially incorrect when multiple failures co-occur on single frames (which is the normal case, not the exception, in crowded bins).

---

### 2.2 — MAJOR — `stratify_by_feature()` crashes or returns degenerate output when all feature values are identical

**File:** `src/audittrack/domain/analysis.py`, lines 228–229

```python
edges = np.percentile(valid_vals, np.linspace(0, 100, n_bins + 1))
edges[0] -= 1e-9
edges[-1] += 1e-9
```

When all `valid_vals` are identical (e.g., `crowding_score = 0.0` for every frame in the smoke-test sequence where random bboxes never overlap), `np.percentile` returns the same value for all percentile points. The result is `edges = [v-1e-9, v, v, v+1e-9]` for n_bins=3. Then:

```python
bin_idx = int(np.searchsorted(edges[1:], val))
```

`edges[1:]` = `[v, v, v+1e-9]`. For `val = v`, `np.searchsorted([v, v, v+1e-9], v)` returns 0 (the leftmost position where v can be inserted to keep the array sorted). So every frame is assigned `bin_idx = 0`. All frames land in bin 0; bins 1 and 2 have `n_frames = 0`. The result is a dict where bins 1 and 2 have `n_frames = 0` and no cause rates (the `if n_frames > 0:` block is skipped, so no cause keys exist).

**This is not a crash but is silently misleading:** The returned dict has 3 keys (bin labels) but only 1 bin contains any data. A caller iterating over the dict and expecting each bin's sub-dict to contain cause keys will find `{"n_frames": 0, "faithfulness": "correlation-based"}` for bins 1 and 2 — missing all cause rate entries. Code that does `result[bin]["detection_miss"]` will raise `KeyError` for empty bins.

The smoke test observed `mean_crowding_score = 0.00665`, which is not exactly zero, but many individual frames have `crowding_score = 0.0` (as shown in the per-frame sample at frame 50). For a sequence with few overlapping detections, the percentile-based edges will produce near-degenerate bins with most frames in a single bin.

**There is no test that catches this case.** The method has no guard for the case `max(valid_vals) == min(valid_vals)` or near-degenerate distributions.

---

### 2.3 — MINOR — `stratify_by_feature()` frame_id mismatch between records and traces is silently ignored

**File:** `src/audittrack/domain/analysis.py`, lines 248–253

```python
for rec in records:
    bin_idx = frame_bins.get(rec.frame_id)
    if bin_idx is not None:
        ...
```

If a `FailureRecord` has a `frame_id` not present in any trace (e.g., because the records were generated from a different run, or because the trace list was truncated), the record is silently skipped. The caller gets no warning that the records and traces do not align. This is a data-integrity gap: if 30% of failure records are silently dropped, the computed failure rates are systematically underestimated with no indication that this happened.

The analogous gap exists in `compute_sequence_profile()` (line 125–129): `frame_ids_with_domain` is built from traces, and records not matching any trace frame_id are silently dropped. This was acknowledged in R1 (m-12 area) but remains undocumented at the API level. Neither method's docstring mentions this silent-drop behavior.

---

### 2.4 — MINOR — `faithfulness: "correlation-based"` label is NOT preserved in CSV serialization

**File:** `src/audittrack/domain/analysis.py`, return value of `stratify_by_feature()`

The returned dict has structure:
```python
{
    "feature=[lo,hi]": {
        "n_frames": int,
        "faithfulness": "correlation-based",
        "detection_miss": float,
        ...
    }
}
```

If a caller serializes this to CSV (e.g., using pandas `DataFrame.from_dict(..., orient='index').to_csv(...)`), the `faithfulness` column becomes a regular string column with value "correlation-based" — the key is preserved as a column name. If the caller uses `json.dumps()` on the full dict, the `faithfulness` string is preserved in the JSON. However, if the caller iterates only over `FAILURE_CAUSES` keys (e.g., `{k: v for k, v in bin_result.items() if k in FAILURE_CAUSES}`), the `faithfulness` label is stripped. The label is stored inside the dict, not as a metadata field of the dict, so it is easy to accidentally drop.

This is a documentation gap, not a crash — but it means the mandatory `faithfulness: correlation-based` label (required by RULE.md Rule 9) can silently disappear when the output is post-processed. No test verifies that downstream CSV or JSON outputs preserve the faithfulness label.

---

## Section 3: New Issues — Experiment Plan Quality

### 3.1 — MAJOR — Experiment 3 "success" criterion is undefined; "meaningfully different" is not operationalized

**File:** `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md`, Experiment 3, "Expected Outcome and Assertions"

The experiment plan asserts:
```python
assert profile_B.mean_detection_count > 3 * profile_A.mean_detection_count
assert profile_B.mean_crowding_score > profile_A.mean_crowding_score
assert profile_B.mean_crowding_score > 0.05
```

These are deterministic by construction: Sequence B is designed to have 15–25 detections (guaranteed to satisfy the first assertion over Sequence A's 3–5). The crowding assertion (`> 0.05`) requires that the clustered bboxes actually overlap. This is plausible but not guaranteed: the Sequence B generation places bboxes with `x1 in [760, 960]`, `x2 in [800, 1000]`. Two bboxes from this generator can have `x1=960, x2=800` — a zero-width or negative-width bbox. The generator does not enforce `x2 > x1`, and `iou_batch` on degenerate bboxes returns 0. Under the current generation pseudocode, some bboxes will be degenerate and `crowding_score` may remain near zero.

**More critically:** The plan does not define what "meaningfully different" means statistically. The assertions are point comparisons with no confidence interval, no statistical test, and no acknowledgment of the high variance expected from 300-frame synthetic sequences (explicitly noted in the plan: "300 frames is too short to draw statistically reliable conclusions"). If Sequence B yields `mean_crowding_score = 0.06` and Sequence A yields `0.001`, the assertion `> 0.05` passes — but with 300 frames the standard error of the mean crowding score is large enough that the two confidence intervals may overlap substantially. A reviewer will ask: is the difference significant?

**The plan's "Claims Supported" section says:** "DomainConditionedAnalyzer correctly discriminates between low-density clean sequences and high-density crowded sequences." This is a software verification claim (does the code produce different numbers?), not a scientific claim. But the framing "correctly discriminates" suggests discriminative power, which requires a significance test, not just a point assertion.

---

### 3.2 — MAJOR — Smoke test `low_margin_fraction = 0.919` is an artifact of the mock cost matrix, not a real tracking signal; the experiment plan does not acknowledge this

**File:** `experiments/results/smoke_test_results.txt`, line 85–88; `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md`, Experiment 0

The smoke test observes `mean_low_margin_fraction = 0.919`. The comment explains: "high due to ambiguous mock IoU costs." This is an artifact of `ByteTrackMock`'s synthetic cost matrix, not a property of the domain being audited.

Rule 7 fires (`two_stage_matching=True`) because `mean_low_confidence_ratio = 0.29 > 0.20`. This is also an artifact: confidence values are drawn uniformly from `[0.3, 1.0]`, which by construction produces ~27% below 0.5.

**The problem:** The smoke test is cited in the experiment plan as Experiment 0 (COMPLETE) and the claim table reads:

> "DomainParameterRecommender fires condition-appropriate rules on synthetic sequences | Exp 0, Exp 3 | MODERATE"

The recommendation that fired (Rule 7) fired because of artificially constructed random confidence values, not because the tracker was experiencing a domain condition that genuinely benefits from two-stage matching. Calling this "condition-appropriate" is overclaiming. The experiment plan's own Limitations section acknowledges "Mock tracker is not a real tracker" but does not specifically note that the single fired recommendation is an artifact of the random confidence distribution.

**No paper claim should cite the Experiment 0 fired recommendation as evidence that the recommender correctly identifies tracker-relevant conditions.** The smoke test validates pipeline plumbing, not recommendation correctness.

---

### 3.3 — MINOR — Crowding validation in Experiment 1.1 relies on an acceptance threshold that is not grounded

**File:** `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md`, Experiment 1.1

The acceptance criterion is:
```python
assert crowding_score_high / crowding_score_low > 5.0
```

If `crowding_score_low = 0.0` (which it will be for the non-overlapping corner bboxes), this assertion involves division by zero. The plan's expected output shows "crowding_low=0.00, ratio=inf" — treating `0.0/0.0` or `x/0` as `inf` rather than a Python `ZeroDivisionError` or `nan`. In Python, `float(x) / float(0.0)` raises `ZeroDivisionError` (not inf). The test script as written in the plan would crash at this assertion.

NumPy would return `inf` for `x / 0.0` when using float arrays, but the plan does not specify whether `crowding_score_high` and `crowding_score_low` are Python floats or NumPy floats. This is an implementation-readiness gap in the experiment specification.

---

### 3.4 — MINOR — Experiment Plan "Expected Claims" table lists a performance claim unsupported by any described experiment

**File:** `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md`, "Expected Claims" section

The table includes:

> "The domain pipeline adds negligible overhead (<5% of audit time) | Exp 0 (elapsed=1.189s for 200 frames) | MODERATE (needs per-frame breakdown)"

The smoke test elapsed time is 1.189s for 200 frames = 5.9ms/frame total pipeline time. But this includes the mock tracker, the audit engine, and the domain extractor together. There is no measurement of what fraction of the 5.9ms is attributable to domain feature extraction. The claim "negligible overhead" requires knowing that the domain extractor adds, say, <0.3ms per frame (5% of 5.9ms). No per-component timing was measured.

Furthermore, Tier B image features were NOT run in the smoke test ("Tier A only — no image supplied"). The overhead claim is only valid for Tier A. For Tier B at 1080p resolution (which the paper will reference when discussing real-data experiments), the claim is unsupported (as noted in R1 m-14, which was "ACKNOWLEDGED" but not addressed in the experiment plan's claims table).

The claim as stated is misleading: it sources a Tier-A-only number and implies it covers the full domain feature extraction pipeline.

---

## Section 4: New Issues — Schema and Serialization

### 4.1 — MINOR — `pairwise_iou_subsampled` field has `bool = False` as a non-None default, which may surprise callers checking `is not None`

**File:** `src/audittrack/domain/schemas.py`, line 431

```python
pairwise_iou_subsampled: bool = False
```

All other fields in `FrameDomainContext` default to `None` (the schema docstring states: "All fields default to None: None indicates the feature was not computed"). `pairwise_iou_subsampled` is the only field that defaults to a non-None value. This breaks the stated convention. A caller writing generic code to check "which fields are None" would incorrectly treat `pairwise_iou_subsampled = False` as a computed (non-None) feature, when it actually means "no subsampling occurred" — which is a qualitatively different meaning from the rest of the schema's None-means-unavailable convention.

The R1 fix (MAJOR-4) added this field with `bool = False`. The convention breach was not noted in the defense report.

---

### 4.2 — MINOR — Logger serializes `pairwise_iou_subsampled` as `False` (a bool) when Tier B features are absent, but callers reading JSONL may conflate "flag=False" with "feature was computed and not subsampled" vs "feature was not computed at all"

**File:** `src/audittrack/core/logger.py`, `_serialize_domain_context()`; `src/audittrack/domain/schemas.py` line 431

`pairwise_iou_subsampled = False` is serialized to JSONL as `false`. A downstream reader of the JSONL log sees:

```json
{"pairwise_iou_subsampled": false, "crowding_score": 0.0, "iou_max": 0.0, ...}
```

This is correct: the pairwise features were computed (not subsampled). But if `n_det < 2`, the code sets `crowding_score = 0.0` (hard-coded fallback) without going through the pairwise IoU computation path. In that case, `pairwise_iou_subsampled = False` means "there was nothing to subsample" — the features are zero by definition, not by computation. A JSONL reader cannot distinguish "computed, not subsampled, result is 0.0" from "fallback zero, no computation performed, not subsampled." The serialized representation is ambiguous for the n_det < 2 case.

This is a documentation issue rather than a code bug, but it could mislead downstream analysis that interprets `crowding_score = 0.0` as a computed signal.

---

### 4.3 — MINOR — `DomainAwareExplainer.summarize_with_recommendations()` is tightly coupled to 4 specific keys of `summarize_sequence()` output dict

**File:** `src/audittrack/domain/explainer.py`, lines 122–130

```python
summary = self._base.summarize_sequence(traces)
lines = [
    f"Sequence summary: {summary['total_frames']} frames, "
    f"{summary['total_matches']} matches",
    f"  mean_margin={summary['mean_margin']:.3f}, "
    f"std_margin={summary['std_margin']:.3f}, "
    f"low_margin_fraction={summary['low_margin_fraction']:.3f}",
    f"  dominant_components: {summary['dominant_component_distribution']}",
    ...
]
```

Four keys are hardcoded: `total_frames`, `total_matches`, `mean_margin`, `std_margin`, `low_margin_fraction`, `dominant_component_distribution`. `ExplanationGenerator.summarize_sequence()` returns these keys (confirmed by reading `explain.py`). However:

1. There is no contract (docstring, ABC, or TypedDict) specifying that `summarize_sequence` must return these keys. If a future refactor of `ExplanationGenerator.summarize_sequence()` renames `dominant_component_distribution` to `dominant_components` (a plausible abbreviation), `DomainAwareExplainer.summarize_with_recommendations()` will raise `KeyError` at runtime.

2. There is no test for `summarize_with_recommendations()` — it is entirely untested. The defense report's test additions covered `explain_failure_with_domain` (indirectly via `test_domain_context_propagates_to_failure_record`) but not `summarize_with_recommendations`. A `KeyError` here would only be caught in integration tests or in practice.

3. The formatting code uses `.3f` on `summary['mean_margin']`. If `traces` is empty (no matches, so `margins = []`), `summarize_sequence()` sets `margin_arr = np.array([0.0])` as a fallback. The formatted value would be `0.000` — which is silently wrong (it implies mean_margin was measured, not that no data exists). There is no None check before `.3f` formatting.

---

## Section 5: Overclaiming Assessment

### 5.1 — MINOR — Rule 3 `evidence_level="EMPIRICALLY_SUPPORTED"` is not justified by the cited mechanism

**File:** `src/audittrack/domain/recommend.py`, lines 129–150

Rule 3 fires on `mean_brightness_mean < 0.20` and recommends lowering `confidence_threshold`. The `evidence_level` is `"EMPIRICALLY_SUPPORTED"`. The defense report says this is an "HEURISTIC_EXTENSION" (noted in the comment block at lines 124–128). But the `evidence_level` field itself still says `"EMPIRICALLY_SUPPORTED"`.

The policy's Rule 2 (the corresponding confidence_threshold rule) specifies `evidence_level="EMPIRICALLY_SUPPORTED"` because it is backed by ByteTrack results — but policy Rule 2 requires BOTH `mean_detection_confidence < 0.50` AND illumination evidence. The implementation's Rule 3 fires on brightness alone, without checking `mean_detection_confidence`. ByteTrack's empirical support is for the low-confidence trigger (recovering low-confidence detections), not for a brightness-only trigger. The "EMPIRICALLY_SUPPORTED" label on the brightness-only variant is an overclaim: there is no published result that supports "lower confidence_threshold when scene is dark (brightness-only trigger, without checking actual detector confidence)."

The MAJOR-1 defense comment says this is marked "HEURISTIC_EXTENSION" — but the `evidence_level` field says `"EMPIRICALLY_SUPPORTED"`. The comment and the data field contradict each other.

---

### 5.2 — MINOR — Experiment Plan claims "Tier B image features correctly detect blur, darkness, fog-like conditions, and directional streak patterns" but the only validation is on synthetic images constructed to produce the expected answer

**File:** `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md`, Experiment 2, "Claims Supported"

The claim is:
> "Tier B image features correctly detect blur, darkness, fog-like conditions, and rain-like patterns from raw numpy arrays without OpenCV."

Experiment 2.1 tests sharpness on a synthetic checkerboard image blurred by varying radius — an image constructed specifically so that Laplacian variance decreases monotonically with blur radius. Experiment 2.4 tests rain_proxy on vertical stripes — an image constructed to produce high vertical gradient energy. Both tests are **tautological**: the expected output is guaranteed by the synthetic image construction, not by any correspondence to real visual conditions.

The word "correctly" in the claim implies the features respond to the real-world phenomena they name. But the experiments only verify the mathematical properties of the formulas on controlled inputs. "TierBExtractor computes Laplacian variance correctly on checkerboard images blurred by box-convolution" is what Experiment 2.1 actually demonstrates. This is not the same as "correctly detects blur in real scenes."

The claim must be weakened to: "TierBExtractor formulas respond monotonically to synthetic image perturbations of blur, brightness, fog-like conditions, and directional gradient asymmetry." The word "correctly" and the word "detect" are overclaims for synthetic experiments.

---

## Final Issue Lists

### FATAL Issues

| # | Section | Issue |
|---|---------|-------|
| F-1 | 1.1 | MAJOR-7 fix (pinv) is only 67% complete. `failure.py:classify_idsw` line 189 still uses `np.linalg.inv(inn_cov)` — the identical bug that was fixed in `extractors.py`. Near-singular innovation covariance matrices will silently produce wrong motion_surprise classifications or skip the step via `LinAlgError`. |

---

### MAJOR Issues

| # | Section | Issue |
|---|---------|-------|
| M-1 | 1.2 | FATAL-1 fix corrected the direction string but the Rule 1 trigger still uses `mean_detection_count > 30` instead of the policy-specified `mean_crowding_score > 0.10`. Additionally, `mean_bbox_side_length` (required for policy Sub-condition 1B) is never computed in `compute_sequence_profile()`, making the motion sub-condition permanently unreachable. |
| M-2 | 2.1 | `stratify_by_feature()` denominator is `n_frames` but numerator is total failure-event count (not distinct-frames-with-failure count). When multiple failures co-occur on a single frame, `rates[cause]` can exceed 1.0, violating the documented P(F_k | bin) semantics. Corrupts all stratified analysis outputs when the failure record density is > 1 failure/frame, which is typical in crowded bins. |
| M-3 | 2.2 | `stratify_by_feature()` produces degenerate output (all frames in bin 0, bins 1 and 2 missing all cause keys) when all feature values are identical. The identical-value case is common for features like `crowding_score` in low-density sequences. KeyError will occur in any caller that iterates over cause keys for the empty bins. No test covers this case. |
| M-4 | 1.6 | `pairwise_iou_subsampled` flag has no test for the `n_det > 200` path. Only the `n_det=5` non-subsampling path is tested. A regression in the subsampling branch (wrong `n_sampled`, wrong array dimension in `iou_batch`) is entirely invisible to the test suite. |
| M-5 | 3.2 | The single recommendation fired in Experiment 0 (Rule 7: `two_stage_matching`) is an artifact of the uniform-random confidence distribution `[0.3, 1.0]`, not a genuine domain condition. The experiment plan's claim table labels this as "condition-appropriate" recommendation evidence. This is an overclaim. |

---

### MINOR Issues

| # | Section | Issue |
|---|---------|-------|
| m-1 | 1.3 | `risk` field in all 8 rules uses "Validate empirically per dataset before applying" instead of the policy-mandated phrase "Domain-conditioned recommendation; validate empirically per dataset." The first half of the required phrase is absent from all 8 rules. |
| m-2 | 1.5 | MAJOR-8 fix enables domain_context propagation but no pipeline code (engine.py, analysis pipeline) actually calls `classify_error(domain_context=dc)`. The fix is correct but functionally dormant. `explain_failure_with_domain()` is reachable in principle but unreachable through the existing audit pipeline. |
| m-3 | 2.3 | Records with frame_ids not present in traces are silently dropped by `stratify_by_feature()` and `compute_sequence_profile()`. Neither method's docstring documents this behavior. |
| m-4 | 2.4 | `faithfulness: "correlation-based"` label inside each bin's sub-dict can be silently stripped when the caller iterates over `FAILURE_CAUSES` keys only. No test verifies label preservation in downstream CSV/JSON output. |
| m-5 | 4.1 | `pairwise_iou_subsampled: bool = False` is the only non-None default in `FrameDomainContext`, breaking the schema's stated convention that "None indicates the feature was not computed." |
| m-6 | 4.3 | `DomainAwareExplainer.summarize_with_recommendations()` hardcodes 6 specific key names from `summarize_sequence()` output with no contract. Any rename of keys in `ExplanationGenerator.summarize_sequence()` causes a KeyError at runtime. Method is entirely untested. |
| m-7 | 5.1 | Rule 3 `evidence_level="EMPIRICALLY_SUPPORTED"` contradicts the in-code comment block which calls it "HEURISTIC_EXTENSION." The brightness-only trigger has no empirical support from published tracker results; only the conjunctive brightness+confidence trigger (which is not implemented) is EMPIRICALLY_SUPPORTED per ByteTrack results. |

---

## Convergence Assessment

**Is the system converging toward publishable quality?**

Yes, but two blockers remain:

1. **FATAL-F1 (pinv gap in failure.py):** A direct continuation of the incomplete MAJOR-7 fix. This must be resolved before any claim about numerically stable failure attribution can stand.

2. **MAJOR-M2 (stratify_by_feature denominator):** This is the most consequential new finding. If any paper figure is derived from `stratify_by_feature()` — which is the primary analysis tool for domain-conditioned failure attribution — the rates can silently exceed 1.0 and are not probabilities. Fixing this requires choosing the correct denominator and updating tests.

3. **MAJOR-M3 (identical-value crash path in stratify_by_feature):** Must be fixed before running any experiment where features have low-variance distributions (which is the normal case for Tier A features on low-density synthetic sequences, including Experiment 0 and Experiment 3 Sequence A).

Once F-1, M-2, and M-3 are resolved, the remaining MAJOR issues (M-1 trigger mismatch, M-4 test gap, M-5 overclaim) can be addressed in a focused Round 3 pass. The system would then be in a state where its primary analytical output is correct, its fixes are complete, and its test coverage validates all implemented code paths.

Current estimate: one more focused sprint (R2 defense + R3 review) before the domain-aware module is paper-ready.

---

*End of DOMAIN_AWARE_ATTACK_REVIEW_R2.md*
*Attack Reviewer — Domain-Aware Sprint Round 2 — 2026-04-27*
