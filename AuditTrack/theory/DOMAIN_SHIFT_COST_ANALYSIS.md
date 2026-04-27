# DOMAIN_SHIFT_COST_ANALYSIS: How Domain Changes Affect the Cost Distribution

**Document type:** Semi-formal analysis (Part III, File 2)
**Date:** 2026-04-23
**Parent:** AUDITTRACK_FRAMEWORK_DESIGN.md

---

## 0. Overview

AuditTrack decomposes each association decision into cost components (IoU, appearance, CMC, etc.). Domain shift alters the statistical properties of these components differently. This document analyzes three types of shift: environmental, category, and density.

For each shift type we characterize:
1. Expected effect on each cost component
2. Predicted failure category distribution change
3. What the AuditTrack audit trail would show

---

## 1. Environmental Shift (Fog, Rain, Night, Low-Resolution)

### 1.1 Effect on Cost Components

| Cost Component | Effect | Mechanism |
|---------------|--------|-----------|
| **IoU (C_iou)** | Mild degradation | Detection bbox quality degrades slightly (jitter, missed partial objects), but Kalman filter predictions are driven by motion, which is unaffected by visual degradation. IoU between prediction and detection may drop by ~5-15%. |
| **Appearance (C_app)** | Severe degradation | ReID features become noisy: fog/rain occlude texture, nighttime reduces color information, low resolution loses fine-grained features. Cosine distance between same-identity features increases; distance between different-identity features may decrease (all objects look similar in the dark). |
| **CMC (camera motion compensation)** | Moderate degradation | ECC or optical flow methods rely on feature matching between frames. In fog/rain/night, feature detection is degraded, leading to less accurate camera motion estimates. CMC-adjusted bboxes have higher alignment error. |
| **Confidence** | Severe degradation | Detector confidence drops across the board. True objects receive lower scores; the confidence gap between true and false detections narrows. |

### 1.2 Predicted Failure Category Distribution Change

| Failure Category | Clean Baseline | Under Environmental Shift | Direction |
|-----------------|---------------|--------------------------|-----------|
| detection_miss | Low-moderate | **Increases** | Detector misses more objects |
| appearance_ambiguity | Moderate | **Increases significantly** | ReID loses discriminability |
| occlusion | Scene-dependent | Unchanged or slight increase | Physical occlusion unchanged; visual occlusion (fog) counted differently |
| threshold_mismatch | Low | **Increases** | Marginal detections drop below threshold |
| motion_surprise | Low | Unchanged | Motion dynamics are independent of visual conditions |
| confidence_drop | Low-moderate | **Increases** | More detections pushed to Stage 2 |
| detector_hallucination | Low | May increase | Fog/rain can cause false detections (reflections, water droplets) |
| detector_fn | Moderate | **Increases** | Detector recall drops |
| association_fn | Low | **Increases** | Degraded costs lead to wrong/failed associations |

### 1.3 What the AuditTrack Audit Trail Shows

**Dominant factor shift:** In clean conditions, appearance-assisted trackers (DeepSORT, BoT-SORT, StrongSORT) show appearance as the dominant cost component for most matched pairs. Under environmental shift, the `dominant_component` field shifts toward IoU. This shift is directly readable from the CostDecomposition records.

**Decision margin compression:** The mean decision margin (gap between best and second-best assignment cost) decreases under environmental shift because appearance costs become less discriminative. This is measurable as mean_margin across the sequence.

**Unmatched rate increase:** The fraction of tracks that go unmatched per frame increases, reflecting both detection misses and failed associations.

**Cost distribution spread:** The variance of appearance costs within a frame increases (some features are still informative, others are completely degraded), while the mean shifts upward.

### 1.4 Quantitative Predictions

```
Under fog/rain/night:
  E[C_app | same_id] increases by ~30-60% (features less similar for correct pairs)
  E[C_app | diff_id] decreases by ~10-20% (features less discriminative for wrong pairs)
  => Discriminability ratio = E[C_app|diff] / E[C_app|same] decreases by ~40-60%

  E[C_iou | correct_pair] increases by ~5-15% (detection quality drops slightly)
  E[confidence | true_object] decreases by ~15-30%
```

These predictions are empirically testable by comparing AuditTrack cost statistics on MOT17 (clean) vs. BDD100K-night or synthetic fog-augmented sequences.

---

## 2. Category Shift (Novel Object Types)

### 2.1 Effect on Cost Components

| Cost Component | Effect | Mechanism |
|---------------|--------|-----------|
| **IoU (C_iou)** | Moderate degradation | Detector may produce less accurate bboxes for novel categories (unusual aspect ratios, sizes). Kalman filter priors (process noise) may not match new category dynamics. |
| **Appearance (C_app)** | Severe degradation | ReID networks are trained on specific categories (typically pedestrians). Novel categories (vehicles, animals, sports equipment) produce out-of-distribution features. Cosine distance loses semantic meaning. |
| **CMC** | Unaffected | Camera motion is category-independent. |
| **Confidence** | Moderate degradation | Detector confidence for novel categories is typically lower (less training data, distribution mismatch). Some novel objects may be missed entirely. |

### 2.2 Predicted Failure Category Distribution Change

| Failure Category | Standard Categories | Under Category Shift | Direction |
|-----------------|--------------------|--------------------|-----------|
| detection_miss | Low | **Increases significantly** | Novel categories may be completely missed |
| appearance_ambiguity | Moderate | **Increases** | ReID features are out-of-distribution |
| occlusion | Scene-dependent | Varies | Novel categories may have different occlusion patterns |
| threshold_mismatch | Low | **Increases** | Lower-confidence detections hit thresholds |
| motion_surprise | Low | **Increases** | Novel categories may have unfamiliar motion patterns (e.g., animals vs. pedestrians) |
| confidence_drop | Low-moderate | **Increases** | Novel detections tend to have lower confidence |
| detector_fn | Moderate | **Increases dramatically** | Category recall may approach zero for truly unseen classes |
| association_fn | Low | **Increases** | All cost components degrade for novel categories |

### 2.3 What the AuditTrack Audit Trail Shows

**Unmatched detection rate increases:** Novel objects that ARE detected often fail to match any existing track because the cost is too high across all components. AuditTrack's `unmatched_detections` count per frame rises.

**Appearance cost loses discriminative power:** For novel categories, the distribution of appearance costs between same-identity and different-identity pairs overlap more. AuditTrack's cost decomposition shows appearance cost values clustered in a narrow range regardless of identity.

**Track lifecycle pattern changes:** More frequent track births and deaths (short-lived tracks) as the tracker repeatedly loses and re-acquires novel objects. AuditTrack lifecycle events show fragmentation patterns.

**Failure attribution dominated by detection failures:** The `detector_fn` and `detection_miss` categories dominate the failure profile, indicating that the bottleneck is at the detection stage rather than association.

### 2.4 Quantitative Predictions

```
Under category shift (e.g., pedestrian-trained tracker on vehicles):
  Detection recall drops by ~20-50% for novel categories
  E[C_app | same_id, novel] ~ E[C_app | diff_id, novel]  (no discriminability)
  Track fragmentation rate increases by ~2-5x
  Mean track duration decreases by ~50-70%
```

---

## 3. Density Shift (Crowded to Sparse or Vice Versa)

### 3.1 Effect on Cost Components

| Cost Component | Effect (sparse -> crowded) | Mechanism |
|---------------|---------------------------|-----------|
| **IoU (C_iou)** | Significant degradation | More objects in proximity means more IoU overlap between wrong pairs. The cost matrix has more entries, and the minimum cost gap between correct and incorrect matches shrinks. |
| **Appearance (C_app)** | Moderate degradation | In crowded scenes, mutual occlusion degrades appearance features. Groups of similar-looking objects (pedestrians, vehicles) reduce appearance discriminability. |
| **CMC** | Unaffected | Camera motion is density-independent. |
| **Confidence** | Mild degradation | Crowded scenes may reduce detector confidence due to partial occlusion, but modern detectors handle this reasonably well. |

| Cost Component | Effect (crowded -> sparse) | Mechanism |
|---------------|---------------------------|-----------|
| **IoU (C_iou)** | Improved | Fewer objects mean less ambiguity; correct matches have much higher IoU than any alternative. |
| **Appearance (C_app)** | Improved | Less occlusion, more distinct objects, ReID features are more reliable. |
| **CMC** | Unaffected | Camera motion is density-independent. |
| **Confidence** | Improved | Less occlusion leads to higher detection confidence. |

### 3.2 Predicted Failure Category Distribution Change

| Failure Category | Sparse Scene | Crowded Scene | Transition Effect |
|-----------------|-------------|---------------|------------------|
| detection_miss | Low | Moderate-High | Mutual occlusion causes missed detections |
| appearance_ambiguity | Low | **High** | Similar nearby objects |
| occlusion | Low | **High** | More physical overlap |
| threshold_mismatch | Low | Moderate | Marginal IoU values due to proximity |
| motion_surprise | Low | Moderate | Interactions (pushing, stopping) cause non-linear motion |
| confidence_drop | Low | Moderate | Partial occlusion reduces confidence |
| detector_hallucination | Low | Low-Moderate | Crowded backgrounds may trigger false detections |
| double_detection | Low | **Moderate-High** | Overlapping objects trigger duplicate detections |
| detector_fn | Low | Moderate | Occluded objects missed |

### 3.3 What the AuditTrack Audit Trail Shows

**Decision margin decreases dramatically:** This is the primary signal. In crowded scenes, the cost matrix has more rows and columns, and the difference between the best and second-best assignment for each track shrinks. AuditTrack's `margin` field in CostDecomposition captures this directly.

**Ambiguity fraction increases:** The `low_margin_fraction` in CrossTrackerProfile (fraction of decisions with margin < threshold) increases proportionally with density. This single metric captures the "how confused is the tracker" question.

**Cost matrix size and density:** AuditTrack logs `num_detections` and `num_tracks` per frame. The cost matrix dimensions grow with density, and the fraction of non-gated entries (entries below the IoU threshold) also grows.

**IoU overlap between wrong pairs:** In crowded scenes, multiple detections may have non-trivial IoU with a single track prediction. AuditTrack's cost decomposition reveals when multiple candidates have similar IoU values.

### 3.4 Quantitative Predictions

```
Under density shift (sparse -> crowded, 2x object count):
  Mean decision margin decreases by ~40-60%
  Low-margin fraction increases by ~2-3x
  Cost matrix size grows quadratically: O(N_tracks * N_detections)
  IDSW increases super-linearly with density (more ambiguous pairs + more total pairs)
  Appearance ambiguity fraction of failures increases by ~2x
```

---

## 4. Interaction Between Shift Types

Domain shifts rarely occur in isolation. Common combinations:

| Combined Shift | Example | Dominant Effect |
|---------------|---------|----------------|
| Environmental + Density | Night + crowded intersection | Appearance becomes useless; IoU ambiguity increases; worst case for association |
| Environmental + Category | Rain + unfamiliar vehicle types | Detection recall and appearance both degrade catastrophically |
| Category + Density | Many novel objects in close proximity | Detection failure dominates; whatever IS detected faces ambiguous association |

AuditTrack's cost decomposition reveals which component degrades most under each combination, enabling practitioners to prioritize improvements (e.g., "upgrade detector" vs. "improve ReID" vs. "tune thresholds").

---

## 5. Summary Table: Shift Type vs. Cost Component Impact

| Shift Type | C_iou | C_app | C_cmc | Confidence | Primary Failure Mode |
|-----------|:-----:|:-----:|:-----:|:----------:|---------------------|
| Environmental (fog/rain/night) | Mild down | **Severe down** | Moderate down | **Severe down** | Appearance ambiguity, detection miss |
| Category (novel objects) | Moderate down | **Severe down** | Unaffected | Moderate down | Detection miss, detector FN |
| Density (sparse -> crowded) | **Significant down** | Moderate down | Unaffected | Mild down | Appearance ambiguity, occlusion |
| Density (crowded -> sparse) | Up | Up | Unaffected | Up | Baseline failure modes |

"Down" means the cost component becomes less useful for correct association (higher cost for correct pairs, lower discriminability).

---

## 6. Paper Framing

This analysis supports the paper's argument that AuditTrack's cost decomposition is informative because different domain shifts produce different, predictable signatures in the cost component distributions. The analysis should be presented as:

1. **Hypotheses** derived from understanding each cost component's vulnerability to each shift type.
2. **AuditTrack as the measurement instrument** that makes these hypotheses testable.
3. **Empirical validation** on MOT17 (standard) vs. DanceTrack (density/appearance shift) vs. BDD100K (environmental/category shift).
4. **Practitioner guidance:** The shift-cost table tells users which components to focus on when deploying to a new domain.

---

*End of domain shift cost analysis. This document provides the theoretical basis for AuditTrack's ability to diagnose domain-induced tracking failures.*
