"""
AuditTrack — Tracker-Agnostic Audit Framework for SORT-Family MOT.

Main exports:
  - AuditEngine: orchestrator that wraps any AuditableTracker
  - AuditableTracker: abstract base class for tracker adapters
  - AuditLogger: structured JSONL audit log writer
  - CostDecompositionEngine: capability-aware cost decomposition
  - FailureAttributor: 11-category failure classification
  - ExplanationGenerator: human-readable explanations
  - OverheadProfiler: per-component timing
"""

__version__ = "1.0.0"

from .core.base import AuditableTracker
from .core.schemas import (
    Detection,
    Track,
    CostMatrix,
    AssignmentResult,
    Match,
    UnmatchedTrack,
    UnmatchedDetection,
    LifecycleEvent,
    CostDecomposition,
    DecisionTrace,
    StageTrace,
    FailureRecord,
    LogLevel,
    FailureCategory,
    FAILURE_CAUSES,
)
from .core.cost import CostDecompositionEngine, compute_effective_weights
from .core.logger import AuditLogger
from .core.failure import FailureAttributor
from .core.explain import ExplanationGenerator
from .engine import AuditEngine
from .profiling.overhead import OverheadProfiler
