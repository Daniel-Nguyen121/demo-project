"""
Domain-conditioned failure analysis.

Computes domain-stratified failure rates (failures per frame, NOT probabilities).

All domain explanations produced by this class are CORRELATION-BASED,
not structurally faithful. They reflect observed co-occurrence patterns,
not causal mechanisms.
"""

from __future__ import annotations

import numpy as np
from typing import List, Optional, Dict

from ..core.schemas import FailureRecord, DecisionTrace, FAILURE_CAUSES
from .schemas import FrameDomainContext, SequenceDomainProfile, DomainMetadata


def _safe_mean(vals: list) -> Optional[float]:
    """Mean of non-None values; None if empty."""
    v = [x for x in vals if x is not None]
    return float(np.mean(v)) if v else None


def _safe_std(vals: list) -> Optional[float]:
    """Std of non-None values; None if empty."""
    v = [x for x in vals if x is not None]
    return float(np.std(v)) if v else None


def _safe_max(vals: list) -> Optional[int]:
    """Max of non-None values; None if empty."""
    v = [x for x in vals if x is not None]
    return int(np.max(v)) if v else None


class DomainConditionedAnalyzer:
    """
    Compute domain-stratified failure rates from paired records and traces.

    All domain explanations produced by this class are CORRELATION-BASED,
    not structurally faithful. They reflect observed co-occurrence patterns,
    not causal mechanisms.
    """

    def compute_sequence_profile(
        self,
        traces: List[DecisionTrace],
        records: Optional[List[FailureRecord]] = None,
        metadata: Optional[DomainMetadata] = None,
        tracker_name: str = "",
    ) -> SequenceDomainProfile:
        """Aggregate FrameDomainContext statistics across a sequence."""
        domain_contexts: List[FrameDomainContext] = [
            t.domain_context for t in traces  # type: ignore[misc]
            if t.domain_context is not None
        ]

        n_total = len(traces)
        n_with_domain = len(domain_contexts)

        if not domain_contexts:
            return SequenceDomainProfile(
                tracker_name=tracker_name or (metadata.tracker_name if metadata else None),
                dataset_name=metadata.dataset_name if metadata else None,
                sequence_name=metadata.sequence_name if metadata else None,
                n_frames_with_domain=0,
                n_frames_total=n_total,
                metadata=metadata,
            )

        # ---- Density aggregates ----
        det_counts = [dc.detection_count for dc in domain_contexts]
        crowding = [dc.crowding_score for dc in domain_contexts]
        object_densities = [dc.object_density for dc in domain_contexts]
        rel_densities = [dc.relative_detection_density for dc in domain_contexts]
        low_margins = [dc.low_margin_fraction for dc in domain_contexts]
        ambiguity_rates = [dc.assignment_ambiguity_rate for dc in domain_contexts]

        # ---- Occlusion aggregates ----
        bbox_overlaps = [dc.bbox_overlap_rate for dc in domain_contexts]
        occl_03 = [dc.occlusion_iou_ratio_03 for dc in domain_contexts]
        occl_05 = [dc.occlusion_iou_ratio_05 for dc in domain_contexts]
        gt_occl = [dc.gt_occlusion_ratio for dc in domain_contexts]

        # Per-track occlusion streak mean (across all tracks in all frames)
        streak_vals = []
        for dc in domain_contexts:
            for tlc in dc.track_local_contexts:
                if tlc.occlusion_streak_duration is not None:
                    streak_vals.append(float(tlc.occlusion_streak_duration))

        # ---- Illumination aggregates ----
        brightness = [dc.brightness_mean for dc in domain_contexts]
        brightness_stds = [dc.brightness_std for dc in domain_contexts]
        rms_contrasts = [dc.rms_contrast for dc in domain_contexts]
        sharpness = [dc.sharpness_laplacian for dc in domain_contexts]
        fog = [dc.fog_haze_proxy for dc in domain_contexts]
        rain = [dc.rain_proxy for dc in domain_contexts]
        night = [dc.night_proxy for dc in domain_contexts]

        # ---- Motion aggregates ----
        speeds = [dc.median_object_speed for dc in domain_contexts]
        accels = [dc.median_object_acceleration for dc in domain_contexts]
        of_mag = [dc.global_optical_flow_magnitude for dc in domain_contexts]
        mahal_means = [dc.mahal_mean for dc in domain_contexts]
        mahal_gated = [dc.mahal_gated_frac for dc in domain_contexts]

        # ---- Detector aggregates ----
        conf_means = [dc.mean_detection_confidence for dc in domain_contexts]
        low_conf = [dc.low_confidence_ratio for dc in domain_contexts]
        high_conf = [dc.high_confidence_ratio for dc in domain_contexts]
        small_obj = [dc.small_object_ratio for dc in domain_contexts]
        recall_prx = [dc.recall_proxy for dc in domain_contexts]

        # ---- ReID aggregates ----
        disc = [dc.appearance_discriminability for dc in domain_contexts]
        intra_var = [dc.appearance_intra_track_variance for dc in domain_contexts]

        # ---- Failure rate aggregates ----
        failure_rates: Optional[Dict[str, float]] = None
        dominant_failure_cause: Optional[str] = None
        if records:
            frame_ids_with_domain = {t.frame_id for t in traces if t.domain_context is not None}
            cause_counts: Dict[str, int] = {}
            for rec in records:
                if rec.frame_id in frame_ids_with_domain:
                    cause_counts[rec.cause] = cause_counts.get(rec.cause, 0) + 1
            if cause_counts and n_with_domain > 0:
                failure_rates = {c: cause_counts.get(c, 0) / n_with_domain for c in FAILURE_CAUSES}
                dominant_failure_cause = max(cause_counts, key=cause_counts.get)

        return SequenceDomainProfile(
            tracker_name=tracker_name or (metadata.tracker_name if metadata else None),
            dataset_name=metadata.dataset_name if metadata else None,
            sequence_name=metadata.sequence_name if metadata else None,
            n_frames_with_domain=n_with_domain,
            n_frames_total=n_total,
            # Density
            mean_detection_count=_safe_mean(det_counts),
            std_detection_count=_safe_std(det_counts),
            max_detection_count=_safe_max(det_counts),
            mean_crowding_score=_safe_mean(crowding),
            std_crowding_score=_safe_std(crowding),
            mean_object_density=_safe_mean(object_densities),
            std_object_density=_safe_std(object_densities),
            mean_relative_detection_density=_safe_mean(rel_densities),
            std_relative_detection_density=_safe_std(rel_densities),
            mean_low_margin_fraction=_safe_mean(low_margins),
            std_low_margin_fraction=_safe_std(low_margins),
            mean_assignment_ambiguity_rate=_safe_mean(ambiguity_rates),
            # Occlusion
            mean_bbox_overlap_rate=_safe_mean(bbox_overlaps),
            std_bbox_overlap_rate=_safe_std(bbox_overlaps),
            mean_occlusion_iou_ratio_03=_safe_mean(occl_03),
            mean_occlusion_iou_ratio_05=_safe_mean(occl_05),
            mean_gt_occlusion_ratio=_safe_mean(gt_occl),
            mean_occlusion_streak_duration=_safe_mean(streak_vals) if streak_vals else None,
            # Illumination
            mean_brightness_mean=_safe_mean(brightness),
            std_brightness_mean=_safe_std(brightness),
            mean_brightness_std=_safe_mean(brightness_stds),
            mean_rms_contrast=_safe_mean(rms_contrasts),
            mean_sharpness_laplacian=_safe_mean(sharpness),
            std_sharpness_laplacian=_safe_std(sharpness),
            mean_fog_haze_proxy=_safe_mean(fog),
            mean_rain_proxy=_safe_mean(rain),
            mean_night_proxy=_safe_mean(night),
            # Motion
            mean_median_object_speed=_safe_mean(speeds),
            std_median_object_speed=_safe_std(speeds),
            mean_median_object_acceleration=_safe_mean(accels),
            mean_global_optical_flow_magnitude=_safe_mean(of_mag),
            std_global_optical_flow_magnitude=_safe_std(of_mag),
            mean_mahal_mean=_safe_mean(mahal_means),
            mean_mahal_gated_frac=_safe_mean(mahal_gated),
            # Detector
            mean_detection_confidence=_safe_mean(conf_means),
            mean_low_confidence_ratio=_safe_mean(low_conf),
            mean_high_confidence_ratio=_safe_mean(high_conf),
            mean_small_object_ratio=_safe_mean(small_obj),
            mean_recall_proxy=_safe_mean(recall_prx),
            # ReID
            mean_appearance_discriminability=_safe_mean(disc),
            mean_appearance_intra_variance=_safe_mean(intra_var),
            # Failures
            failure_rates=failure_rates,
            dominant_failure_cause=dominant_failure_cause,
            metadata=metadata,
        )

    def stratify_by_feature(
        self,
        records: List[FailureRecord],
        traces: List[DecisionTrace],
        feature_name: str,
        n_bins: int = 3,
    ) -> Dict[str, Dict[str, float]]:
        """
        Compute failure_rate_per_frame for each failure cause stratified by feature bin.

        Returns dict: bin_label -> {cause: failure_rate_per_frame, "n_frames": int,
                                    "n_failures": int, "faithfulness": str}

        failure_rate_per_frame = total failure events of this cause / n_frames in bin.
        This is a rate (failures per frame), NOT a probability. Values can exceed 1.0
        when multiple failures of the same cause occur on the same frame (which is common
        in crowded bins). Do NOT interpret these values as P(F_k | bin).

        NOTE: correlation-based only. Do not interpret as causal.
        NOTE: FailureRecords whose frame_id is not found in any trace are silently dropped.
        NOTE: Returns empty dict if feature has no variation (cannot stratify).
        """
        # Build frame_id -> domain_context mapping
        frame_to_ctx: Dict[int, object] = {}
        for t in traces:
            if t.domain_context is not None:
                frame_to_ctx[t.frame_id] = t.domain_context

        # Extract feature values for each trace
        feature_values = []
        for t in traces:
            ctx = frame_to_ctx.get(t.frame_id)
            if ctx is not None:
                val = getattr(ctx, feature_name, None)
                feature_values.append(val)
            else:
                feature_values.append(None)

        valid_vals = [v for v in feature_values if v is not None]
        if len(valid_vals) < n_bins * 2:
            return {}

        # Returns empty dict if feature has no variation (cannot stratify).
        # All-identical values produce degenerate percentile edges and put every
        # frame into bin 0, leaving all other bins empty without any cause keys.
        if len(set(valid_vals)) < 2:
            return {}

        # Compute bin edges using percentiles
        edges = np.percentile(valid_vals, np.linspace(0, 100, n_bins + 1))
        edges[0] -= 1e-9
        edges[-1] += 1e-9

        # Map traces to bins
        frame_bins: Dict[int, int] = {}
        for t, val in zip(traces, feature_values):
            if val is not None:
                bin_idx = int(np.searchsorted(edges[1:], val))
                bin_idx = min(bin_idx, n_bins - 1)
                frame_bins[t.frame_id] = bin_idx

        # Count frames per bin
        bin_frame_counts: Dict[int, int] = {i: 0 for i in range(n_bins)}
        for t in traces:
            bin_idx = frame_bins.get(t.frame_id)
            if bin_idx is not None:
                bin_frame_counts[bin_idx] += 1

        # Count failures per bin per cause
        bin_cause_counts: Dict[int, Dict[str, int]] = {i: {} for i in range(n_bins)}
        for rec in records:
            bin_idx = frame_bins.get(rec.frame_id)
            if bin_idx is not None:
                counts = bin_cause_counts[bin_idx]
                counts[rec.cause] = counts.get(rec.cause, 0) + 1

        # Compute failure_rate_per_frame (failures per frame, NOT a probability).
        # Multiple failures can occur on the same frame, so values CAN exceed 1.0.
        result = {}
        for bin_idx in range(n_bins):
            lo = edges[bin_idx]
            hi = edges[bin_idx + 1]
            label = f"{feature_name}=[{lo:.3f},{hi:.3f}]"
            n_frames = bin_frame_counts[bin_idx]
            n_failures_in_bin = sum(bin_cause_counts[bin_idx].values())
            rates: Dict[str, object] = {
                "n_frames": n_frames,
                "n_failures": n_failures_in_bin,
                "faithfulness": "correlation-based",
            }
            if n_frames > 0:
                for cause in FAILURE_CAUSES:
                    count = bin_cause_counts[bin_idx].get(cause, 0)
                    # failure_rate_per_frame: total failure events / n_frames.
                    # This rate can exceed 1.0 when >1 failure occurs per frame.
                    # Do NOT interpret as a probability.
                    rates[cause] = count / n_frames
            result[label] = rates

        return result
