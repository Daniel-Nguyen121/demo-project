#!/usr/bin/env python3
"""
Run full experiment pipeline from a YAML config.

Usage:
    python run_experiments.py --config configs/experiments/cross_tracker.yaml
    python run_experiments.py --config configs/experiments/cross_tracker.yaml --dry-run
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

_project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_project_root / "src"))


def load_config(config_path: str) -> dict:
    """Load YAML experiment config."""
    import yaml
    with open(config_path) as f:
        return yaml.safe_load(f)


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


def run_experiment(config: dict, dry_run: bool = False):
    """Run the full cross-tracker experiment pipeline."""
    from audittrack.adapters import ADAPTER_REGISTRY
    from audittrack.core.logger import AuditLogger
    from audittrack.core.schemas import LogLevel
    from audittrack.engine import AuditEngine
    from audittrack.analysis.cross_tracker import (
        CrossTrackerProfile,
        CrossTrackerComparator,
    )

    experiment_name = config.get("experiment_name", "cross_tracker_audit")
    trackers = config.get("trackers", [])
    sequences = config.get("sequences", [])
    output_dir = Path(config.get("output_dir", "outputs/experiments"))
    log_level = LogLevel(config.get("log_level", "compact"))
    detection_root = config.get("detection_root", "data/detections")
    features_root = config.get("features_root", None)

    print(f"Experiment: {experiment_name}")
    print(f"Trackers: {[t['name'] for t in trackers]}")
    print(f"Sequences: {[s['name'] for s in sequences]}")
    print(f"Output: {output_dir}")
    print()

    if dry_run:
        print("[DRY RUN] Would run the following:")
        for seq in sequences:
            for trk in trackers:
                print(f"  {trk['name']} on {seq['name']}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    # Load tracker configs
    tracker_configs = {}
    for trk in trackers:
        trk_name = trk["name"]
        trk_config = trk.get("config", {})
        # Load from YAML if path specified
        if "config_file" in trk:
            import yaml
            with open(trk["config_file"]) as f:
                trk_config = yaml.safe_load(f) or {}
        tracker_configs[trk_name] = trk_config

    # Run each (tracker, sequence) combination
    all_profiles = {}  # {sequence_name: [profiles]}
    total_combos = len(trackers) * len(sequences)
    combo_idx = 0

    for seq in sequences:
        seq_name = seq["name"]
        det_path = seq.get("detection_file", f"{detection_root}/{seq_name}/det.txt")

        if not Path(det_path).exists():
            print(f"Warning: Detection file not found: {det_path}. Skipping {seq_name}.")
            continue

        det_by_frame = parse_mot_detections(det_path)
        if not det_by_frame:
            print(f"Warning: No detections in {det_path}. Skipping.")
            continue

        seq_profiles = []

        for trk in trackers:
            combo_idx += 1
            trk_name = trk["name"]
            print(f"[{combo_idx}/{total_combos}] {trk_name} on {seq_name}...")

            adapter_cls = ADAPTER_REGISTRY.get(trk_name)
            if adapter_cls is None:
                print(f"  Skipping unknown tracker: {trk_name}")
                continue

            adapter = adapter_cls(**tracker_configs.get(trk_name, {}))

            # Set up per-run logger
            run_dir = output_dir / experiment_name / seq_name / trk_name
            run_dir.mkdir(parents=True, exist_ok=True)

            logger = AuditLogger(
                log_dir=str(run_dir),
                log_level=log_level,
                tracker_name=trk_name,
                dataset=seq_name,
                sequence=seq_name,
            )

            engine = AuditEngine(adapter, logger)
            engine.start(config={"tracker": trk_name, "sequence": seq_name})

            frame_ids = sorted(det_by_frame.keys())
            margins = []

            t_start = time.perf_counter()
            for frame_id in frame_ids:
                dets = det_by_frame[frame_id]
                if hasattr(adapter, 'process_frame'):
                    adapter.process_frame(frame_id, dets)
                trace = engine.audit_frame(frame_id)
                for st in trace.stages:
                    for m in st.matches:
                        margins.append(m.margin)

            engine.finish()
            elapsed = time.perf_counter() - t_start
            fps = len(frame_ids) / elapsed if elapsed > 0 else 0

            mean_margin = float(np.mean(margins)) if margins else 0.0
            low_margin_frac = float(np.mean([m < 0.1 for m in margins])) if margins else 0.0

            profile = CrossTrackerProfile(
                tracker_name=trk_name,
                dataset=seq_name,
                sequence=seq_name,
                cost_components=adapter.get_cost_component_names(),
                mean_margin=mean_margin,
                low_margin_fraction=low_margin_frac,
            )
            seq_profiles.append(profile)

            print(f"  Done: {len(frame_ids)} frames, {fps:.1f} fps, "
                  f"margin={mean_margin:.4f}")
            print(f"  Audit log: {logger.output_path}")

        all_profiles[seq_name] = seq_profiles

    # Generate cross-tracker comparisons per sequence
    print("\n--- Cross-Tracker Comparisons ---")
    for seq_name, profiles in all_profiles.items():
        if len(profiles) < 2:
            continue
        comparator = CrossTrackerComparator(profiles)
        comp_path = output_dir / experiment_name / seq_name / "cross_tracker_comparison.json"
        comparator.save(str(comp_path))
        print(f"  {seq_name}: comparison saved to {comp_path}")

        # Print insights
        comparison = comparator.compare()
        for insight in comparison.get("cross_tracker_insights", []):
            print(f"    - {insight['observation']}")

    print("\nExperiment complete.")


def main():
    parser = argparse.ArgumentParser(
        description="Run full AuditTrack experiment pipeline from config."
    )
    parser.add_argument(
        "--config", required=True,
        help="Path to experiment config YAML",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print what would be done without executing",
    )

    args = parser.parse_args()

    config = load_config(args.config)
    run_experiment(config, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
