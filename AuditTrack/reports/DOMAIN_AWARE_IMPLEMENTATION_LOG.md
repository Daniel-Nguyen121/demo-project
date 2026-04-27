# DOMAIN_AWARE_IMPLEMENTATION_LOG.md

**Author:** Coder Agent
**Date:** 2026-04-27
**Sprint:** Phase 2 — Domain-Aware Extension
**Status:** COMPLETE

---

## Summary

Implemented the domain-aware extension for AuditTrack following the approved architecture spec
in `method/DOMAIN_AWARE_AUDIT_LAYER.md` and `method/DOMAIN_CONTEXT_SCHEMA.md`.

Final test count: **159 passed, 5 skipped, 0 failed**
- Original tests: 115 passed, 5 skipped (unchanged)
- New domain tests: 44 passed

---

## Files Modified

### Patched existing files

1. `src/audittrack/core/schemas.py`
   - Added `domain_context: object = None` field to `DecisionTrace` (after `total_tracker_ms`)
   - Added `domain_context: object = None` field to `FailureRecord` (after `sequence`)
   - No imports added; no existing fields changed

2. `src/audittrack/engine.py`
   - Changed `audit_frame(self, frame_id: int)` to `audit_frame(self, frame_id: int, domain_context: object = None)`
   - Added `domain_context=domain_context` to `DecisionTrace(...)` constructor call
   - No imports added; no other changes

3. `src/audittrack/core/logger.py`
   - Added domain context serialization block after the `"timing"` block in `log_frame()`
   - Added `_serialize_domain_context()` static method (duck-typed, no import from domain/)
   - The serializer handles: primitives, numpy types, enum .value, nested dataclasses, lists
   - Domain block only written when `log_level in (FULL, COMPACT)` and `domain_context is not None`

### New subpackage created

4. `src/audittrack/domain/__init__.py`
   - Exports all public classes; imports from 5 submodules

5. `src/audittrack/domain/schemas.py`
   - Copied verbatim from `method/DOMAIN_CONTEXT_SCHEMA.md`
   - Contains: `ObservabilityTier`, `WeatherLabel`, `SceneType`, `TimeOfDay` (enums)
   - `DomainMetadata`, `TrackLocalContext`, `FrameDomainContext` (60+ fields, all None-defaulted)
   - `SequenceDomainProfile`, `ParameterRecommendation`
   - LEAF module: imports nothing from audittrack.core or audittrack.engine

6. `src/audittrack/domain/extractors.py`
   - `TierAExtractor`: detections + tracks + cost matrix features (20+ features)
   - `TierBExtractor`: image-based illumination features (Laplacian variance, rain/fog proxy, night proxy, optical flow)
   - `DomainContextExtractor`: top-level orchestrator; never raises (graceful degradation)
   - Welford running mean for `relative_detection_density`

7. `src/audittrack/domain/analysis.py`
   - `DomainConditionedAnalyzer.compute_sequence_profile()`: aggregates all FrameDomainContext
     fields across a sequence into SequenceDomainProfile
   - `DomainConditionedAnalyzer.stratify_by_feature()`: computes P(F_k | feature_bin) using
     percentile binning; labeled "correlation-based" throughout

8. `src/audittrack/domain/recommend.py`
   - `DomainParameterRecommender.recommend()`: 8 evidence-labeled rules
   - Rules: high density (IoU threshold), high crowding (max_age), dark (confidence threshold),
     blur (appearance weight), unpredictable motion (Mahalanobis gate), fog (CMC disable),
     high low_conf_ratio (two-stage matching), high optical flow (CMC enable)
   - All recommendations include evidence_level, confidence, risk, theory_reference

9. `src/audittrack/domain/explainer.py`
   - `DomainAwareExplainer`: wraps `ExplanationGenerator` with domain context sections
   - All domain explanations labeled "correlation-based" with faithfulness disclaimer
   - Methods: `explain_frame_with_domain()`, `explain_failure_with_domain()`,
     `summarize_with_recommendations()`

### New test files created

10. `tests/test_domain_schemas.py` — 13 tests for schema dataclasses and enums
11. `tests/test_extractors.py` — 16 tests for TierA/B extractors and DomainContextExtractor
12. `tests/test_domain_integration.py` — 15 tests for end-to-end pipeline integration

---

## Circular Import Verification

```
grep -r "from.*domain" src/audittrack/core/ src/audittrack/engine.py src/audittrack/utils/
```

Result: Only comments found (no actual imports). Constraint satisfied.

---

## Deviations from Architecture Spec

### Deviation 1: domain/schemas.py field names (intentional, follows spec doc)

The task prompt included a "fallback" schema with different field names than DOMAIN_CONTEXT_SCHEMA.md.
I used the DOMAIN_CONTEXT_SCHEMA.md (architecture spec) verbatim as instructed.
Key differences:
- `mean_detection_confidence` (not `mean_confidence`)
- `fog_haze_proxy` (not `fog_proxy_score`)
- `night_proxy` (not `night_proxy_score`)
- `SequenceDomainProfile.n_frames_total` (not `total_frames`)
- `TrackLocalContext` has `occlusion_streak_duration`, not `feature_stability` etc.

The test files were written to match the actual schema fields.

### Deviation 2: logger.py — added _serialize_domain_context() helper

The architecture spec's patch for logger.py used a simple `vars(dc)` dict comprehension.
This caused a JSON serialization failure for `track_local_contexts: List[TrackLocalContext]`
because `TrackLocalContext` objects are not JSON serializable.

Added a `_serialize_domain_context()` static method that:
- Recursively handles nested dataclasses via `vars()`
- Handles enum values via `.value`
- Handles numpy types
- Falls back to `str(v)` for unknown types

This is still duck-typed (no import from domain/) and more robust than the minimal spec patch.

### Deviation 3: extractors.py — Welford online mean for relative_detection_density

The spec says `relative_detection_density` requires a "streaming_mean_detection_count"
(stateful running mean). Implemented using Welford online mean maintained inside
`TierAExtractor`. First-frame value is `None` (no prior mean available).

### Deviation 4: TierB brightness normalized to [0,1]

DOMAIN_CONTEXT_SCHEMA.md specifies `brightness_mean` as "Mean normalized luminance in [0, 1]"
(Tier B Feature 3.1). The fallback spec in the task prompt used raw [0,255] values.
The extractors.py normalizes brightness to [0,1] to match the architecture spec.

---

## Edge Cases Discovered

1. **Empty detection list**: all density/detector features return 0 or None gracefully
2. **Single detection**: pairwise IoU features return 0 (no pairs)
3. **No cost matrix**: cost_matrix_size, cost_matrix_aspect, low_margin_fraction = None
4. **tracks without velocity**: median_object_speed = None
5. **tracks without innovation**: Mahalanobis features = None
6. **Small images < 3x3**: Laplacian variance returns 0.0 safely
7. **No domain context**: logger.log_frame() skips domain block silently
8. **Enum serialization**: enums in DomainMetadata serialized as string values

---

## Performance Notes

All Tier B features use pure numpy (no cv2/scipy dependency):
- Laplacian variance: manual 5-point stencil
- Rain proxy: gradient energy ratio
- Optical flow magnitude: frame difference proxy (coarse but fast)
- Estimated overhead: < 3ms per frame for 640x480 image

---

*Coder Agent — Phase 2 Domain-Aware Sprint — 2026-04-27*
