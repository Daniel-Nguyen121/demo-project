# Domain Context Feature Catalog — AuditTrack

**Document type:** Feature engineering specification (implementer-ready)
**Date:** 2026-04-27
**Phase:** Domain-Aware AuditTrack Sprint
**Parent documents:** DOMAIN_SHIFT_COST_ANALYSIS.md, ADAPTER_CAPABILITY_REGISTRY.md, schemas.py

---

## 0. Conventions Used Throughout This Document

**Deployment availability codes:**
- `RUNTIME` — computable during live tracking; no GT, no image required unless noted
- `EVAL-ONLY` — requires GT annotations; only usable in offline evaluation
- `OFFLINE` — requires image frames or pre-computed artefacts; usable offline or in logging pipelines

**Level codes:**
- `frame-level` — one scalar (or vector) per frame
- `track-level` — one scalar per active track per frame
- `sequence-level` — one scalar aggregated over all frames in a sequence

**Notation:**
- `D` = list of `Detection` objects in the current frame (from `schemas.py`)
- `T` = list of active `Track` objects in the current frame
- `C` = `CostMatrix.combined` array, shape `(|T|, |D|)` (may be None if no tracks)
- `bbox_i` = `(x1, y1, x2, y2)` for object `i`
- `area(bbox)` = `(x2-x1) * (y2-y1)`
- `center(bbox)` = `((x1+x2)/2, (y1+y2)/2)`
- `iou_batch(A, B)` — from `utils/iou.py`, returns `(|A|, |B|)` matrix
- `np.nan` returned whenever a feature is undefined for the frame (e.g., zero detections)
- Sequence-level features are computed from per-frame values by aggregation (mean/std unless specified)

---

## 1. Group 1: Scene and Density Features

All features in this group require only `D`, `T`, and `C`. No image, no GT.

---

### Feature 1.1: detection_count

```
Feature: detection_count
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    detection_count = len(D)
Range: [0, inf), integer
Failure link: Indirectly links to DETECTION_MISS (if count drops vs. sequence mean)
              and DETECTOR_HALLUCINATION (if count spikes above sequence mean).
              Direction: high count -> increased DOUBLE_DETECTION risk.
Implementation note: Always defined; returns 0 for empty frames.
```

---

### Feature 1.2: track_count

```
Feature: track_count
Type: frame-level
Input: T (list[Track])
Deployment availability: RUNTIME
Formula:
    track_count = len([t for t in T if t.state == "confirmed"])
    # count only confirmed tracks to match association-stage inputs;
    # tentative tracks should be tracked separately via tentative_track_count
    tentative_track_count = len([t for t in T if t.state == "tentative"])
Range: [0, inf), integer
Failure link: Large discrepancy between track_count and detection_count on a single frame
              indicates a fragmentation or birth-death event.
Implementation note: Use Track.state field. If adapter does not distinguish states,
                     set track_count = len(T).
```

---

### Feature 1.3: object_density

```
Feature: object_density
Type: frame-level
Input: D (list[Detection]), image dimensions (H, W) — from first frame or metadata
Deployment availability: RUNTIME
Formula:
    total_area = H * W
    if len(D) == 0:
        object_density = 0.0
    else:
        bbox_areas = [area(d.bbox) for d in D]
        object_density = sum(bbox_areas) / total_area
    # object_density is the fraction of the image covered by detected bboxes.
    # Values > 1 are possible if bboxes overlap.
Range: [0, inf), float; typical range [0, 2]
Failure link: High density -> OCCLUSION, APPEARANCE_AMBIGUITY, DOUBLE_DETECTION risk.
              Direction: positive correlation with all three.
Implementation note: H and W must be stored at sequence initialization. If unknown, use
                     max(x2 for all bboxes)*1.1 as a proxy image width, similarly for H.
                     Clip at 0 to avoid negative areas from malformed bboxes.
```

---

### Feature 1.4: relative_detection_density

```
Feature: relative_detection_density
Type: frame-level
Input: D (list[Detection]), sequence-level mean detection_count (mu_D)
Deployment availability: RUNTIME (requires streaming mean from prior frames)
Formula:
    if mu_D == 0:
        relative_detection_density = np.nan
    else:
        relative_detection_density = len(D) / mu_D
    # Streaming mean: update mu_D = (mu_D * (n-1) + len(D)) / n each frame.
    # On frame 0, mu_D is set to len(D) and relative_detection_density = 1.0.
Range: [0, inf), float; 1.0 = exactly at sequence mean
Failure link: Values > 1.5 signal density spike -> increased association ambiguity.
              Values < 0.5 signal density trough -> possible scene cut or DETECTION_MISS.
              Direction: |relative_detection_density - 1| positively correlates with
              MOTION_SURPRISE (tracker Kalman was calibrated for a different density).
Implementation note: Use Welford's online algorithm for numerical stability if
                     tracking mean over thousands of frames:
                     n += 1
                     delta = len(D) - mu_D
                     mu_D += delta / n
```

---

### Feature 1.5: local_neighborhood_density

```
Feature: local_neighborhood_density
Type: track-level
Input: T (list[Track]), D (list[Detection]), radius_px (default: 100.0)
Deployment availability: RUNTIME
Formula:
    For each track t in T:
        cx_t, cy_t = center(t.bbox)
        count = 0
        for d in D:
            cx_d, cy_d = center(d.bbox)
            dist = sqrt((cx_t - cx_d)**2 + (cy_t - cy_d)**2)
            if dist < radius_px:
                count += 1
        local_neighborhood_density[t.track_id] = count
    # Returns a dict[int, int] mapping track_id -> neighbor detection count.
    # Note: self-detection (the detection matched to t) is included in the count;
    # subtract 1 if the matched detection idx is known.
Range: [0, len(D)], integer per track
Failure link: High local_neighborhood_density -> APPEARANCE_AMBIGUITY, OCCLUSION.
              Direction: positive, especially for appearance-dependent trackers.
Implementation note: For large D (>500 detections), vectorize:
                     centers_D = np.array([center(d.bbox) for d in D])  # (M, 2)
                     centers_T = np.array([center(t.bbox) for t in T])  # (N, 2)
                     dists = cdist(centers_T, centers_D)  # (N, M)
                     counts = (dists < radius_px).sum(axis=1)  # (N,)
```

---

### Feature 1.6: crowding_score

```
Feature: crowding_score
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    if len(D) < 2:
        crowding_score = 0.0
    else:
        bboxes = np.array([d.bbox for d in D])  # (N, 4)
        iou_mat = iou_batch(bboxes, bboxes)  # (N, N), diagonal = 1.0
        # Zero out diagonal and take upper triangle
        np.fill_diagonal(iou_mat, 0.0)
        n = len(D)
        n_pairs = n * (n - 1) / 2
        upper_tri = iou_mat[np.triu_indices(n, k=1)]  # (n_pairs,)
        crowding_score = upper_tri.mean()  # mean pairwise IoU
Range: [0, 1], float
Failure link: OCCLUSION, DOUBLE_DETECTION, APPEARANCE_AMBIGUITY.
              Direction: crowding_score > 0.1 significantly increases all three.
Implementation note: iou_batch from utils/iou.py handles N<2 gracefully (returns empty
                     array). The diagonal fill and upper-tri extraction should be done
                     in-place to avoid copying the full matrix twice.
```

---

### Feature 1.7: pairwise_iou_stats

```
Feature: pairwise_iou_stats
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    if len(D) < 2:
        return {"iou_max": 0.0, "iou_mean": 0.0, "iou_p90": 0.0, "iou_nonzero_frac": 0.0}
    bboxes = np.array([d.bbox for d in D])
    iou_mat = iou_batch(bboxes, bboxes)
    np.fill_diagonal(iou_mat, 0.0)
    upper = iou_mat[np.triu_indices(len(D), k=1)]
    iou_max = upper.max()
    iou_mean = upper.mean()
    iou_p90 = np.percentile(upper, 90)
    iou_nonzero_frac = (upper > 0).mean()
    return {"iou_max": iou_max, "iou_mean": iou_mean,
            "iou_p90": iou_p90, "iou_nonzero_frac": iou_nonzero_frac}
Range: each sub-field in [0, 1], float
Failure link: iou_max -> DOUBLE_DETECTION (if > 0.7); iou_mean -> OCCLUSION;
              iou_nonzero_frac -> crowding regime indicator.
Implementation note: Returns a dict; store as four separate float columns in the
                     FrameDomainContext dataclass.
```

---

### Feature 1.8: cost_matrix_size

```
Feature: cost_matrix_size
Type: frame-level
Input: C (CostMatrix), or directly len(T) and len(D)
Deployment availability: RUNTIME
Formula:
    if C is None:
        n_rows, n_cols = len(T), len(D)
    else:
        n_rows, n_cols = C.combined.shape if C.combined is not None else (0, 0)
    cost_matrix_size = n_rows * n_cols
    cost_matrix_aspect = n_rows / max(n_cols, 1)  # tracks-per-detection ratio
Range: cost_matrix_size in [0, inf); cost_matrix_aspect in [0, inf)
Failure link: Large size -> quadratic assignment complexity increase; cost_matrix_aspect
              >> 1 means many lost tracks being maintained.
              Direction: size correlates with ASSOCIATION_FN risk and latency.
Implementation note: This is a metadata feature useful for efficiency analysis.
                     cost_matrix_aspect > 2 may indicate max_age set too high.
```

---

### Feature 1.9: low_margin_fraction

```
Feature: low_margin_fraction
Type: frame-level
Input: C (CostMatrix), assignment result (list[Match], list[UnmatchedTrack])
Deployment availability: RUNTIME (requires cost matrix + assignment solution)
Formula:
    margin_threshold = 0.15  # configurable; default 0.15 cost units
    margins = []
    for match in matches:
        row = C.combined[C.track_ids.index(match.track_id), :]
        # Sort costs; best is match.cost; second_best is the next lowest
        sorted_costs = np.sort(row)
        if len(sorted_costs) >= 2:
            margin = sorted_costs[1] - sorted_costs[0]
        else:
            margin = np.inf  # only one candidate
        margins.append(margin)
    if len(margins) == 0:
        low_margin_fraction = np.nan
    else:
        low_margin_fraction = np.mean([m < margin_threshold for m in margins])
Range: [0, 1], float
Failure link: APPEARANCE_AMBIGUITY, THRESHOLD_MISMATCH.
              Direction: high low_margin_fraction means many matched tracks had nearly-tied
              alternatives — primary signal for association ambiguity.
Implementation note: If C.track_ids is a list, use index lookup. For large matrices,
                     use numpy argsort on each row instead of full sort.
                     CostDecomposition.margin stores this per-pair; use that if available.
```

---

### Feature 1.10: assignment_ambiguity_rate

```
Feature: assignment_ambiguity_rate
Type: frame-level
Input: C (CostMatrix), all active track rows
Deployment availability: RUNTIME
Formula:
    ambiguity_threshold = 0.10  # cost gap threshold; configurable
    n_ambiguous = 0
    n_total = len(C.track_ids) if C is not None else 0
    for i, tid in enumerate(C.track_ids if C is not None else []):
        row = C.combined[i, :]
        if C.gating_mask is not None:
            valid = row[~C.gating_mask[i, :]]
        else:
            valid = row
        if len(valid) < 2:
            continue
        sorted_valid = np.sort(valid)
        if sorted_valid[1] - sorted_valid[0] < ambiguity_threshold:
            n_ambiguous += 1
    assignment_ambiguity_rate = n_ambiguous / n_total if n_total > 0 else np.nan
Range: [0, 1], float
Failure link: APPEARANCE_AMBIGUITY, IDSW (direct): high ambiguity -> solver chooses
              slightly wrong assignment -> identity switch.
              Direction: strong positive correlation with IDSW rate.
Implementation note: ambiguity_threshold should match the tracker's assignment cost
                     scale. For IoU-based cost (distance = 1 - IoU), 0.10 is reasonable.
                     For appearance-augmented costs, calibrate separately.
```

---

## 2. Group 2: Occlusion and Visibility Features

---

### Feature 2.1: bbox_overlap_rate (PROXY — detection-only, no GT)

```
Feature: bbox_overlap_rate
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    # Proxy: fraction of detections that overlap at least one other detection at IoU > 0
    if len(D) < 2:
        bbox_overlap_rate = 0.0
    else:
        bboxes = np.array([d.bbox for d in D])
        iou_mat = iou_batch(bboxes, bboxes)
        np.fill_diagonal(iou_mat, 0.0)
        overlapping = (iou_mat > 0).any(axis=1)  # (N,) bool
        bbox_overlap_rate = overlapping.mean()
Range: [0, 1], float
Failure link: OCCLUSION (proxy). Direction: positive.
Note: This is a PROXY for occlusion, not ground truth occlusion.
      It measures whether detected bboxes overlap — not whether objects
      are physically occluded (which requires GT visibility fields).
Implementation note: For N detections, this is O(N^2) but vectorized via iou_batch.
                     Acceptable for N < 500. For larger N, subsample or use spatial
                     hashing to find overlap candidates.
```

---

### Feature 2.2: occlusion_iou_ratio_03 and occlusion_iou_ratio_05 (PROXY)

```
Feature: occlusion_iou_ratio_03, occlusion_iou_ratio_05
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    if len(D) < 2:
        occlusion_iou_ratio_03 = 0.0
        occlusion_iou_ratio_05 = 0.0
    else:
        bboxes = np.array([d.bbox for d in D])
        iou_mat = iou_batch(bboxes, bboxes)
        np.fill_diagonal(iou_mat, 0.0)
        upper = iou_mat[np.triu_indices(len(D), k=1)]
        n_pairs = len(upper)
        occlusion_iou_ratio_03 = (upper > 0.3).sum() / n_pairs
        occlusion_iou_ratio_05 = (upper > 0.5).sum() / n_pairs
Range: [0, 1], float each
Failure link: occlusion_iou_ratio_03 -> OCCLUSION, APPEARANCE_AMBIGUITY;
              occlusion_iou_ratio_05 -> DOUBLE_DETECTION risk.
              Direction: positive for all.
Note: PROXY only. GT-based occlusion requires visibility field (see Feature 2.4).
Implementation note: Reuse iou_mat computed for crowding_score and pairwise_iou_stats
                     in a single pass to avoid triple recomputation.
```

---

### Feature 2.3: track_visibility_proxy (PROXY — no GT)

```
Feature: track_visibility_proxy
Type: track-level
Input: T (list[Track]), D (list[Detection]), match (Match or None per track)
Deployment availability: RUNTIME
Formula:
    # Proxy: a track with time_since_update > 0 is estimated to be occluded/missed.
    # When matched, compute confidence ratio as visibility proxy.
    for t in T:
        if t.time_since_update > 0:
            # Not matched this frame; predicted as occluded or missed
            track_visibility_proxy[t.track_id] = 0.0
        else:
            # Matched; use matched detection confidence as proxy
            matched_det = get_matched_detection(t.track_id, matches, D)
            if matched_det is not None:
                track_visibility_proxy[t.track_id] = matched_det.confidence
            else:
                track_visibility_proxy[t.track_id] = 1.0  # fallback: fully visible
Range: [0, 1], float per track
Failure link: DETECTION_MISS, OCCLUSION.
              Direction: low track_visibility_proxy (0.0 = unmatched) -> OCCLUSION or
              DETECTION_MISS depending on whether bbox_overlap_rate is high.
Note: PROXY only. True visibility requires GT visibility field (see Feature 2.4).
Implementation note: get_matched_detection(track_id, matches, D) scans the matches list
                     for the entry with .track_id == track_id, returns D[match.detection_idx].
```

---

### Feature 2.4: gt_occlusion_ratio (EVAL-ONLY — requires GT visibility)

```
Feature: gt_occlusion_ratio
Type: frame-level
Input: GT annotations with visibility field (float in [0, 1], per MOT format)
Deployment availability: EVAL-ONLY
Formula:
    # MOT format: visibility in column 9 of the GT CSV (0=fully occluded, 1=fully visible)
    gt_visibilities = [gt_row.visibility for gt_row in gt_frame]
    if len(gt_visibilities) == 0:
        gt_occlusion_ratio = np.nan
    else:
        # Occluded = visibility < 0.5 (threshold follows MOT benchmark convention)
        gt_occlusion_ratio = np.mean([v < 0.5 for v in gt_visibilities])
Range: [0, 1], float
Failure link: OCCLUSION (ground truth confirmation).
              Direction: gt_occlusion_ratio > 0.3 is a high-occlusion frame.
Note: EVAL-ONLY. Not available at runtime.
      GT visibility format: MOT17/20 column index 9 (0-indexed), float in [0.0, 1.0].
      DanceTrack does not provide visibility; set to np.nan for that dataset.
Implementation note: Read GT file once per sequence, index by frame_id.
                     If visibility column is absent, mark as np.nan.
```

---

### Feature 2.5: occlusion_streak_duration (PROXY)

```
Feature: occlusion_streak_duration
Type: track-level
Input: T (list[Track]) — specifically Track.time_since_update
Deployment availability: RUNTIME
Formula:
    # time_since_update from Track schema is exactly the occlusion streak:
    # 0 = matched this frame, k = not matched for k consecutive frames
    for t in T:
        occlusion_streak_duration[t.track_id] = t.time_since_update
Range: [0, max_age], integer per track
Failure link: OCCLUSION, DETECTION_MISS, ASSOCIATION_FN.
              Direction: high streak -> increasing probability of ID fragmentation on
              re-detection. Streak > 5 correlates strongly with FRAG events.
Note: PROXY for occlusion. True cause of time_since_update > 0 could be
      detection failure (DETECTOR_FN) or association failure (ASSOCIATION_FN)
      or genuine occlusion. Use gt_occlusion_ratio to disambiguate in EVAL mode.
Implementation note: time_since_update is already populated in Track dataclass.
                     No additional computation required.
```

---

### Feature 2.6: partial_object_confidence_drop (PROXY)

```
Feature: partial_object_confidence_drop
Type: track-level
Input: Track match history (last N confidence values), current matched detection confidence
Deployment availability: RUNTIME (requires per-track confidence history buffer)
Formula:
    history_len = 5  # configurable; look back 5 frames
    for t in T:
        if len(confidence_history[t.track_id]) < 2:
            partial_object_confidence_drop[t.track_id] = 0.0
        else:
            recent = confidence_history[t.track_id][-history_len:]
            mean_past = np.mean(recent[:-1])
            current = recent[-1]  # this frame's confidence if matched
            partial_object_confidence_drop[t.track_id] = mean_past - current
            # Positive value = confidence dropped; negative = confidence increased.
    # Update confidence_history[t.track_id] each frame when track is matched.
    # When unmatched, do NOT update (time_since_update > 0).
Range: [-1, 1], float per track (positive = drop)
Failure link: CONFIDENCE_DROP, THRESHOLD_MISMATCH.
              Direction: large positive value -> detection is approaching the confidence
              threshold; next frame may miss or defer to Stage 2.
Note: PROXY only. Requires maintaining a per-track confidence history buffer
      (a deque of length history_len) in the feature extractor state.
Implementation note: Initialize confidence_history as defaultdict(lambda: deque(maxlen=10)).
                     Only append when the track IS matched (detection confidence is valid).
```

---

## 3. Group 3: Illumination and Weather Proxy Features

All features in this group require an image frame as input (numpy array, shape HxWxC or HxW).
These features are `OFFLINE` (usable in logging/analysis pipelines) or `EVAL-ONLY`.
None require a trained weather classifier.

**Performance contract:** Each single-feature computation must complete in < 5 ms for a
1920x1080 image on a single CPU core. All formulas below meet this contract at that resolution
unless noted; formulas involving the full image use downsampled inputs where needed.

---

### Feature 3.1: brightness_mean

```
Feature: brightness_mean
Type: frame-level
Input: image (np.ndarray, HxWxC uint8 or float32) OR grayscale (HxW)
Deployment availability: OFFLINE
Formula:
    if image.ndim == 3:
        gray = 0.299 * image[:,:,0] + 0.587 * image[:,:,1] + 0.114 * image[:,:,2]
        # Standard ITU-R BT.601 luminance weighting.
    else:
        gray = image.astype(np.float64)
    brightness_mean = gray.mean() / 255.0  # normalize to [0, 1]
Range: [0, 1], float
Failure link: DETECTION_MISS (dark images -> CONFIDENCE_DROP, missed detections).
              Direction: brightness_mean < 0.2 correlates with night-time failure modes.
Implementation note: Cast to float64 before mean for precision. For uint8 images,
                     integer overflow is not an issue with numpy .mean(), but explicit
                     float cast ensures correctness.
```

---

### Feature 3.2: brightness_std

```
Feature: brightness_std
Type: frame-level
Input: image (np.ndarray, HxWxC or HxW)
Deployment availability: OFFLINE
Formula:
    gray = compute_grayscale(image)  # same as Feature 3.1
    brightness_std = gray.std() / 255.0
Range: [0, 0.5], float (theoretical max ~0.5 for fully bimodal)
Failure link: Low brightness_std with low brightness_mean -> uniform dark scene -> night.
              High brightness_std -> HDR/harsh shadows -> partial visibility loss.
              Direction: extreme values (very low or very high) correlate with
              DETECTION_MISS and APPEARANCE_AMBIGUITY.
Implementation note: Compute mean and std in one pass using np.mean and np.std,
                     sharing the grayscale array with Feature 3.1.
```

---

### Feature 3.3: rms_contrast

```
Feature: rms_contrast
Type: frame-level
Input: image (np.ndarray)
Deployment availability: OFFLINE
Formula:
    gray = compute_grayscale(image) / 255.0  # [0, 1]
    rms_contrast = gray.std()
    # Root-mean-square contrast: standard deviation of pixel luminances.
    # Equivalent to sqrt(E[(L - E[L])^2]) where L is normalized luminance.
Range: [0, 0.5], float
Failure link: Low rms_contrast -> fog/haze proxy (flat luminance histogram).
              Direction: rms_contrast < 0.05 -> high fog probability.
Implementation note: This is numerically identical to brightness_std above.
                     Retain as a separate named field because it has a distinct
                     semantic interpretation (contrast, not brightness spread).
                     Share computation.
```

---

### Feature 3.4: sharpness_laplacian

```
Feature: sharpness_laplacian
Type: frame-level
Input: image (np.ndarray)
Deployment availability: OFFLINE
Formula:
    import cv2  # OpenCV required
    gray_uint8 = (compute_grayscale(image)).astype(np.uint8)
    laplacian = cv2.Laplacian(gray_uint8, cv2.CV_64F)
    sharpness_laplacian = laplacian.var()
    # Laplacian variance: high value = sharp edges present; low value = blurry/foggy.
Range: [0, inf), float; typical range [0, 5000] for natural images
Failure link: DETECTION_MISS (blurry detections -> confidence drop).
              Low sharpness_laplacian -> rain streaks OR motion blur OR fog.
              Direction: sharpness_laplacian < 50 indicates severe blur.
Implementation note: cv2.Laplacian uses a 3x3 kernel by default (ksize=1 in OpenCV).
                     For images larger than 1920x1080, downsample to 960x540 first
                     using cv2.resize with INTER_AREA to stay < 5 ms.
                     If OpenCV is unavailable, use scipy.ndimage.laplace as fallback.
```

---

### Feature 3.5: fog_haze_proxy

```
Feature: fog_haze_proxy
Type: frame-level
Input: image (np.ndarray)
Deployment availability: OFFLINE
Definition: Fog/haze is characterized by (1) elevated average brightness in the scene
            due to light scattering, (2) reduced contrast (low rms_contrast), and
            (3) reduced sharpness. The proxy combines these three signals WITHOUT
            a trained classifier.
Formula:
    gray_norm = compute_grayscale(image) / 255.0
    b_mean = gray_norm.mean()
    b_std = gray_norm.std()
    lap_var = sharpness_laplacian(image)  # from Feature 3.4
    # Fog score: high when bright AND low contrast AND low sharpness.
    # Normalize each signal to [0,1]:
    #   brightness signal: max(0, b_mean - 0.4) / 0.6  (fog tends to be bright, > 0.4)
    #   contrast signal: max(0, 0.15 - b_std) / 0.15   (fog: std < 0.15)
    #   sharpness signal: max(0, 1.0 - lap_var / 200.0)  (fog: lap_var < 200)
    brightness_sig = np.clip((b_mean - 0.4) / 0.6, 0.0, 1.0)
    contrast_sig = np.clip((0.15 - b_std) / 0.15, 0.0, 1.0)
    sharpness_sig = np.clip(1.0 - lap_var / 200.0, 0.0, 1.0)
    fog_haze_proxy = (0.4 * brightness_sig + 0.3 * contrast_sig + 0.3 * sharpness_sig)
Range: [0, 1], float; 0 = definitely not fog; 1 = strong fog signature
Failure link: APPEARANCE_AMBIGUITY, CONFIDENCE_DROP, DETECTION_MISS.
              Direction: fog_haze_proxy > 0.5 -> expect elevated appearance cost variance
              and reduced detection confidence across the board.
Implementation note: Thresholds (0.4 brightness, 0.15 std, 200 Laplacian) are calibrated
                     on typical outdoor MOT sequences. Do NOT treat this as a hard
                     classifier; it is an ordinal proxy score. Log it as a continuous float.
                     The three weights (0.4, 0.3, 0.3) can be adjusted; they sum to 1.0.
```

---

### Feature 3.6: rain_proxy

```
Feature: rain_proxy
Type: frame-level
Input: image (np.ndarray)
Deployment availability: OFFLINE
Definition: Rain is characterized by (1) vertical or diagonal streak patterns
            (high high-frequency energy in specific orientations), (2) moderately
            reduced contrast, and (3) wet-surface reflections (bright spots on ground).
            This proxy is NOT a trained classifier.
Formula:
    import cv2
    gray_uint8 = compute_grayscale(image).astype(np.uint8)
    # Streak detection: apply Sobel filter in horizontal direction.
    # Rain streaks are nearly vertical -> high response in Sobel_x, low in Sobel_y.
    sobelx = cv2.Sobel(gray_uint8, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray_uint8, cv2.CV_64F, 0, 1, ksize=3)
    energy_x = np.abs(sobelx).mean()
    energy_y = np.abs(sobely).mean()
    # Directional asymmetry: rain -> energy_y >> energy_x (vertical streaks)
    total_energy = energy_x + energy_y
    if total_energy < 1e-6:
        rain_proxy = 0.0
    else:
        vertical_bias = energy_y / total_energy  # [0.5, 1.0] for rain
        # Normalize: 0.5 = isotropic (no rain), 1.0 = fully vertical
        rain_proxy = np.clip((vertical_bias - 0.5) / 0.5, 0.0, 1.0)
Range: [0, 1], float
Failure link: DETECTION_MISS, APPEARANCE_AMBIGUITY (rain streaks occlude texture).
              Direction: rain_proxy > 0.5 -> elevated DETECTION_MISS risk.
Implementation note: Downsample to 480x270 before Sobel for speed.
                     Note that camera tilt affects rain streak angle; this proxy
                     assumes approximately front-facing or overhead cameras (MOT-typical).
                     For severe downward-angle cameras, rain may appear horizontal.
                     Log this limitation clearly when rain_proxy is used as evidence.
```

---

### Feature 3.7: night_proxy

```
Feature: night_proxy
Type: frame-level
Input: image (np.ndarray)
Deployment availability: OFFLINE
Definition: Night scenes are characterized by (1) very low mean luminance,
            (2) high local contrast where artificial lights create bright spots
            surrounded by dark regions, and (3) bimodal luminance histogram
            (dark background + bright light sources). This is NOT a trained classifier.
Formula:
    gray_norm = compute_grayscale(image) / 255.0
    b_mean = gray_norm.mean()
    b_std = gray_norm.std()
    # Compute histogram-based bimodality: fraction of pixels in dark range [0, 0.2]
    dark_frac = (gray_norm < 0.2).mean()
    # Night: low mean, moderate-to-high std (due to lights), high dark fraction
    # Combine into a single night score:
    mean_sig = np.clip((0.35 - b_mean) / 0.35, 0.0, 1.0)  # low brightness -> 1
    dark_frac_sig = np.clip((dark_frac - 0.3) / 0.7, 0.0, 1.0)  # > 30% dark -> 1
    # std_sig: night often has moderate std due to artificial lights
    std_sig = np.clip(b_std / 0.3, 0.0, 1.0)  # normalise; capped at 0.3
    night_proxy = (0.5 * mean_sig + 0.3 * dark_frac_sig + 0.2 * std_sig)
Range: [0, 1], float
Failure link: DETECTION_MISS, APPEARANCE_AMBIGUITY (color features collapse in darkness).
              Direction: night_proxy > 0.6 -> expect C_app to lose discriminability;
              brightness-dependent features should be downweighted.
Implementation note: Thresholds calibrated on MOT17/BDD100K-night distributions.
                     Fog can also produce low mean but different dark_frac; use
                     fog_haze_proxy to disambiguate (fog: high dark_frac rare;
                     night: dark_frac typically > 0.4).
```

---

## 4. Group 4: Motion and Camera Features

---

### Feature 4.1: median_object_speed

```
Feature: median_object_speed
Type: frame-level
Input: T (list[Track]) — specifically Track.velocity
Deployment availability: RUNTIME
Formula:
    speeds = []
    for t in T:
        if t.velocity is not None:
            dx, dy = t.velocity[0], t.velocity[1]
            # velocity = (dx, dy, da, dh) in (dx, dy) = pixel shift per frame
            speed = sqrt(dx**2 + dy**2)
            speeds.append(speed)
    if len(speeds) == 0:
        median_object_speed = np.nan
    else:
        median_object_speed = np.median(speeds)
    # Units: pixels per frame.
Range: [0, inf), float
Failure link: MOTION_SURPRISE. Direction: high speed relative to sequence mean ->
              Kalman predictions may be less accurate; IoU between prediction and
              detection decreases even without appearance issues.
Implementation note: Track.velocity is (dx, dy, da, dh) per the schema. Only dx, dy
                     contribute to spatial speed. If velocity is None (track just born,
                     age == 0), skip that track. Do not compute speed from consecutive
                     bbox centers — use the stored velocity to stay consistent with
                     what the Kalman filter is using internally.
```

---

### Feature 4.2: median_object_acceleration

```
Feature: median_object_acceleration
Type: frame-level
Input: Per-track velocity history (last 2 frames)
Deployment availability: RUNTIME (requires velocity history buffer)
Formula:
    # Maintain velocity_history[track_id] = deque(maxlen=3) of (dx, dy) pairs.
    accelerations = []
    for t in T:
        if t.velocity is None:
            continue
        dx_cur, dy_cur = t.velocity[0], t.velocity[1]
        hist = velocity_history[t.track_id]
        if len(hist) >= 1:
            dx_prev, dy_prev = hist[-1]
            accel = sqrt((dx_cur - dx_prev)**2 + (dy_cur - dy_prev)**2)
            accelerations.append(accel)
        # Append current velocity after computing acceleration
        velocity_history[t.track_id].append((dx_cur, dy_cur))
    if len(accelerations) == 0:
        median_object_acceleration = np.nan
    else:
        median_object_acceleration = np.median(accelerations)
Range: [0, inf), float; units: pixels per frame squared
Failure link: MOTION_SURPRISE. Direction: high acceleration -> velocity model fails ->
              C_iou between prediction and detection degrades even for correct pairs.
Implementation note: Initialize velocity_history as defaultdict(lambda: deque(maxlen=3)).
                     Do not update history for tracks where time_since_update > 0
                     (no new velocity observation).
```

---

### Feature 4.3: motion_unpredictability

```
Feature: motion_unpredictability
Type: track-level
Input: Per-track velocity history (last 5 frames)
Deployment availability: RUNTIME (requires velocity history buffer)
Formula:
    # Unpredictability = coefficient of variation (std/mean) of per-frame speed
    # over the last speed_window frames.
    speed_window = 5
    for t in T:
        hist = velocity_history[t.track_id]  # deque of (dx, dy)
        if len(hist) < 2:
            motion_unpredictability[t.track_id] = np.nan
            continue
        speeds = [sqrt(dx**2 + dy**2) for dx, dy in list(hist)[-speed_window:]]
        mu = np.mean(speeds)
        sigma = np.std(speeds)
        if mu < 1e-6:
            motion_unpredictability[t.track_id] = 0.0  # stationary object
        else:
            motion_unpredictability[t.track_id] = sigma / mu
Range: [0, inf), float; 0 = perfectly constant speed; > 1 = highly erratic
Failure link: MOTION_SURPRISE. Direction: motion_unpredictability > 0.5 -> Kalman
              constant-velocity model misfits this track; innovations will be large.
Implementation note: speed_window is configurable. Uses the same velocity_history
                     buffer as Feature 4.2.
```

---

### Feature 4.4: kalman_innovation_norm

```
Feature: kalman_innovation_norm
Type: track-level
Input: Track.innovation (np.ndarray, shape (4,) or (2,) depending on measurement model)
Deployment availability: RUNTIME
Adapter availability: Available for trackers that expose Track.innovation:
    - SORT (via monkey-patch): NO — SORT does not store innovation
    - ByteTrack adapter: YES if adapter patches KalmanFilter.update() to store innovation
    - DeepSORT adapter: YES — KalmanFilter exposes innovation after update()
    - BoT-SORT adapter: YES
    - StrongSORT adapter: YES
    - OC-SORT adapter: Partial — innovation available for OCM-update step
    - Deep-OC-SORT adapter: YES
    Mark as np.nan for SORT and any adapter where innovation is None.
Formula:
    for t in T:
        if t.innovation is None:
            kalman_innovation_norm[t.track_id] = np.nan
        else:
            kalman_innovation_norm[t.track_id] = np.linalg.norm(t.innovation)
            # innovation = measurement - predicted_measurement (in measurement space)
            # norm is in measurement-space units (pixels for (x,y,a,h) model)
Range: [0, inf), float; 0 = perfect prediction; large = Kalman is surprised
Failure link: MOTION_SURPRISE. Direction: high norm -> prediction was far from detection
              -> IoU-based cost was high for the correct pair -> association risk.
Implementation note: Track.innovation is already in the schema. Adapters must populate
                     this field during their update() call. The innovation covariance
                     (Track.innovation_covariance) is needed for normalized innovation
                     (see Feature 4.5); store both.
```

---

### Feature 4.5: mahalanobis_distance_stats

```
Feature: mahalanobis_distance_stats
Type: frame-level
Input: Track.innovation (np.ndarray), Track.innovation_covariance (np.ndarray)
Deployment availability: RUNTIME (same adapter availability as Feature 4.4)
Formula:
    mahal_distances = []
    for t in T:
        if t.innovation is None or t.innovation_covariance is None:
            continue
        nu = t.innovation           # shape (d,)
        S = t.innovation_covariance  # shape (d, d)
        try:
            S_inv = np.linalg.inv(S)
            mahal = sqrt(nu @ S_inv @ nu)
        except np.linalg.LinAlgError:
            # Singular covariance: use pseudo-inverse
            S_inv = np.linalg.pinv(S)
            mahal = sqrt(max(0.0, nu @ S_inv @ nu))
        mahal_distances.append(mahal)
    if len(mahal_distances) == 0:
        return {"mahal_mean": np.nan, "mahal_p95": np.nan, "mahal_gated_frac": np.nan}
    chi2_threshold_4dof = 9.4877  # chi2(0.05, df=4); standard gating threshold
    return {
        "mahal_mean": np.mean(mahal_distances),
        "mahal_p95": np.percentile(mahal_distances, 95),
        "mahal_gated_frac": np.mean([m > chi2_threshold_4dof
                                      for m in mahal_distances])
    }
Range: mahal_mean in [0, inf); mahal_gated_frac in [0, 1]
Failure link: MOTION_SURPRISE, ASSOCIATION_FN (gated_frac measures how many correct
              pairs are gated out by the Mahalanobis gate).
              Direction: high mahal_mean -> Kalman filter is poorly calibrated for
              this domain's motion statistics.
Implementation note: 9.4877 is chi2(0.05, df=4) for a 4-DOF measurement model (x,y,a,h).
                     For 2-DOF models (x,y only), use chi2(0.05, df=2) = 5.9915.
                     Check the tracker's Kalman measurement model to select the right df.
```

---

### Feature 4.6: global_optical_flow_magnitude (image-dependent)

```
Feature: global_optical_flow_magnitude
Type: frame-level
Input: current_frame (np.ndarray, HxWxC), prev_frame (np.ndarray, HxWxC)
Deployment availability: OFFLINE (requires image frames; too slow for real-time unless
                          GPU-accelerated optical flow is available)
Formula:
    import cv2
    gray_cur = compute_grayscale(current_frame).astype(np.uint8)
    gray_prev = compute_grayscale(prev_frame).astype(np.uint8)
    # Downsample to 320x180 for speed
    small_cur = cv2.resize(gray_cur, (320, 180), interpolation=cv2.INTER_AREA)
    small_prev = cv2.resize(gray_prev, (320, 180), interpolation=cv2.INTER_AREA)
    flow = cv2.calcOpticalFlowFarneback(
        small_prev, small_cur,
        None,
        pyr_scale=0.5, levels=3, winsize=15,
        iterations=3, poly_n=5, poly_sigma=1.2, flags=0
    )
    magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
    global_optical_flow_magnitude = magnitude.mean()
    global_optical_flow_std = magnitude.std()
    # Units: pixels per frame (at downsampled resolution; scale by factor if needed)
Range: [0, inf), float
Failure link: MOTION_SURPRISE (if camera moves, all track predictions are off unless CMC
              is applied). Direction: high magnitude without CMC -> MOTION_SURPRISE.
Implementation note: This is expensive (~10-30 ms at full resolution). ALWAYS downsample
                     first. For analysis-only pipelines, precompute and cache per frame.
                     Return both mean and std as separate fields.
```

---

### Feature 4.7: cmc_residual (tracker-dependent)

```
Feature: cmc_residual
Type: frame-level
Input: Camera motion transform from CMC module (affine matrix or homography),
       tracks before and after CMC compensation
Deployment availability: RUNTIME (only when adapter exposes CMC; see registry)
Adapter availability:
    - SORT: N/A (no CMC)
    - ByteTrack: N/A (no CMC in base version)
    - BoT-SORT: YES (GMC module exposes warp matrix)
    - StrongSORT: YES (ECC-based CMC)
    - DeepSORT: N/A (no CMC in base version)
    - OC-SORT: N/A
    - Deep-OC-SORT: N/A
Formula:
    # CMC residual = mean displacement of track centers after CMC correction
    # compared to the raw optical flow displacement.
    # If CMC perfectly compensates camera motion, residual approaches 0.
    if cmc_transform is None:
        cmc_residual = np.nan
    else:
        # Apply transform to reference points and compare to actual track centers
        # (Use a set of N reference points spread across the image)
        ref_pts = generate_grid_points(frame_shape, n=100)  # (100, 1, 2), float32
        warped_pts = cv2.transform(ref_pts, cmc_transform[:2, :])
        displacements = np.linalg.norm(warped_pts - ref_pts, axis=-1)
        cmc_residual = displacements.mean()
Range: [0, inf), float; 0 = perfect compensation; > 5 pixels = significant CMC error
Failure link: MOTION_SURPRISE (residual CMC error translates directly to prediction
              error for all tracks). Direction: high residual -> all C_iou values increase.
Implementation note: generate_grid_points returns a regular grid of 10x10 = 100 points.
                     This feature is only computed when the adapter exposes the CMC warp
                     matrix via a capability flag (cmc.available: true in YAML).
```

---

## 5. Group 5: Detector Quality Features

All features in this group require only `D` (list of Detection). No image, no GT.

---

### Feature 5.1: mean_detection_confidence

```
Feature: mean_detection_confidence
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    if len(D) == 0:
        mean_detection_confidence = np.nan
    else:
        mean_detection_confidence = np.mean([d.confidence for d in D])
Range: [0, 1], float
Failure link: CONFIDENCE_DROP, THRESHOLD_MISMATCH, DETECTOR_FN.
              Direction: mean < 0.4 -> many detections near the threshold; expect
              elevated THRESHOLD_MISMATCH and CONFIDENCE_DROP failures.
Implementation note: Always defined if D is not empty. Compute once; reuse for
                     low_confidence_ratio (Feature 5.2).
```

---

### Feature 5.2: low_confidence_ratio

```
Feature: low_confidence_ratio
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    low_threshold = 0.5  # configurable; ByteTrack uses 0.6 for high-conf stage
    if len(D) == 0:
        low_confidence_ratio = np.nan
    else:
        low_confidence_ratio = np.mean([d.confidence < low_threshold for d in D])
Range: [0, 1], float
Failure link: CONFIDENCE_DROP, THRESHOLD_MISMATCH.
              Direction: high ratio -> many detections will be deferred to Stage 2 or
              discarded; DETECTION_MISS rate increases.
Implementation note: low_threshold should match the tracker's detection threshold
                     parameter. Store the threshold used alongside the ratio for
                     interpretability. Default is 0.5.
```

---

### Feature 5.3: high_confidence_ratio

```
Feature: high_confidence_ratio
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    high_threshold = 0.7  # configurable
    if len(D) == 0:
        high_confidence_ratio = np.nan
    else:
        high_confidence_ratio = np.mean([d.confidence >= high_threshold for d in D])
Range: [0, 1], float
Failure link: Complement of low_confidence_ratio. High ratio -> robust detection frame.
              Low ratio (< 0.3) -> degraded detector output; environmental shift likely.
              Direction: inverse correlation with failure rate.
Implementation note: If two-stage tracker, use Stage 1 threshold for high_threshold.
```

---

### Feature 5.4: detection_size_stats

```
Feature: detection_size_stats
Type: frame-level
Input: D (list[Detection])
Deployment availability: RUNTIME
Formula:
    if len(D) == 0:
        return {"det_area_mean": np.nan, "det_area_std": np.nan,
                "det_area_cv": np.nan, "small_object_ratio": np.nan}
    areas = np.array([area(d.bbox) for d in D])  # area = (x2-x1)*(y2-y1)
    small_threshold = 32 * 32  # = 1024 px^2; COCO "small" object definition
    det_area_mean = areas.mean()
    det_area_std = areas.std()
    det_area_cv = det_area_std / max(det_area_mean, 1.0)  # coefficient of variation
    small_object_ratio = (areas < small_threshold).mean()
    return {"det_area_mean": det_area_mean, "det_area_std": det_area_std,
            "det_area_cv": det_area_cv, "small_object_ratio": small_object_ratio}
Range: areas in [0, inf); cv in [0, inf); small_object_ratio in [0, 1]
Failure link: small_object_ratio -> DETECTION_MISS, APPEARANCE_AMBIGUITY (small objects
              have less discriminative features). Direction: positive correlation.
              High det_area_cv -> mixed-scale scene -> Kalman priors may not fit all tracks.
Implementation note: COCO small threshold is 32^2 = 1024 px^2. This is an absolute
                     threshold; consider also a relative threshold (< 1% of image area)
                     for very high/low resolution sequences.
```

---

### Feature 5.5: scale_shift_indicator

```
Feature: scale_shift_indicator
Type: frame-level
Input: D (list[Detection]), reference_area_mean (float) — sequence mean or provided reference
Deployment availability: RUNTIME (with streaming mean) or EVAL-ONLY (vs. external reference)
Formula:
    # reference_area_mean: streaming mean of det_area_mean up to the current frame,
    # OR a reference value provided from a source/domain reference sequence.
    areas = np.array([area(d.bbox) for d in D]) if len(D) > 0 else np.array([0.0])
    current_area_mean = areas.mean()
    if reference_area_mean is None or reference_area_mean < 1.0:
        scale_shift_indicator = np.nan
    else:
        scale_shift_indicator = current_area_mean / reference_area_mean
        # > 1.0: objects are larger than reference (camera closer / zoom in)
        # < 1.0: objects are smaller than reference (camera further / zoom out)
Range: [0, inf), float; 1.0 = no scale shift
Failure link: MOTION_SURPRISE (Kalman height prior fails), THRESHOLD_MISMATCH
              (NMS and gating thresholds calibrated at reference scale).
              Direction: |log(scale_shift_indicator)| positively correlates with failure.
Implementation note: Update reference_area_mean as streaming mean using Welford's algorithm.
                     For cross-domain analysis, reference_area_mean comes from the source
                     domain's sequence profile (SequenceDomainProfile.det_area_mean_seq).
                     Use log ratio log(scale_shift_indicator) as the actual feature
                     for regression models (more symmetric around 0).
```

---

## 6. Group 6: Appearance/ReID Reliability Features

**Applicability:** All features in this group are `N/A` (undefined, return `np.nan`) when:
- Tracker is SORT (no appearance component)
- Tracker is ByteTrack base version (no appearance component)
- Tracker is OC-SORT base version (no appearance component)

They apply to: DeepSORT, BoT-SORT, StrongSORT, Deep-OC-SORT, and any tracker with
`cost_components.appearance.available: true` in its capability declaration.

At the time of feature computation, check `adapter_capabilities['appearance_available']`
and return `np.nan` for all Group 6 features if `False`.

---

### Feature 6.1: embedding_norm_stats

```
Feature: embedding_norm_stats
Type: frame-level
Input: D (list[Detection]) — specifically Detection.features (np.ndarray or None)
Deployment availability: RUNTIME (when features are available)
Formula:
    norms = []
    for d in D:
        if d.features is not None:
            norms.append(np.linalg.norm(d.features))
    if len(norms) == 0:
        return {"emb_norm_mean": np.nan, "emb_norm_std": np.nan,
                "emb_norm_min": np.nan}
    return {
        "emb_norm_mean": np.mean(norms),
        "emb_norm_std": np.std(norms),
        "emb_norm_min": np.min(norms)
    }
Range: [0, inf), float; L2-normalized features always have norm = 1.0
Failure link: APPEARANCE_AMBIGUITY.
              Direction: if ReID model outputs L2-normalized embeddings,
              emb_norm_std should be ~0. Nonzero std -> embedding space is not
              normalized -> cosine distances are not meaningful.
              emb_norm_min << 1.0 -> degenerate embeddings (likely for novel categories).
Implementation note: Most modern ReID models (fast-reid, OSNet) output L2-normalized
                     vectors. For these, all norms = 1.0 and this feature is only useful
                     for detecting degenerate (all-zero) embeddings.
                     For unnormalized models, norms vary and carry signal.
```

---

### Feature 6.2: same_track_feature_stability

```
Feature: same_track_feature_stability
Type: track-level
Input: Track.features (np.ndarray), per-track feature history buffer
Deployment availability: RUNTIME (requires feature history buffer)
Formula:
    stability_window = 5  # number of recent frames to compare
    for t in T:
        if t.features is None:
            same_track_feature_stability[t.track_id] = np.nan
            continue
        hist = feature_history[t.track_id]  # deque of np.ndarray
        if len(hist) < 2:
            same_track_feature_stability[t.track_id] = np.nan
        else:
            # Cosine similarity between current features and mean of history
            recent = np.stack(list(hist)[-stability_window:])  # (k, d)
            mean_feat = recent.mean(axis=0)
            norm_cur = np.linalg.norm(t.features)
            norm_mean = np.linalg.norm(mean_feat)
            if norm_cur < 1e-8 or norm_mean < 1e-8:
                same_track_feature_stability[t.track_id] = np.nan
            else:
                cosine_sim = (t.features @ mean_feat) / (norm_cur * norm_mean)
                same_track_feature_stability[t.track_id] = float(cosine_sim)
        # Append current features to history after computing
        feature_history[t.track_id].append(t.features.copy())
Range: [-1, 1], float per track; 1.0 = perfectly stable features across frames
Failure link: APPEARANCE_AMBIGUITY (unstable features -> ReID unreliable for this track).
              Direction: cosine_sim < 0.7 -> this track's appearance is drifting;
              appearance cost entries for this track are unreliable.
Implementation note: Initialize feature_history as defaultdict(lambda: deque(maxlen=10)).
                     Only update when track IS matched (t.time_since_update == 0).
                     Track.features may be an EMA or gallery mean depending on the tracker.
```

---

### Feature 6.3: feature_distance_margin

```
Feature: feature_distance_margin
Type: track-level
Input: CostMatrix.components["appearance"] (np.ndarray, shape (N_T, N_D)),
       CostMatrix.track_ids, assignment result
Deployment availability: RUNTIME (requires appearance cost matrix component)
Formula:
    if "appearance" not in C.components:
        return {tid: np.nan for tid in C.track_ids}
    app_cost = C.components["appearance"]  # (N_T, N_D)
    margins = {}
    for i, tid in enumerate(C.track_ids):
        row = app_cost[i, :]
        if C.gating_mask is not None:
            valid_mask = ~C.gating_mask[i, :]
            valid = row[valid_mask]
        else:
            valid = row
        if len(valid) < 2:
            margins[tid] = np.nan
        else:
            sorted_row = np.sort(valid)
            margins[tid] = sorted_row[1] - sorted_row[0]
            # Best vs second-best appearance cost gap.
            # Large margin -> clear best match in appearance space.
            # Small margin -> appearance is ambiguous.
    return margins
Range: [0, inf), float per track; 0 = completely tied; large = discriminative
Failure link: APPEARANCE_AMBIGUITY. Direction: feature_distance_margin < 0.05 (for
              cosine distance in [0, 2]) -> APPEARANCE_AMBIGUITY risk.
Implementation note: This feature is cost_matrix dependent. It requires
                     C.components["appearance"] to be populated by the adapter
                     (Tier 1 or Tier 2 adapters only). For Tier 3 (proxy) adapters,
                     this field is not available; return np.nan.
```

---

### Feature 6.4: appearance_discriminability

```
Feature: appearance_discriminability
Type: frame-level
Input: CostMatrix.components["appearance"] (np.ndarray, shape (N_T, N_D))
Deployment availability: RUNTIME (requires appearance cost matrix)
Formula:
    if "appearance" not in C.components or C.combined is None:
        return np.nan
    app_cost = C.components["appearance"]  # (N_T, N_D)
    # Discriminability: ratio of inter-identity to intra-identity appearance distance.
    # In unsupervised (runtime) mode, use matched pairs as "intra" proxy and
    # all non-matched pairs as "inter" proxy.
    intra_costs = []
    for match in matches:
        i = C.track_ids.index(match.track_id)
        j = C.detection_indices.index(match.detection_idx)
        intra_costs.append(app_cost[i, j])
    # All entries not in matches
    matched_pairs = {(m.track_id, m.detection_idx) for m in matches}
    inter_costs = []
    for i, tid in enumerate(C.track_ids):
        for j, did in enumerate(C.detection_indices):
            if (tid, did) not in matched_pairs:
                if C.gating_mask is None or not C.gating_mask[i, j]:
                    inter_costs.append(app_cost[i, j])
    if len(intra_costs) == 0 or len(inter_costs) == 0:
        return np.nan
    mu_inter = np.mean(inter_costs)
    mu_intra = np.mean(intra_costs)
    if mu_intra < 1e-8:
        return np.nan
    appearance_discriminability = mu_inter / mu_intra
    # > 1.0: inter-identity cost is higher than intra-identity -> discriminative.
    # = 1.0: no discrimination -> appearance features are useless.
    # < 1.0: pathological (wrong-identity pairs look more similar than correct pairs).
Range: [0, inf), float; target > 2.0 for reliable appearance association
Failure link: APPEARANCE_AMBIGUITY. Direction: appearance_discriminability < 1.5 ->
              high ambiguity risk; < 1.0 -> appearance is actively misleading.
Implementation note: This is an approximate discriminability computed WITHOUT GT.
                     The assumption is that matched pairs are correct identity pairs.
                     In eval mode with GT, use GT match status for exact computation.
                     This proxy is still useful at runtime.
```

---

### Feature 6.5: embedding_entropy

```
Feature: embedding_entropy
Type: frame-level
Input: D (list[Detection]) — Detection.features for all detections with features
Deployment availability: RUNTIME (when features available)
Formula:
    # Embedding entropy measures the diversity of feature vectors in the current frame.
    # Low entropy -> all embeddings are similar (e.g., dark scene, novel category).
    # High entropy -> embeddings are spread in feature space -> discriminative.
    feats = [d.features for d in D if d.features is not None]
    if len(feats) < 2:
        return np.nan
    F = np.stack(feats)  # (N, d)
    # L2 normalize each row
    norms = np.linalg.norm(F, axis=1, keepdims=True)
    norms = np.maximum(norms, 1e-8)
    F_norm = F / norms
    # Pairwise cosine similarity matrix
    sim_mat = F_norm @ F_norm.T  # (N, N), in [-1, 1]
    # Convert to distance: d_ij = (1 - sim_ij) / 2, in [0, 1]
    dist_mat = (1.0 - sim_mat) / 2.0
    np.fill_diagonal(dist_mat, 0.0)
    upper = dist_mat[np.triu_indices(len(feats), k=1)]
    # Entropy proxy: treat pairwise distances as a distribution.
    # Use histogram entropy over 20 bins in [0, 1].
    hist, _ = np.histogram(upper, bins=20, range=(0.0, 1.0), density=True)
    hist = hist / hist.sum()  # normalize to probability
    # Shannon entropy
    nonzero = hist[hist > 0]
    embedding_entropy = -np.sum(nonzero * np.log2(nonzero))
Range: [0, log2(20)] = [0, 4.32], float (20 bins)
Failure link: APPEARANCE_AMBIGUITY. Direction: low entropy -> all embeddings cluster
              in a narrow region -> ReID is not discriminative for this frame.
              embedding_entropy < 1.5 (out of 4.32) signals high ambiguity risk.
Implementation note: 20 bins is sufficient for typical N < 50 detections per frame.
                     For N > 200, consider 50 bins. Bins=20 is fixed to make the
                     range [0, log2(20)] consistent across sequences.
```

---

## 7. Group 7: Domain Metadata Features

### 7.1 Vocabulary Definitions

**scene_type vocabulary (fixed):**
```
pedestrian_street, intersection, highway, parking_lot, indoor_corridor,
campus, stadium, subway, airport, mall, waterfront, rural, other
```

**weather_label vocabulary (fixed):**
```
clear, overcast, fog, rain, snow, haze, mixed, unknown
```

**time_of_day vocabulary (fixed):**
```
day, dusk, night, dawn, unknown
```

**camera_type vocabulary (fixed):**
```
static_overhead, static_frontal, moving_vehicle, drone, handheld, ptz, unknown
```

**source_target vocabulary:**
```
source, target, unknown
```

**object_category vocabulary (examples; extensible):**
```
pedestrian, vehicle, cyclist, animal, sport, mixed, custom, unknown
```

---

### 7.2 Metadata File Format (YAML)

```yaml
# DomainMetadata YAML format
# File name convention: {sequence_name}_domain_metadata.yaml
# All fields are optional; absent fields receive the default value listed below.

dataset_name: "MOT17"              # str; no default (set to "unknown" if absent)
sequence_name: "MOT17-04"          # str; no default (set to "unknown" if absent)
scene_type: "pedestrian_street"    # str; from fixed vocabulary above; default: "other"
weather_label: "clear"             # str; from fixed vocabulary; default: "unknown"
time_of_day: "day"                 # str; from fixed vocabulary; default: "unknown"
camera_type: "static_overhead"     # str; from fixed vocabulary; default: "unknown"
object_category: "pedestrian"      # str; from vocabulary; default: "unknown"
source_target: "source"            # str; "source" | "target" | "unknown"

# Optional extended fields (may be absent):
frame_rate: 25                     # int; frames per second; default: null
resolution_h: 1080                 # int; image height in pixels; default: null
resolution_w: 1920                 # int; image width in pixels; default: null
notes: "Recorded in downtown Munich, static camera on building roof."  # free text

# Cross-domain reference (optional):
# If this sequence is a "target" domain, specify the source sequence for comparison.
reference_sequence: null           # str or null; e.g., "MOT17-04" for same scene/different domain
```

### 7.3 Graceful Default Behavior

When metadata YAML is absent or a field is missing:
```python
DOMAIN_METADATA_DEFAULTS = {
    "dataset_name": "unknown",
    "sequence_name": "unknown",
    "scene_type": "other",
    "weather_label": "unknown",
    "time_of_day": "unknown",
    "camera_type": "unknown",
    "object_category": "unknown",
    "source_target": "unknown",
    "frame_rate": None,
    "resolution_h": None,
    "resolution_w": None,
    "notes": "",
    "reference_sequence": None,
}
```

Loading logic:
```python
def load_domain_metadata(yaml_path: Optional[str]) -> dict:
    """Load domain metadata from YAML, filling absent fields with defaults."""
    import yaml
    result = dict(DOMAIN_METADATA_DEFAULTS)
    if yaml_path is None or not os.path.exists(yaml_path):
        return result
    with open(yaml_path) as f:
        data = yaml.safe_load(f)
    if data:
        result.update({k: v for k, v in data.items() if k in DOMAIN_METADATA_DEFAULTS})
    return result
```

Vocabulary validation:
```python
VALID_SCENE_TYPES = {"pedestrian_street", "intersection", "highway", "parking_lot",
                     "indoor_corridor", "campus", "stadium", "subway", "airport",
                     "mall", "waterfront", "rural", "other"}
VALID_WEATHER = {"clear", "overcast", "fog", "rain", "snow", "haze", "mixed", "unknown"}
VALID_TIME = {"day", "dusk", "night", "dawn", "unknown"}
VALID_CAMERA = {"static_overhead", "static_frontal", "moving_vehicle", "drone",
                "handheld", "ptz", "unknown"}

def validate_metadata(meta: dict) -> List[str]:
    """Return list of validation warnings (not errors; unknown values become 'other'/'unknown')."""
    warnings = []
    if meta["scene_type"] not in VALID_SCENE_TYPES:
        warnings.append(f"Unknown scene_type '{meta['scene_type']}'; using 'other'")
        meta["scene_type"] = "other"
    # ... similar for other fields
    return warnings
```

---

## 8. Python Dataclass Schemas

The following dataclasses extend `schemas.py`. They are designed to be added to the
`audittrack.core.schemas` module or a new `audittrack.core.domain_context` module.
All imports follow the existing pattern in `schemas.py`.

---

### 8.1 `FrameDomainContext`

Per-frame feature vector. One instance per processed frame.

```python
@dataclass
class FrameDomainContext:
    """Per-frame domain context features for Domain-Aware AuditTrack."""
    frame_id: int
    timestamp: float = 0.0

    # ── Group 1: Scene and Density ───────────────────────────────────────────
    detection_count: int = 0                      # RUNTIME
    track_count: int = 0                          # RUNTIME (confirmed tracks)
    tentative_track_count: int = 0                # RUNTIME
    object_density: float = 0.0                   # RUNTIME; requires image dims
    relative_detection_density: float = 1.0       # RUNTIME; requires streaming mean
    crowding_score: float = 0.0                   # RUNTIME
    pairwise_iou_mean: float = 0.0                # RUNTIME
    pairwise_iou_max: float = 0.0                 # RUNTIME
    pairwise_iou_p90: float = 0.0                 # RUNTIME
    pairwise_iou_nonzero_frac: float = 0.0        # RUNTIME
    cost_matrix_size: int = 0                     # RUNTIME
    cost_matrix_aspect: float = 1.0               # RUNTIME
    low_margin_fraction: float = float("nan")     # RUNTIME; nan if no matches
    assignment_ambiguity_rate: float = float("nan")  # RUNTIME

    # ── Group 2: Occlusion and Visibility ────────────────────────────────────
    bbox_overlap_rate: float = 0.0                # RUNTIME; PROXY
    occlusion_iou_ratio_03: float = 0.0           # RUNTIME; PROXY
    occlusion_iou_ratio_05: float = 0.0           # RUNTIME; PROXY
    gt_occlusion_ratio: Optional[float] = None    # EVAL-ONLY; None if not available

    # ── Group 3: Illumination and Weather ────────────────────────────────────
    # All OFFLINE; None if image not provided
    brightness_mean: Optional[float] = None
    brightness_std: Optional[float] = None
    rms_contrast: Optional[float] = None
    sharpness_laplacian: Optional[float] = None
    fog_haze_proxy: Optional[float] = None
    rain_proxy: Optional[float] = None
    night_proxy: Optional[float] = None

    # ── Group 4: Motion and Camera ───────────────────────────────────────────
    median_object_speed: Optional[float] = None       # RUNTIME; nan if no velocities
    median_object_acceleration: Optional[float] = None  # RUNTIME; nan if no history
    mahal_mean: Optional[float] = None                # RUNTIME; None for SORT/ByteTrack
    mahal_p95: Optional[float] = None                 # RUNTIME; None for SORT/ByteTrack
    mahal_gated_frac: Optional[float] = None          # RUNTIME; None for SORT/ByteTrack
    global_optical_flow_magnitude: Optional[float] = None  # OFFLINE; image-dependent
    global_optical_flow_std: Optional[float] = None        # OFFLINE; image-dependent
    cmc_residual: Optional[float] = None              # RUNTIME; None if no CMC

    # ── Group 5: Detector Quality ─────────────────────────────────────────────
    mean_detection_confidence: Optional[float] = None   # RUNTIME; nan if no dets
    low_confidence_ratio: Optional[float] = None        # RUNTIME
    high_confidence_ratio: Optional[float] = None       # RUNTIME
    det_area_mean: Optional[float] = None               # RUNTIME
    det_area_std: Optional[float] = None                # RUNTIME
    det_area_cv: Optional[float] = None                 # RUNTIME
    small_object_ratio: Optional[float] = None          # RUNTIME
    scale_shift_indicator: Optional[float] = None       # RUNTIME/EVAL-ONLY

    # ── Group 6: Appearance/ReID ──────────────────────────────────────────────
    # All None for SORT, ByteTrack, OC-SORT (no appearance component)
    emb_norm_mean: Optional[float] = None               # RUNTIME if appearance
    emb_norm_std: Optional[float] = None                # RUNTIME if appearance
    emb_norm_min: Optional[float] = None                # RUNTIME if appearance
    appearance_discriminability: Optional[float] = None  # RUNTIME if appearance
    embedding_entropy: Optional[float] = None            # RUNTIME if appearance
```

---

### 8.2 `TrackLocalContext`

Per-track features. One instance per active track per frame.

```python
@dataclass
class TrackLocalContext:
    """Per-track local context features for Domain-Aware AuditTrack."""
    track_id: int
    frame_id: int

    # ── Group 1: Local Density ────────────────────────────────────────────────
    local_neighborhood_density: int = 0             # RUNTIME; int count

    # ── Group 2: Occlusion / Visibility ──────────────────────────────────────
    occlusion_streak_duration: int = 0              # RUNTIME; = time_since_update
    track_visibility_proxy: float = 1.0             # RUNTIME; PROXY

    # ── Group 4: Motion ───────────────────────────────────────────────────────
    motion_unpredictability: Optional[float] = None  # RUNTIME; nan if < 2 frames
    kalman_innovation_norm: Optional[float] = None   # RUNTIME; None for SORT

    # ── Group 5: Detector Quality (per-track) ─────────────────────────────────
    partial_object_confidence_drop: float = 0.0     # RUNTIME; PROXY

    # ── Group 6: Appearance (per-track) ──────────────────────────────────────
    # None for trackers without appearance component
    same_track_feature_stability: Optional[float] = None  # RUNTIME if appearance
    feature_distance_margin: Optional[float] = None        # RUNTIME; cost_matrix dep
```

---

### 8.3 `SequenceDomainProfile`

Aggregated statistics over all frames in a sequence. Computed at sequence end.

```python
@dataclass
class SequenceDomainProfile:
    """Aggregate domain statistics for a complete tracking sequence."""
    sequence_name: str
    dataset_name: str
    num_frames: int = 0

    # ── Density (sequence-level statistics) ──────────────────────────────────
    detection_count_mean: float = float("nan")
    detection_count_std: float = float("nan")
    track_count_mean: float = float("nan")
    object_density_mean: float = float("nan")
    crowding_score_mean: float = float("nan")
    crowding_score_p90: float = float("nan")      # 90th percentile across frames

    # ── Assignment quality ────────────────────────────────────────────────────
    low_margin_fraction_mean: float = float("nan")
    assignment_ambiguity_rate_mean: float = float("nan")

    # ── Occlusion (proxy) ─────────────────────────────────────────────────────
    bbox_overlap_rate_mean: float = float("nan")
    occlusion_iou_ratio_03_mean: float = float("nan")
    gt_occlusion_ratio_mean: Optional[float] = None  # None if EVAL-ONLY unavailable

    # ── Illumination (OFFLINE only; None if images not processed) ─────────────
    brightness_mean_seq: Optional[float] = None
    brightness_std_seq: Optional[float] = None     # std of per-frame brightness_mean
    fog_haze_proxy_mean: Optional[float] = None
    rain_proxy_mean: Optional[float] = None
    night_proxy_mean: Optional[float] = None
    night_frac: Optional[float] = None            # fraction of frames with night_proxy > 0.6

    # ── Motion ────────────────────────────────────────────────────────────────
    median_speed_mean: float = float("nan")
    median_speed_std: float = float("nan")
    mahal_mean_seq: Optional[float] = None         # None for SORT/ByteTrack

    # ── Detector quality ─────────────────────────────────────────────────────
    mean_confidence_mean: float = float("nan")
    low_confidence_ratio_mean: float = float("nan")
    small_object_ratio_mean: float = float("nan")
    det_area_mean_seq: float = float("nan")        # used as reference for scale_shift

    # ── Appearance (None for trackers without appearance) ─────────────────────
    appearance_discriminability_mean: Optional[float] = None
    embedding_entropy_mean: Optional[float] = None
    same_track_stability_mean: Optional[float] = None

    # ── Domain metadata ───────────────────────────────────────────────────────
    metadata: Optional["DomainMetadata"] = None    # forward reference

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to flat dict for CSV/JSON output."""
        ...  # implementation: use dataclasses.asdict() with Optional handling
```

---

### 8.4 `DomainMetadata`

Static metadata. Loaded from YAML at sequence initialization.

```python
@dataclass
class DomainMetadata:
    """Static domain metadata for a tracking sequence."""
    dataset_name: str = "unknown"
    sequence_name: str = "unknown"
    scene_type: str = "other"          # from VALID_SCENE_TYPES vocabulary
    weather_label: str = "unknown"     # from VALID_WEATHER vocabulary
    time_of_day: str = "unknown"       # from VALID_TIME vocabulary
    camera_type: str = "unknown"       # from VALID_CAMERA vocabulary
    object_category: str = "unknown"   # from vocabulary or free-form
    source_target: str = "unknown"     # "source" | "target" | "unknown"
    frame_rate: Optional[int] = None
    resolution_h: Optional[int] = None
    resolution_w: Optional[int] = None
    notes: str = ""
    reference_sequence: Optional[str] = None

    @classmethod
    def from_yaml(cls, yaml_path: Optional[str]) -> "DomainMetadata":
        """Load from YAML file, applying defaults for absent fields."""
        raw = load_domain_metadata(yaml_path)  # from Section 7.3
        return cls(**{k: raw[k] for k in raw if k in cls.__dataclass_fields__})

    @classmethod
    def default(cls) -> "DomainMetadata":
        """Return all-default metadata (used when no YAML is present)."""
        return cls()
```

---

## 9. Shared Utility Functions

The following helper functions should be placed in a new module:
`src/audittrack/utils/domain_features.py`

```python
def compute_grayscale(image: np.ndarray) -> np.ndarray:
    """Convert HxWxC uint8/float32 image to HxW grayscale float64.
    If already HxW, returns as float64.
    Uses ITU-R BT.601 weighting: 0.299 R + 0.587 G + 0.114 B."""
    if image.ndim == 2:
        return image.astype(np.float64)
    return (0.299 * image[:,:,0].astype(np.float64) +
            0.587 * image[:,:,1].astype(np.float64) +
            0.114 * image[:,:,2].astype(np.float64))

def area(bbox) -> float:
    """Compute area of (x1, y1, x2, y2) bbox. Returns 0 for malformed bboxes."""
    x1, y1, x2, y2 = bbox
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)

def center(bbox) -> Tuple[float, float]:
    """Compute (cx, cy) center of (x1, y1, x2, y2) bbox."""
    x1, y1, x2, y2 = bbox
    return (x1 + x2) / 2.0, (y1 + y2) / 2.0
```

---

## 10. Implementation Notes and Batch Computation Order

To avoid recomputing shared intermediates (e.g., the pairwise IoU matrix, grayscale image,
detection areas), features should be computed in this order per frame:

```
1. Compute shared intermediates:
   a. det_bboxes = np.array([d.bbox for d in D])  [if D non-empty]
   b. iou_mat = iou_batch(det_bboxes, det_bboxes)  [used by 1.6, 1.7, 2.1, 2.2]
   c. det_areas = [(x2-x1)*(y2-y1) for ...D]       [used by 1.3, 5.4]
   d. gray = compute_grayscale(image)               [if image available; used by 3.1-3.7]

2. Group 1 features (density)
3. Group 2 features (occlusion; reuse iou_mat)
4. Group 3 features (illumination; reuse gray)
5. Group 5 features (detector quality; reuse det_areas)
6. Group 4 features (motion; reads track states)
7. Group 6 features (appearance; reads cost matrix components)

Per-track features (Group 4 track-level, Group 2 track-level, Group 6 track-level)
should be computed in a single loop over T after all frame-level features are done.
```

---

## 11. Summary Table

| Feature | Group | Level | Requires Image | Requires GT | Runtime Available | Failure Link |
|---------|-------|-------|---------------|-------------|-------------------|--------------|
| detection_count | 1 | frame | No | No | Yes | DETECTION_MISS, DETECTOR_HALLUCINATION |
| track_count | 1 | frame | No | No | Yes | fragmentation indicator |
| object_density | 1 | frame | No (needs H,W) | No | Yes | OCCLUSION, APPEARANCE_AMBIGUITY |
| relative_detection_density | 1 | frame | No | No | Yes | MOTION_SURPRISE, DETECTION_MISS |
| local_neighborhood_density | 1 | track | No | No | Yes | APPEARANCE_AMBIGUITY, OCCLUSION |
| crowding_score | 1 | frame | No | No | Yes | OCCLUSION, DOUBLE_DETECTION |
| pairwise_iou_mean | 1 | frame | No | No | Yes | OCCLUSION, APPEARANCE_AMBIGUITY |
| pairwise_iou_max | 1 | frame | No | No | Yes | DOUBLE_DETECTION |
| pairwise_iou_p90 | 1 | frame | No | No | Yes | crowding regime indicator |
| pairwise_iou_nonzero_frac | 1 | frame | No | No | Yes | crowding regime indicator |
| cost_matrix_size | 1 | frame | No | No | Yes | ASSOCIATION_FN (latency/complexity) |
| cost_matrix_aspect | 1 | frame | No | No | Yes | indicates lost track accumulation |
| low_margin_fraction | 1 | frame | No | No | Yes | APPEARANCE_AMBIGUITY, THRESHOLD_MISMATCH |
| assignment_ambiguity_rate | 1 | frame | No | No | Yes | APPEARANCE_AMBIGUITY, IDSW |
| bbox_overlap_rate | 2 | frame | No | No | Yes (proxy) | OCCLUSION (proxy) |
| occlusion_iou_ratio_03 | 2 | frame | No | No | Yes (proxy) | OCCLUSION, APPEARANCE_AMBIGUITY |
| occlusion_iou_ratio_05 | 2 | frame | No | No | Yes (proxy) | DOUBLE_DETECTION |
| track_visibility_proxy | 2 | track | No | No | Yes (proxy) | DETECTION_MISS, OCCLUSION |
| gt_occlusion_ratio | 2 | frame | No | Yes | No | OCCLUSION (ground truth) |
| occlusion_streak_duration | 2 | track | No | No | Yes (proxy) | OCCLUSION, ASSOCIATION_FN |
| partial_object_confidence_drop | 2 | track | No | No | Yes (proxy) | CONFIDENCE_DROP, THRESHOLD_MISMATCH |
| brightness_mean | 3 | frame | Yes | No | No (OFFLINE) | DETECTION_MISS (night) |
| brightness_std | 3 | frame | Yes | No | No (OFFLINE) | APPEARANCE_AMBIGUITY, DETECTION_MISS |
| rms_contrast | 3 | frame | Yes | No | No (OFFLINE) | fog proxy |
| sharpness_laplacian | 3 | frame | Yes | No | No (OFFLINE) | DETECTION_MISS (blur) |
| fog_haze_proxy | 3 | frame | Yes | No | No (OFFLINE) | APPEARANCE_AMBIGUITY, CONFIDENCE_DROP |
| rain_proxy | 3 | frame | Yes | No | No (OFFLINE) | DETECTION_MISS, APPEARANCE_AMBIGUITY |
| night_proxy | 3 | frame | Yes | No | No (OFFLINE) | DETECTION_MISS, APPEARANCE_AMBIGUITY |
| median_object_speed | 4 | frame | No | No | Yes | MOTION_SURPRISE |
| median_object_acceleration | 4 | frame | No | No | Yes | MOTION_SURPRISE |
| motion_unpredictability | 4 | track | No | No | Yes | MOTION_SURPRISE |
| kalman_innovation_norm | 4 | track | No | No | Yes* | MOTION_SURPRISE |
| mahal_mean | 4 | frame | No | No | Yes* | MOTION_SURPRISE, ASSOCIATION_FN |
| mahal_p95 | 4 | frame | No | No | Yes* | MOTION_SURPRISE, ASSOCIATION_FN |
| mahal_gated_frac | 4 | frame | No | No | Yes* | ASSOCIATION_FN |
| global_optical_flow_magnitude | 4 | frame | Yes | No | No (OFFLINE) | MOTION_SURPRISE |
| global_optical_flow_std | 4 | frame | Yes | No | No (OFFLINE) | MOTION_SURPRISE |
| cmc_residual | 4 | frame | No | No | Yes** | MOTION_SURPRISE |
| mean_detection_confidence | 5 | frame | No | No | Yes | CONFIDENCE_DROP, THRESHOLD_MISMATCH |
| low_confidence_ratio | 5 | frame | No | No | Yes | CONFIDENCE_DROP, THRESHOLD_MISMATCH |
| high_confidence_ratio | 5 | frame | No | No | Yes | inverse failure indicator |
| det_area_mean | 5 | frame | No | No | Yes | scale calibration reference |
| det_area_std | 5 | frame | No | No | Yes | mixed-scale scene indicator |
| det_area_cv | 5 | frame | No | No | Yes | MOTION_SURPRISE (Kalman prior mismatch) |
| small_object_ratio | 5 | frame | No | No | Yes | DETECTION_MISS, APPEARANCE_AMBIGUITY |
| scale_shift_indicator | 5 | frame | No | No | Yes | MOTION_SURPRISE, THRESHOLD_MISMATCH |
| emb_norm_mean | 6 | frame | No | No | Yes*** | APPEARANCE_AMBIGUITY |
| emb_norm_std | 6 | frame | No | No | Yes*** | APPEARANCE_AMBIGUITY |
| emb_norm_min | 6 | frame | No | No | Yes*** | APPEARANCE_AMBIGUITY (degenerate) |
| same_track_feature_stability | 6 | track | No | No | Yes*** | APPEARANCE_AMBIGUITY |
| feature_distance_margin | 6 | track | No | No | Yes*** | APPEARANCE_AMBIGUITY |
| appearance_discriminability | 6 | frame | No | No | Yes*** | APPEARANCE_AMBIGUITY |
| embedding_entropy | 6 | frame | No | No | Yes*** | APPEARANCE_AMBIGUITY |
| scene_type (metadata) | 7 | sequence | No | No | Yes | categorical context |
| weather_label (metadata) | 7 | sequence | No | No | Yes | categorical context |
| time_of_day (metadata) | 7 | sequence | No | No | Yes | categorical context |
| camera_type (metadata) | 7 | sequence | No | No | Yes | categorical context |
| object_category (metadata) | 7 | sequence | No | No | Yes | categorical context |
| source_target (metadata) | 7 | sequence | No | No | Yes | domain split label |

**Notes on Runtime Availability:**
- `*` — Available at runtime for adapters that expose `Track.innovation` and `Track.innovation_covariance`. Not available for SORT, ByteTrack (base), OC-SORT (base). Mark as `None` for those adapters.
- `**` — Available at runtime only for BoT-SORT and StrongSORT adapters (CMC-capable). Mark as `None` for all others.
- `***` — Available at runtime only when `adapter_capabilities['appearance_available'] == True`. Not available for SORT, ByteTrack, OC-SORT. Mark as `None` for those adapters.

---

*End of Domain Context Feature Catalog. Total features defined: 52 (across 7 groups).*
*This document is the authoritative reference for the Domain-Aware AuditTrack feature engineering sprint.*
*Any implementation divergence from these specifications must be documented in a separate deviation log.*
