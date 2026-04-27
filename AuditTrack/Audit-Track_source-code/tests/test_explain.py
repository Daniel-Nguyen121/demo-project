"""Tests for explanation generator."""

import pytest
from audittrack.core.explain import ExplanationGenerator
from audittrack.core.schemas import (
    CostDecomposition, UnmatchedTrack, UnmatchedDetection,
    LifecycleEvent, FailureRecord, DecisionTrace, StageTrace,
)


class TestExplanationGenerator:
    @pytest.fixture
    def explainer(self):
        return ExplanationGenerator()

    def test_explain_match(self, explainer):
        decomp = CostDecomposition(
            track_id=7, detection_idx=3, frame_id=42, stage=1,
            component_costs={"iou": 0.15, "appearance": 0.22},
            component_weights={"iou": 0.588, "appearance": 0.412},
            weighted_costs={"iou": 0.088, "appearance": 0.091},
            final_cost=0.179,
            dominant_component="appearance",
            dominant_fraction=0.507,
            margin=0.12,
        )
        text = explainer.explain_match(decomp)
        assert "Track 7" in text
        assert "detection 3" in text
        assert "appearance" in text
        assert "0.12" in text

    def test_explain_unmatched_track(self, explainer):
        record = UnmatchedTrack(track_id=12, reason="cost_above_threshold",
                                best_candidate_cost=0.87, threshold=0.80)
        text = explainer.explain_unmatched_track(record)
        assert "Track 12" in text
        assert "cost_above_threshold" in text

    def test_explain_unmatched_detection(self, explainer):
        record = UnmatchedDetection(detection_idx=5, confidence=0.72,
                                    reason="no_track_in_gate", action="new_track")
        text = explainer.explain_unmatched_detection(record)
        assert "Detection 5" in text
        assert "new_track" in text

    def test_explain_lifecycle_event(self, explainer):
        event = LifecycleEvent(event_type="birth", track_id=25, frame_id=42,
                               reason="new_track", metadata={"source_det": 5})
        text = explainer.explain_lifecycle_event(event)
        assert "Track 25" in text
        assert "birth" in text

    def test_explain_failure(self, explainer):
        record = FailureRecord(
            frame_id=42, error_type="IDSW", track_id=5, gt_id=3,
            cause="appearance_ambiguity", confidence=0.82,
            evidence="app_cost_gap=0.02",
        )
        text = explainer.explain_failure(record)
        assert "IDSW" in text
        assert "appearance_ambiguity" in text

    def test_explain_frame(self, explainer):
        trace = DecisionTrace(
            frame_id=42, num_tracks=2, num_detections=3,
            stages=[StageTrace(
                stage=1,
                matches=[CostDecomposition(
                    track_id=1, detection_idx=0, final_cost=0.1,
                    weighted_costs={"iou": 0.1}, dominant_component="iou",
                    dominant_fraction=1.0, margin=0.5,
                )],
            )],
        )
        text = explainer.explain_frame(trace)
        assert "Frame 42" in text
        assert "1 matches" in text
