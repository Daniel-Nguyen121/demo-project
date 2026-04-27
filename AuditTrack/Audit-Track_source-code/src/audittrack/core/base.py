"""
AuditableTracker abstract base class.

Every SORT-family tracker adapter must implement this interface.
The adapter reads internal tracker state WITHOUT modifying it.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional

from .schemas import (
    Detection,
    Track,
    CostMatrix,
    AssignmentResult,
    LifecycleEvent,
)


class AuditableTracker(ABC):
    """
    Abstract interface for any SORT-family tracker to be auditable.

    Each tracker needs a concrete adapter implementing these methods.
    The adapter reads internal tracker state WITHOUT modifying it.
    """

    @abstractmethod
    def get_detections(self, frame_id: int) -> List[Detection]:
        """Return all detections for the current frame."""
        ...

    @abstractmethod
    def get_tracks(self) -> List[Track]:
        """Return all active tracks (confirmed + tentative + lost)."""
        ...

    @abstractmethod
    def get_cost_matrix(self) -> CostMatrix:
        """
        Return the ACTUAL cost matrix used for assignment.
        Must include per-component breakdown.
        """
        ...

    @abstractmethod
    def get_assignments(self) -> AssignmentResult:
        """Return matches + unmatched tracks + unmatched detections."""
        ...

    @abstractmethod
    def get_track_lifecycle_events(self) -> List[LifecycleEvent]:
        """Return lifecycle events for the current frame (births, deaths, etc.)."""
        ...

    @abstractmethod
    def get_cost_component_names(self) -> List[str]:
        """
        Return the names of cost components this tracker uses.

        E.g., SORT returns ["iou"]
              DeepSORT returns ["iou", "appearance"]
              BoT-SORT returns ["iou", "appearance"]
        """
        ...

    @abstractmethod
    def get_cost_weights(self) -> Dict[str, float]:
        """
        Return the weights applied to each cost component.

        E.g., {"iou": 1.0} for SORT
              {"iou": 0.5, "appearance": 0.35} for DeepSORT
        """
        ...

    @abstractmethod
    def get_assignment_stages(self) -> int:
        """
        Return the number of assignment stages.

        SORT/DeepSORT/OC-SORT: 1
        ByteTrack/BoT-SORT: 2 (high-conf + low-conf)
        """
        ...
