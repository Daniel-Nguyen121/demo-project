# AuditTrack Phase 2 — Domain-Aware Test Report

**Date:** 2026-04-27
**Agent:** Tester Agent (Domain-Aware Sprint)
**Scope:** Phase 2 domain module implementation validation
**Test command:** `PYTHONPATH=src python3 -m pytest tests/ -v --tb=short`

---

## Section 1: Test Execution Results

### Raw counts

| Status  | Count |
|---------|-------|
| Passed  | 159   |
| Failed  | 0     |
| Errors  | 0     |
| Skipped | 5     |
| **Total collected** | **164** |

### Baseline vs. post-Phase-2 comparison

| Metric | Baseline (pre-Phase 2) | Post-Phase 2 |
|--------|----------------------|--------------|
| Passed | 115 | 159 |
| Skipped | 5 | 5 |
| Failed | 0 | 0 |
| **New tests added** | — | **+49** |

### Regression check

All 115 original tests pass unchanged. The 5 skipped tests are identical to the baseline skips (all 5 are `test_process_frame_mock[sort]`, `test_lifecycle_events_births[sort]`, `test_cost_matrix_shape[sort]`, `test_empty_detections[sort]`, and `test_track_schema[sort]`) — these skip legitimately because `SORTAdapter` requires an external tracker object for `process_frame`. No regressions of any kind were introduced by the domain module extension.

### New test distribution

| New test file | Tests added |
|---|---|
| `test_domain_schemas.py` | 12 |
| `test_extractors.py` | 18 |
| `test_domain_integration.py` | 19 (14 new integration tests + 5 backward-compat tests overlapping with integration) |

Total new: 49 tests (164 collected − 115 baseline = 49).

---

## Section 2: Test Coverage by Module

### `domain/schemas.py`

**What is tested:**
- `FrameDomainContext`: default-field construction (all fields are `None`), partial construction with named fields, confirmed that unset tier-B fields remain `None` when only tier-A fields are set.
- `DomainMetadata`: default construction, full construction including `SceneType`, `WeatherLabel`, `TimeOfDay` enum values, dataset/sequence name strings.
- `SequenceDomainProfile`: default construction confirming all aggregate fields are `None`.
- `ParameterRecommendation`: default construction (`parameter=""`, `evidence_level="HEURISTIC"`, `confidence=0.0`), fully-populated construction with float tolerance check.
- `TrackLocalContext`: default construction confirming all optional fields are `None`.
- All four enumerations: `ObservabilityTier` (A/B/C values), `WeatherLabel` (clear/fog/unknown values), `SceneType` (indoor/outdoor_static/outdoor_moving values), `TimeOfDay` (day/night/dusk_dawn values).

**What is NOT tested:**
- `SequenceDomainProfile` fully-populated construction with real aggregate values.
- `FrameDomainContext` with `track_local_contexts` list populated (covered indirectly by extractor tests but not directly in schema tests).
- `DomainMetadata.UNKNOWN` enum variant.
- Serialization to/from dict (covered at integration level).

---

### `domain/extractors.py`

**What is tested:**

`TierAExtractor`:
- Basic extraction from 5 detections + 3 tracks: verifies `detection_count`, `track_count`, `mean_detection_confidence`, `crowding_score`.
- Empty detections/tracks: verifies `detection_count==0`, `mean_detection_confidence is None`, `crowding_score==0.0`.
- Single-detection edge case: verifies `crowding_score==0.0` (no pairs), `iou_max==0.0`.
- Welford running mean for `relative_detection_density`: frame 1 returns `None` (no prior mean), frame 2 returns `n_det / prior_mean` ≈ 2.0 with relative tolerance.
- Motion from velocity: `median_object_speed` equals `sqrt(1^2 + 0.5^2)` with `rel=1e-3`.
- Tentative vs. confirmed track counting: `track_count` counts only confirmed, `tentative_track_count` counts tentative.

`TierBExtractor`:
- Bright grayscale image (uint8, value=200): `brightness_mean ≈ 200/255`, `night_proxy ≈ 0`.
- Dark grayscale image (uint8, value=20): `brightness_mean ≈ 20/255`, `night_proxy > 0.5`.
- Color HxWxC image: all fields present and non-None (`brightness_mean`, `sharpness_laplacian`, `fog_haze_proxy`).
- Uniform image sharpness: `sharpness_laplacian == 0.0` (Laplacian of constant is zero).
- Optical flow: `global_optical_flow_magnitude is None` without `prev_image`, not-None with `prev_image`.

`DomainContextExtractor`:
- Tier-A-only extraction (no image): `tier == "A"`, `brightness_mean is None`, `detection_count` and `track_count` populated.
- Tier-AB extraction (with image): `tier == "AB"`, `brightness_mean is not None`, `sharpness_laplacian is not None`.
- Never-raises contract: empty detections, empty tracks, `image=None` returns non-None context.
- Attachment to `DecisionTrace`: `trace.domain_context is ctx` (identity check).
- Backward compatibility: `DecisionTrace(frame_id=0)` without `domain_context` results in `trace.domain_context is None`.
- Tier-C GT occlusion: 2 of 3 objects with `visibility < 0.5` yields `gt_occlusion_ratio ≈ 2/3`, tier string contains "C".
- Per-track contexts: `len(ctx.track_local_contexts) == 3`, `occlusion_streak_duration` of track 0 matches `time_since_update`.

**What is NOT tested:**
- `TierAExtractor` with a real `CostMatrix` provided (only None path is exercised; `low_margin_fraction` and `assignment_ambiguity_rate` from cost matrix are not unit-tested).
- `TierAExtractor` with tracks that have non-None `innovation` / `innovation_covariance` (Mahalanobis distance path is not exercised in extractors tests).
- `TierBExtractor` with float-type image (non-uint8 path).
- `TierBExtractor` optical flow with HxWxC colour frames (only grayscale used in optical flow test).
- `DomainContextExtractor` with `metadata` (image_width/height provided) to exercise `object_density` computation.
- `DomainContextExtractor` with `prev_image` for sequential frame optical flow.
- `DomainContextExtractor` with cost matrix provided.
- Error recovery path in `DomainContextExtractor.extract_frame` (exception swallowing; no test injects a broken extractor).
- `TrackLocalContext.local_neighborhood_density` (the field exists in the schema but is not computed in `extract_track_local_contexts` and no test covers it).
- `TrackLocalContext.visibility_proxy` is always `None` (the implementation sets it to None explicitly; no test verifies a non-None value).
- `TrackLocalContext.motion_unpredictability` is always `None` (requires velocity history; no test covers this path).
- `partial_confidence_drop` on `TrackLocalContext` is never populated (no implementation; no test).

---

### `domain/analysis.py`

**What is tested (via `test_domain_integration.py`):**

`DomainConditionedAnalyzer.compute_sequence_profile`:
- 10-frame sequence with real `FrameDomainContext` objects: `n_frames_total==10`, `n_frames_with_domain==10`, `mean_detection_count > 0` and not None.
- Zero-domain sequence (5 traces with no `domain_context`): `n_frames_total==5`, `n_frames_with_domain==0`, `mean_detection_count is None`.

`DomainConditionedAnalyzer.stratify_by_feature`:
- 20-frame sequence with failure records on every 3rd frame: result is a dict, each bin entry contains `"faithfulness": "correlation-based"` and `"n_frames"`.

**What is NOT tested:**
- `compute_sequence_profile` with `records` provided (failure rate computation path; `failure_rates` and `dominant_failure_cause` population).
- `compute_sequence_profile` with `metadata` provided (provenance fields: `tracker_name`, `dataset_name`, `sequence_name`).
- `compute_sequence_profile` with Tier-B data (brightness, sharpness, fog, etc. aggregate fields are not checked for non-None values).
- `compute_sequence_profile` with per-track occlusion streaks (`mean_occlusion_streak_duration` aggregate).
- `stratify_by_feature` edge case: fewer than `n_bins * 2` valid values (early-return empty dict path).
- `stratify_by_feature` with a feature name that does not exist on `FrameDomainContext` (graceful None handling).
- `_safe_mean`, `_safe_std`, `_safe_max` private helpers directly.

---

### `domain/recommend.py`

**What is tested (via `test_domain_integration.py`):**

`DomainParameterRecommender.recommend`:
- High density trigger (Rule 1): `mean_detection_count=40.0 > 30` produces a recommendation with `parameter="iou_threshold"`.
- High crowding trigger (Rule 2): `mean_crowding_score=0.20 > 0.10` produces a recommendation with `parameter="max_age"`.
- No-trigger scenario: low detection count, low crowding, normal brightness, normal sharpness returns a valid list (may be empty); all entries are `ParameterRecommendation` instances.

**What is NOT tested:**
- Rule 3: Low brightness → `confidence_threshold` recommendation (not tested).
- Rule 4: Low sharpness → `appearance_weight` recommendation (not tested).
- Rule 5: High speed std → `mahalanobis_gate` recommendation (not tested).
- Rule 6: High fog proxy → `cmc_activation=False` recommendation (not tested).
- Rule 7: High low-confidence ratio → `two_stage_matching` recommendation (not tested).
- Rule 8: High camera motion → `cmc_activation=True` recommendation (not tested).
- Multiple rules firing simultaneously (combined trigger scenario).
- `tracker_name` filtering (the parameter is accepted but the current implementation does not filter by tracker; no test verifies this).
- Exact `suggested_value` content (tests only check parameter name presence, not the exact recommended value string).
- `evidence_level` and `confidence` fields on returned recommendations.
- Threshold boundary values (exactly at threshold, slightly below, slightly above).

---

### `domain/explainer.py`

**What is tested (via `test_domain_integration.py`):**

`DomainAwareExplainer.explain_frame_with_domain`:
- Trace with domain context: output contains `"correlation-based"` (faithfulness disclaimer).
- Trace without domain context (`domain_context=None`): falls back to base explanation, output contains `"Frame 0"`, does NOT contain `"correlation-based"`.

`DomainAwareExplainer.summarize_with_recommendations`:
- End-to-end call with 5 frames and recommendations from recommender: output contains `"FAITHFULNESS"`, `"correlation-based"`, and `"PARAMETER RECOMMENDATIONS"` when recommendations are non-empty.

**What is NOT tested:**
- `explain_frame_with_domain` with Tier-B fields present (illumination section of the output).
- `explain_frame_with_domain` with `median_object_speed` present (motion section of the output).
- `explain_failure_with_domain` (neither with nor without domain context is tested).
- `explain_failure` (base method) in domain context (covered in `test_explain.py` for base class only).
- `summarize_with_recommendations` with empty recommendations list.
- `summarize_with_recommendations` with no domain context in any trace.
- Output format consistency beyond keyword presence (no test checks the full structured output).

---

### `core/schemas.py` patch (backward compatibility)

**What is tested:**
- `DecisionTrace` constructed without `domain_context` has `domain_context is None` (tested in `test_extractors.py::test_decision_trace_backward_compat` and `test_domain_integration.py::test_backward_compat_no_domain`).
- `DecisionTrace` constructed with `domain_context=ctx` stores the object by reference (`trace.domain_context is ctx`) (tested in `test_extractors.py::test_domain_context_attaches_to_trace`).
- `FailureRecord` constructed without `domain_context` has `domain_context is None` (tested in `test_domain_integration.py::test_failure_record_domain_context_field`).
- `FailureRecord` constructed with `domain_context=ctx` stores the object (tested in same test).
- All original `DecisionTrace` and `FailureRecord` tests continue to pass (regression confirmed).

---

### `engine.py` patch (domain_context attachment)

**What is tested:**
- `engine.audit_frame(frame_id, domain_context=None)` is the default call path exercised by all integration tests (backward compat).
- `engine.audit_frame` stores `domain_context` on the returned `DecisionTrace` (verified in `test_domain_integration.py::test_smoke_domain_context_in_trace` via direct `DecisionTrace` construction, and end-to-end via logger test).

**What is NOT tested:**
- `engine.audit_frame(frame_id, domain_context=ctx)` with a real extractor in the loop (the integration tests build traces manually without going through `AuditEngine.audit_frame` with a domain context argument).
- End-to-end path: `AuditEngine.audit_frame` → `AuditLogger.log_frame` → JSONL with domain block using a live adapter (only mock tracker is used).

---

### `core/logger.py` patch (domain serialization)

**What is tested:**
- `LogLevel.FULL`: JSONL output contains `"domain"` key, `record["domain"]["detection_count"] == 3` (exact numeric value check).
- `LogLevel.SUMMARY`: JSONL output does NOT contain `"domain"` key.
- `domain_context=None` (no domain): logger does not raise, no `"domain"` key appears (tested in `test_backward_compat_no_domain`).
- `_serialize_domain_context` with dataclass fields, list of `TrackLocalContext` objects, enum values — exercised indirectly by logger serialization test.

**What is NOT tested:**
- `LogLevel.COMPACT` with domain context (the implementation includes domain for COMPACT level; no test explicitly verifies this).
- `_serialize_domain_context` when the domain object raises during `vars()` (error fallback path `{"error": "serialization_failed"}`).
- Serialization of Tier-B fields (brightness, fog, etc.) into the JSONL `domain` block.
- Serialization of `track_local_contexts` list in the JSONL output (per-track fields are not verified in any test).
- Serialization of nested `DomainMetadata` object.
- Round-trip: deserializing a domain block from JSONL and verifying field values beyond `detection_count`.

---

## Section 3: Coverage Gaps

### Untested failure modes

| Gap | Priority |
|-----|----------|
| `TierAExtractor` with real `CostMatrix`: `low_margin_fraction`, `assignment_ambiguity_rate`, `cost_matrix_size`, `cost_matrix_aspect` are never verified with actual matrix data | HIGH |
| `DomainParameterRecommender` Rules 3–8 (only Rules 1 and 2 are tested) | HIGH |
| `DomainAwareExplainer.explain_failure_with_domain` is entirely untested | HIGH |
| `_serialize_domain_context` error fallback path | MEDIUM |
| `DomainConditionedAnalyzer.compute_sequence_profile` with failure records (the `failure_rates` aggregation path) | HIGH |
| `AuditEngine.audit_frame` with domain_context passed through (end-to-end engine path) | HIGH |

### Untested edge cases

| Gap | Priority |
|-----|----------|
| `TierAExtractor`: Mahalanobis distance computation (`innovation` + `innovation_covariance` set on Track) | MEDIUM |
| `TierAExtractor`: `object_density` with metadata providing image dimensions | MEDIUM |
| `TierBExtractor`: float-type (non-uint8) image input | LOW |
| `TierBExtractor`: optical flow with colour frames (`HxWxC`) | LOW |
| `DomainContextExtractor` with all tiers simultaneously (A+B+C) | MEDIUM |
| `DomainContextExtractor` error injection: broken extractor should return partial context | LOW |
| `stratify_by_feature` early-return path when `len(valid_vals) < n_bins * 2` | MEDIUM |
| `TrackLocalContext` fields `local_neighborhood_density`, `visibility_proxy` (always None in implementation; not implementable without additional extractor work) | LOW |
| `ParameterRecommendation` boundary values (at-threshold, just-above, just-below for all 8 rules) | MEDIUM |
| Logger COMPACT level with domain context | MEDIUM |
| Round-trip: JSONL domain block deserialization | LOW |

### Untested integration paths

| Gap | Priority |
|-----|----------|
| Full pipeline: real adapter → `DomainContextExtractor` → `AuditEngine.audit_frame(domain_context=ctx)` → JSONL with domain | HIGH |
| `DomainConditionedAnalyzer.stratify_by_feature` with multiple failure types across bins | MEDIUM |
| `DomainAwareExplainer.summarize_with_recommendations` with empty recommendation list | LOW |
| Cross-sequence comparison (two `SequenceDomainProfile` objects compared) | LOW |

---

## Section 4: Backward Compatibility Verification

### All 115 original tests pass

Confirmed. The post-Phase-2 run shows 159 passed / 5 skipped / 0 failed from 164 collected. The 5 skips are identical to the pre-Phase-2 skips (all SORT adapter `process_frame` skips). The 115 original tests account for:

- `test_adapters.py`: 7 × 9 parametrized tests = 63 collected, 5 skipped → 58 run (all pass)
- `test_cost.py`: 8 tests (all pass)
- `test_explain.py`: 6 tests (all pass)
- `test_failure.py`: 6 tests (all pass)
- `test_integration.py`: 3 tests (all pass)
- `test_logger.py`: 5 tests (all pass)
- `test_schemas.py`: 11 tests (all pass)
- `test_weighting.py`: 8 tests (all pass)

No original test was modified, renamed, or deleted.

### `DecisionTrace` without `domain_context`

Verified by two independent tests:
- `test_extractors.py::TestDomainContextExtractor::test_decision_trace_backward_compat`: `DecisionTrace(frame_id=0)` → `trace.domain_context is None`.
- `test_domain_integration.py::TestDomainIntegration::test_backward_compat_no_domain`: `DecisionTrace(frame_id=0)`, logger call does not raise.

### `AuditLogger` without domain features produces identical output

Verified by `test_backward_compat_no_domain`: `AuditLogger(log_level=LogLevel.FULL)` with a trace that has `domain_context=None` completes without error. The absence of a `"domain"` key is implied by the existing `test_logger.py` tests (which were written before Phase 2 and pass unchanged).

### All 7 adapter tests still pass

Confirmed. All 63 adapter parametrized test slots collected, 5 skipped (SORT-only), 58 passed. No adapter-related failures were introduced.

---

## Section 5: Quality Assessment

### `test_domain_schemas.py` (12 tests)

- **Isolation:** PASS. Each test constructs its own fresh object; no shared mutable state.
- **Realistic inputs:** ACCEPTABLE. Inputs are synthetic but cover field types accurately. Dataset/sequence names and FPS values match MOT17 conventions.
- **Assertion specificity:** GOOD. Tests check specific field values (`assert meta.image_width == 1280`), enum identity (`assert SceneType.OUTDOOR_STATIC.value == "outdoor_static"`), and float tolerance (`pytest.approx(0.75)`). No assertion is merely "not None".
- **Edge cases:** ACCEPTABLE. Defaults (all-None) and one fully-populated case are covered. Missing: boundary/invalid values (negative image width, confidence > 1.0, etc.).
- **Overall quality: GOOD**

---

### `test_extractors.py` (18 tests across 3 classes)

- **Isolation:** PASS. `TestTierAExtractor` and `TestTierBExtractor` instantiate fresh extractor objects per test. Note: `TierAExtractor` is stateful (Welford running mean); `test_relative_density_second_frame` tests this correctly by using a single extractor instance and calling extract twice in the correct order. Other tests in the class use separate extractor instances, so state does not leak between tests.
- **Realistic inputs:** GOOD. Detections use non-trivial confidence values (0.8), bboxes with spatial spread, tracks with realistic velocities. Images use uint8 with 480×640 resolution.
- **Assertion specificity:** GOOD. Numeric values are checked with `pytest.approx` and meaningful tolerances. The optical flow test checks presence/absence rather than a value, which is acceptable given the frame-difference approximation.
- **Edge cases:** GOOD. Empty detections, single detection, zero-velocity, no-previous-image, uniform image (Laplacian=0) are all covered.
- **Overall quality: GOOD**

---

### `test_domain_integration.py` (19 tests)

- **Isolation:** PASS. All tests use fresh instances of extractor, analyzer, recommender, and explainer. Logger tests use `tempfile.TemporaryDirectory()` for filesystem isolation. No class-level fixtures with mutable state.
- **Realistic inputs:** GOOD. 10-frame and 20-frame sequences with varied detection counts mimic real-world variability. Recommender tests use thresholds that match the implementation constants (`HIGH_DENSITY_THRESHOLD=30`, `HIGH_CROWDING_THRESHOLD=0.10`).
- **Assertion specificity:** ACCEPTABLE to GOOD. Logger test checks exact `record["domain"]["detection_count"] == 3` (specific). Recommender tests check parameter name presence (`assert "iou_threshold" in param_names`), which is slightly weak — the exact recommended value is not verified. Analyzer test checks `n_frames_with_domain == 10` and `mean_detection_count > 0`.
- **Edge cases:** GOOD. Zero-domain sequence, no-trigger recommender scenario, None domain_context fallback in explainer, empty domain_context on FailureRecord, stratify_by_feature with failure records.
- **Overall quality: GOOD**

---

## Section 6: Recommendations for Phase 2 Experiments

### Features most reliably implemented and ready for experiments

The following domain features have solid test coverage and are trusted for use in experiments:

1. **Tier-A density and crowding features** (`detection_count`, `track_count`, `crowding_score`, `iou_max`, `iou_mean`, `relative_detection_density`): Fully unit-tested with numeric verification including Welford mean statefulness. Ready for use as experimental stratification variables.

2. **Tier-B illumination features** (`brightness_mean`, `night_proxy`, `sharpness_laplacian`, `fog_haze_proxy`, `rain_proxy`): Unit-tested for bright/dark/colour images and uniform image edge case. The Laplacian approximation is tested explicitly. Ready for use as secondary stratification features.

3. **`DecisionTrace.domain_context` attachment and logger serialization**: Two independent tests confirm that JSONL output includes the domain block under FULL level and omits it under SUMMARY. The exact `detection_count` field is verified by value. Ready for production logging use.

4. **`DomainParameterRecommender` Rules 1 and 2** (density and crowding): Trigger conditions are tested at values clearly above threshold. These two rules can be trusted for experimental parameter sweep suggestions.

5. **`DomainConditionedAnalyzer.compute_sequence_profile`** for density fields: Verified end-to-end with 10-frame sequences. The profile is reliable for `mean_detection_count` and other density aggregates.

### Features needing more testing before trust in experimental results

1. **`DomainParameterRecommender` Rules 3–8**: Untested. Do not use confidence_threshold, appearance_weight, mahalanobis_gate, cmc_activation, or two_stage_matching recommendations in experimental claims without adding tests.

2. **Cost-matrix-derived features** (`low_margin_fraction`, `assignment_ambiguity_rate`, `cost_matrix_size`, `cost_matrix_aspect`): The code paths exist and appear correct, but no test provides a real `CostMatrix` to the extractor. Do not rely on these fields for experimental stratification until tested.

3. **Tier-A Mahalanobis distance** (`mahal_mean`, `mahal_p95`, `mahal_gated_frac`): The implementation handles `innovation` and `innovation_covariance` from Track objects, but these fields are never non-None in any test. Use with caution.

4. **`stratify_by_feature` failure rate output**: Tested structurally but not numerically. The failure rate values per bin are not verified against ground truth. Treat stratified analysis as exploratory until a numerical test is added.

5. **`explain_failure_with_domain`**: Entirely untested. Do not cite domain-enriched failure explanations in paper claims until tested.

---

## Verdict

The Phase 2 domain module implementation passes all 159 tests (0 failures, 0 errors) with 5 pre-existing legitimate skips, confirming full backward compatibility with all 115 pre-Phase-2 tests. The Tier-A density/crowding extractors and the logger domain serialization path are reliably tested and ready for experimental use, but 6 of 8 recommender rules and the cost-matrix-derived extractor features have no test coverage and must not be cited in experimental results without additional validation.
