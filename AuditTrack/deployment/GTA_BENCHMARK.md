# GTA_BENCHMARK: Edge Benchmarking Protocol

**Document type:** Reproducible benchmarking protocol for AuditTrack edge deployment
**Last updated:** 2026-04-21
**Applied fixes:** Edge model = YOLOv11-s, calibration = 500 images, server FP16, server FPS = 90-120

---

## 1. Configurations to Test

| Config | Detector | Precision | Appearance | Logging | Device | Target FPS |
|--------|----------|-----------|------------|---------|--------|:----------:|
| Full-Server | YOLOv11-m | FP16 | ON (128-d) | Full | A100 80GB | 90-120 |
| Edge-Full | YOLOv11-s | INT8 | OFF | Compact (top-3) | Orin Nano 8GB | 43-71 |
| Edge-Minimal | YOLOv11-s | INT8 | OFF | OFF | Orin Nano 8GB | 45-75 |
| Edge-Appearance | YOLOv11-s | INT8 | ON (128-d) | Compact (top-3) | Orin Nano 8GB | 25-40 |

### Configuration Details

#### Full-Server (A100)
```yaml
detector:
  model: yolov11m
  precision: fp16
  engine: yolov11m_fp16.engine
appearance:
  enabled: true
  dim: 128
cost_weights:
  iou: 0.50
  appearance: 0.35
  confidence: 0.15
logging:
  level: full
```

#### Edge-Full (Orin Nano, primary)
```yaml
detector:
  model: yolov11s
  precision: int8
  engine: yolov11s_int8.engine
  calibration_images: 500
appearance:
  enabled: false
cost_weights:
  iou: 1.0
  appearance: 0.0
  confidence: 0.0
logging:
  level: compact
  top_k: 3
```

#### Edge-Minimal (Orin Nano, no logging)
```yaml
detector:
  model: yolov11s
  precision: int8
  engine: yolov11s_int8.engine
appearance:
  enabled: false
cost_weights:
  iou: 1.0
  appearance: 0.0
  confidence: 0.0
logging:
  level: "off"
```

#### Edge-Appearance (Orin Nano, with ReID)
```yaml
detector:
  model: yolov11s
  precision: int8
  engine: yolov11s_int8.engine
appearance:
  enabled: true
  dim: 128
  crop_size: [128, 256]
cost_weights:
  iou: 0.50
  appearance: 0.35
  confidence: 0.15
logging:
  level: compact
  top_k: 3
```

---

## 2. Benchmark Sequences

| Sequence | Density Category | Approx Objects | Frames | Resolution | Purpose |
|----------|:----------------:|:--------------:|:------:|:----------:|---------|
| MOT17-02 | Moderate | 30-50 | 600 | 1920x1080 | Primary benchmark (moderate crowd) |
| MOT17-09 | Sparse | 10-20 | 525 | 1920x1080 | Best-case FPS (low association cost) |
| MOT17-05 | Dense | 50-80 | 837 | 640x480 | Stress test for association overhead |
| MOT20-01 | Extreme | 100+ | 429 | 1920x1080 | Worst-case FPS (Hungarian scaling) |

### Sequence Selection Rationale

- **MOT17-02:** Standard moderate-density scene. Representative of typical surveillance deployment. Primary comparison point.
- **MOT17-09:** Low-density indoor scene. Shows upper bound of FPS when association overhead is minimal.
- **MOT17-05:** Dense outdoor scene with frequent occlusions. Stresses the IoU-only association and Hungarian solver.
- **MOT20-01:** Extreme density (100+ pedestrians). Tests whether the pipeline degrades gracefully or hits a wall.

---

## 3. Measurement Protocol

### 3.1 Pre-benchmark Setup

```bash
# Orin Nano
sudo nvpmodel -m 0        # MAXN 15W mode
sudo jetson_clocks         # Lock clocks at max frequency
sleep 30                   # Allow thermal equilibrium

# A100 (server)
nvidia-smi -pm 1           # Persistence mode
nvidia-smi -pl 300          # Set power limit to TDP
```

### 3.2 Per-configuration Procedure

For each (config, sequence) pair:

1. **Load model:** Initialize TensorRT engine / PyTorch model
2. **Warm-up:** Process 100 frames, discard all timing data
3. **Timed run:** Process 1000 frames (or full sequence if < 1000 frames, loop if needed)
   - `torch.cuda.synchronize()` before and after each frame
   - Record per-frame latency via `time.perf_counter_ns()`
   - Record per-component latency breakdown (preprocess, inference, NMS, KF predict, cost matrix, Hungarian, KF update, logging)
4. **Repeat:** 3 independent runs per (config, sequence) pair
5. **Aggregate:** Report mean +/- std across 3 runs

### 3.3 Metrics to Collect

| Metric | Unit | Aggregation |
|--------|------|-------------|
| Total latency | ms | mean, std, p50, p95, p99 |
| Per-component latency | ms | mean per component |
| FPS | frames/sec | mean +/- std |
| Peak RSS memory | MB | max across run |
| Peak GPU memory | MB | max across run |
| Power draw | W | mean, peak (from tegrastats) |
| Energy per frame | mJ | mean_power / FPS * 1000 |
| HOTA | - | single value per (config, sequence) |
| DetA | - | detection accuracy sub-metric |
| AssA | - | association accuracy sub-metric |
| MOTA | - | for legacy comparison |
| IDF1 | - | for legacy comparison |

---

## 4. Report Template

### 4.1 Per-configuration Summary Table

For each configuration, report across all sequences:

```
Configuration: [Edge-Full / Edge-Minimal / Edge-Appearance / Full-Server]
Device: [Orin Nano 8GB / A100 80GB]
Precision: [INT8 / FP16]

| Sequence  | FPS (mean+-std) | Latency p50 (ms) | Latency p95 (ms) | Peak Mem (MB) | Power (W) | HOTA  | DetA  | AssA  |
|-----------|:---------------:|:-----------------:|:-----------------:|:-------------:|:---------:|:-----:|:-----:|:-----:|
| MOT17-02  |                 |                   |                   |               |           |       |       |       |
| MOT17-09  |                 |                   |                   |               |           |       |       |       |
| MOT17-05  |                 |                   |                   |               |           |       |       |       |
| MOT20-01  |                 |                   |                   |               |           |       |       |       |
```

### 4.2 Per-component Latency Breakdown

For each (config, sequence) pair, report the latency breakdown:

```
Configuration: [name]
Sequence: [name] (N_trk ~ X, N_det ~ Y)

| Component          | Mean (ms) | Std (ms) | % of Total |
|--------------------|:---------:|:--------:|:----------:|
| Preprocess         |           |          |            |
| TensorRT inference |           |          |            |
| NMS                |           |          |            |
| KF predict         |           |          |            |
| Appearance extract |           |          |            |
| Cost matrix        |           |          |            |
| Hungarian (S1+S2)  |           |          |            |
| KF update          |           |          |            |
| Audit logging      |           |          |            |
| Total              |           |          | 100%       |
```

### 4.3 Accuracy-Speed Tradeoff Summary

Cross-configuration comparison on MOT17-02 (primary benchmark):

```
| Config          | FPS   | HOTA  | HOTA Delta | FPS Delta | Logging Overhead |
|-----------------|:-----:|:-----:|:----------:|:---------:|:----------------:|
| Full-Server     |       | ref   | 0          | ref       | X% FPS cost      |
| Edge-Full       |       |       | -X.X       | -Y%       | Z% FPS cost      |
| Edge-Minimal    |       |       | -X.X       | -Y%       | 0%               |
| Edge-Appearance |       |       | -X.X       | -Y%       | Z% FPS cost      |
```

### 4.4 Thermal Stability Report

From 10-minute continuous run on Orin Nano:

```
Configuration: Edge-Full
Sequence: MOT17-02 (looped)

| Metric                    | Value |
|---------------------------|-------|
| Start temperature         |       |
| Max temperature           |       |
| Steady-state temperature  |       |
| Throttle events           |       |
| Initial FPS (0-2 min)    |       |
| Steady-state FPS (8-10 min) |    |
| FPS degradation           |       |
```

### 4.5 Audit Logging Overhead

| Config | FPS (logging ON) | FPS (logging OFF) | Overhead (%) | Log size/frame |
|--------|:----------------:|:-----------------:|:------------:|:--------------:|
| Full-Server | | | | |
| Edge-Full | | | | |

Expected: compact logging adds < 1% FPS overhead on edge, < 5% on server (full logging).

---

## 5. Accuracy-Speed Tradeoff Analysis

### 5.1 Quantization Impact

Compare on MOT17-02:

| Model | Precision | Device | FPS | mAP@50 | mAP@50:95 | HOTA | Engine Size |
|-------|-----------|--------|:---:|:------:|:---------:|:----:|:-----------:|
| YOLOv11-m | FP16 | A100 | | | | ref | |
| YOLOv11-s | FP16 | Orin Nano | | | | | |
| YOLOv11-s | INT8 | Orin Nano | | | | | |

**Acceptance criterion:** INT8 HOTA within 1.5 points of FP16 HOTA for the same model.

### 5.2 Appearance Head Impact

Compare Edge-Full (no appearance) vs Edge-Appearance (with appearance):

| Metric | Edge-Full (IoU-only) | Edge-Appearance (IoU+App) | Delta |
|--------|:-------------------:|:------------------------:|:-----:|
| FPS | | | |
| HOTA | | | |
| AssA | | | |
| IDSW | | | |

Edge-Appearance is expected to improve AssA and reduce IDSW at the cost of ~40-50% FPS reduction (due to appearance extraction overhead). This quantifies the accuracy-speed tradeoff for edge users.

### 5.3 Scene Density Impact

FPS as a function of scene density (Edge-Full config):

| Density | Sequence | N_trk | N_det | FPS | Notes |
|---------|----------|:-----:|:-----:|:---:|-------|
| Sparse | MOT17-09 | ~15 | ~20 | | Upper bound |
| Moderate | MOT17-02 | ~35 | ~45 | | Primary benchmark |
| Dense | MOT17-05 | ~70 | ~90 | | Association stress |
| Extreme | MOT20-01 | ~120 | ~150 | | Worst case |

---

## 6. Reproducibility

### 6.1 Scripts

All benchmark scripts are located in `deployment/scripts/`:

| Script | Purpose |
|--------|---------|
| `build_engine.py` | ONNX to TensorRT conversion (FP16 and INT8) |
| `benchmark_edge.py` | Main benchmarking script (timing, memory, power) |
| `verify_quantization.py` | Compare INT8 vs FP16 detection accuracy |
| `parse_tegrastats.py` | Parse tegrastats logs for power/thermal analysis |
| `generate_report.py` | Aggregate results into report tables |
| `run_all_benchmarks.sh` | Master script: runs all configs x sequences |

### 6.2 Docker Environment

```dockerfile
# Orin Nano: JetPack 6.0 base
FROM nvcr.io/nvidia/l4t-tensorrt:r36.3.0-aarch64

# Pin exact versions
RUN pip install \
    torch==2.1.0 \
    torchvision==0.16.0 \
    ultralytics==8.1.0 \
    scipy==1.11.4 \
    numpy==1.24.4 \
    lap==0.4.0 \
    pynvml==11.5.0

COPY . /workspace/audittrack
WORKDIR /workspace/audittrack
```

```dockerfile
# A100 server
FROM nvcr.io/nvidia/tensorrt:23.10-py3

RUN pip install \
    torch==2.1.0 \
    torchvision==0.16.0 \
    ultralytics==8.1.0 \
    scipy==1.11.4 \
    numpy==1.24.4 \
    lap==0.4.0

COPY . /workspace/audittrack
WORKDIR /workspace/audittrack
```

### 6.3 Expected Results Tolerance

| Metric | Tolerance | Explanation |
|--------|:---------:|-------------|
| FPS | +/- 5% | Thermal state, background processes |
| Latency (p50) | +/- 5% | Same as FPS |
| Latency (p99) | +/- 15% | Tail latency is inherently variable |
| HOTA | +/- 0.5 | Deterministic with fixed seeds; small float variation |
| Peak memory | +/- 10% | OS allocation variance |
| Power (mean) | +/- 10% | Sensor accuracy, ambient temperature |

If results fall outside tolerance: investigate TensorRT version mismatch, thermal state (allow 30s cool-down), background processes (`sudo systemctl isolate multi-user.target`).

### 6.4 Reproducibility Verification

Before reporting any result:

1. Run `sha256sum` on all engine files; compare to recorded hashes
2. Run `pip freeze | sha256sum`; compare to recorded hash
3. Verify `nvpmodel -q` reports MAXN mode
4. Verify `jetson_clocks --show` reports max frequencies
5. Check `tegrastats` baseline (idle power, idle temperature)

---

## 7. Benchmark Execution Order

To minimize thermal interference between runs:

```
1. [Cold start] Edge-Minimal on MOT17-09 (easiest case, establishes baseline)
2. [30s pause]  Edge-Minimal on MOT17-02
3. [30s pause]  Edge-Minimal on MOT17-05
4. [30s pause]  Edge-Minimal on MOT20-01
5. [5 min cool-down]
6. [Cold start] Edge-Full on MOT17-09
7. [30s pause]  Edge-Full on MOT17-02
8. [30s pause]  Edge-Full on MOT17-05
9. [30s pause]  Edge-Full on MOT20-01
10. [5 min cool-down]
11. [Cold start] Edge-Appearance on MOT17-09
12. [30s pause]  Edge-Appearance on MOT17-02
13. [30s pause]  Edge-Appearance on MOT17-05
14. [30s pause]  Edge-Appearance on MOT20-01
15. [Switch to A100]
16. Full-Server on all 4 sequences (no thermal concern)
17. [10-minute thermal run] Edge-Full on MOT17-02 (looped)
```

Each step = 3 trials. Total edge benchmark time: ~4 hours (including cool-downs and thermal test).

---

*End of benchmarking protocol.*
