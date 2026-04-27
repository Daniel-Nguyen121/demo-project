# DOMAIN_AWARE_INITIAL_AUDIT: Comprehensive Pre-Extension Audit

**Document type:** Project Auditor Report — Domain-Aware Sprint Baseline
**Date:** 2026-04-27
**Auditor:** Domain-Aware AuditTrack Sprint Agent
**Scope:** Full codebase audit prior to adding domain-aware explanation capabilities

---

## Executive Summary

The core AuditTrack framework is substantially implemented and tested. Six of seven principal modules exist as real, working code with good test coverage. No domain-aware features exist anywhere in the codebase — not in schemas, not in the engine, not in the failure attributor, not in the logger. All domain analysis currently lives exclusively in Markdown design documents. The recommended integration strategy is a **hybrid approach**: add `Optional[FrameDomainContext]` fields to `DecisionTrace` (backward-compatible) and place all domain feature computation in a new `src/audittrack/domain/` subpackage that reads from existing record types without touching the engine's critical path.

---

## Section 1: Current Implementation Status

### 1.1 `schemas.py` — FULLY IMPLEMENTED

All dataclasses and enumerations used throughout the framework are present and correct.

**Enumerations:**
- `LogLevel` (FULL / COMPACT / SUMMARY / OFF) — implemented
- `FailureCategory` (11-member enum) — implemented
- `FAILURE_CAUSES` (ordered list of 11 strings) — implemented

**Dataclasses — all implemented, none domain-relevant:**

| Dataclass | Status | Domain-Relevant Fields |
|-----------|--------|----------------------|
| `Detection` | Fully implemented | `features` (appearance embedding) — only domain-adjacent field; no illumination, density, or weather context |
| `Track` | Fully implemented | `innovation`, `innovation_covariance` — motion-relevant; no domain context |
| `CostMatrix` | Fully implemented | None |
| `Match` | Fully implemented | None |
| `UnmatchedTrack` | Fully implemented | None |
| `UnmatchedDetection` | Fully implemented | None |
| `AssignmentResult` | Fully implemented | None |
| `LifecycleEvent` | Fully implemented | None |
| `CostDecomposition` | Fully implemented | None |
| `StageTrace` | Fully implemented | None |
| `DecisionTrace` | Fully implemented | **ZERO domain context fields.** No `scene_density`, no `occlusion_level`, no `illumination_quality`, no `domain_metadata`. |
| `FailureRecord` | Fully implemented | `dataset`, `sequence` (strings only — metadata tags, not domain features) |

**Key finding:** `DecisionTrace` is the natural attachment point for per-frame domain context. It currently has no `domain_context` field of any kind.

### 1.2 `engine.py` — FULLY IMPLEMENTED (with one known gap)

The `AuditEngine` class implements the complete audit pipeline: reading tracker state, cost decomposition, logging, and summarization.

**Hook availability for domain extension:**

| Hook Point | Exists? | Notes |
|------------|---------|-------|
| Before `audit_frame` body | Yes — trivial to add pre-processing | `audit_frame(frame_id)` could accept an optional `frame_image` or `domain_context` parameter |
| After `get_tracks()` / `get_detections()` — before decomposition | Yes | Domain features could be computed from detections/tracks at this point |
| After `DecisionTrace` construction — before `log_frame()` | Yes | Domain context could be attached to the trace object here |
| After `log_frame()` | Yes | Post-logging hook is trivially available |

**Known gap:** The engine processes only **one stage** even for multi-stage trackers. In `audit_frame`, the code calls `get_cost_matrix()` and `get_assignments()` once and appends a single `StageTrace`. The `BoTSORTAdapter` exposes `get_all_cost_matrices()` and `get_all_assignments()`, but the engine does not call these. This pre-existing limitation is unrelated to domain extension but should be noted.

**Profiler:** `OverheadProfiler` wraps key sections. Domain feature computation will need its own profiler segment to keep overhead measurements accurate.

### 1.3 `failure.py` — FULLY IMPLEMENTED

`FailureAttributor` implements the full 11-category rule-based taxonomy.

**Signal sources currently used:**

| Signal | Source | Used for |
|--------|--------|---------|
| GT bbox IoU | `iou_batch` from `utils/iou.py` | `detection_miss`, `detector_fn`, `detector_hallucination`, `double_detection` |
| GT visibility score | `gt_annotations['visibility']` | `occlusion` |
| IoU with other GT bboxes | `iou_single` pairwise | `occlusion` (overlap) |
| KF innovation + innovation covariance | `audit['innovation']`, `audit['innovation_covariance']` | `motion_surprise` |
| Appearance cost gap (top-2) | `audit['decompositions']` component costs | `appearance_ambiguity` |
| Best cost vs threshold | `audit['best_cost']`, `audit['threshold']` | `threshold_mismatch` |
| Detection confidence | `d.confidence` | `confidence_drop` |
| Distractor bbox overlap | `gt['distractor_bboxes']` | `background_confusion` |

**What is NOT used:** No illumination quality, no density estimate, no weather tag, no camera motion magnitude, no detector quality signal beyond raw confidence, no appearance embedding variance.

**Priority order is hard-coded:** The classification waterfall (`detection_miss > occlusion > motion_surprise > ...`) is fixed. Domain signals cannot currently influence priority ordering without modifying the classification logic directly.

### 1.4 `explain.py` — PARTIALLY IMPLEMENTED

`ExplanationGenerator` implements 5 out of 6 planned explanation modes (as specified in `EXPLANATION_HIERARCHY.md`).

**Implemented:**
- `explain_match(decomp)` — per-pair cost breakdown explanation
- `explain_unmatched_track(record)` — unmatched track reason
- `explain_unmatched_detection(record)` — unmatched detection reason
- `explain_lifecycle_event(event)` — lifecycle event narrative
- `explain_failure(record)` — failure record narrative
- `explain_frame(trace)` — full frame multi-line summary
- `summarize_sequence(traces)` — sequence-level aggregate statistics

**Not implemented:**
- Mode 5 (proxy explanation for partially opaque components) and Mode 6 (surrogate explanation) from `EXPLANATION_HIERARCHY.md` — explicitly reserved for future trackers.
- **Domain-aware explanation** — no method uses domain context; no method branches on scene type, density bin, illumination quality, or weather condition.
- No `DomainAwareExplainer` class or subclass of `ExplanationGenerator` exists anywhere.

**`summarize_sequence` gap:** Returns `dominant_component_distribution`, `mean_margin`, `std_margin`, and `low_margin_fraction`. No per-domain-bin breakdown, no density-stratified margin statistics.

### 1.5 `cost.py` — FULLY IMPLEMENTED

`CostDecompositionEngine` implements capability-aware masking and renormalization, per-pair decomposition, and margin computation. No domain signals are used or available to this module. The `BASE_WEIGHTS` dict is fixed at `{"iou": 0.50, "appearance": 0.35, "confidence": 0.15}` — domain context cannot currently modulate these weights at inference time.

### 1.6 `logger.py` — FULLY IMPLEMENTED

`AuditLogger` writes structured JSONL with four verbosity levels.

**Current JSONL record fields per frame (`decision_trace` type):**

| Field | Always Present | Notes |
|-------|---------------|-------|
| `type`, `frame_id`, `timestamp`, `tracker_name` | Yes | Identity fields |
| `scene.num_detections`, `scene.num_tracks`, `scene.num_confirmed_tracks`, `scene.num_tentative_tracks`, `scene.num_lost_tracks` | Yes | Scene summary — count-based only |
| `stages[].{stage, num_tracks, num_detections, num_matches, ...}` | Yes | Stage-level counts |
| `stages[].matches[].{track_id, detection_idx, cost, dominant_component, ...}` | Full/Compact | Cost decomposition detail |
| `lifecycle_events` | Full/Compact | Birth/death/confirm events |
| `timing.{audit_overhead_ms, total_tracker_ms}` | Yes | Timing |

**Missing from JSONL output:**
- No `domain_context` block anywhere in the schema
- No scene density estimate
- No illumination/weather tag
- No occlusion density
- No detector quality metrics
- No appearance feature quality signals

### 1.7 `base.py` — FULLY IMPLEMENTED

`AuditableTracker` abstract base class defines 7 abstract methods: `get_detections`, `get_tracks`, `get_cost_matrix`, `get_assignments`, `get_track_lifecycle_events`, `get_cost_component_names`, `get_cost_weights`, `get_assignment_stages`. None of these carry domain context. The interface is stable and complete.

### 1.8 `botsort_adapter.py` — FULLY IMPLEMENTED (with mock)

`BoTSORTAdapter` wraps the real BoT-SORT library (with graceful mock fallback). It correctly captures two-stage cost matrices, CMC matrix, appearance costs, and lifecycle events. One unique method `get_cmc_matrix()` exposes the affine camera motion transform — this is the closest existing code to domain-relevant scene context. **The CMC matrix is not currently forwarded to `DecisionTrace` or logged.**

---

## Section 2: What's Missing for Domain-Aware Extension

### 2.1 Scene / Crowd Density

**Currently computed:** `num_detections` and `num_tracks` are logged per frame. These are proxies for density but are not normalized to a per-area rate, not binned, and not used analytically.

**Not computed:** Object density (objects per unit image area), crowd density index, density bin classification ([sparse, moderate, dense, very_dense]).

**New code needed:**
- `domain/density.py`: function `compute_frame_density(detections: List[Detection], image_wh: Tuple[int,int]) -> float` using bbox count / image area.
- `domain/density.py`: function `classify_density_bin(density: float) -> str` with configurable thresholds.
- Pairwise object proximity matrix (for crowding index) — can build on `iou_batch` from `utils/iou.py`.

**Reusable:** `iou_batch` from `utils/iou.py` for pairwise overlap; `num_detections` from existing `DecisionTrace`.

### 2.2 Occlusion

**Currently computed:** `FailureAttributor` uses `gt_annotations['visibility']` and inter-GT IoU for failure classification. These are ground-truth-dependent signals available only offline.

**Not computed:** Per-frame occlusion density (how many detections have significant bbox overlap), online occlusion estimation without GT (inference from detection overlap), per-track occlusion status from detection history.

**New code needed:**
- `domain/occlusion.py`: function `estimate_occlusion_density(detections: List[Detection]) -> float` — fraction of detection pairs with IoU > threshold. Pure online computation.
- `domain/occlusion.py`: function `compute_inter_detection_overlap_matrix(detections: List[Detection]) -> np.ndarray` — reuses `iou_batch`.

**Reusable:** `iou_batch`, `iou_single` from `utils/iou.py`; `Detection.bbox` field.

### 2.3 Illumination / Weather

**Currently computed:** Nothing. Zero.

**Not computed:** Frame-level brightness, contrast, blur metric, rain/fog/night classification, any image-quality indicator.

**New code needed:**
- `domain/image_quality.py`: function `compute_frame_brightness(frame_image: np.ndarray) -> float` (mean pixel intensity).
- `domain/image_quality.py`: function `compute_laplacian_variance(frame_image: np.ndarray) -> float` (blur estimation — variance of Laplacian).
- `domain/image_quality.py`: function `estimate_contrast(frame_image: np.ndarray) -> float` (std of grayscale channel).
- `domain/image_quality.py`: function `classify_illumination_condition(brightness, contrast, blur_var) -> str` returning one of ["normal", "low_light", "overexposed", "blurry"].
- For weather: either a lightweight binary classifier (fog/rain/clear) or a proxy based on brightness + contrast combination.

**Important constraint:** All these functions require raw frame pixels as input (`np.ndarray`). The current `AuditEngine.audit_frame(frame_id: int)` signature does NOT pass frame pixels. This is the deepest integration gap: the engine would need `audit_frame(frame_id, frame_image=None)` to support illumination/weather features.

**Reusable:** None of the existing code is relevant here. Pure new computation.

### 2.4 Motion / Camera Motion

**Currently computed:** `BoTSORTAdapter.get_cmc_matrix()` exposes the CMC affine transform matrix. Track velocity is stored in `Track.velocity` (dx, dy, da, dh). `Track.innovation` and `Track.innovation_covariance` capture per-track motion surprise.

**Not computed:** Camera motion magnitude (scalar summary of the CMC matrix), scene-level motion homogeneity, object speed distribution, camera-motion vs. object-motion separation.

**New code needed:**
- `domain/motion.py`: function `cmc_matrix_to_magnitude(cmc: np.ndarray) -> float` — extract translation magnitude from 2x3 affine matrix.
- `domain/motion.py`: function `compute_mean_track_speed(tracks: List[Track]) -> float` — from `Track.velocity` where available.
- `domain/motion.py`: function `classify_camera_motion(cmc_magnitude: float) -> str` returning ["static", "pan", "zoom", "shake"].

**Reusable:** `Track.velocity`, `Track.innovation`, `Track.innovation_covariance` from existing schemas; CMC matrix from `BoTSORTAdapter` (adapter-specific, not in base interface).

### 2.5 Detector Quality

**Currently computed:** `Detection.confidence` is stored per detection. `FailureAttributor` uses minimum detection confidence as a signal for `confidence_drop`. The logger captures `detection_confidence` in unmatched detection records.

**Not computed:** Mean/std of detection confidence per frame, confidence distribution shape, proportion of low-confidence detections, detection confidence entropy.

**New code needed:**
- `domain/detector_quality.py`: function `compute_frame_detection_quality(detections: List[Detection]) -> Dict[str, float]` returning mean confidence, std confidence, low-conf fraction (conf < 0.5), min confidence.
- This function can build entirely on the `Detection.confidence` field already in schemas.

**Reusable:** `Detection.confidence` from `schemas.py`; basic numpy statistics only.

### 2.6 Appearance / ReID Quality

**Currently computed:** `Detection.features` stores the appearance embedding (Optional[np.ndarray]). `Track.features` stores the EMA track embedding. The `BoTSORTAdapter` extracts and updates embeddings. `FailureAttributor` uses appearance cost gap for `appearance_ambiguity` classification.

**Not computed:** Feature discriminability metric (ratio of intra-class vs inter-class embedding distance), feature variance across detections, "appearance quality score" per frame, ReID feature entropy.

**New code needed:**
- `domain/appearance.py`: function `compute_feature_discriminability(detections: List[Detection]) -> float` — pairwise cosine distance variance among detection features.
- `domain/appearance.py`: function `estimate_appearance_entropy(features: np.ndarray) -> float` — entropy of cosine distance distribution.
- These functions only work when `Detection.features is not None` (i.e., ReID-capable trackers).

**Reusable:** `Detection.features` from schemas; numpy cosine distance computation.

### 2.7 Domain Metadata

**Currently computed:** `FailureRecord` stores `dataset` and `sequence` as string labels. `AuditLogger.log_header` logs `dataset` and `sequence`. These are identity tags, not structured domain descriptors.

**Not computed:** Structured domain tag (e.g., `{"scenario": "pedestrian_crossing", "time_of_day": "night", "camera_type": "static"}`), domain distance from training distribution, domain shift severity score.

**New code needed:**
- `domain/metadata.py`: `@dataclass class DomainMetadata` with fields like `scenario_type`, `camera_motion_type`, `time_of_day`, `weather_condition`, `object_category`.
- A configuration-driven loading mechanism to attach domain metadata at the sequence level.

**Reusable:** Existing string `dataset` / `sequence` tags; the JSONL logger's `log_header` (can be extended to log domain metadata once per session).

---

## Section 3: Integration Risk Assessment

### 3.1 Adding `domain_context: Optional[FrameDomainContext]` to `DecisionTrace`

**Risk: LOW**

`DecisionTrace` is a `@dataclass`. Adding an optional field with a default of `None` is backward-compatible for all existing code because:
- No code iterates over `DecisionTrace` fields by name except the logger.
- The logger in `log_frame()` serializes fields explicitly by name — adding a new optional field requires adding one `if trace.domain_context is not None:` block.
- All existing tests in `test_schemas.py`, `test_integration.py`, etc. use `DecisionTrace(frame_id=...)` with keyword arguments; a new optional field with `default=None` will not break any existing instantiation.
- `ExplanationGenerator.summarize_sequence()` iterates over `trace.stages` only — unaffected.

**What could go wrong:** If any code does `dataclasses.asdict(trace)` or `dataclasses.fields(trace)` and the consuming code does not handle unknown fields, it may fail. A search of the codebase found no such usage; the logger serializes manually.

### 3.2 Adding Domain Feature Computation Before/After the Main Tracking Step

**Risk: LOW to MEDIUM**

The `engine.audit_frame(frame_id: int)` signature currently takes only `frame_id`. Adding `frame_image: Optional[np.ndarray] = None` as an optional parameter is backward-compatible at the call site. Existing tests call `engine.audit_frame(frame_id)` with no additional arguments — these will continue to work.

**Medium risk area:** The `OverheadProfiler` currently measures `read_state`, `decompose`, and `log` segments. Adding a `domain_compute` segment will change the overhead measurement — the `audit_overhead_ms` field in `DecisionTrace` will become larger when domain features are computed. If experiments have been run that use `audit_overhead_ms` as a baseline, those numbers will change. Experiments are currently described in design documents only (no results exist), so this is not yet a practical risk.

**What could break:** If domain feature computation raises an exception (e.g., `frame_image` is passed but has unexpected shape), and the exception propagates out of `audit_frame`, the logger will not have written the frame record. The engine currently wraps the cost decomposition step in a `try/except` but does NOT wrap the full frame. Adding domain computation without a similar guard could cause silent data loss in the JSONL log.

### 3.3 Extending `FailureAttribution` to Include Domain Signals

**Risk: MEDIUM**

`FailureAttributor.classify_error()` currently takes `error`, `gt_annotations`, `detections`, `audit_log`, and metadata strings. Adding an optional `domain_context` parameter is backward-compatible.

**Medium risk:** The 11-category priority waterfall (`detection_miss > occlusion > motion_surprise > ...`) is hard-coded in `classify_idsw()`. Domain signals could plausibly reorder this priority (e.g., under confirmed fog conditions, `appearance_ambiguity` should be elevated above `occlusion`). Changing the priority order for domain-conditioned paths would require modifying `classify_idsw()` logic, which is tested by `test_failure.py`. Any priority change will break some existing tests — specifically `test_occlusion_low_visibility` and `test_detection_miss` if domain conditioning changes which branch fires first.

**Additional risk:** The `validate_taxonomy()` method builds a logistic regression on `FAILURE_CAUSES`. If domain context is used to introduce new sub-categories or re-label existing failures, the feature matrix construction in `validate_taxonomy()` would need updating.

### 3.4 Adding a `DomainAwareExplainer` Class Wrapping `ExplanationGenerator`

**Risk: LOW**

`ExplanationGenerator` is a plain Python class with no inheritance hierarchy, no singleton pattern, and no global state. A `DomainAwareExplainer` can safely inherit from it or wrap it via composition.

**Inheritance approach:** `class DomainAwareExplainer(ExplanationGenerator)` — override `explain_frame()` and `summarize_sequence()` to accept and use domain context. All existing methods remain callable without modification. Risk is LOW because `ExplanationGenerator` has no `__init__` with required arguments.

**Wrapping approach:** `DomainAwareExplainer(explainer: ExplanationGenerator)` — delegates to the wrapped instance, adds domain-aware methods. Risk is also LOW.

**What could break:** The `AuditEngine` instantiates `ExplanationGenerator` directly as `self.explainer = ExplanationGenerator()`. If the domain-aware version is to be used in the engine, either the engine's `__init__` must accept an optional `explainer` parameter, or the default instantiation must be changed. Changing the default would break `test_integration.py`'s `TestIntegration.test_summary_statistics` which verifies `engine.get_summary()` output structure — but only if the `DomainAwareExplainer.summarize_sequence()` returns different keys.

---

## Section 4: Reusable Utilities

The following existing code can be directly used or built upon by domain feature computation:

| Component | File | How Domain Code Reuses It |
|-----------|------|--------------------------|
| `iou_batch(bboxes_a, bboxes_b)` | `utils/iou.py` | Pairwise overlap for occlusion density, crowd proximity matrix |
| `iou_single(bbox_a, bbox_b)` | `utils/iou.py` | Single-pair overlap checks in occlusion estimation |
| `tlwh_to_tlbr`, `tlbr_to_tlwh`, `xyxy_to_xywh`, etc. | `utils/bbox.py` | Format conversion when processing raw frame detections for density/occlusion |
| `Detection.bbox`, `Detection.confidence`, `Detection.features` | `core/schemas.py` | Inputs to density, detector quality, and appearance quality functions |
| `Track.velocity`, `Track.innovation`, `Track.innovation_covariance` | `core/schemas.py` | Inputs to motion characterization functions |
| `DecisionTrace.num_detections`, `DecisionTrace.num_tracks` | `core/schemas.py` | Fast proxy for density without recomputing |
| `CostDecomposition.component_costs['appearance']` | `core/schemas.py` | Appearance cost gap for discriminability proxy |
| `BoTSORTAdapter.get_cmc_matrix()` | `adapters/botsort_adapter.py` | CMC affine matrix for camera motion magnitude |
| `_NumpyEncoder` | `core/logger.py` | JSON serialization of numpy arrays in domain context records |
| `CrossTrackerProfile` | `analysis/cross_tracker.py` | Can be extended with domain metadata fields for cross-domain comparison |
| `FailureAttributor.iou_threshold`, `occlusion_visibility_threshold` | `core/failure.py` | Threshold constants reusable in domain-conditioned classification |

**Utility gaps:** There is no existing cosine distance utility. For appearance discriminability computation, new code must implement `1 - (A @ B.T) / (||A|| * ||B||)`. There is no existing image-processing utility (brightness, Laplacian, contrast) — these must be added from scratch.

---

## Section 5: Recommended Architecture Decision

**Recommendation: Option C — Hybrid Approach**

Specifically:

1. **Extend `DecisionTrace` in-place** (Option A, partial): Add a single optional field `domain_context: Optional['FrameDomainContext'] = None` to `DecisionTrace` in `schemas.py`. This is the correct place because `DecisionTrace` is the per-frame record that all downstream code (logger, explainer, failure attributor) consumes. The extension is backward-compatible (default `None`).

2. **Create a parallel domain subpackage** (Option B, partial): Create `src/audittrack/domain/` with the following structure:
   ```
   src/audittrack/domain/
       __init__.py
       schemas.py          # FrameDomainContext dataclass, DomainMetadata dataclass
       density.py          # compute_frame_density, classify_density_bin
       occlusion.py        # estimate_occlusion_density, compute_inter_detection_overlap_matrix
       image_quality.py    # compute_frame_brightness, compute_laplacian_variance, etc.
       motion.py           # cmc_matrix_to_magnitude, compute_mean_track_speed
       detector_quality.py # compute_frame_detection_quality
       appearance.py       # compute_feature_discriminability
       metadata.py         # DomainMetadata dataclass and loader
   ```
   This subpackage reads from existing `Detection`, `Track`, and `CostDecomposition` records. It does NOT import from `engine.py` or `logger.py` (one-way dependency). The domain subpackage is a **leaf-adjacent** module — it imports from `core/schemas.py` and `utils/` only.

3. **Do NOT touch the engine's critical path for domain computation** (reject pure Option A): Domain feature computation should NOT be integrated inline into `audit_frame()`. Instead, provide a `DomainContextExtractor` class in `domain/` that the user can call externally and pass results to `audit_frame(frame_id, domain_context=...)`. This keeps the engine's overhead measurement clean and keeps domain features optional.

**Justification with code references:**

- `engine.py` line 91: `def audit_frame(self, frame_id: int) -> DecisionTrace:` — adding `domain_context: Optional[FrameDomainContext] = None` as a keyword argument is one line change with zero risk.
- `schemas.py` line 221: `DecisionTrace` dataclass — adding one optional field at the end is the minimal change needed.
- `logger.py` lines 159-190: `log_frame()` manually serializes each field by name. The logger needs one new conditional block for `domain_context`. This is contained and testable.
- The `domain/` subpackage is entirely new code with no risk of breaking existing tests, because existing tests never import from `domain/`.

---

## Section 6: What Cannot Be Tested Without Real Data

### Requires Real Video Frames (cannot use synthetic/mock)

| Feature | Why It Requires Real Frames |
|---------|----------------------------|
| Frame brightness computation | Requires actual pixel values from captured video |
| Blur estimation (Laplacian variance) | Requires actual texture/edge information in image |
| Contrast measurement | Requires actual pixel distribution |
| Fog/rain/night classification | Requires actual weather-induced visual patterns |
| Motion blur detection | Requires actual motion artifacts in image |
| Illumination condition classification | Requires actual lighting conditions |

### Requires Real Tracker Outputs (real cost matrices, assignments)

| Feature | Why It Requires Real Tracker Outputs |
|---------|-------------------------------------|
| Appearance discriminability on real scenes | `Detection.features` are random vectors in mock tracker; real ReID embeddings required |
| Camera motion magnitude from CMC | Mock CMC is identity matrix; real ECC/optical-flow output required |
| Domain shift signatures in cost distributions | Requires real cost matrices from actual tracker runs |
| Dominant component shift under environmental degradation | Requires real cost component values under degraded conditions |

### Requires Real Ground Truth (offline analysis only)

| Feature | Why It Requires Ground Truth |
|---------|------------------------------|
| Failure attribution classification | `gt_annotations['visibility']`, `gt_annotations['bbox']`, `gt_annotations['gt_bboxes']` |
| AUROC validation of failure taxonomy | Requires GT to label IDSW events for training logistic regression |
| Domain-conditioned failure profile comparison | Requires GT-attributed failure records per domain |
| Cross-domain failure shift quantification | Requires GT from MOT17, DanceTrack, BDD100K |

### Testable with Synthetic / Mock Data

| Feature | How to Test with Mocks |
|---------|----------------------|
| `FrameDomainContext` dataclass instantiation | Direct construction with synthetic values |
| `compute_frame_density(detections, image_wh)` | Synthetic `Detection` list with known bboxes; expected density = count/area |
| `estimate_occlusion_density(detections)` | Overlapping synthetic bboxes; expected fraction computable analytically |
| `compute_frame_detection_quality(detections)` | Synthetic confidence values; mean/std/fraction are deterministic |
| Domain context field in `DecisionTrace` serialization | Mock `FrameDomainContext`; verify JSONL output contains the field |
| `DomainAwareExplainer` explanation strings | Synthetic domain context + existing mock tracker; verify string content |
| Priority-ordering changes in `FailureAttributor` with domain context | Synthetic `error` dict + synthetic domain context; verify cause |
| `cmc_matrix_to_magnitude(cmc_matrix)` | Synthetic affine matrix with known translation; verify magnitude |
| `compute_feature_discriminability(detections)` | Synthetic feature vectors (e.g., orthogonal unit vectors for high discriminability, identical vectors for zero discriminability) |

---

## Section 7: Supplementary Findings

### 7.1 Pre-Existing Code Issues (Not Domain-Related)

1. **Multi-stage engine gap:** `audit_frame()` calls `get_cost_matrix()` and `get_assignments()` once and ignores that `BoTSORTAdapter` has `get_all_cost_matrices()` returning two stages. Only Stage 1 is audited for multi-stage trackers.

2. **Exception swallowing:** The `try/except Exception: pass` block in `audit_frame()` (lines 132-141) silently drops cost decomposition failures. If the cost matrix is malformed, the `stages` list will be empty with no warning in the log.

3. **`ExplanationGenerator` in engine:** `self.explainer = ExplanationGenerator()` is constructed but only used via `engine.get_summary()` which calls `self.explainer.summarize_sequence()`. The per-frame `explain_frame()` method is never called by the engine itself — it is available as a utility only.

### 7.2 Test Coverage Assessment

**10 test files exist:**
- `test_schemas.py` — covers all dataclass instantiation and enumeration values. Domain fields not tested (none exist).
- `test_cost.py` — covers `CostDecompositionEngine` weight computation and decomposition.
- `test_weighting.py` — covers `effective_weights` and renormalization.
- `test_logger.py` — covers JSONL output at all four log levels.
- `test_failure.py` — covers 5 failure categories with mock data. Missing: `threshold_mismatch`, `appearance_ambiguity`, `confidence_drop`, `motion_surprise` tests.
- `test_explain.py` — covers all `ExplanationGenerator` methods.
- `test_integration.py` — covers full pipeline with mock tracker at FULL log level; IoU-only tracker; summary statistics.
- `test_adapters.py` — covers adapter behavior (content not read but file exists).
- `conftest.py` — shared fixtures including `MockTracker`, `sample_cost_matrix`, `sample_assignments`.
- `__init__.py` — empty.

**Coverage gaps relevant to domain extension:** No test exercises `domain_context` fields (none exist). No test exercises illumination, density, or weather features. No test exercises domain-conditioned failure classification.

### 7.3 Analysis Subpackage Status

- `analysis/cross_tracker.py` — `CrossTrackerComparator` is fully implemented and can produce cross-tracker comparison JSON. It does NOT accept or use domain metadata when grouping failure profiles.
- `analysis/faithfulness.py` — exists but not read; likely implements XAI evaluation metrics (AR, EC, CP, AUROC) from `GTA_XAI_EVAL.md`.
- `analysis/visualization.py` — exists but not read; likely implements failure profile bar charts.
- `io/readers.py`, `io/writers.py`, `io/converters.py` — exist but not read; likely implement the Python API described in `AUDIT_OUTPUT_SPEC.md` Section 8.

### 7.4 Theory-Code Alignment

The theory documents are strong and well-developed:
- `DOMAIN_SHIFT_COST_ANALYSIS.md` contains quantitative predictions (e.g., "E[C_app | same_id] increases by ~30-60% under fog") that are testable with AuditTrack's existing cost logging — no new code is needed to collect the raw signals, only new analysis scripts to compute statistics over logged cost values.
- `TRACKER_CAPABILITY_ANALYSIS.md` describes the "failure fingerprint" hypothesis with expected failure profiles per tracker — these are testable with existing `FailureAttributor` output if ground truth is available.
- `PARAMETER_TO_FAILURE_ANALYSIS.md` describes parameter sweep experiments that are fully testable with existing code — no new features needed.
- **Gap:** None of the theory documents' domain shift predictions (cost distribution shifts, dominant component shifts, margin compression) can be tested without real multi-domain datasets run through the existing pipeline.

---

*End of DOMAIN_AWARE_INITIAL_AUDIT. Prepared by the Domain-Aware AuditTrack Sprint Agent, 2026-04-27.*
