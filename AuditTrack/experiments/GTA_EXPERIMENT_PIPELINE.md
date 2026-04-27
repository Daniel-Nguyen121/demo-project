# GTA_EXPERIMENT_PIPELINE: AuditTrack Experiment Plan

**Document type:** Complete experiment pipeline specification
**Last updated:** 2026-04-21

**Fixes applied:**
- Edge model = YOLOv11-s (not -m)
- Failure taxonomy = 11 categories from XAI_MECHANISM
- Notation = w_iou / w_app / w_conf everywhere
- Server precision = FP16
- Server FPS = 90-120 on A100
- Calibration = 500 images

---

## Block 1: Tracking Performance (Standard MOT Evaluation)

### 1.1 Datasets

| Dataset | Split | Sequences | Frames (approx) | Density | Notes |
|---------|-------|-----------|-----------------|---------|-------|
| MOT17 | test | 7 | ~5,300 | Medium | Pedestrian tracking, official server eval |
| MOT20 | test | 4 | ~8,900 | Dense (>100 obj/frame) | Crowded scenes, official server eval |
| DanceTrack | test | 35 | ~45,000 | Medium | High appearance similarity, official server eval |
| BDD100K | val | 200 videos | ~40,000 | Medium | Driving domain, local eval with GT |

### 1.2 Trackers

| Tracker | Detector | Precision | Appearance | Cost Weights | Notes |
|---------|----------|-----------|------------|-------------|-------|
| AuditTrack-Full | YOLOv11-m | FP16 | Enabled (128-d MLP) | w_iou=0.50, w_app=0.35, w_conf=0.15 | Full server variant |
| AuditTrack-Edge | YOLOv11-s | INT8 | Disabled | w_iou=1.00, w_app=0.00, w_conf=0.00 | Edge variant, IoU-only |
| ByteTrack | YOLOv11-m | FP16 | Disabled | IoU-only (original impl) | Baseline |
| OC-SORT | YOLOv11-m | FP16 | Disabled | IoU + virtual trajectory (original impl) | Baseline |
| BoT-SORT | YOLOv11-m | FP16 | Enabled (original ReID) | IoU + appearance (original impl) | Baseline |

**Fair comparison protocol:**
- All server trackers use the SAME YOLOv11-m FP16 detector weights (trained once, shared)
- AuditTrack-Edge uses YOLOv11-s INT8 (different model, reported separately)
- Baselines use their original association logic but our detector outputs
- All evaluate on identical detection sets (pre-computed detections stored to disk)

### 1.3 Metrics

| Metric | Definition | Primary? | Notes |
|--------|-----------|----------|-------|
| HOTA | Higher Order Tracking Accuracy | Yes | Geometric mean of DetA and AssA |
| DetA | Detection Accuracy (HOTA sub-metric) | Yes | Detection quality component |
| AssA | Association Accuracy (HOTA sub-metric) | Yes | Association quality component |
| MOTA | Multi-Object Tracking Accuracy | Yes | Classic metric (1 - FN - FP - IDSW) |
| IDF1 | ID F1 Score | Yes | Identity-aware F1 |
| IDSW | ID Switches (count) | Yes | Raw count of identity switches |
| FPS | Frames per Second | Yes | End-to-end including all overhead |

**Evaluation tool:** TrackEval (official MOT Challenge evaluator)

### 1.4 Configuration

```yaml
# Shared detector training
detector_training:
  model: yolov11m
  data: MOT17-train + DanceTrack-train + BDD100K-train
  epochs: 300
  optimizer: SGD
  scheduler: cosine
  augmentation: [mosaic, mixup, random_affine, hsv_jitter]
  class_mode: class_agnostic
  input_size: 640

# AuditTrack-Full
audittrack_full:
  detector: yolov11m
  precision: fp16
  appearance: enabled
  w_iou: 0.50
  w_app: 0.35
  w_conf: 0.15
  tau_high: 0.6
  tau_low: 0.1
  tau_match: 0.8
  tau_match_low: 0.7
  max_age: 30
  n_init: 3
  logging: full

# AuditTrack-Edge
audittrack_edge:
  detector: yolov11s
  precision: int8
  calibration_images: 500
  appearance: disabled
  w_iou: 1.00
  w_app: 0.00
  w_conf: 0.00
  tau_high: 0.6
  tau_low: 0.1
  tau_match: 0.8
  tau_match_low: 0.7
  max_age: 30
  n_init: 3
  logging: compact
```

### 1.5 Seeds and Variance

- Seeds: 3 independent detector training runs (seeds 42, 123, 456)
- The tracker is deterministic (Hungarian algorithm, no randomness)
- Variance arises solely from detector training stochasticity
- Report: mean +/- std across 3 seeds for all metrics

### 1.6 Scripts

```bash
# Step 1: Train detector (3 seeds)
for SEED in 42 123 456; do
  python train_detector.py \
    --model yolov11m \
    --data configs/combined_train.yaml \
    --epochs 300 \
    --seed $SEED \
    --output checkpoints/yolov11m_seed${SEED}.pt
done

# Step 2: Export detections (precompute for fair comparison)
for SEED in 42 123 456; do
  for DATASET in mot17-test mot20-test dancetrack-test bdd100k-val; do
    python export_detections.py \
      --model checkpoints/yolov11m_seed${SEED}.pt \
      --dataset $DATASET \
      --precision fp16 \
      --output detections/${DATASET}_seed${SEED}/
  done
done

# Step 3: Run trackers
for SEED in 42 123 456; do
  for DATASET in mot17-test mot20-test dancetrack-test bdd100k-val; do
    # AuditTrack-Full
    python run_tracker.py \
      --tracker audittrack_full \
      --config configs/audittrack_full.yaml \
      --detections detections/${DATASET}_seed${SEED}/ \
      --output results/audittrack_full/${DATASET}_seed${SEED}/

    # Baselines
    for BASELINE in bytetrack ocsort botsort; do
      python run_tracker.py \
        --tracker $BASELINE \
        --detections detections/${DATASET}_seed${SEED}/ \
        --output results/${BASELINE}/${DATASET}_seed${SEED}/
    done
  done
done

# Step 4: AuditTrack-Edge (separate detector)
for SEED in 42 123 456; do
  python train_detector.py \
    --model yolov11s \
    --data configs/combined_train.yaml \
    --epochs 300 \
    --seed $SEED \
    --output checkpoints/yolov11s_seed${SEED}.pt

  python export_tensorrt.py \
    --model checkpoints/yolov11s_seed${SEED}.pt \
    --precision int8 \
    --calibration_images 500 \
    --output engines/yolov11s_int8_seed${SEED}.engine

  for DATASET in mot17-test mot20-test dancetrack-test bdd100k-val; do
    python run_tracker.py \
      --tracker audittrack_edge \
      --config configs/audittrack_edge.yaml \
      --engine engines/yolov11s_int8_seed${SEED}.engine \
      --dataset $DATASET \
      --output results/audittrack_edge/${DATASET}_seed${SEED}/
  done
done

# Step 5: Evaluate
python evaluate_all.py \
  --results_dir results/ \
  --output tables/table1_tracking_performance.json
```

### 1.7 Inputs and Outputs

**Inputs:**
- Raw dataset frames (MOT17, MOT20, DanceTrack, BDD100K)
- Trained detector checkpoints (3 seeds x 2 models = 6 checkpoints)

**Outputs:**
- `results/<tracker>/<dataset>_seed<S>/` -- MOT-format tracking results
- `tables/table1_tracking_performance.json` -- aggregated metrics
- Table 1 in paper: 5 trackers x 4 datasets x 7 metrics

### 1.8 GPU-Hours Estimate

| Task | GPU | Hours | Total GPU-hours |
|------|-----|-------|----------------|
| Detector training (YOLOv11-m, 3 seeds) | A100 | 3 x 4h | 12 |
| Detector training (YOLOv11-s, 3 seeds) | A100 | 3 x 2.5h | 7.5 |
| Detection export (all datasets, all seeds) | A100 | 2h | 2 |
| Tracker runs (5 trackers x 4 datasets x 3 seeds) | A100 | 4h | 4 |
| Evaluation | CPU | 1h | 0 |
| **Block 1 Total** | | | **25.5** |

---

## Block 2: XAI Evaluation

### 2.1 Faithfulness Metrics

#### Ablation Faithfulness Test
**Procedure:**
1. Run AuditTrack-Full on MOT17-train (GT available)
2. For each matched pair, identify the dominant cost component (highest weighted contribution)
3. Zero the dominant component: set its weight to 0, renormalize remaining weights
4. Re-run association on the same frame with the ablated cost
5. Check if the match assignment changes
6. **Ablation Rate (AR):** fraction of matches where zeroing the dominant component changes the assignment

**Target:** AR > 0.60

#### Consistency Test
**Procedure:**
1. Run AuditTrack-Full on the same MOT17-train sequence 3 times (identical inputs, deterministic tracker)
2. For each frame, compare the dominant factor labels across runs
3. **Explanation Consistency (EC):** Jaccard similarity of dominant factor sets across runs
4. Expected: EC = 1.0 (deterministic tracker should produce identical explanations)
5. Also test with small input perturbation (Gaussian noise sigma=1 added to frame): measure EC under perturbation

**Target:** EC = 1.0 (exact), EC > 0.95 (perturbed)

#### Completeness Test
**Procedure:**
1. For every matched pair in MOT17-train, compute the dominant fraction (contribution of top cost component / total cost)
2. **Completeness (CP):** fraction of matches where dominant_fraction > 0.50
3. This measures how often a single cost component explains the majority of the decision

**Target:** CP > 0.70

### 2.2 Comparison Methods

| Method | Description | What it explains |
|--------|-----------|-----------------|
| AuditTrack cost decomposition | Structurally inherent weighted linear cost breakdown | Why a specific (track, detection) pair was matched |
| Grad-CAM (on detector) | Gradient-weighted class activation maps on YOLOv11 | Where the detector focused spatially |
| Random attribution | Randomly assign dominant factor label to each match | Null baseline |
| Uniform attribution | Assign equal weight (1/3) to each cost component | Naive baseline |

**Grad-CAM setup:**
- Apply Grad-CAM to the YOLOv11-m detection backbone for each matched detection
- Extract spatial heatmap showing which image regions influenced the detection confidence
- Note: Grad-CAM explains detection, NOT association -- this is a deliberate comparison to show that detection-level XAI does not answer association-level questions

### 2.3 Evaluation Metrics for Comparison

| Metric | Definition | Applies to |
|--------|-----------|-----------|
| Ablation Rate (AR) | % of matches where zeroing dominant component changes assignment | Cost decomp, Grad-CAM (adapted), random, uniform |
| Explanation Consistency (EC) | Jaccard of dominant factors across reruns | Cost decomp, random |
| Completeness (CP) | % of matches with dominant_fraction > 0.50 | Cost decomp, uniform |
| AUROC for failure prediction | Use explanation features to predict IDSW events via logistic regression | Cost decomp, Grad-CAM |

### 2.4 Scripts

```bash
# Step 1: Run AuditTrack with full logging on MOT17-train
python run_tracker.py \
  --tracker audittrack_full \
  --config configs/audittrack_full.yaml \
  --dataset mot17-train \
  --logging full \
  --output results/xai_eval/audittrack_mot17train/

# Step 2: Ablation faithfulness
python xai_eval/ablation_faithfulness.py \
  --audit_logs results/xai_eval/audittrack_mot17train/audit_logs/ \
  --detections results/xai_eval/audittrack_mot17train/detections/ \
  --output tables/table2_xai_ablation.json

# Step 3: Consistency test
python xai_eval/consistency_test.py \
  --tracker audittrack_full \
  --dataset mot17-train \
  --num_runs 3 \
  --perturbation_sigma 1.0 \
  --output tables/table2_xai_consistency.json

# Step 4: Completeness test
python xai_eval/completeness_test.py \
  --audit_logs results/xai_eval/audittrack_mot17train/audit_logs/ \
  --output tables/table2_xai_completeness.json

# Step 5: Grad-CAM baseline
python xai_eval/gradcam_baseline.py \
  --model checkpoints/yolov11m_seed42.pt \
  --dataset mot17-train \
  --output results/xai_eval/gradcam_mot17train/

# Step 6: Aggregate comparison
python xai_eval/aggregate_comparison.py \
  --audittrack results/xai_eval/audittrack_mot17train/ \
  --gradcam results/xai_eval/gradcam_mot17train/ \
  --output tables/table2_xai_comparison.json
```

### 2.5 Inputs and Outputs

**Inputs:**
- MOT17-train frames + GT annotations
- AuditTrack-Full audit logs (from tracking run)
- Trained YOLOv11-m checkpoint (for Grad-CAM)

**Outputs:**
- `tables/table2_xai_comparison.json` -- faithfulness metrics per method
- Table 2 in paper: 4 methods x 4 metrics

### 2.6 GPU-Hours Estimate

| Task | GPU | Hours | Total GPU-hours |
|------|-----|-------|----------------|
| AuditTrack run on MOT17-train (full logging) | A100 | 0.5h | 0.5 |
| Ablation re-runs (per-frame ablation, CPU-heavy) | A100 | 2h | 2 |
| Grad-CAM extraction | A100 | 1h | 1 |
| Consistency/completeness analysis | CPU | 0.5h | 0 |
| **Block 2 Total** | | | **3.5** |

---

## Block 3: Failure Attribution Analysis

### 3.1 Setup

- **Dataset:** MOT17-train (7 sequences with GT annotations)
- **Tracker:** AuditTrack-Full with full logging enabled
- **GT format:** Standard MOT annotations with visibility flags

### 3.2 Error Detection

Using TrackEval, identify all tracking errors:
- **ID Switches (IDSW):** frames where a tracked identity changes its GT assignment
- **Track Fragmentations (Frag):** frames where a GT object loses its tracked identity
- **False Positives (FP):** tracked objects with no corresponding GT
- **False Negatives (FN):** GT objects with no corresponding tracked object

### 3.3 Failure Taxonomy (11 Categories from XAI_MECHANISM)

#### ID Switch Categories (4)

| Category | Diagnostic Criterion |
|----------|---------------------|
| `appearance_ambiguity` | Two tracks have ReID cosine distance < 0.15 at the switch frame |
| `track_crossing` | IoU between two involved GT boxes > 0.2 within a 5-frame window |
| `detector_noise` | Matched detection IoU with GT < 0.5 (noisy bbox caused wrong assignment) |
| `threshold_mismatch` | Decision margin < 0.05 AND correct assignment was second-best |

#### Track Loss Categories (4)

| Category | Diagnostic Criterion |
|----------|---------------------|
| `detection_miss` | GT object present but no detection with IoU > 0.3 at the loss frame |
| `prolonged_occlusion` | GT object occluded (>50% area hidden) for > max_age consecutive frames |
| `scene_exit` | GT box center within 20px of frame boundary at loss frame |
| `confidence_drop` | Detection exists but confidence < tau_high; correct match would have been Stage 1 |

#### False Positive Categories (3)

| Category | Diagnostic Criterion |
|----------|---------------------|
| `detector_hallucination` | No GT box within IoU > 0.3 of the false-positive detection |
| `double_detection` | Another detection already matched the same GT box |
| `background_confusion` | Detection overlaps a distractor annotation (crowd / static object) |

### 3.4 Classification Algorithm

```python
def classify_error(error, gt_annotations, detections, audit_log):
    frame = error.frame

    # Determine error type
    if error.type == "IDSW":
        return classify_idsw(error, gt_annotations, detections, audit_log)
    elif error.type == "FRAG" or error.type == "FN":
        return classify_track_loss(error, gt_annotations, detections, audit_log)
    elif error.type == "FP":
        return classify_false_positive(error, gt_annotations, detections)

def classify_idsw(error, gt, dets, audit):
    frame = error.frame
    # Priority: detector_noise > threshold_mismatch > appearance_ambiguity > track_crossing
    matched_det = best_iou_detection(frame, error.gt_id, dets)
    if matched_det is not None and matched_det.iou < 0.5:
        return "detector_noise"
    margin = audit.get_margin(error.track_id, frame)
    if margin < 0.05 and correct_assignment_is_second_best(audit, frame):
        return "threshold_mismatch"
    if appearance_ambiguity(error, audit, threshold=0.15):
        return "appearance_ambiguity"
    return "track_crossing"  # default for IDSW

def classify_track_loss(error, gt, dets, audit):
    frame = error.frame
    # Priority: detection_miss > confidence_drop > prolonged_occlusion > scene_exit
    if not any_detection_near_gt(frame, error.gt_id, dets, iou_thresh=0.3):
        return "detection_miss"
    det = best_iou_detection(frame, error.gt_id, dets)
    if det is not None and det.confidence < 0.6:  # tau_high
        return "confidence_drop"
    if occlusion_ratio(error.gt_id, frame, gt) > 0.5:
        return "prolonged_occlusion"
    if near_frame_boundary(gt_box(error.gt_id, frame), margin=20):
        return "scene_exit"
    return "detection_miss"  # fallback

def classify_false_positive(error, gt, dets):
    frame = error.frame
    if not any_gt_near_detection(frame, error.det_bbox, gt, iou_thresh=0.3):
        return "detector_hallucination"
    if gt_already_matched(frame, error.det_bbox, gt):
        return "double_detection"
    return "background_confusion"
```

### 3.5 Analysis Outputs

1. **Failure type distribution (Table 3):** Per-sequence and aggregate counts/percentages for all 11 categories
2. **Density correlation:** Scatter plot of objects/frame vs IDSW rate per sequence
3. **Occlusion correlation:** Track fragmentation rate vs mean GT visibility per sequence
4. **Per-sequence heatmap:** 7 sequences x 11 failure categories, color-coded by percentage
5. **Failure type pie chart:** Aggregate distribution across all MOT17-train sequences

### 3.6 Validation

- **Cause-prediction logistic regression:** Binary features (one per failure category) predict IDSW events
- Cross-validated (5-fold) on MOT17-train
- **Target:** AUC > 0.65
- If AUC < 0.65: failure categories lack predictive value; revise thresholds

### 3.7 Scripts

```bash
# Step 1: Run AuditTrack with GT analysis
python run_tracker.py \
  --tracker audittrack_full \
  --config configs/audittrack_full.yaml \
  --dataset mot17-train \
  --logging full \
  --gt_analysis enabled \
  --output results/failure_analysis/mot17train/

# Step 2: Detect errors using TrackEval
python failure_analysis/detect_errors.py \
  --predictions results/failure_analysis/mot17train/tracking/ \
  --gt data/mot17/train/gt/ \
  --output results/failure_analysis/errors.csv

# Step 3: Classify errors
python failure_analysis/classify_errors.py \
  --errors results/failure_analysis/errors.csv \
  --audit_logs results/failure_analysis/mot17train/audit_logs/ \
  --gt data/mot17/train/gt/ \
  --detections results/failure_analysis/mot17train/detections/ \
  --output results/failure_analysis/classified_errors.csv

# Step 4: Aggregate and visualize
python failure_analysis/aggregate.py \
  --classified_errors results/failure_analysis/classified_errors.csv \
  --output tables/table3_failure_distribution.json \
  --figures figures/failure_pie_chart.pdf figures/failure_heatmap.pdf

# Step 5: Cause-prediction validation
python failure_analysis/cause_prediction_auc.py \
  --classified_errors results/failure_analysis/classified_errors.csv \
  --output tables/cause_prediction_auc.json
```

### 3.8 GPU-Hours Estimate

| Task | GPU | Hours | Total GPU-hours |
|------|-----|-------|----------------|
| AuditTrack run on MOT17-train | A100 | 0.5h | 0.5 |
| Error detection + classification | CPU | 1h | 0 |
| Aggregation + visualization | CPU | 0.5h | 0 |
| Cause-prediction validation | CPU | 0.5h | 0 |
| **Block 3 Total** | | | **0.5** |

---

## Block 4: Edge Deployment Benchmarking

### 4.1 Devices

| Device | GPU | Memory | Power Modes | Purpose |
|--------|-----|--------|-------------|---------|
| Jetson Orin Nano | Ampere (1024 CUDA cores) | 8 GB unified | 7W, 15W | Primary edge target |
| A100 (40GB) | Ampere (6912 CUDA cores) | 40 GB HBM2e | N/A | Server reference |

### 4.2 Metrics

| Metric | Unit | Measurement method |
|--------|------|-------------------|
| FPS (mean) | frames/sec | Total frames / total wall-clock time |
| FPS (p50) | frames/sec | Median per-frame FPS |
| FPS (p95) | frames/sec | 5th percentile per-frame FPS |
| FPS (p99) | frames/sec | 1st percentile per-frame FPS |
| Latency breakdown | ms | Per-component timing (detection, KF predict, cost matrix, Hungarian, KF update, logging) |
| Memory (peak RSS) | MB | Peak resident set size via /proc or tegrastats |
| Memory (peak GPU) | MB | Peak GPU memory via nvidia-smi or tegrastats |
| Power (mean) | W | Average power draw via tegrastats (Jetson) |
| Power (peak) | W | Peak power draw via tegrastats (Jetson) |

### 4.3 Configurations Tested

| Config | Device | Detector | Precision | Appearance | Logging | Label |
|--------|--------|----------|-----------|------------|---------|-------|
| A | Orin Nano (15W) | YOLOv11-s | INT8 | Off | Compact | Edge-standard |
| B | Orin Nano (15W) | YOLOv11-s | INT8 | Off | Off | Edge-nolog |
| C | Orin Nano (7W) | YOLOv11-s | INT8 | Off | Compact | Edge-lowpower |
| D | Orin Nano (15W) | YOLOv11-s | INT8 | Off | Full | Edge-fulllog |
| E | A100 | YOLOv11-m | FP16 | On | Full | Server-full |
| F | A100 | YOLOv11-m | FP16 | Off | Full | Server-noreID |
| G | A100 | YOLOv11-m | FP16 | On | Off | Server-nolog |

### 4.4 Measurement Protocol

```
1. Warm-up: run 100 frames (discarded, not timed)
2. Timed run: 1000 frames with per-frame timing
   - cuda.synchronize() before and after each component
   - Record per-component latency in microseconds
3. Thermal run: 10 minutes continuous on Jetson
   - Sample FPS every 10 seconds
   - Log GPU temperature via tegrastats every 1 second
   - Report sustained FPS (last 5 minutes) and any throttling events
4. Repeat: all measurements averaged over 3 independent runs
```

**Dataset for benchmarking:** MOT17-02 (600 frames, medium density ~30 objects/frame)

### 4.5 Scripts

```bash
# Jetson Orin Nano benchmarks
for CONFIG in edge_standard edge_nolog edge_lowpower edge_fulllog; do
  python benchmark/run_benchmark.py \
    --config configs/benchmark_${CONFIG}.yaml \
    --dataset data/mot17/test/MOT17-02/ \
    --warmup 100 \
    --frames 1000 \
    --runs 3 \
    --tegrastats enabled \
    --output results/benchmark/${CONFIG}/

  # 10-minute thermal test
  python benchmark/thermal_test.py \
    --config configs/benchmark_${CONFIG}.yaml \
    --dataset data/mot17/test/MOT17-02/ \
    --duration_minutes 10 \
    --sample_interval_sec 10 \
    --tegrastats enabled \
    --output results/benchmark/${CONFIG}/thermal/
done

# A100 benchmarks
for CONFIG in server_full server_noreid server_nolog; do
  python benchmark/run_benchmark.py \
    --config configs/benchmark_${CONFIG}.yaml \
    --dataset data/mot17/test/MOT17-02/ \
    --warmup 100 \
    --frames 1000 \
    --runs 3 \
    --output results/benchmark/${CONFIG}/
done

# Aggregate
python benchmark/aggregate_benchmarks.py \
  --results_dir results/benchmark/ \
  --output tables/table4_deployment.json
```

### 4.6 Inputs and Outputs

**Inputs:**
- MOT17-02 frames (600 frames, looped for thermal test)
- TensorRT INT8 engine for YOLOv11-s (calibrated with 500 images)
- FP16 model for YOLOv11-m

**Outputs:**
- `results/benchmark/<config>/timing.json` -- per-frame timing data
- `results/benchmark/<config>/thermal/` -- thermal curve data
- `tables/table4_deployment.json` -- aggregated deployment metrics
- Table 4 in paper: 7 configs x deployment metrics

### 4.7 GPU-Hours Estimate

| Task | Device | Hours | Total |
|------|--------|-------|-------|
| Jetson benchmarks (4 configs x 3 runs x 1000 frames) | Orin Nano | 4h | 4h (Jetson) |
| Jetson thermal tests (4 configs x 10 min) | Orin Nano | 1h | 1h (Jetson) |
| A100 benchmarks (3 configs x 3 runs x 1000 frames) | A100 | 1h | 1 GPU-hour |
| **Block 4 Total** | | | **1 GPU-hour + 5h Jetson** |

---

## Block 5: System Ablations

### 5.1 Ablation A: Appearance Head ON vs OFF

| Config | w_iou | w_app | w_conf | Appearance |
|--------|-------|-------|--------|------------|
| A-ON | 0.50 | 0.35 | 0.15 | Enabled |
| A-OFF | 0.85 | 0.00 | 0.15 | Disabled |

**Dataset:** MOT17-test, DanceTrack-test
**Metrics:** HOTA, AssA, IDSW, FPS
**Hypothesis:** Appearance head improves AssA on DanceTrack (high appearance similarity) but has minimal effect on MOT17

### 5.2 Ablation B: Logging Level

| Config | Logging | Expected overhead |
|--------|---------|------------------|
| B-FULL | Full | ~2-5ms/frame |
| B-COMPACT | Compact (top-3) | ~0.5-1ms/frame |
| B-OFF | Off | 0ms/frame |

**Dataset:** MOT17-test (single seed)
**Metrics:** FPS, HOTA (should be identical across logging levels)
**Hypothesis:** Logging does not affect tracking accuracy; FPS impact < 5% for compact

### 5.3 Ablation C: Cost Weight Sweep

**w_iou sweep** (w_app adjusted proportionally, w_conf fixed at 0.15):

| w_iou | w_app | w_conf |
|-------|-------|--------|
| 0.30 | 0.55 | 0.15 |
| 0.40 | 0.45 | 0.15 |
| 0.50 | 0.35 | 0.15 |
| 0.60 | 0.25 | 0.15 |
| 0.70 | 0.15 | 0.15 |
| 0.85 | 0.00 | 0.15 |

**Dataset:** MOT17-val (using half-train as val proxy), DanceTrack-val
**Metrics:** HOTA, AssA, IDSW
**Hypothesis:** Higher w_app benefits DanceTrack; higher w_iou benefits MOT17

### 5.4 Ablation D: Confidence Threshold Sweep

| tau_high | tau_low |
|----------|---------|
| 0.4 | 0.05 |
| 0.5 | 0.1 |
| 0.6 | 0.1 |
| 0.7 | 0.1 |
| 0.8 | 0.2 |

**Dataset:** MOT17-val, MOT20-val
**Metrics:** HOTA, MOTA, FP, FN
**Hypothesis:** Lower tau_high captures more objects (fewer FN) but increases FP; MOT20 (dense) benefits from lower thresholds

### 5.5 Ablation E: Kalman Filter Noise Parameters

| Config | Q scale | R scale |
|--------|---------|---------|
| E-1 | 0.5x | 1.0x |
| E-2 | 1.0x | 1.0x (default) |
| E-3 | 2.0x | 1.0x |
| E-4 | 1.0x | 0.5x |
| E-5 | 1.0x | 2.0x |

(Q scale and R scale relative to default SORT values)

**Dataset:** MOT17-val
**Metrics:** HOTA, IDSW, Frag
**Hypothesis:** Higher Q (more process noise) tolerates faster motion but increases jitter; lower R trusts detections more

### 5.6 Scripts

```bash
# Ablation A: Appearance
for DATASET in mot17-test dancetrack-test; do
  for APP in on off; do
    python run_tracker.py \
      --tracker audittrack_full \
      --config configs/ablation_appearance_${APP}.yaml \
      --dataset $DATASET \
      --output results/ablations/appearance_${APP}/${DATASET}/
  done
done

# Ablation B: Logging
for LEVEL in full compact off; do
  python run_tracker.py \
    --tracker audittrack_full \
    --config configs/ablation_logging_${LEVEL}.yaml \
    --dataset mot17-test \
    --output results/ablations/logging_${LEVEL}/mot17-test/
done

# Ablation C: Cost weights
for WIOU in 0.30 0.40 0.50 0.60 0.70 0.85; do
  python run_tracker.py \
    --tracker audittrack_full \
    --w_iou $WIOU \
    --dataset mot17-val dancetrack-val \
    --output results/ablations/cost_weights/wiou_${WIOU}/
done

# Ablation D: Confidence thresholds
for TAU in "0.4_0.05" "0.5_0.1" "0.6_0.1" "0.7_0.1" "0.8_0.2"; do
  TAU_HIGH=$(echo $TAU | cut -d_ -f1)
  TAU_LOW=$(echo $TAU | cut -d_ -f2)
  python run_tracker.py \
    --tracker audittrack_full \
    --tau_high $TAU_HIGH --tau_low $TAU_LOW \
    --dataset mot17-val mot20-val \
    --output results/ablations/thresholds/tau_${TAU}/
done

# Ablation E: KF noise
for Q_SCALE in 0.5 1.0 2.0; do
  for R_SCALE in 0.5 1.0 2.0; do
    python run_tracker.py \
      --tracker audittrack_full \
      --q_scale $Q_SCALE --r_scale $R_SCALE \
      --dataset mot17-val \
      --output results/ablations/kf_noise/q${Q_SCALE}_r${R_SCALE}/
  done
done

# Aggregate all ablations
python ablations/aggregate_ablations.py \
  --results_dir results/ablations/ \
  --output tables/table5_ablations.json
```

### 5.7 GPU-Hours Estimate

| Ablation | Runs | GPU-hours |
|----------|------|-----------|
| A: Appearance (2 configs x 2 datasets) | 4 | 1.0 |
| B: Logging (3 configs x 1 dataset) | 3 | 0.5 |
| C: Cost weights (6 configs x 2 datasets) | 12 | 2.0 |
| D: Thresholds (5 configs x 2 datasets) | 10 | 1.5 |
| E: KF noise (9 configs x 1 dataset) | 9 | 1.5 |
| **Block 5 Total** | | **6.5** |

---

## Summary

| Block | Description | Key Output | GPU-Hours |
|-------|------------|-----------|-----------|
| 1 | Tracking Performance | Table 1 (5x4x7) | 25.5 |
| 2 | XAI Evaluation | Table 2 (4x4) | 3.5 |
| 3 | Failure Attribution | Table 3 + figures | 0.5 |
| 4 | Edge Deployment | Table 4 (7 configs) | 1 + 5h Jetson |
| 5 | System Ablations | Table 5 | 6.5 |
| **Total** | | | **37 GPU-hours + 5h Jetson** |

---

*End of experiment pipeline specification.*
