"""
Tracker adapters — thin wrappers implementing AuditableTracker for each SORT-family tracker.

Available adapters:
  - SORTAdapter: SORT (Bewley 2016) — {iou}, 1 stage
  - DeepSORTAdapter: DeepSORT (Wojke 2017) — {iou, appearance}, cascade
  - ByteTrackAdapter: ByteTrack (Zhang 2022) — {iou}, 2 stages
  - OCSORTAdapter: OC-SORT (Cao 2022) — {iou}, 1 stage
  - BoTSORTAdapter: BoT-SORT (Aharon 2022) — {iou, appearance}, 2 stages
  - StrongSORTAdapter: StrongSORT (Du 2023) — {iou, appearance}, cascade
  - DeepOCSORTAdapter: Deep OC-SORT (Maggiolino 2023) — {iou, appearance}, 1 stage
"""

from .sort_adapter import SORTAdapter
from .bytetrack_adapter import ByteTrackAdapter
from .deepsort_adapter import DeepSORTAdapter
from .ocsort_adapter import OCSORTAdapter
from .botsort_adapter import BoTSORTAdapter
from .strongsort_adapter import StrongSORTAdapter
from .deep_ocsort_adapter import DeepOCSORTAdapter

# Registry mapping tracker name -> adapter class
ADAPTER_REGISTRY = {
    "sort": SORTAdapter,
    "deepsort": DeepSORTAdapter,
    "bytetrack": ByteTrackAdapter,
    "ocsort": OCSORTAdapter,
    "botsort": BoTSORTAdapter,
    "strongsort": StrongSORTAdapter,
    "deep_ocsort": DeepOCSORTAdapter,
}

__all__ = [
    "SORTAdapter",
    "DeepSORTAdapter",
    "ByteTrackAdapter",
    "OCSORTAdapter",
    "BoTSORTAdapter",
    "StrongSORTAdapter",
    "DeepOCSORTAdapter",
    "ADAPTER_REGISTRY",
]
