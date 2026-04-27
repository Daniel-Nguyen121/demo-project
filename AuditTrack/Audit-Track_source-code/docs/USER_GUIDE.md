# AuditTrack User Guide

This guide explains how to use AuditTrack to audit SORT-family trackers, read audit logs, compare trackers, use failure attribution, and configure cost weighting.

---

## Table of Contents

1. [How to Audit a SORT-Family Tracker](#1-how-to-audit-a-sort-family-tracker)
2. [How to Read Audit Logs](#2-how-to-read-audit-logs)
3. [How to Compare Trackers](#3-how-to-compare-trackers)
4. [How to Use Failure Attribution](#4-how-to-use-failure-attribution)
5. [How to Configure Weighting](#5-how-to-configure-weighting)

---

## 1. How to Audit a SORT-Family Tracker

### Overview

AuditTrack works as a read-only wrapper around your tracker. The workflow is:

1. Your tracker processes a frame (predict + update)
2. The AuditEngine reads the tracker's internal state through an adapter
3. The engine decomposes costs, produces explanations, and writes audit logs
4. The tracker's output is unchanged (byte-identical with or without auditing)

### Step-by-Step

```python
import numpy as np
from audittrack import AuditEngine, AuditLogger, LogLevel
from audittrack.adapters.sort_adapter import SORTAdapter

# --- Step 1: Initialize your tracker ---
# (Example with SORT; replace with your tracker)
from sort import Sort
tracker = Sort(max_age=30, min_hits=3, iou_threshold=0.3)

# --- Step 2: Create the adapter ---
adapter = SORTAdapter(tracker)

# --- Step 3: Create the audit logger ---
logger = AuditLogger(
    log_dir="./audit_logs",
    log_level=LogLevel.FULL,      # FULL | COMPACT | SUMMARY | OFF
    tracker_name="SORT",
    dataset="MOT17",
    sequence="MOT17-02",
)

# --- Step 4: Create the engine ---
engine = AuditEngine(adapter, logger)

# --- Step 5: Run the audit loop ---
engine.start(config={"max_age": 30, "min_hits": 3, "iou_threshold": 0.3})

for frame_id, raw_detections in enumerate(detection_source):
    # Tracker processes frame normally
    tracked_objects = tracker.update(raw_detections)

    # Engine reads and audits (read-only, does not modify tracker)
    trace = engine.audit_frame(frame_id)

    # Optionally inspect the trace
    print(f"Frame {frame_id}: {len(trace.stages[0].matches)} matches")

engine.finish()
```

### Supported Trackers

| Tracker | Adapter Class | Cost Components | Stages |
|---------|--------------|-----------------|--------|
| SORT | `SORTAdapter` | IoU | 1 |
| DeepSORT | `DeepSORTAdapter` | IoU, Appearance | 1 (cascade) |
| ByteTrack | `ByteTrackAdapter` | IoU | 2 |
| OC-SORT | `OCSORTAdapter` | IoU | 1 |
| BoT-SORT | `BoTSORTAdapter` | IoU, Appearance | 2 |
| StrongSORT | `StrongSORTAdapter` | IoU, Appearance | 1 (cascade) |
| Deep OC-SORT | `DeepOCSORTAdapter` | IoU, Appearance | 1 |

### Choosing a Log Level

| Level | What is Recorded | Typical Use |
|-------|-----------------|-------------|
| `FULL` | All decompositions, cost matrix snapshots, all lifecycle events | Deep debugging, paper experiments |
| `COMPACT` | Top-3 most ambiguous matches per track, all unmatched, lifecycle events | Routine analysis |
| `SUMMARY` | Per-frame counts only | Production monitoring |
| `OFF` | Nothing | Overhead measurement baseline |

---

## 2. How to Read Audit Logs

Audit logs are written in JSONL format (one JSON object per line). Each file contains:

1. A **header** record (type: "header")
2. One **decision_trace** record per frame (type: "decision_trace")
3. A **footer** record (type: "footer")

### File Location

```
audit_logs/{tracker_name}/{dataset}/{sequence}/audit_{level}_{timestamp}.jsonl
```

### Reading Logs Programmatically

```python
import json

def read_audit_log(path):
    records = []
    with open(path) as f:
        for line in f:
            records.append(json.loads(line))
    return records

records = read_audit_log("audit_logs/SORT/MOT17/MOT17-02/audit_full_20260423_120000.jsonl")

header = records[0]       # type: "header"
frames = records[1:-1]    # type: "decision_trace"
footer = records[-1]      # type: "footer"
```

### Decision Trace Structure

Each frame record contains:

```json
{
  "type": "decision_trace",
  "frame_id": 42,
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
      "num_matches": 10,
      "num_unmatched_tracks": 2,
      "num_unmatched_detections": 5,
      "matches": [
        {
          "track_id": 7,
          "detection_idx": 3,
          "cost": 0.152,
          "dominant_component": "iou",
          "dominant_fraction": 0.672,
          "margin": 0.124,
          "weighted_costs": {"iou": 0.102, "appearance": 0.050},
          "component_costs": {"iou": 0.173, "appearance": 0.121}
        }
      ],
      "unmatched_tracks": [...],
      "unmatched_detections": [...]
    }
  ],
  "lifecycle_events": [...],
  "timing": {
    "audit_overhead_ms": 0.35,
    "total_tracker_ms": 12.5
  }
}
```

### Key Fields to Examine

- **`dominant_component`**: Which cost component drove the match decision
- **`dominant_fraction`**: What fraction of the final cost came from the dominant component (values > 0.5 indicate a clear dominant factor)
- **`margin`**: Difference between this match cost and the second-best alternative (low margin = ambiguous decision)
- **`reason`** (on unmatched tracks/detections): Why the entity was not matched

---

## 3. How to Compare Trackers

### Building Cross-Tracker Profiles

```python
from audittrack.analysis.cross_tracker import CrossTrackerProfile, CrossTrackerComparator

profiles = []
for tracker_name in ["SORT", "DeepSORT", "ByteTrack"]:
    profile = CrossTrackerProfile(
        tracker_name=tracker_name,
        dataset="MOT17",
        sequence="MOT17-02",
        hota=hota_scores[tracker_name],
        mota=mota_scores[tracker_name],
        idf1=idf1_scores[tracker_name],
        idsw=idsw_counts[tracker_name],
        frag=frag_counts[tracker_name],
        fp=fp_counts[tracker_name],
        fn=fn_counts[tracker_name],
        failure_counts=failure_counts[tracker_name],
        failure_fractions=failure_fractions[tracker_name],
        cost_components=cost_components[tracker_name],
        mean_dominant_component=dominant[tracker_name],
        mean_margin=margins[tracker_name],
        low_margin_fraction=low_margins[tracker_name],
    )
    profiles.append(profile)

comparator = CrossTrackerComparator(profiles)
comparison = comparator.compare()
insights = comparator.generate_insights()
```

### Generating Visualizations

```python
# Failure profile bar chart
comparator.plot_failure_profiles("outputs/failure_profiles.png")

# Decision margin violin plot
comparator.plot_margin_distributions("outputs/margins.png")
```

### Interpreting Insights

Each insight is a dict with three fields:

```python
{
    "observation": "SORT and ByteTrack share 85% detection_miss failures",
    "attribution": "Both use IoU-only cost; detection_miss is tracker-independent",
    "recommendation": "Improve detector recall to reduce shared failure mode"
}
```

**Invariant failures** (shared across trackers) point to upstream issues (detector, dataset). **Tracker-specific failures** point to design choices (cost components, thresholds, matching strategy).

---

## 4. How to Use Failure Attribution

### Classifying Errors

```python
from audittrack import FailureAttributor, Detection

attributor = FailureAttributor(
    iou_threshold=0.5,
    appearance_ambiguity_threshold=0.1,
    occlusion_visibility_threshold=0.3,
    margin_threshold=0.05,
    innovation_multiplier=3.0,
    boundary_margin_px=20,
)

# For each error detected by TrackEval:
error = {
    "frame_id": 42,
    "error_type": "IDSW",   # "IDSW" | "FRAG" | "FP" | "FN"
    "track_id": 7,
    "gt_id": 12,
}

gt_annotations = {
    "bbox": (100, 200, 150, 350),
    "visibility": 0.8,
    "gt_bboxes": [(100, 200, 150, 350), (300, 200, 380, 400)],
}

detections = [...]  # List of Detection objects for this frame
audit_log = {...}   # Optional audit data from the frame's DecisionTrace

record = attributor.classify_error(
    error, gt_annotations, detections, audit_log,
    tracker_name="SORT", dataset="MOT17", sequence="MOT17-02"
)

print(f"Cause: {record.cause}, Confidence: {record.confidence:.2f}")
print(f"Evidence: {record.evidence}")
```

### The 11-Category Taxonomy

**ID Switch / Fragmentation causes (6):**

| Cause | Description | Priority |
|-------|-------------|----------|
| `detection_miss` | No detection overlaps the GT above IoU threshold | 1 (highest) |
| `occlusion` | GT visibility below threshold or high overlap with another GT | 2 |
| `motion_surprise` | Kalman innovation exceeds expected bounds | 3 |
| `appearance_ambiguity` | Top-2 appearance costs are within a narrow gap | 4 |
| `threshold_mismatch` | Correct match existed but cost exceeded the threshold | 5 |
| `confidence_drop` | Detection confidence dropped below viable levels | 6 |

**False Positive causes (3):**

| Cause | Description |
|-------|-------------|
| `detector_hallucination` | No GT box within IoU > 0.3 |
| `double_detection` | Another detection already matched this GT |
| `background_confusion` | Overlap with distractor or background object |

**False Negative causes (2):**

| Cause | Description |
|-------|-------------|
| `detector_fn` | GT present but no detection produced |
| `association_fn` | Detection exists but not matched to correct track |

### Validating the Taxonomy

```python
# Validate using logistic regression AUROC (target > 0.65)
auroc = attributor.validate_taxonomy(all_failure_records, n_folds=5)
print(f"Cause-prediction AUROC: {auroc:.3f}")
```

### Generating Human-Readable Explanations

```python
from audittrack import ExplanationGenerator

explainer = ExplanationGenerator()
explanation = explainer.explain_failure(record)
# Output: "Frame 42: IDSW on track 7 (GT 12). Cause: occlusion (confidence: 0.90).
#          Evidence: visibility=0.25 < 0.3"
```

---

## 5. How to Configure Weighting

### Base Weights

The base weights in `configs/weighting.yaml` define the relative importance of each cost component before capability-aware masking:

```yaml
base_weights:
  iou: 0.50
  appearance: 0.35
  confidence: 0.15
```

### Capability-Aware Masking

AuditTrack automatically adjusts weights based on what cost components a tracker actually uses. The formula is:

```
w_k^T = w_k * 1[k in S_T] / Z_T
```

where `S_T` is the set of components available for tracker T, and `Z_T = sum(w_k for k in S_T)`.

**Example:** SORT uses only IoU, so its effective weight is `w_iou = 0.50 / 0.50 = 1.0`. DeepSORT uses IoU and appearance, so `w_iou = 0.50 / 0.85 = 0.588` and `w_app = 0.35 / 0.85 = 0.412`.

### Overriding Weights Programmatically

```python
from audittrack.core.cost import CostDecompositionEngine

# Custom base weights
engine = CostDecompositionEngine(base_weights={
    "iou": 0.60,
    "appearance": 0.30,
    "confidence": 0.10,
})

# Check effective weights for a specific tracker
eff = engine.effective_weights(["iou", "appearance"])
print(eff)  # {"iou": 0.667, "appearance": 0.333}
```

### Adding New Cost Components

If a tracker uses a cost component not in the base weights (e.g., a custom motion cost), AuditTrack assigns it a default weight of 0.10 and renormalizes:

```python
eff = engine.effective_weights(["iou", "appearance", "motion"])
# motion gets default weight 0.10
# Z = 0.50 + 0.35 + 0.10 = 0.95
# w_iou = 0.526, w_app = 0.368, w_motion = 0.105
```

### Audit Logger Configuration

Edit `configs/audit.yaml` to control logging behavior:

```yaml
audit:
  log_level: "full"         # full | compact | summary | off
  log_format: "jsonl"
  log_dir: "./outputs/audit_logs/"
  top_k: 3                  # candidates per track in compact mode
  margin_threshold: 0.1     # below this = "ambiguous" decision

failure:
  iou_threshold: 0.5
  appearance_ambiguity_threshold: 0.1
  occlusion_visibility_threshold: 0.3
  margin_threshold: 0.05
  innovation_multiplier: 3.0
  boundary_margin_px: 20
```
