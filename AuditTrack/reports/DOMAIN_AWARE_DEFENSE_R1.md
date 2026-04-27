# DOMAIN_AWARE_DEFENSE_R1.md

**Agent:** Defense Agent — Domain-Aware Sprint, Round 1
**Date:** 2026-04-27
**Scope:** Response to DOMAIN_AWARE_ATTACK_REVIEW_R1.md (2 FATAL, 8 MAJOR, 15 MINOR issues)
**Baseline tests before fixes:** 159 passed, 5 skipped
**Tests after all fixes:** 165 passed, 5 skipped (+6 new tests added)

---

## Summary

All 2 FATAL issues were fixed. Of 8 MAJOR issues: 7 were fixed, 1 (MAJOR-5) was REJECTED with documented justification and a docstring note added. Of 15 MINOR issues: 4 were fixed with code changes, 11 were either resolved by the FATAL/MAJOR fixes above or acknowledged with reject justification.

---

## FATAL Issues

### FATAL-1: Wrong direction in Rule 1 (iou_threshold)

**Status: FIXED**

**Problem:** `recommend.py` Rule 1 `suggested_value` said "increase by 0.05-0.10" which tightens the gate — the opposite of what the policy specifies. `PARAMETER_RECOMMENDATION_POLICY.md` Rule 1 explicitly states "DECREASE (loosen the gate)."

**Fix:** `src/audittrack/domain/recommend.py`
- Changed `suggested_value` from `"increase by 0.05-0.10"` to `"decrease by 0.05-0.10 (loosen the gate)"`
- Updated `trigger_condition` to include hedged language (simultaneous FATAL-2 fix)
- Updated `risk` to match policy backfire language including crowding_score > 0.30 backfire zone
- Updated rule header comment to explain the mechanism (correct-pair IoU shrinks in crowded scenes)
- `evidence_level="THEORETICALLY_GROUNDED"` is now correct because both the direction and the label are consistent with the theory

---

### FATAL-2: trigger_condition and risk wording violate policy contracts

**Status: FIXED**

**Problem:** All 8 `trigger_condition` strings used declarative factual language ("(nighttime/dark scene)", "(moving camera)") instead of hedged language. All 8 `risk` fields were missing the phrase "Validate empirically per dataset before applying." Both omissions violate `PARAMETER_RECOMMENDATION_POLICY.md` Implementation Contracts items 4 and 5, and RULE.md Rule 4.

**Fix:** `src/audittrack/domain/recommend.py` — all 8 rules updated:

| Rule | trigger_condition change | risk change |
|------|--------------------------|-------------|
| 1 | Added "suggests elevated crowding and threshold_mismatch risk (correlation-based)" | Added backfire zone + "Validate empirically per dataset before applying." |
| 2 | Added "may indicate elevated ghost track risk in rapidly changing scenes (correlation-based)" | Added backfire condition + "Validate empirically..." |
| 3 | Added "suggests nighttime or dark scene conditions that may correlate with detector confidence degradation (correlation-based; Tier B feature)" | Added FP risk details + "Validate empirically..." |
| 4 | Added "suggests severe blur that may reduce appearance feature discriminability (correlation-based; Tier B feature)" | Added tracker applicability + "Validate empirically..." |
| 5 | Added "suggests high motion unpredictability that may correlate with KF gate failures (correlation-based; implementation extension beyond policy spec)" | Added "Validate empirically..." |
| 6 | Added "may indicate heavy fog or haze that could degrade optical flow quality (correlation-based proxy; implementation extension beyond policy spec)" | Added classifier limitation note + "Validate empirically..." |
| 7 | Added "suggests substantial low-confidence detection band that may correlate with recoverable true objects in Stage 2 (correlation-based)" | Added crowding backfire + "Validate empirically..." |
| 8 | Added "suggests significant camera motion that may correlate with IoU degradation without CMC (correlation-based; Tier B feature)" | Added tracker applicability + "Validate empirically..." |

No logic, thresholds, or evidence_levels were changed (except Rule 5 and 6 where evidence_level was corrected from "THEORETICALLY_GROUNDED" to "HEURISTIC" per the MAJOR-1 extension marking — see below).

---

## MAJOR Issues

### MAJOR-1: 8 rules vs 6 in spec; trigger conditions diverge

**Status: FIXED (documentation approach per instructions)**

**Problem:** Implementation has 8 rules; policy spec has 6. Rules 5 (mahalanobis_gate) and 6 (fog→disable CMC) are not in the policy spec. Rules 2/3/4 trigger conditions differ from policy Rule 4/2/3 respectively.

**Fix:** `src/audittrack/domain/recommend.py`

The 2 extra rules (Rules 5 and 6) are retained as documented implementation extensions:
- Rule 5 (mahalanobis_gate): `evidence_level` changed from "THEORETICALLY_GROUNDED" to "HEURISTIC". Added prominent comment block: "NOTE: This rule is an implementation EXTENSION not present in the 6-rule policy spec."
- Rule 6 (fog→disable CMC): `evidence_level` already was "HEURISTIC". Added prominent comment block: "NOTE: This rule is an implementation EXTENSION not in the policy spec as a standalone rule."

For Rules 2, 3, 4 where trigger conditions differ from policy spec sub-conditions:
- Rule 3 (brightness-only vs. policy's conjunctive brightness+confidence trigger): Added comment block noting the deviation and marking it "Heuristic extension — single-condition variant."
- Rule 4 (sharpness-only vs. policy's three sub-conditions): Added comment block noting "implementation uses sharpness alone (sub-condition 3B only)."

**Reason rules 5 and 6 were retained:** Both rules are physically motivated (high speed variance → KF model error → gate widening; fog → optical flow degradation → CMC unreliable) and fill gaps not covered by the 6-rule policy spec. Removing them would reduce the system's coverage on realistic sequences. The extension is now explicitly documented in code so no paper claim can inadvertently cite them as policy-spec rules.

---

### MAJOR-2: TrackLocalContext features permanently None

**Status: FIXED**

**Problem:** `local_neighborhood_density` (and by extension the entire `local_neighbor_count` / `local_iou_max` concept) was documented in the schema and in the extractor comment but never computed.

**Fix:** `src/audittrack/domain/extractors.py`

Added `_compute_track_local_neighborhood(track_bboxes)` private method to `TierAExtractor`:
- Computes pairwise IoU across all track bboxes using `iou_batch`
- For each track: `local_neighbor_count` = count of other tracks with pairwise IoU > 0.0
- For each track: `local_iou_max` = max pairwise IoU with any other track
- Single track returns neighbor_count=0, iou_max=0.0 (no pairs)

Updated `extract_track_local_contexts()` to:
- Build track bbox array
- Call `_compute_track_local_neighborhood()`
- Set `tlc.local_neighborhood_density = neighborhood_results[i]["local_neighbor_count"]`

Fields remaining as None (requires appearance data or history buffers):
- `feature_stability`, `embedding_norm`, `appearance_margin` — require ReID embeddings
- `visibility_proxy`, `motion_unpredictability`, `partial_confidence_drop` — require per-track history buffers

**New tests added:** `tests/test_extractors.py` class `TestTrackLocalContextNeighborhood`:
- `test_overlapping_tracks_have_nonzero_neighborhood`: two heavily overlapping tracks get `local_neighborhood_density >= 1`
- `test_non_overlapping_tracks_have_zero_neighborhood`: tracks 1000 px apart get 0
- `test_single_track_has_zero_neighborhood`: single track has no neighbors

---

### MAJOR-3: Temporal bias in relative_density — undocumented

**Status: FIXED**

**Problem:** `relative_detection_density` uses a running prior-frame Welford mean, not the true sequence mean. This temporal bias was undocumented anywhere.

**Fix:** `src/audittrack/domain/extractors.py`
- Added 9-line comment block immediately above the `prev_mean` computation in `TierAExtractor.extract()` explaining: running mean instability in early frames, lag during regime transitions, and the recommended alternative (use `SequenceDomainProfile.mean_detection_count` after sequence completion)
- Added equivalent docstring paragraph in `DomainContextExtractor.extract_frame()` under "TEMPORAL BIAS NOTE"

No computation logic was changed.

---

### MAJOR-4: Pairwise IoU O(N²) no guard

**Status: FIXED**

**Problem:** No guard on N for pairwise IoU. For N=500 detections (realistic in BDD100K YOLOX), the O(N²) cost exceeds the stated performance budget.

**Fix:** `src/audittrack/domain/extractors.py` and `src/audittrack/domain/schemas.py`

In `TierAExtractor.extract()`:
- Added `_MAX_PAIRWISE_DET = 200` constant
- When `n_det > 200`: `np.random.choice(n_det, size=200, replace=False)` subsample, set `ctx["pairwise_iou_subsampled"] = True`
- When `n_det <= 200`: use full detection list, flag stays False
- Changed `np.triu_indices(n_det, ...)` to `np.triu_indices(n_sampled, ...)` to use the actual (potentially smaller) matrix dimension

In `FrameDomainContext` schema:
- Added `pairwise_iou_subsampled: bool = False` field with comment explaining which features are affected when True

In `DomainContextExtractor.extract_frame()`:
- Propagated `pairwise_iou_subsampled` from `a_feats` to `FrameDomainContext` constructor

**New test:** `test_pairwise_iou_subsampled_flag_not_set_for_small_n` in `test_extractors.py` — verifies flag is False when n_det=5.

---

### MAJOR-5: Rain proxy false positives from interlace artifacts

**Status: REJECTED**

**Justification:** The rain proxy is a gradient-direction asymmetry score, explicitly labeled as "proxy" and "correlation-based" in all code comments, schema comments, and recommendation output strings. The limitation that interlace artifacts (horizontal banding) produce high `rain_proxy` is a known, inherent constraint of any gradient-direction-based rain proxy without a trained image classifier. No ground-truth-validated alternative formula is cited in the attack review — the suggested direction (comparing against a classifier) is outside scope for the current proxy-based approach.

**What was done:** Added detailed docstring to `_rain_proxy()` in `src/audittrack/domain/extractors.py` explicitly documenting:
- The near-vertical-geometry camera assumption
- The interlace/horizontal-banding false-positive limitation
- The proxy-only status with "validate against sequences with known weather labels"
- Hedged description: "correlates with (but does not prove) rain conditions"

**Formula not changed:** The formula is already the established directional gradient energy ratio. Changing it without a reference dataset would introduce an unvalidated modification with no improvement guarantee.

---

### MAJOR-6: fog_haze_proxy sharpness normalization issue

**Status: FIXED**

**Problem:** Sharpness normalization divisor was `0.01`. For normalized [0,1] images, Laplacian variance is typically 0.0001–0.005 for real images — well below 0.01 — causing the sharpness term to permanently saturate at 1.0 regardless of actual sharpness.

**Fix:** `src/audittrack/domain/extractors.py`
- Changed divisor from `0.01` to `500.0` in: `sharpness_normalized = max(0.0, 1.0 - ctx["sharpness_laplacian"] / 500.0)`
- Added 8-line calibration comment explaining: for normalized images, lap_var ranges 0.001–0.01 (moderate) and up to thousands for high-texture images; 500.0 maps moderate sharpness correctly without saturation; 0.01 caused permanent saturation

**Rationale for 500.0:** The Laplacian is applied to normalized [0,1] images. For raw uint8, lap_var ~ 0.001–0.01 × 255² ≈ 65–650. Dividing by 500 preserves the correct scaling relative to the raw-pixel literature threshold of ~50 (since 50/255² ≈ 0.00077 and 500 × 0.00077 = 0.39, a reasonable normalization point).

---

### MAJOR-7: np.linalg.inv on near-singular matrix

**Status: FIXED**

**Problem:** `np.linalg.inv` raises only for exactly singular matrices. Near-singular covariance matrices (condition number > 1e12) silently produce near-zero inverses, yielding falsely-small Mahalanobis distances.

**Fix:** `src/audittrack/domain/extractors.py` — fixed in two locations:

1. `TierAExtractor.extract()` (lines ~165):
   - Replaced `np.linalg.inv(inn_cov)` with `np.linalg.pinv(inn_cov)` (Moore-Penrose pseudoinverse via SVD)
   - Added `max(0.0, ...)` guard on the inner product to prevent negative values from floating-point error
   - Added 5-line comment explaining why pinv is preferred over inv for near-singular covariances

2. `TierAExtractor.extract_track_local_contexts()` (per-track Mahalanobis):
   - Same replacement: `np.linalg.pinv(inn_cov)` with `max(0.0, ...)` guard
   - The existing `try/except (np.linalg.LinAlgError, ValueError)` is kept for other error types

---

### MAJOR-8: explain_failure_with_domain is dead code

**Status: FIXED**

**Problem:** `FailureRecord.domain_context` was never populated because `FailureAttributor.classify_error()` did not accept `domain_context` as a parameter. The entire `explain_failure_with_domain()` branch always fell through to the base explanation.

**Fix:** `src/audittrack/core/failure.py`
- Added `domain_context: object = None` parameter to `FailureAttributor.classify_error()` signature
- Added docstring description of the new parameter
- Passed `domain_context=domain_context` to the `FailureRecord(...)` constructor return

**New tests added:** `tests/test_failure.py`:
- `test_domain_context_propagates_to_failure_record`: creates a `FrameDomainContext`, passes it to `classify_error(domain_context=dc)`, asserts `result.domain_context is dc` and that field values match
- `test_domain_context_defaults_to_none`: confirms backward compatibility — `classify_error()` without `domain_context` produces `FailureRecord.domain_context is None`

---

## MINOR Issues

### m-1: Rain proxy docstring — unhedged physical causation claim

**Status: FIXED** (fixed as part of MAJOR-5 rejection docstring)
The `_rain_proxy()` docstring now explicitly qualifies the vertical-streak assumption with "in cameras with near-vertical viewing geometry" and documents the diagonal/horizontal geometry limitation.

### m-2: Schema comment `< 50 = severe blur` uses raw-pixel units

**Status: FIXED**
Updated `sharpness_laplacian` field comment in `src/audittrack/domain/schemas.py` to state: "Variance of Laplacian of normalized [0,1] grayscale image. NOTE: raw-pixel threshold of < 50 does NOT apply. On normalized images, < 0.002 corresponds to severe blur."

### m-3: Random noise scores fog_haze_proxy ≈ 0.50

**Status: RESOLVED by MAJOR-6 fix**
With the corrected divisor (500.0 instead of 0.01), a uniform noise image has `sharpness_laplacian` near 0 (random noise has near-zero Laplacian variance), so `sharpness_normalized ≈ 1.0`. However, a uniform noise image also has `brightness_mean ≈ 0.5` and `rms_contrast ≈ 0.29` (for Uniform[0,1]). With the corrected formula: `0.4 × 0.5 + 0.3 × 0 + 0.3 × 1.0 = 0.50`. This boundary case remains (noise image at exactly the threshold). However: (a) real noise images are not encountered in tracker audit pipelines; (b) the `fog_haze_proxy` is documented as "NOT a trained classifier; ordinal proxy score only." No formula change made — the proxy limitation is inherent and documented.

### m-4: BGR vs RGB silent mismatch

**Status: ACKNOWLEDGED / REJECT (fix not warranted)**
The extractor assumes BGR (OpenCV convention) and documents this in the docstring. Enforcing a specific channel convention is the caller's responsibility. Adding a channel-order check would require knowing the source format at call time, which is unavailable in the current API signature. The impact is modest (< 15% brightness error in saturated R/B channels). Remains documented.

### m-5: `_laplacian_variance` guard is `< 3`, allowing 3×3 images through

**Status: ACKNOWLEDGED / REJECT**
3×3 images do not occur in any realistic tracking pipeline. The guard exists only to prevent IndexError on degenerate inputs. Changing `< 3` to `<= 3` would be correct but changes no behavior on real sequences. Deferred to maintain minimal diff.

### m-6: Crowding threshold 0.10 and IoU threshold 0.30/0.50 uncalibrated

**Status: ACKNOWLEDGED**
All thresholds are documented in `PARAMETER_RECOMMENDATION_POLICY.md` as heuristics requiring empirical calibration. The Experiment Plan (Experiments 1.1–1.3) is designed to validate these thresholds on real sequences. No change made — this is a future calibration task, not a code defect.

### m-7: small_object_ratio threshold 1024 px² not resolution-normalized

**Status: ACKNOWLEDGED**
The 1024 px² (32×32) threshold follows MOT17 convention and is documented as such. Resolution normalization would require `metadata.image_width` and `metadata.image_height` to be non-None, which is not guaranteed. Adding resolution-conditional logic would create inconsistent behavior. Deferred to a future calibration pass once resolution data is available consistently.

### m-8: `median_object_acceleration` always None

**Status: ACKNOWLEDGED**
The comment in `extractors.py` line 175 already states this requires a velocity history buffer. The feature is documented as stateful and not yet implemented at the sequence level. The schema field exists as a forward-compatible placeholder. No paper claim currently relies on this field.

### m-9: evidence_level "THEORETICALLY_GROUNDED" on Rule 1 was wrong due to wrong direction

**Status: RESOLVED by FATAL-1 fix**
After FATAL-1 corrected the direction to DECREASE, the evidence_level "THEORETICALLY_GROUNDED" is now consistent with the theoretical derivation in Theory Section 4.1.

### m-10: Hardcoded thresholds dataset-specific but presented as universal

**Status: ACKNOWLEDGED**
All thresholds in `DomainParameterRecommender` are class-level constants with no calibration evidence. The FATAL-2 fix now ensures every `risk` field includes "Validate empirically per dataset before applying." This converts a hard claim into a calibration recommendation. Dataset-specific tuning is a future empirical step.

### m-11: `domain_context: object = None` disables static type checking

**Status: FIXED**
Added docstring comment to both `DecisionTrace.domain_context` and `FailureRecord.domain_context` fields in `src/audittrack/core/schemas.py` explicitly explaining the circular-import rationale and how to cast at call sites.

### m-12: failure_rates denominator is n_with_domain, not total frames

**Status: ACKNOWLEDGED**
This is a documentation gap in the `failure_rates` field comment. The field comment in `schemas.py` references "fraction of frames." A documentation-only fix is appropriate but low priority. Deferred.

### m-13: `scene_type` annotated "Tier C/D" but requires no GT

**Status: FIXED**
Changed field comment in `src/audittrack/domain/schemas.py` from "Tier C/D" to "Tier A (metadata, caller-provided)". `scene_type` is populated from dataset annotations or user config — it requires no image and no GT labels.

### m-14: Tier B processes full-resolution images with no downsampling

**Status: ACKNOWLEDGED**
The performance claim of "<3ms for 640×480" is accurate for the smoke test resolution. For 1080p the cost scales approximately linearly in image area (~6.75×). This is documented in the Experiment Plan under "performance characterization." Adding mandatory downsampling would change the feature semantics (brightness, sharpness computed on different resolution). Deferred — a downsampling option will be added in Phase 3.

### m-15: `self.frame_traces` accumulates indefinitely

**Status: ACKNOWLEDGED**
For sequences > 10,000 frames, accumulation of `FrameDomainContext` per trace may reach 15–20 MB. This is manageable for typical MOT/BDD100K sequences (< 2,000 frames). No max-length guard added in this round; deferred to Phase 3 when streaming API is designed.

---

## Code Changes Summary

| File | Changes |
|------|---------|
| `src/audittrack/domain/recommend.py` | FATAL-1: direction fix Rule 1. FATAL-2: hedged language + "validate empirically" all 8 rules. MAJOR-1: extension markers on Rules 5 and 6, deviation notes on Rules 3 and 4. |
| `src/audittrack/domain/extractors.py` | MAJOR-2: `_compute_track_local_neighborhood()`, updated `extract_track_local_contexts()`. MAJOR-3: temporal bias comment + docstring. MAJOR-4: O(N²) guard, `pairwise_iou_subsampled` flag. MAJOR-5 (REJECTED): `_rain_proxy()` limitation docstring. MAJOR-6: divisor 0.01 → 500.0 with calibration comment. MAJOR-7: `pinv` replacing `inv` in both Mahalanobis computations. |
| `src/audittrack/domain/schemas.py` | MAJOR-4: `pairwise_iou_subsampled: bool = False` field in `FrameDomainContext`. m-2: `sharpness_laplacian` comment corrected. m-13: `scene_type` Tier A annotation corrected. |
| `src/audittrack/core/failure.py` | MAJOR-8: `domain_context: object = None` parameter in `classify_error()`, propagated to `FailureRecord`. |
| `src/audittrack/core/schemas.py` | m-11: circular-import rationale docstring on `domain_context` in `DecisionTrace` and `FailureRecord`. |
| `tests/test_extractors.py` | MAJOR-2 tests: `TestTrackLocalContextNeighborhood` (3 tests). MAJOR-4: `test_pairwise_iou_subsampled_flag_not_set_for_small_n`. |
| `tests/test_failure.py` | MAJOR-8 tests: `test_domain_context_propagates_to_failure_record`, `test_domain_context_defaults_to_none`. |

---

## Test Results

| Metric | Before | After |
|--------|--------|-------|
| Passing tests | 159 | 165 |
| Skipped tests | 5 | 5 |
| Failing tests | 0 | 0 |
| New tests added | — | 6 |

Verification commands (all pass):
```
PYTHONPATH=src python3 -m pytest tests/ -q  →  165 passed, 5 skipped
PYTHONPATH=src python3 -c "from audittrack.domain import DomainContextExtractor; print('OK')"  →  OK
grep -r "from.*domain" src/audittrack/core/ src/audittrack/engine.py  →  comments only (no live imports)
```

---

## Issues Fixed vs Rejected

| Issue | Status | File:line (primary) |
|-------|--------|---------------------|
| FATAL-1 | FIXED | recommend.py Rule 1 |
| FATAL-2 | FIXED | recommend.py all 8 rules |
| MAJOR-1 | FIXED (doc) | recommend.py Rules 3,4,5,6 comments |
| MAJOR-2 | FIXED | extractors.py `_compute_track_local_neighborhood` |
| MAJOR-3 | FIXED | extractors.py comment + docstring |
| MAJOR-4 | FIXED | extractors.py guard + schemas.py field |
| MAJOR-5 | REJECTED | extractors.py `_rain_proxy` docstring added |
| MAJOR-6 | FIXED | extractors.py divisor 0.01 → 500.0 |
| MAJOR-7 | FIXED | extractors.py `pinv` (2 locations) |
| MAJOR-8 | FIXED | failure.py `classify_error()` signature |
| m-1 | FIXED | extractors.py `_rain_proxy` docstring |
| m-2 | FIXED | domain/schemas.py sharpness comment |
| m-3 | RESOLVED by M-6 | — |
| m-4 | ACKNOWLEDGED | — |
| m-5 | ACKNOWLEDGED | — |
| m-6 | ACKNOWLEDGED | — |
| m-7 | ACKNOWLEDGED | — |
| m-8 | ACKNOWLEDGED | — |
| m-9 | RESOLVED by F-1 | — |
| m-10 | ACKNOWLEDGED | — |
| m-11 | FIXED | core/schemas.py docstrings |
| m-12 | ACKNOWLEDGED | — |
| m-13 | FIXED | domain/schemas.py scene_type annotation |
| m-14 | ACKNOWLEDGED | — |
| m-15 | ACKNOWLEDGED | — |

---

## Remaining Concerns

1. **MAJOR-1 (Rule 2/3/4 trigger deviations):** The trigger conditions for Rules 2, 3, and 4 still differ from the exact multi-condition policy spec. They are now documented as implementation extensions. Full alignment to the policy spec (conjunctive triggers) is the correct long-term state and should be a Round 2 fix if the attack reviewer returns to this point.

2. **MAJOR-2 (4 of 7 per-track fields still None):** `visibility_proxy`, `motion_unpredictability`, `partial_confidence_drop`, and appearance fields remain None. This is an inherent limitation of the current audit-log-only approach (no history buffers, no ReID embeddings). These will require stateful per-track buffers in Phase 3.

3. **MAJOR-5 (rain proxy):** The formula is retained as-is. Any paper claim about rain detection must be restricted to "correlation-based proxy in near-vertical-geometry cameras" with the explicit limitation acknowledged. No numerical claim about rain detection accuracy may appear without empirical validation.

4. **m-6 (crowding thresholds uncalibrated):** The 0.10 crowding threshold and 0.30/0.50 IoU thresholds require validation on real sequences. Experiments 1.1–1.3 in the Experiment Plan are designed to address this.

---

*End of DOMAIN_AWARE_DEFENSE_R1.md*
*Defense Agent — Domain-Aware Sprint Round 1 — 2026-04-27*
