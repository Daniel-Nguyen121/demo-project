"""Tests for cost decomposition engine."""

import numpy as np
import pytest

from audittrack.core.cost import CostDecompositionEngine, compute_effective_weights, BASE_WEIGHTS
from audittrack.core.schemas import CostMatrix, AssignmentResult, Match


class TestEffectiveWeights:
    def test_iou_only(self):
        """SORT: {iou} -> w_iou = 1.0"""
        w = compute_effective_weights(["iou"])
        assert abs(w["iou"] - 1.0) < 1e-6

    def test_iou_appearance(self):
        """DeepSORT: {iou, appearance} -> w_iou=0.588, w_app=0.412"""
        w = compute_effective_weights(["iou", "appearance"])
        assert abs(w["iou"] - 0.50 / 0.85) < 1e-3
        assert abs(w["appearance"] - 0.35 / 0.85) < 1e-3

    def test_all_three(self):
        """All components: weights unchanged (Z=1.0)"""
        w = compute_effective_weights(["iou", "appearance", "confidence"])
        assert abs(w["iou"] - 0.50) < 1e-6
        assert abs(w["appearance"] - 0.35) < 1e-6
        assert abs(w["confidence"] - 0.15) < 1e-6

    def test_weights_sum_to_one(self):
        for components in [["iou"], ["iou", "appearance"], ["iou", "appearance", "confidence"]]:
            w = compute_effective_weights(components)
            assert abs(sum(w.values()) - 1.0) < 1e-6

    def test_unknown_component(self):
        """New component gets default weight."""
        w = compute_effective_weights(["iou", "social_force"])
        assert "social_force" in w
        assert abs(sum(w.values()) - 1.0) < 1e-6

    def test_relative_ordering_preserved(self):
        """Within available set, relative ordering is preserved."""
        w = compute_effective_weights(["iou", "appearance"])
        assert w["iou"] > w["appearance"]


class TestDecomposeFrame:
    def test_basic_decomposition(self, sample_cost_matrix, sample_assignments):
        engine = CostDecompositionEngine()
        stage_trace = engine.decompose_frame(sample_cost_matrix, sample_assignments, frame_id=0)

        assert len(stage_trace.matches) == 2
        assert stage_trace.stage == 1

        # Check first match
        m0 = stage_trace.matches[0]
        assert m0.track_id == 1
        assert m0.detection_idx == 0
        assert m0.dominant_component in ("iou", "appearance")
        assert 0 < m0.dominant_fraction <= 1.0

    def test_margin_computation(self, sample_cost_matrix, sample_assignments):
        engine = CostDecompositionEngine()
        margins = engine.compute_margins(sample_cost_matrix, sample_assignments)

        # Both matches should have margins
        assert (1, 0) in margins
        assert (2, 1) in margins

        # Margin should be non-negative
        for key, (margin, sb_id, sb_type) in margins.items():
            assert margin >= 0 or margin == float("inf")
