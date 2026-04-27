# GTA_FAILURE_ANALYSIS: Failure Mining Protocol

**Document type:** Failure analysis methodology
**Last updated:** 2026-04-21

**Fixes applied:**
- Edge model = YOLOv11-s (not -m)
- Failure taxonomy = 11 categories from XAI_MECHANISM
- Notation = w_iou / w_app / w_conf everywhere
- Server precision = FP16
- Server FPS = 90-120 on A100
- Calibration = 500 images

---

## 1. Overview

The failure analysis pipeline identifies, classifies, and visualizes every tracking error made by AuditTrack. The goal is to produce actionable diagnostics: which component should be improved, and for which scenes.

**Dataset:** MOT17-train (primary), BDD100K-val (cross-domain)
**Taxonomy:** 11 categories from GTA_XAI_MECHANISM (4 IDSW + 4 Track Loss + 3 False Positive)

---

## 2. Density Failure Analysis

### 2.1 Motivation

Dense scenes (>50 objects/frame) stress the association solver due to larger cost matrices, more ambiguous matches, and higher overlap between objects. We quantify how tracking degrades with scene density.

### 2.2 Protocol

```
1. For each frame F in MOT17-train:
   a. Count num_gt_objects(F) from ground truth
   b. Count num_idsw(F) from TrackEval error log
   c. Record (num_gt_objects, num_idsw) as a data point

2. Aggregate by sequence:
   a. mean_density = mean(num_gt_objects) per sequence
   b. idsw_rate = total_idsw / total_frames per sequence

3. Analysis:
   a. Scatter plot: mean_density (x) vs idsw_rate (y), one point per sequence
   b. Pearson and Spearman correlation coefficients
   c. Linear regression fit with confidence interval

4. Per-frame granularity:
   a. Bin frames by density: [0-20), [20-40), [40-60), [60-80), [80+)
   b. Compute mean IDSW rate per bin
   c. Bar chart with error bars (std across frames in each bin)
```

### 2.3 High-Density Sequences

MOT17 sequences with highest density:
- MOT17-03: ~60-80 objects/frame (static camera, dense crowd)
- MOT17-11: ~40-60 objects/frame (shopping mall)
- MOT17-12: ~30-50 objects/frame (market scene)

Focus qualitative analysis on these sequences.

### 2.4 Expected Findings

- IDSW rate increases super-linearly with density (more pairwise comparisons, more ambiguity)
- Detection miss rate may also increase in dense scenes (overlapping detections suppressed by NMS)
- Report: "In sequences with >50 objects/frame, IDSW rate is Xx higher than in sequences with <20 objects/frame"

---

## 3. Occlusion Failure Analysis

### 3.1 Motivation

Occlusion is a primary cause of track loss. MOT annotations include a visibility flag per GT object (0.0 = fully occluded, 1.0 = fully visible).

### 3.2 Protocol

```
1. For each GT object at each frame:
   a. Record visibility from GT annotations
   b. Check if the object is tracked (has a matching prediction with IoU > 0.5)
   c. Record (visibility, is_tracked) as a data point

2. Track fragmentation by occlusion:
   a. For each GT track, identify fragmentation events (track lost then re-acquired)
   b. At each fragmentation, record the visibility at the loss frame
   c. Histogram: visibility at fragmentation events

3. Occlusion duration analysis:
   a. For each GT track, identify contiguous occlusion spans (visibility < 0.3)
   b. Record span duration (in frames)
   c. For each span: did the tracker maintain the ID? Did it lose and re-acquire?
   d. Plot: recovery rate vs occlusion duration

4. Stratified analysis:
   a. Visibility bins: [0.0-0.1), [0.1-0.3), [0.3-0.5), [0.5-0.7), [0.7-1.0]
   b. Per bin: tracking success rate (% of frames where object is correctly tracked)
   c. Per bin: fragmentation rate
```

### 3.3 Expected Findings

- Objects with visibility < 0.3 have significantly lower tracking success
- Fragmentation events cluster at visibility transitions (object going from visible to occluded)
- Occlusion durations > max_age (30 frames) always result in track loss (by design -- max_age forces deletion)
- Report: "X% of track fragmentations occur when GT visibility drops below 0.3"

---

## 4. Blur / Detection Quality Failure Analysis

### 4.1 Motivation

Motion blur and image degradation affect detector confidence, which cascades to association quality. We synthetically degrade inputs to measure robustness.

### 4.2 Protocol

```
1. For each sequence S in MOT17-train:
   a. Create 4 degraded versions:
      - Gaussian blur (kernel 5x5, sigma=2.0)
      - Gaussian blur (kernel 9x9, sigma=4.0)
      - Motion blur (kernel 15, angle=45)
      - JPEG compression (quality=20)
   b. Run AuditTrack-Full on each degraded version
   c. Evaluate with TrackEval against original GT

2. Degradation impact:
   a. Compare HOTA, IDSW, Frag across degradation levels
   b. Compute delta from clean baseline: delta_HOTA = HOTA_clean - HOTA_degraded
   c. Analyze cost decomposition: does w_conf * C_conf increase under blur?

3. Per-error attribution:
   a. Classify errors in degraded runs using the 11-category taxonomy
   b. Compare failure distribution: clean vs degraded
   c. Hypothesis: degraded runs show more "detection_miss" and "confidence_drop" errors
```

### 4.3 Expected Findings

- HOTA drops by 2-5 points under moderate blur, 5-15 points under severe blur
- Detection confidence decreases, pushing more detections to Stage 2 (low-confidence matching)
- Failure distribution shifts: more detection_miss and confidence_drop, fewer appearance_ambiguity
- Report: "Under Gaussian blur (sigma=4.0), detection_miss errors increase from X% to Y%, confirming that detector quality is the primary bottleneck"

---

## 5. Domain Shift Failure Analysis

### 5.1 Motivation

AuditTrack's detector is trained on MOT17 + DanceTrack + BDD100K (combined). Cross-dataset evaluation reveals which failure modes emerge under domain shift.

### 5.2 Protocol

```
1. Train detector on MOT17-train ONLY (no DanceTrack, no BDD100K)
2. Run AuditTrack-Full with this detector on:
   a. MOT17-test (in-domain)
   b. BDD100K-val (out-of-domain: pedestrians -> driving scenes)
   c. DanceTrack-test (out-of-domain: pedestrians -> dancers)

3. Compare against the full-data detector:
   a. HOTA drop per dataset (in-domain vs out-of-domain)
   b. Failure distribution shift: which categories increase under domain shift?

4. Attribute domain shift failures:
   a. For each error on BDD100K-val:
      - Check if the same object is detected by the full-data detector but missed by MOT17-only detector
      - If yes: domain shift caused detection failure
      - If no: the error is not domain-related
   b. Quantify: "X% of additional errors under domain shift are attributed to detection_miss"

5. Audit trail comparison:
   a. Compare cost distributions between in-domain and out-of-domain runs
   b. Hypothesis: out-of-domain runs show higher average IoU cost (worse spatial predictions) and higher confidence cost (less confident detections)
```

### 5.3 Expected Findings

- BDD100K with MOT17-only detector: HOTA drops by 5-10 points vs full-data detector
- Primary failure mode shift: increase in detection_miss and detector_hallucination
- Cost distribution shift: higher mean C_iou and C_conf on out-of-domain data
- The audit trail makes the domain shift effect visible and quantifiable

---

## 6. Per-Failure-Type Gallery

### 6.1 Motivation

For each of the 11 failure categories, provide a representative visual example with the corresponding audit trail excerpt. This serves as both documentation and qualitative evidence.

### 6.2 Gallery Format

For each failure category:
```
+---------------------------------------------------+
| Category: appearance_ambiguity                      |
| Sequence: MOT17-02, Frame: 142                      |
|                                                     |
| [Annotated frame image]                             |
| - Track 5 (green bbox) incorrectly matched to Det 9 |
| - Track 8 (red bbox) was the correct match          |
| - Appearance cosine distance: T5-D9 = 0.12,         |
|                                T8-D9 = 0.14          |
|                                                     |
| Audit Trail Excerpt:                                 |
| {                                                    |
|   "track_id": 5, "det_id": 9,                       |
|   "iou_cost": 0.25, "app_cost": 0.12,               |
|   "conf_cost": 0.08,                                |
|   "final_cost": 0.187,                              |
|   "w_iou": 0.50, "w_app": 0.35, "w_conf": 0.15,   |
|   "margin": 0.008,                                  |
|   "dominant_factor": "iou"                           |
| }                                                    |
+---------------------------------------------------+
```

### 6.3 Selection Criteria

For each category, select examples that:
1. Clearly illustrate the failure mode
2. Have a clean audit trail excerpt that matches the diagnostic criterion
3. Are visually interpretable (not too dense, objects visible)

### 6.4 Categories and Example Scenarios

| Category | Typical scenario | What to show |
|----------|-----------------|-------------|
| `appearance_ambiguity` | Two pedestrians in similar clothing cross paths | Two tracks with nearly identical ReID features swapping |
| `track_crossing` | Two GT boxes overlap spatially | Bboxes overlapping, IoU between GT boxes highlighted |
| `detector_noise` | Jittery detection bbox | GT box vs noisy detection box, IoU < 0.5 |
| `threshold_mismatch` | Correct match is second-best by tiny margin | Cost matrix row with two very similar costs |
| `detection_miss` | Occluded or small object not detected | GT box with no corresponding detection |
| `prolonged_occlusion` | Object behind obstacle for many frames | Timeline showing occlusion span exceeding max_age |
| `scene_exit` | Object walking out of frame | GT box near frame boundary |
| `confidence_drop` | Partial occlusion reduces detector confidence | Detection exists but confidence < tau_high |
| `detector_hallucination` | Shadow or reflection triggers detection | False detection with no nearby GT |
| `double_detection` | NMS fails to suppress overlapping detections | Two detections matching same GT |
| `background_confusion` | Static object or crowd region detected | Detection overlapping distractor annotation |

### 6.5 Generation Script

```python
# failure_analysis/generate_gallery.py
import json
import csv
from PIL import Image, ImageDraw, ImageFont
import matplotlib.pyplot as plt

def generate_gallery(
    classified_errors_csv,   # Path to classified errors
    audit_logs_dir,          # Directory of audit log JSONL files
    frames_dir,              # Directory of video frames
    output_dir,              # Output directory for gallery images
    num_examples_per_category=3
):
    # Read classified errors
    errors = pd.read_csv(classified_errors_csv)

    for category in errors['cause'].unique():
        cat_errors = errors[errors['cause'] == category]
        # Select top examples (prefer those with clear visual evidence)
        selected = cat_errors.head(num_examples_per_category)

        for idx, error in selected.iterrows():
            seq = error['sequence']
            frame_id = error['frame_id']

            # Load frame
            frame_path = f"{frames_dir}/{seq}/img1/{frame_id:06d}.jpg"
            img = Image.open(frame_path)
            draw = ImageDraw.Draw(img)

            # Load audit log
            audit_path = f"{audit_logs_dir}/{seq}.jsonl"
            audit_record = load_audit_frame(audit_path, frame_id)

            # Annotate frame with bboxes, track IDs, error markers
            annotate_error(draw, error, audit_record)

            # Save annotated frame
            output_path = f"{output_dir}/{category}_{seq}_f{frame_id}.png"
            img.save(output_path)

            # Save audit excerpt as JSON
            excerpt_path = f"{output_dir}/{category}_{seq}_f{frame_id}_audit.json"
            save_audit_excerpt(excerpt_path, audit_record, error)

# Usage:
# python failure_analysis/generate_gallery.py \
#   --errors results/failure_analysis/classified_errors.csv \
#   --audit_logs results/failure_analysis/mot17train/audit_logs/ \
#   --frames data/mot17/train/ \
#   --output figures/failure_gallery/ \
#   --num_examples 3
```

---

## 7. Correlation Analysis

### 7.1 Scene Property Correlations

Compute correlations between scene properties and failure rates:

| Scene property | How computed | Correlated with |
|---------------|-------------|-----------------|
| Mean density (objects/frame) | GT annotation count | IDSW rate, total error rate |
| Mean visibility | GT visibility flag | Fragmentation rate, detection_miss rate |
| Camera motion | Frame-to-frame homography estimation | Motion surprise rate |
| Object speed | GT bbox displacement between frames | IDSW rate, KF innovation norm |
| Appearance diversity | Variance of ReID features across GT objects | appearance_ambiguity rate |

### 7.2 Per-Sequence Summary Table

For each MOT17-train sequence, report:

```
| Sequence | Density | Visibility | #IDSW | #Frag | #FP | #FN | Top failure | 2nd failure |
|----------|---------|-----------|-------|-------|-----|-----|-------------|-------------|
| MOT17-02 | [TBD]  | [TBD]    | [TBD] | [TBD] | ... | ... | det_miss   | app_ambig   |
| ...      |        |           |       |       |     |     |             |             |
```

### 7.3 Actionable Recommendations

Based on the failure analysis, generate per-sequence recommendations:

```python
def generate_recommendations(failure_distribution):
    recommendations = []
    top_cause = failure_distribution.idxmax()

    if top_cause == 'detection_miss':
        recommendations.append("Improve detector recall: consider lower NMS threshold or additional training data")
    elif top_cause == 'appearance_ambiguity':
        recommendations.append("Improve appearance features: increase embedding dimension or use harder negatives")
    elif top_cause == 'track_crossing':
        recommendations.append("Improve motion model: consider non-linear motion prediction for crossing scenarios")
    elif top_cause == 'threshold_mismatch':
        recommendations.append("Tune cost threshold: current tau_match may be too strict")
    elif top_cause == 'prolonged_occlusion':
        recommendations.append("Increase max_age or add re-identification for long occlusions")
    elif top_cause == 'confidence_drop':
        recommendations.append("Lower tau_high to keep more detections in Stage 1")
    elif top_cause == 'detector_noise':
        recommendations.append("Improve detector localization: add IoU-aware training loss")
    elif top_cause == 'detector_hallucination':
        recommendations.append("Improve detector precision: increase confidence threshold or add hard negative mining")
    elif top_cause == 'double_detection':
        recommendations.append("Tune NMS: lower IoU threshold to suppress duplicate detections")
    elif top_cause == 'background_confusion':
        recommendations.append("Add distractor-aware training or filter using distractor annotations")
    elif top_cause == 'scene_exit':
        recommendations.append("Add boundary-aware track termination (this is expected, not a true failure)")

    return recommendations
```

---

## 8. Cross-Dataset Failure Comparison

### 8.1 Protocol

Run AuditTrack-Full on MOT17-train, DanceTrack-val (subset with GT), and BDD100K-val. Classify errors on each dataset and compare distributions.

### 8.2 Expected Differences

| Failure category | MOT17 (pedestrian) | DanceTrack (dancers) | BDD100K (driving) |
|-----------------|:-------------------:|:--------------------:|:-----------------:|
| appearance_ambiguity | Medium | **High** | Low |
| track_crossing | Medium | **High** | Low |
| detection_miss | Medium | Low | **High** (small objects) |
| prolonged_occlusion | Medium | Low | **High** (vehicles behind others) |
| confidence_drop | Low | Low | Medium |
| detector_hallucination | Low | Low | **High** (reflections, signs) |

### 8.3 Output

Grouped bar chart: 11 categories x 3 datasets, showing percentage distribution per dataset.

---

## 9. Outputs Summary

| Output | Format | Destination |
|--------|--------|-------------|
| Classified errors table | CSV | `results/failure_analysis/classified_errors.csv` |
| Failure distribution (Table 3) | JSON + LaTeX | `tables/table3_failure_distribution.json` |
| Failure pie chart | PDF | `figures/fig3a_failure_pie.pdf` |
| Per-sequence heatmap | PDF | `figures/fig3b_failure_heatmap.pdf` |
| Density correlation scatter | PDF | `figures/supp_density_correlation.pdf` |
| Occlusion fragmentation histogram | PDF | `figures/supp_occlusion_histogram.pdf` |
| Degradation impact table | JSON | `tables/supp_degradation_impact.json` |
| Domain shift comparison | JSON | `tables/supp_domain_shift.json` |
| Failure gallery (11 categories x 3 examples) | PNG + JSON | `figures/failure_gallery/` |
| Per-sequence recommendations | JSON | `results/failure_analysis/recommendations.json` |
| Cause-prediction AUC | JSON | `tables/cause_prediction_auc.json` |

---

*End of failure analysis protocol.*
