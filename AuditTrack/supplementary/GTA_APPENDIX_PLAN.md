# GTA_APPENDIX_PLAN: Supplementary Material Structure

**Document type:** Supplementary appendix plan for AuditTrack (WACV 2027)
**Last updated:** 2026-04-21

---

## Overview

The supplementary material provides full experimental details, reproducibility information, and extended results that cannot fit in the 8-page main paper. Each appendix is self-contained and referenced from the main text.

---

## Appendix A: Full System Configuration (YAML Reference)

### Content
- Complete `audittrack_config.yaml` with all hyperparameters and their descriptions
- Server configuration variant (Full-Server: YOLOv11-m, FP16, appearance ON, full logging)
- Edge configuration variant (Edge-Full: YOLOv11-s, INT8, appearance OFF, compact logging)
- Edge-Appearance variant (YOLOv11-s, INT8, appearance ON, compact logging)
- Per-parameter documentation: default value, valid range, effect on accuracy/speed, tuning guidance
- Environment specification: Python packages, CUDA/TensorRT versions, hardware SKUs

### Estimated Pages
1.5-2 pages

### Experiment Source
- `method/GTA_PIPELINE_SPEC.md` Section 9 (configuration file format)
- `method/GTA_EDGE_VARIANT.md` Section 5 (reproducibility checklist)
- `deployment/GTA_EDGE_PIPELINE.md` Section 9 (reproducibility YAML)

---

## Appendix B: Failure Taxonomy Definitions

### Content
- Complete definitions for all 11 failure categories across 3 error types:

**ID Switch Categories (4):**
1. `appearance_ambiguity` -- Two or more tracks have similar appearance features; the cost decomposition shows appearance cost gap < 0.05 between top-2 candidates
2. `track_crossing` -- Two tracks spatially overlap (IoU > 0.2 within a 5-frame window); IoU cost cannot disambiguate crossed trajectories
3. `detector_noise` -- Detection bbox jitters (IoU between consecutive detections of the same target < 0.5); causes KF innovation to spike
4. `threshold_mismatch` -- Correct match exists but final cost exceeds tau_match; the match was rejected by the threshold, not by the solver

**Track Loss Categories (4):**
5. `detection_miss` -- No detection has IoU > 0.5 with the ground truth bbox; the detector failed to produce a detection for the target
6. `prolonged_occlusion` -- Target is occluded (visibility < 0.3 in GT annotation) for more than max_age frames; track is deleted before the target reappears
7. `scene_exit` -- Target leaves the frame; track correctly terminated (not a true failure, but logged for completeness)
8. `confidence_drop` -- Detection exists but confidence < tau_low (0.1); filtered before association

**False Positive Categories (3):**
9. `detector_hallucination` -- Detection has no corresponding GT object (no GT bbox with IoU > 0.3); the detector produced a spurious detection
10. `double_detection` -- Two detections match the same GT object (both have IoU > 0.5 with the same GT); NMS failed to suppress the duplicate
11. `background_confusion` -- Detection matches a non-target background object or static scene element

- For each category: formal definition, detection rule (pseudocode), priority in the classification algorithm, 1-2 annotated example images from MOT17/DanceTrack
- Priority ordering for classification: detection_miss > detector_noise > threshold_mismatch > appearance_ambiguity > prolonged_occlusion > track_crossing > confidence_drop > detector_hallucination > double_detection > background_confusion > scene_exit
- Threshold sensitivity: table showing how category distribution changes when key thresholds vary by +/- 20%

### Estimated Pages
3-4 pages

### Experiment Source
- `method/GTA_XAI_MECHANISM.md` Section 2 (failure taxonomy)
- `method/GTA_METHOD_DESIGN.md` Section 2.5 (failure attribution module)
- Reconciled into single canonical taxonomy per validation report recommendation

---

## Appendix C: Per-Sequence Tracking Results

### Content
- Full results table for every (method, sequence) pair across all datasets:

**Datasets:**
- MOT17 test (7 sequences x 3 detector variants = 21 entries)
- MOT20 test (4 sequences)
- DanceTrack test (~40 sequences)
- BDD100K val (~200 video segments, aggregated by scene type)

**Metrics per entry:**
- HOTA, DetA, AssA, LocA
- MOTA, IDF1, MT, ML, FP, FN, IDSW, Frag
- Per-component latency breakdown (mean ms)

**Comparisons:**
- AuditTrack (Full-Server) vs ByteTrack, OC-SORT, BoT-SORT (same detector, same training data)
- AuditTrack (Edge-Full) vs AuditTrack (Full-Server) -- quantization + no-appearance impact

### Estimated Pages
4-5 pages (dense tables)

### Experiment Source
- TrackEval output from `experiments/tracking/` runs
- Baseline reproductions from public checkpoints (same detector for fair comparison)

---

## Appendix D: XAI Evaluation Details

### Content

**D.1 Faithfulness Evaluation (Dominant-Factor Ablation)**
- Full procedure: for each matched pair in test sequences, zero the dominant cost term, re-run Hungarian, check if assignment changes
- Sample: all matched pairs from MOT17-02, MOT17-09, DanceTrack-val-001 through -010
- Results: ablation rate per sequence, stratified by dominant factor (IoU vs appearance vs confidence)
- Results: ablation rate stratified by margin (low-margin pairs should have higher ablation rate)
- Contingency: if ablation rate < 60%, investigate whether large-margin pairs are diluting the metric

**D.2 Consistency Scores**
- Definition: for the same (track, detection) pair across consecutive frames, does the dominant factor remain stable?
- Metric: fraction of consecutive-frame pairs where dominant_term is the same
- Expected: > 70% consistency for confirmed tracks (tentative tracks may fluctuate)
- Breakdown by scene density and track age

**D.3 ECE (Expected Calibration Error)**
- Definition: bin matched pairs by final_cost into 10 equal-width bins; within each bin, compute fraction of correct matches (where "correct" = matches GT assignment)
- ECE = weighted average of |accuracy - confidence| per bin
- Target: ECE < 0.12
- Reliability diagram: accuracy vs cost-based confidence, with bin counts

**D.4 Uncertainty-IDSW Correlation**
- Procedure: for each frame, compute mean decision margin across all matches; flag frames where IDSW occurs
- Metric: Spearman rank correlation between mean margin and binary IDSW indicator
- Expected: negative correlation (low margin predicts IDSW)
- AUROC: using margin as a predictor of IDSW, compute AUROC; target > 0.65

**D.5 Cause-Prediction AUC**
- Procedure: for each IDSW, extract failure category from attribution module; train logistic regression (leave-one-sequence-out CV) to predict IDSW from binary cause indicators
- Features: 11 binary indicators (one per failure category)
- Target: AUROC > 0.65

### Estimated Pages
3-4 pages

### Experiment Source
- Audit trail JSONL from all benchmark sequences
- GT annotations from MOT17/DanceTrack/BDD100K
- Custom evaluation scripts in `experiments/xai/`

---

## Appendix E: Edge Deployment Details

### Content

**E.1 TensorRT Build Log**
- Full trtexec output for INT8 engine build
- Layer-by-layer precision selection (which layers fell back to FP16)
- Engine metadata: input/output shapes, total layers, memory footprint

**E.2 Calibration Statistics**
- Calibration dataset composition: histogram of object counts, scales, scene types across the 500 images
- Per-layer activation range statistics (min, max, mean, std from calibration cache)
- Comparison: entropy calibrator vs percentile calibrator (if applicable)

**E.3 Thermal Curves**
- Time-series plot: GPU temperature over 10-minute continuous run
- Time-series plot: GPU clock frequency over same run (detect throttling)
- Time-series plot: FPS over time (detect degradation)
- Annotation: mark throttle events and FPS drops

**E.4 Power Profile**
- tegrastats parsed output: VDD_IN power over time
- Mean, min, max, std of power draw during timed benchmark
- Energy efficiency: mJ per frame, mJ per tracked object

**E.5 Memory Profile**
- Peak RSS (CPU) during inference
- Peak GPU memory during inference
- Memory timeline: allocation over first 100 frames (shows ramp-up)

### Estimated Pages
2-3 pages

### Experiment Source
- `deployment/GTA_EDGE_PIPELINE.md` (measurement protocol)
- `deployment/GTA_BENCHMARK.md` (benchmark results)
- tegrastats logs from `results/thermal_log.txt`
- TensorRT build logs from engine compilation

---

## Appendix F: Cost Weight Sensitivity Analysis

### Content
- Sweep cost weights (w_iou, w_app, w_conf) around the default (0.50, 0.35, 0.15)
- Grid: w_iou in {0.3, 0.4, 0.5, 0.6, 0.7}, w_app in {0.1, 0.2, 0.3, 0.4, 0.5}, w_conf = 1 - w_iou - w_app
- Metrics: HOTA, AssA, IDSW on MOT17-02 and DanceTrack-val
- Heatmap visualization: HOTA as function of (w_iou, w_app)
- Identify: (a) optimal weights per dataset, (b) sensitivity radius (how far from optimal before HOTA drops > 1 point)
- Edge-specific: since edge uses IoU-only (w_iou=1.0), show the HOTA cost of removing appearance and confidence terms

### Estimated Pages
1.5-2 pages

### Experiment Source
- Grid search experiment: `experiments/sensitivity/weight_sweep.py`
- TrackEval for each weight configuration

---

## Appendix G: Qualitative Failure Case Gallery

### Content
- 10 annotated failure cases, 2 per major category:
  1. **Appearance ambiguity IDSW** -- Two visually similar pedestrians cross paths; cost decomposition shows app_cost gap = 0.02
  2. **Track crossing IDSW** -- Two tracks spatially overlap for 3 frames; IoU cost cannot disambiguate
  3. **Detection miss track loss** -- Target is partially occluded; detector confidence drops to 0.05 (below tau_low)
  4. **Prolonged occlusion track loss** -- Target enters behind a vehicle for 40 frames (exceeds max_age=30)
  5. **Threshold mismatch IDSW** -- Correct match cost = 0.82 but tau_match = 0.80; match rejected by 0.02

- For each case:
  - 3-frame image strip (before, during, after the failure)
  - Audit trail excerpt: cost decomposition, margin, dominant factor
  - Failure attribution output: assigned category, evidence
  - Annotation: arrows showing the erroneous assignment, GT assignment for comparison
  - Brief commentary: what the audit trail reveals that raw HOTA/MOTA cannot

### Estimated Pages
3-4 pages

### Experiment Source
- Audit trail JSONL from MOT17 and DanceTrack val sequences
- Manual selection of representative and instructive cases
- Visualization script: `experiments/visualization/failure_gallery.py`

---

## Appendix H: Deployment Reproducibility Checklist

### Content
- Step-by-step checklist for reproducing all paper results:

**H.1 Environment Setup**
- [ ] Hardware: Jetson Orin Nano 8GB / A100 80GB
- [ ] Install JetPack 6.0 / CUDA 12.2 / TensorRT 8.6
- [ ] Clone repository, verify SHA256 of code snapshot
- [ ] Install Python dependencies from `requirements.txt` (pinned versions)
- [ ] Download datasets: MOT17, MOT20, DanceTrack, BDD100K
- [ ] Verify dataset SHA256 hashes

**H.2 Model Preparation**
- [ ] Train YOLOv11-s on 4-source dataset (or use provided checkpoint)
- [ ] Verify checkpoint SHA256
- [ ] Export to ONNX (opset 17, dynamic batch)
- [ ] Build TensorRT FP16 engine (baseline)
- [ ] Build TensorRT INT8 engine (500 calibration images, entropy calibrator)
- [ ] Verify INT8 mAP within 1.5% of FP16

**H.3 Tracking Experiments**
- [ ] Run Full-Server on all sequences (A100)
- [ ] Run Edge-Full on all sequences (Orin Nano)
- [ ] Run Edge-Minimal on all sequences (Orin Nano)
- [ ] Run Edge-Appearance on all sequences (Orin Nano)
- [ ] Run baselines (ByteTrack, OC-SORT, BoT-SORT) with same detector
- [ ] Evaluate with TrackEval (HOTA, MOTA, IDF1)

**H.4 XAI Experiments**
- [ ] Collect audit trails for all sequences
- [ ] Run faithfulness evaluation (dominant-factor ablation)
- [ ] Run ECE computation
- [ ] Run uncertainty-IDSW correlation analysis
- [ ] Run failure attribution on all test sequences
- [ ] Run cause-prediction AUC (cross-validated)
- [ ] Run cost weight sensitivity sweep

**H.5 Edge Experiments**
- [ ] Run benchmarks for all 4 configs x 4 sequences x 3 trials
- [ ] Run 10-minute thermal stability test
- [ ] Parse tegrastats logs
- [ ] Generate all report tables

**H.6 Verification**
- [ ] All HOTA values within +/- 0.5 of reported
- [ ] All FPS values within +/- 5% of reported
- [ ] All engine file SHA256 hashes match

### Estimated Pages
1.5-2 pages

### Experiment Source
- All scripts in `deployment/scripts/` and `experiments/`
- Docker images for exact environment reproduction

---

## Summary Table

| Appendix | Title | Est. Pages | Key Content |
|:--------:|-------|:----------:|-------------|
| A | Full System Configuration | 1.5-2 | YAML reference, all hyperparameters |
| B | Failure Taxonomy Definitions | 3-4 | 11 categories, rules, examples |
| C | Per-Sequence Tracking Results | 4-5 | All datasets, all metrics, all baselines |
| D | XAI Evaluation Details | 3-4 | Faithfulness, ECE, correlation, AUROC |
| E | Edge Deployment Details | 2-3 | TensorRT logs, thermal curves, power |
| F | Cost Weight Sensitivity | 1.5-2 | Weight sweep, heatmaps, sensitivity radius |
| G | Qualitative Failure Gallery | 3-4 | 10 annotated cases with audit trails |
| H | Reproducibility Checklist | 1.5-2 | Step-by-step reproduction guide |
| **Total** | | **20-26** | |

---

*End of appendix plan.*
