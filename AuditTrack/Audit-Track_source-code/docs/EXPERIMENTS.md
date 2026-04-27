# AuditTrack Experiment Guide

This guide explains how to run all experiment blocks for the AuditTrack paper.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Cross-Tracker Audit Experiment (Block 1)](#2-cross-tracker-audit-experiment-block-1)
3. [XAI Evaluation (Block 2)](#3-xai-evaluation-block-2)
4. [Failure Attribution Analysis (Block 3)](#4-failure-attribution-analysis-block-3)
5. [Overhead Benchmarking (Block 4)](#5-overhead-benchmarking-block-4)
6. [System Ablations (Block 5)](#6-system-ablations-block-5)
7. [Expected Outputs](#7-expected-outputs)

---

## 1. Prerequisites

Before running experiments:

1. **Install AuditTrack**: `pip install -e ".[dev,tracker,gpu]"`
2. **Download datasets**: See `docs/DATASET_SETUP.md`
3. **Cache detections**: Run `scripts/export_detections.py` for all datasets
4. **Cache ReID features**: Run `scripts/export_reid_features.py` for all datasets
5. **Verify setup**: Run `pytest` to ensure all unit tests pass

### Compute Requirements

| Block | GPU Hours (A100) | Notes |
|-------|-----------------|-------|
| Block 1: Tracking Performance | ~25.5 | 7 trackers x 3 datasets x 3 seeds |
| Block 2: XAI Evaluation | ~3.5 | Ablation + consistency + completeness |
| Block 3: Failure Attribution | ~0.5 | MOT17-train only |
| Block 4: Edge Deployment | ~1 + 5h Jetson | 7 configurations |
| Block 5: System Ablations | ~6.5 | Multiple sweeps |
| **Total** | **~37 + 5h Jetson** | |

---

## 2. Cross-Tracker Audit Experiment (Block 1)

This is the primary experiment: run all 7 SORT-family trackers with AuditTrack on MOT17, MOT20, and DanceTrack, then compare their audit profiles.

### Step 1: Run Individual Tracker Audits

```bash
# Run each tracker on each dataset
for TRACKER in sort deepsort bytetrack ocsort botsort strongsort deep_ocsort; do
    for DATASET in MOT17 MOT20 dancetrack; do
        python scripts/run_audit.py \
            --tracker $TRACKER \
            --config configs/weighting.yaml \
            --data_root /path/to/data/ \
            --dataset $DATASET \
            --log_level full \
            --output outputs/audit_logs/$TRACKER/$DATASET/
    done
done
```

### Step 2: Evaluate with TrackEval

```bash
# Compute HOTA, MOTA, IDF1 for each tracker
for TRACKER in sort deepsort bytetrack ocsort botsort strongsort deep_ocsort; do
    python -m trackeval \
        --TRACKERS_TO_EVAL $TRACKER \
        --METRICS HOTA CLEAR Identity \
        --GT_FOLDER /path/to/data/MOT17/train/ \
        --TRACKERS_FOLDER outputs/tracking_results/$TRACKER/
done
```

### Step 3: Cross-Tracker Comparison

```bash
python scripts/compare_trackers.py \
    --audit_logs outputs/audit_logs/sort/ \
                 outputs/audit_logs/deepsort/ \
                 outputs/audit_logs/bytetrack/ \
                 outputs/audit_logs/ocsort/ \
                 outputs/audit_logs/botsort/ \
                 outputs/audit_logs/strongsort/ \
                 outputs/audit_logs/deep_ocsort/ \
    --metrics outputs/trackeval_results/ \
    --output outputs/cross_tracker_comparison.json
```

### Expected Outputs

- `outputs/audit_logs/{tracker}/{dataset}/{sequence}/audit_full_*.jsonl` -- Per-sequence audit logs
- `outputs/cross_tracker_comparison.json` -- Cross-tracker comparison data
- `outputs/figures/failure_profiles.png` -- Failure distribution bar chart
- `outputs/figures/margin_distributions.png` -- Decision margin violin plot

---

## 3. XAI Evaluation (Block 2)

Three evaluation metrics for the quality of AuditTrack's explanations.

### 3.1 Ablation Faithfulness

Tests whether zeroing the dominant cost component actually changes the assignment.

```bash
python scripts/xai_eval/ablation_faithfulness.py \
    --audit_logs outputs/audit_logs/ \
    --data_root /path/to/data/ \
    --output outputs/xai/ablation/

# Target: ablation rate > 0.60
```

### 3.2 Consistency Test

Checks that explanations are deterministic across multiple runs with the same input.

```bash
# Run 3 times with same seed
for RUN in 1 2 3; do
    python scripts/run_audit.py \
        --tracker sort \
        --data_root /path/to/data/ \
        --dataset MOT17 \
        --output outputs/xai/consistency/run$RUN/
done

python scripts/xai_eval/consistency_test.py \
    --audit_logs outputs/xai/consistency/run1/ \
                 outputs/xai/consistency/run2/ \
                 outputs/xai/consistency/run3/ \
    --output outputs/xai/consistency_report.json

# Target: Jaccard similarity = 1.0 (deterministic trackers)
```

### 3.3 Completeness Test

Checks that the dominant component accounts for a majority of the final cost.

```bash
python scripts/xai_eval/completeness_test.py \
    --audit_logs outputs/audit_logs/ \
    --output outputs/xai/completeness_report.json

# Target: fraction with dominant_fraction > 0.50 should be > 0.70
```

### Expected Outputs

- `outputs/xai/ablation/ablation_results.json` -- Per-tracker ablation rates
- `outputs/xai/consistency_report.json` -- Consistency scores
- `outputs/xai/completeness_report.json` -- Completeness statistics

---

## 4. Failure Attribution Analysis (Block 3)

### Step 1: Detect Errors

```bash
python scripts/failure_analysis/detect_errors.py \
    --tracker sort deepsort bytetrack ocsort botsort strongsort deep_ocsort \
    --dataset MOT17 \
    --split train \
    --gt_folder /path/to/data/MOT17/train/ \
    --results_folder outputs/tracking_results/ \
    --output outputs/failure_analysis/errors.csv
```

### Step 2: Classify Errors

```bash
python scripts/failure_analysis/classify_errors.py \
    --errors outputs/failure_analysis/errors.csv \
    --audit_logs outputs/audit_logs/ \
    --gt_folder /path/to/data/MOT17/train/ \
    --output outputs/failure_analysis/classified_errors.csv
```

### Step 3: Aggregate and Visualize

```bash
python scripts/failure_analysis/aggregate.py \
    --records outputs/failure_analysis/classified_errors.csv \
    --output outputs/failure_analysis/report/ \
    --validate  # runs logistic regression AUROC validation
```

### Expected Outputs

- `outputs/failure_analysis/errors.csv` -- Raw error list from TrackEval
- `outputs/failure_analysis/classified_errors.csv` -- Errors with root-cause labels
- `outputs/failure_analysis/report/summary.json` -- Per-tracker failure distribution
- `outputs/failure_analysis/report/auroc.json` -- Cause-prediction AUROC (target > 0.65)
- `outputs/failure_analysis/report/failure_heatmap.png` -- Tracker vs. cause heatmap

---

## 5. Overhead Benchmarking (Block 4)

### Desktop/Server Benchmark

```bash
python scripts/benchmark/run_benchmark.py \
    --tracker sort deepsort bytetrack ocsort botsort strongsort deep_ocsort \
    --dataset MOT17 \
    --sequence MOT17-02 \
    --log_levels full compact summary off \
    --repeats 3 \
    --output outputs/benchmark/desktop/

# Expected: < 5% FPS reduction at COMPACT level
```

### Edge Deployment Benchmark (Jetson Orin)

```bash
# Run on Jetson Orin device
python scripts/benchmark/run_benchmark.py \
    --tracker sort bytetrack \
    --dataset MOT17 \
    --sequence MOT17-02 \
    --log_levels compact summary off \
    --repeats 3 \
    --output outputs/benchmark/jetson/
```

### Expected Outputs

- `outputs/benchmark/desktop/timing_results.json` -- Per-tracker, per-level FPS
- `outputs/benchmark/desktop/overhead_table.csv` -- Overhead percentage table
- `outputs/benchmark/jetson/timing_results.json` -- Edge device timings

---

## 6. System Ablations (Block 5)

### 6.1 Appearance ON/OFF

```bash
# Run DeepSORT with and without appearance features
python scripts/run_audit.py --tracker deepsort --dataset MOT17 \
    --appearance_enabled true --output outputs/ablations/appearance/on/

python scripts/run_audit.py --tracker deepsort --dataset MOT17 \
    --appearance_enabled false --output outputs/ablations/appearance/off/
```

### 6.2 Logging Level Impact

```bash
for LEVEL in full compact summary off; do
    python scripts/benchmark/run_benchmark.py \
        --tracker bytetrack --dataset MOT17 --sequence MOT17-02 \
        --log_levels $LEVEL --output outputs/ablations/log_level/$LEVEL/
done
```

### 6.3 Cost Weight Sweep

```bash
# Sweep IoU weight from 0.3 to 0.7 in steps of 0.1
for W_IOU in 0.3 0.4 0.5 0.6 0.7; do
    python scripts/run_audit.py --tracker deepsort --dataset MOT17 \
        --base_weight_iou $W_IOU \
        --output outputs/ablations/weight_sweep/iou_$W_IOU/
done
```

### 6.4 Confidence Threshold Sweep

```bash
for THRESH in 0.1 0.2 0.3 0.4 0.5 0.6; do
    python scripts/run_audit.py --tracker bytetrack --dataset MOT17 \
        --conf_threshold $THRESH \
        --output outputs/ablations/conf_sweep/thresh_$THRESH/
done
```

### Expected Outputs

- `outputs/ablations/appearance/` -- Comparative audit logs and metrics
- `outputs/ablations/log_level/` -- Timing data per level
- `outputs/ablations/weight_sweep/` -- Audit logs per weight configuration
- `outputs/ablations/conf_sweep/` -- Audit logs per threshold

---

## 7. Expected Outputs

### Summary of All Outputs

| Experiment | Output Files | Key Metric |
|-----------|-------------|-----------|
| Block 1: Cross-Tracker | `cross_tracker_comparison.json`, figures | Failure distribution |
| Block 2: XAI | `ablation_results.json`, `consistency_report.json`, `completeness_report.json` | Ablation rate > 0.60 |
| Block 3: Failure | `classified_errors.csv`, `auroc.json` | AUROC > 0.65 |
| Block 4: Overhead | `timing_results.json`, `overhead_table.csv` | Overhead < 5% |
| Block 5: Ablations | Per-configuration audit logs | Sensitivity analysis |

### Paper Tables and Figures

The following paper artifacts are produced from experiment outputs:

- **Table 1**: Tracking performance (HOTA, MOTA, IDF1) -- from Block 1
- **Table 2**: Failure attribution distribution -- from Block 3
- **Table 3**: XAI evaluation metrics -- from Block 2
- **Table 4**: Runtime overhead -- from Block 4
- **Table 5**: Ablation results -- from Block 5
- **Figure 1**: Framework overview (manually created)
- **Figure 2**: Failure profile heatmap -- from Block 3
- **Figure 3**: Decision margin distributions -- from Block 1
- **Figure 4**: Overhead vs. log level -- from Block 4
- **Figure 5**: Weight sensitivity analysis -- from Block 5
