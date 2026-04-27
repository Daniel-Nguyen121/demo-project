# AuditTrack Repository Tree

**Date:** 2026-04-23
**Root:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/`

---

## Directory Structure

```
Audit-Track_source-code/
│
├── PLAN.md                          # Master implementation plan
├── SPRINT_STATUS.md                 # Current sprint status
├── IMPLEMENTATION_SPEC.md           # Extracted implementation specification
├── REPO_TREE.md                     # This file
│
├── pyproject.toml                   # Project metadata + dependencies
├── requirements.txt                 # Pinned dependencies
├── README.md                        # Usage instructions (create after implementation)
│
├── src/
│   └── audittrack/
│       ├── __init__.py              # Package root, version
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── schemas.py           # Detection, Track, CostMatrix, AssignmentResult,
│       │   │                        # Match, UnmatchedTrack, UnmatchedDetection,
│       │   │                        # LifecycleEvent, LogLevel, FAILURE_CAUSES
│       │   ├── base.py              # AuditableTracker ABC (8 abstract methods)
│       │   ├── cost.py              # CostDecomposition, CostDecompositionEngine,
│       │   │                        # DecisionTrace, StageTrace,
│       │   │                        # capability-aware weighting
│       │   ├── logger.py            # AuditLogger (JSONL output, log level filtering)
│       │   ├── failure.py           # FailureAttributor, FailureRecord,
│       │   │                        # 11-category classification, AUROC validation
│       │   └── explain.py           # ExplanationGenerator (human-readable text)
│       │
│       ├── adapters/
│       │   ├── __init__.py
│       │   ├── sort_adapter.py      # SORTAdapter — {iou}, 1 stage, ~50 LOC
│       │   ├── deepsort_adapter.py  # DeepSORTAdapter — {iou, appearance}, cascade, ~80 LOC
│       │   ├── bytetrack_adapter.py # ByteTrackAdapter — {iou}, 2 stages, ~80 LOC
│       │   ├── ocsort_adapter.py    # OCSORTAdapter — {iou}+OCM, 1 stage, ~70 LOC
│       │   ├── botsort_adapter.py   # BoTSORTAdapter — {iou, appearance}+CMC, 2 stages, ~100 LOC
│       │   ├── strongsort_adapter.py # StrongSORTAdapter — {iou, appearance}+ECC, cascade, ~90 LOC
│       │   └── deep_ocsort_adapter.py # DeepOCSORTAdapter — {iou, appearance}+OCM, 1 stage, ~90 LOC
│       │
│       ├── analysis/
│       │   ├── __init__.py
│       │   ├── cross_tracker.py     # CrossTrackerProfile, CrossTrackerComparator
│       │   ├── faithfulness.py      # FaithfulnessEvaluator (ablation rate, consistency, completeness)
│       │   └── visualization.py     # Plotting: failure profiles, margin distributions, heatmaps
│       │
│       ├── profiling/
│       │   ├── __init__.py
│       │   └── overhead.py          # OverheadProfiler (per-component timing, FPS stats)
│       │
│       ├── io/
│       │   ├── __init__.py
│       │   ├── readers.py           # load_audit_log, load_failure_attribution, load_cross_tracker
│       │   ├── writers.py           # JSONL writer, CSV writer, JSON writer
│       │   └── converters.py        # audit_log_to_dataframe, numpy serialization helpers
│       │
│       └── utils/
│           ├── __init__.py
│           ├── iou.py               # iou_batch, iou_single
│           └── bbox.py              # bbox format conversions (tlwh <-> tlbr <-> xyxy)
│
├── configs/
│   ├── weighting.yaml               # Base weights + audit parameters
│   ├── baselines/
│   │   ├── sort.yaml                # SORT default hyperparameters
│   │   ├── deepsort.yaml            # DeepSORT default hyperparameters
│   │   ├── bytetrack.yaml           # ByteTrack default hyperparameters
│   │   ├── ocsort.yaml              # OC-SORT default hyperparameters
│   │   ├── botsort.yaml             # BoT-SORT default hyperparameters
│   │   ├── strongsort.yaml          # StrongSORT default hyperparameters
│   │   └── deep_ocsort.yaml         # Deep OC-SORT default hyperparameters
│   └── experiments/
│       ├── block1_tracking.yaml     # Block 1 config
│       ├── block2_xai.yaml          # Block 2 config
│       ├── block3_failure.yaml      # Block 3 config
│       ├── block4_edge.yaml         # Block 4 config
│       └── block5_ablations.yaml    # Block 5 config
│
├── scripts/
│   ├── run_audit.py                 # Run single tracker with AuditTrack wrapper
│   ├── compare_trackers.py          # Cross-tracker comparison
│   ├── export_detections.py         # Cache YOLOX-X detections to disk
│   ├── export_reid_features.py      # Cache BoT ReID features to disk
│   ├── setup_env.sh                 # Environment setup (venv, deps, CUDA check)
│   ├── failure_analysis/
│   │   ├── detect_errors.py         # TrackEval error detection
│   │   ├── classify_errors.py       # Root cause classification
│   │   ├── aggregate.py             # Aggregate + visualize
│   │   └── cause_prediction_auc.py  # AUROC validation
│   ├── xai_eval/
│   │   ├── ablation_faithfulness.py # Ablation rate computation
│   │   ├── consistency_test.py      # Explanation consistency
│   │   ├── completeness_test.py     # Dominant fraction analysis
│   │   ├── gradcam_baseline.py      # Grad-CAM comparison baseline
│   │   └── aggregate_comparison.py  # Aggregate XAI comparison
│   └── benchmark/
│       ├── run_benchmark.py         # FPS/latency measurement
│       ├── thermal_test.py          # Jetson thermal sustainability
│       └── aggregate_benchmarks.py  # Aggregate benchmark results
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Shared fixtures (mock trackers, sample data)
│   ├── test_schemas.py              # Dataclass instantiation, serialization
│   ├── test_cost.py                 # Cost decomposition, weighting math
│   ├── test_logger.py              # JSONL output, log level filtering
│   ├── test_failure.py             # Failure classification, all 11 categories
│   ├── test_weighting.py           # Capability-aware masking, normalization
│   ├── test_adapters.py            # Mock tracker + adapter correctness
│   ├── test_explain.py             # Explanation text generation
│   ├── test_io.py                  # Read/write round-trip
│   └── test_integration.py         # End-to-end pipeline test
│
├── docs/
│   ├── DATASET_SETUP.md             # How to acquire MOT17, MOT20, DanceTrack
│   └── ADAPTER_GUIDE.md             # How to write a new tracker adapter
│
├── outputs/
│   ├── audit_logs/                  # Runtime JSONL logs (gitignored)
│   ├── results/                     # Experiment results (gitignored)
│   ├── tables/                      # Generated tables (JSON + LaTeX)
│   └── figures/                     # Generated figures (PDF + PNG)
│
├── prompts/
│   └── AUDITTRACK_IMPLEMENTATION_MASTER.md  # (existing)
│
└── AuditTrack_Agents_Prompt_Pack.md         # (existing)
```

---

## Directories to Create

The following directories need to be created (they do not yet exist):

```bash
mkdir -p src/audittrack/core
mkdir -p src/audittrack/adapters
mkdir -p src/audittrack/analysis
mkdir -p src/audittrack/profiling
mkdir -p src/audittrack/io
mkdir -p src/audittrack/utils
mkdir -p configs/baselines
mkdir -p configs/experiments
mkdir -p scripts/failure_analysis
mkdir -p scripts/xai_eval
mkdir -p scripts/benchmark
mkdir -p tests
mkdir -p docs
mkdir -p outputs/audit_logs
mkdir -p outputs/results
mkdir -p outputs/tables
mkdir -p outputs/figures
```

---

## File Count Summary

| Directory | Files | Purpose |
|-----------|:-----:|---------|
| `src/audittrack/core/` | 7 | Core framework (schemas, engine, logger, failure, explain) |
| `src/audittrack/adapters/` | 8 | 7 tracker adapters + __init__ |
| `src/audittrack/analysis/` | 4 | Cross-tracker, faithfulness, visualization |
| `src/audittrack/profiling/` | 2 | Overhead profiling |
| `src/audittrack/io/` | 4 | I/O utilities |
| `src/audittrack/utils/` | 3 | IoU, bbox helpers |
| `configs/` | 14 | Weighting + baselines + experiments |
| `scripts/` | 15 | Run scripts for all experiment blocks |
| `tests/` | 12 | Unit + integration tests |
| `docs/` | 2 | Setup guides |
| **Total** | **~71** | |

---

## .gitignore Additions

```gitignore
# Outputs (large, generated)
outputs/audit_logs/
outputs/results/
outputs/figures/*.png
outputs/figures/*.pdf

# Data (not committed)
data/

# Python
__pycache__/
*.pyc
*.egg-info/
dist/
build/
.eggs/

# Environment
.venv/
venv/
*.env

# IDE
.vscode/
.idea/
```

---

*End of repository tree specification.*
