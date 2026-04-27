# PARAMETER_TO_FAILURE_ANALYSIS: How Parameter Changes Alter Tracking Failures

**Document type:** Semi-formal analysis (Part III, File 1)
**Date:** 2026-04-23
**Parent:** AUDITTRACK_FRAMEWORK_DESIGN.md

---

## 0. Notation

- tau_match: IoU matching threshold
- tau_conf: detection confidence threshold
- w_app: appearance weight in combined cost
- max_age: maximum frames a track survives without a match
- IDSW: identity switch count
- FN: false negative count
- FP: false positive count
- Frag: fragmentation count
- rho: scene density (objects per unit area)

---

## 1. IoU Threshold (tau_match)

### 1.1 Mechanism

The IoU threshold gates which (track, detection) pairs are admissible for assignment. A pair (t_i, d_j) is admitted only if IoU(t_i, d_j) > tau_match (equivalently, cost = 1 - IoU < 1 - tau_match).

### 1.2 Failure Relationship

**Decreasing tau_match (more permissive):**
- More (track, detection) pairs pass the gate
- Correct pairs that were previously rejected are now admitted (reduces FN)
- Incorrect pairs that were previously rejected are now admitted (increases IDSW)

**Approximation:**

```
P(IDSW | tau_match) ~ rho * P(IoU(wrong_pair) > tau_match)
```

Where `wrong_pair` is a pair where the track's true identity differs from the detection's true identity. At high density rho, nearby objects produce higher wrong-pair IoU values, so:

```
dP(IDSW) / d(tau_match) < 0   (decreasing tau_match increases IDSW)
dP(FN)   / d(tau_match) > 0   (increasing tau_match increases FN)
```

**At high density:** Lowering tau_match dramatically increases IDSW because: (1) more wrong pairs exist, and (2) wrong-pair IoU values are higher (nearby objects overlap more). The effect is super-linear in density.

### 1.3 Assumptions

- Detections are independent (no correlated false positives).
- IoU between wrong pairs follows a distribution that depends on scene density and object size distribution.
- The Hungarian solver selects the lowest-cost assignment globally, so a single wrong-pair admission can cascade.

### 1.4 What AuditTrack Reveals

- **Decision margin** decreases as tau_match decreases: more pairs are close to the threshold, so the gap between best and second-best assignment shrinks.
- **Cost decomposition** shows the IoU component values for matched pairs cluster closer to the threshold boundary.
- **Failure attribution** shifts: at low tau_match, category `threshold_mismatch` decreases but `appearance_ambiguity` (for trackers with appearance) or raw IDSW increases.

### 1.5 Empirically Testable Predictions

| Prediction | Test Method |
|------------|-------------|
| IDSW increases monotonically as tau_match decreases | Sweep tau_match in [0.1, 0.3, 0.5, 0.7, 0.9]; measure IDSW on MOT17 |
| The IDSW increase is steeper on DanceTrack (high density) than MOT17 (moderate density) | Same sweep on both datasets; compare slopes |
| Mean decision margin correlates negatively with tau_match | Compute mean margin from AuditTrack logs across the sweep |
| FN decreases as tau_match decreases, but saturates once most correct pairs are already admitted | Plot FN vs tau_match; expect diminishing returns below ~0.3 |

---

## 2. Confidence Threshold (tau_conf)

### 2.1 Mechanism

The confidence threshold determines which detections enter the association stage. Only detections with confidence > tau_conf are considered (in single-stage trackers). ByteTrack introduces a two-stage variant with a high threshold for Stage 1 and a low threshold for Stage 2.

### 2.2 Failure Relationship

**Increasing tau_conf (stricter):**
- Fewer detections enter association
- True objects with low confidence are missed entirely (increases FN)
- False detections with low confidence are filtered out (decreases FP)

**Decreasing tau_conf (more permissive):**
- More detections enter association, including false detections
- False detections create phantom matches (increases IDSW and FP)
- True objects with low confidence are retained (decreases FN)

**Approximation:**

```
P(FN | tau_conf) = P(confidence < tau_conf | true_object)
P(FP | tau_conf) = P(confidence > tau_conf | false_detection) * N_false_detections
```

### 2.3 Assumptions

- Detection confidence is a calibrated measure of detection quality (higher confidence = more likely to be a true positive).
- The confidence distribution for true objects and false detections are separable but overlapping.
- In ByteTrack-style two-stage matching, Stage 2 uses IoU-only matching, which is weaker than Stage 1.

### 2.4 What AuditTrack Reveals

- **Unmatched tracks increase** when tau_conf is too high: AuditTrack logs show tracks that have no candidate detection in consecutive frames. The `detector_fn` failure category count rises.
- **Stage assignment audit** (ByteTrack/BoT-SORT): AuditTrack reveals which detections were pushed to Stage 2 due to low confidence. The `confidence_drop` failure category captures cases where a correct match existed in Stage 1 but the detection was relegated to the weaker Stage 2 matching.
- **Cost distribution shift**: When tau_conf is low, the cost matrix contains more rows (more detections), and the average IoU for matched pairs decreases because low-confidence detections tend to have poorer localization.

### 2.5 Empirically Testable Predictions

| Prediction | Test Method |
|------------|-------------|
| FN increases monotonically with tau_conf | Sweep tau_conf in [0.1, 0.3, 0.5, 0.7]; measure FN |
| For ByteTrack, `confidence_drop` category count peaks at intermediate tau_conf | Sweep high threshold; count `confidence_drop` attributions |
| Mean detection confidence of matched pairs increases with tau_conf | Read from AuditTrack cost decomposition logs |
| IDSW has a non-monotonic relationship with tau_conf (minimum at an intermediate value) | Plot IDSW vs tau_conf; expect U-shape |

---

## 3. Appearance Weight (w_app)

### 3.1 Mechanism

For trackers with appearance features (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), the combined cost is:

```
C_combined(t_i, d_j) = w_app * C_app(t_i, d_j) + (1 - w_app) * C_iou(t_i, d_j)
```

where C_app is the appearance (ReID) distance and C_iou is the IoU-based distance.

### 3.2 Failure Relationship

**Increasing w_app (more appearance-driven):**
- Association relies more on ReID features
- When appearance is reliable (distinct objects, good lighting): better disambiguation, fewer IDSW
- When appearance is unreliable (identical uniforms, occlusion, domain shift): wrong ReID matches, MORE IDSW

**Key insight:** Appearance can HURT under conditions that degrade ReID quality.

**Approximation:**

```
P(IDSW | w_app, q_app) ~ w_app * P(ReID_mismatch | q_app) + (1 - w_app) * P(IoU_mismatch | rho)
```

Where q_app is appearance quality (discriminability of ReID features). When q_app is low:

```
P(ReID_mismatch | q_app_low) >> P(IoU_mismatch | rho_moderate)
```

so increasing w_app increases IDSW.

### 3.3 Assumptions

- Appearance and IoU costs are complementary (errors are not perfectly correlated).
- Appearance quality depends on: object distinctiveness, lighting, occlusion, camera viewpoint, domain match between ReID training and test data.
- IoU quality depends on: Kalman filter accuracy, motion predictability, scene density.

### 3.4 What AuditTrack Reveals

- **Dominant factor analysis** shifts from "appearance" to "motion" as scenes degrade: AuditTrack's `dominant_component` field in CostDecomposition shows which cost component drove the assignment decision. In clean scenes, appearance dominates for trackers with ReID. In degraded scenes, IoU dominates because appearance becomes noisy.
- **Appearance ambiguity increases**: The `appearance_ambiguity` failure category count increases when w_app is high and appearance quality is low.
- **Cross-tracker comparison**: Trackers with w_app = 0 (SORT, ByteTrack, OC-SORT) are unaffected by appearance degradation. Their IDSW may be higher baseline but does not increase under appearance shift. This is a testable comparative prediction.

### 3.5 Empirically Testable Predictions

| Prediction | Test Method |
|------------|-------------|
| IDSW for DeepSORT/BoT-SORT increases on DanceTrack (identical appearances) relative to MOT17 | Compare IDSW across datasets; compute relative increase |
| Dominant component shifts from appearance to IoU under domain shift | Run AuditTrack on MOT17 (clean) vs BDD100K-night; compare dominant_component distributions |
| SORT/ByteTrack IDSW is more stable across domains than DeepSORT/BoT-SORT | Compare cross-domain IDSW variance |
| Optimal w_app varies by dataset (no single best weight) | Sweep w_app; plot IDSW vs w_app per dataset |

---

## 4. Max Age (max_age)

### 4.1 Mechanism

Max age determines how many frames a track can survive without a successful match before being deleted. A track with `time_since_update > max_age` is removed.

### 4.2 Failure Relationship

**Increasing max_age (more patient):**
- Tracks survive longer through occlusions and temporary detection failures
- Reduces fragmentation (same identity re-acquires its track instead of starting a new one)
- BUT: "ghost tracks" accumulate — tracks that correspond to objects that have truly left the scene linger and may match false detections or re-entering objects, causing IDSW and FP

**Decreasing max_age (less patient):**
- Tracks die quickly when not matched
- Increases fragmentation (short occlusions cause track breaks)
- Reduces ghost track problems

**Approximation:**

```
P(Frag | max_age) ~ P(occlusion_duration > max_age)
P(ghost_IDSW | max_age) ~ max_age * P(false_match_per_frame | ghost_track)
```

The optimal max_age depends on the typical occlusion duration in the scene.

### 4.3 Assumptions

- Occlusion durations follow a scene-dependent distribution.
- Ghost tracks produce false matches at a roughly constant rate per frame of existence.
- The Kalman filter prediction degrades over time, so ghost track predictions become increasingly inaccurate (reducing IoU match likelihood but also increasing randomness).

### 4.4 What AuditTrack Reveals

- **Track lifecycle events** show when ghost tracks cause false re-identifications: a "death" event followed by a "re-identify" event for a different identity is captured in the lifecycle log.
- **Time-since-update distributions**: AuditTrack logs `time_since_update` for every track at every frame. The distribution of this value at the moment of re-matching reveals whether matches after long gaps are correct or incorrect.
- **Failure attribution**: `occlusion` and `detection_miss` categories capture the fragmentation cause. At low max_age, these categories dominate. At high max_age, `appearance_ambiguity` and IDSW from ghost tracks emerge.

### 4.5 Empirically Testable Predictions

| Prediction | Test Method |
|------------|-------------|
| Fragmentation decreases monotonically with max_age | Sweep max_age in [1, 5, 10, 30, 60]; measure Frag |
| IDSW has a non-monotonic relationship with max_age (minimum at intermediate value) | Same sweep; plot IDSW vs max_age |
| Mean time-since-update at re-match increases with max_age | Read from AuditTrack lifecycle logs |
| Ghost track rate (tracks matched after >10 frames gap to wrong identity) increases with max_age | Count incorrect re-matches with long gaps |

---

## 5. Summary: Parameter-Failure Interaction Matrix

| Parameter | Direction | FN | IDSW | Frag | FP | Primary AuditTrack Signal |
|-----------|-----------|-----|------|------|----|--------------------------|
| tau_match decrease | More permissive | Decrease | **Increase** | - | - | Decision margin decrease |
| tau_match increase | More strict | **Increase** | Decrease | Increase | - | Threshold_mismatch count |
| tau_conf decrease | More permissive | Decrease | **Increase** | - | **Increase** | Phantom match rate |
| tau_conf increase | More strict | **Increase** | Decrease | Increase | Decrease | Unmatched track count |
| w_app increase (good ReID) | More appearance | - | **Decrease** | - | - | Dominant component = appearance |
| w_app increase (bad ReID) | More appearance | - | **Increase** | - | - | Appearance ambiguity count |
| max_age increase | More patient | - | Non-monotonic | **Decrease** | Increase | Ghost track lifecycle events |
| max_age decrease | Less patient | - | Non-monotonic | **Increase** | - | Occlusion/detection_miss count |

---

## 6. Paper Framing

This analysis should appear in the paper as **design motivation** (Section 3 or supplementary), not as formal theorems. The framing:

1. Present the parameter-failure relationships as **hypotheses derived from the tracker architecture**.
2. Show that AuditTrack's audit signals (cost decomposition, decision margin, failure attribution) are designed to capture exactly these relationships.
3. Validate selected predictions empirically (the sweep experiments in the "Empirically Testable" rows).
4. State clearly: "These are semi-formal analyses, not formal guarantees. The relationships hold under the stated assumptions and are validated empirically in Section 4."

---

*End of parameter-to-failure analysis. This document provides the theoretical grounding for why AuditTrack's audit signals are informative about tracker behavior.*
