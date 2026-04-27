# GTA_RUN_PLAN: Day-by-Day Experiment Schedule

**Document type:** Experiment execution schedule
**Last updated:** 2026-04-21
**Hardware:** 2x A100 (40GB) + 1x Jetson Orin Nano (8GB)

**Fixes applied:**
- Edge model = YOLOv11-s (not -m)
- Failure taxonomy = 11 categories from XAI_MECHANISM
- Notation = w_iou / w_app / w_conf everywhere
- Server precision = FP16
- Server FPS = 90-120 on A100
- Calibration = 500 images

---

## Resource Summary

| Resource | Availability | Notes |
|----------|-------------|-------|
| GPU-A (A100 #1) | 24h/day | Primary training + inference |
| GPU-B (A100 #2) | 24h/day | Parallel training + baselines |
| Jetson (Orin Nano) | 24h/day | Edge benchmarking only |

---

## Day 1: Detector Training + MOT17/MOT20 Tracking

### GPU-A: YOLOv11-m Training (seeds 42, 123)

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-04:00 | Train YOLOv11-m seed 42 | 4h | Combined MOT17+DanceTrack+BDD100K train |
| 04:00-08:00 | Train YOLOv11-m seed 123 | 4h | Same config, different seed |
| 08:00-09:00 | Export detections (MOT17-test, MOT20-test) for seeds 42, 123 | 1h | FP16 inference, save to disk |
| 09:00-11:00 | Run AuditTrack-Full on MOT17-test, MOT20-test (seeds 42, 123) | 2h | Full logging enabled |
| 11:00-13:00 | Run ByteTrack on MOT17-test, MOT20-test (seeds 42, 123) | 2h | Same detections as AuditTrack |
| 13:00-15:00 | Run OC-SORT on MOT17-test, MOT20-test (seeds 42, 123) | 2h | Same detections |
| 15:00-17:00 | Run BoT-SORT on MOT17-test, MOT20-test (seeds 42, 123) | 2h | Same detections, uses its own ReID |
| 17:00-21:00 | Train YOLOv11-m seed 456 | 4h | Third seed |
| 21:00-22:00 | Export detections (MOT17-test, MOT20-test) seed 456 | 1h | |
| 22:00-24:00 | Run all trackers on MOT17-test, MOT20-test seed 456 | 2h | AuditTrack-Full + 3 baselines |

**GPU-A Day 1 total: 24h**

### GPU-B: YOLOv11-s Training (Edge Detector)

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-02:30 | Train YOLOv11-s seed 42 | 2.5h | Edge detector |
| 02:30-05:00 | Train YOLOv11-s seed 123 | 2.5h | |
| 05:00-07:30 | Train YOLOv11-s seed 456 | 2.5h | |
| 07:30-08:30 | TensorRT INT8 export (3 seeds, 500 calibration images each) | 1h | Entropy calibration |
| 08:30-09:30 | Export detections for AuditTrack-Edge (MOT17/MOT20, 3 seeds) | 1h | INT8 inference |
| 09:30-13:30 | Run AuditTrack-Edge on MOT17-test, MOT20-test (3 seeds) | 4h | IoU-only, compact logging |
| 13:30-17:30 | Evaluate all MOT17/MOT20 results with TrackEval | 4h | CPU-bound; all trackers, all seeds |
| 17:30-24:00 | Buffer / re-runs if needed | 6.5h | |

**GPU-B Day 1 total: ~17.5h active**

### Jetson: Setup

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-02:00 | Flash JetPack, install dependencies | 2h | TensorRT, PyTorch, scipy |
| 02:00-04:00 | Transfer TensorRT engines from GPU-B | 2h | scp + verify inference |
| 04:00-08:00 | Validation run: AuditTrack-Edge on MOT17-02 | 4h | Verify correctness, compare outputs |

### Day 1 Deliverables
- [x] 3 YOLOv11-m checkpoints (seeds 42, 123, 456)
- [x] 3 YOLOv11-s checkpoints + TensorRT INT8 engines
- [x] MOT17-test + MOT20-test results for 5 trackers x 3 seeds
- [x] TrackEval metrics for MOT17/MOT20

---

## Day 2: DanceTrack/BDD100K + XAI Evaluation

### GPU-A: DanceTrack + BDD100K Tracking

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-02:00 | Export detections: DanceTrack-test (3 seeds, FP16) | 2h | ~45K frames |
| 02:00-04:00 | Export detections: BDD100K-val (3 seeds, FP16) | 2h | ~40K frames |
| 04:00-08:00 | Run AuditTrack-Full on DanceTrack-test (3 seeds) | 4h | Full logging |
| 08:00-12:00 | Run AuditTrack-Full on BDD100K-val (3 seeds) | 4h | |
| 12:00-14:00 | Run ByteTrack on DanceTrack-test + BDD100K-val (3 seeds) | 2h | |
| 14:00-16:00 | Run OC-SORT on DanceTrack-test + BDD100K-val (3 seeds) | 2h | |
| 16:00-18:00 | Run BoT-SORT on DanceTrack-test + BDD100K-val (3 seeds) | 2h | |
| 18:00-22:00 | Run AuditTrack-Edge on DanceTrack-test + BDD100K-val (3 seeds) | 4h | INT8 detections |
| 22:00-24:00 | TrackEval on all DanceTrack + BDD100K results | 2h | |

**GPU-A Day 2 total: 24h**

### GPU-B: XAI Evaluation (Block 2)

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-01:00 | Run AuditTrack-Full on MOT17-train (full logging) | 1h | For XAI analysis |
| 01:00-04:00 | Ablation faithfulness test | 3h | Per-match ablation + re-run |
| 04:00-05:00 | Consistency test (3 exact reruns + 3 perturbed reruns) | 1h | |
| 05:00-06:00 | Completeness test | 1h | Analyze dominant fractions |
| 06:00-08:00 | Grad-CAM baseline extraction | 2h | On all MOT17-train detections |
| 08:00-09:00 | Random + uniform baseline computation | 1h | |
| 09:00-10:00 | AUROC: failure prediction with explanation features | 1h | Logistic regression, 5-fold CV |
| 10:00-11:00 | Aggregate XAI comparison table | 1h | |
| 11:00-24:00 | Buffer / support for GPU-A tasks | 13h | |

**GPU-B Day 2 total: ~11h active**

### Day 2 Deliverables
- [x] DanceTrack-test + BDD100K-val results for 5 trackers x 3 seeds
- [x] Complete Table 1 data (all 5 trackers x 4 datasets x 7 metrics x 3 seeds)
- [x] XAI evaluation: ablation rate, consistency, completeness
- [x] Table 2 data (4 methods x 4 XAI metrics)

---

## Day 3: Failure Analysis + Edge Benchmarks

### GPU-A: Failure Analysis (Block 3)

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-01:00 | Run AuditTrack-Full on MOT17-train (if not done in Day 2) | 1h | Full logging + GT |
| 01:00-03:00 | Error detection with TrackEval | 2h | Identify all IDSW, Frag, FP, FN |
| 03:00-06:00 | Error classification (11-category taxonomy) | 3h | CPU-intensive rule evaluation |
| 06:00-08:00 | Aggregate failure distributions | 2h | Per-sequence + overall |
| 08:00-10:00 | Density/occlusion correlation analysis | 2h | Scatter plots + regressions |
| 10:00-12:00 | Cause-prediction AUC validation | 2h | 5-fold CV logistic regression |
| 12:00-14:00 | Generate failure visualization figures | 2h | Pie chart, heatmap |
| 14:00-24:00 | Buffer / cross-dataset failure analysis (BDD100K) | 10h | Domain-shift attribution |

**GPU-A Day 3 total: ~14h active**

### GPU-B: Idle / Support

Available for re-runs, additional analysis, or parallel failure analysis on DanceTrack.

### Jetson: Edge Benchmarking (Block 4)

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-02:00 | Config A: Edge-standard (15W, INT8, compact log) | 2h | 3 runs x 1000 frames + thermal |
| 02:00-04:00 | Config B: Edge-nolog (15W, INT8, no log) | 2h | 3 runs + thermal |
| 04:00-06:00 | Config C: Edge-lowpower (7W, INT8, compact log) | 2h | 3 runs + thermal |
| 06:00-08:00 | Config D: Edge-fulllog (15W, INT8, full log) | 2h | 3 runs + thermal |
| 08:00-10:00 | Thermal endurance: 10-min sustained run per config | 2h | 4 configs x ~15 min each |
| 10:00-12:00 | Power profiling via tegrastats | 2h | Detailed power curves |
| 12:00-14:00 | Aggregate edge benchmark results | 2h | |
| 14:00-16:00 | A100 server benchmarks (3 configs x 3 runs) | 2h | Run on GPU-A or GPU-B |
| 16:00-18:00 | Generate Table 4 + latency breakdown figures | 2h | |

**Jetson Day 3 total: ~14h active + 2h on A100**

### Day 3 Deliverables
- [x] Classified errors for MOT17-train (11-category taxonomy)
- [x] Table 3: failure type distribution
- [x] Failure pie chart + per-sequence heatmap
- [x] Cause-prediction AUC value
- [x] Table 4: edge deployment metrics (7 configs)
- [x] Thermal curves for all Jetson configs

---

## Day 4: Ablations + Figure Generation

### GPU-A: Ablations (Block 5)

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-02:00 | Ablation A: Appearance ON/OFF (MOT17 + DanceTrack) | 2h | 4 runs |
| 02:00-03:00 | Ablation B: Logging level (3 configs, MOT17) | 1h | 3 runs |
| 03:00-07:00 | Ablation C: Cost weight sweep (6 configs x 2 datasets) | 4h | 12 runs |
| 07:00-10:00 | Ablation D: Threshold sweep (5 configs x 2 datasets) | 3h | 10 runs |
| 10:00-13:00 | Ablation E: KF noise sweep (9 configs x 1 dataset) | 3h | 9 runs |
| 13:00-15:00 | Evaluate all ablation results | 2h | TrackEval |
| 15:00-17:00 | Aggregate Table 5 | 2h | |
| 17:00-24:00 | Buffer / additional ablations if needed | 7h | |

**GPU-A Day 4 total: ~17h active**

### GPU-B: Figure Generation

| Time | Task | Duration | Notes |
|------|------|----------|-------|
| 00:00-03:00 | Figure 1: System architecture diagram | 3h | TikZ / draw.io |
| 03:00-06:00 | Figure 2: Cost decomposition example | 3h | Annotated frame + cost bars |
| 06:00-08:00 | Figure 3: Failure attribution pie chart + heatmap | 2h | matplotlib, data from Day 3 |
| 08:00-10:00 | Figure 4: Edge deployment bar chart | 2h | FPS/latency comparison |
| 10:00-13:00 | Figure 5: Ablation curves | 3h | Line plots for sweeps C, D, E |
| 13:00-16:00 | Figure 6: Qualitative overlays | 3h | Tracking + explanation on frames |
| 16:00-18:00 | Compile all tables (LaTeX) | 2h | Tables 1-5 + supplementary |
| 18:00-20:00 | Cross-check all numbers | 2h | JSON -> LaTeX consistency |
| 20:00-24:00 | Buffer | 4h | |

**GPU-B Day 4 total: ~20h active**

### Day 4 Deliverables
- [x] Table 5: all ablation results
- [x] Figures 1-6 (PDF/PNG)
- [x] All LaTeX tables compiled
- [x] Final cross-check of all numbers

---

## GPU-Hours Summary

| Day | GPU-A (A100) | GPU-B (A100) | Jetson | Key outputs |
|-----|:------------:|:------------:|:------:|-------------|
| 1 | 24h | 17.5h | 8h (setup) | Detectors trained, MOT17/MOT20 results |
| 2 | 24h | 11h | -- | DanceTrack/BDD100K results, XAI eval |
| 3 | 14h | 2h (server bench) | 14h | Failure analysis, edge benchmarks |
| 4 | 17h | 20h (figures) | -- | Ablations, all figures + tables |
| **Total** | **79h** | **50.5h** | **22h** | |

**Total A100 GPU-hours:** ~129.5h (across 2 GPUs over 4 days)
**Total Jetson hours:** ~22h
**Calendar time:** 4 days

### Contingency

- **Day 5 (if needed):** Re-runs for failed experiments, additional ablations, supplementary material generation
- **If Jetson FPS < 25:** Fall back to YOLOv11-n or reduce input to 480x480; add one extra day for re-benchmarking
- **If HOTA significantly below baselines:** Investigate detector quality; potentially retrain with longer schedule or different augmentation

---

*End of run plan.*
