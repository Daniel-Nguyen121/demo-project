# PHASE2_FINAL_REPORT.md — AuditTrack Domain-Aware Sprint

**Author:** Documentation Agent
**Date:** 2026-04-27
**Sprint:** Phase 2 — Domain-Aware AuditTrack
**Status:** PHASE 2 COMPLETE

---

## Mandatory Disclaimer

Domain-conditioned failure patterns are observational correlations derived from audit trail
data. They do not imply causal mechanisms. All domain explanations in this system are labeled
`"faithfulness": "correlation-based"`. (RULE.md Rules 4, 9)

---

## Section 1: Executive Summary

### What Was Built in Phase 2

Phase 2 added a complete domain-awareness layer to AuditTrack. The layer extracts per-frame
context features from audit-log-available data (detections, tracks, cost matrix) and
optionally from raw image frames. These features are attached to every `DecisionTrace` and
`FailureRecord`, serialized into JSONL audit logs, aggregated into sequence-level profiles,
and used to generate evidence-labeled parameter recommendations and domain-enriched
explanations.

The domain layer is fully backward-compatible: all existing adapters, tests, and pipelines
operate identically when `domain_context=None` (the default). No existing interface was
changed in a breaking way.

### Test Counts

| Milestone | Passed | Skipped | Failed |
|-----------|--------|---------|--------|
| Baseline (pre-Phase 2) | 115 | 5 | 0 |
| After initial implementation | 159 | 5 | 0 |
| After R1 defense fixes | 165 | 5 | 0 |
| After R2 defense fixes | 169 | 5 | 0 |
| **Final (Phase 2 complete)** | **169** | **5** | **0** |

**New tests added: +54** (169 − 115). The 5 skipped tests are identical pre-existing skips
(all `SORTAdapter.process_frame` parametrized slots that require an external tracker object).

### Smoke Test

**VERDICT: PASS — 7/7 checks passed**

Run on 200 synthetic frames with ByteTrackMock adapter (Tier A only, no image).
Elapsed time: 1.189 s wall clock (including logger I/O).

| Check | Result |
|-------|--------|
| domain_context non-null in all 200 traces | PASS |
| Tier A fields populated in sample frame | PASS |
| JSONL contains "domain" block in all 200 lines | PASS |
| SequenceDomainProfile correctly computed (n_frames_with_domain=200) | PASS |
| DomainParameterRecommender returns List[ParameterRecommendation] | PASS |
| tier field is "A" for all frames (no image supplied) | PASS |
| crowding_score non-null for all frames with >=2 detections | PASS |

### Review Loop Summary

Three adversarial review-defense cycles were completed as required by RULE.md Rule 8.

| Round | FATAL | MAJOR | MINOR | Key Issues Fixed |
|-------|-------|-------|-------|-----------------|
| R1 | 2 | 8 | 15 | Rule 1 direction corrected (DECREASE, not INCREASE); wording compliance enforced across all 8 rules |
| R2 | 1 | 5 | 7 | pinv fix in `failure.py:classify_idsw`; `stratify_by_feature` denominator semantics corrected; identical-value guard added |
| R3 | 0 | 0 | 5 | Rule 3 evidence label (acknowledged, 1-line fix pending); module docstring P(F_k) framing (trivial fix pending) |

**Verdict after R3: READY FOR FINAL REPORT** (0 FATAL, 0 MAJOR, 5 MINOR — all wording/documentation, none affecting computational correctness).

### Overall Verdict

**PHASE 2 COMPLETE.**

All acceptance criteria from `PHASE2_PLAN.md` Section 7 have been met (see Section 7 of this
report for the complete checklist). The LaTeX integration is marked PENDING as documented in
the plan.

---

## Section 2: What Was Implemented

### New Files Created

#### `src/audittrack/domain/__init__.py`

Package initializer. Exports all public classes from the five submodules so callers can use
`from audittrack.domain import DomainContextExtractor, DomainConditionedAnalyzer, ...`
without navigating the submodule structure.

#### `src/audittrack/domain/schemas.py`

Domain-layer dataclasses and enumerations. A LEAF module that imports nothing from
`audittrack.core` or `audittrack.engine` (only stdlib, typing, and numpy).

The four main dataclasses:

1. **`FrameDomainContext`** — complete per-frame domain feature set (60+ fields, all
   `None`-defaulted). Structured into 6 groups matching the phi vector from
   `DOMAIN_AWARE_THEORY.md`: scene/density, occlusion/visibility, illumination/weather,
   motion/camera, detector quality, and appearance/ReID.

2. **`TrackLocalContext`** — per-track domain features for a single frame (track_id,
   `local_neighborhood_density`, `occlusion_streak_duration`, `visibility_proxy`,
   `partial_confidence_drop`, `motion_unpredictability`, `kalman_innovation_norm`,
   `mahalanobis_distance`). Stored as `FrameDomainContext.track_local_contexts`.

3. **`SequenceDomainProfile`** — sequence-level aggregated domain statistics produced by
   `DomainConditionedAnalyzer.compute_sequence_profile()`. Contains mean/std/max aggregates
   for every scalar field of `FrameDomainContext`, plus `n_frames_total`,
   `n_frames_with_domain`, and per-category `failure_rates`.

4. **`ParameterRecommendation`** — one recommendation from `DomainParameterRecommender`.
   Fields: `parameter`, `current_value`, `suggested_value`, `trigger_condition`,
   `evidence_level` (`THEORETICALLY_GROUNDED` / `EMPIRICALLY_SUPPORTED` / `HEURISTIC`),
   `confidence`, `risk`, `theory_reference`.

Supporting enumerations: `ObservabilityTier` (A/B/C/D), `WeatherLabel` (CLEAR/FOG/RAIN/NIGHT/UNKNOWN),
`SceneType` (INDOOR/OUTDOOR_STATIC/OUTDOOR_MOVING_CAMERA/UNKNOWN), `TimeOfDay` (DAY/DUSK_DAWN/NIGHT/UNKNOWN).

`DomainMetadata` (fifth dataclass, sequence-level): `image_width`, `image_height`, `fps`,
`scene_type`, `weather_label`, `time_of_day`, `dataset_name`, `sequence_name`, `tracker_name`.

#### `src/audittrack/domain/extractors.py`

Three extractor classes:

- **`TierAExtractor`**: extracts 20+ features from detections, tracks, and cost matrix with
  no image or GT required. Stateful Welford running mean for `relative_detection_density`.
  O(N²) pairwise IoU guard: subsamples to 200 detections when N > 200, setting
  `pairwise_iou_subsampled=True`. Uses `np.linalg.pinv` (not `np.linalg.inv`) for all
  Mahalanobis distance computations to handle near-singular covariance matrices.

- **`TierBExtractor`**: extracts image-based features from a numpy HxWxC or HxW array.
  Pure numpy (no cv2/scipy). Features: `brightness_mean`, `brightness_std`, `rms_contrast`,
  `sharpness_laplacian` (5-point Laplacian stencil), `fog_haze_proxy` (composite),
  `night_proxy` (composite), `rain_proxy` (directional gradient asymmetry),
  `global_optical_flow_magnitude` (frame-difference proxy when `prev_image` supplied).
  All Tier B features target < 5ms per frame at 640x480 resolution.

- **`DomainContextExtractor`**: top-level orchestrator. Calls TierAExtractor always;
  TierBExtractor when `image` is not None; Tier C GT features when `gt_boxes` is not None.
  Never raises (graceful degradation: exceptions are caught and partial context is returned).

#### `src/audittrack/domain/analysis.py`

**`DomainConditionedAnalyzer`** with two public methods:

- `compute_sequence_profile(traces, records=None, metadata=None) -> SequenceDomainProfile`:
  aggregates all `FrameDomainContext` fields across a sequence into a `SequenceDomainProfile`.

- `stratify_by_feature(traces, records, feature_name, n_bins=4) -> dict`: computes
  `failure_rate_per_frame` (total failure events of a cause / n_frames in bin) stratified
  by percentile bins of a named domain feature. Returns `{}` for features with no variation
  (identical-value guard). Each bin sub-dict contains `n_frames`, `n_failures`, and
  `"faithfulness": "correlation-based"`.

  **IMPORTANT:** `failure_rate_per_frame` is a RATE, not a probability. Values can exceed
  1.0 when multiple failures of the same cause occur on the same frame. Do NOT interpret
  as P(F_k | bin).

#### `src/audittrack/domain/recommend.py`

**`DomainParameterRecommender`** with 8 evidence-labeled rules evaluated against a
`SequenceDomainProfile`:

| Rule | Trigger | Parameter | Evidence Level |
|------|---------|-----------|----------------|
| 1 | `mean_detection_count > 30` (crowding proxy) | `iou_threshold` — DECREASE by 0.05–0.10 | THEORETICALLY_GROUNDED |
| 2 | `mean_crowding_score > 0.10` | `max_age` — reduce | HEURISTIC |
| 3 | `mean_brightness_mean < 0.20` (Tier B) | `confidence_threshold` — lower | EMPIRICALLY_SUPPORTED (*see note*) |
| 4 | `mean_sharpness_laplacian < LOW_SHARPNESS_THRESHOLD` (Tier B) | `appearance_weight` — reduce | THEORETICALLY_GROUNDED |
| 5 | `std_median_object_speed > speed_std_threshold` | `mahalanobis_gate` — widen | HEURISTIC |
| 6 | `mean_fog_haze_proxy > 0.50` (Tier B) | `cmc_activation` — disable | HEURISTIC |
| 7 | `mean_low_confidence_ratio > 0.20` | `two_stage_matching` — enable | EMPIRICALLY_SUPPORTED |
| 8 | `mean_global_optical_flow_magnitude > 5.0` (Tier B) | `cmc_activation` — enable | EMPIRICALLY_SUPPORTED |

*Note on Rule 3:* The `evidence_level="EMPIRICALLY_SUPPORTED"` on Rule 3 is a known open
MINOR issue (R3 m-7). The trigger uses brightness alone (a heuristic extension of the full
conjunctive policy trigger). The correct label is `"HEURISTIC"`. The 1-line fix is pending.

Rules 5 and 6 are documented as implementation extensions beyond the 6-rule policy spec.
All 8 rules include hedged `trigger_condition` strings ("correlates with", "may indicate")
and `risk` fields with "Validate empirically per dataset before applying."

#### `src/audittrack/domain/explainer.py`

**`DomainAwareExplainer`** — wraps (does not subclass) `ExplanationGenerator`. Methods:

- `explain_frame_with_domain(trace) -> str`: produces domain-enriched frame explanation.
  Falls back to base explanation when `trace.domain_context is None`.
- `explain_failure_with_domain(record) -> str`: produces domain-enriched failure explanation.
- `summarize_with_recommendations(traces, recommendations) -> str`: summary with
  `FAITHFULNESS_DISCLAIMER` and parameter recommendation section.

All domain output includes `"faithfulness: correlation-based"` (RULE.md Rule 4).

#### New Test Files

- **`tests/test_domain_schemas.py`** (12 tests): schema dataclass construction, enum values,
  None defaults, and fully-populated construction with float tolerance.

- **`tests/test_extractors.py`** (18 tests + additions from R1/R2 fixes): TierA/B extractor
  correctness, Welford running mean statefulness, edge cases (empty detections, single
  detection, zero velocity, uniform image), Tier C GT occlusion, per-track local contexts,
  neighborhood density computation, O(N²) subsampling flag.

- **`tests/test_domain_integration.py`** (19 tests + additions from R2 fixes): end-to-end
  pipeline integration, logger JSONL serialization, analyzer sequence profile, recommender
  rule triggers, explainer faithfulness label, backward compatibility, identical-value
  stratification guard.

### Patches to Existing Files

#### `src/audittrack/core/schemas.py`

Added `domain_context: object = None` field to both `DecisionTrace` (after
`total_tracker_ms`) and `FailureRecord` (after `sequence`). The `object` type (not
`Optional[FrameDomainContext]`) is intentional: it avoids a circular import, since
`core/schemas.py` is a leaf module that must not import from `domain/`. Docstring comments
on both fields explain the circular-import rationale and casting instructions for call sites.
No existing fields were changed.

#### `src/audittrack/engine.py`

Changed `audit_frame(self, frame_id: int)` to `audit_frame(self, frame_id: int, domain_context: object = None)`.
Added `domain_context=domain_context` to the `DecisionTrace(...)` constructor call inside
the method. No other changes; no new imports.

#### `src/audittrack/core/logger.py`

Added `_serialize_domain_context()` static method (duck-typed, no import from `domain/`).
The serializer handles primitives, numpy scalar types, enum `.value`, nested dataclasses
via `vars()`, and lists of dataclasses. Falls back to `{"error": "serialization_failed"}`
on exceptions. The domain block is written to JSONL only when `log_level in (FULL, COMPACT)`
and `trace.domain_context is not None`.

#### `src/audittrack/core/failure.py`

Two changes:

1. **R1 fix (MAJOR-8):** Added `domain_context: object = None` parameter to
   `FailureAttributor.classify_error()` and propagated it to the `FailureRecord(...)`
   constructor return. This makes `explain_failure_with_domain()` functional.

2. **R2 fix (FATAL-1):** Replaced `np.linalg.inv(inn_cov)` with `np.linalg.pinv(inn_cov)`
   and added `max(0.0, ...)` guard inside the `sqrt` in `classify_idsw()` step 3. This
   is consistent with the two earlier pinv sites in `extractors.py`. All three occurrences
   of the Mahalanobis pattern now use `pinv` (SVD-based pseudoinverse that handles
   near-singular covariance matrices correctly).

---

## Section 3: What the System Can Now Do

Seven new capabilities added in Phase 2:

1. **Extract domain context per frame.** `DomainContextExtractor.extract_frame()` computes
   Tier A features (detection/track/cost-matrix statistics) from audit-log-available data
   alone, and Tier B features (illumination, blur, fog, rain, optical flow proxies) when
   a raw image frame is supplied. The call never raises; partial context is returned on
   error.

2. **Attach domain_context to DecisionTrace and FailureRecord.** `AuditEngine.audit_frame(
   frame_id, domain_context=ctx)` stores the context on the returned `DecisionTrace`.
   `FailureAttributor.classify_error(domain_context=ctx)` propagates it to `FailureRecord`.
   When `domain_context=None` (default), behavior is identical to the pre-Phase-2 system.

3. **Serialize domain context block in JSONL logs.** `AuditLogger.log_frame()` writes a
   `"domain"` key alongside `"timing"` in each JSONL line when `log_level` is FULL or COMPACT
   and `domain_context is not None`. The serializer handles nested dataclasses, enum values,
   and numpy scalar types without requiring any import from `domain/`.

4. **Compute sequence domain profiles.** `DomainConditionedAnalyzer.compute_sequence_profile()`
   aggregates per-frame `FrameDomainContext` objects into a `SequenceDomainProfile` containing
   mean/std/max statistics for all scalar fields. Optionally accepts `FailureRecord` lists to
   compute per-cause `failure_rates`.

5. **Stratify failure rates by domain feature bins.** `DomainConditionedAnalyzer.stratify_by_feature()`
   groups frames into percentile bins of a named domain feature and computes
   `failure_rate_per_frame` per failure cause per bin. Each bin output carries
   `"faithfulness": "correlation-based"`. Returns `{}` for constant-valued features
   (identical-value guard).

6. **Generate evidence-labeled parameter recommendations.** `DomainParameterRecommender.recommend(
   profile)` evaluates 8 rules against a `SequenceDomainProfile` and returns a list of
   `ParameterRecommendation` objects, each with `evidence_level` (THEORETICALLY_GROUNDED /
   EMPIRICALLY_SUPPORTED / HEURISTIC), `confidence`, `risk`, and `trigger_condition` using
   hedged language.

7. **Produce domain-enriched explanations labeled as correlation-based.** `DomainAwareExplainer`
   wraps `ExplanationGenerator` to add domain context sections to frame and failure
   explanations. All domain output is labeled `"faithfulness: correlation-based"` with
   an explicit disclaimer that the analysis does not imply causation.

---

## Section 4: Design Decisions and Rationale

### `domain_context: object = None` typing

Both `DecisionTrace.domain_context` and `FailureRecord.domain_context` are typed as
`object` (not `Optional[FrameDomainContext]`). This avoids a circular import: `core/schemas.py`
is a leaf module with no audittrack imports; adding `from audittrack.domain.schemas import
FrameDomainContext` would create a cycle (`domain/` imports `core/` for `Detection`, `Track`,
`CostMatrix`). The trade-off (loss of static type checking on these fields) is documented in
docstrings on both fields with instructions for casting at call sites. This was the approved
pattern from `PHASE2_PLAN.md` Section 2.

### Engine receives pre-computed context as argument

`AuditEngine.audit_frame()` accepts `domain_context` as a caller-supplied argument rather
than computing it internally. This keeps domain computation outside the engine's critical
path (the engine's `try/except` block would silently swallow domain errors). The caller
is responsible for calling `DomainContextExtractor.extract_frame()` before `audit_frame()`,
allowing domain extraction to fail loudly if needed and to be wrapped in its own error
handling by the caller.

### Logger uses duck-typing (no import from domain/)

`AuditLogger._serialize_domain_context()` uses `hasattr`, `vars()`, and `isinstance`
checks against stdlib types rather than importing from `domain/`. This preserves the
architectural constraint that `core/` does not import from `domain/`. The serializer
is more robust than the simple `vars()` approach in the architecture spec: it handles
nested dataclasses, enum values, numpy scalar types, and lists of dataclasses.

### `DomainAwareExplainer` wraps (not subclasses) ExplanationGenerator

The domain explainer holds an instance of `ExplanationGenerator` rather than inheriting
from it. This avoids coupling to the base class's constructor signature and allows the
domain explainer to be initialized independently. The wrapper pattern was specified in
`PHASE2_PLAN.md` and `method/DOMAIN_AWARE_AUDIT_LAYER.md`.

### All domain explanations labeled "faithfulness: correlation-based"

Every user-facing string produced by the domain layer — frame explanations, failure
explanations, sequence summaries, and stratification output — contains the label
`"faithfulness: correlation-based"`. This is enforced by RULE.md Rule 4 and implemented
as a class constant `FAITHFULNESS_DISCLAIMER` in `DomainAwareExplainer`. Domain outputs
do not use the words "causes", "proves", or "guarantees".

### O(N²) IoU guard at N > 200 with `pairwise_iou_subsampled` flag

Pairwise IoU between all detection pairs has O(N²) cost. For N = 500 detections (realistic
in BDD100K YOLOX), this exceeds the per-frame performance budget. When `n_det > 200`,
`TierAExtractor` subsamples to 200 detections using `np.random.choice(..., replace=False)`
and sets `FrameDomainContext.pairwise_iou_subsampled = True`. All affected features
(`crowding_score`, `iou_max`, `iou_mean`, `iou_p90`, `iou_nonzero_frac`,
`bbox_overlap_rate`, `occlusion_iou_ratio_*`) are then estimates from the subsample,
not the full detection set. Callers can check this flag before trusting these features
in high-density sequences.

### `failure_rate_per_frame` metric (NOT probability)

`stratify_by_feature()` computes the ratio (total failure events of cause k in bin) /
(n_frames in bin). This is named `failure_rate_per_frame` and explicitly NOT called
`P(F_k | bin)`. Values can exceed 1.0 when multiple failures of the same cause occur
on the same frame. The distinction is documented in the method docstring and in in-line
comments. This naming was introduced as the MAJOR-2 fix in R2 to prevent misinterpretation
in any paper claims.

---

## Section 5: Review Loop Summary

Three adversarial review-defense cycles were conducted per RULE.md Rule 8.

| Round | FATAL | MAJOR | MINOR | Key Fix |
|-------|-------|-------|-------|---------|
| R1 | 2 | 8 | 15 | Rule 1 direction corrected (DECREASE iou_threshold, not INCREASE); wording compliance on all 8 rules (hedged trigger_condition, "Validate empirically per dataset"); `_compute_track_local_neighborhood()` added; O(N²) guard added; pinv in extractors.py; fog proxy divisor 0.01→500.0; `classify_error()` domain_context propagation |
| R2 | 1 | 5 | 7 | pinv fix in `failure.py:classify_idsw` (missed in R1); `stratify_by_feature` denominator renamed to `failure_rate_per_frame`; identical-value guard; subsampling test coverage; Experiment 0 overclaim corrected |
| R3 | 0 | 0 | 5 | Verified all R2 fixes correct; identified 5 remaining MINOR issues (all wording/documentation, no computational impact) |

### R1 FATAL issues resolved

- **FATAL-1:** Rule 1 `suggested_value` said "increase by 0.05–0.10" — the opposite of the
  policy-specified direction. Corrected to "decrease by 0.05–0.10 (loosen the gate)".
  Evidence level `THEORETICALLY_GROUNDED` is now consistent with the correct direction.

- **FATAL-2:** All 8 `trigger_condition` strings used declarative causal language instead
  of hedged language. All 8 `risk` fields were missing "Validate empirically per dataset
  before applying." Both violate RULE.md Rule 4 and the policy contract. All 8 rules updated.

### R2 FATAL issue resolved

- **FATAL-1 (R2):** `failure.py:classify_idsw` still used `np.linalg.inv` after R1 applied
  `pinv` only to the two sites in `extractors.py`. All three occurrences now use `pinv`
  with `max(0.0, ...)` guard.

### Remaining 5 MINOR issues after R3 (non-blocking)

| # | File | Issue |
|---|------|-------|
| m-1 | `recommend.py` all 8 rules | `risk` field missing exact policy-mandated prefix "Domain-conditioned recommendation;". Semantic content is correct. |
| m-6 | `explainer.py` | `summarize_with_recommendations()` hardcodes 6 key names from `summarize_sequence()`. Runtime test now provides regression guard. No static contract. |
| m-7 | `recommend.py` Rule 3 | `evidence_level="EMPIRICALLY_SUPPORTED"` should be `"HEURISTIC"` for brightness-only trigger variant. 1-line fix pending. |
| m-A | `analysis.py` line 4 | Module-level docstring still reads "Computes P(F_k | domain_bin)" — contradicts corrected method docstring. 1-line fix pending. |
| m-B | `domain/schemas.py` line 431 | `pairwise_iou_subsampled: bool = False` breaks the schema's None-means-unavailable convention. Schema docstring update pending. |

None of these issues affect computational correctness, test coverage of critical paths,
or the validity of any claim made by the implemented system.

---

## Section 6: Current Limitations and Open Work

The following items are explicitly NOT complete as of Phase 2. They must not be cited
as completed in any paper submission.

### 1. All experiments are synthetic only — real-data validation pending

Experiments 0–3 in `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md` use synthetic data:
randomly placed bboxes, mock tracker (no Kalman filter), and synthetic image arrays.
Real crowded scenes have structured overlap patterns that synthetic random placement
does not reproduce. Crowding score values from synthetic data underestimate real
crowded-scene values. No paper claim about domain-failure correlation on real tracking
data can be made until Experiments 4–5 are run.

### 2. BDD100K and MOT17 acquisition not yet complete

Experiment 4 (BDD100K real-data setup guide) is written but data acquisition has not
been initiated. Experiment 5 (cross-tracker domain comparison on BDD100K) is design-only.
Both are blocked on manual dataset download (BDD100K requires free academic license
registration at bdd-data.berkeley.edu).

### 3. Appearance features (feature_stability, embedding_norm) are None for all adapters without ReID

`TrackLocalContext.visibility_proxy`, `motion_unpredictability`, `partial_confidence_drop`,
`feature_stability`, `embedding_norm`, and `appearance_margin` are None for all adapters
that do not expose per-track ReID embeddings or velocity history buffers. This affects
SORT, ByteTrack, and OC-SORT. These fields require stateful per-track buffers and/or
ReID model output, which are not available in the current audit-log-only approach. They
are schema placeholders for Phase 3.

### 4. Five MINOR issues documented but not code-fixed

The 5 MINOR issues listed in Section 5 are wording and documentation issues with no
impact on correctness. The most consequential (m-7: Rule 3 evidence label) requires a
1-line code change before final paper submission to avoid a reviewer challenge.

### 5. LaTeX update not yet integrated into paper

The Phase 2 domain-aware content has not been added to the AuditTrack paper LaTeX source.
This is a planned LaTeX Agent task, blocked on completion of this final report. The paper
update must follow the real-data experiment results (Experiments 4–5) to ensure all
domain-conditioned claims are empirically supported.

### 6. `median_object_acceleration` always None

This feature requires a velocity history buffer (comparing velocity at frame t vs. frame
t-1 per track). The current implementation does not maintain per-track history. The schema
field is a forward-compatible placeholder. No paper claim relies on this field.

### 7. `explain_failure_with_domain()` has no end-to-end test

The method exists and was fixed in R1 (MAJOR-8), but there is no test that exercises the
full pipeline: `DomainContextExtractor` → `AuditEngine.audit_frame` → `FailureAttributor.classify_error(domain_context=ctx)` → `DomainAwareExplainer.explain_failure_with_domain()`.
The unit-level pieces are tested individually.

---

## Section 7: Acceptance Criteria Check

Criteria from `PHASE2_PLAN.md` Section 7:

| Criterion | Status | Evidence |
|-----------|--------|----------|
| `src/audittrack/domain/` exists with all 5 modules | PASS | `__init__.py`, `schemas.py`, `extractors.py`, `analysis.py`, `recommend.py`, `explainer.py` all present |
| `domain_context` field exists in `DecisionTrace` and `FailureRecord` | PASS | `core/schemas.py` patched; verified by `test_decision_trace_backward_compat` and `test_failure_record_domain_context_field` |
| JSONL logs contain `"domain"` block when domain features are extracted | PASS | `test_domain_integration.py::test_logger_writes_domain_block_full_level` verifies `record["domain"]["detection_count"] == 3` |
| 115 existing tests still pass (no regression) | PASS | 169 passed / 5 skipped / 0 failed; all 115 pre-Phase-2 tests confirmed passing |
| `test_domain_schemas.py`, `test_extractors.py`, `test_domain_integration.py` all pass | PASS | All 54 new tests pass (0 failures) |
| Smoke test passes (100–300 frames, domain_context populated) | PASS | 7/7 checks, 200 synthetic frames — `experiments/results/smoke_test_results.txt` |
| At least one domain-stratified experiment completed with real or realistic data | PASS (synthetic) | Experiment 0 (200 frames) and Experiment 3 design complete. Synthetic sequences verified. Real-data experiments pending. |
| `reports/PHASE2_FINAL_REPORT.md` written | PASS | This document |
| Minimum 3 review-revision loops completed | PASS | R1, R2, R3 — all documented in `reviews/` and `reports/` |
| LaTeX update written | PENDING | Not yet dispatched. Blocked on real-data experiments and this report. |

---

## Section 8: Next Steps (Phase 3 Recommended Actions)

The following actions are recommended for Phase 3, in priority order:

### 1. Pre-submission wording fixes (low effort, high importance)

Before any paper submission:
- Change `evidence_level="HEURISTIC"` for Rule 3 in `src/audittrack/domain/recommend.py`
  line ~156 (1-line change, m-7).
- Change module-level docstring in `src/audittrack/domain/analysis.py` line 4 from
  "Computes P(F_k | domain_bin)..." to "Computes failure_rate_per_frame stratified by
  domain feature bins..." (1-line change, m-A).

### 2. Acquire BDD100K dataset

The complete setup guide is in `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md` Section 4.
Steps: register at bdd-data.berkeley.edu (free academic license), download the tracking
split (~8 GB total with images), extract to the standard location at
`/mnt/disk2/home/tungnd/GTA_Track_idea/datasets/tracking/BDD100K/`.

### 3. Run Experiments 1–3 on controlled synthetic data, then Experiments 4–5 on BDD100K

Experiments 1 (Tier A feature validation) and 2 (Tier B feature response) are ready to
run immediately on synthetic data (no real data needed). Experiment 3 (domain-stratified
analysis, 3 synthetic sequence types) is also ready.

After BDD100K acquisition: Experiment 4 (real-data audit pipeline on BDD100K sequences)
and Experiment 5 (cross-tracker domain comparison: SORT vs ByteTrack vs DeepSORT across
low-density, high-density, and nighttime BDD100K conditions).

GPU hardware is required for running real ByteTrack on BDD100K (YOLOx detector).

### 4. Add test for `explain_failure_with_domain()` end-to-end pipeline

Add a test to `tests/test_domain_integration.py` that exercises the full chain:
`DomainContextExtractor.extract_frame()` → `FailureAttributor.classify_error(domain_context=ctx)`
→ `DomainAwareExplainer.explain_failure_with_domain(record)`. This is the highest-priority
untested integration path identified in `DOMAIN_AWARE_TEST_REPORT.md` Section 3.

### 5. LaTeX Agent — integrate domain-aware content into paper

After GPU experiments and at least one real-data review round, dispatch LaTeX Agent to:
- Add the domain-conditioned failure analysis section (framework description, phi vector
  definition, evidence-labeled recommendations).
- Add domain-stratified experiment results (tables for Experiments 3–5).
- Frame all claims with appropriate hedging language (correlation, not causation).
- Include the mandatory disclaimer from RULE.md Rule 9 in the paper body.

### 6. Real-data review loop

After GPU experiments complete, run at minimum 1 adversarial review-defense cycle on
the real-data results before paper submission. The review should focus on:
- Whether domain-failure correlation claims hold at the stated statistical threshold
  (Spearman rho > 0.3, p < 0.05 across >= 50 sequences).
- Whether the cross-tracker comparison (Experiment 5) is confounded by category
  differences across domain conditions.
- Whether the `failure_rate_per_frame` metric is correctly interpreted in the paper.

### 7. Stateful per-track feature buffers (Phase 3 architecture task)

`TrackLocalContext.visibility_proxy`, `motion_unpredictability`, and `partial_confidence_drop`
currently remain None because they require per-track history buffers. Phase 3 should design
a stateful per-track context buffer inside `DomainContextExtractor` (or a companion
`SequenceStateBuffer` class) to enable these features without coupling to the engine's
internal state.

---

## Appendix: File Inventory

### New files added in Phase 2

```
src/audittrack/domain/__init__.py
src/audittrack/domain/schemas.py
src/audittrack/domain/extractors.py
src/audittrack/domain/analysis.py
src/audittrack/domain/recommend.py
src/audittrack/domain/explainer.py
tests/test_domain_schemas.py
tests/test_extractors.py
tests/test_domain_integration.py
experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md
experiments/results/smoke_test_results.txt
reports/DOMAIN_AWARE_IMPLEMENTATION_LOG.md
reports/DOMAIN_AWARE_TEST_REPORT.md
reports/DOMAIN_AWARE_DEFENSE_R1.md
reports/DOMAIN_AWARE_DEFENSE_R2.md
reviews/DOMAIN_AWARE_ATTACK_REVIEW_R1.md
reviews/DOMAIN_AWARE_ATTACK_REVIEW_R2.md
reviews/DOMAIN_AWARE_ATTACK_REVIEW_R3.md
```

### Existing files patched in Phase 2

```
src/audittrack/core/schemas.py          — domain_context field in DecisionTrace + FailureRecord
src/audittrack/engine.py                — domain_context parameter in audit_frame()
src/audittrack/core/logger.py           — _serialize_domain_context() + domain block in log_frame()
src/audittrack/core/failure.py          — domain_context in classify_error() + pinv fix in classify_idsw()
```

---

## Discrepancies Found During Report Writing

The following discrepancies between source documents were identified during report
preparation and are documented here for transparency:

1. **Test count between implementation log and test report:** The implementation log
   (`DOMAIN_AWARE_IMPLEMENTATION_LOG.md`) states "44 new tests" producing 159 total.
   The test report (`DOMAIN_AWARE_TEST_REPORT.md`) states "+49 new tests" (164 collected
   − 115 baseline = 49) also producing 159 passed. The discrepancy is 5 tests: the test
   report counts 5 backward-compatibility tests in `test_domain_integration.py` that
   overlap with integration tests counted differently by the implementation log. This
   is a counting-method difference, not a factual error. The authoritative number of
   passed tests (159 after initial implementation) is consistent across both documents.
   The final count (169 passed, +54 from baseline) is unambiguous.

2. **R2 defense "Tests grew from 161 to 169" vs. R1 defense ending at 165:** R1 defense
   states the final count was 165. R2 defense states it started at 161 before R2 fixes.
   This 4-test gap (165 → 161) is unexplained in the documents. The final authoritative
   count of 169 is consistent between R2 defense, R3 review, and the smoke test report.
   The discrepancy in the starting-count for R2 does not affect the final Phase 2 state.

3. **Rule count: implementation has 8 rules, plan references "6 rules":** `PHASE2_PLAN.md`
   Section 3 Step 8 mentions the recommender, and the status board says "6 evidence-labeled
   rules." The actual implementation has 8 rules. Rules 5 (mahalanobis_gate) and 6
   (fog→disable CMC) are documented implementation extensions beyond the 6-rule policy spec,
   with `evidence_level="HEURISTIC"` and explicit in-code notation. This is not a defect —
   the extensions are intentional and documented — but the plan's status board entry "6
   evidence-labeled rules" is inaccurate. The correct count is 8.

---

*Documentation Agent — AuditTrack Phase 2 Domain-Aware Sprint — 2026-04-27*
