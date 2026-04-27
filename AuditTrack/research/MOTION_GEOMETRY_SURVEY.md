# Motion Models and Geometric Cost Survey for SORT-Family MOT

**Document type:** Literature survey — motion models and geometric cost components
**Scope:** Kalman filter variants, IoU-based cost functions, camera motion compensation, observation-centric corrections, Mahalanobis gating, trajectory prediction, and failure modes attributable to motion costs
**Relevance:** AuditTrack cost decomposition; audit of motion-related cost components across 7 validated SORT-family trackers
**Date:** 2026-04-25

---

## 1. Overview

Multi-object tracking (MOT) in the SORT-family paradigm decomposes the tracking problem into a sequence of frame-level data association steps. Each step requires a pairwise cost between every active track and every incoming detection. The cost function's motion-related components — based on predicted bounding-box overlap, Kalman-filtered state, camera-corrected positions, and momentum — are the primary factors determining whether a track is extended, fragmented, or lost.

AuditTrack decomposes these motion costs at per-decision granularity, logging each component separately so that downstream failure attribution can identify which motion signal caused or contributed to an incorrect association. Understanding the origin, mathematical structure, and failure modes of each motion cost component is essential for designing faithful cost decomposition and for reasoning about audit diagnostics.

This survey covers 17 papers organized into seven thematic sections. For each paper the survey records: (i) the motion model employed, (ii) the type of cost or signal produced, (iii) whether that signal is accessible as a native scalar for audit extraction, (iv) the primary failure modes of that motion cost, and (v) how AuditTrack can decompose or explain it. A cross-reference accessibility analysis in Section 9 and a summary table in Section 10 consolidate the audit-engineering implications.

The seven validated SORT-family trackers in AuditTrack use the following motion-related cost components:

| Tracker | Motion cost components |
|---------|----------------------|
| SORT | IoU (standard, KF-predicted bbox) |
| DeepSORT | Mahalanobis gating + IoU (secondary) |
| ByteTrack | IoU (two-stage, no KF covariance used in cost) |
| OC-SORT | IoU + observation-centric momentum (OCM) |
| Deep OC-SORT | IoU + OCM + learned appearance (not motion-specific) |
| BoT-SORT | IoU after ECC camera motion compensation |
| StrongSORT | IoU + NSA Kalman filter + ECC alignment |

The papers surveyed directly inform how each of these components is understood, decomposed, and audited.

---

## 2. Kalman Filter Variants

The Kalman filter (KF) provides the motion prediction backbone for all SORT-family trackers. Its prediction step advances the track state forward in time, producing a predicted bounding box used to compute IoU with incoming detections. The update step fuses the prediction with the matched detection. The process noise and measurement noise matrices determine prediction accuracy, and the innovation covariance governs how surprising a detection is relative to the prediction.

---

### Paper 1: SORT — Simple Online and Realtime Tracking

**Citation:** A. Bewley, Z. Ge, L. Ott, F. Ramos, and B. Upcroft, "Simple Online and Realtime Tracking," *Proc. IEEE Int. Conf. Image Processing (ICIP)*, 2016, pp. 3464–3468.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Constant-velocity Kalman filter; state = [cx, cy, s, r, dcx, dcy, ds] where (cx, cy) is center, s is scale (area), r is aspect ratio, and dx are velocities |
| **Cost type** | Scalar: 1 − IoU(KF-predicted bbox, detected bbox) per track-detection pair |
| **Accessible for audit** | Yes (native scalar); IoU is computed explicitly over the predicted and detected boxes |
| **Failure modes** | (1) Constant-velocity assumption violated: sudden stops, direction changes, acceleration; (2) Prediction error grows linearly with frames since last update; (3) KF covariance is computed but not used in the cost, so tracking continues even when uncertainty is maximal |
| **Tracker usage** | SORT (primary), ByteTrack (same state space), OC-SORT, BoT-SORT, Deep OC-SORT |

**Relevance to AuditTrack:**
SORT establishes the canonical Kalman state space for 2D MOT. The AuditTrack `iou_cost` component for all motion-only trackers (SORT, ByteTrack) maps directly to SORT's 1 − IoU scalar. The AuditTrack `motion_surprise` failure category is defined relative to SORT's KF: when the innovation norm (distance between predicted and observed bbox) exceeds three times the predicted covariance, the KF's linear assumption has been violated. Logging this ratio per-frame per-track allows AuditTrack to flag SORT-style prediction failures before they propagate into ID switches.

---

### Paper 2: DeepSORT — Simple Online and Realtime Tracking with a Deep Association Metric

**Citation:** N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *Proc. IEEE Int. Conf. Image Processing (ICIP)*, 2017, pp. 3645–3649.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Same constant-velocity KF as SORT; additionally computes Mahalanobis distance using the KF innovation covariance S = H P H^T + R for gating |
| **Cost type** | Two-component: Mahalanobis distance d_M = (d - y)^T S^{-1} (d - y) for motion gating; cosine distance d_C for appearance matching |
| **Accessible for audit** | Partial; Mahalanobis distance is computed as a scalar per pair but used only for binary gating (chi-squared threshold), not retained as a cost value |
| **Failure modes** | (1) Mahalanobis gate rejects a valid detection when KF covariance is underestimated (process noise Q too low); (2) Cascade matching by track age can starve recently created tracks of detections; (3) Cosine-distance cost can override correct spatial matching |
| **Tracker usage** | DeepSORT |

**Relevance to AuditTrack:**
DeepSORT is the first SORT-family tracker to use KF covariance in the association step. AuditTrack's audit of DeepSORT exposes the Mahalanobis gating mask (which track-detection pairs were gated out before Hungarian assignment) as a separate boolean matrix. This allows the failure attribution module to distinguish between `threshold_mismatch` (a valid match was gated by Mahalanobis thresholding) and `motion_surprise` (the KF prediction itself was poor). Without this decomposition, these two failure causes produce identical observable outcomes (unmatched track) but require different remediation.

---

### Paper 3: StrongSORT — Make DeepSORT Great Again

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Trans. Multimedia*, vol. 25, pp. 7308–7322, 2023.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | NSA (Noise Scale Adaptive) Kalman filter: process noise Q is dynamically scaled by detection confidence w_c = 1 − conf, so Q_adapted = w_c * Q. Higher confidence → lower noise → tighter prediction ellipse |
| **Cost type** | Scalar per component: NSA Kalman-gated Mahalanobis distance (motion), cosine distance (appearance) |
| **Accessible for audit** | Partial; the confidence-scaled Q is computed internally. The resulting prediction covariance P is accessible; the adaptive noise factor w_c is a simple function of confidence |
| **Failure modes** | (1) If detector overestimates confidence for occluded objects, Q is suppressed when it should be inflated; (2) If detector systematically underestimates confidence (domain shift), Q is inflated for well-localized objects, leading to unnecessarily wide prediction ellipses; (3) ECC alignment failure under rapid scene change introduces correlated errors in both NSA KF prediction and IoU computation |
| **Tracker usage** | StrongSORT |

**Relevance to AuditTrack:**
The NSA Kalman filter makes the link between detection confidence and state estimation uncertainty explicit and computable. AuditTrack's audit of StrongSORT can expose the per-track adaptive noise scalar w_c alongside the resulting Mahalanobis distance. This creates a three-way cost decomposition: NSA_mahalanobis (motion, confidence-weighted), appearance_cosine, and the confidence scalar itself. AuditTrack's `confidence_drop` failure category is mechanically grounded in StrongSORT's NSA Q scaling: a drop in detection confidence inflates Q and widens the prediction ellipse, which can cause incorrect matches to fall within the gate.

---

### Paper 4: Kalman Filter — Optimal Estimation Theory

**Citation:** R. E. Kalman, "A New Approach to Linear Filtering and Prediction Problems," *Trans. ASME — J. Basic Engineering*, vol. 82, no. 1, pp. 35–45, 1960.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Linear-Gaussian state space: x_{k+1} = F x_k + w_k, z_k = H x_k + v_k, w_k ~ N(0,Q), v_k ~ N(0,R) |
| **Cost type** | Innovation vector e_k = z_k − H x_k^−; Mahalanobis distance S_k^{-1} e_k^T e_k as a formal distance metric (not directly used as MOT cost in SORT) |
| **Accessible for audit** | Yes (mathematically derived scalar); innovation e_k and innovation covariance S_k = H P_k^− H^T + R are computable at every step |
| **Failure modes** | Model mismatch: (1) non-Gaussian noise invalidates optimality; (2) non-linear dynamics cause the state estimate to diverge; (3) incorrect Q/R tuning causes filter divergence or over-smoothing |
| **Tracker usage** | Foundational for all Kalman-based trackers in the SORT family |

**Relevance to AuditTrack:**
The innovation covariance S_k provides the theoretically correct normalizing factor for measuring how "surprising" a detection is relative to the KF prediction. AuditTrack's `motion_surprise` failure condition — innovation norm > 3× predicted covariance — is directly derived from the Kalman innovation sequence. When the normalized innovation consistently exceeds the chi-squared gate, it signals that the KF's linear-Gaussian model is mismatched to the actual motion, a diagnosable condition that AuditTrack records per track per frame.

---

### Paper 5: Extended Kalman Filter Applications in Visual Tracking

**Citation:** S. J. Julier and J. K. Uhlmann, "New Extension of the Kalman Filter to Nonlinear Systems," *Proc. SPIE Signal Processing, Sensor Fusion, and Target Recognition VI*, vol. 3068, pp. 182–193, 1997.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Unscented Kalman Filter (UKF); sigma-point propagation for nonlinear state transitions; approximates non-Gaussian uncertainty via moment matching |
| **Cost type** | Mahalanobis distance in observation space using UKF-propagated covariance; slightly wider prediction ellipses than standard KF for non-linear motion |
| **Accessible for audit** | Partial; the predicted covariance and innovation are numerically equivalent to KF in form but computed differently |
| **Failure modes** | (1) Sigma point degeneracy for high-dimensional state; (2) Tuning of alpha, beta, kappa parameters is sensitive; (3) Computational overhead 2-3× standard KF |
| **Tracker usage** | Not directly used in the 7 validated trackers; relevant for understanding why linear KF fails and what non-linear alternatives exist |

**Relevance to AuditTrack:**
Understanding UKF is relevant for AuditTrack's `motion_surprise` failure category. When the innovation norm consistently exceeds the standard KF gate, replacing the linear KF with a UKF is one remediation option. AuditTrack's logged innovation statistics provide the empirical basis for deciding whether non-linear motion is a systematic issue in a given deployment. The audit output — specifically the sequence of normalized innovation norms per track — directly quantifies how much the linear assumption is violated.

---

## 3. IoU Variants as Cost

Intersection-over-Union (IoU) between the KF-predicted bounding box and the incoming detection is the primary spatial cost component in all SORT-family trackers. Variants of IoU have been proposed that extend the metric to cases where boxes do not overlap, add geometric penalties for size and shape mismatch, and improve gradient flow for regression — properties that also affect their usefulness as tracking cost functions.

---

### Paper 6: GIoU, DIoU, CIoU — Distance-IoU Loss for Bounding Box Regression

**Citation:** Z. Zheng, P. Wang, W. Liu, J. Li, R. Ye, and D. Ren, "Distance-IoU Loss: Faster and Better Learning for Bounding Box Regression," *Proc. AAAI Conf. Artificial Intelligence (AAAI)*, 2020, pp. 12993–13000.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Not a motion model; IoU variant for detection regression and association cost |
| **Cost type** | GIoU = IoU − |C \ (A ∪ B)| / |C| where C is the smallest enclosing box; DIoU = IoU − ρ²(b, b^gt) / c²; CIoU = DIoU − αv, v = (4/π²)(arctan(w^gt/h^gt) − arctan(w/h))² |
| **Accessible for audit** | Yes (native scalar per pair); GIoU, DIoU, CIoU are all direct functions of box coordinates with no hidden state |
| **Failure modes** | (1) GIoU has a flat gradient when boxes are far apart (C dominates); (2) DIoU distance term is symmetric, so it does not penalize relative scale mismatch; (3) CIoU aspect ratio term v can be near-zero for many common box shapes, making it equivalent to DIoU in practice |
| **Tracker usage** | DIoU is used in OC-SORT for the virtual trajectory interpolation step; GIoU has been explored in tracker cost functions but standard IoU remains dominant in the validated trackers |

**Relevance to AuditTrack:**
IoU variants provide richer geometric cost signals than standard IoU. AuditTrack logs the standard IoU cost (1 − IoU) for all trackers. If a tracker uses GIoU or DIoU as an alternative cost, AuditTrack's cost decomposition schema accommodates these as named components (`giou_cost`, `diou_cost`). The additional geometric information in DIoU (center-point distance penalty) directly corresponds to AuditTrack's intuition for `motion_surprise`: when the normalized center-point displacement in DIoU is large relative to the enclosing box diagonal, the detection is geometrically far from the prediction, a precursor to a missed association.

---

### Paper 7: Generalized Intersection over Union (GIoU)

**Citation:** H. Rezatofighi, N. Tsoi, J. Y. Gwak, A. Sadeghian, I. Reid, and S. Savarese, "Generalized Intersection over Union: A Metric and a Loss for Bounding Box Regression," *Proc. IEEE/CVF Conf. Computer Vision Pattern Recognition (CVPR)*, 2019, pp. 658–666.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Geometric; no motion model; extends IoU to non-overlapping boxes |
| **Cost type** | GIoU ∈ [−1, 1]; GIoU = 0 when boxes exactly touch (non-overlapping); GIoU = 1 for perfect overlap; as a tracking cost: 1 − GIoU ∈ [0, 2] |
| **Accessible for audit** | Yes (native scalar); computed analytically from box coordinates |
| **Failure modes** | (1) Non-overlapping boxes receive GIoU in [−1, 0), which is a meaningful signal in [0, 2] cost space but requires threshold re-tuning; (2) For boxes far apart, the enclosing box C is dominated by background, and GIoU approaches −1 regardless of relative geometry |
| **Tracker usage** | Not used as the primary cost in the 7 validated trackers; relevant for understanding what SORT's IoU threshold of 0.3 discards (non-overlapping boxes have cost > 0.7 with standard IoU but GIoU ∈ [−1, 0) for non-overlapping, meaning more cost signal) |

**Relevance to AuditTrack:**
GIoU's most significant property for AuditTrack is that it provides a non-zero cost signal when boxes do not overlap at all. Standard IoU yields cost = 1.0 (maximum) for any non-overlapping pair, making it impossible to distinguish a pair that nearly touches from a pair that is far apart. When AuditTrack classifies failures as `threshold_mismatch` (a correct match existed but was above the IoU threshold), using GIoU instead of IoU would lower the threshold needed to recover these matches. AuditTrack's accessibility analysis can flag sequences where near-miss non-overlapping pairs are common, suggesting that GIoU would be more informative.

---

## 4. Observation-Centric Correction

The SORT Kalman filter assumes constant velocity. When a track is temporarily unmatched (occlusion, detection miss), the KF continues predicting using the last estimated velocity. Over several frames, the prediction drifts from the object's actual position. When the object reappears, the prediction may no longer overlap with the detection, causing a track loss or ID switch. Observation-centric approaches address this by re-anchoring the prediction to the last observation rather than relying on the drifted KF estimate.

---

### Paper 8: OC-SORT — Observation-Centric SORT

**Citation:** J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *Proc. IEEE/CVF Conf. Computer Vision Pattern Recognition (CVPR)*, 2023, pp. 9686–9695.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Two corrections to SORT's KF: (1) Observation-Centric Re-update (OCR): when a lost track is re-matched, the KF state is re-initialized by re-running the update step through the sequence of observations between first loss and re-match; (2) Observation-Centric Momentum (OCM): a virtual trajectory is interpolated between the last observation and the new detection using the last observed velocity direction; DIoU between this interpolated trajectory and each detection forms a velocity consistency term |
| **Cost type** | Primary: standard IoU (1 − IoU). Auxiliary: OCM velocity consistency = w_v * DIoU(virtual_trajectory, detection) added to IoU cost |
| **Accessible for audit** | Partial; IoU component is a native scalar. OCM velocity consistency requires reconstructing the virtual trajectory from the track's observation history, which is internally computed but not directly exposed as a cost scalar |
| **Failure modes** | (1) OCR re-initialization requires the track to be re-matched first; if the track is too far from all detections to be re-matched, OCR never triggers; (2) OCM velocity direction estimate is based on the last two observations; rapid direction change between occlusion entry and exit causes the virtual trajectory to point in the wrong direction; (3) OCM weight w_v is a fixed global parameter; scenes with mixed linear and non-linear motion require different weights |
| **Tracker usage** | OC-SORT, Deep OC-SORT |

**Relevance to AuditTrack:**
OC-SORT's OCM term is the `momentum_cost` component in AuditTrack's cost decomposition for OC-SORT and Deep OC-SORT. AuditTrack accesses this by reading the tracker's internal virtual trajectory computation (or reconstructing it from logged observation history). When OCM is the dominant component in a matched pair, AuditTrack flags the decision as momentum-driven, enabling the failure attribution module to classify failures that occur when OCM momentum points in the wrong direction as `motion_surprise`. The OCR re-update event is logged as a lifecycle event in AuditTrack's `LifecycleEvent` stream, tagged with the number of missed frames bridged by the re-update.

---

### Paper 9: Deep OC-SORT — Multi-Pedestrian Tracking by Adaptive Re-Identification

**Citation:** G. Maggiolino, A. Ahmad, J. Cao, and K. Kitani, "Deep OC-SORT: Multi-Pedestrian Tracking by Adaptive Re-Identification," *arXiv:2302.11813*, 2023. Accepted IEEE/CVF Int. Conf. Computer Vision (ICCV) Workshop, 2023.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | OC-SORT's OCR + OCM with an added learned appearance component; adaptive feature updating using weighted EMA over track history |
| **Cost type** | Three-component: IoU + OCM velocity consistency + learned appearance (cosine distance with adaptive feature gallery) |
| **Accessible for audit** | Partial; IoU is native scalar; appearance cosine distance is accessible after forward pass of appearance network; OCM is accessible via virtual trajectory as in OC-SORT |
| **Failure modes** | (1) Adaptive feature gallery can drift if incorrect matches update the gallery with wrong-identity features; (2) OCM failure modes inherited from OC-SORT; (3) Appearance network is trained on pedestrians; category shift causes feature space breakdown |
| **Tracker usage** | Deep OC-SORT |

**Relevance to AuditTrack:**
Deep OC-SORT is the most complex SORT-family tracker audited by AuditTrack, combining three motion/appearance cost signals. AuditTrack's cost decomposition for Deep OC-SORT produces a three-component record: `iou_cost`, `momentum_cost` (OCM), and `appearance_cost`. The `dominant_component` field identifies which of the three drove each specific match. When OCM and appearance agree but disagree with IoU, AuditTrack can flag the spatial cost as an outlier — a potential indicator of a detection localization error rather than a tracking failure.

---

## 5. Camera Motion Compensation

Moving cameras introduce apparent displacement of all objects in the scene. Even a static object appears to translate between frames when the camera pans or zooms. The Kalman filter's constant-velocity model interprets this as object motion and updates the velocity estimate accordingly, creating persistent prediction bias. Camera motion compensation (CMC) estimates the camera's apparent motion using dense or sparse optical flow, then subtracts this motion from the predicted track positions before computing costs.

---

### Paper 10: ECC — Enhanced Correlation Coefficient Maximization for Robust Image Alignment

**Citation:** G. D. Evangelidis and E. Z. Psarakis, "Parametric Image Alignment Using Enhanced Correlation Coefficient Maximization," *IEEE Trans. Pattern Analysis and Machine Intelligence (TPAMI)*, vol. 30, no. 10, pp. 1858–1865, 2008.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Photometric alignment under parametric warp; maximizes enhanced correlation coefficient (ECC) between a template and a transformed image; converges to a warp matrix W (translation, affine, or homography) via iterative gradient ascent |
| **Cost type** | Not a tracking cost; ECC produces a warp matrix W used to align the predicted track positions. The residual alignment error ρ (achieved ECC value) is a quality metric. The warp W is applied to all track predictions before IoU computation |
| **Accessible for audit** | Partial; the warp matrix W is a 2×3 or 3×3 matrix computed globally per frame (not per track). The per-track position correction is Δbbox = W * predicted_bbox − predicted_bbox, which is a vector quantity. Reducing this to a scalar cost requires an additional step (e.g., bbox shift magnitude) |
| **Failure modes** | (1) ECC assumes photometric consistency between frames; fails under illumination change, motion blur, or exposure change; (2) ECC convergence requires a good initialization; rapid camera rotation exceeding the capture basin of the initial warp estimate causes alignment failure; (3) ECC is applied globally per frame; if different regions of the frame have different motion (parallax, independently moving objects), the global warp is incorrect for all tracks |
| **Tracker usage** | StrongSORT (ECC for CMC); BoT-SORT uses sparse optical flow + homography as an alternative CMC approach |

**Relevance to AuditTrack:**
ECC is the CMC backbone for StrongSORT. AuditTrack audits the ECC step by logging the per-frame warp magnitude (Frobenius norm of W − I, where I is the identity warp) as the `cmc_magnitude` field in the frame-level DecisionTrace. A large warp magnitude indicates significant camera motion in that frame. AuditTrack correlates high cmc_magnitude frames with elevated `motion_surprise` failure rates, providing empirical evidence for whether CMC is the bottleneck in camera-motion-heavy sequences. When ECC fails silently (converges to incorrect warp due to poor initialization), the resulting prediction errors appear as sudden spikes in the IoU cost distribution for all tracks simultaneously — a frame-level signal that AuditTrack can detect by monitoring per-frame cost distribution statistics.

---

### Paper 11: BoT-SORT — Robust Associations Multi-Pedestrian Tracking

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Two-step CMC: (1) ORB feature extraction on background patches; (2) RANSAC-based homography estimation from matched background features; the estimated homography H is used to project all KF-predicted track boxes into the current frame's coordinate system before IoU computation. Additionally inherits ByteTrack's two-stage IoU-only association. |
| **Cost type** | IoU (after homography compensation) as primary motion cost; appearance cosine distance as secondary. The homography correction is a preprocessing step, not a separate cost component. |
| **Accessible for audit** | Partial; the homography matrix H is computed once per frame and is accessible. The per-track correction Δbbox = H * predicted_bbox − predicted_bbox is a derivable quantity. The pre-compensation and post-compensation IoU values are both computable. |
| **Failure modes** | (1) RANSAC requires at minimum 4 inlier feature correspondences for homography estimation; in textureless or uniformly blurred frames, feature matching degrades; (2) ORB features may not be background-only in crowded scenes; moving objects can corrupt the homography estimate; (3) A planar homography is correct only when the scene is planar (ground plane) or the camera undergoes pure rotation; depth variation in the scene causes parallax-induced errors in the estimated homography |
| **Tracker usage** | BoT-SORT |

**Relevance to AuditTrack:**
BoT-SORT's CMC produces a homography H that is accessible per frame. AuditTrack logs this homography and derives the per-track position correction magnitude for each track box. The pre-CMC IoU and post-CMC IoU values are both computed and stored in the audit record, creating an explicit `cmc_correction_delta` field that measures how much the camera motion compensation changed the association decision. When a track's pre-CMC IoU is below the matching threshold but post-CMC IoU is above it, the CMC was decisive — a fact that AuditTrack can identify from the cost decomposition and attribute to the camera motion component rather than the spatial relationship between track and detection.

---

### Paper 12: SIFT Feature Matching and RANSAC for Homography Estimation

**Citation:** D. G. Lowe, "Distinctive Image Features from Scale-Invariant Keypoints," *Int. J. Computer Vision*, vol. 60, no. 2, pp. 91–110, 2004. RANSAC: M. A. Fischler and R. C. Bolles, "Random Sample Consensus: A Paradigm for Model Fitting with Applications to Image Analysis and Automated Cartography," *Commun. ACM*, vol. 24, no. 6, pp. 381–395, 1981.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Sparse feature-based image registration; SIFT detects and describes keypoints; RANSAC estimates the homography from matched keypoints while rejecting outliers |
| **Cost type** | Not a cost; produces a homography matrix H used as a CMC preprocessing step in some trackers |
| **Accessible for audit** | Yes (quality metrics); RANSAC inlier count, inlier ratio, and reprojection error are natural quality metrics for the homography estimate |
| **Failure modes** | (1) SIFT is slow compared to ORB; real-time tracking requires downsampled feature extraction; (2) RANSAC inlier count drops to near-zero in uniform-texture, fog, or night scenes; (3) Outlier rejection threshold (reprojection error) must be tuned per-scene; (4) Near-planar homographies are degenerate configurations for 3D scenes |
| **Tracker usage** | Used in some BoT-SORT variants; ORB (a faster SIFT alternative) is more common in real-time MOT |

**Relevance to AuditTrack:**
The RANSAC homography quality metrics (inlier count, inlier ratio) are useful AuditTrack diagnostic signals. When RANSAC inlier count falls below a threshold (e.g., fewer than 10 inliers), the estimated homography is unreliable, and the CMC step may introduce more error than it removes. AuditTrack can log the RANSAC inlier count as a per-frame CMC quality indicator and correlate it with elevated motion surprise failure rates. This creates an actionable audit output: "CMC quality was poor in frames 142–187 (mean inlier count = 4.2); the resulting prediction errors caused 7 additional ID switches."

---

## 6. Mahalanobis Gating

Mahalanobis gating uses the Kalman filter's predicted covariance to define a probability ellipse around the predicted track position. Track-detection pairs whose detection lies outside this ellipse are gated out (assigned infinite cost) before Hungarian assignment. This reduces the number of candidate pairs the solver must consider and prevents obviously wrong matches from being assigned when the correct match is unavailable.

---

### Paper 13: Mahalanobis Distance in Statistical Pattern Recognition

**Citation:** P. C. Mahalanobis, "On the Generalized Distance in Statistics," *Proc. National Institute of Sciences of India*, vol. 2, no. 1, pp. 49–55, 1936. Applied to tracking gating in: Y. Bar-Shalom and T. E. Fortmann, *Tracking and Data Association*, Academic Press, 1988, ch. 4.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Not a motion model; a distance metric that accounts for the covariance structure of the Gaussian prediction; d_M = sqrt((z − ẑ)^T S^{-1} (z − ẑ)) where z is observed measurement, ẑ is predicted measurement, S is innovation covariance |
| **Cost type** | Scalar: Mahalanobis distance d_M; gating uses chi-squared threshold χ²_{df,α} (typically df = 4, α = 0.99 for 2D bbox gating) |
| **Accessible for audit** | Yes (computable from accessible quantities); z is the detection bbox center, ẑ is the KF-predicted center, S is the innovation covariance (H P H^T + R), all of which are present in the KF state |
| **Failure modes** | (1) Gate is too tight (R or Q underestimated): correct matches are gated out; (2) Gate is too loose (R or Q overestimated): too many candidates pass, increasing assignment ambiguity; (3) Chi-squared threshold assumes Gaussian innovation; non-Gaussian noise (clutter, detector artifacts) produces systematic gate failures |
| **Tracker usage** | DeepSORT (explicit gating), StrongSORT (via NSA KF), AB3DMOT |

**Relevance to AuditTrack:**
The Mahalanobis distance is a theoretically motivated motion cost that DeepSORT uses for gating. AuditTrack records the gating mask (which pairs were gated by Mahalanobis distance) as a separate binary matrix. This allows the failure attribution module to identify `threshold_mismatch` failures specifically due to Mahalanobis gating — distinct from failures due to the final combined cost threshold. The chi-squared gate threshold (default χ²_{4,0.99} = 9.49, or d_M < 3.08) is a key auditable parameter: AuditTrack can report, for each ID switch, what the Mahalanobis distance was between the correct track and the correct detection, allowing the reviewer to determine whether gating contributed to the failure.

---

## 7. Trajectory Prediction Models

Beyond the standard linear Kalman filter, more sophisticated trajectory prediction models have been developed to handle non-linear motion, long-term prediction, and complex multi-agent dynamics. These are not currently used in the 7 validated SORT-family trackers but are surveyed here to contextualize AuditTrack's failure categories and to establish where current motion modeling is limited.

---

### Paper 14: Social Force Model and Pedestrian Trajectory Prediction

**Citation:** S. Pellegrini, A. Ess, K. Schindler, and L. Van Gool, "You'll Never Walk Alone: Modeling Social Interactions for Multi-Target Tracking," *Proc. IEEE Int. Conf. Computer Vision (ICCV)*, 2009, pp. 261–268.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Social force model: pedestrian velocity is influenced by a combination of goal-directed force, repulsion from other pedestrians, and attraction toward waypoints; linear prediction replaced with social-force integrated trajectory |
| **Cost type** | Not a direct cost; provides a more accurate predicted position, reducing IoU cost for correctly matched pairs in crowded scenes |
| **Accessible for audit** | Partial; the predicted trajectory is a spatial curve, not a scalar cost; requires projection back to IoU space |
| **Failure modes** | (1) Requires knowing other pedestrians' states to compute repulsion forces; initialization errors propagate; (2) Computationally expensive for large scenes; (3) Social force tuning is scene-specific |
| **Tracker usage** | Not used in the 7 validated trackers; relevant as a baseline for why constant-velocity KF fails in crowded pedestrian scenes |

**Relevance to AuditTrack:**
The social force model highlights the fundamental limitation of the constant-velocity KF in dense pedestrian scenes. AuditTrack's `motion_surprise` failure category captures the symptom (innovation norm spike) but not the cause (pedestrian interaction). When AuditTrack finds that `motion_surprise` failures are concentrated in high-density frames (many tracks per frame, high IoU overlap between tracks), this is consistent with interaction-induced non-linear motion rather than camera motion. This clustering in the AuditTrack failure profile provides evidence that a social-force or interaction-aware motion model would reduce errors for a specific tracker deployment.

---

### Paper 15: LSTM-Based Trajectory Prediction for MOT

**Citation:** A. Alahi, K. Goel, V. Ramanathan, A. Robicquet, L. Fei-Fei, and S. Savarese, "Social LSTM: Human Trajectory Prediction in Crowded Spaces," *Proc. IEEE/CVF Conf. Computer Vision Pattern Recognition (CVPR)*, 2016, pp. 961–971.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | LSTM recurrent network predicts future positions using a sequence of past observed positions; social pooling layer shares hidden states between nearby pedestrians to model interactions |
| **Cost type** | Not a direct cost; the LSTM prediction replaces the KF prediction, producing a more accurate predicted bbox for IoU cost computation |
| **Accessible for audit** | Partial; LSTM output is a predicted position (scalar per coordinate); IoU between LSTM-predicted box and detection is computable |
| **Failure modes** | (1) LSTM requires a history of past observations; fails for new tracks (cold start); (2) LSTM prediction degrades when pedestrian suddenly stops or changes direction discontinuously (shock motion); (3) Social pooling requires knowing neighbors' states; tracking errors propagate into the LSTM inputs; (4) Train-test domain mismatch in pedestrian behavior patterns |
| **Tracker usage** | Not used in the 7 validated trackers; represents the neural prediction alternative to Kalman filter |

**Relevance to AuditTrack:**
LSTM-based prediction represents the upper bound of what data-driven trajectory modeling can achieve for pedestrian MOT. AuditTrack's logged observation history (past bbox positions per track, available from the track state) is exactly the input needed for an LSTM predictor. If an operator observes from AuditTrack's audit output that `motion_surprise` failures are systematic and correlated with specific pedestrian motion patterns (e.g., group dynamics, start/stop behavior), this provides the evidence base for replacing the linear KF with an LSTM predictor. The key AuditTrack contribution here is diagnostic: it provides the evidence for making this modeling decision.

---

### Paper 16: Constant-Velocity Assumption and Acceleration Models

**Citation:** S. S. Blackman and R. Popoli, *Design and Analysis of Modern Tracking Systems*, Artech House, 1999, ch. 3–4 (constant velocity, constant acceleration, and Singer models).

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Three kinematic models: (1) constant velocity (CV): state = [x, y, ẋ, ẏ]; (2) constant acceleration (CA): state = [x, y, ẋ, ẏ, ẍ, ÿ]; (3) Singer model: exponentially correlated acceleration, assumes maneuver rate τ and variance σ_m² |
| **Cost type** | All three models produce Kalman-predicted positions; Mahalanobis distance from predicted position to detection is the motion cost |
| **Accessible for audit** | Yes (all models produce accessible predicted states and covariances) |
| **Failure modes** | (1) CV: fails for maneuvers (sudden turns, stops); (2) CA: accumulates error if acceleration is not constant; (3) Singer: requires tuning τ, σ_m² per application; mismatched parameters cause over- or under-responsive tracking |
| **Tracker usage** | CV is used in all 7 validated trackers (SORT state space). CA and Singer are not used but represent natural extensions for high-maneuverability tracking |

**Relevance to AuditTrack:**
AuditTrack's `motion_surprise` failure category (innovation norm > 3σ) is caused by motion that exceeds what any single kinematic model can predict. The distinction between the three models is the rate of prediction degradation under maneuver: CV degrades immediately on any acceleration; CA degrades only for jerk; Singer degrades for maneuver rates outside the modeled range. AuditTrack's per-track innovation norm sequence over time provides a signal for model selection: tracks with persistently high innovation norms are candidates for CA or Singer replacement, while tracks with episodic spikes are more likely experiencing measurement noise or occlusion-induced association failures.

---

## 8. Motion-Based Failure Analysis

Failures caused by motion model limitations are distinct from failures caused by appearance ambiguity, detection quality, or threshold settings. This section covers papers that specifically analyze how tracking fails due to motion prediction errors, sudden movement, and unexpected dynamics.

---

### Paper 17: Tracking Failure Analysis: Occlusion, Sudden Motion, and Background Clutter

**Citation:** A. W. M. Smeulders, D. M. Chu, R. Cucchiara, S. Sarkar, M. Han, and H. Persoon, "Visual Tracking: An Experimental Survey," *IEEE Trans. Pattern Analysis and Machine Intelligence (TPAMI)*, vol. 36, no. 7, pp. 1442–1468, 2014.

| Dimension | Detail |
|-----------|--------|
| **Motion model** | Survey across tracking paradigms; identifies motion-related failure modes across 19 tracking scenarios |
| **Cost type** | Qualitative failure taxonomy: sudden motion, fast motion, out-of-plane rotation, scale variation, occlusion |
| **Accessible for audit** | N/A (conceptual taxonomy, not a cost computation) |
| **Failure modes** | (1) Sudden motion: the object's velocity changes faster than the tracker's prediction model; (2) Fast motion: object moves more than 1 bbox width per frame, exceeding the IoU gate; (3) Scale variation: object resizes rapidly (approach/retreat), invalidating the aspect-ratio-constant KF assumption; (4) Occlusion: sudden loss of measurements leads to KF drift |
| **Tracker usage** | Relevant to all trackers; provides the conceptual basis for AuditTrack's motion_surprise and occlusion failure categories |

**Relevance to AuditTrack:**
This survey provides empirical grounding for AuditTrack's failure taxonomy. The five motion failure modes (sudden motion, fast motion, out-of-plane rotation, scale variation, occlusion) map onto AuditTrack's failure categories as follows: sudden motion and fast motion → `motion_surprise`; occlusion → `occlusion` + `detection_miss`; scale variation → `threshold_mismatch` (predicted box size mismatch changes IoU). The innovation norm logged by AuditTrack captures sudden and fast motion (large innovation norm relative to covariance). Out-of-plane rotation and scale variation are only partially captured by the 2D KF's scale state component. Persistent scale error would appear as a systematic bias in the IoU cost component that AuditTrack's per-track cost distribution analysis could detect.

---

## 9. Accessibility Analysis for AuditTrack

This section synthesizes the audit engineering implications of each surveyed motion cost component, assessing whether the signal is extractable as a native scalar, requires derivation, or is embedded in a non-decomposable internal computation.

### 9.1 Accessibility Levels

| Level | Definition | Implication for AuditTrack |
|-------|-----------|---------------------------|
| **Native scalar** | The cost is computed as an explicit floating-point scalar per (track, detection) pair. No additional computation needed. | Direct logging: AuditTrack reads the value from the tracker's internal cost matrix. |
| **Derivable** | The cost is not explicitly stored as a scalar, but can be computed in O(1) from accessible tracker state (e.g., two box coordinates, a stored matrix). | AuditTrack computes it in the adapter layer from the available state. |
| **Embedded** | The cost signal is consumed immediately in a non-decomposable operation (e.g., a neural network layer, a global optimization that mixes signals) and is not separately accessible. | AuditTrack cannot faithfully decompose this component; if available, reconstruction is approximate. |

### 9.2 Per-Component Accessibility

| Motion Component | Trackers | Accessibility | Extraction Method |
|-----------------|---------|:-------------:|-------------------|
| Standard IoU | SORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, DeepSORT, Deep OC-SORT | Native scalar | Read from tracker's pairwise cost matrix |
| Post-CMC IoU delta | BoT-SORT, StrongSORT | Derivable | Compute IoU twice: pre-warp and post-warp predicted bbox |
| Mahalanobis distance | DeepSORT, StrongSORT | Derivable | Compute d_M = sqrt((z − ẑ)^T S^{-1} (z − ẑ)) from KF state |
| Mahalanobis gating mask | DeepSORT, StrongSORT | Derivable | Boolean: d_M > chi-squared threshold |
| OCM velocity consistency | OC-SORT, Deep OC-SORT | Derivable | Reconstruct virtual trajectory from observation history; compute DIoU |
| NSA noise scalar | StrongSORT | Derivable | w_c = 1 − detection_confidence (per-detection scalar) |
| ECC warp magnitude | StrongSORT | Derivable | Frobenius norm of W − I (per-frame scalar) |
| Homography magnitude | BoT-SORT | Derivable | Frobenius norm of H − I (per-frame scalar) |
| Innovation norm | All KF-based trackers | Derivable | ||e_k|| = ||z_k − H x_k^−|| relative to sqrt(tr(S_k)) |
| KF prediction covariance | All KF-based trackers | Native matrix | Read from KalmanBoxTracker.covariance |
| RANSAC inlier count | BoT-SORT (if ORB used) | Derivable | Read from ORB feature matching step |
| LSTM/social force prediction | None of 7 validated | Not applicable | N/A |

### 9.3 Summary of Cost Component Richness by Tracker

| Tracker | Number of auditable motion signals | Dominant extractable signal |
|---------|:---------------------------------:|----------------------------|
| SORT | 2 (IoU, innovation norm) | IoU |
| ByteTrack | 2 (IoU, innovation norm) | IoU |
| DeepSORT | 4 (IoU, Mahalanobis, gating mask, innovation norm) | Mahalanobis |
| OC-SORT | 3 (IoU, OCM momentum, innovation norm) | IoU + OCM |
| BoT-SORT | 5 (IoU, CMC delta, homography magnitude, innovation norm, RANSAC quality) | IoU post-CMC |
| StrongSORT | 5 (IoU, NSA scalar, ECC warp magnitude, Mahalanobis, innovation norm) | IoU + NSA |
| Deep OC-SORT | 4 (IoU, OCM momentum, innovation norm, appearance — non-motion) | IoU + OCM |

---

## 10. Summary Table

| Motion component | Surveyed papers | Tracker usage | Cost accessibility | AuditTrack handling |
|-----------------|----------------|:-------------:|:-----------------:|---------------------|
| Standard IoU (1 − IoU) | Papers 1, 6, 7 | All 7 trackers | Native scalar | Direct logging as `iou_cost`; primary motion cost component for all trackers |
| Mahalanobis gating | Papers 2, 3, 13 | DeepSORT, StrongSORT | Derivable (O(1) from KF state) | Logged as `mahalanobis_dist` per pair; gating mask logged separately as boolean matrix |
| NSA Kalman noise scaling | Paper 3 | StrongSORT | Derivable (w_c = 1 − conf) | Logged as `nsa_noise_scalar` per detection; correlated with NSA-adjusted covariance |
| ECC camera compensation | Papers 10, 11 | StrongSORT, BoT-SORT | Derivable (warp matrix accessible per frame) | `cmc_correction_delta` per track (vector); `cmc_magnitude` per frame (scalar); pre/post IoU both logged |
| Homography CMC (ORB + RANSAC) | Papers 11, 12 | BoT-SORT | Derivable (H accessible per frame; inlier count accessible) | Same as ECC; additionally `ransac_inlier_count` as CMC quality flag |
| OCM velocity consistency | Papers 8, 9 | OC-SORT, Deep OC-SORT | Derivable (requires virtual trajectory reconstruction) | Logged as `momentum_cost` per pair; OCR re-update events logged as lifecycle events |
| Innovation norm | Papers 1, 2, 4, 13 | All KF-based trackers | Derivable (||e_k|| from KF state) | Logged as `kf_innovation_norm` per track per frame; drives `motion_surprise` failure classification |
| KF predicted covariance | Papers 1, 2, 4, 5, 16 | All KF-based trackers | Native matrix (accessible from KalmanBoxTracker) | Logged as per-track covariance; trace logged as scalar; used in `motion_surprise` normalization |
| GIoU / DIoU | Paper 6 | OC-SORT (DIoU in OCM), BoT-SORT (IoU only) | Native scalar where used | `diou_cost` or `giou_cost` logged if tracker uses these variants; not used in standard IoU trackers |
| Constant velocity model | Papers 1, 4, 16 | All 7 trackers (via SORT state space) | Foundational (not a cost, but determines IoU quality) | Innovation norm and covariance logging expose CV model quality; `motion_surprise` flags CV violations |
| Social force / LSTM prediction | Papers 14, 15 | None of 7 validated trackers | Not applicable to current tracker set | Provides context for failure diagnosis: `motion_surprise` clusters in dense/social scenes suggest social-force effects |

---

*End of motion models and geometric cost survey. This document provides the literature basis for AuditTrack's motion cost decomposition, failure taxonomy, and audit extraction strategy across 7 SORT-family trackers.*
