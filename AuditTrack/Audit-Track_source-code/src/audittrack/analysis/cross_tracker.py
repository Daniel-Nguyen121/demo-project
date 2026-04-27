"""
Cross-Tracker Comparison — compares failure profiles and cost structures
across multiple trackers on the same sequences.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import json
from pathlib import Path

import numpy as np


@dataclass
class CrossTrackerProfile:
    """Aggregated profile for a single tracker on a single sequence."""
    tracker_name: str
    dataset: str
    sequence: str

    # Tracking metrics (from TrackEval)
    hota: float = 0.0
    mota: float = 0.0
    idf1: float = 0.0
    idsw: int = 0
    frag: int = 0
    fp: int = 0
    fn: int = 0

    # Failure distribution
    failure_counts: Dict[str, int] = field(default_factory=dict)
    failure_fractions: Dict[str, float] = field(default_factory=dict)

    # Cost structure
    cost_components: List[str] = field(default_factory=list)
    mean_dominant_component: str = ""
    mean_margin: float = 0.0
    low_margin_fraction: float = 0.0


class CrossTrackerComparator:
    """
    Compares failure profiles across multiple trackers on the same sequences.

    Produces:
      - Invariant failures (consistent across all trackers = detector-caused)
      - Tracker-specific failures (varying = association-caused)
      - Observation / attribution / recommendation triples
    """

    def __init__(self, profiles: List[CrossTrackerProfile]):
        self.profiles = profiles

    def compare(self) -> Dict:
        """
        Produce cross-tracker comparison JSON.

        Returns a dictionary matching the CrossTrackerComparison schema
        from AUDIT_OUTPUT_SPEC.md Section 7.
        """
        if not self.profiles:
            return {}

        dataset = self.profiles[0].dataset
        sequence = self.profiles[0].sequence

        trackers_data = []
        for p in self.profiles:
            trackers_data.append({
                "name": p.tracker_name,
                "cost_components": p.cost_components,
                "tracking_metrics": {
                    "hota": p.hota,
                    "mota": p.mota,
                    "idf1": p.idf1,
                    "idsw": p.idsw,
                },
                "failure_profile": p.failure_fractions,
                "association_quality": {
                    "mean_margin": p.mean_margin,
                    "low_margin_fraction": p.low_margin_fraction,
                },
            })

        insights = self.generate_insights()

        invariant, tracker_specific = self._classify_failure_invariance()

        return {
            "type": "cross_tracker_comparison",
            "dataset": dataset,
            "sequence": sequence,
            "trackers": trackers_data,
            "cross_tracker_insights": insights,
            "invariant_failures": invariant,
            "tracker_specific_failures": tracker_specific,
        }

    def generate_insights(self) -> List[Dict]:
        """Generate observation / attribution / recommendation triples."""
        insights: List[Dict] = []

        if len(self.profiles) < 2:
            return insights

        # Insight: IDSW comparison
        sorted_by_idsw = sorted(self.profiles, key=lambda p: p.idsw)
        best = sorted_by_idsw[0]
        worst = sorted_by_idsw[-1]
        if worst.idsw > 0 and best.idsw > 0:
            ratio = worst.idsw / best.idsw
            if ratio > 1.5:
                insights.append({
                    "observation": (
                        f"{worst.tracker_name} has {ratio:.1f}x more IDSW "
                        f"than {best.tracker_name} on {best.sequence}"
                    ),
                    "attribution": self._attribute_idsw_difference(best, worst),
                    "recommendation": (
                        f"Consider {best.tracker_name}'s approach for reducing identity switches"
                    ),
                })

        # Insight: detection_miss dominance
        dm_fracs = [p.failure_fractions.get("detection_miss", 0) for p in self.profiles]
        if all(f > 0.3 for f in dm_fracs):
            insights.append({
                "observation": (
                    f"detection_miss is the dominant failure cause across ALL trackers "
                    f"({min(dm_fracs):.0%}-{max(dm_fracs):.0%})"
                ),
                "attribution": "Detector limitations, not association logic, are the primary bottleneck",
                "recommendation": "Improving the detector will benefit all trackers more than improving association",
            })

        # Insight: appearance features effect
        with_app = [p for p in self.profiles if "appearance" in p.cost_components]
        without_app = [p for p in self.profiles if "appearance" not in p.cost_components]
        if with_app and without_app:
            app_ambiguity = [p.failure_fractions.get("appearance_ambiguity", 0) for p in with_app]
            if any(a > 0 for a in app_ambiguity):
                insights.append({
                    "observation": (
                        f"Trackers with appearance features show appearance_ambiguity "
                        f"at {np.mean(app_ambiguity):.0%}"
                    ),
                    "attribution": "ReID features resolve some visually ambiguous cases but introduce ambiguity mode",
                    "recommendation": "Add appearance features when tracking similar-looking objects",
                })

        return insights

    def _classify_failure_invariance(self) -> Tuple[Dict, Dict]:
        """Split failure causes into invariant vs tracker-specific."""
        if not self.profiles:
            return {}, {}

        all_causes = set()
        for p in self.profiles:
            all_causes.update(p.failure_fractions.keys())

        invariant_causes = []
        specific_causes = []
        invariant_ranges: Dict[str, Tuple[float, float]] = {}

        for cause in all_causes:
            fracs = [p.failure_fractions.get(cause, 0) for p in self.profiles]
            frac_range = max(fracs) - min(fracs)
            if frac_range < 0.10 and np.mean(fracs) > 0.05:
                invariant_causes.append(cause)
                invariant_ranges[cause] = (min(fracs), max(fracs))
            elif frac_range >= 0.10:
                specific_causes.append(cause)

        invariant = {
            "description": "Failure causes consistent across all trackers (tracker-invariant = detector-caused)",
            "causes": invariant_causes,
            "fraction_ranges": {k: list(v) for k, v in invariant_ranges.items()},
        }
        specific = {
            "description": "Failure causes that vary significantly across trackers (tracker-specific = association-caused)",
            "causes": specific_causes,
        }
        return invariant, specific

    def _attribute_idsw_difference(
        self, best: CrossTrackerProfile, worst: CrossTrackerProfile
    ) -> str:
        """Generate attribution string for IDSW difference."""
        if "appearance" in best.cost_components and "appearance" not in worst.cost_components:
            return f"{best.tracker_name} uses appearance features; {worst.tracker_name} does not"
        if best.mean_margin > worst.mean_margin * 1.3:
            return f"{best.tracker_name} has higher decision margins (more confident associations)"
        return f"Structural differences in association strategy"

    def plot_failure_profiles(self, output_path: str) -> None:
        """Grouped bar chart of failure fractions across trackers."""
        import matplotlib.pyplot as plt

        if not self.profiles:
            return

        all_causes = sorted(set(c for p in self.profiles for c in p.failure_fractions))
        tracker_names = [p.tracker_name for p in self.profiles]
        n_trackers = len(tracker_names)
        n_causes = len(all_causes)

        x = np.arange(n_causes)
        width = 0.8 / n_trackers

        fig, ax = plt.subplots(figsize=(12, 5))
        for i, p in enumerate(self.profiles):
            values = [p.failure_fractions.get(c, 0) for c in all_causes]
            ax.bar(x + i * width, values, width, label=p.tracker_name)

        ax.set_xlabel("Failure Cause")
        ax.set_ylabel("Fraction")
        ax.set_title("Failure Profiles Across Trackers")
        ax.set_xticks(x + width * (n_trackers - 1) / 2)
        ax.set_xticklabels(all_causes, rotation=45, ha="right")
        ax.legend()
        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)

    def plot_margin_distributions(self, output_path: str) -> None:
        """Violin plot of decision margins (placeholder — needs per-frame data)."""
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 5))
        margins_data = []
        labels = []
        for p in self.profiles:
            # Use mean_margin as a point estimate (full data requires audit logs)
            margins_data.append([p.mean_margin])
            labels.append(p.tracker_name)

        ax.bar(range(len(labels)), [m[0] for m in margins_data])
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels)
        ax.set_ylabel("Mean Decision Margin")
        ax.set_title("Decision Margins Across Trackers")
        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)

    def save(self, output_path: str) -> None:
        """Save comparison result as JSON."""
        result = self.compare()
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(result, f, indent=2)
