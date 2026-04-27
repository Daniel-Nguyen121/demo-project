"""
Cost Decomposition Engine.

Implements capability-aware masking + renormalization and produces
CostDecomposition records for every (track, detection) pair.

Mathematical foundation: WEIGHTING_FORMULAS.md
  w_k^T = w_k * 1[k in S_T] / Z_T
  where Z_T = sum(w_k for k in S_T)
"""

from typing import Dict, List, Optional, Set, Tuple
import numpy as np

from .schemas import (
    CostDecomposition,
    CostMatrix,
    AssignmentResult,
    Match,
    StageTrace,
)


# ---------------------------------------------------------------------------
# Base weights (from WEIGHTING_FORMULAS.md Section 2)
# ---------------------------------------------------------------------------

BASE_WEIGHTS: Dict[str, float] = {
    "iou": 0.50,
    "appearance": 0.35,
    "confidence": 0.15,
}

# Default weight assigned to new/unknown components (Section 7.3)
DEFAULT_NEW_COMPONENT_WEIGHT: float = 0.10


# ---------------------------------------------------------------------------
# CostDecompositionEngine
# ---------------------------------------------------------------------------

class CostDecompositionEngine:
    """
    Produces per-pair cost decompositions from a tracker's cost matrix.

    The engine applies capability-aware masking so that trackers with
    different numbers of cost components are compared on a common scale.
    """

    def __init__(self, base_weights: Optional[Dict[str, float]] = None):
        self.base_weights = dict(base_weights) if base_weights else dict(BASE_WEIGHTS)

    # ----- weight computation -----

    def effective_weights(self, available_components: List[str]) -> Dict[str, float]:
        """
        Capability-aware masking + renormalization.

        w_k^T = w_k * 1[k in S_T] / Z_T

        Components not in base_weights get DEFAULT_NEW_COMPONENT_WEIGHT.
        """
        available_set = set(available_components)
        active: Dict[str, float] = {}

        for comp in available_set:
            if comp in self.base_weights:
                active[comp] = self.base_weights[comp]
            else:
                active[comp] = DEFAULT_NEW_COMPONENT_WEIGHT

        Z = sum(active.values())
        if Z <= 0:
            # Fallback: if nothing is available, use iou with weight 1
            return {"iou": 1.0}

        return {k: v / Z for k, v in active.items()}

    # ----- frame-level decomposition -----

    def decompose_frame(
        self,
        cost_matrix: CostMatrix,
        assignments: AssignmentResult,
        frame_id: int,
    ) -> StageTrace:
        """
        Produce a StageTrace containing one CostDecomposition per pair considered.

        Parameters
        ----------
        cost_matrix : CostMatrix
            The tracker's actual cost matrix with per-component breakdown.
        assignments : AssignmentResult
            Matches and unmatched tracks/detections from the solver.
        frame_id : int
            Current frame number.

        Returns
        -------
        StageTrace
            Complete audit trace for this assignment stage.
        """
        component_names = list(cost_matrix.components.keys())
        eff_w = self.effective_weights(component_names)

        N = len(cost_matrix.track_ids)
        M = len(cost_matrix.detection_indices)

        # Build matched set for quick lookup: (track_id, det_idx) -> Match
        matched_set: Dict[Tuple[int, int], Match] = {}
        for m in assignments.matches:
            matched_set[(m.track_id, m.detection_idx)] = m

        # Build row/col index maps
        tid_to_row = {tid: r for r, tid in enumerate(cost_matrix.track_ids)}
        didx_to_col = {didx: c for c, didx in enumerate(cost_matrix.detection_indices)}

        decompositions: List[CostDecomposition] = []

        # Compute margins for matched pairs
        margins = self.compute_margins(cost_matrix, assignments)

        for m in assignments.matches:
            r = tid_to_row.get(m.track_id)
            c = didx_to_col.get(m.detection_idx)
            if r is None or c is None:
                continue

            comp_costs = {}
            weighted_costs = {}
            for comp_name, comp_matrix in cost_matrix.components.items():
                raw = float(comp_matrix[r, c])
                comp_costs[comp_name] = raw
                weighted_costs[comp_name] = eff_w.get(comp_name, 0.0) * raw

            final_cost = sum(weighted_costs.values())

            # Dominant
            if weighted_costs:
                dominant = max(weighted_costs, key=weighted_costs.get)
                dom_frac = weighted_costs[dominant] / final_cost if final_cost > 0 else 0.0
            else:
                dominant = "unknown"
                dom_frac = 0.0

            margin_info = margins.get((m.track_id, m.detection_idx), (0.0, None, None))

            decompositions.append(CostDecomposition(
                track_id=m.track_id,
                detection_idx=m.detection_idx,
                frame_id=frame_id,
                stage=cost_matrix.stage,
                component_costs=comp_costs,
                component_weights=dict(eff_w),
                weighted_costs=weighted_costs,
                final_cost=final_cost,
                gated=bool(cost_matrix.gating_mask is not None
                           and cost_matrix.gating_mask[r, c]),
                dominant_component=dominant,
                dominant_fraction=dom_frac,
                decision="matched",
                margin=margin_info[0],
                second_best_id=margin_info[1],
                second_best_type=margin_info[2],
            ))

        return StageTrace(
            stage=cost_matrix.stage,
            num_candidates=N * M,
            matches=decompositions,
            unmatched_tracks=list(assignments.unmatched_tracks),
            unmatched_detections=list(assignments.unmatched_detections),
            cost_matrix_snapshot=cost_matrix.combined.copy() if cost_matrix.combined is not None else None,
        )

    # ----- margin computation -----

    def compute_margins(
        self,
        cost_matrix: CostMatrix,
        assignments: AssignmentResult,
    ) -> Dict[Tuple[int, int], Tuple[float, Optional[int], Optional[str]]]:
        """
        For each matched pair, compute margin = cost(second_best) - cost(this).

        Returns
        -------
        Dict mapping (track_id, det_idx) -> (margin, second_best_id, second_best_type)
        """
        combined = cost_matrix.combined
        tid_to_row = {tid: r for r, tid in enumerate(cost_matrix.track_ids)}
        didx_to_col = {didx: c for c, didx in enumerate(cost_matrix.detection_indices)}

        result: Dict[Tuple[int, int], Tuple[float, Optional[int], Optional[str]]] = {}

        for m in assignments.matches:
            r = tid_to_row.get(m.track_id)
            c = didx_to_col.get(m.detection_idx)
            if r is None or c is None:
                result[(m.track_id, m.detection_idx)] = (0.0, None, None)
                continue

            this_cost = float(combined[r, c])

            # Second-best detection for this track (row-wise)
            row_costs = combined[r, :].copy()
            row_costs[c] = np.inf  # exclude self
            if row_costs.size > 0:
                best_col = int(np.argmin(row_costs))
                second_best_cost = float(row_costs[best_col])
                if np.isinf(second_best_cost):
                    margin = float("inf")
                    sb_id = None
                    sb_type = None
                else:
                    margin = second_best_cost - this_cost
                    sb_id = cost_matrix.detection_indices[best_col]
                    sb_type = "detection"
            else:
                margin = float("inf")
                sb_id = None
                sb_type = None

            result[(m.track_id, m.detection_idx)] = (margin, sb_id, sb_type)

        return result


# ---------------------------------------------------------------------------
# Module-level convenience functions
# ---------------------------------------------------------------------------

def compute_effective_weights(available_components: List[str],
                              base_weights: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    """Convenience wrapper around CostDecompositionEngine.effective_weights."""
    engine = CostDecompositionEngine(base_weights=base_weights)
    return engine.effective_weights(available_components)
