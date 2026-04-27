# DOMAIN_CONTEXT_SCHEMA.md — Implementation-Ready Python Code for `domain/schemas.py`

**Document type:** Copy-paste-ready source code
**Author:** Architecture Agent
**Date:** 2026-04-27
**Coder Agent instruction:** Copy the Python code block below verbatim into
`src/audittrack/domain/schemas.py`. Do not modify field names, types, or defaults.
Add implementations only; never add imports from `audittrack.core` or `audittrack.engine`.

**Source documents:**
- `method/DOMAIN_CONTEXT_FEATURES.md` — all field definitions
- `theory/DOMAIN_AWARE_THEORY.md` — feature groups phi, observability tiers, theory section references
- `PHASE2_PLAN.md` — backward-compatibility constraint (all fields must default to None)
- `RULE.md` Rule 6 — backward compatibility is non-negotiable

---

## Complete `domain/schemas.py` Source Code

```python
"""
AuditTrack domain-context schemas.

This module is a LEAF: it imports nothing from audittrack.core or audittrack.engine.
Only stdlib, typing, and numpy are allowed as imports.

All dataclass fields default to None to guarantee backward compatibility (RULE.md Rule 6):
existing code that constructs DecisionTrace/FailureRecord without domain_context continues
to work identically.

Field comments follow the format:
    # Tier X | Feature group | Failure link | Theory reference
where:
    Tier A = audit-log-only (no image, no GT required)
    Tier B = requires raw image frame
    Tier C = requires GT annotations
    Tier D = requires GT + image (currently unused; reserved)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple
import numpy as np


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class ObservabilityTier(Enum):
    """
    Observability tier for domain features.

    Mirrors DOMAIN_AWARE_THEORY.md Section 3.1 and 3.2.
    """
    A = "A"    # Audit-log-only: detections, tracks, cost matrix (no image, no GT)
    B = "B"    # Requires raw image frame (numpy HxWxC or HxW)
    C = "C"    # Requires GT annotations (EVAL-ONLY)
    D = "D"    # Requires GT + image (reserved for future extension)


class WeatherLabel(Enum):
    """
    Coarse weather/illumination label for sequence-level metadata.

    Used in DomainMetadata; populated externally from dataset annotations
    (e.g., BDD100K weather field) or inferred from Tier B proxy scores.
    """
    CLEAR = "clear"
    FOG = "fog"
    RAIN = "rain"
    NIGHT = "night"
    UNKNOWN = "unknown"


class SceneType(Enum):
    """
    Scene type label for sequence-level metadata.

    Drives which parameter recommendations are applicable.
    OUTDOOR_MOVING_CAMERA triggers CMC recommendation.
    """
    INDOOR = "indoor"
    OUTDOOR_STATIC = "outdoor_static"           # Fixed security/traffic camera
    OUTDOOR_MOVING_CAMERA = "outdoor_moving"    # Drone, PTZ, vehicle-mounted
    UNKNOWN = "unknown"


class TimeOfDay(Enum):
    """
    Time-of-day label for sequence-level metadata.

    Correlated with night_proxy (Tier B); when image unavailable, set from
    dataset annotations (e.g., BDD100K timeofday field).
    """
    DAY = "day"
    DUSK_DAWN = "dusk_dawn"
    NIGHT = "night"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# DomainMetadata — sequence-level metadata (set once per sequence)
# ---------------------------------------------------------------------------

@dataclass
class DomainMetadata:
    """
    Sequence-level metadata that does not change frame-to-frame.

    Populated by the caller before processing (from dataset annotations
    or from configuration). All fields default to None (unknown).

    Reference: DOMAIN_AWARE_THEORY.md Section 1.1 (phi vector definition).
    """

    # Image geometry — needed for object_density computation (Feature 1.3)
    image_width: Optional[int] = None     # Tier A | Scene | object_density | Theory 1.2.1
    image_height: Optional[int] = None    # Tier A | Scene | object_density | Theory 1.2.1

    # Temporal metadata
    fps: Optional[float] = None           # Tier A | Motion | speed units conversion

    # Coarse scene labels — from dataset annotations or user config
    scene_type: Optional[SceneType] = None      # Tier C/D | N/A | CMC recommendation trigger
    weather_label: Optional[WeatherLabel] = None  # Tier B+ | Illumination | Theory 1.2.3
    time_of_day: Optional[TimeOfDay] = None     # Tier B+ | Illumination | night_proxy

    # Dataset provenance — for stratification and cross-dataset analysis
    dataset_name: Optional[str] = None    # e.g., "MOT17", "BDD100K", "DanceTrack"
    sequence_name: Optional[str] = None   # e.g., "MOT17-02-DPM"
    tracker_name: Optional[str] = None    # e.g., "ByteTrackAdapter"


# ---------------------------------------------------------------------------
# TrackLocalContext — per-track domain features for a single frame
# ---------------------------------------------------------------------------

@dataclass
class TrackLocalContext:
    """
    Domain context features computed per active track per frame.

    Stored as a list inside FrameDomainContext.track_local_contexts.
    All fields default to None; tracks without a particular feature will
    have None for that field (e.g., tracks without velocity have None speed).

    Reference: DOMAIN_CONTEXT_FEATURES.md Groups 1, 2, 4.
    """

    # Track identifier (matches Track.track_id from core/schemas.py)
    track_id: int = 0

    # ---- Group 1: Scene/Density (Tier A) ----

    local_neighborhood_density: Optional[int] = None
    # Tier A | Scene/Density | APPEARANCE_AMBIGUITY, OCCLUSION | Feature 1.5
    # Count of detections within radius_px of this track's center.
    # High value -> elevated APPEARANCE_AMBIGUITY and OCCLUSION risk.

    # ---- Group 2: Occlusion/Visibility (Tier A) ----

    occlusion_streak_duration: Optional[int] = None
    # Tier A | Occlusion | OCCLUSION, DETECTION_MISS, ASSOCIATION_FN | Feature 2.5
    # Equal to Track.time_since_update: frames since last successful match.
    # Streak > 5 correlates with FRAG events (Feature 2.5 note).

    visibility_proxy: Optional[float] = None
    # Tier A | Occlusion | DETECTION_MISS, OCCLUSION | Feature 2.3
    # 0.0 = track not matched this frame; matched_det.confidence otherwise.
    # PROXY only — true visibility requires GT (see gt_occlusion_ratio, Tier C).

    partial_confidence_drop: Optional[float] = None
    # Tier A | Occlusion/Detector | CONFIDENCE_DROP, THRESHOLD_MISMATCH | Feature 2.6
    # (mean_past_confidence - current_confidence); positive = dropping confidence.
    # PROXY: maintained via per-track confidence history buffer.

    # ---- Group 4: Motion (Tier A) ----

    motion_unpredictability: Optional[float] = None
    # Tier A | Motion | MOTION_SURPRISE | Feature 4.3
    # Coefficient of variation (std/mean) of per-frame speed over last 5 frames.
    # Values > 0.5 indicate the constant-velocity KF is poorly suited to this track.

    kalman_innovation_norm: Optional[float] = None
    # Tier A | Motion | MOTION_SURPRISE | Feature 4.4
    # L2 norm of Track.innovation vector; 0 = perfect prediction.
    # None if Track.innovation is None (e.g., SORT adapter does not expose it).

    mahalanobis_distance: Optional[float] = None
    # Tier A | Motion | MOTION_SURPRISE, ASSOCIATION_FN | Feature 4.5
    # sqrt(nu^T S^{-1} nu) where nu = innovation, S = innovation covariance.
    # Values > 9.49 (chi2(0.05, df=4)) indicate gating-level prediction error.


# ---------------------------------------------------------------------------
# FrameDomainContext — complete per-frame domain feature set
# ---------------------------------------------------------------------------

@dataclass
class FrameDomainContext:
    """
    Complete domain context extracted for a single tracking frame.

    This is the primary output of DomainContextExtractor.extract_frame().
    It is stored as DecisionTrace.domain_context (typed as `object` there
    to avoid circular imports; cast to FrameDomainContext when accessing).

    Field layout follows the 6-group phi vector from DOMAIN_AWARE_THEORY.md
    Section 1.1, plus auxiliary metadata.

    All fields default to None:
    - None indicates the feature was not computed (tier unavailable or error).
    - np.nan would also be acceptable for numeric-only callers, but None is
      preferred because it JSON-serializes to null cleanly.

    The Coder Agent must NOT add non-None defaults to any field below
    (RULE.md Rule 6: backward compatibility).
    """

    # ---- Frame identity ----

    frame_id: int = 0
    # The frame number this context was computed for. Must match DecisionTrace.frame_id.

    tier: Optional[str] = None
    # Highest tier computed: "A", "AB", "ABC", or "ABCD".
    # Set by DomainContextExtractor based on which tiers were enabled and had data.

    # ==========================================================================
    # Group 1: Scene and Density Features (Tier A)
    # All require only D (detections), T (tracks), C (cost matrix).
    # Reference: DOMAIN_CONTEXT_FEATURES.md Section 1 | Theory phi_density, phi_det
    # ==========================================================================

    detection_count: Optional[int] = None
    # Tier A | Scene/Density | DETECTION_MISS (drop), DETECTOR_HALLUCINATION (spike) | Feature 1.1
    # len(D). Always 0 or positive integer; always defined if D is available.

    track_count: Optional[int] = None
    # Tier A | Scene/Density | FRAG (large discrepancy vs detection_count) | Feature 1.2
    # Count of confirmed tracks only (Track.state == "confirmed").

    tentative_track_count: Optional[int] = None
    # Tier A | Scene/Density | Track lifecycle | Feature 1.2
    # Count of tentative tracks (Track.state == "tentative").

    object_density: Optional[float] = None
    # Tier A | Scene/Density | OCCLUSION, APPEARANCE_AMBIGUITY, DOUBLE_DETECTION | Feature 1.3
    # Sum of bbox areas / image area. Range [0, inf); typical [0, 2]. Requires image_hw.

    relative_detection_density: Optional[float] = None
    # Tier A | Scene/Density | MOTION_SURPRISE (density spike), DETECTION_MISS (trough) | Feature 1.4
    # len(D) / streaming_mean_detection_count. 1.0 = at sequence mean.
    # STATEFUL: requires Welford running mean maintained by TierAExtractor.

    crowding_score: Optional[float] = None
    # Tier A | Scene/Density | OCCLUSION, DOUBLE_DETECTION, APPEARANCE_AMBIGUITY | Feature 1.6
    # Mean pairwise IoU across all detection pairs (upper triangle of IoU matrix).
    # Range [0, 1]. Values > 0.1 indicate elevated crowding risk (Theory 1.2.1).

    iou_max: Optional[float] = None
    # Tier A | Scene/Density | DOUBLE_DETECTION (if > 0.7) | Feature 1.7
    # Maximum pairwise IoU among all detection pairs.

    iou_mean: Optional[float] = None
    # Tier A | Scene/Density | OCCLUSION (proxy) | Feature 1.7
    # Mean pairwise IoU among all detection pairs.

    iou_p90: Optional[float] = None
    # Tier A | Scene/Density | Crowding regime | Feature 1.7
    # 90th percentile pairwise IoU among all detection pairs.

    iou_nonzero_frac: Optional[float] = None
    # Tier A | Scene/Density | Crowding regime indicator | Feature 1.7
    # Fraction of detection pairs with IoU > 0.

    cost_matrix_size: Optional[int] = None
    # Tier A | Scene/Density | ASSOCIATION_FN risk, latency | Feature 1.8
    # n_tracks * n_detections (total elements in cost matrix).

    cost_matrix_aspect: Optional[float] = None
    # Tier A | Scene/Density | max_age too high (if >> 1) | Feature 1.8
    # n_tracks / max(n_detections, 1). Values > 2 suggest max_age is excessive.

    low_margin_fraction: Optional[float] = None
    # Tier A | Scene/Density | APPEARANCE_AMBIGUITY, THRESHOLD_MISMATCH | Feature 1.9
    # Fraction of matched tracks whose decision margin < margin_threshold (default 0.15).
    # PRIMARY signal for association ambiguity (Theory 1.2.1, 1.2.6).

    assignment_ambiguity_rate: Optional[float] = None
    # Tier A | Scene/Density | APPEARANCE_AMBIGUITY, IDSW | Feature 1.10
    # Fraction of tracks in cost matrix with top-2 cost gap < ambiguity_threshold.
    # Strong positive correlation with IDSW rate.

    # ==========================================================================
    # Group 2: Occlusion and Visibility Features (Tier A, frame-level)
    # Reference: DOMAIN_CONTEXT_FEATURES.md Section 2 | Theory phi_occl
    # ==========================================================================

    bbox_overlap_rate: Optional[float] = None
    # Tier A | Occlusion | OCCLUSION (proxy) | Feature 2.1
    # Fraction of detections that overlap at least one other detection at IoU > 0.
    # PROXY: measures bbox overlap, not physical occlusion.

    occlusion_iou_ratio_03: Optional[float] = None
    # Tier A | Occlusion | OCCLUSION, APPEARANCE_AMBIGUITY | Feature 2.2
    # Fraction of detection pairs with IoU > 0.3 (moderate overlap proxy).

    occlusion_iou_ratio_05: Optional[float] = None
    # Tier A | Occlusion | DOUBLE_DETECTION risk | Feature 2.2
    # Fraction of detection pairs with IoU > 0.5 (strong overlap proxy).

    gt_occlusion_ratio: Optional[float] = None
    # Tier C | Occlusion | OCCLUSION (ground truth) | Feature 2.4
    # Fraction of GT objects with visibility < 0.5 (MOT format).
    # EVAL-ONLY: requires GT annotations. None at runtime (no GT).

    # ==========================================================================
    # Group 3: Illumination and Weather Proxy Features (Tier B)
    # All require image (np.ndarray HxWxC or HxW).
    # Reference: DOMAIN_CONTEXT_FEATURES.md Section 3 | Theory phi_illum
    # ==========================================================================

    brightness_mean: Optional[float] = None
    # Tier B | Illumination | DETECTION_MISS (dark -> conf drop) | Feature 3.1
    # Mean normalized luminance in [0, 1]. Values < 0.2 indicate night/dark scene.

    brightness_std: Optional[float] = None
    # Tier B | Illumination | DETECTION_MISS, APPEARANCE_AMBIGUITY | Feature 3.2
    # Std of normalized luminance in [0, 0.5]. Extreme values correlate with failures.

    rms_contrast: Optional[float] = None
    # Tier B | Illumination | fog proxy (low) | Feature 3.3
    # Std of normalized pixel luminances. < 0.05 -> high fog probability.
    # Numerically identical to brightness_std but kept separate for semantic clarity.

    sharpness_laplacian: Optional[float] = None
    # Tier B | Illumination | DETECTION_MISS (blur -> conf drop) | Feature 3.4
    # Variance of Laplacian of grayscale image. < 50 = severe blur.
    # Requires OpenCV; None if cv2 unavailable.

    fog_haze_proxy: Optional[float] = None
    # Tier B | Illumination | APPEARANCE_AMBIGUITY, CONFIDENCE_DROP, DETECTION_MISS | Feature 3.5
    # Composite score [0, 1]: high brightness + low contrast + low sharpness = fog.
    # NOT a trained classifier; ordinal proxy score only.

    rain_proxy: Optional[float] = None
    # Tier B | Illumination | DETECTION_MISS, APPEARANCE_AMBIGUITY | Feature 3.6
    # Directional streak score [0, 1] based on Sobel filter asymmetry.
    # Requires OpenCV; None if cv2 unavailable.

    night_proxy: Optional[float] = None
    # Tier B | Illumination | DETECTION_MISS, APPEARANCE_AMBIGUITY | Feature 3.7
    # Composite score [0, 1]: low mean + high dark fraction + bimodal histogram = night.
    # Values > 0.6 -> appearance features lose discriminability (Theory 1.2.3).

    # ==========================================================================
    # Group 4: Motion and Camera Features
    # Tier A: from Track.velocity (audit log); Tier B: from optical flow (image)
    # Reference: DOMAIN_CONTEXT_FEATURES.md Section 4 | Theory phi_motion
    # ==========================================================================

    median_object_speed: Optional[float] = None
    # Tier A | Motion | MOTION_SURPRISE | Feature 4.1
    # Median of sqrt(dx^2 + dy^2) across all tracks with non-None velocity.
    # Units: pixels per frame. High speed relative to sequence mean -> KF inaccuracy.

    median_object_acceleration: Optional[float] = None
    # Tier A | Motion | MOTION_SURPRISE | Feature 4.2
    # Median velocity change magnitude across tracks. High -> non-linear motion.
    # STATEFUL: requires velocity_history buffer.

    mahal_mean: Optional[float] = None
    # Tier A | Motion | MOTION_SURPRISE, ASSOCIATION_FN | Feature 4.5 (frame-level mean)
    # Mean Mahalanobis distance across all tracks with innovation data.

    mahal_p95: Optional[float] = None
    # Tier A | Motion | MOTION_SURPRISE | Feature 4.5 (frame-level 95th pct)
    # 95th percentile Mahalanobis distance.

    mahal_gated_frac: Optional[float] = None
    # Tier A | Motion | ASSOCIATION_FN (gated correct pairs) | Feature 4.5
    # Fraction of tracks with Mahalanobis > chi2(0.05, df=4) = 9.49.

    global_optical_flow_magnitude: Optional[float] = None
    # Tier B | Motion/Camera | MOTION_SURPRISE (camera motion w/o CMC) | Feature 4.6
    # Mean optical flow magnitude (px/frame at downsampled resolution).
    # High value (> 5.0) triggers CMC recommendation. Requires prev_image.

    global_optical_flow_std: Optional[float] = None
    # Tier B | Motion/Camera | Camera motion consistency | Feature 4.6
    # Std of optical flow magnitude; high std may indicate object-dominant frame
    # (CMC backfire risk per Theory Section 4.5).

    # ==========================================================================
    # Group 5: Detector Quality Features (Tier A)
    # All require only D (detections). No image, no GT.
    # Reference: DOMAIN_CONTEXT_FEATURES.md Section 5 | Theory phi_det
    # ==========================================================================

    mean_detection_confidence: Optional[float] = None
    # Tier A | Detector | CONFIDENCE_DROP, THRESHOLD_MISMATCH, DETECTOR_FN | Feature 5.1
    # Mean of d.confidence for all d in D. None if D is empty.

    low_confidence_ratio: Optional[float] = None
    # Tier A | Detector | THRESHOLD_MISMATCH (ByteTrack Stage 2 trigger) | Feature 5.2
    # Fraction of detections with confidence < 0.5 (default low_conf_threshold).
    # Values > 0.20 trigger two-stage matching recommendation (Rule 6).

    high_confidence_ratio: Optional[float] = None
    # Tier A | Detector | Healthy detector signal | Feature 5.x
    # Fraction of detections with confidence > 0.7.

    mean_bbox_area: Optional[float] = None
    # Tier A | Scene/Detector | Small object DETECTION_MISS risk | Feature 5.x
    # Mean bbox area in pixels^2 across all detections.

    small_object_ratio: Optional[float] = None
    # Tier A | Scene/Detector | DETECTION_MISS (small objects harder to detect) | Feature 5.x
    # Fraction of detections with area < 32*32 = 1024 pixels^2 (MOT convention).

    recall_proxy: Optional[float] = None
    # Tier C | Detector | DETECTOR_FN, DETECTION_MISS | Theory phi_det.recall_proxy
    # Fraction of GT boxes with at least one matching detection at IoU > 0.5.
    # EVAL-ONLY: requires GT. None at runtime.

    # ==========================================================================
    # Group 6: Appearance / ReID Features (Tier A — from appearance cost logs)
    # Requires that the tracker's CostMatrix includes an "appearance" component.
    # Only available for: DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT.
    # None for: SORT, ByteTrack, OC-SORT (IoU-only trackers).
    # Reference: DOMAIN_AWARE_THEORY.md Section 1.2.6 | phi_reid
    # ==========================================================================

    appearance_discriminability: Optional[float] = None
    # Tier A | ReID | APPEARANCE_AMBIGUITY | Theory phi_reid.disc
    # E[c_app | diff_id] / E[c_app | same_id] estimated from cost matrix pairs.
    # disc > 2.0 = good separation; disc < 1.5 = poor separation -> ambiguity.

    appearance_intra_track_variance: Optional[float] = None
    # Tier A | ReID | APPEARANCE_AMBIGUITY (old tracks) | Theory phi_reid.intra_var
    # Mean within-track appearance cost variance (from matched pairs in audit log).

    # ==========================================================================
    # Per-track features
    # ==========================================================================

    track_local_contexts: List[TrackLocalContext] = field(default_factory=list)
    # List of per-track domain features. One entry per active track.
    # Empty list if no tracks or if per-track features were not computed.
    # Access by track_id: {tc.track_id: tc for tc in ctx.track_local_contexts}

    # ==========================================================================
    # Metadata
    # ==========================================================================

    metadata: Optional[DomainMetadata] = None
    # Sequence-level metadata associated with this frame.
    # Shared across all frames in a sequence (same object reference is acceptable).


# ---------------------------------------------------------------------------
# SequenceDomainProfile — sequence-level aggregated domain summary
# ---------------------------------------------------------------------------

@dataclass
class SequenceDomainProfile:
    """
    Aggregated domain statistics computed across all frames of a sequence.

    Produced by DomainConditionedAnalyzer.compute_sequence_profile().
    Used as input to DomainParameterRecommender.recommend().

    Naming convention: mean_{field} and std_{field} for each FrameDomainContext scalar field.
    min_{field} and max_{field} for range statistics.
    p25_{field} and p75_{field} for quartile statistics.

    All fields default to None (unknown if sequence had no domain contexts).

    Reference: DOMAIN_AWARE_THEORY.md Section 1.1 (phi aggregation definition).
    """

    # ---- Provenance ----
    tracker_name: Optional[str] = None
    dataset_name: Optional[str] = None
    sequence_name: Optional[str] = None
    n_frames_with_domain: Optional[int] = None   # how many frames had domain_context != None
    n_frames_total: Optional[int] = None

    # ---- Density aggregates (phi_density) ----

    mean_detection_count: Optional[float] = None       # rho: mean active object count
    std_detection_count: Optional[float] = None        # sigma_rho: density variability
    max_detection_count: Optional[int] = None          # rho_max: peak count

    mean_crowding_score: Optional[float] = None        # primary density proxy
    std_crowding_score: Optional[float] = None

    mean_object_density: Optional[float] = None
    std_object_density: Optional[float] = None

    mean_relative_detection_density: Optional[float] = None
    std_relative_detection_density: Optional[float] = None

    mean_low_margin_fraction: Optional[float] = None   # association ambiguity summary
    std_low_margin_fraction: Optional[float] = None

    mean_assignment_ambiguity_rate: Optional[float] = None

    # ---- Occlusion aggregates (phi_occl) ----

    mean_bbox_overlap_rate: Optional[float] = None     # occl_rate proxy
    std_bbox_overlap_rate: Optional[float] = None

    mean_occlusion_iou_ratio_03: Optional[float] = None
    mean_occlusion_iou_ratio_05: Optional[float] = None

    mean_gt_occlusion_ratio: Optional[float] = None    # EVAL-ONLY; None at runtime
    mean_occlusion_streak_duration: Optional[float] = None  # occl_dur proxy (per-track mean)

    # ---- Illumination aggregates (phi_illum) ----

    mean_brightness_mean: Optional[float] = None       # brightness (Tier B)
    std_brightness_mean: Optional[float] = None

    mean_brightness_std: Optional[float] = None

    mean_rms_contrast: Optional[float] = None

    mean_sharpness_laplacian: Optional[float] = None   # blur proxy (Tier B)
    std_sharpness_laplacian: Optional[float] = None

    mean_fog_haze_proxy: Optional[float] = None        # fog proxy (Tier B)
    mean_rain_proxy: Optional[float] = None            # rain proxy (Tier B)
    mean_night_proxy: Optional[float] = None           # night proxy (Tier B)

    # ---- Motion aggregates (phi_motion) ----

    mean_median_object_speed: Optional[float] = None   # v_mean
    std_median_object_speed: Optional[float] = None    # v_var proxy

    mean_median_object_acceleration: Optional[float] = None

    mean_global_optical_flow_magnitude: Optional[float] = None  # camera_motion (Tier B)
    std_global_optical_flow_magnitude: Optional[float] = None

    mean_mahal_mean: Optional[float] = None            # KF calibration summary
    mean_mahal_gated_frac: Optional[float] = None      # gating-level prediction error rate

    mean_bbox_side_length: Optional[float] = None      # used for motion surprise threshold

    # ---- Detector aggregates (phi_det) ----

    mean_detection_confidence: Optional[float] = None  # conf_mean
    std_detection_confidence: Optional[float] = None   # conf_var proxy

    mean_low_confidence_ratio: Optional[float] = None  # two-stage trigger proxy
    mean_high_confidence_ratio: Optional[float] = None

    mean_small_object_ratio: Optional[float] = None    # small object prevalence

    mean_recall_proxy: Optional[float] = None          # EVAL-ONLY; None at runtime

    # ---- Appearance / ReID aggregates (phi_reid) ----

    mean_appearance_discriminability: Optional[float] = None   # disc
    std_appearance_discriminability: Optional[float] = None

    mean_appearance_intra_variance: Optional[float] = None     # intra_var

    # ---- Failure rate aggregates (computed if FailureRecords are provided) ----

    # Per-category failure rates: Dict[failure_cause -> fraction of frames with >= 1 such failure]
    # failure_cause keys match FAILURE_CAUSES list from core/schemas.py
    failure_rates: Optional[Dict[str, float]] = None

    # Dominant failure category for this sequence (the cause with highest failure_rate)
    dominant_failure_cause: Optional[str] = None

    # ---- Sequence-level metadata ----

    metadata: Optional[DomainMetadata] = None


# ---------------------------------------------------------------------------
# ParameterRecommendation — one recommendation from DomainParameterRecommender
# ---------------------------------------------------------------------------

@dataclass
class ParameterRecommendation:
    """
    A single parameter adjustment recommendation produced by DomainParameterRecommender.

    Placed in domain/schemas.py (not recommend.py) to avoid circular imports
    between recommend.py and analysis.py if analysis.py ever references it.

    Evidence level vocabulary (from RULE.md Rule 4 and DOMAIN_AWARE_THEORY.md Section 4):
    - "THEORETICALLY_GROUNDED": mechanism is formally derived in Theory doc
    - "EMPIRICALLY_SUPPORTED": backed by published tracker paper results
    - "HEURISTIC": rule-of-thumb without formal derivation or direct empirical support
    """

    parameter: str = ""
    # Parameter name. One of:
    #   "iou_threshold", "confidence_threshold", "appearance_weight",
    #   "max_age", "cmc_activation", "two_stage_matching"

    current_value: object = None
    # Current value of the parameter (None if unknown to the recommender).

    suggested_value: object = None
    # Recommended new value. Type depends on parameter:
    #   iou_threshold, confidence_threshold, appearance_weight: float
    #   max_age: int
    #   cmc_activation, two_stage_matching: bool

    trigger_condition: str = ""
    # Human-readable description of the domain pattern that activated this rule.
    # Example: "crowding_score=0.21 > 0.10 AND median_object_speed=22.3 > 12.0"

    evidence_level: str = "HEURISTIC"
    # "THEORETICALLY_GROUNDED" | "EMPIRICALLY_SUPPORTED" | "HEURISTIC"

    confidence: float = 0.0
    # Confidence in the recommendation. Range [0, 1].
    # Higher = more confident. 0.5 = uncertain; 0.8+ = strong recommendation.

    risk: str = ""
    # Free-text description of the trade-off and backfire condition.
    # Must describe WHEN NOT to apply this recommendation.

    theory_reference: str = ""
    # Section of DOMAIN_AWARE_THEORY.md that supports this recommendation.
    # Example: "DOMAIN_AWARE_THEORY.md Section 4.1"
```

---

## Usage Example (for Coder Agent reference — not part of the file)

```python
# In a calling script (not in domain/schemas.py):
from audittrack.domain.schemas import (
    FrameDomainContext,
    TrackLocalContext,
    SequenceDomainProfile,
    DomainMetadata,
    ParameterRecommendation,
    ObservabilityTier,
    WeatherLabel,
    SceneType,
    TimeOfDay,
)

# Create metadata
meta = DomainMetadata(
    image_width=1280,
    image_height=720,
    fps=25.0,
    scene_type=SceneType.OUTDOOR_STATIC,
    dataset_name="MOT17",
    sequence_name="MOT17-02-DPM",
    tracker_name="ByteTrackAdapter",
)

# Create a FrameDomainContext with only Tier A features computed
ctx = FrameDomainContext(
    frame_id=42,
    tier="A",
    detection_count=8,
    track_count=7,
    crowding_score=0.031,
    mean_detection_confidence=0.71,
    metadata=meta,
)
# All Tier B fields remain None (no image provided)
assert ctx.brightness_mean is None
assert ctx.gt_occlusion_ratio is None
```

---

*End of DOMAIN_CONTEXT_SCHEMA.md*
*Architecture Agent deliverable — Phase 2 Domain-Aware Sprint*
