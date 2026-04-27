"""
Domain-aware explanation generator.

Wraps ExplanationGenerator with domain context.
All domain explanations are labeled correlation-based.

FAITHFULNESS DISCLAIMER: Domain explanations produced by this module reflect
observed co-occurrence of domain conditions and failure patterns. They are
CORRELATION-BASED, not structurally faithful (i.e., they do not prove causation).
"""

from __future__ import annotations

from typing import Optional, List

from ..core.explain import ExplanationGenerator
from ..core.schemas import DecisionTrace, FailureRecord
from .schemas import FrameDomainContext, SequenceDomainProfile, ParameterRecommendation


class DomainAwareExplainer:
    """
    Wraps ExplanationGenerator to add domain-conditioned explanation sections.

    Domain explanations are CORRELATION-BASED, not structurally faithful.
    Every domain explanation includes the disclaimer:
      faithfulness: correlation-based
    """

    FAITHFULNESS_DISCLAIMER = (
        "FAITHFULNESS: correlation-based — domain factors show observed co-occurrence "
        "with failure patterns. This does not imply causation."
    )

    def __init__(self):
        self._base = ExplanationGenerator()

    def explain_frame(self, trace: DecisionTrace) -> str:
        """Base frame explanation (no domain context)."""
        return self._base.explain_frame(trace)

    def explain_frame_with_domain(self, trace: DecisionTrace) -> str:
        """Frame explanation enriched with domain context."""
        base_text = self._base.explain_frame(trace)

        dc = getattr(trace, "domain_context", None)
        if dc is None:
            return base_text

        domain_lines = [
            "",
            "  [DOMAIN CONTEXT]",
            "  faithfulness: correlation-based",
        ]

        # Tier A summary — scene/density
        if getattr(dc, "detection_count", None) is not None:
            domain_lines.append(
                f"  density: {dc.detection_count} detections, "
                f"crowding_score={getattr(dc, 'crowding_score', None)}, "
                f"low_margin_frac={getattr(dc, 'low_margin_fraction', None)}"
            )

        # Tier A summary — detector quality
        if getattr(dc, "mean_detection_confidence", None) is not None:
            domain_lines.append(
                f"  detector: conf_mean={dc.mean_detection_confidence:.3f}, "
                f"low_conf_ratio={getattr(dc, 'low_confidence_ratio', None)}, "
                f"small_obj_ratio={getattr(dc, 'small_object_ratio', None)}"
            )

        # Tier A summary — motion
        if getattr(dc, "median_object_speed", None) is not None:
            domain_lines.append(
                f"  motion: speed_median={dc.median_object_speed:.1f}px/f, "
                f"mahal_mean={getattr(dc, 'mahal_mean', None)}"
            )

        # Tier B summary — illumination
        if getattr(dc, "brightness_mean", None) is not None:
            domain_lines.append(
                f"  illumination: brightness_mean={dc.brightness_mean:.3f}, "
                f"sharpness={getattr(dc, 'sharpness_laplacian', None)}, "
                f"fog_proxy={getattr(dc, 'fog_haze_proxy', None)}, "
                f"night_proxy={getattr(dc, 'night_proxy', None)}"
            )

        return base_text + "\n" + "\n".join(domain_lines)

    def explain_failure(self, record: FailureRecord) -> str:
        """Base failure explanation (no domain context)."""
        return self._base.explain_failure(record)

    def explain_failure_with_domain(self, record: FailureRecord) -> str:
        """Failure explanation enriched with domain context."""
        base_text = self._base.explain_failure(record)

        dc = getattr(record, "domain_context", None)
        if dc is None:
            return base_text

        domain_lines = [
            "",
            "  [DOMAIN at failure] faithfulness: correlation-based",
            (
                f"  crowding={getattr(dc, 'crowding_score', None)}, "
                f"brightness_mean={getattr(dc, 'brightness_mean', None)}, "
                f"fog_proxy={getattr(dc, 'fog_haze_proxy', None)}, "
                f"median_speed={getattr(dc, 'median_object_speed', None)}"
            ),
        ]

        return base_text + "\n" + "\n".join(domain_lines)

    def summarize_with_recommendations(
        self,
        traces: List[DecisionTrace],
        recommendations: Optional[List[ParameterRecommendation]] = None,
    ) -> str:
        """Sequence-level summary with domain context and recommendations."""
        summary = self._base.summarize_sequence(traces)
        lines = [
            f"Sequence summary: {summary['total_frames']} frames, "
            f"{summary['total_matches']} matches",
            f"  mean_margin={summary['mean_margin']:.3f}, "
            f"std_margin={summary['std_margin']:.3f}, "
            f"low_margin_frac={summary['low_margin_fraction']:.3f}",
            f"  dominant_components: {summary['dominant_component_distribution']}",
            "",
            self.FAITHFULNESS_DISCLAIMER,
        ]

        if recommendations:
            lines.append("")
            lines.append("[PARAMETER RECOMMENDATIONS] (hypothesis-based, not guaranteed)")
            for rec in recommendations:
                lines.append(
                    f"  {rec.parameter}: {rec.suggested_value} "
                    f"[{rec.evidence_level}, conf={rec.confidence:.2f}]"
                )
                lines.append(f"    trigger: {rec.trigger_condition}")
                if rec.risk:
                    lines.append(f"    risk: {rec.risk}")
                if rec.theory_reference:
                    lines.append(f"    ref: {rec.theory_reference}")

        return "\n".join(lines)
