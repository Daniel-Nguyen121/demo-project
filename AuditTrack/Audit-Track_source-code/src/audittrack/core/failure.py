"""
Failure Attribution — 11-category classification of tracking errors.

Classification priority order (IDSW/FRAG):
  detection_miss > occlusion > motion_surprise > appearance_ambiguity >
  threshold_mismatch > confidence_drop

Classification priority order (FP):
  detector_hallucination > double_detection > background_confusion

Classification priority order (FN):
  detector_fn > association_fn
"""

from typing import List, Dict, Optional, Tuple
import numpy as np

from .schemas import (
    FailureCategory,
    FailureRecord,
    FAILURE_CAUSES,
    Detection,
    Track,
    CostDecomposition,
    DecisionTrace,
)
from ..utils.iou import iou_single, iou_batch


class FailureAttributor:
    """
    Classifies tracking errors into 11 root-cause categories using
    audit trail data and ground-truth annotations.
    """

    def __init__(
        self,
        iou_threshold: float = 0.5,
        appearance_ambiguity_threshold: float = 0.1,
        occlusion_visibility_threshold: float = 0.3,
        margin_threshold: float = 0.05,
        innovation_multiplier: float = 3.0,
        boundary_margin_px: int = 20,
    ):
        self.iou_threshold = iou_threshold
        self.appearance_ambiguity_threshold = appearance_ambiguity_threshold
        self.occlusion_visibility_threshold = occlusion_visibility_threshold
        self.margin_threshold = margin_threshold
        self.innovation_multiplier = innovation_multiplier
        self.boundary_margin_px = boundary_margin_px

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    def classify_error(
        self,
        error: Dict,
        gt_annotations: Dict,
        detections: List[Detection],
        audit_log: Optional[Dict] = None,
        tracker_name: str = "",
        dataset: str = "",
        sequence: str = "",
        domain_context: object = None,
    ) -> FailureRecord:
        """
        Classify a single tracking error.

        Parameters
        ----------
        error : dict
            Must contain keys: 'frame_id', 'error_type', 'track_id', 'gt_id'.
            error_type is one of "IDSW", "FRAG", "FP", "FN".
        gt_annotations : dict
            Ground-truth info. Keys may include 'bbox', 'visibility',
            'outside_frame', 'gt_bboxes' (all GT bboxes in frame).
        detections : list of Detection
            All detections in the frame.
        audit_log : dict, optional
            Audit data for the frame (decompositions, margins, etc.).
        domain_context : object, optional
            FrameDomainContext snapshot at the time of failure. When provided,
            it is propagated to FailureRecord.domain_context so that
            DomainAwareExplainer.explain_failure_with_domain() can access
            the domain features at the time of each failure event.

        Returns
        -------
        FailureRecord
        """
        error_type = error["error_type"]
        frame_id = error["frame_id"]
        track_id = error.get("track_id", -1)
        gt_id = error.get("gt_id", -1)

        if error_type in ("IDSW", "FRAG"):
            cause, confidence, evidence = self.classify_idsw(
                error, gt_annotations, detections, audit_log
            )
        elif error_type == "FP":
            cause, confidence, evidence = self.classify_false_positive(
                error, gt_annotations, detections
            )
        elif error_type == "FN":
            cause, confidence, evidence = self.classify_false_negative(
                error, gt_annotations, detections, audit_log
            )
        else:
            cause = "detection_miss"
            confidence = 0.0
            evidence = f"unknown error type: {error_type}"

        return FailureRecord(
            frame_id=frame_id,
            error_type=error_type,
            track_id=track_id,
            gt_id=gt_id,
            cause=cause,
            confidence=confidence,
            evidence=evidence,
            tracker_name=tracker_name,
            dataset=dataset,
            sequence=sequence,
            domain_context=domain_context,
        )

    # ------------------------------------------------------------------
    # ID Switch / Fragmentation classification
    # ------------------------------------------------------------------

    def classify_idsw(
        self,
        error: Dict,
        gt: Dict,
        dets: List[Detection],
        audit: Optional[Dict],
    ) -> Tuple[str, float, str]:
        """
        Priority: detection_miss > occlusion > motion_surprise >
                  appearance_ambiguity > threshold_mismatch > confidence_drop
        """
        gt_bbox = gt.get("bbox")
        visibility = gt.get("visibility", 1.0)
        gt_bboxes = gt.get("gt_bboxes", [])

        # 1. Detection miss — no detection overlaps GT above threshold
        if gt_bbox is not None and dets:
            det_bboxes = np.array([d.bbox for d in dets])
            gt_arr = np.array([gt_bbox])
            ious = iou_batch(gt_arr, det_bboxes)[0]
            max_iou = float(np.max(ious)) if len(ious) > 0 else 0.0
            if max_iou < self.iou_threshold:
                return (
                    "detection_miss",
                    0.95,
                    f"no_det_iou>{self.iou_threshold:.2f}_with_gt; max_iou={max_iou:.3f}",
                )
        elif gt_bbox is not None and not dets:
            return ("detection_miss", 0.98, "no detections in frame")

        # 2. Occlusion — GT visibility below threshold or high IoU with another GT
        if visibility < self.occlusion_visibility_threshold:
            return (
                "occlusion",
                0.90,
                f"visibility={visibility:.2f} < {self.occlusion_visibility_threshold}",
            )
        if gt_bbox is not None and gt_bboxes:
            for other_bbox in gt_bboxes:
                if tuple(other_bbox) == tuple(gt_bbox):
                    continue
                overlap = iou_single(tuple(gt_bbox), tuple(other_bbox))
                if overlap > self.iou_threshold:
                    return (
                        "occlusion",
                        0.85,
                        f"iou_with_other_gt={overlap:.3f}",
                    )

        # 3. Motion surprise — KF innovation norm exceeds threshold
        if audit:
            innovation = audit.get("innovation")
            innovation_cov = audit.get("innovation_covariance")
            if innovation is not None and innovation_cov is not None:
                inn = np.asarray(innovation)
                inn_cov = np.asarray(innovation_cov)
                try:
                    # Use pseudoinverse (pinv) instead of inv for numerical stability.
                    # np.linalg.inv raises only for exactly singular matrices; near-singular
                    # matrices silently produce garbage values. pinv handles both via SVD.
                    # max(0.0, ...) guards against floating-point negatives before sqrt.
                    inn_norm = float(np.sqrt(max(0.0, inn @ np.linalg.pinv(inn_cov) @ inn)))
                    if inn_norm > self.innovation_multiplier:
                        return (
                            "motion_surprise",
                            min(0.95, 0.5 + inn_norm / 10.0),
                            f"mahalanobis_innovation={inn_norm:.2f} > {self.innovation_multiplier}",
                        )
                except np.linalg.LinAlgError:
                    pass

        # 4. Appearance ambiguity — top-2 appearance costs within threshold
        if audit:
            decomps = audit.get("decompositions", [])
            app_costs = []
            for d in decomps:
                if isinstance(d, dict):
                    ac = d.get("component_costs", {}).get("appearance")
                elif isinstance(d, CostDecomposition):
                    ac = d.component_costs.get("appearance")
                else:
                    ac = None
                if ac is not None:
                    app_costs.append(ac)
            if len(app_costs) >= 2:
                app_costs_sorted = sorted(app_costs)
                gap = app_costs_sorted[1] - app_costs_sorted[0]
                if gap < self.appearance_ambiguity_threshold:
                    return (
                        "appearance_ambiguity",
                        0.82,
                        f"app_cost_gap={gap:.3f} < {self.appearance_ambiguity_threshold}",
                    )

        # 5. Threshold mismatch — correct match existed but above threshold
        if audit:
            margin = audit.get("margin")
            threshold = audit.get("threshold")
            best_cost = audit.get("best_cost")
            if best_cost is not None and threshold is not None:
                if best_cost > threshold and best_cost < threshold * 1.5:
                    return (
                        "threshold_mismatch",
                        0.75,
                        f"best_cost={best_cost:.3f} > threshold={threshold:.3f}",
                    )

        # 6. Confidence drop
        if dets:
            confs = [d.confidence for d in dets]
            min_conf = min(confs)
            if min_conf < 0.3:
                return (
                    "confidence_drop",
                    0.60,
                    f"min_det_conf={min_conf:.2f}",
                )

        # Fallback
        return ("detection_miss", 0.40, "no specific cause identified; defaulting to detection_miss")

    # ------------------------------------------------------------------
    # False Positive classification
    # ------------------------------------------------------------------

    def classify_false_positive(
        self,
        error: Dict,
        gt: Dict,
        dets: List[Detection],
    ) -> Tuple[str, float, str]:
        """
        Priority: detector_hallucination > double_detection > background_confusion
        """
        track_bbox = error.get("track_bbox")
        gt_bboxes = gt.get("gt_bboxes", [])
        matched_gt_ids = gt.get("matched_gt_ids", set())

        # 1. Detector hallucination — no GT box within IoU > 0.3
        if track_bbox is not None and gt_bboxes:
            gt_arr = np.array(gt_bboxes)
            track_arr = np.array([track_bbox])
            ious = iou_batch(track_arr, gt_arr)[0]
            max_iou = float(np.max(ious)) if len(ious) > 0 else 0.0
            if max_iou < 0.3:
                return (
                    "detector_hallucination",
                    0.90,
                    f"no_gt_iou>0.3; max_iou={max_iou:.3f}",
                )

            # 2. Double detection — another detection already matched this GT
            best_gt_idx = int(np.argmax(ious))
            if best_gt_idx in matched_gt_ids:
                return (
                    "double_detection",
                    0.85,
                    f"gt_idx={best_gt_idx} already matched; iou={ious[best_gt_idx]:.3f}",
                )

            # 3. Background confusion
            distractor = gt.get("distractor_bboxes", [])
            if distractor:
                dist_arr = np.array(distractor)
                dist_ious = iou_batch(track_arr, dist_arr)[0]
                if float(np.max(dist_ious)) > 0.3:
                    return (
                        "background_confusion",
                        0.80,
                        f"overlap_with_distractor; max_iou={float(np.max(dist_ious)):.3f}",
                    )

        elif track_bbox is not None and not gt_bboxes:
            return ("detector_hallucination", 0.95, "no GT objects in frame")

        return ("background_confusion", 0.50, "unclassified FP; defaulting to background_confusion")

    # ------------------------------------------------------------------
    # False Negative classification
    # ------------------------------------------------------------------

    def classify_false_negative(
        self,
        error: Dict,
        gt: Dict,
        dets: List[Detection],
        audit: Optional[Dict],
    ) -> Tuple[str, float, str]:
        """
        Priority: detector_fn > association_fn
        """
        gt_bbox = gt.get("bbox")

        # 1. Detector FN — GT present, no detection produced
        if gt_bbox is not None and dets:
            det_bboxes = np.array([d.bbox for d in dets])
            gt_arr = np.array([gt_bbox])
            ious = iou_batch(gt_arr, det_bboxes)[0]
            max_iou = float(np.max(ious)) if len(ious) > 0 else 0.0
            if max_iou < self.iou_threshold:
                return (
                    "detector_fn",
                    0.90,
                    f"no_det_iou>{self.iou_threshold} for GT; max_iou={max_iou:.3f}",
                )
            else:
                # Detection exists but was not matched correctly
                best_det_idx = int(np.argmin(ious))
                return (
                    "association_fn",
                    0.80,
                    f"detection exists (iou={max_iou:.3f}) but not matched to correct track",
                )
        elif gt_bbox is not None and not dets:
            return ("detector_fn", 0.95, "no detections in frame for this GT object")

        return ("detector_fn", 0.40, "no GT bbox available; defaulting to detector_fn")

    # ------------------------------------------------------------------
    # Validation: predictive AUROC
    # ------------------------------------------------------------------

    def validate_taxonomy(
        self,
        records: List[FailureRecord],
        n_folds: int = 5,
    ) -> float:
        """
        Logistic regression AUROC for cause-prediction.

        Uses binary cause-features (one per category) to predict IDSW events.
        Target: > 0.65.

        Returns
        -------
        float
            Mean AUROC across folds.
        """
        try:
            from sklearn.linear_model import LogisticRegression
            from sklearn.model_selection import cross_val_score
        except ImportError:
            raise ImportError("scikit-learn is required for validate_taxonomy()")

        if len(records) < n_folds * 2:
            return 0.0

        # Build feature matrix: one-hot cause encoding
        cause_to_idx = {c: i for i, c in enumerate(FAILURE_CAUSES)}
        X = np.zeros((len(records), len(FAILURE_CAUSES)), dtype=np.float64)
        y = np.zeros(len(records), dtype=np.int32)

        for i, rec in enumerate(records):
            if rec.cause in cause_to_idx:
                X[i, cause_to_idx[rec.cause]] = 1.0
            y[i] = 1 if rec.error_type == "IDSW" else 0

        # Need both classes
        if len(np.unique(y)) < 2:
            return 0.0

        clf = LogisticRegression(max_iter=1000, solver="lbfgs")
        scores = cross_val_score(clf, X, y, cv=n_folds, scoring="roc_auc")
        return float(np.mean(scores))
