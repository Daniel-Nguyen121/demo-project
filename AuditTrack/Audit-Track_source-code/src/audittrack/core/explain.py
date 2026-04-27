"""
Explanation Generator — produces human-readable explanations from audit records.
"""

from typing import List, Dict, Optional

from .schemas import (
    CostDecomposition,
    UnmatchedTrack,
    UnmatchedDetection,
    LifecycleEvent,
    FailureRecord,
    DecisionTrace,
    StageTrace,
)


class ExplanationGenerator:
    """Generates human-readable explanations from audit records."""

    def explain_match(self, decomp: CostDecomposition) -> str:
        """
        Explain a matched (track, detection) pair.

        Example output:
          Track 7 matched detection 3 (cost=0.152). Dominant: appearance (50.7%). Margin: 0.12.
          Breakdown: appearance=0.077, iou=0.075.
        """
        parts = []
        for comp, cost in sorted(decomp.weighted_costs.items(), key=lambda x: -x[1]):
            pct = (cost / decomp.final_cost * 100) if decomp.final_cost > 0 else 0
            parts.append(f"{comp}={cost:.3f} ({pct:.0f}%)")

        margin_str = f"{decomp.margin:.3f}" if decomp.margin < float("inf") else "inf"

        return (
            f"Track {decomp.track_id} matched detection {decomp.detection_idx} "
            f"(cost={decomp.final_cost:.3f}). "
            f"Dominant: {decomp.dominant_component} ({decomp.dominant_fraction:.1%}). "
            f"Margin: {margin_str}. "
            f"Breakdown: {', '.join(parts)}."
        )

    def explain_unmatched_track(self, record: UnmatchedTrack) -> str:
        """Explain why a track was not matched."""
        msg = f"Track {record.track_id} unmatched (reason: {record.reason})"
        if record.best_candidate_cost is not None:
            msg += f". Best candidate cost: {record.best_candidate_cost:.3f}"
            if record.threshold > 0:
                msg += f" (threshold: {record.threshold:.3f})"
        return msg

    def explain_unmatched_detection(self, record: UnmatchedDetection) -> str:
        """Explain why a detection was not matched."""
        msg = (
            f"Detection {record.detection_idx} unmatched "
            f"(reason: {record.reason}, confidence: {record.confidence:.2f})"
        )
        if record.action:
            msg += f". Action: {record.action}"
        return msg

    def explain_lifecycle_event(self, event: LifecycleEvent) -> str:
        """Explain a track lifecycle event."""
        msg = f"Track {event.track_id}: {event.event_type}"
        if event.reason:
            msg += f" — {event.reason}"
        if event.metadata:
            details = ", ".join(f"{k}={v}" for k, v in event.metadata.items())
            msg += f" [{details}]"
        return msg

    def explain_failure(self, record: FailureRecord) -> str:
        """Explain a classified tracking error."""
        return (
            f"Frame {record.frame_id}: {record.error_type} on "
            f"track {record.track_id} (GT {record.gt_id}). "
            f"Cause: {record.cause} (confidence: {record.confidence:.2f}). "
            f"Evidence: {record.evidence}"
        )

    def explain_frame(self, trace: DecisionTrace) -> str:
        """Produce a multi-line explanation for an entire frame."""
        lines = [
            f"Frame {trace.frame_id}: "
            f"{trace.num_tracks} tracks, {trace.num_detections} detections"
        ]

        for st in trace.stages:
            lines.append(f"  Stage {st.stage}: "
                         f"{len(st.matches)} matches, "
                         f"{len(st.unmatched_tracks)} unmatched tracks, "
                         f"{len(st.unmatched_detections)} unmatched detections")
            for m in st.matches:
                lines.append(f"    - {self.explain_match(m)}")
            for u in st.unmatched_tracks:
                lines.append(f"    - {self.explain_unmatched_track(u)}")
            for u in st.unmatched_detections:
                lines.append(f"    - {self.explain_unmatched_detection(u)}")

        for ev in trace.births + trace.deaths + trace.confirmations:
            lines.append(f"  * {self.explain_lifecycle_event(ev)}")

        return "\n".join(lines)

    def summarize_sequence(self, traces: List[DecisionTrace]) -> Dict:
        """Aggregate statistics across a full sequence of frames."""
        total_matches = 0
        total_unmatched_tracks = 0
        total_unmatched_dets = 0
        dominant_counts: Dict[str, int] = {}
        margins: List[float] = []

        for trace in traces:
            for st in trace.stages:
                for m in st.matches:
                    total_matches += 1
                    dom = m.dominant_component
                    dominant_counts[dom] = dominant_counts.get(dom, 0) + 1
                    if m.margin < float("inf"):
                        margins.append(m.margin)
                total_unmatched_tracks += len(st.unmatched_tracks)
                total_unmatched_dets += len(st.unmatched_detections)

        import numpy as np
        margin_arr = np.array(margins) if margins else np.array([0.0])

        return {
            "total_frames": len(traces),
            "total_matches": total_matches,
            "total_unmatched_tracks": total_unmatched_tracks,
            "total_unmatched_dets": total_unmatched_dets,
            "dominant_component_distribution": dominant_counts,
            "mean_margin": float(np.mean(margin_arr)),
            "std_margin": float(np.std(margin_arr)),
            "low_margin_fraction": float(np.mean(margin_arr < 0.1)) if len(margins) > 0 else 0.0,
        }
