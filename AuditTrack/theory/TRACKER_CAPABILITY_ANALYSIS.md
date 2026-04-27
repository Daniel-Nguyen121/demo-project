# TRACKER_CAPABILITY_ANALYSIS: How Tracker Design Differences Affect Failure Profiles

**Document type:** Semi-formal analysis (Part III, File 3)
**Date:** 2026-04-23
**Parent:** AUDITTRACK_FRAMEWORK_DESIGN.md, TRACKER_ADAPTER_INTERFACE.md

---

## 0. Core Thesis

Each SORT-family tracker makes specific architectural choices (which cost components to use, how many assignment stages, what motion model). These choices create a characteristic failure profile -- a distribution over the 11 failure categories that serves as a **fingerprint** of the tracker's design. AuditTrack makes this fingerprint measurable and comparable.

---

## 1. Motion-Only Trackers

### 1.1 SORT

**Architecture:** Kalman filter prediction + IoU-only cost matrix + Hungarian assignment. Single assignment stage. Default max_age=1.

**Expected Failure Profile:**

| Failure Category | Expected Level | Reasoning |
|-----------------|:-------------:|-----------|
| detection_miss | Moderate | Same detector dependency as all trackers |
| appearance_ambiguity | **N/A** | No appearance component; SORT cannot distinguish visually similar nearby objects |
| occlusion | **High** | max_age=1 means any single missed detection kills the track |
| threshold_mismatch | Moderate | IoU-only threshold is a blunt gate |
| motion_surprise | Moderate | Linear Kalman filter assumes constant velocity |
| confidence_drop | **N/A** | No two-stage matching |
| detector_hallucination | Low | Standard |
| double_detection | Low | Standard |
| background_confusion | Low | Standard |
| detector_fn | Moderate | Same detector dependency |
| association_fn | **High** | IoU-only association has no disambiguation beyond spatial overlap |

**Key weakness:** Without appearance features, SORT relies entirely on spatial proximity. In dense scenes where multiple objects have similar IoU to a prediction, SORT has no tiebreaker. IDSW is expected to be high.

**Key strength:** SORT is immune to appearance degradation. Under fog/rain/night, its failure profile does not worsen in the appearance dimension because it never used appearance in the first place. This creates a paradox: the simplest tracker can be the most robust under certain domain shifts.

### 1.2 ByteTrack

**Architecture:** IoU-only cost matrix + two-stage Hungarian assignment (high-confidence Stage 1 + low-confidence Stage 2). No appearance features.

**Expected Failure Profile:**

| Failure Category | Expected Level | Reasoning |
|-----------------|:-------------:|-----------|
| detection_miss | **Lower than SORT** | Stage 2 recovers low-confidence detections |
| appearance_ambiguity | **N/A** | No appearance component |
| occlusion | Moderate | Better than SORT due to Stage 2 recovery |
| threshold_mismatch | Lower | Two stages provide flexibility |
| motion_surprise | Moderate | Same KF as SORT |
| confidence_drop | **Present** (unique) | Detections at the Stage 1/2 boundary are vulnerable |
| detector_hallucination | Low-Moderate | Stage 2 admits more detections, including some false ones |
| detector_fn | **Lower than SORT** | Explicitly recovers low-confidence true objects |
| association_fn | Moderate-High | Still IoU-only disambiguation |

**Key insight:** ByteTrack's two-stage design introduces a new failure mode (`confidence_drop`) while mitigating another (`detector_fn`). AuditTrack's per-stage audit reveals exactly which detections benefit from Stage 2 and which are incorrectly matched there.

### 1.3 OC-SORT

**Architecture:** IoU cost with observation-centric momentum (OCM) + observation-centric recovery (OCR). Single assignment stage.

**Expected Failure Profile:**

| Failure Category | Expected Level | Reasoning |
|-----------------|:-------------:|-----------|
| detection_miss | Moderate | Standard detector dependency |
| appearance_ambiguity | **N/A** | No appearance component |
| occlusion | **Lower than SORT** | OCR uses last observation for re-matching after occlusion |
| threshold_mismatch | Moderate | Still IoU-based thresholding |
| motion_surprise | **Lower than SORT** | OCM corrects for KF prediction drift during lost periods |
| confidence_drop | N/A | Single-stage |
| detector_fn | Moderate | Standard |
| association_fn | Moderate | Better than SORT in non-linear motion, still no appearance |

**Key insight:** OC-SORT's observation momentum reduces the `motion_surprise` failure category by using actual observation history instead of pure KF prediction. This is particularly effective during temporary occlusion (object reappears near its last observed position, not where the KF drifted to). AuditTrack can expose this by logging both raw KF IoU and OCM-adjusted IoU.

---

## 2. Appearance-Assisted Trackers

### 2.1 DeepSORT

**Architecture:** IoU + cosine appearance distance + Mahalanobis gating + cascade matching (by track age). Feature gallery per track.

**Expected Failure Profile:**

| Failure Category | Expected Level | Reasoning |
|-----------------|:-------------:|-----------|
| detection_miss | Moderate | Standard |
| appearance_ambiguity | **Present and variable** | Depends on scene: low in diverse scenes, high when objects look similar |
| occlusion | Moderate | Longer max_age than SORT, cascade matching favors recently seen tracks |
| threshold_mismatch | Moderate | Both IoU and appearance thresholds can reject correct matches |
| motion_surprise | Moderate | Same linear KF |
| confidence_drop | N/A | Single-stage (with cascade, but not confidence-based) |
| detector_fn | Moderate | Standard |
| association_fn | **Lower than SORT** | Appearance provides disambiguation; IDSW drops when ReID is reliable |

**Critical observation: Appearance can HURT.**

When appearance quality is poor (identical uniforms in DanceTrack, nighttime in BDD100K):
- ReID features for different objects become similar
- Cosine distance between wrong-identity pairs drops
- The appearance component actively pushes the tracker toward wrong matches
- Result: DeepSORT's IDSW can be HIGHER than SORT's under these conditions

This is the key theoretical insight: **the failure profile is not just "more components = better."** Each component introduces a new vulnerability surface.

### 2.2 BoT-SORT

**Architecture:** IoU + ReID appearance + camera motion compensation (CMC) + two-stage matching (ByteTrack-style). Multiple cost components with configurable weights.

**Expected Failure Profile:**

| Failure Category | Expected Level | Reasoning |
|-----------------|:-------------:|-----------|
| detection_miss | Low | Two-stage recovery + better overall pipeline |
| appearance_ambiguity | Present (similar to DeepSORT) | Same vulnerability to similar-looking objects |
| occlusion | Lower | CMC + two-stage + longer tracks |
| threshold_mismatch | Lower | Multi-component cost provides more flexibility |
| motion_surprise | **Lower** | CMC handles camera motion, reducing KF prediction error |
| confidence_drop | Present | Two-stage design (like ByteTrack) |
| detector_fn | Lower | Two-stage recovery |
| association_fn | Low | Multiple cost components provide strong disambiguation |

**Unique feature for AuditTrack:** BoT-SORT's CMC is an input transformation (adjusting bboxes before IoU computation), not a cost component. AuditTrack logs both pre-CMC and post-CMC bboxes, revealing how much the camera motion correction changes the IoU. This is uniquely diagnostic: if pre-CMC and post-CMC IoU values diverge significantly, camera motion is a major factor in the scene.

### 2.3 StrongSORT

**Architecture:** IoU + strong ReID (BoT features with BNNeck) + ECC alignment + NSA Kalman filter + cascade matching. Optional AFLink post-processing.

**Expected Failure Profile:**

| Failure Category | Expected Level | Reasoning |
|-----------------|:-------------:|-----------|
| detection_miss | Low-Moderate | Standard detector dependency |
| appearance_ambiguity | **Lower than DeepSORT** | Stronger ReID features are more discriminative |
| occlusion | Lower | NSA Kalman adapts noise based on detection confidence |
| threshold_mismatch | Low | Strong features and adaptive KF reduce marginal cases |
| motion_surprise | **Lower** | NSA Kalman handles variable motion better |
| confidence_drop | N/A | Single-stage with cascade |
| detector_fn | Moderate | Standard |
| association_fn | **Low** | Best ReID in the SORT family |

**Key insight:** StrongSORT pushes the appearance-based failure categories to their minimum. When `appearance_ambiguity` is already low, remaining errors are **structural** -- caused by fundamental limitations (detector misses, extreme occlusion) that no association improvement can fix. AuditTrack's failure profile for StrongSORT reveals the "ceiling" of what association-level improvements can achieve.

### 2.4 Deep OC-SORT

**Architecture:** IoU with observation momentum + learned appearance model + single-stage matching. Combines OC-SORT's motion robustness with learned appearance.

**Expected Failure Profile:**

| Failure Category | Expected Level | Reasoning |
|-----------------|:-------------:|-----------|
| detection_miss | Moderate | Standard |
| appearance_ambiguity | Present but lower | Learned appearance is trained with tracking objective, more task-aligned |
| occlusion | **Low** | OCM + OCR handle occlusion well |
| threshold_mismatch | Low | Multi-component matching |
| motion_surprise | **Low** | OCM corrects KF drift |
| confidence_drop | N/A | Single-stage |
| detector_fn | Moderate | Standard |
| association_fn | Low | Both motion robustness and appearance disambiguation |

**Unique property:** Deep OC-SORT's appearance model is trained end-to-end with the tracking objective, unlike DeepSORT/BoT-SORT which use separately trained ReID. AuditTrack can reveal whether this learned appearance is more or less discriminative by comparing appearance cost distributions.

---

## 3. Failure Profile as Design Fingerprint

### 3.1 The Fingerprint Hypothesis

**Hypothesis:** The 11-category failure distribution is a fingerprint of the tracker's design. Different trackers produce statistically distinguishable failure profiles on the same dataset.

**Testable prediction:** Given a failure profile (11-dimensional vector), a classifier can identify which tracker produced it with accuracy significantly above chance (baseline = 1/7 = 14.3%).

**AuditTrack's role:** AuditTrack is the only tool that produces these failure profiles. Without it, practitioners can only compare aggregate metrics (HOTA, MOTA, IDSW) which do not decompose WHY the tracker failed.

### 3.2 Expected Profile Clusters

Based on the analysis above, trackers should cluster into groups with similar failure profiles:

| Cluster | Trackers | Dominant Failure Modes |
|---------|----------|----------------------|
| Motion-only | SORT, ByteTrack, OC-SORT | High association_fn, high IDSW from spatial ambiguity |
| Appearance-assisted (standard ReID) | DeepSORT, BoT-SORT | Lower association_fn, but appearance_ambiguity present |
| Appearance-assisted (strong/learned ReID) | StrongSORT, Deep OC-SORT | Low association errors; dominated by detection failures |

### 3.3 Cross-Tracker Diagnostic Value

The failure profile comparison enables actionable guidance:

| Observation | Implication | Action |
|-------------|-------------|--------|
| Tracker A and B differ only in appearance_ambiguity | Appearance component is the differentiator | If scene has similar objects, choose the tracker with better ReID |
| All trackers share high detection_miss | Detector is the bottleneck | Improve detector, not tracker |
| Adding appearance increases IDSW on this dataset | Appearance features hurt on this domain | Use motion-only tracker or reduce w_app |
| ByteTrack has unique confidence_drop errors | Stage boundary is causing failures | Tune confidence threshold |
| StrongSORT has minimal association errors | Association is saturated; remaining errors are structural | Invest in detection or scene understanding, not association |

---

## 4. Interaction with Domain Shift

The failure fingerprint is not static -- it changes under domain shift. This creates a 2D analysis:

```
                     Clean Domain    Degraded Domain
Motion-only (SORT):  [profile_A]  -> [profile_A']    (stable, only IoU degrades mildly)
Appearance (DeepSORT): [profile_B]  -> [profile_B']  (appearance category spikes)
Strong ReID (StrongSORT): [profile_C] -> [profile_C'] (appearance category increases from low baseline)
```

**Key prediction:** The CHANGE in failure profile under domain shift is also tracker-design-dependent:
- Motion-only trackers: profile changes minimally under environmental shift
- Appearance-assisted trackers: profile changes significantly (appearance_ambiguity spikes)
- The magnitude of profile change is a measure of the tracker's domain sensitivity

AuditTrack enables measuring this directly by computing failure profiles on both the source and target domains.

---

## 5. Limitations of This Analysis

1. **Assumes independent failure causes.** In practice, failure categories interact (occlusion causes detection miss, which causes association failure). The priority ordering in failure attribution mitigates but does not eliminate this.

2. **Assumes representative datasets.** The failure profile is dataset-dependent. MOT17, DanceTrack, and BDD100K capture different but not all real-world conditions.

3. **Does not account for implementation quality.** Two implementations of the same tracker architecture may produce different failure profiles due to engineering differences (hyperparameter defaults, numerical precision, etc.).

4. **Semi-formal, not formal.** The expected levels (Low/Moderate/High) are qualitative predictions, not quantitative bounds. Empirical validation is required.

---

## 6. Paper Framing

This analysis should be presented as:

1. **A hypothesis-driven framework** for understanding why different trackers fail differently.
2. **AuditTrack as the measurement tool** that makes these hypotheses testable.
3. **The failure fingerprint** as the paper's key novel analysis -- something no existing tool provides.
4. **Empirical validation:** Run all 7 trackers on the same sequences, compute failure profiles, and show that they are (a) distinguishable and (b) consistent with the theoretical predictions in this document.

The strongest paper claim: "AuditTrack reveals that tracker design choices create characteristic failure signatures that are invisible to aggregate metrics but directly actionable for practitioners."

---

*End of tracker capability analysis. This document provides the theoretical basis for AuditTrack's cross-tracker failure profile comparison.*
