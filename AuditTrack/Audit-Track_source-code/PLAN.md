# AuditTrack Implementation Plan

**Created:** 2026-04-23
**Target:** WACV 2027 Applications Track (deadline ~Aug 2026)
**Compute budget:** ~37 A100 GPU-hours + 5h Jetson Orin

---

## Phase 0: Initial Audit
**Status:** COMPLETE
**Effort:** 1 hour
**Output:** This file + SPRINT_STATUS.md + IMPLEMENTATION_SPEC.md + REPO_TREE.md

- Read all design documents (8 method docs, 1 experiment doc)
- Inventory existing source code directory (2 prompt files only)
- Extract implementation spec from design docs
- Define directory tree
- Identify all inter-phase dependencies

---

## Phase 1: Agent Prompts Setup
**Status:** COMPLETE
**Effort:** 1 hour
**Output:** `prompts/AUDITTRACK_IMPLEMENTATION_MASTER.md`, `AuditTrack_Agents_Prompt_Pack.md`

- Master implementation prompt created
- Agent prompt pack created
- No code produced in this phase

---

## Phase 2: Spec Freeze
**Status:** COMPLETE (produced as IMPLEMENTATION_SPEC.md)
**Effort:** 2 hours
**Dependencies:** Phase 0
**Output:** `IMPLEMENTATION_SPEC.md`

Extract from design docs:
- All Python classes and dataclasses (Detection, Track, CostMatrix, AssignmentResult, LifecycleEvent, CostDecomposition, DecisionTrace, StageTrace, CrossTrackerProfile, etc.)
- All function signatures (AuditableTracker ABC methods)
- All file paths and module structure
- All dependencies
- Module dependency graph

---

## Phase 3: Environment Setup
**Status:** NOT STARTED
**Effort:** 1 hour
**Dependencies:** Phase 2
**Output:** `pyproject.toml`, `requirements.txt`, `scripts/setup_env.sh`

Tasks:
- [ ] Create pyproject.toml with project metadata
- [ ] Pin dependencies: numpy, scipy, lap, filterpy, pyyaml, pandas, matplotlib, scikit-learn
- [ ] Optional deps: torch, torchvision (for ReID/detector), onnxruntime, tensorrt
- [ ] CUDA availability check script
- [ ] Python >= 3.9 requirement
- [ ] Create virtual environment setup script
- [ ] Verify lap (linear assignment) installs correctly

---

## Phase 4: Core Framework Implementation
**Status:** NOT STARTED
**Effort:** 8-12 hours
**Dependencies:** Phase 2, Phase 3

### Phase 4a: Schemas + Abstractions
**Effort:** 2 hours
**Output:** `src/audittrack/core/schemas.py`, `src/audittrack/core/base.py`

- [ ] Detection dataclass (detection_idx, bbox, confidence, class_id, features, feature_dim)
- [ ] Track dataclass (track_id, state, bbox, predicted_bbox, velocity, age, hits, time_since_update, features, covariance, innovation, innovation_covariance)
- [ ] CostMatrix dataclass (combined, components, weights, track_ids, detection_indices, stage, gating_mask, gating_reason)
- [ ] AssignmentResult dataclass with Match, UnmatchedTrack, UnmatchedDetection sub-dataclasses
- [ ] LifecycleEvent dataclass
- [ ] AuditableTracker ABC with 8 abstract methods
- [ ] FAILURE_CAUSES enum (11 categories)
- [ ] LogLevel enum (full, compact, summary, off)

### Phase 4b: Cost Decomposition Engine
**Effort:** 2-3 hours
**Output:** `src/audittrack/core/cost.py`

- [ ] CostDecomposition dataclass
- [ ] CostDecompositionEngine class
  - compute_decomposition(cost_matrix: CostMatrix, assignments: AssignmentResult) -> List[CostDecomposition]
  - compute_dominant_component(weighted_costs: Dict[str, float]) -> Tuple[str, float]
  - compute_margins(cost_matrix: CostMatrix, assignments: AssignmentResult) -> Dict[int, float]
- [ ] Capability-aware weighting (masking + renormalization from WEIGHTING_FORMULAS.md)
  - Base weights: {iou: 0.50, appearance: 0.35, confidence: 0.15}
  - effective_weights(available_components: List[str]) -> Dict[str, float]
- [ ] Per-pair decomposition record generation

### Phase 4c: Audit Logger
**Effort:** 1-2 hours
**Output:** `src/audittrack/core/logger.py`

- [ ] AuditLogger class
  - __init__(log_dir, log_level, log_format, tracker_name, dataset, sequence)
  - log_header(config: Dict)
  - log_frame(trace: DecisionTrace)
  - log_footer(stats: Dict)
  - close()
- [ ] JSONL serialization (handle numpy arrays -> lists)
- [ ] Log level filtering (full/compact/summary/off)
- [ ] File naming convention: `audit_logs/{tracker}/{dataset}/{sequence}/audit_{level}_{timestamp}.jsonl`

### Phase 4d: Failure Attribution
**Effort:** 2-3 hours
**Output:** `src/audittrack/core/failure.py`

- [ ] FailureAttributor class
  - classify_error(error, gt_annotations, detections, audit_log) -> FailureRecord
  - classify_idsw(error, gt, dets, audit) -> str (one of 6 categories)
  - classify_track_loss(error, gt, dets, audit) -> str (one of 4+2 categories)
  - classify_false_positive(error, gt, dets) -> str (one of 3 categories)
- [ ] Priority-order classification (detection_miss > occlusion > motion_surprise > ...)
- [ ] FailureRecord dataclass (frame_id, error_type, track_id, gt_id, cause, confidence, evidence)
- [ ] CSV output writer
- [ ] IoU computation helpers (iou_batch, any_detection_near_gt, etc.)
- [ ] Cause-prediction validation (logistic regression, 5-fold CV, AUROC)

### Phase 4e: Explanation Generator
**Effort:** 1 hour
**Output:** `src/audittrack/core/explain.py`

- [ ] ExplanationGenerator class
  - explain_match(decomposition: CostDecomposition) -> str
  - explain_unmatched_track(record: UnmatchedTrack) -> str
  - explain_unmatched_detection(record: UnmatchedDetection) -> str
  - explain_lifecycle_event(event: LifecycleEvent) -> str
- [ ] Human-readable text generation for audit log "evidence" fields
- [ ] Template-based explanations

---

## Phase 5: Tracker Adapters
**Status:** NOT STARTED
**Effort:** 8-12 hours
**Dependencies:** Phase 4a (schemas + base)

Each adapter is ~50-100 lines implementing AuditableTracker.

### Phase 5a: SORT Adapter
**Effort:** 1 hour
**Output:** `src/audittrack/adapters/sort_adapter.py`
- Cost components: {iou}
- 1 assignment stage
- Source: abewley/sort, KalmanBoxTracker

### Phase 5b: DeepSORT Adapter
**Effort:** 1.5 hours
**Output:** `src/audittrack/adapters/deepsort_adapter.py`
- Cost components: {iou, appearance}
- 1 stage with cascade matching by track age
- Mahalanobis gating exposed as gating_mask
- Feature gallery access

### Phase 5c: ByteTrack Adapter
**Effort:** 1.5 hours
**Output:** `src/audittrack/adapters/bytetrack_adapter.py`
- Cost components: {iou} per stage
- 2 assignment stages (high-conf + low-conf)
- STrack internal access

### Phase 5d: OC-SORT Adapter
**Effort:** 1.5 hours
**Output:** `src/audittrack/adapters/ocsort_adapter.py`
- Cost components: {iou} (momentum embedded in bbox)
- 1 stage
- Observation-centric momentum metadata

### Phase 5e: BoT-SORT Adapter
**Effort:** 1.5 hours
**Output:** `src/audittrack/adapters/botsort_adapter.py`
- Cost components: {iou, appearance}
- 2 stages
- CMC transform metadata

### Phase 5f: StrongSORT Adapter
**Effort:** 1.5 hours
**Output:** `src/audittrack/adapters/strongsort_adapter.py`
- Cost components: {iou, appearance}
- 1 stage with cascade
- ECC alignment metadata, NSA Kalman

### Phase 5g: Deep OC-SORT Adapter
**Effort:** 1.5 hours
**Output:** `src/audittrack/adapters/deep_ocsort_adapter.py`
- Cost components: {iou, appearance}
- 1 stage
- OCM + learned appearance

---

## Phase 6: Dataset Setup
**Status:** NOT STARTED
**Effort:** 2 hours (writing guides) + download time
**Dependencies:** None (can run in parallel with Phase 4-5)
**Output:** `docs/DATASET_SETUP.md`, `scripts/setup_env.sh`

- [ ] MOT17 acquisition guide (motchallenge.net, requires registration)
- [ ] MOT20 acquisition guide
- [ ] DanceTrack acquisition guide (GitHub download)
- [ ] BDD100K acquisition guide (bdd-data.berkeley.edu, requires login)
- [ ] Detection caching script (run YOLOX-X, save to disk)
- [ ] ReID feature caching script (run BoT ReID, save alongside detections)
- [ ] Data directory structure documentation

---

## Phase 7: Experiment Scripts
**Status:** NOT STARTED
**Effort:** 4-6 hours
**Dependencies:** Phase 4, Phase 5, Phase 6
**Output:** `scripts/run_audit.py`, `scripts/compare_trackers.py`, experiment block scripts

- [ ] `scripts/run_audit.py` -- Run a single tracker with AuditTrack wrapper
- [ ] `scripts/compare_trackers.py` -- Run cross-tracker comparison
- [ ] `scripts/export_detections.py` -- Cache detections to disk
- [ ] `scripts/export_reid_features.py` -- Cache ReID features
- [ ] `scripts/failure_analysis/detect_errors.py` -- TrackEval error detection
- [ ] `scripts/failure_analysis/classify_errors.py` -- Root cause classification
- [ ] `scripts/failure_analysis/aggregate.py` -- Aggregate + visualize
- [ ] `scripts/xai_eval/ablation_faithfulness.py` -- Ablation rate computation
- [ ] `scripts/xai_eval/consistency_test.py` -- Explanation consistency
- [ ] `scripts/xai_eval/completeness_test.py` -- Dominant fraction analysis
- [ ] `scripts/benchmark/run_benchmark.py` -- FPS/latency measurement
- [ ] Config YAML files for all experiment blocks

---

## Phase 8: Testing
**Status:** NOT STARTED
**Effort:** 4-6 hours
**Dependencies:** Phase 4, Phase 5
**Output:** `tests/` directory

- [ ] `tests/test_schemas.py` -- Dataclass instantiation, serialization, edge cases
- [ ] `tests/test_cost.py` -- Cost decomposition correctness, weighting math
- [ ] `tests/test_logger.py` -- JSONL output, log level filtering, file creation
- [ ] `tests/test_failure.py` -- Failure classification priority, all 11 categories
- [ ] `tests/test_adapters.py` -- Mock tracker + adapter correctness (byte-identical output)
- [ ] `tests/test_weighting.py` -- Capability-aware masking, renormalization sums to 1.0
- [ ] `tests/test_integration.py` -- End-to-end: mock tracker -> adapter -> audit engine -> JSONL
- [ ] Smoke test: run on 10 frames of MOT17-02 with SORT adapter

---

## Phase 9: Run Experiments
**Status:** NOT STARTED
**Effort:** ~37 A100 GPU-hours + 5h Jetson
**Dependencies:** Phase 7, Phase 8

Execution order (from GTA_EXPERIMENT_PIPELINE.md):

1. **Block 1:** Tracking Performance (25.5 GPU-hours)
   - Train YOLOX-X detector (3 seeds)
   - Export cached detections for all datasets
   - Run all 7 trackers with AuditTrack wrapper on MOT17, MOT20, DanceTrack
   - Evaluate with TrackEval

2. **Block 3:** Failure Attribution Analysis (0.5 GPU-hours)
   - Run on MOT17-train with full logging
   - Detect errors via TrackEval
   - Classify errors into 11 categories
   - Cause-prediction AUROC validation

3. **Block 2:** XAI Evaluation (3.5 GPU-hours)
   - Ablation faithfulness test
   - Consistency test (3 runs, deterministic check)
   - Completeness test
   - Grad-CAM baseline comparison

4. **Block 4:** Edge Deployment (1 GPU-hour + 5h Jetson)
   - 7 configurations benchmarked
   - Thermal sustainability test

5. **Block 5:** System Ablations (6.5 GPU-hours)
   - Appearance ON/OFF
   - Logging level impact
   - Cost weight sweep
   - Confidence threshold sweep
   - KF noise parameters

---

## Phase 10: Result Ingestion
**Status:** NOT STARTED
**Effort:** 2-3 hours
**Dependencies:** Phase 9
**Output:** Updated LaTeX tables + figures

- [ ] JSON -> LaTeX table generation (5 main tables)
- [ ] Figure generation (5 main + 4 supplementary figures)
- [ ] Fill all [TBD] placeholders in LaTeX
- [ ] Update paper with real numbers
- [ ] Generate supplementary appendix content

---

## Phase 11: Review Loop
**Status:** NOT STARTED
**Effort:** 3-6 hours per round, minimum 2 rounds
**Dependencies:** Phase 10

- [ ] Round 1: Full paper review (self-review or Claude review)
  - Check all claims supported by experimental evidence
  - Verify tables/figures match text discussion
  - Check reproducibility section
- [ ] Round 2: Targeted review on weaknesses from Round 1
- [ ] Round 3 (if needed): Final polish

---

## Dependency Graph

```
Phase 0 (audit)
  |
  v
Phase 1 (prompts) -----> Phase 2 (spec freeze)
                            |
                   +--------+--------+
                   |                 |
                   v                 v
             Phase 3 (env)     Phase 6 (datasets)
                   |                 |
                   v                 |
             Phase 4 (core)          |
              4a -> 4b               |
              4a -> 4c               |
              4a -> 4d               |
              4a -> 4e               |
                   |                 |
                   v                 |
             Phase 5 (adapters)      |
              needs 4a               |
                   |                 |
                   v                 v
             Phase 8 (tests)   Phase 7 (scripts)
                   |                 |
                   +--------+--------+
                            |
                            v
                     Phase 9 (experiments)
                            |
                            v
                     Phase 10 (ingestion)
                            |
                            v
                     Phase 11 (review)
```

## Effort Summary

| Phase | Effort | Status |
|-------|--------|--------|
| 0: Audit | 1h | COMPLETE |
| 1: Prompts | 1h | COMPLETE |
| 2: Spec Freeze | 2h | COMPLETE |
| 3: Env Setup | 1h | NOT STARTED |
| 4: Core Framework | 8-12h | NOT STARTED |
| 5: Adapters | 8-12h | NOT STARTED |
| 6: Datasets | 2h + download | NOT STARTED |
| 7: Experiment Scripts | 4-6h | NOT STARTED |
| 8: Testing | 4-6h | NOT STARTED |
| 9: Experiments | ~37 GPU-h + 5h Jetson | NOT STARTED |
| 10: Ingestion | 2-3h | NOT STARTED |
| 11: Review | 6-12h | NOT STARTED |
| **Total dev time** | **~40-55h** | |
| **Total compute** | **~37 GPU-h + 5h Jetson** | |

---

*End of implementation plan.*
