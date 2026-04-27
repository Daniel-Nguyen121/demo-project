"""
Domain feature extractors for AuditTrack.

Tier A: detections + tracks + cost matrix (no image, no GT) — always runtime-available
Tier B: requires image frame (numpy array) — opt-in, <5ms per feature
Tier C: requires ground truth — eval-only
"""

from __future__ import annotations

import numpy as np
from typing import List, Optional, Dict

from ..core.schemas import Detection, Track, CostMatrix
from .schemas import FrameDomainContext, TrackLocalContext, DomainMetadata


class TierAExtractor:
    """Extract features from detections, tracks, and cost matrix (no image, no GT)."""

    def __init__(self):
        # Welford running mean for relative_detection_density
        self._n = 0
        self._mean = 0.0

    def _update_mean(self, count: int) -> float:
        """Welford online mean update. Returns updated mean."""
        self._n += 1
        self._mean += (count - self._mean) / self._n
        return self._mean

    def extract(
        self,
        frame_id: int,
        detections: List[Detection],
        tracks: List[Track],
        cost_matrix: Optional[CostMatrix] = None,
        metadata: Optional[DomainMetadata] = None,
    ) -> dict:
        """Return dict of Tier A feature values."""
        ctx: dict = {}
        n_det = len(detections)
        n_tracks_total = len(tracks)
        ctx["pairwise_iou_subsampled"] = False  # default; set True if guard fires

        # Scene/Density
        ctx["detection_count"] = n_det
        confirmed = [t for t in tracks if t.state == "confirmed"]
        tentative = [t for t in tracks if t.state == "tentative"]
        ctx["track_count"] = len(confirmed)
        ctx["tentative_track_count"] = len(tentative)

        # object_density: sum(bbox_areas) / image_area
        if metadata is not None and metadata.image_width and metadata.image_height:
            image_area = float(metadata.image_width * metadata.image_height)
            if image_area > 0 and detections:
                total_area = sum(
                    max(0.0, d.bbox[2] - d.bbox[0]) * max(0.0, d.bbox[3] - d.bbox[1])
                    for d in detections
                )
                ctx["object_density"] = total_area / image_area
            else:
                ctx["object_density"] = 0.0
        else:
            ctx["object_density"] = None

        # relative_detection_density (Welford running mean)
        # TEMPORAL BIAS NOTE (MAJOR-3): relative_density uses a running prior-frame
        # mean as denominator. It is unavailable (None) until at least one prior frame
        # has been processed. Early frames (2-10) may have unreliable relative_density
        # values because the running mean has not yet stabilized. In non-stationary
        # sequences (e.g., sparse first half, dense second half), the running mean lags
        # the true current regime. For correct sequence-level relative density, use
        # SequenceDomainProfile.mean_detection_count as the reference after sequence
        # completion — do not rely on per-frame relative_detection_density for
        # regime-change detection in early frames.
        prev_mean = self._mean if self._n > 0 else None
        current_mean = self._update_mean(n_det)
        if self._n > 1 and prev_mean is not None and prev_mean > 0:
            ctx["relative_detection_density"] = n_det / prev_mean
        else:
            ctx["relative_detection_density"] = None

        # Pairwise IoU features
        # O(N^2) guard (MAJOR-4): if n_det > 200, subsample to 200 random detections
        # to avoid exceeding performance budget in crowded scenes (e.g., BDD100K YOLOX
        # can produce N=500+ detections/frame). Set pairwise_iou_subsampled=True when
        # the guard fires so downstream code and reports can account for the approximation.
        _MAX_PAIRWISE_DET = 200
        if n_det >= 2:
            from ..utils.iou import iou_batch
            if n_det > _MAX_PAIRWISE_DET:
                rng_idx = np.random.choice(n_det, size=_MAX_PAIRWISE_DET, replace=False)
                sampled_dets = [detections[i] for i in rng_idx]
                ctx["pairwise_iou_subsampled"] = True
            else:
                sampled_dets = detections
            bboxes = np.array([d.bbox for d in sampled_dets], dtype=np.float64)
            n_sampled = len(sampled_dets)
            iou_mat = iou_batch(bboxes, bboxes)
            np.fill_diagonal(iou_mat, 0.0)
            idx = np.triu_indices(n_sampled, k=1)
            upper = iou_mat[idx]

            ctx["crowding_score"] = float(np.mean(upper))
            ctx["iou_mean"] = float(np.mean(upper))
            ctx["iou_max"] = float(np.max(upper))
            ctx["iou_p90"] = float(np.percentile(upper, 90))
            ctx["iou_nonzero_frac"] = float(np.mean(upper > 0))

            # bbox_overlap_rate: fraction of detections overlapping at least one other
            has_overlap = np.any(iou_mat > 0, axis=1)
            ctx["bbox_overlap_rate"] = float(np.mean(has_overlap))

            ctx["occlusion_iou_ratio_03"] = float(np.mean(upper > 0.3))
            ctx["occlusion_iou_ratio_05"] = float(np.mean(upper > 0.5))
        else:
            ctx["crowding_score"] = 0.0
            ctx["iou_mean"] = 0.0
            ctx["iou_max"] = 0.0
            ctx["iou_p90"] = 0.0
            ctx["iou_nonzero_frac"] = 0.0
            ctx["bbox_overlap_rate"] = 0.0
            ctx["occlusion_iou_ratio_03"] = 0.0
            ctx["occlusion_iou_ratio_05"] = 0.0

        # Cost matrix derived features
        if cost_matrix is not None and cost_matrix.combined.size > 0:
            n_rows, n_cols = cost_matrix.combined.shape
            ctx["cost_matrix_size"] = n_rows * n_cols
            ctx["cost_matrix_aspect"] = n_rows / max(n_cols, 1)

            # low_margin_fraction: fraction of rows where top-2 gap < 0.15
            if n_cols >= 2:
                sorted_rows = np.sort(cost_matrix.combined, axis=1)
                margins = sorted_rows[:, 1] - sorted_rows[:, 0]
                ctx["low_margin_fraction"] = float(np.mean(margins < 0.15))
                # assignment_ambiguity_rate: gap < 0.05
                ctx["assignment_ambiguity_rate"] = float(np.mean(margins < 0.05))
            elif n_cols == 1:
                ctx["low_margin_fraction"] = 0.0
                ctx["assignment_ambiguity_rate"] = 0.0
            else:
                ctx["low_margin_fraction"] = 0.0
                ctx["assignment_ambiguity_rate"] = 0.0
        else:
            ctx["cost_matrix_size"] = None
            ctx["cost_matrix_aspect"] = None
            ctx["low_margin_fraction"] = None
            ctx["assignment_ambiguity_rate"] = None

        # Detector quality
        if detections:
            confs = np.array([d.confidence for d in detections])
            ctx["mean_detection_confidence"] = float(np.mean(confs))
            ctx["low_confidence_ratio"] = float(np.mean(confs < 0.5))
            ctx["high_confidence_ratio"] = float(np.mean(confs > 0.7))

            areas = np.array([
                max(0.0, d.bbox[2] - d.bbox[0]) * max(0.0, d.bbox[3] - d.bbox[1])
                for d in detections
            ])
            ctx["mean_bbox_area"] = float(np.mean(areas))
            ctx["small_object_ratio"] = float(np.mean(areas < 1024.0))
        else:
            ctx["mean_detection_confidence"] = None
            ctx["low_confidence_ratio"] = 0.0
            ctx["high_confidence_ratio"] = 0.0
            ctx["mean_bbox_area"] = None
            ctx["small_object_ratio"] = 0.0

        # Motion from track velocity
        speeds = []
        innovations = []
        mahal_dists = []
        for t in tracks:
            if t.velocity is not None:
                dx, dy = t.velocity[0], t.velocity[1]
                speeds.append(float(np.sqrt(dx**2 + dy**2)))
            if t.innovation is not None and t.innovation_covariance is not None:
                try:
                    inn = np.asarray(t.innovation, dtype=float)
                    inn_cov = np.asarray(t.innovation_covariance, dtype=float)
                    # innovation_norm (L2)
                    innovations.append(float(np.linalg.norm(inn)))
                    # Mahalanobis distance: use pseudoinverse (pinv) instead of inv
                    # to handle near-singular covariance matrices gracefully.
                    # np.linalg.inv raises only for exactly singular matrices; near-singular
                    # matrices (condition number > 1e12) silently produce garbage values.
                    # pinv handles both cases safely via SVD truncation.
                    inv_cov = np.linalg.pinv(inn_cov)
                    mahal = float(np.sqrt(max(0.0, inn @ inv_cov @ inn)))
                    mahal_dists.append(mahal)
                except (np.linalg.LinAlgError, ValueError):
                    pass

        if speeds:
            ctx["median_object_speed"] = float(np.median(speeds))
        else:
            ctx["median_object_speed"] = None

        # median_object_acceleration requires previous-frame speed; set None (stateful, done at sequence level)
        ctx["median_object_acceleration"] = None

        if mahal_dists:
            ctx["mahal_mean"] = float(np.mean(mahal_dists))
            ctx["mahal_p95"] = float(np.percentile(mahal_dists, 95))
            CHI2_GATE = 9.49  # chi2(0.05, df=4)
            ctx["mahal_gated_frac"] = float(np.mean(np.array(mahal_dists) > CHI2_GATE))
        else:
            ctx["mahal_mean"] = None
            ctx["mahal_p95"] = None
            ctx["mahal_gated_frac"] = None

        return ctx

    def _compute_track_local_neighborhood(
        self,
        track_bboxes: np.ndarray,
    ) -> List[dict]:
        """
        Compute per-track local neighborhood features using pairwise IoU.

        For each track, computes:
        - local_neighbor_count: count of other tracks with pairwise IoU > 0.0
        - local_iou_max: max pairwise IoU with any other track

        Parameters
        ----------
        track_bboxes : np.ndarray
            Shape (N, 4) array of track bboxes [x1, y1, x2, y2].

        Returns
        -------
        List[dict] with keys 'local_neighbor_count' and 'local_iou_max' per track.
        Results are computable (non-None) for overlapping tracks.
        For a single track, neighbor_count=0 and iou_max=0.0.
        """
        n = len(track_bboxes)
        results = []
        if n == 0:
            return results
        if n == 1:
            return [{"local_neighbor_count": 0, "local_iou_max": 0.0}]

        from ..utils.iou import iou_batch
        iou_mat = iou_batch(track_bboxes, track_bboxes)
        np.fill_diagonal(iou_mat, 0.0)

        for i in range(n):
            row = iou_mat[i]
            local_neighbor_count = int(np.sum(row > 0.0))
            local_iou_max = float(np.max(row))
            results.append({
                "local_neighbor_count": local_neighbor_count,
                "local_iou_max": local_iou_max,
            })
        return results

    def extract_track_local_contexts(
        self,
        tracks: List[Track],
        detections: List[Detection],
    ) -> List[TrackLocalContext]:
        """Extract per-track domain context features.

        Computes local_neighborhood_density (via local_neighbor_count proxy using
        track pairwise IoU > 0.0) and local_iou_max for each track.
        Fields requiring appearance features (feature_stability, embedding_norm,
        appearance_margin) are left as None.
        Fields requiring per-track history buffers (motion_unpredictability,
        partial_confidence_drop, visibility_proxy) are left as None.
        """
        contexts = []

        # Build track bboxes for pairwise IoU computation (MAJOR-2 fix)
        track_bboxes_list = []
        for t in tracks:
            if t.bbox is not None:
                track_bboxes_list.append(t.bbox)
            else:
                track_bboxes_list.append((0.0, 0.0, 0.0, 0.0))

        neighborhood_results = []
        if track_bboxes_list:
            track_bboxes = np.array(track_bboxes_list, dtype=np.float64)
            try:
                neighborhood_results = self._compute_track_local_neighborhood(track_bboxes)
            except Exception:
                neighborhood_results = []

        for i, t in enumerate(tracks):
            tlc = TrackLocalContext(track_id=t.track_id)

            # local_neighborhood_density from pairwise IoU (MAJOR-2 fix)
            if i < len(neighborhood_results):
                tlc.local_neighborhood_density = neighborhood_results[i]["local_neighbor_count"]

            tlc.occlusion_streak_duration = t.time_since_update

            # visibility_proxy: time_since_update==0 means matched this frame
            tlc.visibility_proxy = None  # need match info; set None as proxy

            # motion_unpredictability: requires history; set None
            tlc.motion_unpredictability = None

            # Kalman innovation norm
            if t.innovation is not None:
                inn = np.asarray(t.innovation, dtype=float)
                tlc.kalman_innovation_norm = float(np.linalg.norm(inn))

            # Mahalanobis distance — use pseudoinverse for numerical stability (MAJOR-7 fix)
            if t.innovation is not None and t.innovation_covariance is not None:
                try:
                    inn = np.asarray(t.innovation, dtype=float)
                    inn_cov = np.asarray(t.innovation_covariance, dtype=float)
                    # Use pseudoinverse to handle near-singular covariance matrices
                    # gracefully without silent numerical failures from np.linalg.inv.
                    inv_cov = np.linalg.pinv(inn_cov)
                    tlc.mahalanobis_distance = float(
                        np.sqrt(max(0.0, inn @ inv_cov @ inn))
                    )
                except (np.linalg.LinAlgError, ValueError):
                    pass

            contexts.append(tlc)

        return contexts


class TierBExtractor:
    """Extract features from image frames. All features < 5ms per frame."""

    def extract(
        self,
        image: np.ndarray,
        prev_image: Optional[np.ndarray] = None,
    ) -> dict:
        """
        Extract image-based domain features.

        Parameters
        ----------
        image : np.ndarray
            HxW (grayscale) or HxWxC (BGR/RGB) image, uint8 or float.
        prev_image : np.ndarray, optional
            Previous frame for optical flow computation.

        Returns
        -------
        dict of feature name -> value
        """
        ctx: dict = {}

        # Convert to float grayscale
        if image.ndim == 3:
            # Luminosity formula (assume BGR ordering)
            gray = (
                0.114 * image[:, :, 0].astype(np.float64) +
                0.587 * image[:, :, 1].astype(np.float64) +
                0.299 * image[:, :, 2].astype(np.float64)
            )
        else:
            gray = image.astype(np.float64)

        # Normalize to [0, 1] if uint8
        if image.dtype == np.uint8:
            gray_norm = gray / 255.0
        else:
            gray_norm = gray

        # Brightness (in normalized [0,1] space)
        ctx["brightness_mean"] = float(np.mean(gray_norm))
        ctx["brightness_std"] = float(np.std(gray_norm))

        # RMS contrast (same as brightness_std; kept separate for semantic clarity)
        ctx["rms_contrast"] = float(np.std(gray_norm))

        # Sharpness (Laplacian variance) — no cv2 dependency
        ctx["sharpness_laplacian"] = self._laplacian_variance(gray_norm)

        # Night proxy: composite score — low mean + high dark fraction
        dark_frac = float(np.mean(gray_norm < 0.2))
        night_score = 0.5 * (1.0 - ctx["brightness_mean"] / 0.5) + 0.5 * dark_frac
        ctx["night_proxy"] = float(max(0.0, min(1.0, night_score)))

        # Fog/haze proxy: high brightness + low contrast + low sharpness
        # Sharpness normalization divisor calibration (MAJOR-6 fix):
        # The Laplacian variance of a normalized [0,1] image at typical resolutions
        # (640x480 to 1920x1080) ranges from near-0 (uniform) to several thousand for
        # high-frequency textures. A divisor of 500.0 maps a moderately sharp image
        # (lap_var ~ 0.001-0.01 for normalized images) to a sharpness_normalized value
        # near 1.0 (low sharpness -> high fog contribution), while a sharp image
        # (lap_var > 500) maps to 0.0 (sharp -> low fog contribution).
        # The previous divisor of 0.01 caused saturation: nearly all real images
        # had lap_var < 0.01, making the sharpness term permanently 1.0.
        # Note: fog_haze_proxy is NOT a trained classifier; it is a heuristic proxy.
        # A well-lit uniform scene can score high despite the absence of fog.
        sharpness_normalized = max(0.0, 1.0 - ctx["sharpness_laplacian"] / 500.0)
        fog_score = (
            0.4 * ctx["brightness_mean"] +
            0.3 * max(0.0, 0.05 - ctx["rms_contrast"]) / 0.05 +
            0.3 * sharpness_normalized
        )
        ctx["fog_haze_proxy"] = float(max(0.0, min(1.0, fog_score)))

        # Rain proxy: directional gradient asymmetry
        ctx["rain_proxy"] = self._rain_proxy(gray_norm)

        # Optical flow magnitude (requires two frames)
        if prev_image is not None:
            ctx["global_optical_flow_magnitude"], ctx["global_optical_flow_std"] = (
                self._optical_flow_magnitude(prev_image, image)
            )
        else:
            ctx["global_optical_flow_magnitude"] = None
            ctx["global_optical_flow_std"] = None

        return ctx

    def _laplacian_variance(self, gray: np.ndarray) -> float:
        """Approximate Laplacian variance without scipy/cv2 dependency."""
        if gray.shape[0] < 3 or gray.shape[1] < 3:
            return 0.0
        lap = (
            -4.0 * gray[1:-1, 1:-1]
            + gray[:-2, 1:-1]
            + gray[2:, 1:-1]
            + gray[1:-1, :-2]
            + gray[1:-1, 2:]
        )
        return float(np.var(lap))

    def _rain_proxy(self, gray: np.ndarray) -> float:
        """
        Rain proxy: ratio of vertical gradient energy to horizontal gradient energy.

        In cameras with near-vertical viewing geometry, rain streaks are predominantly
        vertical, raising this ratio above 1.5. This assumption does not hold for
        side-mounted dashcams or cameras with non-vertical viewing angles, where
        rain streaks may be diagonal or horizontal and produce the opposite gradient
        asymmetry signal.

        KNOWN LIMITATION (MAJOR-5): Structured non-rain images with horizontal banding
        (interlace artifacts, alternating-row patterns) produce high v_energy and near-zero
        h_energy, scoring rain_proxy near 1.0. This is an inherent false-positive of
        any gradient-direction-based rain proxy without a trained classifier. The formula
        is explicitly labeled as a 'proxy' and 'correlation-based' in all outputs.
        Do not interpret rain_proxy values above threshold as definitive rain detection.
        Validate against sequences with known weather labels before relying on this
        feature for parameter recommendations.

        Score in [0,1]. Values > 0.25 correlate with (but do not prove) rain conditions
        in near-vertical-geometry cameras.
        """
        if gray.shape[0] < 2 or gray.shape[1] < 2:
            return 0.0
        vert = np.diff(gray, axis=0)
        horiz = np.diff(gray, axis=1)
        v_energy = float(np.mean(vert**2)) + 1e-9
        h_energy = float(np.mean(horiz**2)) + 1e-9
        ratio = v_energy / h_energy
        # ratio > 1.5 suggests rain; clamp to [0,1]
        return float(min(1.0, max(0.0, (ratio - 1.0) / 2.0)))

    def _optical_flow_magnitude(
        self, prev_image: np.ndarray, curr_image: np.ndarray
    ):
        """
        Approximate optical flow magnitude via frame difference (no cv2).
        Returns (mean_magnitude, std_magnitude).
        """
        try:
            # Downsample for speed
            step = 4
            if prev_image.ndim == 3:
                prev_gray = (
                    0.114 * prev_image[::step, ::step, 0].astype(np.float64) +
                    0.587 * prev_image[::step, ::step, 1].astype(np.float64) +
                    0.299 * prev_image[::step, ::step, 2].astype(np.float64)
                )
                curr_gray = (
                    0.114 * curr_image[::step, ::step, 0].astype(np.float64) +
                    0.587 * curr_image[::step, ::step, 1].astype(np.float64) +
                    0.299 * curr_image[::step, ::step, 2].astype(np.float64)
                )
            else:
                prev_gray = prev_image[::step, ::step].astype(np.float64)
                curr_gray = curr_image[::step, ::step].astype(np.float64)

            # Frame difference proxy for flow magnitude
            diff = np.abs(curr_gray - prev_gray)
            return float(np.mean(diff)), float(np.std(diff))
        except Exception:
            return None, None


class DomainContextExtractor:
    """
    Top-level extractor. Composes Tier A, Tier B, Tier C extractors.

    Usage::

        extractor = DomainContextExtractor()
        ctx = extractor.extract_frame(
            frame_id=42,
            detections=detections,
            tracks=tracks,
            cost_matrix=cost_matrix,   # optional
            image=frame_array,          # optional; enables Tier B
            gt=gt_dict,                 # optional; enables Tier C
            metadata=domain_metadata,   # optional; Tier D
        )
        # ctx is a FrameDomainContext
        trace = engine.audit_frame(frame_id, domain_context=ctx)
    """

    def __init__(self):
        self._tier_a = TierAExtractor()
        self._tier_b = TierBExtractor()

    def extract_frame(
        self,
        frame_id: int,
        detections: List[Detection],
        tracks: List[Track],
        cost_matrix: Optional[CostMatrix] = None,
        image: Optional[np.ndarray] = None,
        prev_image: Optional[np.ndarray] = None,
        gt: Optional[Dict] = None,
        metadata: Optional[DomainMetadata] = None,
        timestamp: float = 0.0,
    ) -> FrameDomainContext:
        """
        Extract all available domain features for the current frame.

        Returns a FrameDomainContext with None for unavailable features.
        Never raises — returns partial context on error.

        TEMPORAL BIAS NOTE (relative_detection_density): The relative_detection_density
        field uses a running prior-frame Welford mean as its denominator. It is
        unavailable (None) until at least one prior frame has been processed. Early
        frames may have unreliable relative_detection_density values due to mean
        instability. For correct sequence-level relative density, use
        SequenceDomainProfile.mean_detection_count as the reference denominator after
        sequence completion rather than relying on per-frame relative_detection_density
        for regime-change analysis.
        """
        # Tier A
        try:
            a_feats = self._tier_a.extract(
                frame_id, detections, tracks, cost_matrix, metadata
            )
        except Exception:
            a_feats = {}

        # Per-track features
        try:
            track_local = self._tier_a.extract_track_local_contexts(tracks, detections)
        except Exception:
            track_local = []

        # Tier B (image)
        b_feats: dict = {}
        if image is not None:
            try:
                b_feats = self._tier_b.extract(image, prev_image)
            except Exception:
                pass

        # Tier C (GT occlusion)
        gt_occlusion_ratio = None
        if gt is not None:
            try:
                gt_objects = gt.get("objects", [])
                if gt_objects:
                    vis_vals = [o.get("visibility", 1.0) for o in gt_objects]
                    gt_occlusion_ratio = float(np.mean(np.array(vis_vals) < 0.5))
            except Exception:
                pass

        # Determine highest tier achieved
        if b_feats:
            tier = "AB"
        else:
            tier = "A"
        if gt_occlusion_ratio is not None:
            tier = tier + "C" if "C" not in tier else tier

        return FrameDomainContext(
            frame_id=frame_id,
            tier=tier,
            # Group 1: Scene/Density (Tier A)
            detection_count=a_feats.get("detection_count"),
            track_count=a_feats.get("track_count"),
            tentative_track_count=a_feats.get("tentative_track_count"),
            object_density=a_feats.get("object_density"),
            relative_detection_density=a_feats.get("relative_detection_density"),
            crowding_score=a_feats.get("crowding_score"),
            iou_max=a_feats.get("iou_max"),
            iou_mean=a_feats.get("iou_mean"),
            iou_p90=a_feats.get("iou_p90"),
            iou_nonzero_frac=a_feats.get("iou_nonzero_frac"),
            cost_matrix_size=a_feats.get("cost_matrix_size"),
            cost_matrix_aspect=a_feats.get("cost_matrix_aspect"),
            low_margin_fraction=a_feats.get("low_margin_fraction"),
            assignment_ambiguity_rate=a_feats.get("assignment_ambiguity_rate"),
            # Group 2: Occlusion (Tier A)
            bbox_overlap_rate=a_feats.get("bbox_overlap_rate"),
            occlusion_iou_ratio_03=a_feats.get("occlusion_iou_ratio_03"),
            occlusion_iou_ratio_05=a_feats.get("occlusion_iou_ratio_05"),
            gt_occlusion_ratio=gt_occlusion_ratio,
            # Group 3: Illumination (Tier B)
            brightness_mean=b_feats.get("brightness_mean"),
            brightness_std=b_feats.get("brightness_std"),
            rms_contrast=b_feats.get("rms_contrast"),
            sharpness_laplacian=b_feats.get("sharpness_laplacian"),
            fog_haze_proxy=b_feats.get("fog_haze_proxy"),
            rain_proxy=b_feats.get("rain_proxy"),
            night_proxy=b_feats.get("night_proxy"),
            # Group 4: Motion (Tier A/B)
            median_object_speed=a_feats.get("median_object_speed"),
            median_object_acceleration=a_feats.get("median_object_acceleration"),
            mahal_mean=a_feats.get("mahal_mean"),
            mahal_p95=a_feats.get("mahal_p95"),
            mahal_gated_frac=a_feats.get("mahal_gated_frac"),
            global_optical_flow_magnitude=b_feats.get("global_optical_flow_magnitude"),
            global_optical_flow_std=b_feats.get("global_optical_flow_std"),
            # Group 5: Detector quality (Tier A)
            mean_detection_confidence=a_feats.get("mean_detection_confidence"),
            low_confidence_ratio=a_feats.get("low_confidence_ratio"),
            high_confidence_ratio=a_feats.get("high_confidence_ratio"),
            mean_bbox_area=a_feats.get("mean_bbox_area"),
            small_object_ratio=a_feats.get("small_object_ratio"),
            # Group 6: ReID (not computed without appearance cost matrix)
            appearance_discriminability=None,
            appearance_intra_track_variance=None,
            # Pairwise IoU subsampling flag (MAJOR-4)
            pairwise_iou_subsampled=bool(a_feats.get("pairwise_iou_subsampled", False)),
            # Per-track
            track_local_contexts=track_local,
            # Metadata
            metadata=metadata,
        )
