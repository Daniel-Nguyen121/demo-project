"""
Overhead Profiler — per-component timing and FPS statistics.

Measures how much time the audit layer adds on top of the base tracker.
"""

import time
from typing import Dict, List, Optional
import numpy as np


class OverheadProfiler:
    """
    Lightweight profiler for measuring per-component overhead.

    Usage::

        profiler = OverheadProfiler()
        profiler.start_frame()
        profiler.start_component("decompose")
        # ... do work ...
        profiler.end_component("decompose")
        profiler.end_frame()
        print(profiler.summary())
    """

    def __init__(self):
        self._frame_times: List[Dict[str, float]] = []
        self._current_frame: Dict[str, float] = {}
        self._component_starts: Dict[str, float] = {}
        self._frame_start: float = 0.0

    def start_frame(self) -> None:
        """Mark the beginning of a frame."""
        self._frame_start = time.perf_counter()
        self._current_frame = {}
        self._component_starts = {}

    def end_frame(self) -> None:
        """Mark the end of a frame and record total time."""
        total = (time.perf_counter() - self._frame_start) * 1000.0  # ms
        self._current_frame["_total"] = total
        self._frame_times.append(dict(self._current_frame))

    def start_component(self, name: str) -> None:
        """Start timing a named component."""
        self._component_starts[name] = time.perf_counter()

    def end_component(self, name: str) -> None:
        """End timing a named component."""
        if name in self._component_starts:
            elapsed = (time.perf_counter() - self._component_starts[name]) * 1000.0
            self._current_frame[name] = self._current_frame.get(name, 0.0) + elapsed
            del self._component_starts[name]

    def frame_report(self) -> Dict[str, float]:
        """Return per-component timing for the most recent frame in ms."""
        if self._frame_times:
            return dict(self._frame_times[-1])
        return {}

    def summary(self) -> Dict:
        """
        Return aggregate timing statistics.

        Returns
        -------
        dict with keys:
            total_frames : int
            components : dict[str, dict] — per-component stats (mean, std, p50, p95, p99)
            total : dict — aggregate frame stats
            fps_estimate : float — estimated audit-only FPS
            overhead_mean_ms : float — mean total audit overhead per frame
        """
        if not self._frame_times:
            return {"total_frames": 0}

        result: Dict = {"total_frames": len(self._frame_times)}

        # Collect all component names
        all_components = set()
        for ft in self._frame_times:
            all_components.update(ft.keys())

        comp_stats: Dict[str, Dict[str, float]] = {}
        for comp in sorted(all_components):
            values = np.array([ft.get(comp, 0.0) for ft in self._frame_times])
            comp_stats[comp] = {
                "mean_ms": float(np.mean(values)),
                "std_ms": float(np.std(values)),
                "p50_ms": float(np.percentile(values, 50)),
                "p95_ms": float(np.percentile(values, 95)),
                "p99_ms": float(np.percentile(values, 99)),
            }

        result["components"] = comp_stats

        # Total overhead
        totals = np.array([ft.get("_total", 0.0) for ft in self._frame_times])
        result["overhead_mean_ms"] = float(np.mean(totals))
        result["overhead_std_ms"] = float(np.std(totals))

        # Estimated FPS (audit only)
        mean_total_s = np.mean(totals) / 1000.0
        result["fps_estimate"] = 1.0 / mean_total_s if mean_total_s > 0 else float("inf")

        return result

    def reset(self) -> None:
        """Clear all recorded data."""
        self._frame_times.clear()
        self._current_frame.clear()
        self._component_starts.clear()
