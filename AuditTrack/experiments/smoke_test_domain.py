"""
Smoke test for Domain-Aware AuditTrack (Phase 2).

Verifies the full end-to-end pipeline:
  1. Synthetic frame generation (200 frames, 3-15 detections/frame)
  2. ByteTrack mock adapter processes each frame
  3. DomainContextExtractor extracts FrameDomainContext per frame
  4. domain_context attached to audit_frame() call
  5. DomainConditionedAnalyzer computes SequenceDomainProfile
  6. DomainParameterRecommender generates recommendations
  7. JSONL log is written and verified to contain "domain" blocks

Run from:
    cd /mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code
    PYTHONPATH=src python3 ../experiments/smoke_test_domain.py

All domain explanations produced here are CORRELATION-BASED, not causal.
"""

from __future__ import annotations

import json
import os
import random
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import List, Optional

import numpy as np

# ---------------------------------------------------------------------------
# Path setup
# ---------------------------------------------------------------------------
# Allow running from the source-code directory with PYTHONPATH=src,
# or from the experiments directory if src is on path.

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from audittrack.adapters.bytetrack_adapter import ByteTrackAdapter
from audittrack.core.logger import AuditLogger
from audittrack.core.schemas import LogLevel
from audittrack.domain.extractors import DomainContextExtractor
from audittrack.domain.analysis import DomainConditionedAnalyzer
from audittrack.domain.recommend import DomainParameterRecommender
from audittrack.domain.schemas import DomainMetadata
from audittrack.engine import AuditEngine


# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
random.seed(42)
np.random.seed(42)

# ---------------------------------------------------------------------------
# Synthetic data generation helpers
# ---------------------------------------------------------------------------

IMG_W = 1920
IMG_H = 1080


def _random_bbox(rng: np.random.Generator) -> tuple:
    """Generate a random [x1, y1, x2, y2] bbox inside the image."""
    w = rng.integers(30, 200)
    h = rng.integers(40, 250)
    x1 = rng.integers(0, max(1, IMG_W - w))
    y1 = rng.integers(0, max(1, IMG_H - h))
    x2 = x1 + w
    y2 = y1 + h
    return (float(x1), float(y1), float(x2), float(y2))


def generate_frame(frame_id: int, rng: np.random.Generator) -> np.ndarray:
    """
    Generate a synthetic frame of detections.

    Returns
    -------
    np.ndarray, shape (N, 5)
        Each row: [x1, y1, x2, y2, confidence]
    """
    n_dets = rng.integers(3, 16)  # 3–15 detections
    rows = []
    for _ in range(n_dets):
        x1, y1, x2, y2 = _random_bbox(rng)
        conf = float(rng.uniform(0.3, 1.0))
        rows.append([x1, y1, x2, y2, conf])
    return np.array(rows, dtype=np.float64)


# ---------------------------------------------------------------------------
# Main smoke test
# ---------------------------------------------------------------------------

def run_smoke_test(log_dir: str) -> dict:
    """
    Execute the smoke test pipeline and return a result dict.

    Parameters
    ----------
    log_dir : str
        Directory to write JSONL audit logs.

    Returns
    -------
    dict with keys: passed (bool), checks (list of check dicts), errors (list)
    """
    checks = []
    errors = []
    rng = np.random.default_rng(42)

    # ------------------------------------------------------------------ #
    # Step 1: Instantiate components
    # ------------------------------------------------------------------ #
    adapter = ByteTrackAdapter(track_thresh=0.5, match_thresh=0.8)

    logger = AuditLogger(
        log_dir=log_dir,
        log_level=LogLevel.FULL,
        tracker_name="ByteTrackMock",
        dataset="synthetic_smoke",
        sequence="smoke_200frames",
    )

    engine = AuditEngine(adapter, logger)

    extractor = DomainContextExtractor()

    metadata = DomainMetadata(
        image_width=IMG_W,
        image_height=IMG_H,
        fps=30.0,
        dataset_name="synthetic_smoke",
        sequence_name="smoke_200frames",
        tracker_name="ByteTrackMock",
    )

    # ------------------------------------------------------------------ #
    # Step 2: Process 200 synthetic frames
    # ------------------------------------------------------------------ #
    N_FRAMES = 200
    engine.start(config={"n_frames": N_FRAMES, "smoke_test": True})

    traces = []
    domain_ctx_none_count = 0

    t0 = time.perf_counter()
    for frame_id in range(N_FRAMES):
        # Generate detections
        raw_dets = generate_frame(frame_id, rng)

        # Run tracker
        adapter.process_frame(frame_id, raw_dets)

        # Extract domain context (Tier A only — no image for this smoke test)
        detections = adapter.get_detections(frame_id)
        tracks = adapter.get_tracks()
        cost_matrix = adapter.get_cost_matrix()

        domain_ctx = extractor.extract_frame(
            frame_id=frame_id,
            detections=detections,
            tracks=tracks,
            cost_matrix=cost_matrix,
            metadata=metadata,
        )

        # Audit the frame with domain_context attached
        trace = engine.audit_frame(frame_id, domain_context=domain_ctx)
        traces.append(trace)

        if trace.domain_context is None:
            domain_ctx_none_count += 1

    engine.finish()
    elapsed = time.perf_counter() - t0

    # ------------------------------------------------------------------ #
    # Check 1: domain_context non-None in ALL traces
    # ------------------------------------------------------------------ #
    check1 = {
        "name": "domain_context_non_null_in_all_traces",
        "expected": "0 traces with None domain_context",
        "actual": f"{domain_ctx_none_count} traces with None domain_context",
        "passed": domain_ctx_none_count == 0,
    }
    checks.append(check1)

    # ------------------------------------------------------------------ #
    # Check 2: domain_context has expected Tier A fields populated
    # ------------------------------------------------------------------ #
    sample_ctx = traces[50].domain_context  # mid-sequence frame
    tier_a_fields = [
        "detection_count", "crowding_score", "iou_max",
        "mean_detection_confidence", "small_object_ratio", "tier",
    ]
    missing_fields = []
    for f in tier_a_fields:
        v = getattr(sample_ctx, f, "__MISSING__")
        if v == "__MISSING__":
            missing_fields.append(f)
    check2 = {
        "name": "tier_a_fields_populated",
        "expected": f"All of {tier_a_fields} present in frame 50 context",
        "actual": f"Missing: {missing_fields}",
        "passed": len(missing_fields) == 0,
    }
    checks.append(check2)

    # Extra: sample values for reporting
    sample_values = {
        f: getattr(sample_ctx, f, None) for f in tier_a_fields
    }

    # ------------------------------------------------------------------ #
    # Check 3: JSONL file exists and contains "domain" blocks
    # ------------------------------------------------------------------ #
    jsonl_path = engine.logger.output_path
    domain_block_count = 0
    total_decision_trace_lines = 0
    jsonl_ok = False
    try:
        with open(jsonl_path) as fh:
            for line in fh:
                rec = json.loads(line)
                if rec.get("type") == "decision_trace":
                    total_decision_trace_lines += 1
                    if "domain" in rec:
                        domain_block_count += 1
        jsonl_ok = (
            total_decision_trace_lines == N_FRAMES
            and domain_block_count == N_FRAMES
        )
    except Exception as exc:
        errors.append(f"JSONL read error: {exc}")

    check3 = {
        "name": "jsonl_contains_domain_blocks",
        "expected": f"All {N_FRAMES} decision_trace lines have 'domain' key",
        "actual": (
            f"{domain_block_count}/{total_decision_trace_lines} lines have 'domain'"
        ),
        "passed": jsonl_ok,
    }
    checks.append(check3)

    # ------------------------------------------------------------------ #
    # Check 4: DomainConditionedAnalyzer produces a SequenceDomainProfile
    # ------------------------------------------------------------------ #
    analyzer = DomainConditionedAnalyzer()
    try:
        profile = analyzer.compute_sequence_profile(
            traces=traces,
            records=None,
            metadata=metadata,
            tracker_name="ByteTrackMock",
        )
        profile_ok = (
            profile is not None
            and profile.n_frames_with_domain == N_FRAMES
            and profile.mean_detection_count is not None
            and profile.mean_crowding_score is not None
        )
        profile_details = {
            "n_frames_with_domain": profile.n_frames_with_domain,
            "n_frames_total": profile.n_frames_total,
            "mean_detection_count": profile.mean_detection_count,
            "std_detection_count": profile.std_detection_count,
            "mean_crowding_score": profile.mean_crowding_score,
            "mean_low_margin_fraction": profile.mean_low_margin_fraction,
            "mean_detection_confidence": profile.mean_detection_confidence,
        }
    except Exception as exc:
        profile_ok = False
        profile = None
        profile_details = {"error": str(exc)}
        errors.append(f"DomainConditionedAnalyzer error: {exc}\n{traceback.format_exc()}")

    check4 = {
        "name": "sequence_domain_profile_computed",
        "expected": "SequenceDomainProfile with n_frames_with_domain=200",
        "actual": str(profile_details),
        "passed": profile_ok,
    }
    checks.append(check4)

    # ------------------------------------------------------------------ #
    # Check 5: DomainParameterRecommender generates recommendations
    # ------------------------------------------------------------------ #
    recommender = DomainParameterRecommender()
    recommendations = []
    recs_ok = False
    try:
        if profile is not None:
            recommendations = recommender.recommend(profile, tracker_name="ByteTrackMock")
            # Recommendations may be empty (no triggers fired); that's valid.
            # The check is that it runs without error and returns a list.
            recs_ok = isinstance(recommendations, list)
    except Exception as exc:
        errors.append(f"DomainParameterRecommender error: {exc}\n{traceback.format_exc()}")

    rec_summary = [
        {
            "parameter": r.parameter,
            "suggested_value": str(r.suggested_value),
            "evidence_level": r.evidence_level,
            "confidence": r.confidence,
            "trigger_condition": r.trigger_condition,
        }
        for r in recommendations
    ]

    check5 = {
        "name": "recommendations_generated",
        "expected": "List[ParameterRecommendation] returned (may be empty)",
        "actual": f"{len(recommendations)} recommendations returned",
        "passed": recs_ok,
        "recommendations": rec_summary,
    }
    checks.append(check5)

    # ------------------------------------------------------------------ #
    # Check 6: Tier field is correctly set to "A" (no image provided)
    # ------------------------------------------------------------------ #
    tier_values = set()
    for tr in traces:
        ctx = tr.domain_context
        if ctx is not None:
            tier_values.add(getattr(ctx, "tier", None))

    check6 = {
        "name": "tier_field_correct",
        "expected": "All frames have tier='A' (Tier B not enabled, no image supplied)",
        "actual": f"Tier values observed: {tier_values}",
        "passed": tier_values == {"A"},
    }
    checks.append(check6)

    # ------------------------------------------------------------------ #
    # Check 7: crowding_score and low_margin_fraction are numeric (not None)
    # for frames with >=2 detections
    # ------------------------------------------------------------------ #
    crowding_non_null = 0
    crowding_null_when_should_be_set = 0
    for tr in traces:
        ctx = tr.domain_context
        if ctx is None:
            continue
        det_count = getattr(ctx, "detection_count", 0) or 0
        cs = getattr(ctx, "crowding_score", None)
        if det_count >= 2:
            if cs is not None:
                crowding_non_null += 1
            else:
                crowding_null_when_should_be_set += 1

    check7 = {
        "name": "crowding_score_computed_when_det_gte_2",
        "expected": "crowding_score non-None for all frames with >=2 detections",
        "actual": (
            f"Non-null: {crowding_non_null}, "
            f"Null when should be set: {crowding_null_when_should_be_set}"
        ),
        "passed": crowding_null_when_should_be_set == 0,
    }
    checks.append(check7)

    # ------------------------------------------------------------------ #
    # Overall verdict
    # ------------------------------------------------------------------ #
    all_passed = all(c["passed"] for c in checks)

    return {
        "passed": all_passed,
        "n_frames": N_FRAMES,
        "elapsed_s": round(elapsed, 3),
        "jsonl_path": str(jsonl_path),
        "checks": checks,
        "errors": errors,
        "sample_values_frame50": sample_values,
        "profile_details": profile_details,
        "recommendations": rec_summary,
    }


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    with tempfile.TemporaryDirectory(prefix="audittrack_smoke_") as tmpdir:
        print(f"Writing audit logs to: {tmpdir}")
        result = run_smoke_test(log_dir=tmpdir)

    verdict = "PASS" if result["passed"] else "FAIL"
    print(f"\n{'='*60}")
    print(f"SMOKE TEST VERDICT: {verdict}")
    print(f"{'='*60}")
    print(f"Frames processed : {result['n_frames']}")
    print(f"Elapsed time     : {result['elapsed_s']} s")
    print(f"JSONL path       : {result['jsonl_path']}")
    print()
    print("Checks:")
    for chk in result["checks"]:
        status = "PASS" if chk["passed"] else "FAIL"
        print(f"  [{status}] {chk['name']}")
        print(f"         expected: {chk['expected']}")
        print(f"         actual  : {chk['actual']}")
    if result["errors"]:
        print("\nErrors:")
        for e in result["errors"]:
            print(f"  ERROR: {e}")
    print()
    print("Sample domain_context values (frame 50):")
    for k, v in result["sample_values_frame50"].items():
        print(f"  {k}: {v}")
    print()
    print("SequenceDomainProfile (key fields):")
    for k, v in result["profile_details"].items():
        if not k.startswith("error"):
            print(f"  {k}: {v}")
    print()
    if result["recommendations"]:
        print(f"Parameter recommendations ({len(result['recommendations'])}):")
        for r in result["recommendations"]:
            print(f"  [{r['evidence_level']} | conf={r['confidence']:.2f}] "
                  f"{r['parameter']} -> {r['suggested_value']}")
            print(f"    trigger: {r['trigger_condition']}")
    else:
        print("Parameter recommendations: none triggered (all domain metrics below thresholds)")

    print(f"\n{'='*60}")
    print(f"RESULT: {verdict}")
    print(f"{'='*60}")

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
