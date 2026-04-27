# AuditTrack Developer Guide

This guide covers how to extend AuditTrack: adding new tracker adapters, extending the failure taxonomy, adding new cost components, and code conventions.

---

## Table of Contents

1. [How to Add a New Tracker Adapter](#1-how-to-add-a-new-tracker-adapter)
2. [How to Extend the Failure Taxonomy](#2-how-to-extend-the-failure-taxonomy)
3. [How to Add New Cost Components](#3-how-to-add-new-cost-components)
4. [Code Style and Testing Conventions](#4-code-style-and-testing-conventions)

---

## 1. How to Add a New Tracker Adapter

### Overview

Every SORT-family tracker needs a concrete adapter that implements the `AuditableTracker` abstract base class. The adapter reads internal tracker state without modifying it.

### Step 1: Create the Adapter File

Create `src/audittrack/adapters/mytracker_adapter.py`:

```python
"""
MyTracker adapter for AuditTrack.

Reads internal state from MyTracker WITHOUT modifying its behavior.
"""

from typing import List, Dict
from ..core.base import AuditableTracker
from ..core.schemas import (
    Detection,
    Track,
    CostMatrix,
    AssignmentResult,
    Match,
    UnmatchedTrack,
    UnmatchedDetection,
    LifecycleEvent,
)
import numpy as np


class MyTrackerAdapter(AuditableTracker):
    """Adapter for MyTracker."""

    def __init__(self, tracker):
        """
        Parameters
        ----------
        tracker : MyTracker
            An instance of the tracker to wrap.
        """
        self._tracker = tracker
        self._lifecycle_events: List[LifecycleEvent] = []

    def get_detections(self, frame_id: int) -> List[Detection]:
        """Read detections from the tracker's internal state."""
        raw_dets = self._tracker.last_detections  # adapt to your tracker
        return [
            Detection(
                detection_idx=i,
                bbox=tuple(d[:4]),
                confidence=float(d[4]),
                class_id=0,
            )
            for i, d in enumerate(raw_dets)
        ]

    def get_tracks(self) -> List[Track]:
        """Read all active tracks."""
        tracks = []
        for t in self._tracker.trackers:
            state = "confirmed" if t.hits >= 3 else "tentative"
            if t.time_since_update > 0:
                state = "lost"
            tracks.append(Track(
                track_id=t.id,
                state=state,
                bbox=tuple(t.get_state()[0]),
                predicted_bbox=tuple(t.predict()[0]),
                age=t.age,
                hits=t.hits,
                time_since_update=t.time_since_update,
            ))
        return tracks

    def get_cost_matrix(self) -> CostMatrix:
        """Read the actual cost matrix used for assignment."""
        iou_matrix = self._tracker.last_iou_matrix  # adapt to your tracker
        return CostMatrix(
            combined=iou_matrix,
            components={"iou": iou_matrix},
            weights={"iou": 1.0},
            track_ids=[t.id for t in self._tracker.trackers],
            detection_indices=list(range(len(self._tracker.last_detections))),
            stage=1,
        )

    def get_assignments(self) -> AssignmentResult:
        """Read match results from the last update."""
        matches = [
            Match(track_id=int(m[0]), detection_idx=int(m[1]),
                  cost=float(self._tracker.last_iou_matrix[m[0], m[1]]))
            for m in self._tracker.last_matches
        ]
        unmatched_tracks = [
            UnmatchedTrack(track_id=int(t))
            for t in self._tracker.last_unmatched_tracks
        ]
        unmatched_dets = [
            UnmatchedDetection(detection_idx=int(d))
            for d in self._tracker.last_unmatched_detections
        ]
        return AssignmentResult(
            matches=matches,
            unmatched_tracks=unmatched_tracks,
            unmatched_detections=unmatched_dets,
            stage=1,
            solver="hungarian",
        )

    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        """Return lifecycle events accumulated during the last update."""
        events = list(self._lifecycle_events)
        self._lifecycle_events.clear()
        return events

    def get_cost_component_names(self) -> List[str]:
        return ["iou"]

    def get_cost_weights(self) -> Dict[str, float]:
        return {"iou": 1.0}

    def get_assignment_stages(self) -> int:
        return 1
```

### Step 2: Register the Adapter

Add the import to `src/audittrack/adapters/__init__.py`:

```python
from .mytracker_adapter import MyTrackerAdapter
```

### Step 3: Validate the Adapter

Run the adapter validation protocol:

1. **Correctness**: Tracker output must be byte-identical with and without the adapter.
2. **Consistency**: `combined == sum(weights[k] * components[k])` within 1e-6.
3. **Completeness**: `len(matches) + len(unmatched_tracks) + len(unmatched_dets) == N_tracks + N_dets`.
4. **Overhead**: Less than 5% FPS reduction.

```python
# Quick consistency check
cm = adapter.get_cost_matrix()
reconstructed = sum(cm.weights[k] * cm.components[k] for k in cm.components)
assert np.allclose(cm.combined, reconstructed, atol=1e-6)

# Completeness check
ar = adapter.get_assignments()
tracks = adapter.get_tracks()
dets = adapter.get_detections(frame_id)
assert len(ar.matches) + len(ar.unmatched_tracks) == len(tracks)
# (approximately; unmatched_detections covers the detection side)
```

### Adapter Strategies

**Strategy A (preferred): Post-step reading.** After the tracker's `update()` call, read internal variables directly. No tracker modification required. Works when the tracker stores intermediate results (most do).

**Strategy B (fallback): Monkey-patching.** Wrap specific methods (e.g., `compute_cost_matrix()`) to capture data. Minimal, well-contained modification.

---

## 2. How to Extend the Failure Taxonomy

### Adding a New Failure Cause

1. Add the cause to `FailureCategory` enum in `src/audittrack/core/schemas.py`:

```python
class FailureCategory(Enum):
    # ... existing categories ...
    MY_NEW_CAUSE = auto()
```

2. Add the string name to `FAILURE_CAUSES` list in the same file:

```python
FAILURE_CAUSES: List[str] = [
    # ... existing causes ...
    "my_new_cause",
]
```

3. Add classification logic in `src/audittrack/core/failure.py`. Insert it at the appropriate priority position in the relevant method (`classify_idsw`, `classify_false_positive`, or `classify_false_negative`):

```python
def classify_idsw(self, error, gt, dets, audit):
    # ... existing checks at higher priority ...

    # N. My new cause -- describe when this triggers
    if some_condition:
        return (
            "my_new_cause",
            0.80,  # classification confidence
            f"evidence_string={value:.3f}",
        )

    # ... existing checks at lower priority ...
```

4. Add a test in `tests/test_failure.py` that verifies the new cause is classified correctly.

5. Update the `validate_taxonomy` feature matrix dimensions if needed (it reads from `FAILURE_CAUSES` automatically).

### Priority Order

The classification methods use a priority-order approach: the first matching condition wins. When adding a new cause, place it at the correct priority level:

- **IDSW/FRAG**: detection_miss > occlusion > motion_surprise > appearance_ambiguity > threshold_mismatch > confidence_drop
- **FP**: detector_hallucination > double_detection > background_confusion
- **FN**: detector_fn > association_fn

---

## 3. How to Add New Cost Components

### Scenario: Your tracker uses a custom cost (e.g., "motion")

1. No changes needed in the core framework. The `CostDecompositionEngine` handles unknown components automatically by assigning `DEFAULT_NEW_COMPONENT_WEIGHT = 0.10`.

2. In your adapter, report the component in `get_cost_matrix()`:

```python
def get_cost_matrix(self) -> CostMatrix:
    return CostMatrix(
        combined=total_cost,
        components={
            "iou": iou_costs,
            "motion": motion_costs,
        },
        weights={"iou": 0.6, "motion": 0.4},
        track_ids=track_ids,
        detection_indices=det_indices,
        stage=1,
    )

def get_cost_component_names(self) -> List[str]:
    return ["iou", "motion"]
```

3. Optionally, add the component to `BASE_WEIGHTS` in `src/audittrack/core/cost.py` for a more refined weight:

```python
BASE_WEIGHTS: Dict[str, float] = {
    "iou": 0.50,
    "appearance": 0.35,
    "confidence": 0.15,
    "motion": 0.20,  # new
}
```

4. Update `configs/weighting.yaml` to match.

---

## 4. Code Style and Testing Conventions

### Code Style

- **Python version**: 3.9+
- **Type hints**: Required for all public function signatures
- **Docstrings**: Google-style or NumPy-style, consistently within a module
- **Imports**: Group in order: stdlib, third-party, local (relative imports within the package)
- **Dataclasses**: Use `@dataclass` for data containers; provide defaults where sensible
- **Naming**: Classes in `PascalCase`, functions/variables in `snake_case`, constants in `UPPER_SNAKE_CASE`
- **Line length**: 100 characters maximum
- **No side effects on import**: Modules should not execute logic when imported

### Testing Conventions

- Test files live in `tests/` and mirror the source structure: `test_cost.py` tests `core/cost.py`
- Use pytest fixtures in `tests/conftest.py` for shared test data
- Every public class and function must have at least one test
- Test categories:
  - **Unit tests**: Isolated tests of a single class/function
  - **Integration tests**: End-to-end tests (mock tracker -> adapter -> engine -> JSONL)
  - **Validation tests**: Math correctness (e.g., weights sum to 1.0, IoU in [0,1])

### Running Tests

```bash
# All tests
pytest

# With coverage report
pytest --cov=audittrack --cov-report=term-missing

# Specific module
pytest tests/test_cost.py -v

# Stop at first failure
pytest -x
```

### Adding a New Test

```python
# tests/test_myfeature.py
import pytest
import numpy as np
from audittrack.core.schemas import Detection, Track

class TestMyFeature:
    def test_basic_case(self):
        """Test the basic happy path."""
        # Arrange
        det = Detection(detection_idx=0, bbox=(0, 0, 10, 10), confidence=0.9)
        # Act
        result = my_function(det)
        # Assert
        assert result == expected_value

    def test_edge_case(self):
        """Test with empty input."""
        result = my_function([])
        assert result == []
```

### Module Dependency Rules

The dependency graph must be respected:

```
schemas.py          <- LEAF (no internal deps)
base.py             <- depends on: schemas
cost.py             <- depends on: schemas, base
logger.py           <- depends on: schemas, cost
failure.py          <- depends on: schemas
explain.py          <- depends on: schemas, cost, failure
adapters/*          <- depends on: core.schemas, core.base
analysis/*          <- depends on: core.schemas, core.cost
profiling/overhead  <- standalone (no internal deps)
```

Do not introduce circular dependencies. If a new module needs types from two sibling modules, consider whether those types belong in `schemas.py` instead.
