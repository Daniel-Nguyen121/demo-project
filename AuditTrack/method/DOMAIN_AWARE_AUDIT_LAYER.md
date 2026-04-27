# DOMAIN_AWARE_AUDIT_LAYER.md — Integration Architecture for the Domain-Aware Layer

**Document type:** Architecture design (implementer-ready)
**Author:** Architecture Agent
**Date:** 2026-04-27
**Status:** APPROVED FOR IMPLEMENTATION
**Audience:** Coder Agent (primary), Tester Agent, Reviewer Agent

**Source documents (all decisions traceable to these):**
- `src/audittrack/core/schemas.py` (existing code)
- `src/audittrack/engine.py` (existing code)
- `src/audittrack/core/failure.py` (existing code)
- `src/audittrack/core/logger.py` (existing code)
- `src/audittrack/core/explain.py` (existing code)
- `method/DOMAIN_CONTEXT_FEATURES.md` (feature specifications)
- `theory/DOMAIN_AWARE_THEORY.md` (theoretical basis)
- `PHASE2_PLAN.md` (constraints and implementation order)
- `RULE.md` (operating rules, especially Rules 4, 6, 9)

---

## Section 1: Module Structure

### 1.1 Complete Directory Tree

```
src/audittrack/
├── core/
│   ├── schemas.py          ← PATCH: add domain_context to DecisionTrace + FailureRecord
│   ├── base.py             (unchanged)
│   ├── cost.py             (unchanged)
│   ├── failure.py          (unchanged — waterfall logic untouched)
│   ├── explain.py          (unchanged — DomainAwareExplainer lives in domain/, not here)
│   └── logger.py           ← PATCH: add domain block serialization in log_frame()
├── domain/                 ← NEW SUBPACKAGE (all new files)
│   ├── __init__.py         ← exposes: FrameDomainContext, DomainContextExtractor,
│   │                                   DomainConditionedAnalyzer, DomainParameterRecommender,
│   │                                   DomainAwareExplainer
│   ├── schemas.py          ← FrameDomainContext, TrackLocalContext, SequenceDomainProfile,
│   │                          DomainMetadata, ParameterRecommendation, and all enums
│   ├── extractors.py       ← TierAExtractor, TierBExtractor, TierCExtractor,
│   │                          DomainContextExtractor (top-level compositor)
│   ├── analysis.py         ← DomainConditionedAnalyzer
│   ├── recommend.py        ← DomainParameterRecommender, ParameterRecommendation
│   └── explainer.py        ← DomainAwareExplainer (wraps ExplanationGenerator)
└── engine.py               ← PATCH: audit_frame() accepts optional domain_context kwarg
```

### 1.2 What Each File Contains

**`domain/__init__.py`**
- Imports and re-exports the six primary public names listed above.
- No logic; solely controls the public API surface.
- This file is the only import target for users who do `from audittrack.domain import ...`.

**`domain/schemas.py`**
- Enums: `ObservabilityTier`, `WeatherLabel`, `SceneType`, `TimeOfDay`
- Dataclasses: `DomainMetadata`, `TrackLocalContext`, `FrameDomainContext`, `SequenceDomainProfile`
- Also: `ParameterRecommendation` (required by `recommend.py`; placed here to avoid circular import between `recommend.py` and `analysis.py`)
- Zero imports from `audittrack.core` (pure data definitions with stdlib and numpy only)
- Zero imports from any other `domain/` module (this file is the leaf)

**`domain/extractors.py`**
- `TierAExtractor`: Scene/density features from D, T, C only (no image, no GT). Stateful: maintains Welford streaming mean for `relative_detection_density` and per-track history buffers for `partial_object_confidence_drop`, velocity-history-based features.
- `TierBExtractor`: Illumination/motion features requiring `np.ndarray` image. Stateless except for storing the previous frame for optical flow computation.
- `TierCExtractor`: GT-requiring features (`gt_occlusion_ratio`, `recall_proxy`). Stateless.
- `DomainContextExtractor`: Top-level compositor. Constructs and calls Tier A/B/C extractors. Single method `extract_frame()` returns `FrameDomainContext`.
- Imports: `from .schemas import FrameDomainContext, TrackLocalContext, DomainMetadata`; `from ..core.schemas import Detection, Track, CostMatrix`; `from ..utils.iou import iou_batch`

**`domain/analysis.py`**
- `DomainConditionedAnalyzer`: Accepts lists of `FailureRecord` and `DecisionTrace`; the `domain_context` attribute on each trace provides the features for stratification.
- Methods: `compute_failure_rates()`, `compute_sequence_profile()`, `stratify_by_feature()`
- Imports: `from .schemas import FrameDomainContext, SequenceDomainProfile`; `from ..core.schemas import FailureRecord, DecisionTrace`

**`domain/recommend.py`**
- `DomainParameterRecommender`: Rule-based engine that maps a `SequenceDomainProfile` to a list of `ParameterRecommendation` objects.
- Imports: `from .schemas import SequenceDomainProfile, ParameterRecommendation`

**`domain/explainer.py`**
- `DomainAwareExplainer`: Wraps (does NOT subclass) `ExplanationGenerator`. Adds domain-conditioned narrative section to explanations.
- Imports: `from ..core.explain import ExplanationGenerator`; `from ..core.schemas import DecisionTrace, FailureRecord`; `from .schemas import FrameDomainContext`

### 1.3 Import Graph

The rule is: `domain/` imports FROM `core/` and `utils/`; `core/` does NOT import FROM `domain/`.

```
domain/schemas.py
    <- stdlib only (dataclasses, enum, typing) + numpy
    <- NO imports from audittrack at all

domain/extractors.py
    <- domain/schemas.py
    <- core/schemas.py (Detection, Track, CostMatrix)
    <- utils/iou.py

domain/analysis.py
    <- domain/schemas.py (FrameDomainContext, SequenceDomainProfile)
    <- core/schemas.py (FailureRecord, DecisionTrace)

domain/recommend.py
    <- domain/schemas.py (SequenceDomainProfile, ParameterRecommendation)

domain/explainer.py
    <- core/explain.py (ExplanationGenerator)
    <- core/schemas.py (DecisionTrace, FailureRecord)
    <- domain/schemas.py (FrameDomainContext)

domain/__init__.py
    <- domain/schemas.py
    <- domain/extractors.py
    <- domain/analysis.py
    <- domain/recommend.py
    <- domain/explainer.py

engine.py
    <- domain/ (OPTIONAL: only when caller passes domain_context)
    <- engine.py does NOT import domain/ at module level (import remains in core/)

core/schemas.py
    <- NOTHING from domain/ (never)

core/failure.py
    <- NOTHING from domain/ (never)

core/logger.py
    <- NOTHING from domain/ (serialization uses duck-typing on object fields)

core/explain.py
    <- NOTHING from domain/ (never)
```

**Enforcement rule for Coder Agent:** Run `grep -r "from.*domain" src/audittrack/core/` after every code change. The output must be empty. Any hit is an architectural violation.

---

## Section 2: Patch Specifications for Existing Files

### 2.1 core/schemas.py — Adding `domain_context` to `DecisionTrace`

**Where to add:** At the END of the `DecisionTrace` dataclass body, after `total_tracker_ms`, before the class closes.

**Exact field to add:**
```python
    # Domain context: populated by DomainContextExtractor when domain analysis is enabled.
    # Type is `object` (not a typed forward reference) to avoid circular imports because
    # domain/schemas.py must not be imported by core/schemas.py.
    # When None, all existing behavior is unchanged (Rule 6: backward compatibility).
    domain_context: object = None
```

**Why `object = None` instead of `Optional["FrameDomainContext"]`:**
The `FrameDomainContext` type lives in `domain/schemas.py`. Importing it in `core/schemas.py` would create a direct dependency from `core/` to `domain/`, violating the import rule established in Section 1.3. Using `object = None` means:
- No import of `domain/schemas.py` is needed in `core/schemas.py`
- `mypy` will accept `object` as a valid type annotation (it is the base type)
- Runtime behavior is identical: the field holds `None` or a `FrameDomainContext` instance
- Code that accesses `trace.domain_context` and needs the full type can import `FrameDomainContext` separately in its own scope

**Placement in class body (line reference):** The current final field is `total_tracker_ms: float = 0.0` at approximately line 241. The new field goes immediately after that line, before the class ends.

### 2.2 core/schemas.py — Adding `domain_context` to `FailureRecord`

**Where to add:** At the END of the `FailureRecord` dataclass body, after `sequence`, before the class closes.

**Exact field to add:**
```python
    # Domain context: propagated from DecisionTrace.domain_context at attribution time.
    # Contains the FrameDomainContext for the frame where this failure occurred.
    # Type is `object` for the same circular-import reason as DecisionTrace.domain_context.
    domain_context: object = None
```

**Placement:** The current final field is `sequence: str = ""` at approximately line 259. The new field goes immediately after.

**No changes to any other fields in either dataclass.** All existing fields keep their current names, types, defaults, and ordering. Existing code constructing `DecisionTrace(...)` or `FailureRecord(...)` by keyword argument continues to work without modification.

### 2.3 engine.py — Patching `audit_frame()`

**Exact signature change:**
```python
def audit_frame(
    self,
    frame_id: int,
    domain_context: object = None,
) -> DecisionTrace:
```

**Backward compatibility:** The new `domain_context` parameter has a default of `None`. All existing callers using `engine.audit_frame(frame_id)` continue to work without any changes.

**Where to attach domain_context to the trace:**
Insert the following block immediately before the `# ----- log -----` comment (which is at approximately line 169 of the current engine.py), i.e., after the `DecisionTrace` is constructed and before `self.logger.log_frame(trace)` is called:

```python
        # Attach domain context if provided (domain layer is optional per Rule 6)
        if domain_context is not None:
            trace.domain_context = domain_context
```

**Error handling:** If the caller's domain extraction raises an exception BEFORE calling `audit_frame()`, that is the caller's responsibility to handle. The engine itself does not call any domain extractor — it only receives the pre-computed `domain_context` as an argument. This keeps the engine clean and testable independently of the domain layer.

However, the engine's existing `try/except Exception: pass` block at lines 132-141 (around cost matrix decomposition) already provides a safe fallback pattern. The domain_context attachment happens OUTSIDE this try/except because it is a simple field assignment that cannot raise.

**No other changes to `audit_frame()`.** The rest of the method body is unchanged.

### 2.4 core/logger.py — Adding Domain Block Serialization

**Where to add:** In `log_frame()`, after the `record["timing"]` block and before the call to `self._write(record)`. The exact insertion point is after line 190 in the current file (`self._write(record)` is line 190, so insert before it).

**Exact code to add:**
```python
        # Domain context block — included when domain_context is populated on the trace.
        # Uses duck-typing (hasattr + getattr) so logger.py never imports domain/schemas.py.
        # The _NumpyEncoder already handles np.ndarray conversion, so numpy fields serialize.
        if getattr(trace, "domain_context", None) is not None:
            dc = trace.domain_context
            record["domain"] = _serialize_domain_context(dc)
```

**New helper method to add to `AuditLogger` class (private):**
```python
    @staticmethod
    def _serialize_domain_context(dc: object) -> dict:
        """
        Serialize a FrameDomainContext (or any domain context object) to a JSON-safe dict.

        Uses __dict__ for dataclass instances; falls back to str() for unknown types.
        Numpy arrays in dc fields are handled by _NumpyEncoder at write time.
        """
        try:
            # dataclass instances have __dataclass_fields__; use asdict-like approach
            # without importing dataclasses.asdict (which recurses and copies)
            raw = {}
            for key, val in vars(dc).items():
                if val is None:
                    raw[key] = None
                elif isinstance(val, dict):
                    raw[key] = val  # will be JSON-serialized by _NumpyEncoder
                elif hasattr(val, "__dataclass_fields__"):
                    # nested dataclass (e.g., list of TrackLocalContext)
                    raw[key] = {k2: v2 for k2, v2 in vars(val).items()}
                else:
                    raw[key] = val
            return raw
        except Exception:
            return {"serialization_error": str(dc)}
```

**Which log levels include the domain block:**
- `FULL`: always included (complete domain context)
- `COMPACT`: always included (same; domain context is a scalar-heavy compact summary)
- `SUMMARY`: NOT included (SUMMARY is counts-only; domain would add significant payload)
- `OFF`: not applicable (nothing is written)

**Implementation note:** Add a log-level gate around the domain block:
```python
        if getattr(trace, "domain_context", None) is not None:
            if self.log_level in (LogLevel.FULL, LogLevel.COMPACT):
                record["domain"] = AuditLogger._serialize_domain_context(trace.domain_context)
```

**Example JSON output block (FULL level):**
```json
{
  "type": "decision_trace",
  "frame_id": 42,
  "timestamp": 1714220400.123,
  "tracker_name": "ByteTrackAdapter",
  "scene": {"num_detections": 8, "num_tracks": 7, ...},
  "stages": [...],
  "lifecycle_events": [...],
  "timing": {"audit_overhead_ms": 0.82, "total_tracker_ms": 0.0},
  "domain": {
    "frame_id": 42,
    "tier": "A",
    "detection_count": 8,
    "track_count": 7,
    "tentative_track_count": 0,
    "object_density": 0.043,
    "relative_detection_density": 1.14,
    "crowding_score": 0.031,
    "iou_max": 0.12,
    "iou_mean": 0.006,
    "iou_p90": 0.04,
    "iou_nonzero_frac": 0.18,
    "cost_matrix_size": 56,
    "cost_matrix_aspect": 0.875,
    "low_margin_fraction": 0.14,
    "assignment_ambiguity_rate": 0.0,
    "bbox_overlap_rate": 0.125,
    "occlusion_iou_ratio_03": 0.0,
    "occlusion_iou_ratio_05": 0.0,
    "median_object_speed": 4.2,
    "median_object_acceleration": 0.8,
    "mean_detection_confidence": 0.71,
    "low_confidence_ratio": 0.0,
    "brightness_mean": null,
    "brightness_std": null,
    "rms_contrast": null,
    "sharpness_laplacian": null,
    "fog_haze_proxy": null,
    "rain_proxy": null,
    "night_proxy": null,
    "gt_occlusion_ratio": null,
    "track_local_contexts": [],
    "metadata": null
  }
}
```

Note: `null` values correspond to `None` (Tier B and C features not computed when image/GT not provided).

---

## Section 3: domain/schemas.py Specification

See **Document 2: DOMAIN_CONTEXT_SCHEMA.md** for the complete, copy-paste-ready Python code.

The structure is summarized here for quick reference:

**Enums (4):**
- `ObservabilityTier` — values: A, B, C, D (mirrors DOMAIN_AWARE_THEORY.md Section 3.1)
- `WeatherLabel` — values: CLEAR, FOG, RAIN, NIGHT, UNKNOWN
- `SceneType` — values: INDOOR, OUTDOOR_STATIC, OUTDOOR_MOVING_CAMERA, UNKNOWN
- `TimeOfDay` — values: DAY, DUSK_DAWN, NIGHT, UNKNOWN

**Dataclasses (5):**
- `DomainMetadata` — sequence-level metadata (image_width, image_height, fps, scene_type, weather_label, time_of_day)
- `TrackLocalContext` — per-track domain features (track_id, local_neighborhood_density, occlusion_streak_duration, partial_confidence_drop, motion_unpredictability, kalman_innovation_norm, visibility_proxy)
- `FrameDomainContext` — complete per-frame feature set (all Tier A, B, C, D fields; track_local_contexts list; metadata reference)
- `SequenceDomainProfile` — sequence-level aggregated domain summary (means, stds, failure rate stratifications)
- `ParameterRecommendation` — one recommendation from the recommender engine

All fields use `= None` as default to guarantee backward compatibility (Rule 6).

---

## Section 4: domain/extractors.py Specification

### 4.1 `TierAExtractor` — Audit-Log-Only Features

**Inputs:** D, T, C (from `core/schemas.py`), optional `AssignmentResult`
**State maintained across frames:**
- `_frame_count: int` — for Welford streaming mean
- `_mean_det_count: float` — Welford running mean of detection count
- `_confidence_history: Dict[int, deque]` — per track_id, deque(maxlen=10) of past confidences
- `_velocity_history: Dict[int, deque]` — per track_id, deque(maxlen=3) of (dx, dy) pairs

**Public API:**
```python
class TierAExtractor:
    def __init__(self, margin_threshold: float = 0.15, density_radius_px: float = 100.0):
        ...

    def extract(
        self,
        frame_id: int,
        detections: List[Detection],
        tracks: List[Track],
        cost_matrix: Optional[CostMatrix] = None,
        assignment_result: Optional[AssignmentResult] = None,
        image_hw: Optional[Tuple[int, int]] = None,
    ) -> Dict[str, object]:
        """
        Returns a flat dict of Tier A feature name -> value.
        All values are float, int, or None (np.nan for undefined).
        Modifies internal state (Welford mean, history buffers).
        """

    def reset(self) -> None:
        """Reset all stateful buffers (call between sequences)."""
```

**Features computed:** `detection_count`, `track_count`, `tentative_track_count`, `object_density`, `relative_detection_density`, `crowding_score`, `iou_max`, `iou_mean`, `iou_p90`, `iou_nonzero_frac`, `cost_matrix_size`, `cost_matrix_aspect`, `low_margin_fraction`, `assignment_ambiguity_rate`, `bbox_overlap_rate`, `occlusion_iou_ratio_03`, `occlusion_iou_ratio_05`, `median_object_speed`, `median_object_acceleration`, `mean_detection_confidence`, `low_confidence_ratio`, `high_confidence_ratio`, `mean_bbox_area`, `small_object_ratio`

**Performance contract:** All Tier A features combined must complete in < 2ms for a frame with up to 500 detections and 500 tracks on a single CPU core.

### 4.2 `TierBExtractor` — Image-Dependent Features

**Inputs:** current image as `np.ndarray` (HxWxC uint8 or HxW); optionally previous frame for optical flow
**State maintained:** `_prev_frame: Optional[np.ndarray]` (for optical flow)

**Public API:**
```python
class TierBExtractor:
    def __init__(self, downsample_target: Tuple[int, int] = (320, 180)):
        ...

    def extract(
        self,
        image: np.ndarray,
        prev_image: Optional[np.ndarray] = None,
    ) -> Dict[str, object]:
        """
        Returns a flat dict of Tier B feature name -> value.
        prev_image is used for optical flow (global_optical_flow_magnitude).
        If prev_image is None, flow features are returned as None.
        """

    def reset(self) -> None:
        """Reset prev_frame buffer (call between sequences)."""
```

**Features computed:** `brightness_mean`, `brightness_std`, `rms_contrast`, `sharpness_laplacian`, `fog_haze_proxy`, `rain_proxy`, `night_proxy`, `global_optical_flow_magnitude`, `global_optical_flow_std`

**Performance contract per feature (1920x1080 input, single CPU core):**
- `brightness_mean`, `brightness_std`, `rms_contrast`: < 1ms (shared grayscale pass)
- `sharpness_laplacian`: < 2ms (cv2.Laplacian on downsampled image)
- `fog_haze_proxy`, `rain_proxy`, `night_proxy`: < 1ms each (reuse grayscale and Laplacian)
- `global_optical_flow_magnitude`: < 5ms (Farneback at 320x180)
- **Total Tier B: < 10ms** (acceptable for logging pipelines; OFFLINE per feature spec)

**cv2 fallback:** If OpenCV is not installed, `sharpness_laplacian`, `rain_proxy`, and `global_optical_flow_magnitude` must return `None` (not raise). Use `try/import cv2` with a module-level flag `_CV2_AVAILABLE`.

### 4.3 `TierCExtractor` — GT-Required Features

**Inputs:** GT annotation dict for the current frame (must contain `visibility` per track and `gt_bboxes` list)

**Public API:**
```python
class TierCExtractor:
    def __init__(self, visibility_threshold: float = 0.5):
        ...

    def extract(
        self,
        frame_id: int,
        detections: List[Detection],
        gt_frame: Optional[Dict] = None,
    ) -> Dict[str, object]:
        """
        Returns a flat dict of Tier C feature name -> value.
        If gt_frame is None, all values are None.
        gt_frame format: {"gt_bboxes": List[Tuple], "gt_visibilities": List[float]}
        """
```

**Features computed:** `gt_occlusion_ratio`, `recall_proxy`

### 4.4 `DomainContextExtractor` — Top-Level Compositor

**This is the primary class the engine caller interacts with.**

**Public API:**
```python
class DomainContextExtractor:
    def __init__(
        self,
        enable_tier_b: bool = False,
        enable_tier_c: bool = False,
        image_hw: Optional[Tuple[int, int]] = None,
        margin_threshold: float = 0.15,
        density_radius_px: float = 100.0,
        metadata: Optional[DomainMetadata] = None,
    ):
        """
        Parameters
        ----------
        enable_tier_b : bool
            Whether to compute image-based features. Caller must supply image
            to extract_frame() when True.
        enable_tier_c : bool
            Whether to compute GT-requiring features. Caller must supply gt
            to extract_frame() when True.
        image_hw : (H, W) tuple
            Image dimensions for object_density computation. If None, estimated
            from bbox extents on the first frame.
        metadata : DomainMetadata, optional
            Sequence-level metadata (weather, scene type, etc.) set externally.
        """

    def extract_frame(
        self,
        frame_id: int,
        detections: List[Detection],
        tracks: List[Track],
        cost_matrix: Optional[CostMatrix] = None,
        assignment_result: Optional[AssignmentResult] = None,
        image: Optional[np.ndarray] = None,
        gt: Optional[Dict] = None,
    ) -> FrameDomainContext:
        """
        Compute and return the complete FrameDomainContext for this frame.

        Tier A features are always computed.
        Tier B features are computed if enable_tier_b=True AND image is not None.
        Tier C features are computed if enable_tier_c=True AND gt is not None.

        If Tier B is enabled but image is None: Tier B fields in FrameDomainContext are None.
        If computation of any feature fails, that field is set to None (never raises).

        Parameters
        ----------
        frame_id : int
        detections : List[Detection]
        tracks : List[Track]
        cost_matrix : CostMatrix, optional
        assignment_result : AssignmentResult, optional
            Needed for low_margin_fraction computation.
        image : np.ndarray, optional
            Required for Tier B features.
        gt : dict, optional
            Required for Tier C features.

        Returns
        -------
        FrameDomainContext
        """

    def reset(self) -> None:
        """Reset all stateful buffers. Call between sequences."""

    @property
    def tier(self) -> str:
        """Returns 'A', 'AB', 'ABC', or 'ABCD' depending on enabled tiers."""
```

**Error handling contract:** Every feature extraction call inside `extract_frame()` is wrapped in its own `try/except Exception`. A failed feature sets that field to `None` in the returned `FrameDomainContext`. The extractor never propagates exceptions to the caller. This matches the existing engine pattern (lines 132-141 of engine.py).

---

## Section 5: domain/analysis.py Specification

### 5.1 `DomainConditionedAnalyzer` Class

```python
class DomainConditionedAnalyzer:
    def __init__(self, n_bins: int = 5):
        """
        Parameters
        ----------
        n_bins : int
            Default number of bins for feature stratification. Can be overridden per call.
        """
```

### 5.2 `compute_failure_rates(records, traces, n_bins)`

```python
def compute_failure_rates(
    self,
    records: List[FailureRecord],
    traces: List[DecisionTrace],
    n_bins: int = 5,
    feature_names: Optional[List[str]] = None,
) -> Dict[str, Dict]:
    """
    Compute P(F_k | bin) for each failure category and each domain feature.

    Algorithm:
    1. For each trace in traces, extract trace.domain_context (if not None).
    2. For each feature_name in feature_names (default: all Tier A numeric fields):
       a. Bin the per-frame feature values into n_bins equal-frequency bins.
       b. For each bin, count FailureRecord instances where frame_id falls in that bin.
       c. Compute P(F_k | bin) = count(F_k in bin) / count(all_records in bin).
    3. Returns a nested dict: feature_name -> {bin_label -> {failure_cause -> probability}}.

    The frame_id field on FailureRecord is used to join records to traces.
    FailureRecord.domain_context is used if populated; falls back to trace-level join.

    Returns
    -------
    Dict with structure:
    {
      "crowding_score": {
        "bin_0_[0.00,0.05)": {
          "appearance_ambiguity": 0.12,
          "occlusion": 0.08,
          ...all 11 categories...
        },
        "bin_1_[0.05,0.10)": {...},
        ...
      },
      "mean_detection_confidence": {...},
      ...
    }
    """
```

### 5.3 `compute_sequence_profile(traces)`

```python
def compute_sequence_profile(
    self,
    traces: List[DecisionTrace],
    records: Optional[List[FailureRecord]] = None,
) -> SequenceDomainProfile:
    """
    Aggregate FrameDomainContext instances across all frames into a SequenceDomainProfile.

    For each numeric Tier A field:
    - Compute mean, std, min, max, p25, p75 across all frames where the field is not None.

    For Tier B fields (image-dependent):
    - Same aggregation, but only over frames where the field was computed.

    If records is provided, also compute per-failure-category rates and attach to profile.

    Skips traces where domain_context is None (backward compatible).

    Returns
    -------
    SequenceDomainProfile
        Populated fields: all aggregated statistics. Fields without observations = None.
    """
```

### 5.4 `stratify_by_feature(records, feature_name, n_bins)`

```python
def stratify_by_feature(
    self,
    records: List[FailureRecord],
    traces: List[DecisionTrace],
    feature_name: str,
    n_bins: int = 5,
) -> Dict[str, List[FailureRecord]]:
    """
    Generic stratification: partition records into n_bins groups based on feature_name value.

    Returns
    -------
    Dict mapping bin_label (str) -> List[FailureRecord] in that bin.
    Bin labels format: "bin_k_[lo,hi)" where lo and hi are feature value boundaries.
    Records where the feature value is None are placed in a special "bin_none" key.
    """
```

---

## Section 6: domain/recommend.py Specification

### 6.1 `ParameterRecommendation` Dataclass

Defined in `domain/schemas.py` (see Document 2 for complete code). Fields:

```python
@dataclass
class ParameterRecommendation:
    parameter: str            # "max_age" | "iou_threshold" | "confidence_threshold" |
                              # "appearance_weight" | "cmc_activation" | "two_stage_matching"
    current_value: object     # None if unknown to the recommender
    suggested_value: object   # the recommendation (float, bool, str depending on parameter)
    trigger_condition: str    # human-readable description of the domain pattern that triggered
    evidence_level: str       # "THEORETICALLY_GROUNDED" | "EMPIRICALLY_SUPPORTED" | "HEURISTIC"
    confidence: float         # [0, 1]; confidence in the recommendation
    risk: str                 # free-text description of the trade-off and backfire condition
    theory_reference: str     # section of DOMAIN_AWARE_THEORY.md that supports this
```

### 6.2 `DomainParameterRecommender` Class

```python
class DomainParameterRecommender:
    def __init__(
        self,
        iou_threshold_current: Optional[float] = None,
        confidence_threshold_current: Optional[float] = None,
        appearance_weight_current: Optional[float] = None,
        max_age_current: Optional[int] = None,
    ):
        """
        Store current parameter values if known.
        All are optional (None = not known to the recommender).
        """

    def recommend(
        self,
        profile: SequenceDomainProfile,
    ) -> List[ParameterRecommendation]:
        """
        Apply all 6 recommendation rules to the profile.
        Returns only rules whose trigger conditions are met.
        Returns empty list if no triggers fire or if profile has insufficient data.

        Each rule is a private method _rule_<parameter_name>().
        Rules are evaluated independently; multiple recommendations can coexist.
        """
```

### 6.3 The Six Recommendation Rules

Each rule is a private method. The Coder Agent must implement exactly these trigger conditions.

**Rule 1: `_rule_iou_threshold(profile)` — Loosen IoU Matching Threshold**

```
Trigger condition:
    profile.mean_crowding_score > 0.1
    OR profile.mean_median_object_speed > profile.mean_bbox_side_length * 0.2
    (high density or fast motion means correct-pair IoU is elevated)

Suggested action:
    suggested_value = max(0.10, (iou_threshold_current or 0.45) - 0.10)
    (lower threshold by 0.10, with floor at 0.10)

Evidence level: THEORETICALLY_GROUNDED (direction) / HEURISTIC (magnitude)

Risk:
    "Lowering tau_match increases wrong-pair admissions in dense scenes.
     IDSW may increase faster than threshold_mismatch decreases.
     Do not apply if crowding_score > 0.3 (backfire zone per Theory Section 4.1)."

Theory reference: DOMAIN_AWARE_THEORY.md Section 4.1

Confidence: 0.7 if only one condition fires; 0.85 if both fire simultaneously.
```

**Rule 2: `_rule_confidence_threshold(profile)` — Lower Confidence Threshold**

```
Trigger condition:
    profile.mean_detection_confidence < 0.50
    AND profile.mean_night_proxy is not None and profile.mean_night_proxy > 0.4
    (low conf + night = illumination-driven detector degradation)
    OR
    profile.mean_detection_confidence < 0.40
    (conf so low that threshold must be lowered regardless of illumination)

Suggested action:
    suggested_value = max(0.10, (confidence_threshold_current or 0.50) - 0.10)

Evidence level: THEORETICALLY_GROUNDED / EMPIRICALLY_SUPPORTED (ByteTrack paper)

Risk:
    "Lowering tau_conf admits more false positives. Especially dangerous in
     high-clutter scenes (background_confusion risk). Do not apply if
     bbox_overlap_rate > 0.4 (dense detections; FP admission risk is high)."

Theory reference: DOMAIN_AWARE_THEORY.md Section 4.2

Confidence: 0.75 if night_proxy triggered; 0.65 if only mean_conf triggered.
```

**Rule 3: `_rule_appearance_weight(profile)` — Reduce Appearance Weight**

```
Trigger condition:
    (profile.mean_brightness_mean is not None and profile.mean_brightness_mean < 0.25)
    OR
    (profile.mean_sharpness_laplacian is not None and profile.mean_sharpness_laplacian < 50)

Suggested action:
    suggested_value = max(0.0, (appearance_weight_current or 0.5) * 0.5)
    (halve appearance weight, floored at 0)

Evidence level: THEORETICALLY_GROUNDED

Risk:
    "Applies only to appearance-capable trackers (DeepSORT, BoT-SORT, StrongSORT,
     Deep OC-SORT). No effect on IoU-only trackers (SORT, ByteTrack, OC-SORT).
     In sparse scenes with poor illumination AND non-linear motion, reducing w_app
     alone may not help; tau_match should be lowered simultaneously.
     Backfire: do not reduce w_app if crowding_score > 0.2 AND brightness is adequate
     — appearance is then still needed to disambiguate nearby objects."

Theory reference: DOMAIN_AWARE_THEORY.md Section 4.3

Confidence: 0.70 if one condition; 0.85 if both fire.
```

**Rule 4: `_rule_max_age(profile)` — Adjust max_age for Occlusion Characteristics**

```
Trigger conditions (two opposing directions):

INCREASE trigger (long occlusion scenes):
    profile.mean_occlusion_streak_duration > (max_age_current or 30)
    (characteristic occlusion exceeds current max_age -> fragmentation)
    Suggested value: int(profile.mean_occlusion_streak_duration * 1.5 + 5)
    Confidence: 0.75

DECREASE trigger (dynamic entry/exit scenes):
    profile.mean_occlusion_streak_duration < 2
    AND profile.mean_relative_detection_density is not None
    AND profile.mean_relative_detection_density > 1.5
    (objects rarely stay occluded; long max_age creates ghost tracks)
    Suggested value: max(1, (max_age_current or 30) // 2)
    Confidence: 0.60

Evidence level: THEORETICALLY_GROUNDED

Risk:
    "Increasing max_age in scenes where objects genuinely exit (pedestrian crossing,
     conveyor belt) creates ghost tracks that consume computation and cause IDSW
     when a new object enters. Backfire threshold: do not increase max_age beyond
     50 without empirical validation (Theory Section 4.4 backfire condition)."

Theory reference: DOMAIN_AWARE_THEORY.md Section 4.4
```

**Rule 5: `_rule_cmc_activation(profile)` — Activate Camera Motion Compensation**

```
Trigger condition:
    profile.mean_global_optical_flow_magnitude is not None
    AND profile.mean_global_optical_flow_magnitude > 5.0
    (camera motion exceeds 5 pixels/frame at downsampled resolution;
     CMC compensation would meaningfully improve IoU for correct pairs)

Suggested action:
    suggested_value = True  (activate CMC; tracker must support it: BoT-SORT, StrongSORT)

Evidence level: EMPIRICALLY_SUPPORTED (BoT-SORT, StrongSORT papers)

Risk:
    "CMC is only available in BoT-SORT and StrongSORT among the 7 supported adapters.
     Backfire: if large foreground objects dominate the frame, optical flow mixes
     foreground motion with camera motion, causing incorrect CMC compensation.
     Do not recommend CMC if the scene contains objects with bboxes covering
     > 30% of frame area (estimated from object_density field)."

Theory reference: DOMAIN_AWARE_THEORY.md Section 4.5

Confidence: 0.80 if optical_flow > 10.0; 0.65 if in range [5.0, 10.0].
```

**Rule 6: `_rule_two_stage_matching(profile)` — Activate Two-Stage Matching**

```
Trigger condition:
    profile.mean_low_confidence_ratio > 0.20
    (more than 20% of detections are in the low-confidence band;
     two-stage matching can recover true objects from this band)

Suggested action:
    suggested_value = True  (activate; applies to ByteTrack, BoT-SORT)

Evidence level: EMPIRICALLY_SUPPORTED (ByteTrack paper: Zhang et al., 2022)

Risk:
    "Stage 2 uses only IoU (no appearance). In high-density scenes, Stage 2
     creates a large cost matrix with many ambiguous entries. Net effect may be
     negative MOTA if IDSW from Stage 2 exceeds fragmentation reduction.
     Backfire threshold: crowding_score > 0.3 makes two-stage matching risky.
     Applies only to ByteTrack/BoT-SORT adapters; irrelevant for single-stage
     trackers (SORT, DeepSORT, OC-SORT, StrongSORT, Deep OC-SORT)."

Theory reference: DOMAIN_AWARE_THEORY.md Section 4.6

Confidence: 0.70 if low_confidence_ratio in [0.20, 0.40]; 0.55 if > 0.40
            (very high low-conf ratio may indicate detector breakdown, not recoverable).
```

---

## Section 7: domain/explainer.py Specification

### 7.1 `DomainAwareExplainer` Class Design

**Design choice: WRAPPING, not subclassing.**
`DomainAwareExplainer` holds an `ExplanationGenerator` instance internally and delegates the base explanation to it. This avoids any inheritance coupling to `ExplanationGenerator` and makes the domain layer trivially removable.

**Rationale:** `PHASE2_PLAN.md` states "domain-aware explainer should subclass or wrap, not modify in-place." Given the circular-import constraint, wrapping is safer because it avoids any import-time dependency between `domain/explainer.py` and future changes to `core/explain.py`.

```python
class DomainAwareExplainer:
    """
    Generates domain-enriched explanations from audit records.

    Wraps ExplanationGenerator; does NOT subclass it.
    All domain explanations include faithfulness="correlation-based"
    per Rule 4 and RULE.md Rule 4.
    """

    def __init__(self, base_explainer: Optional[ExplanationGenerator] = None):
        """
        Parameters
        ----------
        base_explainer : ExplanationGenerator, optional
            If None, creates a default ExplanationGenerator instance.
        """
        self._base = base_explainer or ExplanationGenerator()
```

### 7.2 Methods

**Delegated methods (pass-through to `_base`):**
```python
    def explain_match(self, decomp: CostDecomposition) -> str:
        return self._base.explain_match(decomp)

    def explain_unmatched_track(self, record: UnmatchedTrack) -> str:
        return self._base.explain_unmatched_track(record)

    def explain_unmatched_detection(self, record: UnmatchedDetection) -> str:
        return self._base.explain_unmatched_detection(record)

    def explain_lifecycle_event(self, event: LifecycleEvent) -> str:
        return self._base.explain_lifecycle_event(event)

    def explain_frame(self, trace: DecisionTrace) -> str:
        return self._base.explain_frame(trace)

    def summarize_sequence(self, traces: List[DecisionTrace]) -> Dict:
        return self._base.summarize_sequence(traces)
```

**New methods added by `DomainAwareExplainer`:**

```python
    def explain_frame_with_domain(self, trace: DecisionTrace) -> str:
        """
        Produce a multi-line explanation including domain context narrative.

        Always appends a domain section with faithfulness tag.
        If trace.domain_context is None, falls back to base explain_frame().

        Example output:
            Frame 42: 8 tracks, 8 detections
              Stage 1: 7 matches, 1 unmatched track, 0 unmatched detections
                - Track 3 matched detection 2 (cost=0.18). Dominant: iou (64.3%). Margin: 0.09.
            Domain context [faithfulness: correlation-based]:
              Density: crowding_score=0.031 (LOW — expected low OCCLUSION risk)
              Illumination: brightness_mean=0.52 (ADEQUATE — appearance should be reliable)
              Motion: median_object_speed=4.2 px/frame (MODERATE)
              Detector: mean_detection_confidence=0.71 (GOOD)
              Note: Domain features are observational correlates, not causal explanations.
        """

    def explain_failure_with_domain(self, record: FailureRecord) -> str:
        """
        Produce failure explanation enriched with domain context from record.domain_context.

        Required field: "faithfulness: correlation-based" must appear in output.

        If record.domain_context is None, falls back to base explain_failure().

        Example output:
            Frame 15: IDSW on track 7 (GT 3).
            Cause: appearance_ambiguity (confidence: 0.82).
            Evidence: app_cost_gap=0.04 < 0.1
            Domain correlates [faithfulness: correlation-based]:
              crowding_score=0.21 (HIGH — elevated APPEARANCE_AMBIGUITY risk expected)
              brightness_mean=0.19 (LOW — appearance features may be degraded)
            Note: Domain-conditioned explanations identify statistical associations,
            not causal mechanisms. See DOMAIN_AWARE_THEORY.md Section 5.
        """

    def explain_recommendations(
        self,
        recommendations: List[ParameterRecommendation],
    ) -> str:
        """
        Format a list of ParameterRecommendation objects as a human-readable report.

        Each recommendation includes:
        - Parameter name and direction of change
        - Trigger condition summary
        - Evidence level
        - Risk and backfire condition
        """
```

### 7.3 Faithfulness Tag Requirement

Every string produced by `explain_frame_with_domain()` and `explain_failure_with_domain()` **must** contain the substring `"faithfulness: correlation-based"`. This is a hard requirement from RULE.md Rule 4 and DOMAIN_AWARE_THEORY.md Section 5.

The Tester Agent must assert this in `test_domain_integration.py`:
```python
assert "faithfulness: correlation-based" in explainer.explain_frame_with_domain(trace)
```

---

## Section 8: Integration Smoke Test Design

### 8.1 Synthetic Data to Create

The smoke test creates a minimal but realistic synthetic sequence without real data:

**Sequence parameters:**
- `N_frames = 50`
- `N_objects = 5` (constant across all frames; no births or deaths)
- `Frame size = (720, 1280)` (HD; provides realistic density values)
- `Tracker: ByteTrack mock adapter` (IoU-only, no appearance, one stage)

**Per-frame synthetic data (deterministic, not random):**
```python
# 5 objects, each moving at constant velocity
# Object i moves at dx=5+i*2, dy=2 pixels/frame (linear motion)
# Starting positions: 5 bboxes distributed horizontally
# Confidence: all = 0.75 (above any reasonable threshold)
# No GT provided (Tier C features will be None)
# No image provided (Tier B features will be None)
# Cost matrix: synthetic IoU costs with clear correct-pair minimum
```

**What `DomainContextExtractor` is configured with:**
- `enable_tier_b=False` (no image)
- `enable_tier_c=False` (no GT)
- `image_hw=(720, 1280)`

### 8.2 Assertions on `DecisionTrace` After `audit_frame()`

```python
# Basic field presence
assert trace.domain_context is not None
assert isinstance(trace.domain_context, FrameDomainContext)
assert trace.domain_context.frame_id == frame_id

# Tier A values — correct for 5 objects in a wide frame
assert trace.domain_context.detection_count == 5
assert trace.domain_context.track_count == 5
assert trace.domain_context.object_density is not None
assert trace.domain_context.object_density > 0.0

# Crowding should be low (5 objects, widely spaced)
assert trace.domain_context.crowding_score is not None
assert trace.domain_context.crowding_score < 0.05

# Mean confidence should be 0.75
assert abs(trace.domain_context.mean_detection_confidence - 0.75) < 1e-6

# Tier B fields are None (no image provided)
assert trace.domain_context.brightness_mean is None
assert trace.domain_context.sharpness_laplacian is None

# Tier C fields are None (no GT provided)
assert trace.domain_context.gt_occlusion_ratio is None

# Backward compatibility: base fields are unchanged
assert trace.frame_id == frame_id
assert trace.num_detections == 5
assert trace.num_tracks == 5
```

### 8.3 Assertions on JSONL Log Output

```python
import json

with open(log_path) as f:
    lines = [json.loads(l) for l in f]

# Find a frame record
frame_records = [l for l in lines if l.get("type") == "decision_trace"]
assert len(frame_records) == N_frames

# Domain block present (FULL/COMPACT levels)
for rec in frame_records:
    assert "domain" in rec, f"domain block missing in frame {rec['frame_id']}"
    domain = rec["domain"]
    assert domain["detection_count"] == 5
    assert domain["brightness_mean"] is None  # Tier B not computed
    assert domain["gt_occlusion_ratio"] is None  # Tier C not computed
```

### 8.4 Expected Domain Context Field Values for the Synthetic Case

With 5 objects, 1280x720 frame, confidence=0.75, linear motion at ~10 px/frame:

| Field | Expected value | Tolerance |
|-------|---------------|-----------|
| `detection_count` | 5 | exact |
| `track_count` | 5 | exact |
| `object_density` | ~0.006 | ± 0.002 |
| `relative_detection_density` | 1.0 on frame 0; converges to ~1.0 | ± 0.1 after frame 5 |
| `crowding_score` | ~0.0 (widely spaced) | < 0.02 |
| `iou_max` | ~0.0 (non-overlapping) | < 0.05 |
| `mean_detection_confidence` | 0.75 | ± 1e-6 |
| `median_object_speed` | ~10–20 px/frame | ± 10 |
| `brightness_mean` | None | exact |
| `gt_occlusion_ratio` | None | exact |

---

## Section 9: Risk Register

### Risk 1: Circular Import Between `domain/` and `core/`

| Dimension | Assessment |
|-----------|-----------|
| Probability | LOW — the import graph in Section 1.3 is a strict one-way DAG |
| Impact | HIGH — circular import causes `ImportError` at startup, blocking all functionality |
| Mitigation | (1) Use `object = None` typing in `core/schemas.py` instead of forward references. (2) Coder Agent runs `grep -r "from.*domain" src/audittrack/core/` after every commit; zero hits required. (3) Tester Agent adds `test_import_isolation.py` that imports `core/schemas.py` WITHOUT importing anything from `domain/` and asserts it succeeds. (4) The `domain/__init__.py` does not import `core/` at the module level (only `domain/extractors.py`, etc., do). |

### Risk 2: FailureAttributor Waterfall Breaking When `domain_context` is None

| Dimension | Assessment |
|-----------|-----------|
| Probability | LOW — `failure.py` is explicitly NOT modified |
| Impact | HIGH — FailureAttributor is the core classification logic; breaking it invalidates all failure attribution |
| Mitigation | The waterfall in `failure.py` is left completely unchanged. The `domain_context` field is only propagated to `FailureRecord` AFTER classification (not during). The `classify_error()` return value is a `FailureRecord`; the caller adds `domain_context` post-construction: `record.domain_context = trace.domain_context`. This means the waterfall never sees `domain_context` and cannot be affected by it. The Tester Agent must confirm `115 passed` still holds after the patch. |

### Risk 3: Logger Serialization Failing on Numpy Arrays in Domain Context

| Dimension | Assessment |
|-----------|-----------|
| Probability | MEDIUM — domain context fields include numpy scalars from array operations (e.g., `np.float64` from `np.mean()`) |
| Impact | MEDIUM — silently broken logs or `TypeError` at `json.dumps()` |
| Mitigation | (1) The existing `_NumpyEncoder` in `logger.py` already handles `np.ndarray`, `np.integer`, `np.floating`, and `np.bool_`. (2) All scalar domain features must be explicitly cast to Python `float`/`int` in the extractor before storing in `FrameDomainContext`. (3) The `_serialize_domain_context()` helper uses `vars(dc)` which returns the raw field values; numpy scalars pass through to `_NumpyEncoder`. (4) Add a test that asserts `json.dumps(record, cls=_NumpyEncoder)` does not raise on a domain context populated with real numpy outputs. |

### Risk 4: Tier B Features Adding Unacceptable Overhead (> 5ms/frame)

| Dimension | Assessment |
|-----------|-----------|
| Probability | MEDIUM — Farneback optical flow at full resolution is 10–30ms; Laplacian is ~2ms |
| Impact | LOW — Tier B is declared `OFFLINE` in the feature spec; it is not used in real-time tracking |
| Mitigation | (1) All Tier B features that are expensive downsample the image before computation (Farneback: 320x180; Laplacian: 960x540). (2) The performance contract per feature is specified in Section 4.2. (3) Tester Agent measures Tier B extraction time per feature with `timeit` on a 1920x1080 black image; fails if any single feature exceeds 5ms. (4) `TierBExtractor` accepts a `downsample_target` parameter so callers can further reduce resolution if needed. (5) `global_optical_flow_magnitude` is the only feature that genuinely risks > 5ms; it is skipped if `prev_image is None`, which is the default. |

### Risk 5: `test_integration.py` Breaking Because Summary Statistics Change

| Dimension | Assessment |
|-----------|-----------|
| Probability | LOW — summary statistics come from `explain.py::summarize_sequence()`, which is unchanged |
| Impact | HIGH — if existing integration tests fail, the coder gate is blocked |
| Mitigation | (1) `engine.py`'s `get_summary()` delegates directly to `self.explainer.summarize_sequence(self.frame_traces)`, and `self.explainer` is still `ExplanationGenerator()` (not changed). (2) The `domain_context` field on `DecisionTrace` is `object = None`; it is invisible to `summarize_sequence()` because that method only accesses `trace.stages` (for matches/unmatched counts and margins). (3) The Coder Agent runs the full test suite (`115 passed`) after each incremental step before proceeding. (4) The Tester Agent adds a regression lock: a fixture that asserts `get_summary()` output matches a known reference for a fixed synthetic sequence, run before and after all patches. |

---

*End of DOMAIN_AWARE_AUDIT_LAYER.md*
*Architecture Agent deliverable — Phase 2 Domain-Aware Sprint*
*All design decisions are traceable to source documents listed in the header.*
