# GTA_FIGURE_PLAN: Paper Figure Specifications

**Document type:** Figure plan for all paper and supplementary figures
**Last updated:** 2026-04-21

**Fixes applied:**
- Edge model = YOLOv11-s (not -m)
- Failure taxonomy = 11 categories from XAI_MECHANISM
- Notation = w_iou / w_app / w_conf everywhere
- Server precision = FP16
- Server FPS = 90-120 on A100
- Calibration = 500 images

---

## Figure 1: System Architecture Diagram

### Description
AuditTrack pipeline diagram showing all 7 pipeline steps with data flow arrows. Highlights the Cost Decomposition Module and Audit Logger as the novel instrumentation components.

### Content
- Left: input frame (RGB image thumbnail)
- Pipeline blocks (left to right): YOLOv11-m/s Detector -> KF Predict -> Cost Matrix Construction -> Hungarian Assignment -> KF Update -> Track Lifecycle
- Parallel branch from Cost Matrix and Hungarian: Audit Logger
- Annotations on Cost Matrix block: `C[i,j] = w_iou * C_iou + w_app * C_app + w_conf * C_conf`
- Color coding: blue = standard components (KF, Hungarian), orange = auditability components (cost decomposition, logger, failure attribution)
- Right: outputs (track list + audit trail)
- Below: offline branch from audit trail to Failure Attribution Module (dashed arrow, requires GT)

### Tool
TikZ (LaTeX) or draw.io exported to PDF

### Dimensions
Full-width (textwidth), height ~3.5 inches

### Placement
Section 3 (Method), after introduction of the pipeline

### Generation Script
```bash
# Option 1: TikZ
pdflatex figures/fig1_architecture.tex

# Option 2: draw.io
drawio --export --format pdf --output figures/fig1_architecture.pdf figures/fig1_architecture.drawio
```

### Data Source
No data needed; purely structural diagram from GTA_PIPELINE_SPEC.md

---

## Figure 2: Cost Decomposition Example

### Description
An annotated video frame showing one tracking decision in detail. A tracked object has its predicted bounding box overlaid, along with the matched detection. A sidebar shows the cost breakdown as a stacked horizontal bar.

### Content
- **Main panel** (left, ~60% width): A single video frame from MOT17 with:
  - Tracked object bbox (green solid line) with track ID label
  - Matched detection bbox (yellow dashed line) with confidence value
  - Second-best candidate detection (red dashed line, thinner) with cost annotation
  - Arrow connecting track to matched detection
- **Side panel** (right, ~40% width): Cost decomposition bar chart for this specific match:
  - Stacked horizontal bar: `w_iou * C_iou` (blue) + `w_app * C_app` (green) + `w_conf * C_conf` (orange)
  - Numeric values annotated on each segment
  - Dominant factor highlighted with bold border
  - Decision margin shown as a separate bar below (difference between matched cost and second-best cost)
  - Text annotation: "Dominant factor: IoU (62%); Margin: 0.12"

### Tool
matplotlib + PIL (image overlay)

### Dimensions
Full-width (textwidth), height ~2.5 inches

### Placement
Section 3.2 (Cost Decomposition Module)

### Generation Script
```python
# figures/gen_fig2_cost_decomposition.py
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
import json

def generate_cost_decomposition_figure(
    frame_path,        # Path to video frame image
    audit_log_path,    # Path to audit log JSONL
    frame_id,          # Which frame to visualize
    match_idx,         # Which match in the frame to highlight
    output_path        # Output PDF path
):
    # Load frame
    frame = Image.open(frame_path)

    # Load audit record for this frame
    with open(audit_log_path) as f:
        for line in f:
            record = json.loads(line)
            if record['frame_id'] == frame_id:
                break

    match = record['matched'][match_idx]

    fig, (ax_img, ax_bar) = plt.subplots(1, 2, figsize=(12, 4),
                                          gridspec_kw={'width_ratios': [3, 2]})

    # Left panel: annotated frame
    ax_img.imshow(frame)
    # Draw bboxes, arrows, labels...

    # Right panel: cost breakdown
    costs = [
        match['w_iou'] * match['iou_cost'],
        match['w_app'] * match['app_cost'],
        match['w_conf'] * match['conf_cost']
    ]
    labels = [f"w_iou * C_iou = {costs[0]:.3f}",
              f"w_app * C_app = {costs[1]:.3f}",
              f"w_conf * C_conf = {costs[2]:.3f}"]
    colors = ['#4C72B0', '#55A868', '#C44E52']

    ax_bar.barh([0], costs[0], color=colors[0], label=labels[0])
    ax_bar.barh([0], costs[1], left=costs[0], color=colors[1], label=labels[1])
    ax_bar.barh([0], costs[2], left=costs[0]+costs[1], color=colors[2], label=labels[2])

    # Margin bar
    ax_bar.barh([-0.5], match['margin'], color='gray', alpha=0.5)
    ax_bar.set_xlabel('Cost')
    ax_bar.legend(loc='lower right', fontsize=8)

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')

# Usage:
# python figures/gen_fig2_cost_decomposition.py \
#   --frame data/mot17/train/MOT17-02/img1/000042.jpg \
#   --audit results/xai_eval/audittrack_mot17train/audit_logs/MOT17-02.jsonl \
#   --frame_id 42 --match_idx 0 \
#   --output figures/fig2_cost_decomposition.pdf
```

### Data Source
- One frame from MOT17-train
- Corresponding audit log entry from AuditTrack-Full run

---

## Figure 3: Failure Attribution Visualization

### Description
Two-panel figure. Left: pie chart of aggregate failure type distribution. Right: per-sequence heatmap of failure type percentages.

### Content
- **Left panel** (pie chart):
  - 11 slices, one per failure category
  - Color-coded by error type: blue shades (IDSW categories), red shades (track loss categories), green shades (FP categories)
  - Percentage labels on each slice
  - Legend with full category names
- **Right panel** (heatmap):
  - Rows: 7 MOT17-train sequences
  - Columns: 11 failure categories
  - Cell color: percentage of errors in that sequence from that category (0% = white, max% = dark color)
  - Cell text: percentage value
  - Row totals: total error count per sequence
  - Column labels rotated 45 degrees

### Tool
matplotlib (pie chart + seaborn heatmap)

### Dimensions
Full-width (textwidth), height ~3 inches

### Placement
Section 4.3 (Failure Analysis)

### Generation Script
```python
# figures/gen_fig3_failure_attribution.py
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import json

def generate_failure_figure(classified_errors_path, output_path):
    df = pd.read_csv(classified_errors_path)

    fig, (ax_pie, ax_heat) = plt.subplots(1, 2, figsize=(14, 5),
                                           gridspec_kw={'width_ratios': [1, 1.5]})

    # Left: pie chart
    cause_counts = df['cause'].value_counts()
    colors_map = {
        # IDSW categories (blue shades)
        'appearance_ambiguity': '#1f77b4',
        'track_crossing': '#4c93d4',
        'detector_noise': '#7bafd4',
        'threshold_mismatch': '#aecfe4',
        # Track loss categories (red shades)
        'detection_miss': '#d62728',
        'prolonged_occlusion': '#e45a5a',
        'scene_exit': '#ef8e8e',
        'confidence_drop': '#f5bfbf',
        # FP categories (green shades)
        'detector_hallucination': '#2ca02c',
        'double_detection': '#5cc35c',
        'background_confusion': '#8dd68d',
    }
    colors = [colors_map.get(c, 'gray') for c in cause_counts.index]
    ax_pie.pie(cause_counts.values, labels=cause_counts.index,
               colors=colors, autopct='%1.1f%%', startangle=90, textprops={'fontsize': 7})
    ax_pie.set_title('Failure Type Distribution')

    # Right: heatmap
    pivot = pd.crosstab(df['sequence'], df['cause'], normalize='index') * 100
    sns.heatmap(pivot, annot=True, fmt='.0f', cmap='YlOrRd', ax=ax_heat,
                linewidths=0.5, cbar_kws={'label': 'Percentage'})
    ax_heat.set_title('Per-Sequence Failure Distribution (%)')
    ax_heat.set_ylabel('Sequence')
    ax_heat.set_xlabel('')
    plt.xticks(rotation=45, ha='right', fontsize=7)

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')

# Usage:
# python figures/gen_fig3_failure_attribution.py \
#   --input results/failure_analysis/classified_errors.csv \
#   --output figures/fig3_failure_attribution.pdf
```

### Data Source
- `results/failure_analysis/classified_errors.csv` from Block 3

---

## Figure 4: Edge Deployment Comparison

### Description
Grouped bar chart comparing FPS and per-component latency across deployment configurations.

### Content
- **Top panel** (FPS comparison):
  - X-axis: 7 configurations (A-G)
  - Y-axis: FPS
  - Bars: mean FPS with error whiskers (min-max across 3 runs)
  - Horizontal dashed line at 30 FPS (real-time threshold)
  - Color: blue for Jetson configs, orange for A100 configs
- **Bottom panel** (latency breakdown):
  - X-axis: 7 configurations
  - Y-axis: latency (ms)
  - Stacked bars: detection (blue), association (green), logging (orange), other (gray)
  - Numeric labels on each segment

### Tool
matplotlib

### Dimensions
Single-column, height ~4 inches (two sub-panels stacked)

### Placement
Section 4.4 (Deployment Evaluation)

### Generation Script
```python
# figures/gen_fig4_deployment.py
import matplotlib.pyplot as plt
import json
import numpy as np

def generate_deployment_figure(benchmark_json_path, output_path):
    with open(benchmark_json_path) as f:
        data = json.load(f)

    configs = list(data.keys())
    fps_mean = [data[c]['fps_mean'] for c in configs]
    fps_min = [data[c]['fps_p99'] for c in configs]
    fps_max = [data[c]['fps_max'] for c in configs]

    fig, (ax_fps, ax_lat) = plt.subplots(2, 1, figsize=(7, 6), sharex=True)

    # FPS bars
    x = np.arange(len(configs))
    colors = ['#4C72B0' if 'edge' in c.lower() else '#DD8452' for c in configs]
    bars = ax_fps.bar(x, fps_mean, color=colors, edgecolor='black', linewidth=0.5)
    ax_fps.axhline(y=30, color='red', linestyle='--', linewidth=1, label='30 FPS (real-time)')
    ax_fps.set_ylabel('FPS')
    ax_fps.legend()
    ax_fps.set_title('Frames Per Second by Configuration')

    # Latency breakdown (stacked)
    det_lat = [data[c]['latency_detection_ms'] for c in configs]
    assoc_lat = [data[c]['latency_association_ms'] for c in configs]
    log_lat = [data[c]['latency_logging_ms'] for c in configs]
    other_lat = [data[c]['latency_other_ms'] for c in configs]

    ax_lat.bar(x, det_lat, label='Detection', color='#4C72B0')
    ax_lat.bar(x, assoc_lat, bottom=det_lat, label='Association', color='#55A868')
    bottom2 = [d+a for d,a in zip(det_lat, assoc_lat)]
    ax_lat.bar(x, log_lat, bottom=bottom2, label='Logging', color='#C44E52')
    bottom3 = [b+l for b,l in zip(bottom2, log_lat)]
    ax_lat.bar(x, other_lat, bottom=bottom3, label='Other', color='#CCCCCC')

    ax_lat.set_ylabel('Latency (ms)')
    ax_lat.set_xticks(x)
    ax_lat.set_xticklabels(configs, rotation=30, ha='right', fontsize=8)
    ax_lat.legend(loc='upper left', fontsize=8)
    ax_lat.set_title('Per-Component Latency Breakdown')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')

# Usage:
# python figures/gen_fig4_deployment.py \
#   --input tables/table4_deployment.json \
#   --output figures/fig4_deployment.pdf
```

### Data Source
- `tables/table4_deployment.json` from Block 4

---

## Figure 5: Ablation Curves

### Description
Multi-panel line plots showing how key metrics change across ablation sweeps.

### Content
- **Panel A** (top-left): w_iou sweep
  - X-axis: w_iou values (0.30, 0.40, 0.50, 0.60, 0.70, 0.85)
  - Y-axis: HOTA
  - Two lines: MOT17-val (blue), DanceTrack-val (orange)
  - Vertical dashed line at default (w_iou=0.50)
- **Panel B** (top-right): Confidence threshold sweep
  - X-axis: tau_high values (0.4, 0.5, 0.6, 0.7, 0.8)
  - Y-axis: HOTA (left axis), IDSW (right axis, dashed line)
  - Two datasets overlaid
- **Panel C** (bottom-left): KF noise sensitivity
  - X-axis: Q scale (0.5, 1.0, 2.0) with separate lines for R scale
  - Y-axis: HOTA
- **Panel D** (bottom-right): Appearance head impact by dataset
  - Grouped bar: ON vs OFF for MOT17 and DanceTrack
  - Y-axis: AssA (association accuracy)

### Tool
matplotlib (2x2 subplot grid)

### Dimensions
Full-width (textwidth), height ~4.5 inches

### Placement
Section 4.5 (Ablation Studies)

### Generation Script
```python
# figures/gen_fig5_ablations.py
import matplotlib.pyplot as plt
import json
import numpy as np

def generate_ablation_figure(ablation_json_path, output_path):
    with open(ablation_json_path) as f:
        data = json.load(f)

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))

    # Panel A: w_iou sweep
    ax = axes[0, 0]
    w_iou_vals = [0.30, 0.40, 0.50, 0.60, 0.70, 0.85]
    mot17_hota = [data['cost_weights'][f'wiou_{w}']['mot17']['HOTA'] for w in w_iou_vals]
    dance_hota = [data['cost_weights'][f'wiou_{w}']['dancetrack']['HOTA'] for w in w_iou_vals]
    ax.plot(w_iou_vals, mot17_hota, 'o-', color='#4C72B0', label='MOT17-val')
    ax.plot(w_iou_vals, dance_hota, 's-', color='#DD8452', label='DanceTrack-val')
    ax.axvline(x=0.50, color='gray', linestyle='--', alpha=0.5)
    ax.set_xlabel('$w_{iou}$')
    ax.set_ylabel('HOTA')
    ax.set_title('(A) Cost Weight Sweep')
    ax.legend(fontsize=8)

    # Panel B: Confidence threshold
    ax = axes[0, 1]
    # ... similar plotting code
    ax.set_title('(B) Confidence Threshold')

    # Panel C: KF noise
    ax = axes[1, 0]
    # ... similar plotting code
    ax.set_title('(C) KF Noise Sensitivity')

    # Panel D: Appearance head
    ax = axes[1, 1]
    # ... grouped bar chart
    ax.set_title('(D) Appearance Head Impact')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')

# Usage:
# python figures/gen_fig5_ablations.py \
#   --input tables/table5_ablations.json \
#   --output figures/fig5_ablations.pdf
```

### Data Source
- `tables/table5_ablations.json` from Block 5

---

## Figure 6: Qualitative Tracking + Explanation Overlays

### Description
Gallery of 4-6 frames showing tracking results with audit trail overlays. Selected to demonstrate different scenarios: successful tracking, ID switch with explanation, occlusion recovery, and edge-vs-server comparison.

### Content
- **Row 1** (2 frames): Normal tracking
  - Frame with bboxes, track IDs, and small cost bars next to each tracked object
  - Cost bar shows dominant factor (color-coded)
- **Row 2** (2 frames): ID switch scenario
  - Frame before switch: two tracks approaching, small margin annotated
  - Frame at switch: wrong assignment with cost breakdown showing appearance ambiguity
- **Row 3** (2 frames): Edge vs Server comparison
  - Same frame processed by AuditTrack-Full (left) and AuditTrack-Edge (right)
  - Differences in detections and associations highlighted

### Tool
matplotlib + PIL (custom overlay rendering)

### Dimensions
Full-width (textwidth), height ~5 inches (3 rows x 2 columns)

### Placement
Section 4 (qualitative results), or supplementary if space-limited

### Generation Script
```python
# figures/gen_fig6_qualitative.py
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
import json

def render_tracking_overlay(frame_path, audit_record, output_path):
    """Render tracking results with cost decomposition overlays."""
    img = Image.open(frame_path)
    draw = ImageDraw.Draw(img)

    for match in audit_record['matched']:
        bbox = match['detection_bbox']
        track_id = match['track_id']
        dominant = match['dominant_term']

        # Color by dominant factor
        color_map = {'iou': 'blue', 'appearance': 'green', 'confidence': 'orange'}
        color = color_map.get(dominant, 'white')

        # Draw bbox
        draw.rectangle(bbox, outline=color, width=2)
        draw.text((bbox[0], bbox[1]-15), f"T{track_id} ({dominant})", fill=color)

    img.save(output_path)

# Build gallery from selected frames
# python figures/gen_fig6_qualitative.py \
#   --scenarios configs/qualitative_scenarios.yaml \
#   --audit_dir results/xai_eval/audittrack_mot17train/audit_logs/ \
#   --frame_dir data/mot17/train/ \
#   --output figures/fig6_qualitative.pdf
```

### Data Source
- MOT17-train frames + audit logs
- Manually selected frame IDs covering interesting scenarios

---

## Figure Summary

| Figure | Section | Size | Tool | Data source | Priority |
|--------|---------|------|------|-------------|----------|
| 1: Architecture | 3 | Full-width | TikZ/draw.io | Structural | High (must have) |
| 2: Cost decomposition | 3.2 | Full-width | matplotlib+PIL | Audit log | High (must have) |
| 3: Failure attribution | 4.3 | Full-width | matplotlib+seaborn | Classified errors | High (must have) |
| 4: Deployment comparison | 4.4 | Single-col | matplotlib | Benchmark JSON | High (must have) |
| 5: Ablation curves | 4.5 | Full-width | matplotlib | Ablation JSON | Medium (can be table-only) |
| 6: Qualitative overlays | 4 / Supp | Full-width | matplotlib+PIL | Frames + audit logs | Medium (qualitative) |

---

*End of figure plan.*
