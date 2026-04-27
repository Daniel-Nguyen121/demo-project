"""
AuditEngine — main orchestrator that wraps any AuditableTracker.

The engine:
  1. Calls the tracker's methods to get detections, tracks, cost matrices, assignments
  2. Decomposes costs using the CostDecompositionEngine
  3. Logs DecisionTrace records via AuditLogger
  4. Collects frame audit data for downstream analysis

Usage::

    adapter = SORTAdapter(sort_tracker)
    logger = AuditLogger(...)
    engine = AuditEngine(adapter, logger)

    engine.start(config={...})
    for frame_id, raw_detections in enumerate(detection_stream):
        # Tracker processes the frame externally
        tracker.update(raw_detections)
        # Engine reads and audits
        trace = engine.audit_frame(frame_id)
    engine.finish()
"""

import time
from typing import List, Optional, Dict

from .core.schemas import (
    DecisionTrace,
    StageTrace,
    CostDecomposition,
    LogLevel,
)
from .core.base import AuditableTracker
from .core.cost import CostDecompositionEngine
from .core.logger import AuditLogger
from .core.explain import ExplanationGenerator
from .profiling.overhead import OverheadProfiler


class AuditEngine:
    """
    Main AuditTrack engine.

    Wraps an AuditableTracker adapter and produces structured audit output.
    """

    def __init__(
        self,
        tracker: AuditableTracker,
        logger: AuditLogger,
        cost_engine: Optional[CostDecompositionEngine] = None,
    ):
        self.tracker = tracker
        self.logger = logger
        self.cost_engine = cost_engine or CostDecompositionEngine()
        self.explainer = ExplanationGenerator()
        self.profiler = OverheadProfiler()

        # Pre-compute effective weights for this tracker
        self.effective_weights = self.cost_engine.effective_weights(
            tracker.get_cost_component_names()
        )

        # Accumulated traces for sequence-level analysis
        self.frame_traces: List[DecisionTrace] = []
        self._start_time: float = 0.0

    def start(self, config: Optional[Dict] = None) -> None:
        """Initialize the audit session and write the log header."""
        self._start_time = time.perf_counter()
        self.logger.open()
        self.logger.log_header(config=config)

    def finish(self) -> None:
        """Finalize the audit session and write the log footer."""
        elapsed = time.perf_counter() - self._start_time
        total_matches = sum(
            len(m)
            for trace in self.frame_traces
            for st in trace.stages
            for m in [st.matches]
        )
        self.logger.log_footer(
            total_frames=len(self.frame_traces),
            total_matches=total_matches,
            processing_time=elapsed,
        )
        self.logger.close()

    def audit_frame(self, frame_id: int, domain_context: object = None) -> DecisionTrace:
        """
        Read the tracker's state for the current frame and produce a DecisionTrace.

        The tracker must have already processed this frame (predict + update).
        The engine only reads — it does not drive the tracker.

        Parameters
        ----------
        frame_id : int
            Current frame number.

        Returns
        -------
        DecisionTrace
            Complete audit record for this frame.
        """
        t_audit_start = time.perf_counter()
        self.profiler.start_frame()

        # ----- read tracker state -----
        self.profiler.start_component("read_state")
        tracks = self.tracker.get_tracks()
        detections = self.tracker.get_detections(frame_id)
        lifecycle_events = self.tracker.get_track_lifecycle_events()
        self.profiler.end_component("read_state")

        # Classify tracks by state
        confirmed = [t for t in tracks if t.state == "confirmed"]
        tentative = [t for t in tracks if t.state == "tentative"]
        lost = [t for t in tracks if t.state == "lost"]

        # ----- cost decomposition per stage -----
        self.profiler.start_component("decompose")
        num_stages = self.tracker.get_assignment_stages()
        stages: List[StageTrace] = []

        # Read cost matrix and assignments
        # For multi-stage trackers, get_cost_matrix() / get_assignments()
        # should return data for the most recent processing.
        # A more complete implementation would iterate over stages.
        try:
            cost_matrix = self.tracker.get_cost_matrix()
            assignments = self.tracker.get_assignments()
            stage_trace = self.cost_engine.decompose_frame(
                cost_matrix, assignments, frame_id
            )
            stages.append(stage_trace)
        except Exception:
            # Graceful fallback if cost matrix is not available
            pass

        self.profiler.end_component("decompose")

        # ----- build decision trace -----
        births = [e for e in lifecycle_events if e.event_type == "birth"]
        deaths = [e for e in lifecycle_events if e.event_type == "death"]
        confirmations = [e for e in lifecycle_events if e.event_type == "confirm"]

        audit_overhead_ms = (time.perf_counter() - t_audit_start) * 1000.0

        trace = DecisionTrace(
            frame_id=frame_id,
            timestamp=time.time(),
            tracker_name=self.tracker.__class__.__name__,
            num_detections=len(detections),
            num_tracks=len(tracks),
            num_confirmed_tracks=len(confirmed),
            num_tentative_tracks=len(tentative),
            num_lost_tracks=len(lost),
            stages=stages,
            births=births,
            deaths=deaths,
            confirmations=confirmations,
            audit_overhead_ms=audit_overhead_ms,
            domain_context=domain_context,
        )

        # ----- log -----
        self.profiler.start_component("log")
        self.logger.log_frame(trace)
        self.profiler.end_component("log")

        self.profiler.end_frame()
        self.frame_traces.append(trace)
        return trace

    def get_summary(self) -> Dict:
        """Return sequence-level summary statistics."""
        return self.explainer.summarize_sequence(self.frame_traces)
