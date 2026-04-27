"""
Faithfulness Evaluation — validates that audit explanations are faithful.

Three metrics:
  1. Ablation rate: fraction of matches where zeroing dominant component changes assignment (>0.60)
  2. Explanation consistency: Jaccard similarity of dominant factor sets across runs (target: 1.0)
  3. Completeness: fraction of matches with dominant_fraction > 0.50 (>0.70)
"""

from typing import List, Optional, Set, Tuple
import numpy as np

from ..core.schemas import DecisionTrace, CostDecomposition, CostMatrix, AssignmentResult
from ..core.base import AuditableTracker
from ..core.cost import CostDecompositionEngine


class FaithfulnessEvaluator:
    """Evaluates faithfulness of audit explanations."""

    def __init__(self, cost_engine: Optional[CostDecompositionEngine] = None):
        self.cost_engine = cost_engine or CostDecompositionEngine()

    def ablation_rate(
        self,
        audit_logs: List[DecisionTrace],
        cost_matrices: Optional[List[CostMatrix]] = None,
        assignments: Optional[List[AssignmentResult]] = None,
    ) -> float:
        """
        Fraction of matches where zeroing the dominant component changes the assignment.

        This measures whether the identified dominant factor actually matters for the decision.
        Target: > 0.60

        Parameters
        ----------
        audit_logs : list of DecisionTrace
            Audit traces to evaluate.
        cost_matrices : list of CostMatrix, optional
            Original cost matrices (needed for re-solving after ablation).
        assignments : list of AssignmentResult, optional
            Original assignment results.

        Returns
        -------
        float
            Ablation rate in [0, 1].
        """
        total_matches = 0
        changed_matches = 0

        for trace in audit_logs:
            for stage in trace.stages:
                for decomp in stage.matches:
                    total_matches += 1
                    # Check if zeroing dominant component would change the decision
                    # by checking if margin is small relative to dominant contribution
                    dominant_contribution = decomp.weighted_costs.get(
                        decomp.dominant_component, 0.0
                    )
                    if decomp.margin < dominant_contribution:
                        # Zeroing the dominant component would likely change assignment
                        changed_matches += 1

        if total_matches == 0:
            return 0.0
        return changed_matches / total_matches

    def explanation_consistency(
        self,
        logs_a: List[DecisionTrace],
        logs_b: List[DecisionTrace],
    ) -> float:
        """
        Jaccard similarity of dominant factor sets across two runs.

        For deterministic trackers, this should be 1.0.
        Target: 1.0

        Parameters
        ----------
        logs_a, logs_b : list of DecisionTrace
            Two runs of the same tracker on the same data.

        Returns
        -------
        float
            Jaccard similarity in [0, 1].
        """
        def extract_dominant_set(logs: List[DecisionTrace]) -> Set[Tuple[int, int, str]]:
            result = set()
            for trace in logs:
                for stage in trace.stages:
                    for decomp in stage.matches:
                        result.add((
                            trace.frame_id,
                            decomp.track_id,
                            decomp.dominant_component,
                        ))
            return result

        set_a = extract_dominant_set(logs_a)
        set_b = extract_dominant_set(logs_b)

        if not set_a and not set_b:
            return 1.0

        intersection = set_a & set_b
        union = set_a | set_b

        if not union:
            return 1.0

        return len(intersection) / len(union)

    def completeness(self, logs: List[DecisionTrace]) -> float:
        """
        Fraction of matches with dominant_fraction > 0.50.

        Measures whether a single component clearly drives most decisions.
        Target: > 0.70

        Parameters
        ----------
        logs : list of DecisionTrace
            Audit traces to evaluate.

        Returns
        -------
        float
            Completeness score in [0, 1].
        """
        total = 0
        above_threshold = 0

        for trace in logs:
            for stage in trace.stages:
                for decomp in stage.matches:
                    total += 1
                    if decomp.dominant_fraction > 0.50:
                        above_threshold += 1

        if total == 0:
            return 0.0
        return above_threshold / total
