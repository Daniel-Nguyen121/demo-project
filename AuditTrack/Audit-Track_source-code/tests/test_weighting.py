"""Tests for capability-aware weighting math."""

import pytest
from audittrack.core.cost import compute_effective_weights, BASE_WEIGHTS


class TestWeightingFormulas:
    """Verify Section 5 of WEIGHTING_FORMULAS.md."""

    def test_sort_weights(self):
        """S_SORT = {iou}, Z=0.50, w_iou=1.000"""
        w = compute_effective_weights(["iou"])
        assert abs(w["iou"] - 1.0) < 1e-6

    def test_deepsort_weights(self):
        """S_DeepSORT = {iou, appearance}, Z=0.85"""
        w = compute_effective_weights(["iou", "appearance"])
        assert abs(w["iou"] - 0.588) < 1e-2
        assert abs(w["appearance"] - 0.412) < 1e-2

    def test_ocsort_weights(self):
        """S_OCSORT = {iou}"""
        w = compute_effective_weights(["iou"])
        assert abs(w["iou"] - 1.0) < 1e-6

    def test_bytetrack_weights(self):
        """S_ByteTrack = {iou}"""
        w = compute_effective_weights(["iou"])
        assert abs(w["iou"] - 1.0) < 1e-6

    def test_botsort_weights(self):
        """S_BoTSORT = {iou, appearance}"""
        w = compute_effective_weights(["iou", "appearance"])
        assert abs(w["iou"] - 0.588) < 1e-2
        assert abs(w["appearance"] - 0.412) < 1e-2

    def test_strongsort_weights(self):
        """S_StrongSORT = {iou, appearance}"""
        w = compute_effective_weights(["iou", "appearance"])
        assert abs(w["iou"] - 0.588) < 1e-2

    def test_deep_ocsort_weights(self):
        """S_DeepOCSORT = {iou, appearance}"""
        w = compute_effective_weights(["iou", "appearance"])
        assert abs(w["appearance"] - 0.412) < 1e-2

    def test_all_components_no_renorm(self):
        """When all 3 base components available, Z=1.0, no renormalization."""
        w = compute_effective_weights(["iou", "appearance", "confidence"])
        for k, v in BASE_WEIGHTS.items():
            assert abs(w[k] - v) < 1e-6
