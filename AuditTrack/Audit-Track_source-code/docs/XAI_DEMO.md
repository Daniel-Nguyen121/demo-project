# AuditTrack XAI Demo Guide

This guide demonstrates how to interpret AuditTrack's explainable outputs: cost decompositions, failure attributions, and human-readable explanations.

---

## Table of Contents

1. [Example Audit Log Entries](#1-example-audit-log-entries)
2. [How to Interpret Cost Decomposition](#2-how-to-interpret-cost-decomposition)
3. [How to Read Failure Attribution Reports](#3-how-to-read-failure-attribution-reports)
4. [Example Explanations for Common Scenarios](#4-example-explanations-for-common-scenarios)

---

## 1. Example Audit Log Entries

### Header Record

```json
{
  "type": "header",
  "tracker_name": "DeepSORT",
  "dataset": "MOT17",
  "sequence": "MOT17-02",
  "log_level": "full",
  "framework_version": "1.0.0",
  "timestamp": "2026-04-23T10:00:00+00:00",
  "config": {
    "max_age": 30,
    "min_hits": 3,
    "iou_threshold": 0.3,
    "max_cosine_distance": 0.2
  }
}
```

### Decision Trace Record (Full Level)

```json
{
  "type": "decision_trace",
  "frame_id": 42,
  "timestamp": 1713866400.123,
  "tracker_name": "DeepSORTAdapter",
  "scene": {
    "num_detections": 15,
    "num_tracks": 12,
    "num_confirmed_tracks": 10,
    "num_tentative_tracks": 1,
    "num_lost_tracks": 1
  },
  "stages": [
    {
      "stage": 1,
      "num_tracks": 12,
      "num_detections": 15,
      "num_matches": 10,
      "num_unmatched_tracks": 2,
      "num_unmatched_detections": 5,
      "matches": [
        {
          "track_id": 7,
          "detection_idx": 3,
          "cost": 0.152,
          "dominant_component": "appearance",
          "dominant_fraction": 0.507,
          "margin": 0.124,
          "weighted_costs": {"appearance": 0.077, "iou": 0.075},
          "component_costs": {"appearance": 0.187, "iou": 0.128}
        },
        {
          "track_id": 2,
          "detection_idx": 1,
          "cost": 0.089,
          "dominant_component": "iou",
          "dominant_fraction": 0.821,
          "margin": 0.341,
          "weighted_costs": {"iou": 0.073, "appearance": 0.016},
          "component_costs": {"iou": 0.124, "appearance": 0.039}
        },
        {
          "track_id": 14,
          "detection_idx": 8,
          "cost": 0.298,
          "dominant_component": "iou",
          "dominant_fraction": 0.612,
          "margin": 0.031,
          "weighted_costs": {"iou": 0.182, "appearance": 0.116},
          "component_costs": {"iou": 0.310, "appearance": 0.282}
        }
      ],
      "unmatched_tracks": [
        {
          "track_id": 5,
          "reason": "cost_above_threshold",
          "best_cost": 0.890,
          "threshold": 0.700
        },
        {
          "track_id": 11,
          "reason": "no_candidate_in_gate",
          "best_cost": null,
          "threshold": 0.700
        }
      ],
      "unmatched_detections": [
        {
          "detection_idx": 12,
          "confidence": 0.92,
          "reason": "no_track_in_gate",
          "action": "new_track"
        },
        {
          "detection_idx": 14,
          "confidence": 0.15,
          "reason": "below_conf_threshold",
          "action": "discarded"
        }
      ],
      "cost_matrix_snapshot": [
        [0.152, 0.891, 0.432, ...],
        [0.775, 0.089, 0.668, ...],
        ...
      ]
    }
  ],
  "lifecycle_events": [
    {"event": "birth", "track_id": 15, "reason": "new detection", "metadata": {"confidence": 0.92}},
    {"event": "death", "track_id": 5, "reason": "max_age exceeded", "metadata": {"age": 31}}
  ],
  "timing": {
    "audit_overhead_ms": 0.35,
    "total_tracker_ms": 12.5
  }
}
```

### Footer Record

```json
{
  "type": "footer",
  "total_frames": 600,
  "total_matches": 8420,
  "processing_time_s": 42.3
}
```

---

## 2. How to Interpret Cost Decomposition

### What Each Field Means

Given a match record:

```json
{
  "track_id": 7,
  "detection_idx": 3,
  "cost": 0.152,
  "dominant_component": "appearance",
  "dominant_fraction": 0.507,
  "margin": 0.124,
  "weighted_costs": {"appearance": 0.077, "iou": 0.075},
  "component_costs": {"appearance": 0.187, "iou": 0.128}
}
```

**Reading this record:**

- Track 7 was matched to detection 3 with a combined cost of 0.152.
- The **component_costs** show the raw cost from each component: the IoU distance was 0.128 and the appearance (cosine) distance was 0.187.
- The **weighted_costs** apply the effective weights (for DeepSORT: w_iou=0.588, w_app=0.412): `0.588 * 0.128 = 0.075` for IoU and `0.412 * 0.187 = 0.077` for appearance.
- The **dominant_component** is "appearance" because its weighted cost (0.077) is the largest.
- The **dominant_fraction** is 0.507, meaning appearance accounts for 50.7% of the total cost. This is a close split, indicating both components contributed nearly equally.
- The **margin** is 0.124, meaning the second-best alternative for this track had a cost 0.124 higher. This is a reasonably confident decision.

### Decision Confidence Indicators

| Margin | Dominant Fraction | Interpretation |
|--------|------------------|----------------|
| > 0.2 | > 0.7 | High confidence, clear dominant factor |
| > 0.1 | > 0.5 | Moderate confidence |
| 0.05 - 0.1 | Any | Ambiguous decision; small perturbation could flip it |
| < 0.05 | < 0.5 | Very ambiguous; multiple components and alternatives are close |

### How Weights Are Computed

The effective weights depend on which components the tracker supports:

| Tracker | Components | w_iou | w_appearance |
|---------|-----------|-------|-------------|
| SORT | IoU only | 1.000 | -- |
| DeepSORT | IoU + Appearance | 0.588 | 0.412 |
| ByteTrack | IoU only | 1.000 | -- |
| OC-SORT | IoU only | 1.000 | -- |
| BoT-SORT | IoU + Appearance | 0.588 | 0.412 |
| StrongSORT | IoU + Appearance | 0.588 | 0.412 |
| Deep OC-SORT | IoU + Appearance | 0.588 | 0.412 |

For IoU-only trackers, the decomposition is trivial (IoU is always dominant at 100%). The decomposition becomes informative for trackers with multiple cost components.

---

## 3. How to Read Failure Attribution Reports

### Classified Error Record

```
Frame 142: IDSW on track 7 (GT 12).
  Cause: occlusion (confidence: 0.90).
  Evidence: visibility=0.25 < 0.3
```

This tells us:
- At frame 142, an identity switch occurred on track 7 (which should have been tracking ground-truth object 12).
- The root cause was classified as **occlusion** with 90% confidence.
- The evidence: the ground-truth object's visibility dropped to 0.25, below the 0.3 threshold.

### Aggregate Failure Report

A typical aggregate report looks like:

```
Tracker: DeepSORT | Dataset: MOT17-train
  Total errors: 847
  Failure distribution:
    detection_miss:         312 (36.8%)
    occlusion:              198 (23.4%)
    appearance_ambiguity:    89 (10.5%)
    motion_surprise:         73 (8.6%)
    threshold_mismatch:      52 (6.1%)
    confidence_drop:         31 (3.7%)
    detector_hallucination:  42 (5.0%)
    double_detection:        18 (2.1%)
    background_confusion:    12 (1.4%)
    detector_fn:             15 (1.8%)
    association_fn:           5 (0.6%)
  Cause-prediction AUROC: 0.72
```

### Interpreting the Distribution

- **detection_miss** is dominant (36.8%): the detector fails to produce a detection for the GT object. This is a detector problem, not a tracker problem.
- **occlusion** is second (23.4%): objects are mutually occluding each other. The tracker's motion model cannot compensate.
- **appearance_ambiguity** (10.5%): DeepSORT's appearance features are not discriminative enough between nearby targets.
- **AUROC of 0.72**: The taxonomy has predictive value above the 0.65 threshold, confirming that the cause labels are meaningful.

### Cross-Tracker Failure Comparison

When comparing trackers, look for:

1. **Invariant failures** (shared across all trackers): These point to upstream problems (detector quality, dataset difficulty).
2. **Tracker-specific failures**: These reveal design trade-offs.

Example insight:
```
Observation: SORT has 15% more motion_surprise errors than OC-SORT.
Attribution: OC-SORT uses observation-centric momentum, which handles
             non-linear motion better than SORT's standard Kalman filter.
Recommendation: Consider OC-SORT for scenarios with erratic motion.
```

---

## 4. Example Explanations for Common Scenarios

### Scenario 1: Clean Match with High Confidence

```
Track 2 matched detection 1 (cost=0.089). Dominant: iou (82.1%). Margin: 0.341.
Breakdown: iou=0.073 (82%), appearance=0.016 (18%).
```

**Interpretation:** Track 2 and detection 1 are close in position (low IoU cost) and appearance (very low appearance cost). The high margin (0.341) means no other detection was a viable alternative. This is a confident, reliable match.

### Scenario 2: Ambiguous Match (Low Margin)

```
Track 14 matched detection 8 (cost=0.298). Dominant: iou (61.2%). Margin: 0.031.
Breakdown: iou=0.182 (61%), appearance=0.116 (39%).
```

**Interpretation:** The match cost is relatively high (0.298), and the margin is only 0.031. This means another detection had a cost of 0.329, very close to this match. Both IoU and appearance contribute significantly. This is an ambiguous decision that could easily flip with small perturbations, making it a potential ID switch risk.

### Scenario 3: Track Lost Due to Threshold

```
Track 5 unmatched (reason: cost_above_threshold). Best candidate cost: 0.890 (threshold: 0.700)
```

**Interpretation:** Track 5's best matching detection had a cost of 0.890, exceeding the 0.700 threshold. The tracker correctly refused the match, but this track is now unmatched and may be deleted if it remains unmatched for too long.

### Scenario 4: New Object Entering the Scene

```
Detection 12 unmatched (reason: no_track_in_gate, confidence: 0.92). Action: new_track
Track 15: birth -- new detection [confidence=0.92]
```

**Interpretation:** Detection 12 has high confidence (0.92) but no existing track is close enough (no track in gate). A new track (ID 15) is born to track this detection.

### Scenario 5: ID Switch Due to Occlusion

```
Frame 142: IDSW on track 7 (GT 12). Cause: occlusion (confidence: 0.90).
Evidence: visibility=0.25 < 0.3
```

**Interpretation:** Ground-truth object 12 was heavily occluded (visibility 25%). The tracker lost the correct association, and track 7 switched to a different identity. The occlusion is the root cause -- neither the detector nor the tracker's association logic is at fault; the object was simply not visible enough.

### Scenario 6: False Positive from Hallucinated Detection

```
Frame 215: FP on track 22 (GT -1). Cause: detector_hallucination (confidence: 0.90).
Evidence: no_gt_iou>0.3; max_iou=0.082
```

**Interpretation:** Track 22 was created from a detection that does not correspond to any real object. The maximum IoU with any ground-truth box is only 0.082. This is a detector error (hallucinated detection), not a tracker error.

### Scenario 7: False Negative from Association Failure

```
Frame 310: FN on track -1 (GT 8). Cause: association_fn (confidence: 0.80).
Evidence: detection exists (iou=0.72) but not matched to correct track
```

**Interpretation:** The detector did produce a detection overlapping GT object 8 (IoU 0.72), but the tracker's association logic matched it to the wrong track or left it unmatched. This is a tracker-level failure, potentially caused by a poor cost threshold or a conflicting match.

### Scenario 8: Comparing SORT vs. DeepSORT on the Same Frame

**SORT (IoU only):**
```
Track 7 matched detection 3 (cost=0.128). Dominant: iou (100.0%). Margin: 0.031.
Breakdown: iou=0.128 (100%).
```

**DeepSORT (IoU + Appearance):**
```
Track 7 matched detection 3 (cost=0.152). Dominant: appearance (50.7%). Margin: 0.124.
Breakdown: appearance=0.077 (51%), iou=0.075 (49%).
```

**Interpretation:** SORT's decision is based purely on spatial proximity (IoU cost 0.128) with a low margin of 0.031 -- an ambiguous decision. DeepSORT uses both components, and while its total cost is slightly higher (0.152), the margin is much larger (0.124). The appearance feature provides additional discriminative power, making DeepSORT's decision more confident despite the higher absolute cost. This is exactly the kind of insight AuditTrack is designed to surface.

---

## Programmatic Usage

### Generating Explanations in Code

```python
from audittrack import ExplanationGenerator, CostDecomposition, FailureRecord

explainer = ExplanationGenerator()

# Explain a match
decomp = CostDecomposition(
    track_id=7, detection_idx=3, frame_id=42, stage=1,
    component_costs={"iou": 0.128, "appearance": 0.187},
    component_weights={"iou": 0.588, "appearance": 0.412},
    weighted_costs={"iou": 0.075, "appearance": 0.077},
    final_cost=0.152,
    dominant_component="appearance",
    dominant_fraction=0.507,
    margin=0.124,
)
print(explainer.explain_match(decomp))

# Explain a failure
record = FailureRecord(
    frame_id=142, error_type="IDSW", track_id=7, gt_id=12,
    cause="occlusion", confidence=0.90,
    evidence="visibility=0.25 < 0.3",
)
print(explainer.explain_failure(record))

# Explain an entire frame
from audittrack import AuditEngine
trace = engine.audit_frame(frame_id)
print(explainer.explain_frame(trace))
```
