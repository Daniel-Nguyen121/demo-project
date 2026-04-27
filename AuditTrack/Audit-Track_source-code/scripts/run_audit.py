#!/usr/bin/env python3
"""
Run AuditTrack audit on a single tracker with cached detections.

Usage:
    python run_audit.py --tracker bytetrack --input detections.txt --output audit.jsonl
    python run_audit.py --tracker sort --input detections.txt --output audit.jsonl --log-level full

Detection format (MOT Challenge):
    frame, id, x, y, w, h, conf, class, -1, -1
    (id column is ignored for input; x,y,w,h are converted to x1,y1,x2,y2)
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

# Add project root to path
_project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_project_root / "src"))

from audittrack.adapters import ADAPTER_REGISTRY
from audittrack.core.logger import AuditLogger
from audittrack.core.schemas import LogLevel
from audittrack.engine import AuditEngine


def parse_mot_detections(filepath: str) -> dict:
    """
    Parse MOT-format detection file into per-frame detections.

    Format: frame, id, x, y, w, h, conf, class, -1, -1
    Returns: {frame_id: np.ndarray of shape (N, 5) as [x1, y1, x2, y2, conf]}
    """
    detections_by_frame = {}
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Detection file not found: {filepath}")

    with open(path) as f:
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

            # Convert (x, y, w, h) to (x1, y1, x2, y2)
            x1, y1, x2, y2 = x, y, x + w, y + h

            if frame_id not in detections_by_frame:
                detections_by_frame[frame_id] = []
            detections_by_frame[frame_id].append([x1, y1, x2, y2, conf])

    # Convert lists to numpy arrays
    for frame_id in detections_by_frame:
        detections_by_frame[frame_id] = np.array(
            detections_by_frame[frame_id], dtype=np.float64
        )

    return detections_by_frame


def create_adapter(tracker_name: str, config: dict = None):
    """Create a tracker adapter by name, using mock tracker if real lib unavailable."""
    tracker_name_lower = tracker_name.lower().replace("-", "_")
    if tracker_name_lower not in ADAPTER_REGISTRY:
        raise ValueError(
            f"Unknown tracker: {tracker_name}. "
            f"Available: {list(ADAPTER_REGISTRY.keys())}"
        )

    adapter_cls = ADAPTER_REGISTRY[tracker_name_lower]
    kwargs = config or {}
    return adapter_cls(**kwargs)


def main():
    parser = argparse.ArgumentParser(
        description="Run AuditTrack audit on a single tracker."
    )
    parser.add_argument(
        "--tracker", required=True,
        choices=list(ADAPTER_REGISTRY.keys()),
        help="Tracker name (e.g., sort, deepsort, bytetrack)",
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to detection file in MOT format",
    )
    parser.add_argument(
        "--output", required=True,
        help="Path to output audit JSONL file",
    )
    parser.add_argument(
        "--log-level", default="full",
        choices=["full", "compact", "summary", "off"],
        help="Audit log verbosity level (default: full)",
    )
    parser.add_argument(
        "--config", default=None,
        help="Path to tracker config YAML (optional)",
    )
    parser.add_argument(
        "--features", default=None,
        help="Path to precomputed ReID features (numpy .npy file, optional)",
    )

    args = parser.parse_args()

    # Parse tracker config
    tracker_config = {}
    if args.config:
        import yaml
        with open(args.config) as f:
            tracker_config = yaml.safe_load(f) or {}

    # Create adapter
    adapter = create_adapter(args.tracker, tracker_config)

    # Set up logger
    output_path = Path(args.output)
    log_level = LogLevel(args.log_level)

    logger = AuditLogger(
        log_dir=str(output_path.parent),
        log_level=log_level,
        tracker_name=args.tracker,
    )
    # Override output path
    logger.output_path = output_path

    # Create engine
    engine = AuditEngine(adapter, logger)

    # Load detections
    print(f"Loading detections from {args.input}...")
    det_by_frame = parse_mot_detections(args.input)

    if not det_by_frame:
        print("No detections found. Exiting.")
        return

    # Load features if provided
    features_by_frame = None
    if args.features:
        features_data = np.load(args.features, allow_pickle=True)
        if isinstance(features_data, np.ndarray) and features_data.dtype == object:
            features_by_frame = features_data.item()  # dict
        else:
            features_by_frame = features_data

    # Run audit
    frame_ids = sorted(det_by_frame.keys())
    total_frames = len(frame_ids)
    print(f"Processing {total_frames} frames with {args.tracker}...")

    engine.start(config={
        "tracker": args.tracker,
        "input": args.input,
        "log_level": args.log_level,
        "tracker_config": tracker_config,
    })

    t_start = time.perf_counter()
    for i, frame_id in enumerate(frame_ids):
        dets = det_by_frame[frame_id]

        # Get features for this frame
        feats = None
        if features_by_frame is not None and frame_id in features_by_frame:
            feats = features_by_frame[frame_id]

        # Run tracker through adapter
        if hasattr(adapter, 'process_frame'):
            if feats is not None and args.tracker in ["deepsort", "strongsort", "botsort", "deep_ocsort"]:
                adapter.process_frame(frame_id, dets, feats)
            else:
                adapter.process_frame(frame_id, dets)
        else:
            # Fallback for adapters without process_frame
            pass

        # Audit the frame
        engine.audit_frame(frame_id)

        if (i + 1) % 100 == 0:
            elapsed = time.perf_counter() - t_start
            fps = (i + 1) / elapsed
            print(f"  Frame {i+1}/{total_frames} ({fps:.1f} fps)")

    engine.finish()

    elapsed = time.perf_counter() - t_start
    fps = total_frames / elapsed if elapsed > 0 else 0
    print(f"Done. Processed {total_frames} frames in {elapsed:.2f}s ({fps:.1f} fps)")
    print(f"Audit log saved to: {logger.output_path}")


if __name__ == "__main__":
    main()
