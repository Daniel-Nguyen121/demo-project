# DOMAIN_AWARE_ATTACK_REVIEW_R1.md

**Reviewer:** Attack Reviewer (Adversarial — Domain-Aware Sprint, Round 1)
**Date:** 2026-04-27
**Scope:** Full domain-aware extension: schemas, extractors, analysis, recommender, explainer, patched core files, tests, reports, experiment plan
**Files reviewed:** All 11 implementation files, 3 test files, 3 report/plan files, 2 policy docs

---

## Summary Verdict (Read This First)

The implementation is structurally sound and passes its own test suite, but it has 2 FATAL issues, 8 MAJOR issues, and 11 MINOR issues. The two FATAL issues both concern the recommender: the implementation diverges substantially from its own governing policy document (PARAMETER_RECOMMENDATION_POLICY.md), and the trigger_condition strings violate the mandatory hedging-language contract. These must be fixed before any claim about "8 evidence-labeled recommendation rules" can appear in paper text. All FATAL and MAJOR issues are enumerated at the end of this document.

---

## Category 1: Overclaiming / Faithfulness

### 1.1 — MINOR — Rain proxy docstring implies physical causation

**File:** `extractors.py`, line 329–332 (docstring for `_rain_proxy`)

The docstring states: "Rain streaks are predominantly vertical, raising this ratio above 1.5." This asserts a physical mechanism (rain causes vertical streaks causes high ratio) without any caveat that the connection between this ratio and actual rain is untested on real data. The method comment at line 332 says "ratio > 1.5 suggests rain" — this is hedged — but the docstring sentence is stated as a fact.

Rain streaks come from camera exposure interaction with droplet velocity vectors; in most surveillance camera orientations the streaks are indeed roughly vertical, but in side-mounted dashcam video they are diagonal or horizontal, and the ratio would give the opposite signal. No validation against a real rainy dataset exists anywhere in the report or experiment plan.

**Specific fix needed:** The docstring sentence "Rain streaks are predominantly vertical" must be qualified with "in cameras with near-vertical viewing geometry." The comment at line 332 uses "suggests" (correctly), but the docstring uses unhedged factual assertion.

---

### 1.2 — MINOR — `sharpness_laplacian` comment conflates normalized and raw-pixel units

**File:** `schemas.py`, line 323

The comment states: `"# Tier B | Illumination | DETECTION_MISS (blur -> conf drop) | Feature 3.4 | Variance of Laplacian of grayscale image. < 50 = severe blur."`

However, `extractors.py` lines 315–326 compute the Laplacian on the **normalized** `gray_norm` (values in [0, 1]), not on the raw [0, 255] pixel array. The threshold `< 50` (from PARAMETER_RECOMMENDATION_POLICY.md Rule 3, sub-condition 3B) is taken from literature that computes Laplacian variance on raw uint8 images. On normalized images the same threshold would be `< 50/255^2 ≈ 0.00077`. The implementation uses its own threshold of `LOW_SHARPNESS_THRESHOLD = 0.002` in `recommend.py` line 32, which is a different number than what the schema comment documents, and no justification for 0.002 vs. 0.00077 is given.

A reader comparing the schema comment ("< 50 = severe blur") against the recommender threshold (0.002) cannot reconcile them without understanding the normalization difference. This is a documentation inconsistency that will confuse any reviewer reading the paper supplemental.

---

### 1.3 — MINOR — fog_haze_proxy formula has a permanent "sharpness" component that saturates at 1.0

**File:** `extractors.py`, lines 293–299

```python
sharpness_normalized = max(0.0, 1.0 - ctx["sharpness_laplacian"] / 0.01)
fog_score = (
    0.4 * ctx["brightness_mean"] +
    0.3 * max(0.0, 0.05 - ctx["rms_contrast"]) / 0.05 +
    0.3 * sharpness_normalized
)
```

The sharpness term `1.0 - sharpness_laplacian / 0.01` will equal 1.0 whenever `sharpness_laplacian <= 0`. A **uniform random noise image** has near-zero Laplacian variance (because pixel-to-pixel differences cancel across the stencil at fine scale), so `sharpness_normalized ≈ 1.0`. Combined with a high brightness_mean from the noise image (expected ~0.5 for uniform [0,255] noise), a **random noise image scores fog_haze_proxy ≈ 0.4×0.5 + 0.0 + 0.3×1.0 = 0.50**, which is exactly at the HIGH_FOG_THRESHOLD trigger. This means fog recommendations can fire on degraded-but-not-foggy noisy frames, which is a false alarm that could corrupt the recommendation output on corrupted-sensor footage.

---

## Category 2: Implementation Correctness

### 2.1 — MAJOR — Rain proxy is not physically motivated and saturates incorrectly on structured images

**File:** `extractors.py`, lines 328–342

```python
def _rain_proxy(self, gray: np.ndarray) -> float:
    vert = np.diff(gray, axis=0)
    horiz = np.diff(gray, axis=1)
    v_energy = float(np.mean(vert**2)) + 1e-9
    h_energy = float(np.mean(horiz**2)) + 1e-9
    ratio = v_energy / h_energy
    return float(min(1.0, max(0.0, (ratio - 1.0) / 2.0)))
```

**Problem A — Wrong direction on real rain:** Rain streaks appear as high-frequency vertical structure in the image gradient, which means vertical edges are stronger (high `vert` values). `np.diff(gray, axis=0)` computes row-to-row differences, which corresponds to vertical intensity change, so `v_energy` captures vertical gradients. A high ratio `v_energy/h_energy` means vertical gradients dominate. On a camera looking forward (road scene), rain streaks falling toward the camera are nearly vertical and do produce high vertical gradients — this part is directionally plausible.

**Problem B — Score on random noise:** On uniform random noise `gray ~ Uniform(0,1)`, both `v_energy` and `h_energy` approach the same value (expected squared difference of adjacent iid uniforms = 1/6). The ratio approaches 1.0, giving a rain_proxy of 0.0. This is correct for noise, but it means the feature cannot distinguish noise from a true low-rain image — the feature has zero discriminability between these two states.

**Problem C — Score on a horizontal-stripe image (structured non-rain):** A horizontal-stripe image (alternating black-white rows) produces very high `v_energy` (large row-to-row differences) and nearly zero `h_energy` (same pixel within a row). The ratio → ∞, clamped to 1.0. This image scores `rain_proxy = 1.0` despite containing no rain. An interlaced video artifact or a horizontally banded image produces maximum rain score.

**Problem D — No empirical calibration:** There is no dataset evidence or published formula referenced. The 1.5 ratio threshold and the normalization `(ratio - 1.0) / 2.0` are arbitrary. The Experiment Plan (Exp 2.4) tests this only on synthetic vertical stripes, which by construction produce the expected answer — it cannot detect the false-positive failure mode on real structured images.

**Impact:** If rule 7 in the recommender (which uses `fog_haze_proxy`, not `rain_proxy` directly) or any downstream analysis uses `rain_proxy` as a signal, the feature is unreliable. Any paper claim about "rain detection from audit log" is unsupported.

---

### 2.2 — MAJOR — fog_haze_proxy uses non-standard formula with no dark-channel mean

**File:** `extractors.py`, lines 292–299

The literature on fog/haze detection (He et al., 2009 — "Single Image Haze Removal Using Dark Channel Prior") uses the **dark channel** of a color image as the primary fog proxy: fog lifts the minimum intensity in local patches. The implementation uses a composite of brightness_mean (high for fog) + low contrast + low sharpness.

This formula has the following specific flaw: **it cannot distinguish fog from a well-lit, uniform scene**. A clean sky image or a solid white wall scores very high on all three sub-components. The schema comment (line 325–328) says "NOT a trained classifier; ordinal proxy score only" — this is an adequate disclaimer for the docstring — but the formula is presented in the recommendation output with "evidence_level: HEURISTIC" for Rule 6 in recommend.py. The PARAMETER_RECOMMENDATION_POLICY.md calls Rule 6 (fog → disable CMC) "HEURISTIC" with confidence 0.45, which is appropriately low. However, the formula's response to non-fog stimuli is never discussed in any document.

**Specific quantitative concern:** The sharpness normalization divisor `0.01` (line 293) is not calibrated. For a normalized image, the Laplacian variance on a moderately sharp image at 1080p is approximately 0.001–0.005 (estimated from the smoke test context, where 640x480 random noise was used). The divisor 0.01 means that essentially any image with `sharpness_laplacian < 0.01` contributes 1.0 to the fog score. Since the Laplacian of a normalized image is typically << 0.01, this term almost always saturates to 1.0, making the 0.3 weight on sharpness permanently maxed out regardless of scene content.

**Dark channel alternative:** Per He et al. 2009, the correct fog proxy is: `fog_proxy = mean(min_channel(patch))` across the image. This is implementable in pure NumPy with `gray.min()` over local windows. The current formula has no grounding in this or any other published fog detection approach.

---

### 2.3 — MAJOR — Pairwise IoU is O(N^2) with no guard, computed on EVERY frame

**File:** `extractors.py`, lines 75–103

```python
if n_det >= 2:
    from ..utils.iou import iou_batch
    bboxes = np.array([d.bbox for d in detections], dtype=np.float64)
    iou_mat = iou_batch(bboxes, bboxes)
```

`iou_batch(bboxes, bboxes)` produces an `(N, N)` matrix. For N=100 detections:
- Matrix size: 100×100 = 10,000 float64 elements = 80 KB (acceptable for memory)
- But `iou_batch` must compute 10,000 IoU values per frame

For N=500 (not unusual in a crowded BDD100K scene with a YOLOX detector at low threshold), the matrix is 250,000 elements and the IoU computation is 250,000 pairs. At ~50 ns per IoU calculation, that is ~12.5 ms per frame for IoU alone — above the 5 ms per-feature budget stated in the TierB docstring. The entire audit overhead budget claimed in the experiment plan is implicitly assumed to be <5% of tracker time.

**No guard exists.** There is no `if n_det > MAX_DET_FOR_PAIRWISE: sample_or_skip` logic. The Implementation Log claims "< 3ms per frame for 640x480 image" for Tier B features, but says nothing about the O(N²) Tier A pairwise IoU cost. The Experiment Plan's smoke test used only 3–15 detections, which would never expose this.

**Impact for claims:** Any paper claim about "negligible overhead" must be accompanied by this O(N²) cost disclosure. The cost is not negligible for crowded scenes.

---

### 2.4 — MINOR — Luminosity formula applies BGR order but docstring says "assume BGR ordering"

**File:** `extractors.py`, lines 262–267

```python
gray = (
    0.114 * image[:, :, 0].astype(np.float64) +
    0.587 * image[:, :, 1].astype(np.float64) +
    0.299 * image[:, :, 2].astype(np.float64)
)
```

The standard luminosity weights are: `0.299*R + 0.587*G + 0.114*B`. For a BGR image (OpenCV convention): channel 0 = B, channel 1 = G, channel 2 = R. The code assigns 0.114 to channel 0 (B) and 0.299 to channel 2 (R) — this is **correct** for BGR. However, the docstring says "assume BGR ordering" but many PyTorch-based detectors output RGB images. If the caller passes an RGB image, the formula applies R weight 0.114 and B weight 0.299 — swapping the R and B weights — producing a brightness_mean that is slightly off but not dramatically wrong (because G dominates anyway with 0.587). The error is only ~15% for saturated R/B channels. This is not fatal but means the feature is silently incorrect for RGB inputs with no error raised.

---

### 2.5 — MAJOR — Mahalanobis distance computation does not handle singular innovation covariance

**File:** `extractors.py`, lines 158–168

```python
try:
    inn = np.asarray(t.innovation, dtype=float)
    inn_cov = np.asarray(t.innovation_covariance, dtype=float)
    innovations.append(float(np.linalg.norm(inn)))
    mahal = float(np.sqrt(inn @ np.linalg.inv(inn_cov) @ inn))
    mahal_dists.append(mahal)
except (np.linalg.LinAlgError, ValueError):
    pass
```

`np.linalg.inv` raises `LinAlgError` only for exactly singular matrices. A near-singular covariance matrix (condition number > 1e12) will silently produce numerically garbage Mahalanobis values without raising. In early tracking frames where the Kalman filter has high uncertainty, the innovation covariance S can be very large (near-diagonal) but not exactly singular. After many frames without a match, S grows unboundedly in some SORT variants. In those cases, `np.linalg.inv(inn_cov)` succeeds but yields a near-zero inverse, producing Mahalanobis distances near 0.0 — falsely indicating perfect prediction — when the opposite is true.

The correct implementation should use `np.linalg.lstsq` or `scipy.linalg.solve` for numerical stability, or at minimum add a condition-number check. The bare `try/except LinAlgError` does not catch near-singular cases.

**This also applies to** `extract_track_local_contexts` at lines 222–229, same pattern.

---

### 2.6 — MINOR — `_laplacian_variance` boundary: behavior on exactly 3×3 image

**File:** `extractors.py`, lines 315–326

```python
if gray.shape[0] < 3 or gray.shape[1] < 3:
    return 0.0
lap = (
    -4.0 * gray[1:-1, 1:-1]
    + gray[:-2, 1:-1]
    + gray[2:, 1:-1]
    + gray[1:-1, :-2]
    + gray[1:-1, 2:]
)
return float(np.var(lap))
```

For a 3×3 image, `gray[1:-1, 1:-1]` is a 1×1 array (single center pixel). `np.var` of a single value returns 0.0. This means a 3×3 image always returns 0.0, which is classified as "severe blur" by the threshold. Edge case — real images are never 3×3 — but the guard says `< 3` not `<= 3`. A 3×3 image silently returns a physically meaningless value rather than being excluded.

---

## Category 3: Feature Validity

### 3.1 — MAJOR — `crowding_score` uses IoU but schema says threshold 0.3; implementation has no threshold

**File:** `extractors.py`, line 83; `schemas.py`, line 239–243; `extractors.py`, lines 93–94

The schema field comment for `crowding_score` states: "Values > 0.1 indicate elevated crowding risk (Theory 1.2.1)." The `occlusion_iou_ratio_03` feature uses threshold 0.3. These thresholds are not calibrated against any dataset.

The schema comment at line 289 states: "# Fraction of detection pairs with IoU > 0.3 (moderate overlap proxy)." No publication or empirical study is cited that establishes 0.3 as a "moderate overlap" threshold vs. 0.5 as "strong overlap" for this specific use case (crowding in pedestrian tracking). The PARAMETER_RECOMMENDATION_POLICY.md uses 0.10 for crowding_score and 0.30 for the backfire zone — both are stated as coming from "Theory Section 1.2.1" — but this is an internal theory document, not a published result.

**Specific risk:** If the paper claims "crowding_score > 0.10 predicts elevated IDSW," the 0.10 threshold must be supported by actual data. The smoke test observed `mean_crowding_score = 0.00665` on synthetic random bboxes, which is nowhere near 0.10. The experiment plan acknowledges this but calls it a "lower bound." A reviewer will ask: what does the threshold look like on MOT17 or BDD100K? This remains entirely unvalidated.

---

### 3.2 — MAJOR — `relative_detection_density` has systematic temporal bias undocumented anywhere

**File:** `extractors.py`, lines 66–72

```python
prev_mean = self._mean if self._n > 0 else None
current_mean = self._update_mean(n_det)
if self._n > 1 and prev_mean is not None and prev_mean > 0:
    ctx["relative_detection_density"] = n_det / prev_mean
else:
    ctx["relative_detection_density"] = None
```

The Welford mean is a **running (online) mean**, not the true sequence mean. At frame 2, `prev_mean` equals the frame-1 count. At frame 100, `prev_mean` is the mean of frames 1–99. The feature is dividing the current frame's count by the prior-frames mean, which means:

- **Early frames:** The running mean stabilizes slowly (high variance). Frames 2–10 compare to a noisy estimate of the sequence mean.
- **Late frames:** The running mean is stable. Frame 200 compares to the mean of frames 1–199.
- **Non-stationarity:** If the sequence has a density transition (e.g., first half sparse, second half dense), the running mean lags the true current regime. The relative density feature then reflects not the current relative density but the ratio of current density to a lagged cross-regime mean.

**Not documented anywhere.** Schema comment says "STATEFUL: requires Welford running mean maintained by TierAExtractor" but says nothing about the bias. The field name says "relative" but the denominator is not the sequence mean — it is the mean up to the previous frame. A reader or downstream experiment that treats this as "current_count / sequence_mean" will draw incorrect conclusions.

The experiment plan test (`test_relative_density_second_frame`) tests only 2 frames, which validates the formula mechanically but does not reveal the bias.

---

### 3.3 — MINOR — `small_object_ratio` threshold 1024 px² is not appropriate for all resolutions

**File:** `extractors.py`, line 142; `schemas.py`, line 403

The code: `ctx["small_object_ratio"] = float(np.mean(areas < 1024.0))`

The comment says: "# MOT convention" — but the 1024 px² (32×32) threshold is taken from MOT17, which uses 1920×1080 resolution. At that resolution, 1024 px² represents an object that occupies 0.049% of the frame area. For a 640×480 sequence (307,200 pixels total), the same pixel count represents 0.33% of frame area — 6.75× more prominent. The threshold is not resolution-normalized.

If `DomainMetadata.image_width` and `image_height` are available (used for `object_density`), then the small-object threshold should be fraction-of-image-area, not absolute pixel count. The current implementation ignores resolution even when resolution data is available.

**Impact:** On 640×480 sequences, the `small_object_ratio` will be lower than expected, leading to under-triggering of small-object failure warnings. On 4K sequences, the opposite.

---

### 3.4 — MAJOR — `TrackLocalContext.local_neighborhood_density` is declared but NEVER computed

**File:** `extractors.py`, lines 196–231; `schemas.py`, lines 137–140

The schema field `local_neighborhood_density` is documented as: "Count of detections within radius_px of this track's center. High value -> elevated APPEARANCE_AMBIGUITY and OCCLUSION risk."

In `extract_track_local_contexts`, the code comments: "# local_neighborhood_density: detections within 2x bbox size of track center" — but then never assigns `tlc.local_neighborhood_density`. The field is always `None`. The Tester Agent's report notes this as a gap ("covered in schema but not computed"). The feature is named in the schema, described in detail, and linked to failure categories — but is a dead field.

**Impact on claims:** Any claim that the system computes "per-track neighborhood density" is false. This is a schema hallucination: the field exists and is documented but has zero implementation. If cited in a paper ("we compute per-track local density to detect occlusion risk"), this is incorrect.

Similarly, `TrackLocalContext.visibility_proxy` and `TrackLocalContext.motion_unpredictability` and `TrackLocalContext.partial_confidence_drop` are all always `None` (explicitly set in code). Four of the seven per-track context fields are permanently None.

---

### 3.5 — MINOR — `median_object_acceleration` always None; documented feature with zero implementation

**File:** `extractors.py`, line 176; `schemas.py`, lines 354–356

```python
ctx["median_object_acceleration"] = None
```

The comment in extractors.py says: "# median_object_acceleration requires previous-frame speed; set None (stateful, done at sequence level)." But there is no sequence-level computation of this either. The feature is fully documented in the schema as a real feature but is never computed anywhere. `TierAExtractor` has no velocity_history buffer mentioned, and `DomainConditionedAnalyzer.compute_sequence_profile` at line 172 simply calls `_safe_mean(accels)` on a list that will always be all-None.

---

## Category 4: Test Coverage Gaps

### 4.1 — MAJOR — Six of eight recommender rules are entirely untested; five are untestable because they cannot be broken without test coverage

**From DOMAIN_AWARE_TEST_REPORT.md Section 4:**

Rules 3, 4, 5, 6, 7, 8 are untested. The Tester Agent correctly identifies this but marks it HIGH priority without blocking progress. The consequence is specific and serious:

- **Rule 3 (low brightness → reduce confidence_threshold):** The implementation fires on `mean_brightness_mean < 0.20` with `evidence_level="EMPIRICALLY_SUPPORTED"`. The PARAMETER_RECOMMENDATION_POLICY.md Rule 2 specifies this should fire on `mean_detection_confidence < 0.50` AND illumination evidence — a two-condition trigger. The implementation at `recommend.py` line 114 uses **only brightness**, not the conjunction. This deviation from the policy is undetected because Rule 3 is untested. The current implementation will fire on any dark scene regardless of whether the detector is also underconfident — a false recommendation in dark scenes with high-confidence detectors.

- **Rule 4 (low sharpness → reduce appearance_weight):** Implementation at line 136 fires on `mean_sharpness_laplacian < 0.002`. Policy Rule 3 specifies three sub-conditions (3A brightness, 3B sharpness, 3C appearance discriminability). Only 3B is implemented. The current code fires on blur alone without checking brightness or discriminability. Untested.

- **Rule 5 (high speed std → widen Mahalanobis gate):** Implementation at line 159 fires on `std_median_object_speed > 8.0`. This is not in the policy document at all — the policy has no Rule 5 equivalent for Mahalanobis gate. The implementation adds a rule not in the policy spec. Untested.

- **Rule 6 (fog → disable CMC):** Implementation fires on `mean_fog_haze_proxy > 0.5`. Policy Rule 6 (which the policy calls "two_stage_matching") does not mention fog at all. There is a naming mismatch between the 8 rules in recommend.py and the 6 rules in PARAMETER_RECOMMENDATION_POLICY.md.

- **Rules 7 and 8 (low_confidence_ratio → two_stage_matching; high flow → CMC):** These correspond to Policy Rules 6 and 5 respectively, but the numbering is shifted. Untested.

**The critical problem:** Because none of these rules are tested, the systematic mismatch between the implementation and its governing policy document is invisible. A paper that cites "8 rules from PARAMETER_RECOMMENDATION_POLICY.md" when the implementation implements a different set of rules is scientifically inaccurate.

---

### 4.2 — MAJOR — `explain_failure_with_domain` reads `domain_context` from `FailureRecord` which is never populated by the engine

**File:** `explainer.py`, lines 94–113

```python
def explain_failure_with_domain(self, record: FailureRecord) -> str:
    base_text = self._base.explain_failure(record)
    dc = getattr(record, "domain_context", None)
    if dc is None:
        return base_text
    ...
```

`FailureRecord.domain_context` exists as a schema field (core/schemas.py line 261). But nowhere in the engine, analysis, or any pipeline code is `FailureRecord.domain_context` ever set to a non-None value. The engine produces `DecisionTrace.domain_context` but never propagates it to `FailureRecord`. The `DomainConditionedAnalyzer` reads `DecisionTrace.domain_context` but does not set `FailureRecord.domain_context`.

**Consequence:** `explain_failure_with_domain` will always fall back to `return base_text` (the non-domain explanation) because `dc is None` will always be True in any realistic usage. The entire domain-enriched failure explanation branch is dead code that cannot be reached via the normal API. It is also entirely untested (as noted by the Tester Agent).

This is confirmed by the test report: "`explain_failure_with_domain` is entirely untested."

---

### 4.3 — MINOR — Smoke test crowding_score = 0.0 throughout is likely a smoke screen

**File:** `DOMAIN_AWARE_EXPERIMENT_PLAN.md`, Experiment 0 results; `DOMAIN_AWARE_IMPLEMENTATION_LOG.md`

The smoke test reports `mean_crowding_score = 0.00665` over 200 frames with 3–15 detections per frame. The smoke test generates bboxes as `random_bbox_in_scene(1920, 1080, scale_range=(0.01, 0.15))` — random placement across a 1920×1080 image. With 15 detections in a 1920×1080 image, the expected probability that any two random 0.01–0.15 scale bboxes overlap is very low. So `crowding_score ≈ 0` is expected — but this means the smoke test **never exercises the pairwise IoU computation in any meaningful way**. The crowding_score, iou_max, and all pairwise features are effectively constant at 0 throughout Experiment 0.

The smoke test passes but does not validate the crowding features at all. Only Experiment 1 (Exp 1.1) is designed to test crowding, and it is listed as "READY" but not marked as run.

---

## Category 5: Recommendation Policy Validity

### 5.1 — FATAL — Recommender implementation systematically deviates from PARAMETER_RECOMMENDATION_POLICY.md

**File:** `recommend.py` vs. `PARAMETER_RECOMMENDATION_POLICY.md`

The policy document specifies **6 rules** labeled Rule 1–6. The implementation has **8 rules** labeled Rule 1–8. The mapping is broken:

| Policy Rule | Policy Parameter | Impl Rule | Impl Parameter | Match? |
|---|---|---|---|---|
| Rule 1 | `iou_threshold` | Rule 1 | `iou_threshold` | PARTIAL — trigger differs |
| Rule 2 | `confidence_threshold` | Rule 3 | `confidence_threshold` | TRIGGER MISMATCH |
| Rule 3 | `appearance_weight` | Rule 4 | `appearance_weight` | PARTIAL — sub-conditions differ |
| Rule 4 | `max_age` (two directions) | Rule 2 | `max_age` | SEVERELY SIMPLIFIED |
| Rule 5 | `cmc_activation` (enable) | Rule 8 | `cmc_activation` | PARTIAL |
| Rule 6 | `two_stage_matching` | Rule 7 | `two_stage_matching` | PARTIAL |
| (none) | — | Rule 5 | `mahalanobis_gate` | NOT IN POLICY |
| (none) | — | Rule 6 | `cmc_activation` (disable) | NOT IN POLICY (as rule 6) |

**Specific critical deviations:**

**Policy Rule 1 (iou_threshold):** Policy says DECREASE by 0.10; implementation says "increase by 0.05-0.10" in `suggested_value` (`recommend.py` line 74). The **direction is opposite**. Policy (Section on Rule 1) says "DECREASE (loosen the gate)"; implementation string says "increase by 0.05-0.10". Increasing the IoU threshold *tightens* the gate (admits fewer candidates), which is the opposite of what the policy prescribes for crowded scenes. This is a FATAL direction error.

**Policy Rule 2 (confidence_threshold):** Policy trigger requires BOTH `mean_detection_confidence < 0.50` AND illumination evidence. Implementation trigger (Rule 3 in recommend.py) fires on `mean_brightness_mean < 0.20` alone, ignoring `mean_detection_confidence` entirely.

**Policy Rule 4 (max_age):** Policy specifies two sub-directions (increase for long occlusions, decrease for dynamic scenes). Implementation Rule 2 fires only on crowding_score > 0.10 and says "decrease by 1-3 frames" — no increase direction, no occlusion streak trigger. The entire increase-direction logic is absent.

**Policy Rule 3 (appearance_weight):** Policy specifies three sub-conditions (3A: brightness, 3B: sharpness, 3C: discriminability). Implementation Rule 4 fires on sharpness alone.

---

### 5.2 — FATAL — trigger_condition strings in all 8 recommendations violate the mandatory hedging contract

**File:** `recommend.py`, lines 76–85, 98–108, etc.; `PARAMETER_RECOMMENDATION_POLICY.md` Section "Implementation Contracts" item 4

The policy contract states:
> "The `trigger_condition` string in every `ParameterRecommendation` must use hedged language: 'correlates with', 'suggests', 'may indicate'. Never 'causes', 'proves', 'guarantees'."

All 8 trigger_condition strings in the implementation use factual declarative language, not hedged language. Examples:
- Rule 1 (line 76): `f"mean_detection_count={...} > {self.HIGH_DENSITY_THRESHOLD}"` — no hedging
- Rule 3 (line 120): `f"mean_brightness_mean={...} < {self.DARK_BRIGHTNESS_THRESHOLD} (nighttime/dark scene)"` — asserts this IS a nighttime/dark scene, not that it suggests one
- Rule 8 (line 233): `f"mean_global_optical_flow_magnitude=... > ... (moving camera)"` — asserts this IS a moving camera

The contract requires strings like: "mean_detection_count=40.1 > 30 suggests elevated threshold_mismatch risk (correlation-based)." The implementation omits all hedging language from every trigger_condition string. This directly violates RULE.md Rule 4 and the policy contract.

The policy contract also states:
> "The `risk` field of every recommendation must include the phrase 'Domain-conditioned recommendation; validate empirically per dataset.'"

Checking each rule's `risk` field:
- Rule 1 risk: "May increase fragmentation..." — does NOT contain "validate empirically"
- Rule 2 risk: "Shorter max_age increases fragmentation..." — does NOT contain "validate empirically"
- Rules 3–8: all missing "validate empirically per dataset"

This phrase is contractually required in every risk field and is absent from all 8 rules.

---

### 5.3 — MINOR — evidence_level values are set by the Coder Agent without independent verification against DOMAIN_AWARE_THEORY.md

**File:** `recommend.py`, all 8 rules

Rule 1 sets `evidence_level="THEORETICALLY_GROUNDED"` but also says `suggested_value="increase by 0.05-0.10"` which contradicts the direction in the theory document. This means an "THEORETICALLY_GROUNDED" label is attached to a recommendation whose direction is wrong — making the "THEORETICALLY_GROUNDED" label itself incorrect. The evidence_level can only be verified correct after the trigger condition and direction are both correct.

The policy document explicitly warns: "The magnitude is approximate/heuristic even when the direction is grounded." If the direction is wrong, the evidence level is misleading.

---

### 5.4 — MINOR — Hardcoded thresholds are dataset-specific but presented as universal

**File:** `recommend.py`, lines 27–43

```python
HIGH_DENSITY_THRESHOLD: int = 30
DARK_BRIGHTNESS_THRESHOLD: float = 0.20
LOW_SHARPNESS_THRESHOLD: float = 0.002
HIGH_FOG_THRESHOLD: float = 0.5
HIGH_SPEED_THRESHOLD: float = 15.0
HIGH_STD_SPEED_THRESHOLD: float = 8.0
HIGH_LOW_CONF_RATIO: float = 0.20
HIGH_FLOW_THRESHOLD: float = 5.0
```

These 8 thresholds are class-level constants with no dataset-conditioning. HIGH_DENSITY_THRESHOLD=30 was presumably chosen for pedestrian tracking sequences (MOT17 range 5–100 pedestrians/frame), but for vehicle tracking sequences (BDD100K highway, often <10 vehicles/frame) this threshold would never trigger. The smoke test observed `mean_detection_count = 8.625`, well below 30. None of these values have a calibration procedure or dataset-specific range documentation.

The PARAMETER_RECOMMENDATION_POLICY.md does not specify any of these threshold values either — it states trigger conditions in terms of the features but leaves threshold selection to "empirical calibration per dataset." The implementation picks arbitrary values without any calibration evidence.

---

## Category 6: Schema Design

### 6.1 — MAJOR — `DomainMetadata` has `source_domain` / `target_domain` nowhere in the schema but the prompt implies UDA tracking

The category 6 prompt asks about `source_domain` and `target_domain` fields. These fields do **not exist** in `DomainMetadata` as implemented (`schemas.py` lines 88–115). The prompt may refer to the architecture design doc rather than the final schema. This apparent discrepancy is not an implementation bug — the Coder Agent correctly omitted fields that were not in the finalized spec — but it reveals that the schema review prompt was written against a different version of the schema than what was implemented. The Attack Reviewer notes this for fidelity: the implemented schema does not contain UDA-implying fields, so this specific concern from the category prompt is resolved by absence.

---

### 6.2 — MINOR — `domain_context: object = None` in DecisionTrace and FailureRecord is poor type practice

**File:** `core/schemas.py`, lines 241 and 261

```python
domain_context: object = None  # FrameDomainContext or None
```

Using `object` as a type annotation disables all static analysis. `mypy`, `pyright`, and IDE tools will not catch:
- Passing a `SequenceDomainProfile` where a `FrameDomainContext` is expected
- Accessing `.detection_count` on a `None` value (would catch at runtime but not statically)
- Passing any arbitrary object as `domain_context`

The implementation log acknowledges this is intentional to avoid circular imports. The correct pattern is `Optional["FrameDomainContext"]` with a TYPE_CHECKING guard, or a Protocol. The current `object` annotation is a necessary architectural concession — **but it is not documented as such**. Any contributor who reads the schema sees `object` and may think this is intentionally an open "any object" slot, not a typed slot with a circular-import workaround. This should be documented explicitly in the field comment.

---

### 6.3 — MINOR — `SequenceDomainProfile.failure_rates: Optional[Dict] = None` has unspecified Dict schema

**File:** `schemas.py`, lines 557–559

```python
failure_rates: Optional[Dict[str, float]] = None
```

The type annotation says `Dict[str, float]`. The actual implementation in `analysis.py` line 131 builds this dict as `{c: cause_counts.get(c, 0) / n_with_domain for c in FAILURE_CAUSES}`, which correctly produces `Dict[str, float]`. However, the schema comment says "fail_cause keys match FAILURE_CAUSES list from core/schemas.py" but the annotation is `Dict` (untyped) not `Dict[str, float]`. The source says `Optional[Dict[str, float]]` which is typed but `Dict` is actually `Dict[Any, Any]` in Python without parameterization in older typing versions.

**Minor issue:** the full type annotation (`Optional[Dict[str, float]]`) is correct but the comment "Per-category failure rates: Dict[failure_cause -> fraction of frames]" should clarify that it's a fraction per-domain-frame (denominator = n_with_domain), not per-total-frame. This affects interpretation: if 50/200 frames have domain context, `failure_rates["detection_miss"] = 0.10` means 10% of domain-context frames had a detection_miss failure, not 10% of all frames. This distinction is nowhere documented.

---

### 6.4 — MINOR — `DomainMetadata.scene_type` field tier annotation is wrong

**File:** `schemas.py`, line 107

```python
scene_type: Optional[SceneType] = None      # Tier C/D | N/A | CMC recommendation trigger
```

The comment says "Tier C/D" — requiring GT annotations or GT+image. But `scene_type` is set by the user from dataset annotations (e.g., BDD100K `scene` field) or configuration, not from GT object annotations. It requires no image and no GT object labels — it should be "Tier A" (metadata, caller-provided). This is a documentation error that could confuse readers into thinking CMC recommendations (Rule 5/8) require GT labels.

---

## Category 7: Scalability / Performance

### 7.1 — MAJOR — Tier B processes full-resolution images with no downsampling except in optical flow

**File:** `extractors.py`, lines 261–299 (grayscale conversion and all feature computation)

The grayscale conversion at lines 262–267 and all subsequent feature computations (brightness, contrast, sharpness, rain proxy, fog proxy) operate on the **full-resolution input image**. For a 1080p image (1920×1080×3 = ~6.2 MB for uint8), the float64 conversion at line 263 produces a 1920×1080 float64 array = ~15.7 MB. The Laplacian stencil at lines 319–326 then creates another `(1918×1078)` intermediate array.

Only the optical flow (lines 344–372) applies downsampling (`step = 4`). All other Tier B features use the full resolution. The Implementation Log claims "<3ms per frame for 640×480 image" — but 1080p is 6.75× more pixels than 640×480, which would extrapolate to ~20ms just for the grayscale conversion, before any feature computation. This claim does not hold at 1080p.

**No mention of this anywhere** in the performance analysis, experiment plan, or implementation log. The smoke test only runs Tier A (no images), so this was never benchmarked.

---

### 7.2 — MINOR — No memory accounting for accumulated domain contexts per sequence

**File:** `engine.py`, lines 66, 175–176

```python
self.frame_traces: List[DecisionTrace] = []
...
self.frame_traces.append(trace)
```

Each `DecisionTrace` now contains a `FrameDomainContext` with 50+ float fields plus a `List[TrackLocalContext]` of N tracks (each with ~7 float fields). For a 1000-frame sequence with 20 tracks/frame:
- Per-frame FrameDomainContext: ~50 float fields = ~400 bytes
- Per-frame TrackLocalContext list: 20 tracks × 7 fields × 8 bytes = ~1.1 KB
- Total per sequence: ~1.5 KB × 1000 frames = ~1.5 MB

This is manageable for 1000 frames but for a 10,000-frame BDD100K sequence (some BDD100K sequences are very long) it reaches ~15 MB for domain context alone, plus the DecisionTrace fields. No documentation warns about this accumulation, and `self.frame_traces` has no max-length guard.

---

## Final Issue Lists

### FATAL Issues (Must Fix Before Any Paper Claim About These Components)

**FATAL-1 (Category 5.1):** The `iou_threshold` recommendation (Rule 1) has the **wrong direction**: implementation says "increase by 0.05-0.10" but PARAMETER_RECOMMENDATION_POLICY.md Section Rule 1 specifies "DECREASE by 0.10 (loosen the gate)." Increasing the IoU threshold tightens the gate — this is the opposite of the intended recommendation and directly contradicts the theoretical justification. Any experiment or paper claim about this rule cites the wrong behavior.

**FATAL-2 (Category 5.2):** All 8 `trigger_condition` strings in `recommend.py` use declarative non-hedged language, violating the mandatory contract in PARAMETER_RECOMMENDATION_POLICY.md ("Implementation Contracts" item 4) and RULE.md Rule 4. Additionally, the mandatory phrase "validate empirically per dataset" is absent from all 8 `risk` fields, violating policy contract item 5. These violations mean every ParameterRecommendation object produced by the system is non-compliant with its own governing policy.

---

### MAJOR Issues (Must Fix Before Experimental Claims)

| # | Category | Issue |
|---|---|---|
| M-1 | 5.1 | Implementation has 8 rules; policy has 6. Rules 5 (mahalanobis_gate) and 6 (fog→CMC disable) are not in the policy spec. Rules 2/3/4 trigger conditions differ from policy. |
| M-2 | 3.4 | `TrackLocalContext.local_neighborhood_density`, `visibility_proxy`, `motion_unpredictability`, and `partial_confidence_drop` are always None — 4 of 7 per-track features are permanently dead. Schema claims these are computed; implementation never computes them. |
| M-3 | 3.2 | `relative_detection_density` is computed as current/prior-frames-running-mean, not current/sequence-mean. The bias grows in early frames and during regime transitions. This is undocumented anywhere. |
| M-4 | 2.3 | Pairwise IoU is O(N²) with no guard on N. For N=500 (realistic in BDD100K crowded scenes), the cost exceeds the claimed budget. No documentation or guard exists. |
| M-5 | 2.1 | Rain proxy scores maximum (1.0) on any image with structured horizontal banding (interlacing artifacts, horizontal stripes) — an unphysical false positive. Feature has no empirical calibration and is validated only on synthetic vertical stripes. |
| M-6 | 2.2 | fog_haze_proxy uses a non-standard formula (no dark channel prior) and the sharpness normalization divisor (0.01) saturates to 1.0 for nearly all real images, making the 0.3 weight on sharpness permanently maxed regardless of actual sharpness. |
| M-7 | 2.5 | Mahalanobis distance computation uses `np.linalg.inv` which fails silently on near-singular covariance matrices, potentially returning near-zero Mahalanobis values when the track's KF prediction is actually unreliable. |
| M-8 | 4.2 | `explain_failure_with_domain` is permanently dead code: `FailureRecord.domain_context` is never populated by the engine or analysis pipeline. The domain-enriched failure explanation branch always falls through to the base explanation. |

---

### MINOR Issues

| # | Category | Issue |
|---|---|---|
| m-1 | 1.1 | Rain proxy docstring states vertical-streak physics as universal fact; unhedged for non-vertical-geometry cameras. |
| m-2 | 1.2 | Schema comment "< 50 = severe blur" uses raw-pixel units; implementation uses normalized [0,1] with threshold 0.002. Inconsistent documentation. |
| m-3 | 1.3 | Uniform random noise scores fog_haze_proxy ≈ 0.50 (at-threshold), a false positive. |
| m-4 | 2.4 | BGR vs RGB assumption: extractor assumes BGR (correct for OpenCV), silently wrong for RGB input with no error. |
| m-5 | 2.6 | `_laplacian_variance` guard is `< 3`, so 3×3 images pass the guard but return var=0 (semantically "severe blur"). |
| m-6 | 3.1 | Crowding threshold 0.10 and IoU threshold 0.30/0.50 have no calibration evidence on any dataset. |
| m-7 | 3.3 | small_object_ratio threshold 1024 px² is resolution-absolute, not resolution-normalized; overcounts small objects on low-res sequences. |
| m-8 | 3.5 | `median_object_acceleration` is always None; feature is documented and schema field exists but is never computed. |
| m-9 | 5.3 | evidence_level "THEORETICALLY_GROUNDED" on Rule 1 is wrong because the direction is wrong (see FATAL-1). |
| m-10 | 5.4 | All 8 trigger thresholds are hardcoded without calibration evidence or dataset-specific ranges. |
| m-11 | 6.2 | `domain_context: object = None` type annotation disables static type checking; circular-import rationale is not documented in the field comment. |
| m-12 | 6.3 | failure_rates denominator is n_with_domain (frames with domain context), not total frames; this distinction is nowhere documented. |
| m-13 | 6.4 | `scene_type` annotated "Tier C/D" but requires no GT — should be "Tier A (metadata)". |
| m-14 | 7.1 | Tier B processes full-resolution images (up to ~16 MB float64 per frame) with no downsampling; performance claim of "<3ms for 640×480" does not scale to 1080p. |
| m-15 | 7.2 | `self.frame_traces` accumulates all FrameDomainContext objects in memory indefinitely; no max-length guard for very long sequences. |

---

*End of DOMAIN_AWARE_ATTACK_REVIEW_R1.md*
*Attack Reviewer — Domain-Aware Sprint Round 1 — 2026-04-27*
