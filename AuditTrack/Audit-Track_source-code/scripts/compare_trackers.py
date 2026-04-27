#!/usr/bin/env python3
"""
Compare multiple trackers on the same detection input.

Usage:
    python compare_trackers.py \\
        --trackers sort,deepsort,bytetrack \\
        --input detections.txt \\
        --output comparison.json

    python compare_trackers.py \\
        --trackers sort,deepsort,bytetrack,ocsort,botsort,strongsort,deep_ocsort \\
        --input data/MOT17-02/det.txt \\
        --dataset MOT17-02 \\
        --output outputs/comparison_MOT17-02.json
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

_project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_project_root / "src"))

from audittrack.adapters import ADAPTER_REGISTRY
from audittrack.core.logger import AuditLogger
from audittrack.core.schemas import LogLevel
from audittrack.engine import AuditEngine
from audittrack.analysis.cross_tracker import (
    CrossTrackerProfile,
    CrossTrackerComparator,
)


def parse_mot_detections(filepath: str) -> dict:
    """Parse MOT-format file to {frame_id: np.ndarray(N, 5)}."""
    detections_by_frame = {}
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(",")
            if len(parts) < 7:
                continue
            frame_id = int(parts[0])
            x, y, w, h = float(parts[2]), float(parts[3]), float(parts[4]), float(parts[5])
            conf = float(parts[6])
            x1, y1, x2, y2 = x, y, x + w, y + h
            if frame_id not in detections_by_frame:
                detections_by_frame[frame_id] = []
            detections_by_frame[frame_id].append([x1, y1, x2, y2, conf])

    for fid in detections_by_frame:
        detections_by_frame[fid] = np.array(detections_by_frame[fid], dtype=np.float64)
    return detections_by_frame


def run_single_tracker(tracker_name: str, det_by_frame: dict,
                       dataset: str = "", sequence: str = "") -> CrossTrackerProfile:
    """Run a single tracker and return its profile."""
    adapter = ADAPTER_REGISTRY[tracker_name]()

    # Create a temporary logger
    logger = AuditLogger(
        log_dir="/tmp/audittrack_compare",
        log_level=LogLevel.SUMMARY,
        tracker_name=tracker_name,
        dataset=dataset,
        sequence=sequence,
    )
    engine = AuditEngine(adapter, logger)
    engine.start()

    frame_ids = sorted(det_by_frame.keys())
    total_matches = 0
    total_unmatched = 0
    margins = []

    for frame_id in frame_ids:
        dets = det_by_frame[frame_id]
        if hasattr(adapter, 'process_frame'):
            adapter.process_frame(frame_id, dets)
        trace = engine.audit_frame(frame_id)

        for st in trace.stages:
            total_matches += len(st.matches)
            for m in st.matches:
                margins.append(m.margin)

    engine.finish()

    # Build profile
    mean_margin = float(np.mean(margins)) if margins else 0.0
    low_margin_frac = float(np.mean([m < 0.1 for m in margins])) if margins else 0.0

    profile = CrossTrackerProfile(
        tracker_name=tracker_name,
        dataset=dataset,
        sequence=sequence,
        cost_components=adapter.get_cost_component_names(),
        mean_margin=mean_margin,
        low_margin_fraction=low_margin_frac,
    )

    return profile


def main():
    parser = argparse.ArgumentParser(
        description="Compare failure profiles across multiple trackers."
    )
    parser.add_argument(
        "--trackers", required=True,
        help="Comma-separated list of tracker names (e.g., sort,deepsort,bytetrack)",
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to detection file in MOT format",
    )
    parser.add_argument(
        "--output", required=True,
        help="Path to output comparison JSON file",
    )
    parser.add_argument(
        "--dataset", default="",
        help="Dataset name (e.g., MOT17-02)",
    )
    parser.add_argument(
        "--plot-dir", default=None,
        help="Directory to save comparison plots (optional)",
    )

    args = parser.parse_args()

    tracker_names = [t.strip().lower().replace("-", "_") for t in args.trackers.split(",")]

    # Validate tracker names
    for name in tracker_names:
        if name not in ADAPTER_REGISTRY:
            print(f"Error: Unknown tracker '{name}'. Available: {list(ADAPTER_REGISTRY.keys())}")
            sys.exit(1)

    # Load detections
    print(f"Loading detections from {args.input}...")
    det_by_frame = parse_mot_detections(args.input)
    if not det_by_frame:
        print("No detections found. Exiting.")
        sys.exit(1)

    total_frames = len(det_by_frame)
    print(f"Found {total_frames} frames.")

    # Run each tracker
    profiles = []
    for tracker_name in tracker_names:
        print(f"\nRunning {tracker_name}...")
        t_start = time.perf_counter()
        profile = run_single_tracker(
            tracker_name, det_by_frame,
            dataset=args.dataset, sequence=args.dataset,
        )
        elapsed = time.perf_counter() - t_start
        fps = total_frames / elapsed if elapsed > 0 else 0
        print(f"  {tracker_name}: {total_frames} frames in {elapsed:.2f}s ({fps:.1f} fps)")
        print(f"  Cost components: {profile.cost_components}")
        print(f"  Mean margin: {profile.mean_margin:.4f}")
        print(f"  Low-margin fraction: {profile.low_margin_fraction:.2%}")
        profiles.append(profile)

    # Cross-tracker comparison
    print("\nGenerating cross-tracker comparison...")
    comparator = CrossTrackerComparator(profiles)
    comparator.save(args.output)
    print(f"Comparison saved to: {args.output}")

    # Generate plots if requested
    if args.plot_dir:
        plot_dir = Path(args.plot_dir)
        plot_dir.mkdir(parents=True, exist_ok=True)
        try:
            comparator.plot_failure_profiles(str(plot_dir / "failure_profiles.png"))
            comparator.plot_margin_distributions(str(plot_dir / "margin_distributions.png"))
            print(f"Plots saved to: {plot_dir}")
        except ImportError:
            print("Warning: matplotlib not available, skipping plots.")

    # Print summary
    comparison = comparator.compare()
    if "cross_tracker_insights" in comparison:
        print("\n--- Cross-Tracker Insights ---")
        for insight in comparison["cross_tracker_insights"]:
            print(f"  Observation: {insight['observation']}")
            print(f"  Attribution: {insight['attribution']}")
            print(f"  Recommendation: {insight['recommendation']}")
            print()


if __name__ == "__main__":
    main()
