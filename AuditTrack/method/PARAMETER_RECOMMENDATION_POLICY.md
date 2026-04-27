# PARAMETER_RECOMMENDATION_POLICY.md — Complete Policy for `DomainParameterRecommender`

**Document type:** Implementation policy specification
**Author:** Architecture Agent
**Date:** 2026-04-27
**Audience:** Coder Agent (primary), Reviewer Agent, LaTeX Agent

**Source documents:**
- `theory/DOMAIN_AWARE_THEORY.md` Sections 4.1–4.6 (theoretical basis per recommendation)
- `method/DOMAIN_CONTEXT_FEATURES.md` (feature definitions and value ranges)
- `RULE.md` Rules 4 and 9 (no overclaiming; correlation ≠ causation in all outputs)

**Mandatory disclaimer (must appear in all generated output strings and log entries):**
> "Domain-conditioned parameter recommendations are correlation-based. They identify
> statistical associations between domain features and tracking failure patterns.
> They do not imply causal mechanisms and require empirical validation per dataset."

---

## Overview

The `DomainParameterRecommender` applies six independent rules to a `SequenceDomainProfile`.
Each rule fires when its trigger condition is met. Multiple rules can fire simultaneously.
The recommender never modifies tracker state — it returns `List[ParameterRecommendation]`
that the caller may or may not act on.

**Evidence level vocabulary:**
- `THEORETICALLY_GROUNDED`: The direction of adjustment (increase/decrease) is formally
  derived from cost distribution models in `DOMAIN_AWARE_THEORY.md`. The magnitude is
  approximate/heuristic even when the direction is grounded.
- `EMPIRICALLY_SUPPORTED`: The recommendation is backed by published tracker paper results
  (e.g., ByteTrack, BoT-SORT, StrongSORT). The mechanism may not be formally derived.
- `HEURISTIC`: Rule-of-thumb based on domain knowledge. No formal derivation or direct
  empirical support. Requires user validation before application.

**Feature availability note:** Rules that reference Tier B features (`brightness_mean`,
`sharpness_laplacian`, `global_optical_flow_magnitude`, etc.) will have those fields as
`None` when images were not provided. Each rule must explicitly check `is not None` before
using Tier B fields. When a Tier B field is `None`, the rule may still fire on Tier A
features alone, but with lower confidence.

---

## Rule 1: `iou_threshold` — Loosen IoU Matching Threshold

**Parameter name in `ParameterRecommendation.parameter`:** `"iou_threshold"`

### Trigger Condition

The rule fires when any of the following sub-conditions are TRUE:

```
Sub-condition 1A (density trigger):
    profile.mean_crowding_score is not None
    AND profile.mean_crowding_score > 0.10
    Interpretation: many detection pairs overlap (crowded scene).
    Theory: high rho raises E[c_iou | correct pair] (Theory Section 1.2.1);
            the correct pair's IoU shrinks as objects crowd each other.

Sub-condition 1B (motion trigger):
    profile.mean_median_object_speed is not None
    AND profile.mean_bbox_side_length is not None
    AND profile.mean_median_object_speed > profile.mean_bbox_side_length * 0.20
    Interpretation: objects move > 20% of their size per frame; Kalman CV model error
                   pushes the correct pair toward the threshold.
    Theory: high v_var raises E[c_iou | correct pair] (Theory Section 1.2.4).
```

**Confidence:**
- Only 1A fires: 0.65
- Only 1B fires: 0.65
- Both 1A and 1B fire: 0.85
- Neither fires: rule does not produce a recommendation

### Suggested Action

```python
suggested_value = max(0.10, (iou_threshold_current or 0.45) - 0.10)
# Lower the threshold by 0.10, floored at 0.10.
# If current value is unknown, assume 0.45 (DeepSORT/SORT default).
```

**Direction:** DECREASE (loosen the gate — admit more candidates above the new threshold).

### Evidence Level

`"THEORETICALLY_GROUNDED"` for the direction (Section 4.1: the domain raises correct-pair cost
above the gate, causing threshold_mismatch failures; lowering the gate directly addresses this).
`"HEURISTIC"` for the magnitude (−0.10 is a round-number heuristic; optimal delta requires
empirical calibration per dataset as stated in Theory Section 4.1).

Combined label for `evidence_level` field: `"THEORETICALLY_GROUNDED"`
(the direction claim is grounded; note the heuristic magnitude in the `risk` field).

### Risk and When NOT to Apply

```
Risk (backfire condition):
    Lowering tau_match in high-density scenes (crowding_score > 0.30) is dangerous.
    As rho increases, wrong-pair IoU also increases (Theory 1.2.1b: "wrong-pair cost
    DECREASES as rho increases"). Lowering tau_match admits these wrong pairs, causing
    IDSW that exceeds the reduction in threshold_mismatch failures.

When NOT to apply:
    - crowding_score > 0.30: backfire zone (Theory 4.1 explicitly warns of this).
    - low_margin_fraction is already > 0.40: further lowering the threshold will not
      help because the ambiguity is already at the margin level, not the gate level.
    - If the primary failure cause in profile.failure_rates is "appearance_ambiguity"
      (not "threshold_mismatch"): this rule does not address appearance ambiguity;
      Rule 3 (w_app reduction) is more appropriate.

Trade-off statement for `risk` field:
    "Lowering tau_match reduces threshold_mismatch failures (correct pairs pass the gate)
     but increases IDSW because wrong pairs with moderate IoU also pass. Backfire occurs
     when crowding_score > 0.30: do not apply in that regime. Magnitude of -0.10 is a
     heuristic; validate empirically per dataset (Theory Section 4.1)."
```

### `theory_reference`

`"DOMAIN_AWARE_THEORY.md Section 4.1"`

---

## Rule 2: `confidence_threshold` — Lower Confidence Threshold

**Parameter name:** `"confidence_threshold"`

### Trigger Condition

```
Sub-condition 2A (illumination + low confidence):
    profile.mean_detection_confidence is not None
    AND profile.mean_detection_confidence < 0.50
    AND (
        (profile.mean_night_proxy is not None AND profile.mean_night_proxy > 0.40)
        OR
        (profile.mean_brightness_mean is not None AND profile.mean_brightness_mean < 0.25)
    )
    Interpretation: detector is under-confident AND illumination degradation is confirmed
                   by Tier B features OR night_proxy.
    Theory: brightness degradation lowers conf_mean; low conf_mean -> detections land
            below tau_conf -> DETECTION_MISS (Theory Section 1.2.3 and 4.2).

Sub-condition 2B (severe confidence drop, Tier B not required):
    profile.mean_detection_confidence is not None
    AND profile.mean_detection_confidence < 0.40
    Interpretation: detector systematically under-confident regardless of cause.
    Theory: any scene where conf_mean < 0.40 has significant mass in the low-confidence
            band; lowering tau_conf retains more true objects (Theory Section 4.2).
```

**Confidence:**
- Only 2B fires (no Tier B confirmation): 0.60
- 2A fires (Tier B confirms illumination): 0.80
- Both 2A and 2B fire: 0.85

### Suggested Action

```python
suggested_value = max(0.10, (confidence_threshold_current or 0.50) - 0.10)
# Lower threshold by 0.10, floored at 0.10.
```

**Direction:** DECREASE (admit more detections by accepting lower confidence).

### Evidence Level

`"EMPIRICALLY_SUPPORTED"` — ByteTrack (Zhang et al., 2022) demonstrates that a two-stage
threshold strategy (high threshold for Stage 1, low threshold for Stage 2) improves MOTA
by recovering low-confidence true objects. The general principle of lowering tau_conf under
detector degradation is also theoretically supported by Neyman-Pearson detection theory
(Theory Section 4.2).

### Risk and When NOT to Apply

```
Risk (backfire condition):
    Lowering tau_conf admits false positives. In high-clutter, high-motion scenes,
    background_confusion and detector_hallucination FPs can corrupt tracks: a stable
    confirmed track may be attracted to a false positive that scores higher IoU than
    the true object.

When NOT to apply:
    - bbox_overlap_rate > 0.40: dense, overlapping detections; admitting more
      detections (by lowering tau_conf) dramatically increases FP count.
    - profile.dominant_failure_cause == "detector_hallucination": the detector is
      already producing too many spurious boxes; lowering tau_conf makes this worse.
    - If a two-stage strategy is already active (two_stage_matching = True): the
      low-confidence band is already recovered by Stage 2; do not double-lower tau_conf.

Trade-off statement for `risk` field:
    "Lowering tau_conf retains more true objects but admits more false positives.
     Especially dangerous in high-clutter scenes (background_confusion risk).
     Do not apply if bbox_overlap_rate > 0.40 or if two-stage matching is active.
     This rule is most reliable when Tier B illumination features confirm degradation
     (confidence 0.80 vs. 0.60 without Tier B)."
```

### `theory_reference`

`"DOMAIN_AWARE_THEORY.md Section 4.2"`

---

## Rule 3: `appearance_weight` — Reduce Appearance Weight Under Low-Discriminability Conditions

**Parameter name:** `"appearance_weight"`

### Trigger Condition

```
Sub-condition 3A (Tier B: direct illumination evidence):
    profile.mean_brightness_mean is not None
    AND profile.mean_brightness_mean < 0.25
    Interpretation: scene is dark; appearance features lose discriminative power.
    Theory: discriminability disc(phi_illum) decreases as brightness -> 0 (Theory 1.2.3).

Sub-condition 3B (Tier B: blur evidence):
    profile.mean_sharpness_laplacian is not None
    AND profile.mean_sharpness_laplacian < 50.0
    Interpretation: scene is severely blurry; texture features unavailable.
    Theory: h(blur) decreases multiplicatively (Theory 1.2.3 degradation model).

Sub-condition 3C (Tier A: appearance cost evidence — for trackers with appearance):
    profile.mean_appearance_discriminability is not None
    AND profile.mean_appearance_discriminability < 1.5
    Interpretation: appearance cost distributions for same-id vs. diff-id nearly overlap.
    Theory: disc < disc_cross -> appearance is less informative than IoU (Theory 1.2.6).
```

**Confidence:**
- Only 3C fires (Tier A evidence): 0.70
- Only 3A or 3B fires (Tier B evidence): 0.70
- Two or more conditions fire: 0.85

**Applicable trackers:** DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT.
**Not applicable:** SORT, ByteTrack, OC-SORT (w_app = 0 already; no appearance component).
The `risk` field must explicitly state this.

### Suggested Action

```python
suggested_value = max(0.0, (appearance_weight_current or 0.5) * 0.5)
# Halve the appearance weight, floored at 0.0.
# If current value is unknown, assume 0.5 (DeepSORT default).
```

**Direction:** DECREASE (reduce reliance on appearance; shift toward IoU-dominant matching).

### Evidence Level

`"THEORETICALLY_GROUNDED"` — the mechanism is formally derived in Theory Section 1.2.6
(discriminability crossover disc_cross) and Section 4.3 (parameter-failure interaction).
The specific multiplicative degradation model (Theory 1.2.3) supports when illumination
and blur trigger this rule. The suggested magnitude (halving) is heuristic.

### Risk and When NOT to Apply

```
Risk (backfire condition):
    In sparse scenes with poor illumination AND non-linear motion (high v_var), reducing
    w_app leaves the tracker with only IoU. If objects also move non-linearly, IoU-only
    association is unreliable. The optimal response in that case is to lower BOTH w_app
    AND tau_match simultaneously, not w_app alone.

    Backfire: in dense scenes (crowding_score > 0.20) where illumination is adequate,
    appearance is the only component that can disambiguate spatially close objects.
    Reducing w_app in that case increases IDSW from IoU ambiguity.

When NOT to apply:
    - SORT, ByteTrack, OC-SORT: already w_app = 0; recommendation has no effect.
    - profile.mean_crowding_score > 0.20 AND profile.mean_brightness_mean > 0.35:
      Dense + adequate illumination -> appearance still useful; do not reduce.
    - When both Rule 1 (tau_match reduction) and Rule 3 (w_app reduction) fire
      simultaneously in a sparse dark scene: lower both, but note the risk explicitly.

Trade-off statement for `risk` field:
    "Reducing w_app shifts association to IoU-dominant. Applicable only to appearance-
     capable trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT). Backfire in dense
     scenes (crowding_score > 0.20): appearance needed to disambiguate nearby objects.
     In sparse dark scenes with high motion, lower tau_match concurrently (Theory 4.3)."
```

### `theory_reference`

`"DOMAIN_AWARE_THEORY.md Section 4.3"`

---

## Rule 4: `max_age` — Adjust max_age for Scene Occlusion Characteristics

**Parameter name:** `"max_age"`

This rule has two opposing directions. They are mutually exclusive: only one fires per call.

### Trigger Condition — INCREASE Direction

```
Condition for increasing max_age (long-occlusion scenes):
    profile.mean_occlusion_streak_duration is not None
    AND profile.mean_occlusion_streak_duration > (max_age_current or 30)
    Interpretation: characteristic occlusion duration in this scene exceeds the current
                   max_age; tracks are dying prematurely, causing fragmentation.
    Theory: P(Frag | max_age) ~ P(occl_dur > max_age) (Theory 4.4); when this
            probability is non-negligible, max_age must exceed occl_dur.
```

**Confidence:** 0.75

**Suggested action for INCREASE:**
```python
suggested_value = int(profile.mean_occlusion_streak_duration * 1.5 + 5)
# Add 50% safety margin plus 5 frames buffer.
# Example: mean_occlusion_streak_duration = 20 -> suggested max_age = 35.
```

**Direction:** INCREASE (extend track survival beyond the characteristic occlusion length).

### Trigger Condition — DECREASE Direction

```
Condition for decreasing max_age (dynamic entry/exit scenes):
    profile.mean_occlusion_streak_duration is not None
    AND profile.mean_occlusion_streak_duration < 2.0
    AND profile.mean_relative_detection_density is not None
    AND profile.mean_relative_detection_density > 1.5
    Interpretation: objects rarely stay unmatched (streak < 2 frames), but detection
                   count is highly variable (density spikes). This pattern indicates
                   rapid object entry/exit; long max_age creates ghost tracks.
    Theory: P(ghost_IDSW | max_age) ~ max_age * P(false_match_per_frame)
            (Theory 4.4); in dynamic scenes, this product grows faster than
            the fragmentation reduction from long max_age.
```

**Confidence:** 0.60 (lower confidence because the dynamic-entry detection is indirect).

**Suggested action for DECREASE:**
```python
suggested_value = max(1, (max_age_current or 30) // 2)
# Halve the max_age, with floor at 1.
```

**Direction:** DECREASE (kill ghost tracks faster in rapidly changing scenes).

### Evidence Level

`"THEORETICALLY_GROUNDED"` for both directions — Theory Section 4.4 formally derives
both the fragmentation risk (P(Frag | max_age)) and the ghost track risk
(P(ghost_IDSW | max_age)) as functions of characteristic occlusion duration.

### Risk and When NOT to Apply (Both Directions)

**INCREASE direction:**
```
Backfire condition:
    In surveillance scenes where objects genuinely stop (parked vehicles, seated spectators),
    increasing max_age allows ghost tracks from truly absent objects to persist indefinitely.
    Kalman uncertainty grows; the ghost eventually matches a new entering object -> IDSW.

When NOT to apply (INCREASE):
    - If scene_type == OUTDOOR_STATIC and objects are often stationary (parked vehicles):
      ghost tracks from stopped objects are indistinguishable from long-occlusion tracks.
    - Do not increase max_age beyond 50 without empirical validation (Theory 4.4 warning).

Trade-off statement:
    "Increasing max_age reduces fragmentation for long occlusions but allows ghost tracks
     in scenes with stationary objects. Backfire: ghost tracks in stationary-object scenes
     eventually cause IDSW with new entrants. Cap at 50 without dataset-specific validation."
```

**DECREASE direction:**
```
Backfire condition:
    In scenes with actual occlusions (tunnels, under bridges, dense crowds), decreasing
    max_age causes premature track death, resulting in fragmentation: every re-emergence
    from occlusion creates a new track.

When NOT to apply (DECREASE):
    - If profile.mean_bbox_overlap_rate > 0.30: real occlusions are likely (not dynamic entry);
      short max_age would kill occluded tracks prematurely.

Trade-off statement:
    "Decreasing max_age kills ghost tracks faster but causes fragmentation if real occlusions
     exist. Only apply when bbox_overlap_rate < 0.30 (few real occlusions) and
     occlusion_streak_duration < 2 (most unmatched tracks quickly die naturally anyway)."
```

### `theory_reference`

`"DOMAIN_AWARE_THEORY.md Section 4.4"`

---

## Rule 5: `cmc_activation` — Activate Camera Motion Compensation

**Parameter name:** `"cmc_activation"`

### Trigger Condition

```
Condition:
    profile.mean_global_optical_flow_magnitude is not None
    AND profile.mean_global_optical_flow_magnitude > 5.0
    Interpretation: mean camera motion exceeds 5 pixels/frame (at downsampled resolution);
                   Kalman predictions are systematically offset by camera displacement,
                   increasing c_iou for all correct pairs.
    Theory: IoU loss from camera motion (no CMC): E[c_iou_shift] ~ f(camera_motion,
            object_size); for objects smaller than camera displacement, IoU -> 1.0
            (complete loss). CMC directly addresses this by aligning track predictions
            to the camera frame (Theory 1.2.4, 4.5).
```

**Confidence:**
- `5.0 <= global_optical_flow_magnitude <= 10.0`: 0.65 (moderate camera motion)
- `global_optical_flow_magnitude > 10.0`: 0.80 (significant camera motion)

**Applicable trackers:** BoT-SORT (GMC module), StrongSORT (ECC-based CMC).
**Not applicable:** SORT, ByteTrack, DeepSORT, OC-SORT, Deep OC-SORT (no CMC module).
The `risk` field must state this.

### Suggested Action

```python
suggested_value = True
# Activate CMC. The caller must verify that the tracker adapter supports CMC.
```

**Direction:** ENABLE (turn on camera motion compensation).

### Evidence Level

`"EMPIRICALLY_SUPPORTED"` — BoT-SORT (Aharon et al., 2022) and StrongSORT (Du et al., 2023)
both demonstrate that CMC improves MOTA/HOTA on dynamic-camera sequences (e.g., MOT20 indoor
sequences, drone footage). The theoretical derivation in Theory Section 1.2.4 and 4.5 provides
the mechanistic explanation.

### Risk and When NOT to Apply

```
Backfire condition:
    In scenes where large objects in motion dominate the frame (e.g., a single large vehicle
    filling > 30% of the frame), the CMC algorithm may mistake object motion for camera motion,
    inverting the compensation. The result: larger c_iou for correct pairs after CMC than before.

    Additional backfire: in low-texture or blurry scenes (sharpness_laplacian < 50), the
    frame-to-frame feature matching used by ECC/optical flow is unreliable. CMC may introduce
    a systematic offset in the wrong direction.

When NOT to apply:
    - profile.mean_object_density > 0.30: large objects dominate; CMC may estimate object
      motion as camera motion (backfire zone per Theory 4.5).
    - profile.mean_sharpness_laplacian is not None AND profile.mean_sharpness_laplacian < 50:
      low texture/blur degrades CMC accuracy; risk of wrong-direction compensation.
    - Tracker does not support CMC (SORT, ByteTrack, DeepSORT, OC-SORT, Deep OC-SORT):
      recommendation is informational only.
    - global_optical_flow_std is not None AND global_optical_flow_std > mean * 0.50:
      highly inconsistent flow suggests object-dominant frame; CMC backfire risk.

Trade-off statement for `risk` field:
    "CMC corrects IoU loss from camera motion but relies on frame-to-frame feature matching.
     Backfire when large moving objects dominate (may invert compensation). Not applicable to
     SORT, ByteTrack, DeepSORT, OC-SORT, Deep OC-SORT — only BoT-SORT and StrongSORT support
     CMC. In blurry/night scenes, CMC accuracy degrades (Theory 4.5 backfire condition)."
```

### `theory_reference`

`"DOMAIN_AWARE_THEORY.md Section 4.5"`

---

## Rule 6: `two_stage_matching` — Activate Two-Stage Matching

**Parameter name:** `"two_stage_matching"`

### Trigger Condition

```
Condition:
    profile.mean_low_confidence_ratio is not None
    AND profile.mean_low_confidence_ratio > 0.20
    Interpretation: more than 20% of detections land in the low-confidence band
                   (below the primary threshold but above the secondary threshold).
                   Two-stage matching recovers these true objects in Stage 2 using
                   IoU-only association with already-unmatched tracks.
    Theory: P(detection -> Stage 2) = P(l < confidence < h) increases as conf_mean
            decreases (Theory 1.2.5, 4.6). When this probability exceeds 0.20, the
            fragmentation reduction from Stage 2 recovery is likely to outweigh
            the increased Stage 2 IDSW.
```

**Confidence:**
- `0.20 <= low_confidence_ratio <= 0.40`: 0.70 (moderate low-confidence band)
- `low_confidence_ratio > 0.40`: 0.55 (very high; detector may be failing entirely;
  less confident because Stage 2 may not be able to recover objects reliably at this level)

**Applicable trackers:** ByteTrack (native), BoT-SORT (built on ByteTrack).
**Not applicable:** SORT, DeepSORT, OC-SORT, StrongSORT, Deep OC-SORT (single-stage by design).
The `risk` field must state this.

### Suggested Action

```python
suggested_value = True
# Activate two-stage matching. The caller must verify tracker adapter supports it.
```

**Direction:** ENABLE (add low-confidence recovery stage).

### Evidence Level

`"EMPIRICALLY_SUPPORTED"` — ByteTrack (Zhang et al., 2022) demonstrates MOTA improvement
from two-stage matching on MOTXX, DanceTrack, and other benchmarks by recovering
low-confidence detections that are true objects. No formal theoretical derivation of the
exact threshold (20%) exists; it is derived from typical ByteTrack hyperparameter settings.

### Risk and When NOT to Apply

```
Backfire condition:
    In high-density scenes with many low-confidence detections (crowded, partially occluded),
    Stage 2 produces a large cost matrix with many ambiguous IoU candidates. Wrong Stage 2
    matches corrupt tracks that survived Stage 1 cleanly. The net MOTA change can be negative
    if Stage 2 IDSW exceeds the fragmentation reduction.

    Key risk: Stage 2 is IoU-only (appearance disabled). In dense scenes where objects are
    spatially close, IoU ambiguity is high and wrong assignments are likely.

When NOT to apply:
    - profile.mean_crowding_score > 0.30: high crowding makes Stage 2 IoU matching dangerous
      (many wrong candidates pass the gate). Backfire zone per Theory 4.6.
    - profile.dominant_failure_cause == "double_detection": many low-confidence detections
      are duplicates, not true objects; Stage 2 would match ghost detections.
    - Tracker is single-stage (SORT, DeepSORT, OC-SORT, StrongSORT, Deep OC-SORT):
      recommendation is informational only; not applicable without architectural change.
    - low_confidence_ratio > 0.60: detector may be failing entirely (wrong model for domain);
      Stage 2 cannot recover if the detector is not producing valid bboxes at all.

Trade-off statement for `risk` field:
    "Two-stage matching recovers low-confidence true objects but increases IDSW in Stage 2
     (IoU-only, no appearance). Backfire when crowding_score > 0.30: Stage 2 cost matrix
     becomes highly ambiguous. Applies only to ByteTrack and BoT-SORT. If low_confidence_ratio
     > 0.60, detector failure is the underlying cause; Stage 2 is insufficient remedy
     (Theory Section 4.6)."
```

### `theory_reference`

`"DOMAIN_AWARE_THEORY.md Section 4.6"`

---

## Summary Table

| Rule | Parameter | Trigger Feature(s) | Trigger Threshold | Direction | Evidence | Confidence Range | Backfire Condition |
|------|-----------|-------------------|-------------------|-----------|----------|------------------|--------------------|
| 1 | `iou_threshold` | `crowding_score`, `median_object_speed` | crowding > 0.10 OR speed > 20% bbox size | DECREASE −0.10 | THEORETICALLY_GROUNDED | 0.65–0.85 | crowding > 0.30 (wrong-pair admissions) |
| 2 | `confidence_threshold` | `mean_detection_confidence`, `night_proxy` or `brightness_mean` | conf < 0.50 + night OR conf < 0.40 | DECREASE −0.10 | EMPIRICALLY_SUPPORTED | 0.60–0.85 | bbox_overlap_rate > 0.40 (FP explosion) |
| 3 | `appearance_weight` | `brightness_mean`, `sharpness_laplacian`, `appearance_discriminability` | brightness < 0.25 OR lap < 50 OR disc < 1.5 | DECREASE ×0.5 | THEORETICALLY_GROUNDED | 0.70–0.85 | crowding > 0.20 with adequate brightness |
| 4a | `max_age` | `mean_occlusion_streak_duration` | streak > max_age_current | INCREASE ×1.5+5 | THEORETICALLY_GROUNDED | 0.75 | Stationary objects create ghost tracks |
| 4b | `max_age` | `mean_occlusion_streak_duration`, `relative_detection_density` | streak < 2 AND density > 1.5 | DECREASE ÷2 | THEORETICALLY_GROUNDED | 0.60 | Real occlusions: premature track death |
| 5 | `cmc_activation` | `global_optical_flow_magnitude` | flow > 5.0 px/frame | ENABLE | EMPIRICALLY_SUPPORTED | 0.65–0.80 | Large object dominates frame (wrong CMC) |
| 6 | `two_stage_matching` | `mean_low_confidence_ratio` | low_conf_ratio > 0.20 | ENABLE | EMPIRICALLY_SUPPORTED | 0.55–0.70 | crowding > 0.30 (Stage 2 ambiguity) |

---

## Implementation Contracts for Coder Agent

1. **Independence:** Each rule is a private method `_rule_<parameter_name>(self, profile)`.
   Rules do not call each other and do not share state. Multiple rules may fire on the same
   profile call and produce multiple recommendations in the returned list.

2. **Null safety:** Every rule checks `is not None` on each profile field before comparing.
   A rule must not raise if a field is `None` — it should either skip the condition or
   lower confidence as documented above.

3. **Backward compatibility:** If `SequenceDomainProfile` has all fields `None` (no domain
   data collected), all rules return empty lists. The recommender never raises.

4. **Overclaim prevention (RULE.md Rule 4):** The `trigger_condition` string in every
   `ParameterRecommendation` must use hedged language: "correlates with", "suggests",
   "may indicate". Never "causes", "proves", "guarantees".
   Example: "crowding_score=0.21 > 0.10 suggests elevated threshold_mismatch risk"

5. **Faithfulness tag:** The `risk` field of every recommendation must include the phrase
   "Domain-conditioned recommendation; validate empirically per dataset."

6. **Tracker applicability:** Rules 3, 5, and 6 include a `risk` note about which trackers
   they apply to. The recommender itself does not filter by tracker; the caller is responsible
   for ignoring recommendations not applicable to their tracker.

7. **Test requirement (Tester Agent):** `test_recommend.py` must verify:
   - A profile with all fields `None` returns an empty list.
   - Each rule fires correctly on a hand-crafted profile with known values.
   - Each returned recommendation has all required fields populated (non-empty strings,
     `confidence` in [0, 1], valid `evidence_level` value).
   - The `trigger_condition` string does not contain "causes", "proves", or "guarantees".
   - The `risk` string contains "validate empirically".

---

## Output Formatting Contract (for `DomainAwareExplainer.explain_recommendations()`)

The explainer formats each recommendation as a multi-line block:

```
Parameter Recommendation: iou_threshold
  Current value:    0.45 (assumed default)
  Suggested value:  0.35
  Trigger:          crowding_score=0.21 > 0.10 AND median_object_speed=18.2 > 12.0
                    (suggests elevated threshold_mismatch risk; correlation-based)
  Evidence level:   THEORETICALLY_GROUNDED
  Confidence:       0.85
  Risk:             Lowering tau_match reduces threshold_mismatch but increases IDSW
                    in dense scenes. Backfire when crowding_score > 0.30. Magnitude
                    of -0.10 is a heuristic; validate empirically per dataset.
  Theory:           DOMAIN_AWARE_THEORY.md Section 4.1

  [Domain-conditioned recommendation; validate empirically per dataset.
   Recommendations are observational correlates, not causal mechanisms.]
```

The disclaimer block in brackets must appear once, at the end of each recommendation block.

---

*End of PARAMETER_RECOMMENDATION_POLICY.md*
*Architecture Agent deliverable — Phase 2 Domain-Aware Sprint*
*All rules are directly traceable to DOMAIN_AWARE_THEORY.md Sections 4.1–4.6.*
