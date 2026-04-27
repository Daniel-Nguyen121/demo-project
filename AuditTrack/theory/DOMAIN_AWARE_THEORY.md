# DOMAIN_AWARE_THEORY: Formal Framework for Domain-Conditioned Tracking Audit

**Document type:** Theory extension — Domain-Aware Sprint
**Date:** 2026-04-27
**Version:** 1.0
**Parent documents:**
  - DOMAIN_SHIFT_COST_ANALYSIS.md (environmental/category/density shift analysis)
  - PARAMETER_TO_FAILURE_ANALYSIS.md (parameter-failure relationships)
  - TRACKER_CAPABILITY_ANALYSIS.md (tracker design fingerprints)
  - THEORY_EXPLANATION_SYNTHESIS.md (synthesis and paper framing)
  - FAILURE_TAXONOMY_JUSTIFICATION.md (11-category taxonomy)
  - method/weighting/WEIGHTING_FORMULAS.md (cost notation and formulas)

**Scope:** This document builds on but does not duplicate the analyses above. It formalizes the link
between measurable domain/context features and (1) cost distribution changes, (2) decision margin
behavior, (3) failure category shifts, and (4) parameter sensitivity. It also defines faithfulness
criteria for domain-conditioned explanations.

---

## 0. Notation Reference

Notation follows WEIGHTING_FORMULAS.md and PARAMETER_TO_FAILURE_ANALYSIS.md unless extended here.

| Symbol | Definition |
|--------|-----------|
| T | A specific tracker instance (e.g., SORT, DeepSORT, ByteTrack) |
| S_T | Set of cost components available in tracker T |
| w_k^T | Effective weight for component k under tracker T (capability-aware masking) |
| c_k(i, j) | Raw cost of component k for (track i, detection j) pair |
| C(i, j) | Final combined cost: sum_{k in S_T} w_k^T * c_k(i, j) |
| m(i) | Decision margin for track i: second-best cost minus best cost in the cost matrix row |
| tau_match | IoU matching threshold |
| tau_conf | Detection confidence threshold |
| w_app | Appearance weight (= w_appearance^T) |
| max_age | Maximum frames a track survives without a match |
| rho | Scene density: mean active object count per frame |
| phi | Domain feature vector (defined in Section 1) |
| phi_k | k-th element of the domain feature vector |
| F_k | Failure category k, k in {1, ..., 11} (see FAILURE_TAXONOMY_JUSTIFICATION.md) |
| P(F_k) | Marginal probability of failure category k |
| P(F_k | phi) | Domain-conditioned probability of failure category k |
| Delta_k(phi) | Domain-induced shift: P(F_k | phi) - P(F_k | phi_0) where phi_0 is baseline |
| disc(c_app) | Appearance discriminability: E[c_app | diff_id] / E[c_app | same_id]; higher is better |

---

## 1. Contribution 1: Domain Feature -> Cost Distribution Model

### 1.1 Domain Feature Vector Definition

[DEFINITION] The domain feature vector phi is an m-dimensional real-valued vector capturing
scene-level context that influences tracker behavior. We partition phi into six feature groups:

```
phi = [phi_density, phi_occl, phi_illum, phi_motion, phi_det, phi_reid]

phi_density in R^3:
  phi_density = (rho, sigma_rho, rho_max)
  rho        = mean active object count per frame
  sigma_rho  = standard deviation of object count across frames (density variability)
  rho_max    = maximum instantaneous object count in the sequence

phi_occl in R^2:
  phi_occl = (occl_rate, occl_dur)
  occl_rate = fraction of track-frames with bbox overlap > 0.5 against another bbox
  occl_dur  = mean uninterrupted occlusion duration in frames

phi_illum in R^3:
  phi_illum = (brightness, blur, contrast)
  brightness = mean frame luminance (0-255, normalized to [0,1])
  blur       = mean Laplacian variance (proxy for sharpness; lower = blurrier)
  contrast   = image RMS contrast (std of pixel intensities / mean)

phi_motion in R^3:
  phi_motion = (v_mean, v_var, camera_motion)
  v_mean     = mean inter-frame displacement of tracked objects (px/frame)
  v_var      = variance of inter-frame displacements (motion non-linearity proxy)
  camera_motion = mean optical flow magnitude of background pixels (camera motion magnitude)

phi_det in R^3:
  phi_det = (conf_mean, conf_var, recall_proxy)
  conf_mean    = mean detection confidence across all detections
  conf_var     = variance of detection confidence
  recall_proxy = fraction of GT boxes with at least one IoU > 0.5 match to a detection

phi_reid in R^2:
  phi_reid = (disc, intra_var)
  disc      = appearance discriminability: E[c_app|diff_id] / E[c_app|same_id]
  intra_var = intra-track appearance cost variance (appearance stability)
```

**Total dimensionality:** m = 16 features across 6 groups.

### 1.2 Effect of Each Feature Group on the Cost Matrix Distribution

For each group we characterize the effect on E[c_k], Var[c_k], and tail behavior.

#### 1.2.1 Density Group (phi_density)

[THEOREM-LIKE] As rho increases:

(a) **IoU cost (c_iou):** Expected value increases for correct pairs; distribution spreads.

```
E[c_iou | correct pair, rho] = (1 - E[IoU_correct | rho])

As rho increases, object proximity decreases mean inter-object distance,
making Kalman-predicted bboxes overlap with more detections simultaneously.
The correct pair's IoU decreases (prediction quality unchanged, but occluded
partial bbox returned by detector).

Approximation:
  E[c_iou | correct, rho] ~= E[c_iou | correct, rho_0] + alpha_rho * (rho - rho_0)
  where alpha_rho > 0 is a scene-geometry-dependent constant.

Effect on wrong pairs:
  E[c_iou | wrong pair, rho] DECREASES as rho increases (more overlap between
  nearby objects), narrowing the correct-wrong cost gap.
```

(b) **Appearance cost (c_app):** Mild increase in E[c_app | same_id] due to mutual occlusion
degrading extracted features; inter-track variation depends on object homogeneity.

(c) **Decision margin (m(i)):** The margin m(i) = [second-best cost] - [best cost] decreases
with rho because the gap between the correct match and the nearest wrong match shrinks.

[HYPOTHESIS] The margin compresses quadratically with density in the worst case because
both (a) correct-pair cost increases and (b) wrong-pair cost decreases simultaneously.
This is the most dangerous density regime for IoU-only trackers.

**Mechanism type:** DIRECT effect on c_iou (more candidates with similar IoU);
INDIRECT effect on c_app (occlusion degrades features).

#### 1.2.2 Occlusion Group (phi_occl)

[THEOREM-LIKE] As occl_rate increases:

(a) **c_iou during occlusion:** Kalman prediction diverges from true position during occlusion
(no observations to correct the filter). After duration d frames, prediction error grows as
O(d * sigma_process) where sigma_process is the Kalman process noise.

```
After occlusion of duration d:
  E[position_error] ~= v_mean * d + 0.5 * a_var * d^2  (for linear/quadratic motion)

This translates to:
  E[c_iou | post-occlusion, d] increases with d, approximately as:
  E[c_iou | d] ~= 1 - max(0, IoU_at_contact - delta_iou * d)
  where delta_iou is the per-frame IoU decay rate.
```

(b) **c_app after occlusion:** Appearance cost for the re-emerging object may increase due to
viewpoint change or partial occlusion at the moment of re-detection.

(c) **Effect on max_age sensitivity:** Longer occl_dur in a scene implies that the optimal max_age
must be at least occl_dur to prevent fragmentation. This creates a direct link between phi_occl
and the parameter recommendation (see Section 4).

**Mechanism type:** INDIRECT effect on c_iou (works through Kalman filter prediction quality);
DIRECT effect on track lifecycle (occlusion triggers the track-survival countdown).

#### 1.2.3 Illumination Group (phi_illum)

[THEOREM-LIKE] As brightness decreases and blur increases:

(a) **c_app:** Most severely affected. ReID features rely on texture, color, and fine-grained
appearance. Low brightness reduces color information; blur removes texture detail.

```
Discriminability degradation model:
  disc(phi_illum) ~= disc_0 * g(brightness) * h(blur)

where:
  g(brightness) is a decreasing function: g(0.1) ~= 0.3, g(0.5) ~= 0.9, g(1.0) = 1.0
  h(blur) is a decreasing function: h(low_var) ~= 0.4, h(high_var) = 1.0

Combined degradation is approximately multiplicative because texture (blur-dependent)
and color (brightness-dependent) are largely independent ReID cue channels.
```

(b) **c_iou:** Mild effect. Detection bbox quality degrades as illumination worsens (~5-15%
increase in c_iou for correct pairs), but the Kalman prediction is image-independent; the
prediction error contributes to IoU only through detection quality, not filter dynamics.

(c) **Confidence (conf_mean):** Strong negative correlation with brightness degradation.
Confidence is the most direct illumination proxy available in the audit log.

(d) **CMC (camera motion compensation):** Moderate degradation. ECC/optical-flow-based CMC
relies on feature matching between frames; in low-light or blurry conditions, feature detection
quality drops, reducing CMC accuracy. This inflates c_iou for CMC-using trackers (BoT-SORT,
StrongSORT) because the CMC adjustment is less accurate.

**Mechanism type:**
- c_app: DIRECT (illumination directly degrades feature extraction)
- c_iou: INDIRECT (illumination degrades detection quality, which then degrades IoU)
- CMC: DIRECT (illumination degrades frame-to-frame feature matching used by CMC)

#### 1.2.4 Motion/Camera Group (phi_motion)

[THEOREM-LIKE] As v_var increases (more non-linear motion):

(a) **c_iou via Kalman filter:** The standard Kalman filter assumes constant-velocity motion.
Non-linear motion (acceleration, deceleration, turning) causes the Kalman prediction to
diverge from the true position. The divergence grows with motion variance:

```
Prediction error variance for constant-velocity KF on non-linear motion:
  Var[prediction_error] ~= Var[true_velocity_change] * dt^2

This implies:
  E[c_iou | v_var] increases with v_var, approximately linearly for moderate non-linearity.
  Tail behavior: c_iou can approach 1.0 (complete non-overlap) for high v_var.
```

(b) **camera_motion effect on c_iou:** If camera_motion > 0 and no CMC is applied, the
Kalman prediction is offset by the camera displacement, causing systematic c_iou increase.

```
IoU loss from camera motion (no CMC):
  E[c_iou_shift] ~= f(camera_motion, object_size)
  = 1 - max(0, 1 - camera_motion / (object_width * object_height)^0.5)

For objects smaller than the camera displacement, IoU can reach 1.0 (total loss).
```

(c) **CMC component (c_cmc):** camera_motion is the direct input that determines how valuable
CMC is. High camera_motion scenes benefit most from CMC; low camera_motion scenes gain nothing.
This creates the recommendation: apply CMC (BoT-SORT/StrongSORT) when camera_motion is high.

**Mechanism type:**
- v_var effect on c_iou: INDIRECT (non-linear motion causes Kalman prediction error)
- camera_motion effect on c_iou: INDIRECT (camera displacement mimics object motion)
- camera_motion effect on CMC value: DIRECT (CMC is explicitly designed for this)

#### 1.2.5 Detector Quality Group (phi_det)

[THEOREM-LIKE] As conf_mean decreases and conf_var increases:

(a) **Combined cost:** In two-stage trackers (ByteTrack, BoT-SORT), detection confidence
determines which stage a detection enters. Lower conf_mean pushes more detections to Stage 2,
where only IoU-based matching is applied (appearance is disabled).

```
For ByteTrack at high threshold h and low threshold l:
  P(detection -> Stage 2) = P(l < confidence < h)
  As conf_mean decreases: P(detection -> Stage 2) increases
  Stage 2 effective S_T = {iou} with w_iou^T = 1.0  (regardless of tracker capability)
```

(b) **c_iou for detections entering matching:** Low-confidence detections tend to have lower
bbox localization quality (they are at the distribution boundary). This increases c_iou for
correct pairs involving low-confidence detections.

(c) **recall_proxy effect:** When recall_proxy is low (detector misses many GT objects),
fewer correct (track, detection) pairs exist in the cost matrix. The track has no good match
available, so it will be unmatched regardless of thresholds.

**Mechanism type:** DIRECT for stage assignment; DIRECT for cost matrix sparsity when
detections are missing.

#### 1.2.6 Appearance/ReID Group (phi_reid)

[THEOREM-LIKE] As disc decreases (lower discriminability):

(a) **c_app distribution:** The distributions of c_app | same_id and c_app | diff_id overlap
more. As disc -> 1.0, the distributions become identical (no information in appearance).

```
Overlap coefficient (OVL) as function of disc:
  OVL ~= 1 - (disc - 1) / disc  (rough approximation for log-normal distributions)
  disc = 1.0 -> OVL = 1.0 (complete overlap, random choice)
  disc = 2.0 -> OVL ~= 0.5 (half-overlap)
  disc = 5.0 -> OVL ~= 0.2 (well-separated)
```

(b) **Dominant factor shift:** As disc decreases, the dominant factor shifts from appearance
to IoU because the appearance component provides no discriminative signal.

```
Dominant component transitions:
  disc > disc_cross  -> dominant = "appearance" (appearance is more informative than IoU)
  disc < disc_cross  -> dominant = "iou"        (IoU is more informative than appearance)

where disc_cross is the crossover discriminability, approximately:
  disc_cross ~= w_app^T / w_iou^T * (c_iou_gap / c_app_gap)^{-1}
  (depends on scene geometry and tracker weights)
```

(c) **High intra_var** (unstable appearance): even if disc is acceptable, high within-track
appearance variation means the ReID gallery for a track diverges from the current appearance.
This increases c_app for correct pairs at large time-since-update values.

**Mechanism type:** DIRECT (disc directly determines how informative c_app is for association).

### 1.3 Summary Table: Feature Group -> Cost Component Impact

| Feature Group | Primary Affected Component | Direction | Mechanism Type |
|--------------|--------------------------|-----------|----------------|
| Density (rho up) | c_iou (correct pair up; wrong pair down) | Margin compression | Direct |
| Density (rho up) | c_app (mild increase via occlusion) | Up | Indirect |
| Occlusion (rate up) | c_iou (post-occlusion divergence) | Up | Indirect (via KF) |
| Occlusion (duration up) | Track lifecycle (fragmentation risk) | max_age sensitivity | Direct |
| Illumination (brightness down) | c_app (severe) | Up (less discriminative) | Direct |
| Illumination (blur up) | c_app (severe) | Up | Direct |
| Illumination (brightness down) | c_iou (mild) | Up | Indirect (via detection) |
| Motion/v_var (up) | c_iou | Up | Indirect (via KF) |
| Camera motion (up, no CMC) | c_iou | Up | Indirect (via KF) |
| Camera motion (up) | CMC value | High benefit from CMC | Direct |
| Detector conf_mean (down) | Stage assignment in two-stage trackers | More Stage 2 | Direct |
| Detector conf_mean (down) | c_iou (lower-quality bboxes) | Up | Direct |
| Detector recall_proxy (down) | Cost matrix sparsity (missing rows) | N/A (track has no match) | Direct |
| ReID disc (down) | c_app (less discriminative) | Overlap increases | Direct |
| ReID intra_var (up) | c_app (correct pair, old tracks) | Up | Direct |

---

## 2. Contribution 2: Domain-Conditioned Failure Probability

### 2.1 Framework

[DEFINITION] For failure category F_k from the 11-category taxonomy, the domain-conditioned
probability is P(F_k | phi). The baseline probability P(F_k | phi_0) is computed under a
"reference domain" phi_0 (e.g., MOT17 pedestrian sequences). The domain-induced shift is:

```
Delta_k(phi) = P(F_k | phi) - P(F_k | phi_0)
```

A positive Delta_k means the domain increases the prevalence of failure k.

We model P(F_k | phi) as a conditional probability that factors through the cost distribution:

```
P(F_k | phi) = sum_over_cost_outcomes P(F_k | cost_outcome) * P(cost_outcome | phi)
```

This factorization is key: domain features phi affect the cost distribution (Section 1), and
cost outcomes then determine failure probabilities through the taxonomy attribution rules
(FAILURE_TAXONOMY_JUSTIFICATION.md).

### 2.2 Domain-Conditioned Failure Probabilities (5 of 11 Categories)

#### 2.2.1 F1: appearance_ambiguity

[HYPOTHESIS]

```
P(appearance_ambiguity | phi) proportional to OVL(disc(phi_reid), disc(phi_illum))
                              * w_app^T * (1 - rho_size_factor(phi_density))
```

**Direction:** Increases as disc(phi_reid) decreases, illumination degrades, or density increases.

**Strongest predictors:** phi_reid (disc), phi_illum (brightness, blur).

**Condition under which relationship holds:** Tracker has S_T containing {appearance}
(i.e., DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT). For IoU-only trackers (SORT,
ByteTrack, OC-SORT), appearance_ambiguity is structurally impossible regardless of phi.

**Condition under which relationship breaks down:** When density is so high that nearly
ALL failures become occlusion-related; appearance_ambiguity becomes difficult to isolate
because occlusion is the proximal cause (appearance ambiguity is then secondary).

#### 2.2.2 F2: occlusion

[HYPOTHESIS]

```
P(occlusion | phi) ~ f(phi_occl.occl_rate, phi_density.rho)
                  ~= 1 - exp(- lambda * occl_rate * rho)  (rough Poisson-like model)
```

**Direction:** Increases as occl_rate increases and density increases. The interaction is
super-additive: crowded scenes with high occlusion rates are worse than either factor alone.

**Strongest predictors:** phi_occl (occl_rate), phi_density (rho).

**Condition under which relationship holds:** GT annotations distinguish true occlusion
(same-identity bbox missing due to another object in front) from detection miss (detector
fails for other reasons). If GT is not available, occl_rate is unobservable (see Section 3).

**Condition under which relationship breaks down:** Environmental factors (fog, night) can
create apparent occlusion (object invisible) without physical occlusion. The model above
counts physical occlusion only; environmental invisibility is captured by detection_miss.

#### 2.2.3 F3: detection_miss

[HYPOTHESIS]

```
P(detection_miss | phi) ~ P(detector fails to produce bbox | phi)
                        ~ 1 - recall_proxy(phi_det)
                        + P(bbox below tau_conf | phi_illum, phi_det)
```

This has two additive terms:
- Term 1: detector recall failure (object not detected at all)
- Term 2: detection exists but confidence is below threshold (threshold_mismatch subcause)

**Direction:** Increases as recall_proxy decreases, conf_mean decreases, and illumination
degrades.

**Strongest predictors:** phi_det (recall_proxy, conf_mean), phi_illum (brightness).

**Condition under which relationship holds:** Detection recall is an empirical quantity that
requires GT to compute. At deployment time, only conf_mean and conf_var are directly
available; these are proxies for recall, not recall itself.

**Condition under which relationship breaks down:** High-precision but low-recall detectors
(aggressive NMS, high-confidence threshold) produce high conf_mean but low recall. In this
case conf_mean is a misleading proxy: it appears healthy but detection_miss is high.

#### 2.2.4 F4: motion_surprise

[HYPOTHESIS]

```
P(motion_surprise | phi) ~ f(phi_motion.v_var, phi_motion.camera_motion)
                        ~= sigma_velocity * dt / object_size_mean
```

Where:
- sigma_velocity = sqrt(phi_motion.v_var) (velocity standard deviation)
- dt = time between frames (typically 1/FPS)
- object_size_mean = mean bbox side length in pixels

The ratio sigma_velocity * dt / object_size_mean measures how much the object can
move relative to its own size per frame, capturing how likely it is to exit its predicted
IoU region.

**Direction:** Increases with v_var (erratic motion) and camera_motion (if CMC not applied).

**Strongest predictors:** phi_motion (v_var, camera_motion), tracker architecture (CMC vs. no-CMC).

**Condition under which relationship holds:** The tracker uses a constant-velocity Kalman filter.
Trackers with observation-centric momentum (OC-SORT, Deep OC-SORT) are partially immune:
their OCM correction reduces the effective prediction error for non-linear motion.

**Condition under which relationship breaks down:** When non-linear motion is periodic or
predictable (e.g., oscillating camera), a learned or higher-order filter could match the
pattern. The hypothesis assumes the KF cannot anticipate non-constant-velocity patterns.

#### 2.2.5 F5: threshold_mismatch

[HYPOTHESIS]

```
P(threshold_mismatch | phi) ~ P(correct pair has IoU in [0, tau_match) | phi)
                            ~ P(c_iou(correct) > 1 - tau_match | phi)
```

This is the probability that a correct (track, detection) pair is rejected by the IoU gate
because its IoU falls below the threshold tau_match.

```
P(threshold_mismatch | phi) increases when:
  - E[c_iou | correct pair] increases (Section 1: all mechanisms that raise correct-pair IoU)
  - Specifically: high rho, high occl_rate, high v_var, high camera_motion (no CMC)
  - tau_match is set too high relative to the domain's characteristic IoU distribution
```

**Domain-parameter interaction:** This is the one failure category where the domain feature
and a tunable parameter jointly determine the failure probability. The threshold_mismatch
rate is a direct function of the gap between E[c_iou | correct pair, phi] and tau_match.

**Direction:** Increases when domain conditions raise the correct-pair IoU cost AND/OR
when tau_match is too strict for the domain.

**Strongest predictors:** phi_density (rho), phi_motion (v_var), phi_occl (occl_rate),
AND the tracker parameter tau_match.

**Condition under which relationship holds:** The correct (track, detection) pair exists in
the scene (object is detected). If the object is not detected (detection_miss), the failure
is attribution to detection_miss, not threshold_mismatch. The priority ordering in the
taxonomy ensures these are not double-counted.

**Condition under which relationship breaks down:** If the Kalman filter adapts its noise
estimate to the scene (as in NSA-Kalman / StrongSORT), prediction quality is partially
restored, and threshold_mismatch may not increase as steeply with v_var.

### 2.3 Summary: Domain-Failure Probability Direction Table

| Failure Category | rho up | occl_rate up | brightness down | v_var up | disc down | conf_mean down |
|-----------------|--------|--------------|-----------------|----------|-----------|----------------|
| appearance_ambiguity | Up (indirect) | Up (indirect) | **Up (direct)** | -- | **Up (direct)** | -- |
| occlusion | **Up** | **Up** | -- | -- | -- | -- |
| detection_miss | Up | Up | **Up** | -- | -- | **Up** |
| motion_surprise | Up | Up | -- | **Up** | -- | -- |
| threshold_mismatch | **Up** | **Up** | Up | **Up** | -- | -- |
| association_fn | Up | Up | Up | Up | Up | Up |
| confidence_drop (ByteTrack) | -- | -- | Up | -- | -- | **Up** |
| detector_fn | -- | Up | **Up** | -- | -- | **Up** |
| detector_hallucination | Up | -- | Up (false triggers) | -- | -- | -- |
| double_detection | **Up** | -- | -- | -- | -- | -- |
| background_confusion | Up | -- | -- | -- | -- | Up |

**Legend:** **Bold** = primary (strongest) predictor; regular = secondary predictor; -- = weak or no expected effect.

---

## 3. Contribution 3: Measurability and Observability Analysis

[DEFINITION] We classify each domain feature by its observability tier at DEPLOYMENT TIME
(when ground truth is unavailable) vs. EVALUATION TIME (when ground truth exists).

### 3.1 Observability Classification

| Feature | Group | Observability Tier | Available At |
|---------|-------|--------------------|--------------|
| rho (mean object count/frame) | Density | **Audit log (directly)** | Both |
| sigma_rho (count variability) | Density | **Audit log (directly)** | Both |
| rho_max (peak count) | Density | **Audit log (directly)** | Both |
| occl_rate (bbox overlap rate) | Occlusion | **Detections only** | Both |
| occl_dur (mean occlusion length) | Occlusion | **GT only** | Evaluation only |
| brightness | Illumination | **Frames/images required** | Both (if images available) |
| blur (Laplacian variance) | Illumination | **Frames/images required** | Both (if images available) |
| contrast | Illumination | **Frames/images required** | Both (if images available) |
| v_mean (mean object velocity) | Motion | **Audit log (indirectly)** | Both |
| v_var (velocity variance) | Motion | **Audit log (indirectly)** | Both |
| camera_motion | Motion | **Frames/images required** | Both (if images available) |
| conf_mean | Detector | **Detections only** | Both |
| conf_var | Detector | **Detections only** | Both |
| recall_proxy | Detector | **GT only** | Evaluation only |
| disc (app discriminability) | ReID | **Audit log (appearance costs)** | Both (for trackers with S_T containing appearance) |
| intra_var (within-track variation) | ReID | **Audit log (appearance costs)** | Both (same condition) |

### 3.2 Feature Availability at Deployment Time

[DEFINITION] **Deployment-available features** are those computable without GT, using only
the audit log and optionally the raw frames.

**Tier A: Audit-log-only (zero additional data needed)**
- rho, sigma_rho, rho_max (from num_tracks/num_detections per frame)
- v_mean, v_var (from track displacement logs: bbox centroid differences)
- disc, intra_var (from appearance cost distributions in the audit log)
- conf_mean, conf_var (from detection confidence fields)

**Tier B: Requires raw frame/image access (common in most deployments)**
- brightness, blur, contrast (one-pass image statistics)
- camera_motion (optical flow on background regions; lightweight computation)

**Tier C: GT-required (evaluation-time only)**
- occl_dur (requires knowing which frames each GT ID is truly occluded)
- recall_proxy (requires GT bboxes to compute recall)

**Important implication:** The 10 Tier-A and Tier-B features are available at deployment time,
making domain-conditioned explanations actionable in practice without GT. The 2 Tier-C features
(occl_dur, recall_proxy) can be approximated at deployment time using proxy quantities:
- occl_dur proxy: mean unmatched track length (frames without a match) from audit log
- recall_proxy proxy: complement of the mean per-frame unmatched track fraction

### 3.3 Deployment vs. Evaluation Trade-offs

| Analysis Goal | Features Needed | Available Deployment-Time? |
|---------------|----------------|---------------------------|
| Recommend tau_match adjustment | rho, v_var, occl_rate | Yes (Tier A/B) |
| Recommend w_app adjustment | disc, brightness, blur | Yes (Tier A/B) |
| Recommend max_age adjustment | occl_dur (or proxy) | Partially (proxy only) |
| Attribute failures to environmental cause | brightness, blur | Yes (Tier B) |
| Attribute failures to detector cause | recall_proxy | No (Tier C; proxy possible) |
| Full domain-conditioned failure probability | All 16 features | No (2 features GT-only) |

---

## 4. Contribution 4: Parameter Recommendation Theoretical Basis

For each of the six parameter adjustment types, we derive the theoretical condition, expected
trade-off, backfire condition, and epistemic status.

### 4.1 tau_match: Loosen IoU Matching Threshold for High-Motion or High-Density Scenes

**Theoretical condition (valid recommendation):**
```
Condition: E[c_iou | correct pair, phi] > (1 - tau_match_current)
Equivalently: E[IoU | correct pair, phi] < tau_match_current
```
This means: the domain is raising IoU costs for correct pairs above the gating threshold,
causing threshold_mismatch failures.

**Expected trade-off:** Lowering tau_match reduces threshold_mismatch failures (correct pairs
now pass the gate) but increases IDSW because wrong pairs with moderate IoU also pass.

```
Optimal tau_match satisfies:
  tau_match* = arg min_{tau} [lambda_FN * P(FN | tau) + lambda_IDSW * P(IDSW | tau)]
```

The optimal value shifts downward as E[c_iou | correct pair] increases with density and motion.

**Backfire condition:** In high-density scenes (large rho) with many nearby objects, lowering
tau_match dramatically increases wrong-pair admissions. IDSW may increase faster than
threshold_mismatch decreases, resulting in net performance degradation. The cross-over point
depends on the wrong-pair IoU distribution, which is scene-geometry-dependent.

[HEURISTIC] Recommended adjustment: lower tau_match by ~0.05-0.10 per standard deviation
of correct-pair IoU increase above the baseline. Empirical validation is required per dataset.

**Epistemic status:** THEORETICALLY GROUNDED (mechanism is well-understood from
PARAMETER_TO_FAILURE_ANALYSIS.md Section 1) / HEURISTIC (magnitude of adjustment)

### 4.2 tau_conf: Lower Confidence Threshold for Low-Illumination or Weak-Detector Scenes

**Theoretical condition:**
```
Condition: conf_mean < tau_conf_current - margin
Equivalently: P(true_object has confidence < tau_conf_current) is non-negligible
```

**Expected trade-off:** Lowering tau_conf retains more true objects (reduces detection_miss)
but also admits more false detections (increases FP and potentially IDSW).

```
P(FN | tau_conf) = P(confidence < tau_conf | true_object)    [decreases as tau_conf drops]
P(FP | tau_conf) = P(confidence > tau_conf | false_detection) [increases as tau_conf drops]
```

The optimal tau_conf is the detection confidence threshold that minimizes a weighted sum of
FN and FP under the observed confidence distributions. This is exactly the Neyman-Pearson
threshold problem.

**Backfire condition:** In high-motion scenes with background clutter, lowering tau_conf
dramatically increases false positives from background confusion and detector_hallucination.
These false detections can corrupt previously stable tracks by attracting them away from the
true object. This risk is highest for IoU-only trackers (no appearance gate to reject the FP).

**Epistemic status:** THEORETICALLY GROUNDED (standard detection calibration theory) /
EMPIRICALLY SUPPORTED by ByteTrack (Zhang et al., 2022), which demonstrates that a
two-stage threshold strategy improves MOTA by recovering low-confidence true objects.

### 4.3 w_app: Reduce Appearance Weight Under Low-Discriminability Conditions

**Theoretical condition:**
```
Condition: disc(phi_reid, phi_illum) < disc_cross
where disc_cross is the discriminability crossover point defined in Section 1.2.6
```

**Expected trade-off:** Reducing w_app (moving toward IoU-dominant matching) reduces
appearance_ambiguity failures when appearance is unreliable. However, it increases IDSW
from IoU ambiguity in dense scenes, because spatial proximity alone cannot disambiguate
visually similar but spatially close objects.

```
Net effect:
  IDSW_change(w_app_reduction) = IDSW_from_IoU_ambiguity_increase
                                - IDSW_from_appearance_ambiguity_decrease

The recommendation is valid when IDSW_from_appearance_ambiguity_decrease > IDSW_increase.
```

**Backfire condition:** In sparse scenes with low density but poor illumination, reducing
w_app leaves the tracker with only IoU. If objects are moving non-linearly (high v_var),
IoU-only association is also unreliable. The optimal response may be to reduce BOTH w_app
AND tau_match simultaneously, not w_app alone.

Additionally: the recommendation applies differently by tracker. For SORT/ByteTrack/OC-SORT
(which already have w_app = 0), there is no w_app to adjust. The recommendation is
exclusively relevant for appearance-capable trackers: DeepSORT, BoT-SORT, StrongSORT,
Deep OC-SORT.

**Epistemic status:** THEORETICALLY GROUNDED (mechanism established in PARAMETER_TO_FAILURE_ANALYSIS.md
Section 3) / HEURISTIC (the specific disc_cross crossover value requires empirical calibration)

### 4.4 max_age: Increase for Long-Occlusion Scenes; Decrease for Dynamic Entry/Exit Scenes

**Theoretical condition for increasing max_age:**
```
Condition: occl_dur_characteristic > max_age_current
Equivalently: P(occlusion_duration > max_age) > epsilon_fragmentation_tolerance
```

Characteristic occlusion duration can be estimated from the audit log proxy: mean consecutive
unmatched frames per track.

**Expected trade-off:**
```
P(Frag | max_age) ~ P(occl_dur > max_age)    [decreases as max_age increases]
P(ghost_IDSW | max_age) ~ max_age * P(false_match_per_frame)  [increases as max_age increases]
```

The optimal max_age balances fragmentation (too low) against ghost tracks (too high). The
optimal value is approximately: max_age* ~= occl_dur_characteristic + safety_margin.

**Theoretical condition for decreasing max_age:**
```
Condition: P(object_truly_exits | track_is_unmatched_for_k_frames) is high
Equivalently: Objects in this scene enter and exit quickly (sports, public transport)
```

In dynamic scenes with rapid object entry/exit (e.g., pedestrian crossings, conveyor belts),
long max_age causes ghost tracks that accumulate and consume computational resources while
generating false matches for newly entering objects.

**Backfire condition for increasing max_age:** In surveillance scenes where many objects stop
(parked vehicles, seated spectators), ghost tracks from genuinely stationary objects are
indistinguishable from long-occlusion tracks. Increasing max_age lets these ghost tracks
persist indefinitely. The Kalman prediction degrades (growing uncertainty ellipsoid) and
eventually the ghost track matches a new object entering the scene, causing IDSW.

**Epistemic status:** THEORETICALLY GROUNDED (PARAMETER_TO_FAILURE_ANALYSIS.md Section 4)

### 4.5 CMC Activation: Activate Camera Motion Compensation for High-Camera-Motion Scenes

**Theoretical condition:**
```
Condition: camera_motion > epsilon_cmc
where epsilon_cmc is the minimum camera motion for which CMC correction improves IoU
```

If camera_motion is negligible (static camera), CMC adds computational cost with no benefit.
If camera_motion is large (PTZ camera, drone footage), CMC can dramatically reduce c_iou
for correct pairs by aligning track predictions to the camera frame.

**Expected trade-off:** CMC introduces a dependency on the frame-to-frame registration
algorithm (ECC or optical flow). If the registration fails or is inaccurate (due to low
texture, motion blur, or scene change), CMC may make IoU WORSE by introducing a systematic
offset in the wrong direction.

**Backfire condition:** In scenes with large objects in motion that dominate the frame
(e.g., a single large vehicle), the CMC algorithm may incorrectly estimate camera motion
as object motion, inverting the compensation and causing large c_iou for correct pairs.
This is particularly problematic for forward-facing cameras in autonomous driving contexts.

**Epistemic status:** THEORETICALLY GROUNDED (camera motion compensation is established;
e.g., BoT-SORT, StrongSORT papers) / EMPIRICALLY SUPPORTED (both BoT-SORT and StrongSORT
demonstrate CMC benefits on dynamic-camera sequences)

### 4.6 Two-Stage Matching: Activate for Low-Confidence-Detector Scenes (ByteTrack/BoT-SORT)

**Theoretical condition:**
```
Condition: P(true_object has conf in (tau_low, tau_high)) is non-negligible
Equivalently: The confidence distribution of true objects has significant mass
              in the low-confidence range (tau_low, tau_high)
```

Under low illumination or novel categories, true objects frequently land in the
low-confidence range. Two-stage matching (ByteTrack, BoT-SORT) recovers these objects
in Stage 2 using IoU-only matching with already-unmatched tracks from Stage 1.

**Expected trade-off:** Stage 2 uses only IoU (appearance disabled), which is a weaker
association signal. This increases Stage 2 IDSW relative to Stage 1, but the total
fragmentation decrease (from recovering the true object) may outweigh the IDSW cost.

**Backfire condition:** In high-density scenes with many low-confidence detections (crowded,
partially occluded), Stage 2 produces a large cost matrix with many low-IoU candidates.
Wrong matches in Stage 2 corrupt tracks that had survived Stage 1 cleanly. The net effect
can be negative MOTA if the Stage 2 IDSW exceeds the fragmentation reduction.

**Epistemic status:** EMPIRICALLY SUPPORTED (ByteTrack paper; Zhang et al., 2022)

---

## 5. Contribution 5: Faithfulness of Domain Explanations

### 5.1 Structural vs. Correlation-Based Faithfulness

[DEFINITION] AuditTrack's cost decomposition explanations are **structurally faithful**:
they read the actual cost matrix values computed by the tracker. The explanation is
correct by construction — it cannot diverge from the actual decision because it reads
the actual inputs to that decision.

[DEFINITION] Domain-conditioned explanations of the form
"this failure occurred because the scene has low discriminability (disc = 1.3)"
are **correlation-based**: they assert a statistical association between an observed
domain feature and an observed failure pattern. They are NOT structurally faithful
because:

1. The domain feature (e.g., disc) is computed post-hoc from cost statistics, not
   read from the tracker's internal decision pathway.
2. The link from domain feature to failure is empirical (observed co-occurrence) rather
   than mechanistic (the feature directly caused the failure in the code path).
3. Confounders exist: low disc may co-occur with high density, and it may be density
   rather than appearance quality that drives the failure.

**This distinction is explicit and must not be elided in paper writing.**

### 5.2 Formal Faithfulness Criterion for Domain Explanations

[DEFINITION] A domain explanation E(phi, F_k) — "failure category F_k is elevated because
domain feature phi_j is at value v_j" — is **phi-faithful** if and only if:

```
|P(F_k | phi) - P(F_k | phi \ {phi_j})| > epsilon_faithful
```

where phi \ {phi_j} denotes the domain feature vector with phi_j set to its baseline
value phi_0_j (marginalizing out the feature's contribution). The threshold epsilon_faithful
is a minimum effect size (e.g., 0.05 in absolute probability terms).

In words: the explanation is faithful if removing the claimed feature from the domain
description causes a meaningful drop in the explained failure probability.

### 5.3 Testable Criterion: Feature Ablation Test

[HYPOTHESIS] For a domain explanation E(phi, F_k) that attributes failure F_k to feature
phi_j, the following ablation test provides empirical evidence of faithfulness:

```
Step 1: Compute P(F_k | phi) from the audit log across N sequences.
Step 2: Compute P(F_k | phi \ {phi_j}) by:
        (a) Identifying sequences where phi_j differs but other features are similar
            (matched-subgroup analysis), OR
        (b) Synthetically varying phi_j while holding others constant
            (e.g., applying synthetic fog augmentation to matched sequences).
Step 3: Compute Delta_j = P(F_k | phi) - P(F_k | phi \ {phi_j}).
Step 4: The explanation is empirically phi-faithful if |Delta_j| > epsilon_faithful
        and the sign of Delta_j is consistent with the direction predicted in Section 2.
```

**Note:** This is not a proof of causation. It is a falsifiability criterion: if Delta_j
is near zero, the explanation is NOT faithful (the feature doesn't actually matter once
others are controlled). If Delta_j is large and in the predicted direction, the explanation
is correlation-faithful.

### 5.4 Distinguishing Structural and Correlation Faithfulness in AuditTrack Outputs

[DEFINITION] AuditTrack outputs must tag each explanation with its faithfulness tier:

| Faithfulness Tier | Definition | Example |
|------------------|-----------|---------|
| Structural | Explanation reads the actual tracker decision pathway | "This pair was matched because c_iou = 0.22 (lowest cost in row)" |
| Structural-domain | Explanation reads the cost; domain feature is a direct input to the cost | "CMC correction reduced c_iou from 0.65 to 0.22 (camera_motion = 8.3 px/frame)" |
| Correlation | Domain feature correlates with the failure pattern; causal path is indirect | "appearance_ambiguity failure rate elevated; scene has disc = 1.2 (low discriminability)" |
| Proxy | Domain feature is a proxy for an unobservable cause | "detector_fn elevated; conf_mean = 0.38 suggests illumination degradation" |

Only Structural and Structural-domain explanations satisfy the strong faithfulness criterion.
Correlation and Proxy explanations satisfy the weaker phi-faithfulness criterion defined above.

### 5.5 Why Correlation-Based Faithfulness Is Acceptable (Scoped Claim)

Correlation-based domain explanations are acceptable for AuditTrack's purpose because:

1. **Actionability:** Even correlation-based explanations identify which system component
   (detector, ReID, motion model, CMC) to investigate, which is the practitioner's primary need.

2. **Consistency with existing literature:** Scene context analysis in prior MOT works
   (e.g., DanceTrack's analysis of why appearance-based trackers fail) is uniformly
   correlation-based. AuditTrack formalizes and makes explicit what prior works treat implicitly.

3. **The alternative is infeasible:** Structural faithfulness for domain explanations would
   require instrumenting the physical image formation process (illumination, occlusion geometry),
   which is outside the scope of a post-hoc audit tool.

**Required paper statement:** "Domain-conditioned explanations are correlation-based; they
identify statistically significant associations between domain features and failure patterns,
subject to the ablation-based faithfulness criterion defined in Section X. They do not imply
causal attribution."

---

## 6. Limitations

### 6.1 Limitation: Feature Independence Assumption

The domain feature vector phi is treated as if its components are independent in most of the
analysis above. In practice, features co-occur: low illumination (low brightness) co-occurs with
low recall_proxy (detector struggles), and high density co-occurs with high occlusion rate.

**Impact:** Domain-conditioned failure probabilities that combine features (e.g., P(F_k | rho,
disc)) may overcount the effect if the features are correlated. The per-feature analysis in
Section 2.2 partially mitigates this by noting the primary vs. secondary predictors.

**Mitigation:** Multi-feature regression or partial correlation analysis (controlling for
confounders) is required for rigorous validation.

### 6.2 Limitation: Scene Stationarity Assumption

The analysis assumes that domain features are approximately stationary within a sequence
(the sequence has a characteristic density, illumination, etc.). In practice, sequences
may have dynamic scene changes (day-to-night transition, camera zoom, crowd forming).

**Impact:** A single phi computed per-sequence may not capture the within-sequence variation.
Failure patterns may cluster in specific sub-segments of the sequence where phi is different
from the sequence mean.

**Mitigation:** Compute phi per temporal window (e.g., per 100-frame segment) and track
the evolution of phi and failure distributions over time.

### 6.3 Limitation: Tracker Adapter Quality

The domain-conditioned analysis depends on the audit log produced by tracker adapters. If an
adapter does not expose per-component costs faithfully (e.g., only reports the combined cost
without decomposition), the disc and intra_var features (Tier A) are unavailable, and the
feature vector collapses to a subset that may not contain the most informative predictors.

**Impact:** For IoU-only trackers (SORT, ByteTrack, OC-SORT), phi_reid features are
entirely unavailable from the audit log. Domain explanations for these trackers can only
use phi_density, phi_occl, phi_illum, phi_motion, and phi_det.

### 6.4 Limitation: GT-Dependency for Ground-Truth Failure Rates

The domain-conditioned failure probabilities P(F_k | phi) are computed from attributed
failures, which require GT to determine whether a match was correct. At deployment time
without GT, the failure probabilities cannot be computed; only the domain features and cost
statistics are observable.

**Mitigation:** Develop a proxy failure estimator that maps audit-log cost statistics
(margin distribution, dominant component distribution, unmatched rate) to predicted failure
rates without GT. This is a future work direction.

### 6.5 Limitation: Generalization Across Detector Architectures

The analysis assumes a fixed detector producing the detection stream. Different detector
architectures (YOLO variants, DINO, etc.) have different conf_mean distributions, different
localization quality profiles, and different response to illumination degradation. The
phi_det features are detector-specific, and conclusions drawn from one detector may not
transfer to another even on the same sequence.

---

## 7. Theory-Feature-Experiment Mapping

For each theoretical claim in this document, we specify the experiment needed to validate or falsify it.

| Claim | Section | Type | Validation Experiment |
|-------|---------|------|-----------------------|
| E[c_iou | correct pair] increases linearly with rho | 1.2.1 | Sweep sequences by density quartile; plot mean correct-pair IoU vs. rho |
| Decision margin compresses with rho | 1.2.1 | THEOREM-LIKE | Compute mean margin per frame on DanceTrack (variable density); correlate with per-frame object count |
| Discriminability disc(phi_illum) decreases multiplicatively with brightness and blur | 1.2.3 | THEOREM-LIKE | Apply synthetic fog/night augmentation to MOT17; compute disc from AuditTrack appearance cost log vs. augmentation level |
| camera_motion causes IoU loss proportional to object size | 1.2.4 | THEOREM-LIKE | Apply synthetic camera jitter to static sequences; compare pre/post IoU costs from audit log |
| P(appearance_ambiguity | phi) increases when disc < disc_cross | 2.2.1 | Plot appearance_ambiguity failure rate vs. disc across BDD100K/DanceTrack sequences; find empirical disc_cross |
| P(threshold_mismatch | phi) is a joint function of domain features and tau_match | 2.2.5 | Parameter sweep of tau_match across datasets with varying rho and v_var; measure threshold_mismatch failure counts |
| Tier-A features (audit-log-only) are sufficient for w_app and tau_match recommendations | 3.2 | HYPOTHESIS | Implement recommendation engine using only Tier-A features; compare recommendation quality vs. engine using all tiers |
| Lowering tau_match backfires at high density | 4.1 | HEURISTIC | tau_match sweep on DanceTrack sequences stratified by rho; show IDSW increase rate is steeper at high rho |
| Reducing w_app improves performance when disc < disc_cross | 4.3 | HEURISTIC | Sweep w_app for appearance-capable trackers across sequences; verify that disc correlates with optimal w_app |
| max_age backfire occurs in scene with stationary objects | 4.4 | HEURISTIC | Run high-max_age tracker on sequences with stationary objects; count ghost tracks that match new entrants |
| CMC backfire on object-dominant frames | 4.5 | HEURISTIC | Apply CMC to sequences with large moving foreground objects; compare c_iou pre/post CMC for correct pairs |
| Domain explanations pass the phi-faithfulness ablation test | 5.3 | HYPOTHESIS | Synthetic augmentation study: vary one domain feature at a time; verify Delta_j > epsilon_faithful for primary predictors |
| Structural and correlation-based explanations diverge under domain shift | 5.4 | DEFINITION | Compare structural (cost-based) vs. correlation (domain-feature-based) explanations for same failures; identify divergence patterns |

---

## 8. Connection to Existing Theory Documents

This document extends the three existing theory analyses as follows:

**Extension of DOMAIN_SHIFT_COST_ANALYSIS.md:**
- That document characterizes three shift types (environmental, category, density).
- This document formalizes the individual domain features (phi) that drive those shifts,
  enabling quantitative prediction rather than qualitative direction-only statements.
- The feature groups in phi_illum, phi_density, phi_reid correspond to the three shift types.

**Extension of PARAMETER_TO_FAILURE_ANALYSIS.md:**
- That document establishes parameter-failure relationships (tau_match, tau_conf, w_app, max_age).
- This document adds the domain condition under which each parameter recommendation is valid,
  the backfire conditions, and the epistemic status of each recommendation.
- Section 4 is the direct extension; it should be read alongside that document.

**Extension of TRACKER_CAPABILITY_ANALYSIS.md:**
- That document predicts failure fingerprints per tracker design.
- This document shows how those fingerprints shift under phi: different trackers are
  differentially sensitive to different features in phi.
- The key cross-reference: motion-only trackers (S_T = {iou}) are immune to phi_reid features;
  appearance trackers are sensitive to phi_reid but gain more from low phi_illum.

**Extension of THEORY_EXPLANATION_SYNTHESIS.md:**
- That document establishes the three-level explanation hierarchy (parameter, domain, capability).
- This document formalizes Level 2 (domain) with explicit feature vectors, observability tiers,
  and faithfulness criteria. The phi formalism fills the gap left by the qualitative synthesis.

---

*End of DOMAIN_AWARE_THEORY.md — Domain-Aware AuditTrack Sprint, Theory Agent deliverable.*
*This document provides the formal theoretical basis for domain-conditioned AuditTrack explanations.*
