# AUDIT_OUTPUT_SPEC: Audit Engine Output Specification

**Document type:** Complete specification of all AuditTrack output formats
**Date:** 2026-04-22
**Parent document:** AUDITTRACK_FRAMEWORK_DESIGN.md (Layer 3)

---

## 1. Output Overview

The AuditTrack framework produces 6 types of output:

| Output | Granularity | When Produced | Requires GT | Format |
|--------|-------------|---------------|:-----------:|--------|
| CostDecomposition | Per (track, detection) pair per frame | Runtime (online) | No | JSONL record |
| DecisionTrace | Per frame | Runtime (online) | No | JSONL record |
| FailureAttribution | Per error per sequence | Offline (post-hoc) | Yes | CSV record |
| AuditLog | Per frame (aggregated) | Runtime (online) | No | JSONL file |
| SummaryStatistics | Per sequence | Offline (post-hoc) | Optional | JSON file |
| CrossTrackerComparison | Per (tracker, sequence) pair | Offline (post-hoc) | Yes | JSON file |

---

## 2. CostDecomposition Record

One record per (track, detection) pair that was considered during assignment.

### 2.1 Schema

```json
{
    "type": "cost_decomposition",
    "frame_id": 42,
    "track_id": 7,
    "detection_idx": 3,
    "stage": 1,

    "component_costs": {
        "iou": 0.15,
        "appearance": 0.22
    },
    "component_weights": {
        "iou": 0.5,
        "appearance": 0.35
    },
    "weighted_costs": {
        "iou": 0.075,
        "appearance": 0.077
    },

    "final_cost": 0.152,
    "gated": false,

    "dominant_component": "appearance",
    "dominant_fraction": 0.507,

    "decision": "matched",
    "margin": 0.12,
    "second_best_id": 11,
    "second_best_type": "detection"
}
```

### 2.2 Field Definitions

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | Always `"cost_decomposition"` |
| `frame_id` | int | Frame number (0-based) |
| `track_id` | int | Track identity |
| `detection_idx` | int | Detection index within the frame |
| `stage` | int | Assignment stage (1 = primary, 2 = secondary for ByteTrack-style) |
| `component_costs` | dict(str -> float) | Raw cost per component. Keys vary by tracker. |
| `component_weights` | dict(str -> float) | Weight per component. Same keys as `component_costs`. |
| `weighted_costs` | dict(str -> float) | `component_costs[k] * component_weights[k]` |
| `final_cost` | float | Sum of all `weighted_costs` values |
| `gated` | bool | True if this pair was gated out (cost set to infinity) |
| `dominant_component` | string | Component with highest `weighted_costs` value |
| `dominant_fraction` | float | `max(weighted_costs.values()) / final_cost` |
| `decision` | string | `"matched"` or `"unmatched_track"` or `"unmatched_detection"` |
| `margin` | float | `cost(second_best) - cost(this)` for matched; `null` for unmatched |
| `second_best_id` | int or null | ID of the second-best candidate |
| `second_best_type` | string or null | `"track"` or `"detection"` |

### 2.3 Variable Component Width

The `component_costs`, `component_weights`, and `weighted_costs` dictionaries have **variable keys** depending on the tracker:

| Tracker | Keys |
|---------|------|
| SORT | `{"iou"}` |
| DeepSORT | `{"iou", "appearance"}` |
| OC-SORT | `{"iou"}` (with OCM metadata in separate field) |
| ByteTrack | `{"iou"}` (per stage) |
| BoT-SORT | `{"iou", "appearance"}` (with CMC metadata in separate field) |
| StrongSORT | `{"iou", "appearance"}` (with ECC metadata) |
| Deep OC-SORT | `{"iou", "appearance"}` |

Parsers must handle variable key sets. The guaranteed minimum key set is `{"iou"}`.

---

## 3. DecisionTrace Record

One record per frame, containing the complete decision context.

### 3.1 Schema

```json
{
    "type": "decision_trace",
    "frame_id": 42,
    "timestamp": 1.4,
    "tracker_name": "ByteTrack",

    "scene": {
        "num_detections": 23,
        "num_tracks": 18,
        "num_confirmed_tracks": 15,
        "num_tentative_tracks": 2,
        "num_lost_tracks": 1
    },

    "stages": [
        {
            "stage": 1,
            "num_tracks": 18,
            "num_detections": 19,
            "num_matches": 15,
            "num_unmatched_tracks": 3,
            "num_unmatched_detections": 4,
            "matches": [
                {
                    "track_id": 7,
                    "detection_idx": 3,
                    "cost": 0.152,
                    "dominant_component": "appearance",
                    "margin": 0.12
                }
            ],
            "unmatched_tracks": [
                {
                    "track_id": 12,
                    "reason": "cost_above_threshold",
                    "best_cost": 0.87,
                    "threshold": 0.80
                }
            ],
            "unmatched_detections": [
                {
                    "detection_idx": 19,
                    "confidence": 0.72,
                    "reason": "no_track_in_gate",
                    "action": "new_track"
                }
            ]
        },
        {
            "stage": 2,
            "num_tracks": 3,
            "num_detections": 4,
            "num_matches": 2,
            "num_unmatched_tracks": 1,
            "num_unmatched_detections": 2,
            "matches": [],
            "unmatched_tracks": [],
            "unmatched_detections": []
        }
    ],

    "lifecycle_events": [
        {"event": "birth", "track_id": 25, "source_det": 19, "confidence": 0.72},
        {"event": "death", "track_id": 3, "reason": "max_age_exceeded", "age": 45}
    ],

    "timing": {
        "audit_overhead_ms": 1.2,
        "total_tracker_ms": 14.4
    },

    "cost_matrix_snapshot": null
}
```

### 3.2 Logging Level Variants

| Field | Full | Compact | Summary | Off |
|-------|:----:|:-------:|:-------:|:---:|
| `scene` | Yes | Yes | Yes | - |
| `stages[].matches` (all) | Yes | Top-3 per track | Count only | - |
| `stages[].unmatched_tracks` | Yes | Yes | Count only | - |
| `stages[].unmatched_detections` | Yes | Yes | Count only | - |
| `lifecycle_events` | Yes | Yes | Count only | - |
| `timing` | Yes | Yes | Yes | - |
| `cost_matrix_snapshot` | Yes (full matrix) | No | No | - |

---

## 4. FailureAttribution Record

One record per tracking error, produced offline with ground-truth annotations.

### 4.1 Schema (CSV)

```csv
frame_id,error_type,track_id,gt_id,cause,confidence,evidence,tracker_name,dataset,sequence
42,IDSW,5,17,appearance_ambiguity,0.82,"app_cost_gap=0.02; top2_tracks=[5,8]; margin=0.03",ByteTrack,MOT17,MOT17-02
108,FRAG,12,23,detection_miss,0.95,"no_det_iou>0.5_with_gt23; gt_bbox=[120,340,180,520]",ByteTrack,MOT17,MOT17-02
215,FP,31,-1,detector_hallucination,0.88,"no_gt_iou>0.3; det_conf=0.67; det_bbox=[400,200,450,350]",ByteTrack,MOT17,MOT17-02
```

### 4.2 Field Definitions

| Field | Type | Description |
|-------|------|-------------|
| `frame_id` | int | Frame where the error occurred |
| `error_type` | string | `"IDSW"`, `"FRAG"`, `"FP"`, or `"FN"` |
| `track_id` | int | Track ID involved (-1 for FN) |
| `gt_id` | int | Ground-truth ID involved (-1 for FP) |
| `cause` | string | One of 11 root cause categories |
| `confidence` | float | Classification confidence (based on rule match strength) |
| `evidence` | string | Human-readable evidence supporting the cause |
| `tracker_name` | string | Which tracker was wrapped |
| `dataset` | string | Dataset name |
| `sequence` | string | Sequence name |

### 4.3 Root Cause Categories (Enumeration)

```python
FAILURE_CAUSES = [
    # ID Switch / Fragmentation causes
    "detection_miss",
    "appearance_ambiguity",
    "occlusion",
    "threshold_mismatch",
    "motion_surprise",
    "confidence_drop",

    # False Positive causes
    "detector_hallucination",
    "double_detection",
    "background_confusion",

    # False Negative causes
    "detector_fn",
    "association_fn",
]
```

---

## 5. AuditLog Format (JSONL)

The primary runtime output file. One JSON object per line, one line per frame.

### 5.1 File Naming Convention

```
audit_logs/{tracker_name}/{dataset}/{sequence}/audit_{log_level}_{timestamp}.jsonl
```

Example:
```
audit_logs/ByteTrack/MOT17/MOT17-02/audit_full_20260422_143022.jsonl
```

### 5.2 File Structure

```jsonl
{"type": "header", "tracker_name": "ByteTrack", "dataset": "MOT17", "sequence": "MOT17-02", "log_level": "full", "framework_version": "1.0.0", "timestamp": "2026-04-22T14:30:22Z", "config": {"match_thresh": 0.8, "track_thresh": 0.6, "...": "..."}}
{"type": "decision_trace", "frame_id": 0, "...": "..."}
{"type": "decision_trace", "frame_id": 1, "...": "..."}
...
{"type": "decision_trace", "frame_id": 599, "...": "..."}
{"type": "footer", "total_frames": 600, "total_matches": 8420, "total_idsw": 0, "processing_time_s": 42.3}
```

### 5.3 Storage Estimates

| Log Level | Per Frame (sparse) | Per Frame (medium) | Per Frame (dense) | MOT17-02 (600 frames, medium) |
|-----------|-------------------:|-------------------:|------------------:|------------------------------:|
| Full | ~5 KB | ~15 KB | ~50 KB | ~9 MB |
| Compact | ~1.5 KB | ~3.5 KB | ~7 KB | ~2 MB |
| Summary | ~0.2 KB | ~0.3 KB | ~0.5 KB | ~0.2 MB |

---

## 6. SummaryStatistics (Per-Sequence Aggregate)

Produced after processing a complete sequence. Aggregates per-frame data into sequence-level statistics.

### 6.1 Schema

```json
{
    "type": "summary_statistics",
    "tracker_name": "ByteTrack",
    "dataset": "MOT17",
    "sequence": "MOT17-02",
    "total_frames": 600,

    "tracking_metrics": {
        "hota": 63.1,
        "mota": 74.2,
        "idf1": 68.5,
        "idsw": 12,
        "frag": 8,
        "fp": 234,
        "fn": 1892
    },

    "association_statistics": {
        "total_matches": 8420,
        "total_unmatched_tracks": 1204,
        "total_unmatched_detections": 893,
        "mean_cost": 0.18,
        "std_cost": 0.12,
        "mean_margin": 0.24,
        "std_margin": 0.18,
        "low_margin_fraction": 0.13,
        "low_margin_threshold": 0.1
    },

    "dominant_component_distribution": {
        "iou": 0.62,
        "appearance": 0.31,
        "confidence": 0.07
    },

    "failure_attribution": {
        "total_errors": 47,
        "distribution": {
            "detection_miss": {"count": 19, "fraction": 0.404},
            "appearance_ambiguity": {"count": 9, "fraction": 0.191},
            "occlusion": {"count": 5, "fraction": 0.106},
            "threshold_mismatch": {"count": 3, "fraction": 0.064},
            "motion_surprise": {"count": 7, "fraction": 0.149},
            "confidence_drop": {"count": 1, "fraction": 0.021},
            "detector_hallucination": {"count": 2, "fraction": 0.043},
            "background_confusion": {"count": 1, "fraction": 0.021}
        },
        "prediction_auroc": 0.72
    },

    "audit_overhead": {
        "mean_overhead_ms": 1.8,
        "std_overhead_ms": 0.4,
        "fps_without_audit": 67.2,
        "fps_with_audit": 64.1,
        "fps_reduction_percent": 4.6
    },

    "lifecycle_statistics": {
        "total_births": 45,
        "total_deaths": 38,
        "mean_track_age": 112.3,
        "mean_track_hits": 98.7,
        "fragmentation_rate": 0.021
    }
}
```

---

## 7. CrossTrackerComparison Format

Produced when multiple trackers are evaluated on the same sequences. This is the key novel output of the framework.

### 7.1 Schema

```json
{
    "type": "cross_tracker_comparison",
    "dataset": "MOT17",
    "sequence": "MOT17-02",
    "comparison_date": "2026-04-22",

    "trackers": [
        {
            "name": "SORT",
            "cost_components": ["iou"],
            "tracking_metrics": {
                "hota": 55.2,
                "mota": 65.1,
                "idf1": 58.3,
                "idsw": 42
            },
            "failure_profile": {
                "detection_miss": 0.38,
                "occlusion": 0.24,
                "motion_surprise": 0.19,
                "threshold_mismatch": 0.12,
                "appearance_ambiguity": null,
                "confidence_drop": null
            },
            "association_quality": {
                "mean_margin": 0.15,
                "low_margin_fraction": 0.28
            }
        },
        {
            "name": "DeepSORT",
            "cost_components": ["iou", "appearance"],
            "tracking_metrics": {
                "hota": 61.8,
                "mota": 72.5,
                "idf1": 66.1,
                "idsw": 18
            },
            "failure_profile": {
                "detection_miss": 0.44,
                "occlusion": 0.17,
                "motion_surprise": 0.22,
                "threshold_mismatch": 0.06,
                "appearance_ambiguity": 0.11,
                "confidence_drop": null
            },
            "association_quality": {
                "mean_margin": 0.22,
                "low_margin_fraction": 0.15
            }
        },
        {
            "name": "ByteTrack",
            "cost_components": ["iou"],
            "tracking_metrics": {
                "hota": 63.1,
                "mota": 74.2,
                "idf1": 68.5,
                "idsw": 12
            },
            "failure_profile": {
                "detection_miss": 0.40,
                "occlusion": 0.11,
                "motion_surprise": 0.15,
                "threshold_mismatch": 0.06,
                "appearance_ambiguity": null,
                "confidence_drop": 0.21
            },
            "association_quality": {
                "mean_margin": 0.24,
                "low_margin_fraction": 0.13
            }
        }
    ],

    "cross_tracker_insights": [
        {
            "observation": "SORT has 2.3x more IDSW than ByteTrack on MOT17-02",
            "attribution": "SORT lacks two-stage matching; low-confidence detections cause mismatches",
            "recommendation": "Use ByteTrack or add two-stage matching to SORT for scenes with low-confidence detections"
        },
        {
            "observation": "DeepSORT reduces appearance_ambiguity to 11% vs. N/A for SORT and ByteTrack",
            "attribution": "ReID features resolve visually ambiguous cases",
            "recommendation": "Add appearance features when tracking similar-looking objects"
        },
        {
            "observation": "detection_miss is the dominant failure cause across ALL trackers (38-44%)",
            "attribution": "Detector limitations, not association logic, are the primary bottleneck",
            "recommendation": "Improving the detector will benefit all trackers more than improving association"
        }
    ],

    "invariant_failures": {
        "description": "Failure causes that are consistent across all trackers (tracker-invariant = detector-caused)",
        "causes": ["detection_miss"],
        "fraction_range": [0.38, 0.44]
    },

    "tracker_specific_failures": {
        "description": "Failure causes that vary significantly across trackers (tracker-specific = association-caused)",
        "causes": ["appearance_ambiguity", "confidence_drop", "motion_surprise"],
        "notes": "appearance_ambiguity only affects trackers with ReID; confidence_drop only affects two-stage trackers"
    }
}
```

### 7.2 Key Analytical Questions Answered

| Question | How the Comparison Answers It |
|----------|-------------------------------|
| "Which tracker is best for my scenario?" | Compare failure profiles against expected scene characteristics |
| "Is the detector or association the bottleneck?" | If `detection_miss` dominates across all trackers: detector is the bottleneck |
| "Does adding appearance features help?" | Compare trackers with/without appearance on the same sequence |
| "Does two-stage matching help?" | Compare ByteTrack (two-stage) vs. SORT (one-stage) failure profiles |
| "Where should I invest engineering effort?" | The failure cause with highest fraction that is NOT `detection_miss` |
| "Are any failures universal?" | Invariant failures (consistent across trackers) = fundamental limits |

---

## 8. Output Parsing Tools

### 8.1 Python API (Recommended)

```python
from audittrack.io import load_audit_log, load_failure_attribution, load_cross_tracker

# Load audit log
log = load_audit_log("audit_logs/ByteTrack/MOT17/MOT17-02/audit_full.jsonl")
for frame in log.frames():
    for match in frame.matches:
        print(f"Frame {frame.frame_id}: Track {match.track_id} matched det {match.detection_idx}")
        print(f"  Dominant: {match.dominant_component} ({match.dominant_fraction:.1%})")
        print(f"  Margin: {match.margin:.3f}")

# Load failure attribution
failures = load_failure_attribution("results/failure_attribution.csv")
print(failures.distribution())
# → {'detection_miss': 0.404, 'appearance_ambiguity': 0.191, ...}

# Load cross-tracker comparison
comparison = load_cross_tracker("results/cross_tracker_MOT17-02.json")
comparison.plot_failure_profiles()  # matplotlib bar chart
comparison.plot_margin_distributions()  # violin plot
```

### 8.2 Command-Line Tools

```bash
# Query specific frame
audittrack query --log audit.jsonl --frame 42 --format table

# Summarize sequence
audittrack summarize --log audit.jsonl --output summary.json

# Compare trackers
audittrack compare --logs sort.jsonl deepsort.jsonl bytetrack.jsonl --output comparison.json

# Failure attribution
audittrack attribute --log audit.jsonl --gt gt.txt --output failures.csv
```

### 8.3 Pandas Integration

```python
import pandas as pd

# Failure attribution as DataFrame
df = pd.read_csv("results/failure_attribution.csv")
cause_dist = df.groupby(["tracker_name", "cause"]).size().unstack(fill_value=0)
cause_dist.plot(kind="bar", stacked=True)

# Audit log as DataFrame (one row per match)
from audittrack.io import audit_log_to_dataframe
df = audit_log_to_dataframe("audit.jsonl")
# Columns: frame_id, track_id, detection_idx, iou_cost, appearance_cost, ..., dominant_component, margin
```

---

## 9. Output Validation

### 9.1 Schema Validation

Every output file can be validated against JSON Schema definitions:

```python
from audittrack.validation import validate_audit_log, validate_comparison

errors = validate_audit_log("audit.jsonl")
if errors:
    print(f"Validation errors: {errors}")
else:
    print("Audit log is valid")
```

### 9.2 Consistency Checks

| Check | Description | Expected |
|-------|-------------|----------|
| Cost decomposition sum | `sum(weighted_costs.values()) == final_cost` | Within 1e-6 |
| Component names match | `component_costs.keys() == component_weights.keys()` | Exact |
| Dominant fraction range | `0 < dominant_fraction <= 1.0` | Always |
| Margin non-negative | `margin >= 0` for matched pairs | Always |
| Stage monotonicity | Stage 2 only considers leftovers from Stage 1 | Always |
| Lifecycle completeness | Every birth has a death (or track persists at sequence end) | Always |
| Frame coverage | Every frame from 0 to N-1 has a trace record | Always |

---

*End of audit output specification. This document provides sufficient detail for implementing the audit engine output pipeline and building downstream analysis tools.*
