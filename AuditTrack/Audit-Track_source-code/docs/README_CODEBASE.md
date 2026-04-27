# AuditTrack — Codebase README

**Tracker-Agnostic Audit Framework for SORT-Family Multi-Object Tracking**

AuditTrack is a post-hoc audit framework that wraps any SORT-family tracker to produce structured, explainable records of every association decision. It decomposes costs, attributes failures to root causes, and enables cross-tracker comparison without modifying tracker internals.

---

## Installation

```bash
# Clone the repository
git clone <repo-url> && cd Audit-Track_source-code

# Install in editable mode (core dependencies only)
pip install -e .

# Install with tracker dependencies (OpenCV)
pip install -e ".[tracker]"

# Install with development/test dependencies
pip install -e ".[dev]"

# Install with GPU support (PyTorch, for detector/ReID)
pip install -e ".[gpu]"
```

**Requirements:** Python >= 3.9

---

## Quick Start

```python
from audittrack import AuditEngine, AuditLogger, LogLevel

# 1. Wrap your tracker with the appropriate adapter
from audittrack.adapters.sort_adapter import SORTAdapter
adapter = SORTAdapter(your_sort_tracker)

# 2. Create a logger and engine
logger = AuditLogger("./audit_logs", LogLevel.FULL, "SORT", "MOT17", "MOT17-02")
engine = AuditEngine(adapter, logger)

# 3. Audit each frame after the tracker processes it
engine.start()
for frame_id, detections in enumerate(detection_stream):
    your_sort_tracker.update(detections)
    trace = engine.audit_frame(frame_id)
engine.finish()
```

---

## Project Structure

```
Audit-Track_source-code/
|-- pyproject.toml              # Package metadata and dependencies
|-- requirements.txt            # Pinned dependencies
|-- configs/
|   |-- weighting.yaml          # Base weights for cost decomposition
|   |-- audit.yaml              # Audit logger and failure attribution config
|-- src/audittrack/
|   |-- __init__.py             # Public API exports
|   |-- engine.py               # AuditEngine orchestrator
|   |-- core/
|   |   |-- schemas.py          # All dataclasses and enumerations
|   |   |-- base.py             # AuditableTracker abstract base class
|   |   |-- cost.py             # CostDecompositionEngine
|   |   |-- logger.py           # AuditLogger (JSONL output)
|   |   |-- failure.py          # FailureAttributor (11 categories)
|   |   |-- explain.py          # ExplanationGenerator
|   |-- adapters/
|   |   |-- sort_adapter.py     # SORT adapter (IoU only, 1 stage)
|   |   |-- deepsort_adapter.py # DeepSORT adapter (IoU+appearance, cascade)
|   |   |-- bytetrack_adapter.py# ByteTrack adapter (IoU, 2 stages)
|   |   |-- ocsort_adapter.py   # OC-SORT adapter (IoU, 1 stage)
|   |   |-- botsort_adapter.py  # BoT-SORT adapter (IoU+appearance, 2 stages)
|   |   |-- strongsort_adapter.py  # StrongSORT adapter (IoU+appearance, cascade)
|   |   |-- deep_ocsort_adapter.py # Deep OC-SORT adapter (IoU+appearance, 1 stage)
|   |-- analysis/
|   |   |-- cross_tracker.py    # CrossTrackerComparator
|   |   |-- faithfulness.py     # FaithfulnessEvaluator (ablation, consistency, completeness)
|   |   |-- visualization.py    # Plotting utilities
|   |-- profiling/
|   |   |-- overhead.py         # OverheadProfiler (per-component timing)
|   |-- io/
|   |   |-- readers.py          # Input file readers
|   |   |-- writers.py          # Output file writers
|   |   |-- converters.py       # Format converters
|   |-- utils/
|       |-- iou.py              # IoU computation helpers
|       |-- bbox.py             # Bounding box utilities
|-- tests/
|   |-- conftest.py             # Shared fixtures
|   |-- test_schemas.py
|   |-- test_cost.py
|   |-- test_logger.py
|   |-- test_failure.py
|   |-- test_explain.py
|   |-- test_weighting.py
|   |-- test_integration.py
|-- scripts/
|   |-- benchmark/              # FPS and latency measurement scripts
|   |-- failure_analysis/       # Error detection, classification, aggregation
|   |-- xai_eval/               # Ablation, consistency, completeness tests
|-- docs/                       # Documentation (this directory)
|-- outputs/                    # Default output directory for audit logs
```

---

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=audittrack --cov-report=term-missing

# Run a specific test module
pytest tests/test_cost.py -v

# Run a specific test
pytest tests/test_schemas.py::test_detection_creation -v
```

---

## Running Experiments

### Single-Tracker Audit

```bash
python scripts/run_audit.py \
  --tracker sort \
  --config configs/weighting.yaml \
  --detections path/to/cached_detections/ \
  --sequence MOT17-02 \
  --output outputs/sort_audit/
```

### Cross-Tracker Comparison

```bash
python scripts/compare_trackers.py \
  --audit_logs outputs/sort_audit/ outputs/deepsort_audit/ outputs/bytetrack_audit/ \
  --output outputs/comparison.json
```

### Failure Attribution Analysis

```bash
# 1. Detect errors via TrackEval
python scripts/failure_analysis/detect_errors.py \
  --tracker sort --dataset MOT17 --split train

# 2. Classify errors using audit logs
python scripts/failure_analysis/classify_errors.py \
  --errors outputs/errors.csv --audit_logs outputs/sort_audit/

# 3. Aggregate results
python scripts/failure_analysis/aggregate.py \
  --records outputs/failure_records.csv --output outputs/failure_report/
```

### XAI Evaluation

```bash
# Ablation faithfulness
python scripts/xai_eval/ablation_faithfulness.py \
  --audit_logs outputs/sort_audit/ --output outputs/xai/

# Consistency test
python scripts/xai_eval/consistency_test.py \
  --audit_logs outputs/run1/ outputs/run2/ outputs/run3/

# Completeness test
python scripts/xai_eval/completeness_test.py \
  --audit_logs outputs/sort_audit/
```

### Overhead Benchmarking

```bash
python scripts/benchmark/run_benchmark.py \
  --tracker sort \
  --sequence MOT17-02 \
  --output outputs/benchmark/
```

---

## Key Concepts

- **AuditableTracker**: Abstract interface that every tracker adapter implements. The adapter reads internal tracker state without modifying it.
- **AuditEngine**: Orchestrator that calls the adapter after each tracker update, decomposes costs, and writes audit logs.
- **CostDecompositionEngine**: Applies capability-aware masking and renormalization so that trackers with different cost components are compared on a common scale.
- **FailureAttributor**: Classifies tracking errors (IDSW, FRAG, FP, FN) into 11 root-cause categories using audit trail data and ground-truth annotations.
- **ExplanationGenerator**: Produces human-readable text explanations for matches, unmatched tracks/detections, lifecycle events, and failures.

---

## Configuration

Two YAML configuration files control framework behavior:

- `configs/weighting.yaml` — Base weights for cost decomposition (iou: 0.50, appearance: 0.35, confidence: 0.15)
- `configs/audit.yaml` — Audit logger settings (log level, output directory, failure attribution thresholds)

See `docs/USER_GUIDE.md` for detailed configuration guidance.
