# GTA_EDGE_PIPELINE: Complete Edge Deployment Pipeline Specification

**Document type:** Edge deployment pipeline (Jetson Orin Nano)
**Last updated:** 2026-04-21
**Applied fixes:** Edge model = YOLOv11-s, calibration = 500 images, server FP16, server FPS = 90-120

> All performance numbers are **targets to be validated on hardware**.
> No claim may appear in the paper without a corresponding measurement
> from the benchmark script (see GTA_BENCHMARK.md).

---

## 1. Model Export

### 1.1 Training

- **Model:** YOLOv11-s (class-agnostic single-class head)
- **Training data:** 4-source dataset (MOT17 + MOT20 + DanceTrack + BDD100K)
- **Epochs:** 80
- **Input resolution:** 640x640
- **Augmentation:** Standard Ultralytics mosaic, mixup, HSV jitter, horizontal flip
- **Output:** `yolov11s_mot4.pt`

### 1.2 ONNX Export

```bash
yolo export model=yolov11s_mot4.pt format=onnx \
    opset=17 simplify=True dynamic=True imgsz=640
```

- **Output:** `yolov11s_mot4.onnx`
- **Dynamic batch:** Enabled (batch dim is dynamic; spatial dims fixed at 640x640)
- **Opset:** 17 (required for TensorRT 8.6 compatibility)
- **Verification:** Run ONNX inference on 10 validation images, compare bbox outputs to PyTorch within atol=1e-4

### 1.3 TensorRT Optimization

#### FP16 Engine (Baseline Reference)

```bash
trtexec --onnx=yolov11s_mot4.onnx \
    --saveEngine=yolov11s_fp16.engine \
    --fp16 \
    --workspace=4096 \
    --minShapes=input:1x3x640x640 \
    --optShapes=input:1x3x640x640 \
    --maxShapes=input:4x3x640x640
```

- Purpose: Accuracy baseline for INT8 verification
- Expected engine size: ~25-30 MB

#### INT8 Engine (Primary Deployment)

```python
import tensorrt as trt

# Calibration dataset: 500 images from MOT17 training set
# Selection criteria: covers crowd scenes, low-light, occlusion, varied object scales
CALIBRATION_IMAGES = "data/calibration/mot17_500/"

builder = trt.Builder(logger)
config = builder.create_builder_config()
config.set_flag(trt.BuilderFlag.INT8)
config.set_flag(trt.BuilderFlag.FP16)  # fallback for sensitive layers

calibrator = trt.IInt8EntropyCalibrator2(
    batch_size=8,
    cache_file="yolov11s_int8_calib.cache",
    data_loader=CalibrationDataLoader(CALIBRATION_IMAGES, imgsz=640),
)
config.int8_calibrator = calibrator

engine = builder.build_serialized_network(network, config)
with open("yolov11s_int8.engine", "wb") as f:
    f.write(engine)
```

- **Calibration images:** 500 (from MOT17 train split, curated for diversity)
- **Calibrator:** IInt8EntropyCalibrator2 (entropy calibration)
- **Batch size during calibration:** 8
- **Expected engine size:** ~15 MB

### 1.4 Accuracy Verification

| Check | Criterion | Action if Failed |
|-------|-----------|------------------|
| INT8 mAP@50 vs FP16 mAP@50 | Within 1.5% | Re-calibrate with percentile calibrator or increase calibration images to 1000 |
| INT8 mAP@small vs FP16 mAP@small | Within 2.0% | Apply mixed-precision (keep head layers in FP16) |
| INT8 HOTA vs FP16 HOTA (tracking) | Within 1.5 points | Investigate per-layer sensitivity; apply selective FP16 |

Run verification on MOT17-02 val split before deploying.

---

## 2. Runtime Pipeline (Jetson Orin Nano)

```
Camera/Video Input
    |
    v
[Preprocess] Resize to 640x640 (letterbox, pad gray)
    |          Normalize (divide by 255.0)
    |          Convert to NCHW float32 tensor
    |          CUDA memcpy host-to-device
    |
    v
[TensorRT INT8 Inference] yolov11s_int8.engine
    |                      Batch size = 1 (online tracking)
    |
    v
[NMS] Confidence threshold > 0.1 (tau_low)
    |  IoU threshold > 0.45
    |  Rescale bboxes to original image coordinates
    |
    v
[KF Predict] For all active tracks:
    |          x_pred = F @ x
    |          P_pred = F @ P @ F.T + Q
    |
    v
[IoU Cost Matrix] C_iou[i,j] = 1 - IoU(predicted_bbox_i, detected_bbox_j)
    |               Gate: set INF if IoU < 0.01
    |
    v
[Hungarian Assignment]
    |  Stage 1: high-conf detections (conf >= 0.6), full cost
    |  Stage 2: low-conf detections (0.1 <= conf < 0.6), IoU-only
    |
    v
[KF Update] For each matched pair:
    |         Innovation, Kalman gain, state + covariance update
    |         Reset time_since_update, increment hits
    |
    v
[Compact Audit Log] Top-3 candidates per match
    |                 Decision type + margin for each assignment
    |                 Async I/O write (non-blocking)
    |
    v
[Output Tracks] track_id, bbox, confidence, state, age
```

### Edge-Specific Configuration

```yaml
detector:
  model: "yolov11s"
  precision: "int8"
  input_size: 640
  confidence_threshold_low: 0.1
  confidence_threshold_high: 0.6
  nms_iou: 0.45

appearance:
  enabled: false  # disabled on edge

cost_weights:
  iou: 1.0
  appearance: 0.0
  confidence: 0.0

logging:
  level: "compact"
  top_k: 3
  output_format: "jsonl"
  async_io: true

edge:
  tensorrt_engine: "models/yolov11s_int8.engine"
  power_mode: "15W"
```

---

## 3. Memory Budget

| Component | Estimated Size | Notes |
|-----------|:--------------:|-------|
| TensorRT INT8 engine | ~15 MB | Loaded once at startup |
| TensorRT execution context | ~50 MB | GPU workspace for inference |
| Input/output tensors | ~5 MB | 1x3x640x640 float32 + output buffers |
| KF state buffer | ~50 KB | 100 tracks x 500 bytes (state + covariance) |
| Cost matrix | ~40 KB | 100x100 x float32 |
| Detection buffer | ~20 KB | 200 detections x 100 bytes |
| Audit buffer | ~100 KB/frame | Compact mode, top-3 per match |
| NMS workspace | ~10 MB | GPU temporary buffers |
| **Total runtime** | **< 200 MB** | |
| System reserve | 7.8 GB | 8 GB total - 200 MB runtime = 7.8 GB for OS + I/O |

### Memory Safety Margins

- Peak RSS target: < 500 MB (includes Python interpreter, libraries)
- GPU memory target: < 300 MB (engine + context + tensors)
- If GPU memory exceeds 500 MB: investigate engine optimization flags, reduce workspace size

---

## 4. Latency Breakdown (Target)

| Component | Target (ms) | Notes |
|-----------|:-----------:|-------|
| Preprocess | 1-2 | CPU resize + normalize, CUDA memcpy H2D |
| TensorRT inference | 12-18 | INT8, 640x640, batch=1 |
| NMS | 0.5-1 | GPU-accelerated, ~100 candidates |
| KF predict | 0.1-0.3 | CPU, vectorized over active tracks |
| Cost matrix (IoU) | 0.2-0.5 | CPU/GPU, O(N_trk x N_det) |
| Hungarian assignment | 0.1-0.5 | CPU, scipy.optimize.linear_sum_assignment |
| KF update | 0.1-0.2 | CPU, vectorized over matched pairs |
| Audit log write | 0.1-0.3 | CPU, async I/O (non-blocking) |
| **Total** | **14-23** | **43-71 FPS** |

### Scaling by Scene Density

| Scene Density | N_trk | N_det | Expected Total (ms) | Expected FPS |
|---------------|:-----:|:-----:|:-------------------:|:------------:|
| Sparse (< 20) | 15 | 20 | 14-18 | 55-71 |
| Moderate (20-50) | 35 | 45 | 16-22 | 45-62 |
| Dense (50-100) | 70 | 90 | 18-25 | 40-55 |
| Very dense (100+) | 120 | 150 | 22-35 | 28-45 |

Note: Very dense scenes may fall below the 30 FPS real-time threshold. See contingency plan in Section 7.

---

## 5. Measurement Protocol

### 5.1 Environment

| Requirement | Value |
|-------------|-------|
| Platform | Jetson Orin Nano 8GB |
| JetPack | 6.0 |
| TensorRT | 8.6 |
| CUDA | 12.2 |
| cuDNN | 8.9 |
| Python | 3.10 |
| Power mode | MAXN (15W) |
| Clock mode | jetson_clocks (max fixed clocks) |

### 5.2 Timing Protocol

1. **Warm-up:** 100 frames, discarded (allows TensorRT context warm-up and CUDA JIT)
2. **Measurement:** 1000 frames from MOT17-02 (moderate density, 30-50 objects)
3. **Synchronization:** `torch.cuda.synchronize()` before and after each frame
4. **Timer:** `time.perf_counter_ns()` (nanosecond resolution)
5. **Trials:** 3 independent runs; report mean +/- std across runs
6. **Report:** mean, std, p50, p95, p99 latency per frame

### 5.3 Power Measurement

```bash
# Set power mode
sudo nvpmodel -m 0  # 15W MAXN
sudo jetson_clocks

# Log power during benchmark
tegrastats --interval 1000 --logfile power_log.txt &
```

- Sample rate: 1 Hz (tegrastats @ 1000 ms interval)
- Report: average power (W), peak power (W), energy per frame (mJ)
- Parse VDD_IN from tegrastats output for total board power

### 5.4 Thermal Stability

- **Duration:** 10-minute continuous inference run
- **Logging:** tegrastats @ 1 Hz throughout
- **Report:**
  - Start junction temperature
  - Max junction temperature
  - Throttle events: count instances where GPU clock dropped below max
  - Steady-state FPS: mean FPS over last 2 minutes vs first 2 minutes
  - If thermal throttle causes > 10% FPS drop: report as a limitation

### 5.5 With vs Without Audit Logging

Run the full 1000-frame benchmark twice:

| Run | Audit Setting | Expected Overhead |
|-----|---------------|-------------------|
| A | `--audit-log=compact` (top-3) | < 1% FPS reduction |
| B | `--audit-log=none` | Baseline |

- Report: FPS_A, FPS_B, delta = (FPS_B - FPS_A) / FPS_B * 100
- If delta > 2%: profile the logging path and optimize (batched writes, binary format)

---

## 6. Server Reference (A100)

For comparison, the full server pipeline:

| Aspect | Server (A100) |
|--------|---------------|
| Detector | YOLOv11-m, FP16, TensorRT |
| Appearance | Enabled (128-d embedding) |
| Association | IoU + Appearance + Confidence weighted cost |
| Audit log | Full (all pairwise costs, margins, dominant factors) |
| Throughput | 90-120 FPS @ 1080p |
| Latency (p50) | 8-11 ms |
| Memory | ~6 GB |
| HOTA | Baseline (100% reference) |

---

## 7. Contingency Plan

### If Measured FPS < 30 on Orin Nano

| Measured FPS | Action |
|:------------:|--------|
| 25-29 | Frame as "near-real-time" (sufficient for 25 FPS cameras); explore input resolution 576x576 |
| 20-24 | Reduce input resolution to 480x480; re-measure; if still < 30, add frame-skip (detect every 2nd frame, KF predict on skipped) |
| < 20 | Switch to YOLOv11-n INT8; accept additional HOTA drop; report as batch/offline mode |

### If INT8 HOTA Drop > 1.5 Points

1. Run detection-only mAP comparison (FP16 vs INT8) to isolate source
2. If mAP drop > 1.5%: re-calibrate with percentile calibrator (IInt8MinMaxCalibrator)
3. If still exceeds threshold: apply mixed-precision (keep detection head in FP16)
4. If still exceeds: increase calibration set to 1000 images with more diverse scenes

---

## 8. Deployment Script

```bash
#!/bin/bash
# deploy_edge.sh - AuditTrack Edge Deployment for Jetson Orin Nano
set -euo pipefail

echo "=== AuditTrack Edge Deployment ==="

# 1. Verify platform
PLATFORM=$(cat /proc/device-tree/model 2>/dev/null || echo "unknown")
echo "Platform: $PLATFORM"

# 2. Set power mode
sudo nvpmodel -m 0
sudo jetson_clocks
echo "Power mode: MAXN (15W)"

# 3. Check TensorRT version
TENSORRT_VERSION=$(dpkg -l | grep tensorrt | head -1 | awk '{print $3}')
echo "TensorRT: $TENSORRT_VERSION"

# 4. Build INT8 engine if not cached
ENGINE="models/yolov11s_int8.engine"
if [ ! -f "$ENGINE" ]; then
    echo "Building TensorRT INT8 engine (500 calibration images)..."
    python tools/build_engine.py \
        --onnx models/yolov11s_mot4.onnx \
        --precision int8 \
        --calib-data data/calibration/mot17_500/ \
        --calib-batch-size 8 \
        --output "$ENGINE"
fi
echo "Engine SHA256: $(sha256sum $ENGINE | awk '{print $1}')"

# 5. Verify INT8 accuracy
echo "Verifying INT8 accuracy against FP16 baseline..."
python tools/verify_quantization.py \
    --engine-int8 "$ENGINE" \
    --engine-fp16 models/yolov11s_fp16.engine \
    --val-data data/MOT17/train/MOT17-02-SDP/ \
    --max-gap 1.5

# 6. Run benchmark with compact audit logging
echo "Benchmark: 100 warmup + 1000 timed frames, compact logging..."
python tools/benchmark_edge.py \
    --engine "$ENGINE" \
    --sequence data/MOT17/test/MOT17-02-SDP/ \
    --warmup 100 --frames 1000 \
    --audit-log compact \
    --output results/edge_benchmark_compact.json

# 7. Run benchmark without audit logging
python tools/benchmark_edge.py \
    --engine "$ENGINE" \
    --sequence data/MOT17/test/MOT17-02-SDP/ \
    --warmup 100 --frames 1000 \
    --audit-log none \
    --output results/edge_benchmark_nolog.json

# 8. Thermal stability test (10 min)
echo "Running 10-minute thermal stability test..."
tegrastats --interval 1000 --logfile results/thermal_log.txt &
TEGRA_PID=$!
timeout 600 python tools/benchmark_edge.py \
    --engine "$ENGINE" \
    --sequence data/MOT17/test/MOT17-02-SDP/ \
    --warmup 0 --frames 999999 \
    --audit-log compact \
    --output results/edge_thermal.json || true
kill $TEGRA_PID 2>/dev/null || true

echo "=== Deployment complete. Results in results/ ==="
```

---

## 9. Reproducibility Checklist

Every edge deployment result must be accompanied by:

```yaml
reproducibility:
  hardware:
    platform: "Jetson Orin Nano 8GB"
    jetpack_version: "6.0"
    l4t_version: "36.3.0"
    tensorrt_version: "8.6.1"
    cuda_version: "12.2"
    cudnn_version: "8.9.4"

  software:
    python_version: "3.10.12"
    pip_freeze_hash: "sha256:<computed>"
    torch_version: "2.1.0"
    ultralytics_version: "8.1.0"

  model:
    architecture: "YOLOv11-s"
    training_data: "MOT17+MOT20+DanceTrack+BDD100K"
    training_epochs: 80
    weights_file: "yolov11s_int8.engine"
    weights_sha256: "sha256:<computed>"
    source_onnx_sha256: "sha256:<computed>"
    source_pt_sha256: "sha256:<computed>"

  calibration:
    num_images: 500
    image_source: "MOT17 train split"
    image_list: "data/calibration/file_list.txt"
    image_list_sha256: "sha256:<computed>"
    calibrator: "IInt8EntropyCalibrator2"
    batch_size: 8

  benchmark:
    script: "tools/benchmark_edge.py"
    script_sha256: "sha256:<computed>"
    sequence: "MOT17-02-SDP"
    num_warmup_frames: 100
    num_timed_frames: 1000
    num_trials: 3
    power_mode: "MAXN (15W)"
    expected_fps: "43-71"
    tolerance: "+-5%"
```

---

*End of edge pipeline specification.*
