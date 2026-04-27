# Domain-Aware AuditTrack: Literature Review

**Document type:** Targeted literature survey for the Domain-Aware sprint
**Date:** 2026-04-27
**Author:** Literature Research Agent
**Scope:** Six areas: (1) MOT under domain shift, (2) domain-adaptive MOT, (3) image quality and scene context features, (4) parameter sensitivity in SORT-family trackers, (5) datasets with domain metadata, (6) XAI for tracking and domain-aware explanation

**Confidence levels used throughout:**
- [CONFIDENT]: paper is well-known, widely cited, and content is recalled with high fidelity
- [LIKELY]: paper is recalled but specific numbers or venues may be slightly off
- [UNCERTAIN]: paper is recalled at a coarse level; details should be verified before citing

---

## Area 1: MOT Under Domain Shift — Failure Analysis and Benchmarks

---

### Paper 1.1: MOTChallenge — A Benchmark for Single-Camera Multiple Target Tracking

**Citation:** P. Dendorfer, A. Osep, A. Milan, K. Schindler, D. Cremers, I. Reid, S. Roth, and L. Leal-Taixe, "MOTChallenge: A Benchmark for Single-Camera Multiple Target Tracking," *IJCV*, 2021.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
MOT15, MOT16, MOT17 sequences span five scene types: pedestrian streets, indoor malls, static cameras, and moving cameras. Sequences vary in density (2–72 objects per frame), camera motion (static vs. panning), and viewpoint. MOT20 (2020 version) focuses specifically on highly crowded pedestrian scenes (up to 246 simultaneous tracks in a single frame). Illumination variation exists within sequences but is not labeled as a separate metadata axis. No explicit weather or time-of-day annotations are provided.

**Failure patterns identified:**
The benchmark's analysis of submissions (100+ tracker entries) reveals that occlusion, density, and camera motion are the three dominant failure drivers. Dense crowds cause ID switches because IoU between adjacent objects approaches zero, making the cost matrix nearly uniform. Camera motion creates KF prediction drift because the standard constant-velocity model assumes a static camera. Partial occlusion causes detector confidence drops that push true detections into ByteTrack's Stage 2 (or below threshold entirely).

**Domain metadata provided:**
- Sequence-level: camera type (static/moving), viewpoint (front-facing/elevated), indoor/outdoor
- Frame-level: NO explicit density labels, NO occlusion rate labels, NO illumination metadata
- Implication for AuditTrack: density must be estimated per-frame from detection count; occlusion from intersection area

**AuditTrack usage:**
AuditTrack's `motion_surprise` failure category directly captures camera-motion-induced KF drift. The `prolonged_occlusion` and `appearance_ambiguity` categories address the density-induced failures identified here. MOT17 is the primary clean-domain benchmark for AuditTrack's experiments, providing the reference distribution of failure categories under moderate density and no weather degradation.

**Limitations:** Benchmark analysis is at the sequence level, not per-decision. Cannot attribute individual ID switches to specific causes — this is exactly what AuditTrack provides.

---

### Paper 1.2: DanceTrack — A Benchmark for Multiple Object Tracking in Uniform Appearance and Diverse Motion

**Citation:** P. Sun, J. Cao, Y. Jiang, Z. Yuan, S. Bai, K. Kitani, and P. Luo, "DanceTrack: A Benchmark for Multiple Object Tracking in Uniform Appearance and Diverse Motion," *CVPR*, 2022.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
DanceTrack videos feature dance performances with multiple performers. The domain is characterized by two simultaneous stressors: (1) uniform appearance — performers wear similar costumes, making ReID features nearly non-discriminative; (2) highly non-linear motion — dance moves violate the linear constant-velocity assumption of the Kalman filter (sudden direction reversals, jumps, crouching). Videos are recorded indoors under controlled lighting, so illumination and weather are not stress factors.

**Failure patterns identified:**
ByteTrack (IoU-only) performs surprisingly well on DanceTrack because the dense, overlapping motion means IoU-based matching degrades gracefully. ReID-based trackers (DeepSORT, BoT-SORT, StrongSORT) perform worse because their appearance features are actively misleading — matching the wrong person whose features happen to be similar. This creates a testable AuditTrack hypothesis: on DanceTrack, the `dominant_component` field in CostDecomposition should shift from `appearance` to `iou`, and the `appearance_ambiguity` failure category should be elevated compared to MOT17.

**Domain metadata provided:**
- Sequence-level: all indoor, controlled lighting, uniform appearance (intrinsic to dataset design)
- Frame-level: no explicit metadata; density computable from annotation count
- Implication: DanceTrack is a natural "appearance degradation" domain condition

**AuditTrack usage:**
DanceTrack is the primary testbed for AuditTrack's appearance-degradation domain analysis. Predicted audit signature: high `appearance_ambiguity` failure fraction, low decision margin, dominance of IoU over appearance in cost decomposition. Comparing the failure profile on MOT17 vs. DanceTrack validates AuditTrack's ability to detect domain-induced changes in cost component utility.

**Limitations:** No weather, time-of-day, or external environmental variation. Domain shift is purely appearance and motion structural.

---

### Paper 1.3: ByteTrack — Multi-Object Tracking by Associating Every Detection Box

**Citation:** Y. Zhang, P. Sun, Y. Jiang, D. Yu, F. Weng, Z. Yuan, P. Luo, W. Liu, and X. Wang, "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *ECCV*, 2022.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
ByteTrack is primarily evaluated on MOT17, MOT20, and DanceTrack. The paper's key insight addresses domain-universal detection confidence degradation: under occlusion or crowding, the detector produces low-confidence outputs that prior methods discard. ByteTrack's two-stage design recovers these. The paper does not analyze weather or time-of-day explicitly, but the confidence-routing mechanism is implicitly a domain-robustness mechanism: when the domain degrades detection confidence (fog, night, blur), Stage 2 catches what Stage 1 misses.

**Failure patterns identified:**
IoU-only association fails when objects are spatially adjacent (density failure). Two-stage confidence routing fails when detector calibration is off-domain (the threshold that separates high-confidence true detections from low-confidence false ones shifts under domain change). Ablation in the paper shows IDSW increases when Stage 2 matching is disabled.

**AuditTrack usage:**
AuditTrack uses ByteTrack as the base framework. The `confidence_drop` failure category directly captures cases where a correct detection is relegated to Stage 2 due to reduced confidence. The `stage` field in CostDecomposition records which stage processed each detection. Under environmental domain shift (night, fog), AuditTrack predicts the Stage 2 fraction increases — a directly testable claim.

**Limitations:** No per-decision failure attribution. Stage routing is an engineering heuristic; threshold selection for the high/low confidence split is not analyzed empirically across domains.

---

### Paper 1.4: HOTA — A Higher Order Metric for Evaluating Multi-Object Tracking

**Citation:** J. Luiten, A. Osep, P. Dendorfer, P. Torr, A. Geiger, L. Leal-Taixe, and B. Leibe, "HOTA: A Higher Order Metric for Evaluating Multi-Object Tracking," *IJCV*, 2021.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
HOTA is a metric, not a domain analysis paper. However, it enables domain-conditioned failure analysis by cleanly separating DetA (detection accuracy) from AssA (association accuracy). When evaluating trackers under domain shift, HOTA reveals whether the shift primarily harms detection (DetA drops) or association (AssA drops) or both. This decomposition is the metric-level analogue of AuditTrack's per-decision decomposition.

**Failure patterns identified:**
Re-analysis of all MOTChallenge submissions under HOTA showed that MOTA was misleading because it weights detection errors more heavily than association errors. Trackers optimized for MOTA were often poor at association (low AssA), while trackers with good association had mediocre MOTA. Under domain shift, HOTA's DetA/AssA split is more informative than MOTA/IDF1 for diagnosing which pipeline component failed.

**AuditTrack usage:**
AuditTrack's experiments should report HOTA/DetA/AssA alongside the failure attribution distribution. If the AuditTrack audit trail shows "60% of errors are detection_miss," this should correlate with a larger DetA drop than AssA drop in HOTA. This cross-validation between metric-level HOTA decomposition and AuditTrack's per-decision attribution strengthens the audit framework's validity.

**Limitations:** HOTA decomposes at the metric level. It cannot identify that a specific ID switch at frame 142 was caused by appearance ambiguity rather than motion surprise. AuditTrack provides this per-decision granularity.

---

### Paper 1.5: OC-SORT — Observation-Centric SORT for Robust Multi-Object Tracking

**Citation:** J. Cao, J. Pang, X. Weng, R. Khirodkar, and K. Kitani, "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking," *CVPR*, 2023.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
OC-SORT's primary domain stress is non-linear motion (DanceTrack) and long occlusion (MOT17, MOT20). The paper demonstrates that the standard Kalman filter's constant-velocity assumption causes prediction drift during occlusion, which is a form of implicit domain shift: the tracker was implicitly tuned for smooth, linear motion, but the real domain has non-linear motion.

**Failure patterns identified:**
KF prediction drift during occlusion causes the predicted bounding box to diverge from the actual object position by the time the object reappears. This causes either a missed match (the IoU between prediction and actual detection falls below threshold) or a wrong match (a nearby object's detection has higher IoU with the drifted prediction than the correct detection). AuditTrack classifies these as `motion_surprise` or `prolonged_occlusion`.

**AuditTrack usage:**
AuditTrack's `motion_surprise` failure category operationalizes OC-SORT's core finding. The KF innovation norm (observed position minus predicted position) provides the per-frame signal: when the innovation exceeds 3x the predicted covariance, the motion model has failed. This is directly logged in AuditTrack's audit trail, providing per-track evidence of which sequences and frames suffer from OC-SORT-diagnosable failures.

**Limitations:** OC-SORT addresses one specific failure mode. It does not provide domain metadata or analyze how environmental conditions affect tracking.

---

### Paper 1.6: BoT-SORT — Robust Associations Multi-Pedestrian Tracking

**Citation:** N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust Associations Multi-Pedestrian Tracking," *arXiv:2206.14651*, 2022.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
BoT-SORT adds camera motion compensation (CMC) via sparse optical flow (ECC or ORB-based homography estimation) to address sequences with moving cameras. Moving-camera sequences are a significant domain dimension in MOTChallenge (sequences filmed from panning cameras, vehicles, or handheld devices). Without CMC, all moving-camera sequences suffer from systematic KF prediction error because the camera motion is interpreted as object motion.

**Failure patterns identified:**
Camera motion causes the KF-predicted position of every track to shift in the wrong direction by the global camera displacement. This creates a systematic bias in IoU costs: all tracks become harder to match because their predictions are offset by the camera motion vector. CMC corrects this, but imperfect CMC leaves residual error proportional to parallax (objects at different depths are moved differently by a rotating camera).

**AuditTrack usage:**
AuditTrack logs the CMC correction vector per frame (when using BoT-SORT as the base tracker). Under domain shift to moving-camera sequences, the CMC residual error increases, observable as increased KF innovation norms even after CMC correction. AuditTrack's `motion_surprise` category captures these residual errors.

**Limitations:** Camera motion compensation quality degrades in low-texture scenes (fog, night) where feature matching fails. No systematic analysis of CMC quality under adverse conditions is provided.

---

### Paper 1.7: StrongSORT — Make DeepSORT Great Again

**Citation:** Y. Du, Z. Zhao, Y. Song, Y. Zhao, F. Su, T. Gong, and H. Meng, "StrongSORT: Make DeepSORT Great Again," *IEEE Transactions on Multimedia*, 2023.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
StrongSORT's NSA (Noise Scale Adaptive) Kalman filter explicitly links detection confidence to process noise: when confidence is low, the KF uses higher process noise, making state estimates more uncertain and matching gates wider. This is an implicit domain-adaptation mechanism: in degraded domains where detection confidence drops, the tracker automatically becomes more permissive, partially compensating for the domain shift.

**Failure patterns identified:**
NSA Kalman filter improves robustness under confidence degradation but does not fully compensate for appearance feature degradation. When domain shift reduces both detection confidence AND ReID feature discriminability simultaneously (e.g., nighttime), NSA helps with the confidence dimension but not the appearance dimension. This creates a predictable failure pattern visible in AuditTrack's cost decomposition.

**AuditTrack usage:**
AuditTrack's cost decomposition reveals the NSA effect: the `w_iou` effective weight shifts upward as the `confidence_cost` term increases, automatically reducing reliance on appearance in degraded conditions. This behavior is observable from the audit logs without modifying StrongSORT's code.

**Limitations:** No systematic evaluation of StrongSORT under weather or illumination domain shift. NSA calibration was tuned for pedestrian tracking; calibration may not transfer to novel object categories.

---

### Paper 1.8: SportsMOT — A Large Multi-Object Tracking Dataset in Multiple Sports Scenes

**Citation:** Y. Cui, C. Zeng, et al., "SportsMOT: A Large Multi-Object Tracking Dataset in Multiple Sports Scenes," *ICCV*, 2023.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
SportsMOT covers basketball, volleyball, and football (soccer). Three sports scenes represent three distinct domain conditions: indoor well-lit (basketball, volleyball) vs. outdoor variable-lighting (football), fast burst motion vs. controlled movement, and team uniforms (similar appearance) vs. distinct player numbers. The dataset exposes the generalization gap: trackers tuned for pedestrian MOT fail catastrophically on sports.

**Failure patterns identified:**
Motion-based trackers (ByteTrack, OC-SORT) fail on fast non-linear sports motion. Appearance-based trackers fail on uniform team jerseys. The paper provides aggregate metric analysis but no per-decision failure breakdown. This is an explicit gap that AuditTrack fills.

**AuditTrack usage:**
SportsMOT is an excellent domain-shift testbed where the domain metadata (sport type, indoor/outdoor) is intrinsic to the dataset. AuditTrack would generate distinct failure profiles for each sport type, enabling the cross-domain comparison that the paper calls for but cannot provide with standard metrics.

**Limitations:** Domain metadata is at the sequence level (sport type) only. No frame-level illumination, density, or occlusion annotations.

---

### Paper 1.9: Multi-Object Tracking in the Dark (LTrack)

**Citation:** X. Wang, K. Ma, Q. Liu, Y. Zou, and Y. Zheng, "Multi-Object Tracking in the Dark," *CVPR*, 2024.
**Confidence:** [LIKELY]

**Domain conditions analyzed:**
LTrack addresses low-light tracking explicitly. The LMOT dataset pairs low-light and normal-light video sequences with tracking annotations, enabling direct measurement of performance degradation under illumination domain shift. Standard trackers show MOTA drops of 15–30% from normal to low-light conditions.

**Failure patterns identified:**
Detection recall drops significantly under low light. Remaining detections have lower confidence and noisier bounding boxes. ReID features become less discriminative (dark scenes reduce color and texture information). This creates the combined appearance + confidence degradation pattern that AuditTrack's DOMAIN_SHIFT_COST_ANALYSIS.md predicts: both `C_app` and `C_conf` degrade simultaneously.

**AuditTrack usage:**
The LMOT dataset, if accessible, would provide the clearest empirical validation of AuditTrack's environmental-shift predictions: the audit trail should show `dominant_component` shifting from `appearance` to `iou`, `confidence_drop` and `detection_miss` categories increasing, and mean decision margin decreasing.

**Limitations:** [UNCERTAIN] whether LMOT is publicly accessible without login/payment. The paper provides paired data but the dataset access policy is unclear from training data. Should be verified before committing to use.

---

## Area 2: Domain-Adaptive MOT

---

### Paper 2.1: GeneralTrack — Towards Generalizable Multi-Object Tracking

**Citation:** Z. Qin, L. Wang, S. Zhou, P. Fu, G. Hua, and W. Tang, "Towards Generalizable Multi-Object Tracking," *CVPR*, 2024.
**Confidence:** [LIKELY]

**Domain conditions analyzed:**
GeneralTrack trains a single model on MOT17, MOT20, DanceTrack, BDD100K, and SportsMOT simultaneously, forcing it to generalize across density, appearance similarity, motion pattern, and object category. The key finding: existing trackers are narrowly tuned; the same tracker cannot excel on both DanceTrack (appearance ambiguity, non-linear motion) and BDD100K (category diversity, moving cameras).

**How domain-specific performance is measured:**
HOTA/MOTA/IDF1 per-benchmark reported separately, enabling direct comparison of domain-specific degradation. The paper identifies scenario attributes (object density, motion pattern, appearance similarity) as predictive of which association cue matters most.

**Features used to characterize domain:**
Motion pattern (velocity distribution, direction change rate), appearance similarity (intra-scene cosine distance distribution), and object density (count per frame). These are computed offline from annotations, not from image features at test time.

**AuditTrack usage:**
GeneralTrack's scenario attributes directly map to AuditTrack's domain feature set. However, GeneralTrack computes these attributes from GT annotations; AuditTrack must estimate them from image and detection statistics alone (no GT at test time). This is a key AuditTrack contribution: estimating domain features from observable signals.

**Limitations:** Does not provide per-decision failure attribution; cannot explain why a specific ID switch occurred even in domain-mismatch cases.

---

### Paper 2.2: DAUMOT — Domain Adaptation for Unsupervised Multiple Object Tracking

**Citation:** Y. Xu et al., "DAUMOT: Domain Adaptation for Unsupervised Multiple Object Tracking," INRIA, 2023.
**Confidence:** [LIKELY]

**Domain conditions analyzed:**
DAUMOT performs unsupervised adaptation from MOT17 to MOT20 (and vice versa). The MOT17-to-MOT20 shift involves density increase (from moderate to very dense crowds) and scene-type change. The adversarial alignment handles distributional shift in both detector features and ReID embeddings.

**How domain-specific performance is measured:**
HOTA on source and target domains before and after adaptation. The gap between pre- and post-adaptation HOTA measures the domain gap correction.

**Features used to characterize domain:**
Adversarial training uses domain discriminator networks trained on detector features and ReID embeddings. The domain characterization is implicit (learned by the discriminator) rather than explicit (human-interpretable features).

**AuditTrack usage:**
DAUMOT-adapted models could be wrapped in AuditTrack to verify that the adaptation improves the right cost components. If adaptation reduces `detection_miss` failure rate but not `appearance_ambiguity`, this tells practitioners that DAUMOT's adversarial training addressed the detection gap but not the ReID gap — actionable information not available from HOTA alone.

**Limitations:** Fully supervised/unsupervised adaptation; does not provide test-time domain shift detection or per-decision attribution.

---

### Paper 2.3: DCTrack — Multi-Object Tracking Method Based on Domain Adaptation and Camera Motion Compensation

**Citation:** (Electronics, MDPI, 2025.) "Multi-Object Tracking Method Based on Domain Adaptation-Based Normalization." *Electronics*, 14(11):2238, 2025.
**Confidence:** [LIKELY]

**Domain conditions analyzed:**
DCTrack introduces DA-BIN (Domain Adaptation-based Batch Instance Normalization) that dynamically balances batch and instance normalization through a learnable parameter to improve ReID cross-domain generalization. Also introduces CMC-GP (Camera Motion Compensation on Ground Plane) for moving-camera robustness.

**AuditTrack usage:**
DA-BIN's learnable normalization balance parameter is a per-domain signal: in a new domain, the optimal balance shifts. AuditTrack cannot directly observe DA-BIN parameters, but can observe the downstream effect: improved `appearance_ambiguity` failure rate when DA-BIN is used vs. standard batch normalization.

**Limitations:** Ground-plane CMC assumes a planar scene, limiting applicability.

---

### Paper 2.4: BDD-MOT / BDD100K Tracking — Berkeley DeepDrive MOT Benchmark

**Citation:** F. Yu, H. Chen, X. Wang, W. Xian, Y. Chen, F. Liu, V. Madhavan, and T. Darrell, "BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning," *CVPR*, 2020.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
BDD100K is the richest domain-metadata dataset relevant to AuditTrack. It contains 100,000 driving videos with explicit metadata for: (1) weather (clear, overcast, rainy, snowy, foggy), (2) time of day (daytime, dawn/dusk, nighttime), (3) scene (city street, highway, tunnel, residential, parking). The MOT subset (BDD-MOT) includes tracking annotations for pedestrians and vehicles across all these domain conditions.

**How domain-specific performance is measured:**
Standard evaluation reports aggregate metrics. However, the metadata enables stratified evaluation: compute HOTA separately for "clear/daytime" vs. "foggy/nighttime" subsets. This is a standard analysis in the autonomous driving literature but has not been applied systematically to the SORT-family trackers AuditTrack covers.

**AuditTrack usage:**
BDD100K with its domain metadata is the primary dataset for AuditTrack's domain-conditioned failure analysis. The experimental plan:
1. Run AuditTrack on BDD-MOT sequences stratified by weather and time-of-day
2. Compare failure category distributions across strata
3. Validate against AuditTrack's DOMAIN_SHIFT_COST_ANALYSIS.md predictions (fog/night -> appearance_ambiguity and detection_miss increase)
4. Compute domain features from image (blur, brightness, density) and verify correlation with failure category shifts

**Limitations:** BDD100K tracking annotations require registration but are accessible for research purposes [LIKELY]. The tracking subset has fewer sequences than the full dataset. Some categories (pedestrian, vehicle) are well-covered but others (cyclists, motorcycles) have fewer annotations.

---

### Paper 2.5: UniTrack — Do Different Tracking Tasks Require Different Appearance Models?

**Citation:** Z. Wang et al., "Do Different Tracking Tasks Require Different Appearance Models?" *NeurIPS*, 2021.
**Confidence:** [CONFIDENT]

**Domain conditions analyzed:**
UniTrack tests a single appearance model across five tracking tasks (SOT, MOT, VOS, MOTS, pose tracking) spanning diverse domains. Key finding: self-supervised representations (MoCo) transfer better across tasks and domains than supervised representations trained on narrow datasets.

**AuditTrack usage:**
UniTrack's cross-domain appearance quality analysis informs AuditTrack's appearance cost interpretation: when the underlying appearance model is a self-supervised universal representation, the `C_app` term is more stable across domains. When it is a domain-specific ReID model, `C_app` degrades predictably under domain shift. AuditTrack's audit trail reveals which scenario applies without access to ground truth.

**Limitations:** Task-level generalization; does not address environmental domain shift (weather, illumination).

---

## Area 3: Image Quality and Scene Context Features for Tracking

This area covers methods that could provide domain feature extraction for AuditTrack's domain-awareness layer.

---

### Paper 3.1: Blur Detection via Laplacian Variance

**Citation:** J. Pech-Pacheco, G. Cristobal, J. Chamorro-Martinez, and J. Fernandez-Valdivia, "Diatom Autofocusing in Brightfield Microscopy: A Comparative Study," *ICPR*, 2000. (Foundational; widely cited for the Laplacian variance blur metric.)
**Confidence:** [CONFIDENT — method is standard; exact citation details UNCERTAIN]

**What it covers:**
The Laplacian variance of an image (or a region of interest) is the simplest and most widely used blur detection metric. A high-pass filter (Laplacian) is applied to the image, and the variance of the filtered output is computed. Blurry images have low variance (few high-frequency components); sharp images have high variance.

**Tracking relevance:**
Blur reduces ReID feature quality. A per-frame or per-crop Laplacian variance estimate provides a cheap proxy for ReID feature reliability. When the Laplacian variance of a detection crop falls below a threshold (indicating motion blur or defocus), the `C_app` term becomes unreliable.

**AuditTrack usage:**
Compute Laplacian variance per detection crop as a domain feature. Correlate with `C_app` discriminability across sequences. If Laplacian variance predicts ReID quality, it can serve as a runtime signal for dynamic appearance weight reduction (a simple domain-aware weighting strategy).

**Limitations:** Laplacian variance is sensitive to image content (a sharp low-contrast image can have low variance). More robust metrics (BRISQUE, NIQE) are discussed below.

---

### Paper 3.2: BRISQUE — Blind/Referenceless Image Spatial Quality Evaluator

**Citation:** A. Mittal, A. Moorthy, and A. Bovik, "No-Reference Image Quality Assessment in the Spatial Domain," *IEEE Transactions on Image Processing*, 2012.
**Confidence:** [CONFIDENT]

**What it covers:**
BRISQUE models the statistics of locally normalized luminance coefficients using a multivariate Gaussian distribution. Deviations from the natural image statistics model (captured by mean subtracting coefficients) indicate distortion. A support vector regression is trained to predict perceptual quality from these statistical features.

**Tracking relevance:**
BRISQUE provides a more principled image quality estimate than Laplacian variance because it captures multiple distortion types (blur, compression artifacts, noise). A per-frame BRISQUE score can serve as an environmental quality feature for AuditTrack.

**AuditTrack usage:**
BRISQUE is computationally inexpensive (feature computation ~5ms/frame). Per-frame BRISQUE scores can be included as a domain metadata annotation for AuditTrack sequences. High BRISQUE scores (low quality) should correlate with increased `detection_miss` and `appearance_ambiguity` failure categories.

**Limitations:** BRISQUE is calibrated on natural images; calibration may drift for surveillance or driving videos. The SVM requires a pre-trained model. BRISQUE is a global image quality metric; it does not produce per-object quality estimates.

---

### Paper 3.3: NIQE — Natural Image Quality Evaluator

**Citation:** A. Mittal, R. Soundararajan, and A. Bovik, "Making a 'Completely Blind' Image Quality Analyzer," *IEEE Signal Processing Letters*, 2013.
**Confidence:** [CONFIDENT]

**What it covers:**
NIQE extends BRISQUE's statistical approach to be completely blind (no training data required beyond natural image statistics). It fits a multivariate Gaussian to the NSS (Natural Scene Statistics) model on the image patches and measures the distance from this model to a pre-learned "pristine" statistics model.

**Tracking relevance:**
NIQE does not require any distortion-specific training data, making it more deployable across novel domains. It provides a single quality score that correlates with perceived image quality across fog, blur, and noise distortions.

**AuditTrack usage:**
NIQE is preferred over BRISQUE when the target domain is not well-represented in BRISQUE's training set. For deployment across diverse environments (indoor, outdoor, day, night), NIQE provides more consistent quality estimates.

**Limitations:** NIQE may be less accurate than BRISQUE for specific distortion types where BRISQUE's training data is representative.

---

### Paper 3.4: Low-Light Detection and Illumination Estimation

**Citation (method):** A. Gijsenij and T. Gevers, "Color Constancy Using Natural Image Statistics and Scene Semantics," *IEEE TPAMI*, 2011. [UNCERTAIN — specific paper; method is well-established]
**Confidence on method:** [CONFIDENT]; **on specific citation:** [UNCERTAIN]

**What it covers:**
Illumination estimation from image statistics. Practical proxy metrics for tracking:
- **Mean luminance**: average pixel brightness in the Y channel (YCbCr space). Thresholds for nighttime detection (<50/255 mean luminance), dusk/dawn (50-100), daytime (>100).
- **Histogram-based contrast**: ratio of pixels in the top decile vs. bottom decile of the luminance histogram.
- **Weber contrast**: local contrast between a region and its surround, relevant for foreground/background separation.

**Tracking relevance:**
Mean luminance is a direct proxy for nighttime domain detection. Under low luminance, detection confidence distributions shift downward (detectors calibrated for daytime). AuditTrack can compute mean frame luminance as a lightweight domain feature requiring no model.

**AuditTrack usage:**
Compute per-frame mean luminance as a domain feature. Bin sequences into daytime/dawn-dusk/nighttime categories. Analyze failure category distributions per bin to validate the prediction that nighttime increases `appearance_ambiguity` and `detection_miss`.

**Limitations:** Mean luminance confounds nighttime with indoor dark scenes. More sophisticated illumination models are needed for precise discrimination.

---

### Paper 3.5: Weather Classification and Fog/Rain Detection from Images

**Citation:** Z. Li, J. Zheng, and R. Poh, "Nighttime Haze Detection and Removal Using Glow and Multiple Exposure Imagery," *CVPR*, 2015. [UNCERTAIN — specific paper]
**Confidence on method category:** [CONFIDENT]; **on specific citation:** [UNCERTAIN]

**What it covers:**
Weather proxy features computable without a trained classifier:
- **Dark channel prior (He et al., CVPR 2009):** [CONFIDENT] The dark channel of an image (minimum pixel value across color channels in a local patch) is near zero for clear images and elevated for foggy/hazy images (the haze transmittance maps to elevated dark channel values). A mean dark channel value > threshold indicates fog presence.
- **Rain streaks:** Rain streaks appear as high-frequency oriented patterns. A simple Gabor filter bank or variance-of-high-pass response in specific orientations detects streak presence.
- **Nighttime indicator:** Combined luminance + fog via dark channel applied to night images.

**Tracking relevance:**
Fog reduces contrast and texture, degrading ReID features. Rain streaks introduce motion blur-like artifacts and false high-frequency responses that confuse feature extractors.

**AuditTrack usage:**
Dark channel mean is computable in ~2ms/frame with no model. It can serve as a fog proxy feature in AuditTrack's domain feature vector. Elevated dark channel should correlate with increased `appearance_ambiguity` failure rate.

**Limitations:** The dark channel prior is less reliable under nighttime conditions (dark objects have naturally low dark channel values, confounding the fog signal). Fog/rain proxy computation adds pipeline complexity; should be optional in AuditTrack's domain feature extraction module.

---

### Paper 3.6: Optical Flow for Camera Motion and Object Motion Estimation

**Citation (primary):** B. Lucas and T. Kanade, "An Iterative Image Registration Technique with an Application to Stereo Vision," *IJCAI*, 1981. Modern: G. Farneback, "Two-Frame Motion Estimation Based on Polynomial Expansion," *SCCV*, 2003.
**Confidence:** [CONFIDENT — Lucas-Kanade is a foundational paper; Farneback is also well-established]

**What it covers:**
Sparse optical flow (Lucas-Kanade) tracks feature points between consecutive frames. Dense optical flow (Farneback) computes motion vectors for every pixel. For domain feature extraction:
- **Global motion magnitude**: mean optical flow magnitude across the frame, indicating camera motion or scene motion velocity.
- **Camera motion direction**: dominant flow direction indicates camera panning/tilting.
- **Object motion variability**: flow magnitude variance distinguishes moving-camera scenes (uniform flow) from scenes with independently moving objects (high variance flow after camera motion subtraction).

**Tracking relevance:**
High global motion magnitude under moving-camera conditions indicates that Kalman filter predictions will drift without CMC. High object motion variability indicates non-linear motion (dancing, sports) where the constant-velocity KF assumption fails. Both are directly relevant to the `motion_surprise` failure category.

**AuditTrack usage:**
Sparse optical flow (20-50 feature points) is fast (~3ms/frame, as already used in BoT-SORT's CMC computation). AuditTrack can reuse the CMC optical flow estimate to compute global motion magnitude as a domain feature. High global motion magnitude → predict elevated `motion_surprise` failures.

**Limitations:** Optical flow computation adds ~3-5ms/frame overhead. In scenes with low texture or high illumination variation (night, fog), feature tracking degrades, reducing optical flow reliability.

---

### Paper 3.7: Crowd Density Estimation

**Citation:** Y. Zhang, D. Zhou, S. Chen, S. Gao, and Y. Ma, "Single-Image Crowd Counting via Multi-Column Convolutional Neural Network," *CVPR*, 2016.
**Confidence:** [CONFIDENT]

**What it covers:**
Multi-column CNN (MCNN) for crowd density map estimation from single images. The network predicts a density map whose integral equals the person count. For tracking, the key quantity is objects per unit area, which determines the IoU ambiguity level.

**Tracking relevance:**
Object count per frame is the primary density metric for tracking. More precisely, average nearest-neighbor distance between detected bounding box centers captures the spatial density relevant to IoU-based matching ambiguity.

**AuditTrack usage:**
AuditTrack already logs `num_detections` and `num_tracks` per frame. Mean nearest-neighbor distance between detections is computable from AuditTrack's frame-level detection list in O(N log N) with a KD-tree. This is a native, free domain feature requiring no additional model. High density (small nearest-neighbor distance) should correlate with elevated `appearance_ambiguity`, `double_detection`, and `track_crossing` failure categories.

**Limitations:** Learned crowd density models (MCNN and successors) are calibrated for specific viewpoints and object types (overhead crowd counting). For driving scenes or sports, the naive detection count is more appropriate than a learned density map.

---

### Paper 3.8: Occlusion Detection and Modeling

**Citation (IoU-based occlusion):** Standard method in MOT literature, e.g., explicit in N. Wojke, A. Bewley, and D. Paschke, "Simple Online and Realtime Tracking with a Deep Association Metric," *ICIP*, 2017.
**Confidence:** [CONFIDENT — method; specific citation for occlusion modeling is UNCERTAIN]

**What it covers:**
Occlusion estimation methods for tracking:
- **Pairwise IoU occlusion**: for each pair of detected bounding boxes, compute IoU. High pairwise IoU (>0.3) indicates potential mutual occlusion.
- **Track prediction gap**: number of consecutive frames a track has not received a detection match, indicating it is occluded or has left the scene.
- **Visibility estimation**: object detection models can predict visibility/occlusion scores as a side output (some KITTI-trained detectors provide this).

**Tracking relevance:**
Occlusion is the most commonly cited cause of tracking failures in the MOT literature. AuditTrack's `prolonged_occlusion` failure category is directly triggered by track prediction gap length. Pairwise IoU provides a per-frame occlusion rate estimate as a domain feature.

**AuditTrack usage:**
AuditTrack already tracks `time_since_update` per track (the consecutive unmatched frame count). Pairwise IoU between detections is trivially computable from the detection list. Mean pairwise IoU per frame serves as a real-time occlusion level estimate and a domain feature for stratified analysis.

**Limitations:** Pairwise IoU between bounding boxes overestimates occlusion when objects are of very different sizes (a large bbox overlapping a small one may not indicate mutual occlusion). Ground-truth visibility labels (available in KITTI, [LIKELY] in some BDD100K sequences) provide better ground truth for occlusion modeling.

---

## Area 4: Parameter Sensitivity Analysis for SORT-Family Trackers

---

### Paper 4.1: ByteTrack Ablation Studies

**Citation:** Y. Zhang et al., "ByteTrack: Multi-Object Tracking by Associating Every Detection Box," *ECCV*, 2022.
**Confidence:** [CONFIDENT]

**Parameters analyzed:**
The ByteTrack paper includes ablation studies over the high-confidence threshold (Stage 1 threshold, varied from 0.3 to 0.7), the low-confidence threshold (Stage 2 threshold), and the effect of disabling Stage 2 entirely. Key finding: Stage 2 (recovering low-confidence detections) contributes ~2-4 HOTA points on MOT17 and ~3-5 HOTA points on MOT20. The high-confidence threshold interacts with the detector's calibration; optimal values differ per detector.

**AuditTrack relevance:**
AuditTrack's `confidence_drop` failure category directly captures failures at the Stage 1/Stage 2 boundary. Parameter sensitivity predictions:
- Increasing Stage 1 threshold → more detections sent to Stage 2 → `confidence_drop` count increases, `detection_miss` count increases
- Decreasing Stage 1 threshold → detections that should be Stage 2 are processed in Stage 1 → `appearance_ambiguity` increases (Stage 1 uses both IoU and appearance, Stage 2 uses IoU only; high w_app in Stage 1 on low-confidence detections causes appearance-driven mismatch)
These predictions are from AuditTrack's PARAMETER_TO_FAILURE_ANALYSIS.md and are empirically testable.

---

### Paper 4.2: OC-SORT Ablation Studies

**Citation:** J. Cao et al., "OC-SORT," *CVPR*, 2023.
**Confidence:** [CONFIDENT]

**Parameters analyzed:**
OC-SORT ablates the velocity direction consistency weight (the "OCM momentum term"), the maximum age, and the observation-centric re-update (OCR) correction interval. Key finding: the velocity consistency term provides ~1-2 HOTA improvement on DanceTrack. OCR is critical for sequences with long occlusions.

**AuditTrack relevance:**
AuditTrack's `motion_surprise` category captures the case where OCM would have helped but was not triggered (e.g., wrong velocity direction was accepted because the gate was too wide). The max_age parameter ablation maps directly to AuditTrack's PARAMETER_TO_FAILURE_ANALYSIS.md Section 4: increasing max_age reduces `prolonged_occlusion` failures but increases ghost-track-caused `appearance_ambiguity` failures.

---

### Paper 4.3: BoT-SORT and StrongSORT Ablations on Association Weights

**Citation (BoT-SORT):** N. Aharon et al., arXiv:2206.14651, 2022.
**Citation (StrongSORT):** Y. Du et al., *IEEE Trans. Multimedia*, 2023.
**Confidence:** [CONFIDENT]

**Parameters analyzed:**
BoT-SORT ablates the IoU/appearance weight alpha (IoU-only vs. combined), the camera motion compensation method (ECC vs. sparse flow vs. no CMC). StrongSORT ablates the NSA noise scaling factor, the EMA appearance update rate, and the GSI post-processing step.

**Key findings:**
- Combined IoU + appearance outperforms either alone on MOT17 (moderate density, clear conditions).
- Appearance-only becomes harmful on DanceTrack (identical appearances) — confirming the AuditTrack prediction that `appearance_ambiguity` increases when w_app is high in low-discriminability scenes.
- CMC provides ~1-3 HOTA improvement on sequences with significant camera motion.
- NSA Kalman filter provides ~0.5-1 HOTA improvement on sequences with low-confidence detections.

**AuditTrack relevance:**
These ablations validate AuditTrack's cost component predictions. The appearance weight finding is a direct empirical confirmation of AuditTrack's PARAMETER_TO_FAILURE_ANALYSIS.md Section 3: increasing w_app hurts when ReID quality is low (DanceTrack scene condition). AuditTrack's audit trail makes this visible at the per-decision level.

---

### Paper 4.4: Domain-Specific Parameter Tuning Literature

**Citation (adaptive threshold):** [UNCERTAIN — specific paper]
**Confidence on existence:** [LIKELY]

**Status:** The literature on domain-specific threshold adaptation for SORT-family trackers is sparse. Several empirical observations exist:
- Optimal IoU threshold varies from 0.2-0.3 in dense scenes to 0.4-0.5 in sparse scenes (observed across ByteTrack, OC-SORT ablations on different datasets).
- Optimal confidence threshold varies with detector calibration and scene illumination.
- No published paper systematically derives domain-specific optimal parameters for SORT-family trackers as a primary contribution.

**AuditTrack contribution:**
AuditTrack's PARAMETER_TO_FAILURE_ANALYSIS.md provides the first systematic theoretical analysis of how threshold changes alter failure mode distributions. The empirical validation (sweeping tau_match and tau_conf per dataset) is a primary AuditTrack experiment. This is an open gap in the literature — no prior work provides the per-failure-category view of parameter sensitivity.

**Risk:** If a paper on adaptive thresholds for SORT-family tracking is published between 2024-2026, AuditTrack's parameter sensitivity analysis may have a direct competitor. Monitoring arXiv for "adaptive threshold MOT" is recommended.

---

### Paper 4.5: Hybrid-SORT Adaptive Weighting

**Citation:** M. Yang, G. Han, C. Yan, X. Zhang, and Y. Lu, "Hybrid-SORT: Weak Cues Matter for Online Multi-Object Tracking," *AAAI*, 2024.
**Confidence:** [LIKELY]

**Parameters analyzed:**
Hybrid-SORT introduces height-modulated IoU (HM-IoU) and confidence-weighted appearance. The height modulation adapts the IoU cost by object height (scale), compensating for the fact that nearby objects in perspective projection appear at different scales. Ablation shows HM-IoU provides ~1-2 HOTA improvement over standard IoU on DanceTrack.

**AuditTrack relevance:**
Hybrid-SORT's "weak cues" (height, confidence) are additional cost components that AuditTrack can incorporate. AuditTrack's `C_conf` term captures the confidence weak cue. Height ratio as an additional cost term (detecting scale mismatches) is a straightforward extension of AuditTrack's CostDecomposition record.

---

## Area 5: Relevant Datasets with Domain Metadata

---

### Dataset 5.1: MOT17

**Citation:** A. Milan, L. Leal-Taixe, I. Reid, S. Roth, and K. Schindler, "MOT16: A Benchmark for Multi-Object Tracking," *arXiv:1603.00831*, 2016. (MOT17 is an extended version with three detector variants per sequence.)
**Confidence:** [CONFIDENT]

| Property | Details |
|----------|---------|
| **Availability** | Publicly accessible at motchallenge.net — free registration required [LIKELY] |
| **GT format** | CVAT/MOTChallenge CSV format: frame, id, x, y, w, h, conf, class, visibility |
| **Domain metadata available** | Sequence-level: camera type (static/moving), viewpoint (eye-level/overhead), location (indoor/outdoor/outdoor-crowded) |
| **Weather labels** | None |
| **Time-of-day labels** | None |
| **Density variation** | Moderate — 2 to ~50 objects per frame across sequences |
| **Occlusion variation** | Visibility score per annotation (0-1 scale) — ground-truth occlusion level available |
| **Legal access** | Research use; standard MOTChallenge terms — not behind commercial paywall |
| **AuditTrack use** | Primary clean-domain baseline. Visibility scores enable per-frame occlusion level computation. Static/moving camera label enables CMC evaluation. |
| **Key limitation** | No environmental variation (all sequences are clear/daylight or indoor lit). |

---

### Dataset 5.2: MOT20

**Citation:** P. Dendorfer et al., "MOT20: A Benchmark for Multi Object Tracking in Crowded Scenes," *arXiv:2003.09003*, 2020.
**Confidence:** [CONFIDENT]

| Property | Details |
|----------|---------|
| **Availability** | Publicly accessible at motchallenge.net |
| **GT format** | Same as MOT17 CSV format |
| **Domain metadata available** | Crowded urban scenes only — density is extremely high (up to 246 simultaneous tracks) |
| **Weather labels** | None |
| **Time-of-day labels** | None |
| **Density variation** | High and relatively uniform across sequences (designed as dense-scene benchmark) |
| **Occlusion variation** | High — visibility scores available per annotation |
| **Legal access** | Research use; standard MOTChallenge terms |
| **AuditTrack use** | Extreme density condition testbed. Comparing MOT17 vs. MOT20 failure profiles validates AuditTrack's density shift predictions. |
| **Key limitation** | No environmental metadata; limited to dense urban pedestrian tracking. |

---

### Dataset 5.3: DanceTrack

**Citation:** P. Sun et al., "DanceTrack," *CVPR*, 2022.
**Confidence:** [CONFIDENT]

| Property | Details |
|----------|---------|
| **Availability** | Publicly accessible — [LIKELY] available via GitHub/Google Drive without institutional login |
| **GT format** | MOTChallenge CSV format |
| **Domain metadata available** | All sequences share uniform-appearance + non-linear motion conditions; no explicit metadata fields |
| **Weather labels** | N/A (all indoor) |
| **Time-of-day labels** | N/A (all controlled lighting) |
| **Density variation** | Low-to-moderate — dance groups, not crowd density |
| **Occlusion variation** | Present due to dance formations; no per-annotation visibility score [UNCERTAIN] |
| **Legal access** | Research use; public dataset |
| **AuditTrack use** | Appearance-degradation domain condition. Appearance ambiguity is at maximum here by design. |
| **Key limitation** | No environmental, weather, or illumination variation. Only appearance + motion domain stressors. |

---

### Dataset 5.4: BDD100K Tracking (BDD-MOT)

**Citation:** F. Yu et al., "BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning," *CVPR*, 2020.
**Confidence:** [CONFIDENT]

| Property | Details |
|----------|---------|
| **Availability** | bdd-data.berkeley.edu — requires registration and agreement to terms of use [CONFIDENT] |
| **GT format** | JSON format with class, bbox, track_id, attributes per frame |
| **Domain metadata available** | RICH: weather (clear, overcast, rainy, snowy, foggy, partly cloudy), time_of_day (daytime, dawn/dusk, nighttime), scene (city street, highway, residential, parking, tunnel), timeofday |
| **Weather labels** | Yes — per-video weather label |
| **Time-of-day labels** | Yes — per-video time_of_day label |
| **Density variation** | Moderate — city street sequences have higher density than highway |
| **Occlusion variation** | Present; [UNCERTAIN] whether per-annotation visibility scores are provided |
| **Legal access** | Academic research use; requires account registration. Not commercially restricted. Accessible [LIKELY] for this project. |
| **AuditTrack use** | PRIMARY dataset for domain-conditioned failure analysis. Stratified analysis by weather and time_of_day conditions will validate AuditTrack's environmental shift predictions. |
| **Key limitation** | Tracking annotations cover pedestrian and vehicle classes only; not all video clips in BDD100K have tracking annotations. MOT subset is smaller than full BDD100K. |

---

### Dataset 5.5: KITTI Tracking

**Citation:** A. Geiger, P. Lenz, and R. Urtasun, "Are We Ready for Autonomous Driving? The KITTI Vision Benchmark Suite," *CVPR*, 2012.
**Confidence:** [CONFIDENT]

| Property | Details |
|----------|---------|
| **Availability** | www.cvlibs.net/datasets/kitti/ — free registration required |
| **GT format** | Per-frame per-object text files with class, 2D/3D bbox, occlusion, truncation level |
| **Domain metadata available** | Occlusion level (0=not occluded, 1=partly occluded, 2=largely occluded, 3=unknown) per annotation — extremely useful for AuditTrack occlusion analysis |
| **Weather labels** | None explicitly — all sequences are clear/overcast outdoor |
| **Time-of-day labels** | None — all daytime |
| **Density variation** | Moderate — urban driving, typically 5-30 objects per frame |
| **Occlusion variation** | Excellent — per-annotation occlusion level is ground-truth, enabling direct correlation with `prolonged_occlusion` failure category |
| **Legal access** | Research use; standard KITTI terms — widely used academic benchmark |
| **AuditTrack use** | Ground-truth occlusion levels provide a unique validation signal: AuditTrack's `prolonged_occlusion` failure attribution should correlate with sequences where GT occlusion levels are high. |
| **Key limitation** | No weather or environmental variation. Only vehicles and pedestrians. 3D annotations not directly useful for 2D tracking without projection. |

---

### Dataset 5.6: SportsMOT

**Citation:** Y. Cui et al., "SportsMOT: A Large Multi-Object Tracking Dataset in Multiple Sports Scenes," *ICCV*, 2023.
**Confidence:** [CONFIDENT]

| Property | Details |
|----------|---------|
| **Availability** | [LIKELY] publicly available via GitHub repository |
| **GT format** | MOTChallenge CSV format |
| **Domain metadata available** | Sport type (basketball, volleyball, football) is de-facto domain metadata; indoor/outdoor distinction |
| **Weather labels** | N/A (mostly indoor; outdoor football has variable lighting but no explicit labels) |
| **Time-of-day labels** | None |
| **Density variation** | Moderate — team sports (5-10+ players per frame per team) |
| **Occlusion variation** | Present; [UNCERTAIN] whether visibility scores are provided |
| **Legal access** | Research use; public dataset |
| **AuditTrack use** | Cross-sport domain shift analysis. Each sport type represents a different motion pattern domain. |
| **Key limitation** | Limited domain metadata; sport type is the only explicit domain label. |

---

### Dataset 5.7: CroHD — Cross-scene Head Detection and Tracking

**Citation:** V. Ristani, F. Solera, R. Zou, R. Cucchiara, and C. Tomasi, [UNCERTAIN — exact CroHD citation] approximately 2021-2022.
**Confidence on dataset existence:** [LIKELY]; **on citation:** [UNCERTAIN]

| Property | Details |
|----------|---------|
| **Availability** | [UNCERTAIN] — verify before use |
| **GT format** | [UNCERTAIN] — likely MOTChallenge compatible |
| **Domain metadata available** | Crowd density variation across sequences (head tracking at varying densities) |
| **AuditTrack use** | Extreme density conditions for head tracking. |
| **Key limitation** | Head tracking (partial-body) rather than full-body pedestrian tracking; domain features may not transfer. |

**Recommendation:** CroHD is lower priority than BDD100K, MOT17/20, and DanceTrack for AuditTrack's experiments. Include only if density-gradient analysis requires an extreme-density head tracking dataset.

---

### Dataset 5.8: LMOT — Low-light MOT Dataset

**Citation:** X. Wang et al., "Multi-Object Tracking in the Dark," *CVPR*, 2024.
**Confidence on dataset:** [LIKELY]; **on accessibility:** [UNCERTAIN]

| Property | Details |
|----------|---------|
| **Availability** | [UNCERTAIN] — verify accessibility before committing to experiments |
| **GT format** | [LIKELY] MOTChallenge compatible |
| **Domain metadata available** | Paired low-light/normal-light sequences — explicit illumination condition label |
| **AuditTrack use** | Direct empirical test of illumination domain shift predictions. |
| **Key limitation** | Accessibility unclear. If not accessible, BDD100K nighttime sequences serve as a substitute. |

---

## Area 6: XAI for Tracking and Domain-Aware Explanation

---

### Paper 6.1: TIDE — A General Toolbox for Identifying Object Detection Errors

**Citation:** D. Bolya, S. Foley, J. Hays, and J. Hoffman, "TIDE: A General Toolbox for Identifying Object Detection Errors," *ECCV*, 2020.
**Confidence:** [CONFIDENT]

**What it covers:**
TIDE decomposes detection mAP loss into six error types: classification, localization, both, duplicate, background, and missed. Each error type gets an additive contribution to total mAP loss. Applied to COCO and LVIS detectors.

**Can it be extended to domain-conditioned analysis?**
Yes, trivially. TIDE operates on detection output files. If sequences are stratified by domain condition (e.g., "foggy" vs. "clear"), TIDE can be run separately on each stratum to produce domain-conditioned error profiles. However, this would still be at the detection level, not at the tracking association level. AuditTrack extends TIDE's philosophy to association errors and adds the domain stratification layer.

**AuditTrack usage:**
TIDE is the closest methodological precedent for AuditTrack's failure attribution. The design principle (additive decomposition of error contributions) is directly borrowed. AuditTrack's 11-category tracking taxonomy is the tracking-domain counterpart of TIDE's 6-category detection taxonomy. Citing TIDE as the direct methodological predecessor is essential.

**Limitations:** Detection only. Cannot attribute ID switches or track losses to root causes. No built-in domain-conditioning mechanism (the stratification must be done externally).

---

### Paper 6.2: Grad-CAM and Gradient-Based Explanations for Detection

**Citation:** R. R. Selvaraju, M. Cogswell, A. Das, R. Vedantam, D. Parikh, and D. Batra, "Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization," *ICCV*, 2017.
**Confidence:** [CONFIDENT]

**What it covers:**
Gradient-weighted Class Activation Maps produce spatial heatmaps indicating which image regions influenced a CNN's classification decision. Extended to detection via derivative methods applied to the detection head.

**Domain-aware explanation capability:**
Grad-CAM can be applied to the same image under different domain conditions (clean vs. foggy) to visualize how the network's attention changes. This provides qualitative domain-awareness at the detection level, but not at the association level.

**AuditTrack usage:**
Grad-CAM cannot explain association decisions. It explains detection. AuditTrack's cost decomposition is the association-level analogue: which cost component drove the matching decision. The two are complementary (Grad-CAM explains the input to the cost; AuditTrack explains how the cost was used for matching).

**Limitations:** Post-hoc approximation. Not faithful by construction. Cannot explain why detection D was matched to track T (only why D was detected at a location).

---

### Paper 6.3: SHAP for Feature Attribution Under Distribution Shift

**Citation:** S. M. Lundberg and S.-I. Lee, "A Unified Approach to Interpreting Model Predictions," *NeurIPS*, 2017.
**Confidence:** [CONFIDENT]

**Domain-aware explanation capability:**
SHAP values can be computed separately on in-distribution and out-of-distribution data to measure how feature importance shifts under domain change. If appearance features (C_app) contribute high positive SHAP value on MOT17 but near-zero or negative SHAP value on DanceTrack, this validates AuditTrack's prediction that appearance becomes unreliable under appearance-domain shift.

**AuditTrack usage:**
AuditTrack's cost decomposition is SHAP-analogous for the assignment problem: the cost component contributions are the "feature attributions" for the matching decision. Unlike SHAP, AuditTrack's decomposition is exact (not a perturbation-based approximation) because the cost function is a linear combination of components. The Shapley value for each cost term is exactly its weighted contribution.

**Limitations:** SHAP requires a scalar prediction to explain. The Hungarian assignment produces a structured output (matching), not a scalar. Direct SHAP application to the tracker is not possible without reducing to a scalar (e.g., per-pair assignment probability or total cost).

---

### Paper 6.4: Concept Bottleneck Models — Structural Faithfulness for Classification

**Citation:** P. W. Koh, T. Nguyen, Y. S. Tang, S. Mussmann, E. Pierson, B. Kim, and P. Liang, "Concept Bottleneck Models," *ICML*, 2020.
**Confidence:** [CONFIDENT]

**Domain-aware explanation capability:**
Concept Bottleneck Models (CBM) provide explanations through concept-level intermediate representations. Under domain shift, the concept activation patterns change in interpretable ways: "concept: night" becomes active for nighttime inputs, modifying the final prediction through its effect on downstream concept weights. This provides structurally faithful domain-aware explanations for classification.

**AuditTrack connection:**
AuditTrack's cost components (C_iou, C_app, C_conf) are the tracking analogue of concepts in CBM. They ARE the computation, not a post-hoc overlay. Under domain shift, the effective utility of each "concept" changes (C_app becomes less discriminative under appearance shift), and AuditTrack's audit trail directly records this change. The parallel is exact: CBM's concepts explain classification; AuditTrack's cost components explain association.

**Limitations:** CBM requires concept annotations for training. AuditTrack's cost components are native to the tracker (no annotation required), making AuditTrack's approach simpler and more immediately applicable.

---

### Paper 6.5: DomainBed — In Search of Lost Domain Generalization

**Citation:** I. Gulrajani and D. Lopez-Paz, "In Search of Lost Domain Generalization," *ICLR*, 2021.
**Confidence:** [CONFIDENT]

**Domain-aware explanation capability:**
DomainBed is primarily a methodological evaluation paper showing that ERM is competitive with specialized DG algorithms. Its contribution to domain-aware explanation is methodological: it establishes that fair experimental conditions (same architecture, hyperparameter budget, model selection criterion) are essential for detecting genuine domain generalization effects.

**AuditTrack usage:**
DomainBed's methodological lessons apply to AuditTrack's domain-conditioned experiments: the failure category distributions must be computed under fair conditions (same detector, same tracker parameters, different domain condition only). Varying multiple experimental factors simultaneously would prevent attribution of failure shifts to the domain condition.

**Limitations:** Classification-only. The "ERM is competitive" finding does not directly apply to tracking, where the association pipeline has domain-specific failure modes that simple ERM cannot address.

---

### Paper 6.6: Domino — Discovering Systematic Errors with Cross-Modal Embeddings

**Citation:** S. Eyuboglu, M. Varma, K. Saab, J.-B. Delbrouck, C. Lee-Messer, J. Dunnmon, J. Zou, and C. Re, "Domino: Discovering Systematic Errors with Cross-Modal Embeddings," *ICLR*, 2023.
**Confidence:** [CONFIDENT]

**Domain-aware explanation capability:**
Domino uses CLIP embeddings to cluster failure cases into semantically coherent groups, automatically discovering "domain slices" where the model fails. If applied to tracking, it might discover that ID switches cluster around "nighttime crowd scenes" or "similar-appearance dancer groups." However, Domino discovers slices from output errors, not from internal cost structure.

**AuditTrack usage:**
Domino represents the learned alternative to AuditTrack's rule-based approach. AuditTrack's advantage: its failure categories are mechanistically grounded (directly derived from cost component values), not discovered from semantic clustering. Domino's advantage: it can discover novel failure slices that were not anticipated in the taxonomy. The two approaches are complementary for a complete failure analysis pipeline.

**Limitations:** Not designed for temporal/sequential data. Requires CLIP inference overhead. Cannot attribute failures to specific tracker pipeline components.

---

### Paper 6.7: ClarityTrack — Explicit Environment-Specific Cost Matching

**Citation:** ClarityTrack, "ClarityTrack for Multi Object Tracking via Hierarchical Association and Environment Specific Cost Matching," *Scientific Reports*, 2024/2025.
**Confidence:** [LIKELY]

**Domain-aware explanation capability:**
ClarityTrack is the most directly relevant prior work for domain-aware tracking explanation. It explicitly conditions association parameters on detected environmental characteristics. This provides environment-level transparency: different environments use different matching parameters. However, it does not provide per-decision cost decomposition or failure attribution.

**AuditTrack usage:**
ClarityTrack validates the importance of environment-aware tracking. AuditTrack extends this in two ways: (1) it provides per-decision rather than environment-level attribution, and (2) it is tracker-agnostic (works with any SORT-family tracker without modification). ClarityTrack must be cited as the closest prior work and clearly differentiated.

**Key differentiation:**
- ClarityTrack: environment-level parameter switching; single custom tracker; no faithfulness evaluation
- AuditTrack: per-decision cost decomposition; tracker-agnostic via adapter layer; quantitative faithfulness evaluation

**Limitations:** Limited evaluation of interpretability claims. Rule-based switching may not generalize to novel environments. Not publicly available as a general toolkit [UNCERTAIN].

---

### Paper 6.8: TIDE Extended to Domain-Conditioned Detection Error Analysis

**Citation (TIDE):** D. Bolya et al., *ECCV*, 2020.
**Confidence on this extension:** [CONFIDENT that no published extension exists; UNCERTAIN about specific domain-conditioned TIDE applications in gray literature]

**Status:**
No published paper explicitly extends TIDE to domain-conditioned detection error analysis as of training data cutoff (August 2025). However, applying TIDE separately to domain strata is straightforward and likely done in practice without being a published contribution.

**AuditTrack opportunity:**
AuditTrack can position its domain-conditioned failure attribution as filling the gap between TIDE (detection error decomposition, no domain conditioning) and full domain-adaptive tracking systems. The explicit domain stratification of AuditTrack's failure attribution report is a novel contribution: no prior tool provides per-domain failure category distributions for tracking association errors.

---

## Summary Tables

### Table 1: Domain Features with Literature Support

| Domain Feature | Computation Method | Literature Support | Reliability | AuditTrack Use |
|---------------|-------------------|-------------------|-------------|----------------|
| Object density | Detection count per frame; mean NN distance | MOTChallenge, MOT20 density analysis | [CONFIDENT] | Stratify failure categories by density bin |
| Pairwise IoU (occlusion proxy) | Pairwise IoU between detected boxes | DeepSORT, KITTI GT occlusion | [CONFIDENT] | Proxy for `prolonged_occlusion` and `appearance_ambiguity` elevation |
| Track prediction gap (occlusion) | `time_since_update` per track | OC-SORT, SORT family | [CONFIDENT] | Native to AuditTrack; directly logged |
| Mean frame luminance | Y-channel mean | LTrack, BDD100K nighttime | [CONFIDENT] | Nighttime domain detection |
| Laplacian variance (blur) | Laplacian filter variance per crop | Pech-Pacheco et al. | [CONFIDENT] | ReID feature reliability proxy |
| BRISQUE score | NSS statistics + SVM | Mittal et al. TIPS 2012 | [CONFIDENT] | Image quality domain feature |
| Dark channel mean (fog proxy) | Min filter over color channels | He et al. CVPR 2009 | [CONFIDENT] | Fog domain detection |
| Optical flow magnitude | Sparse Lucas-Kanade | Lucas-Kanade 1981, BoT-SORT | [CONFIDENT] | Camera motion domain feature |
| Weather label | From dataset metadata | BDD100K, KITTI | [CONFIDENT] | Ground-truth domain stratification |
| Time-of-day label | From dataset metadata | BDD100K | [CONFIDENT] | Ground-truth domain stratification |
| Appearance discriminability | Mean intra-frame cosine distance variance | GeneralTrack, DanceTrack analysis | [LIKELY] | Detects appearance-ambiguity domain |
| Motion linearity | KF innovation norm history | OC-SORT, SORT family | [CONFIDENT] | Detects non-linear motion domain |

---

### Table 2: Datasets with Domain Metadata Availability

| Dataset | Weather | Time-of-Day | Density | Occlusion | Scene Type | Legal Access | Primary Use |
|---------|---------|-------------|---------|-----------|------------|--------------|-------------|
| MOT17 | No | No | Low-Moderate | Yes (visibility) | Yes (category) | Research — register | Clean baseline |
| MOT20 | No | No | High | Yes (visibility) | Urban | Research — register | Dense domain |
| DanceTrack | No | No | Low | No [UNCERTAIN] | Indoor | Public [LIKELY] | Appearance-ambiguity domain |
| BDD100K-MOT | **YES** | **YES** | Moderate | [UNCERTAIN] | **YES** | Research — register | PRIMARY env. analysis |
| KITTI | No | No | Moderate | **YES (GT)** | Outdoor driving | Research — register | Occlusion validation |
| SportsMOT | No | No | Moderate | [UNCERTAIN] | Sport-specific | Public [LIKELY] | Motion-domain shift |
| CroHD | No | No | Very High | [UNCERTAIN] | Crowd scenes | [UNCERTAIN] | Extreme density |
| LMOT | No | **YES** | Moderate | [UNCERTAIN] | Indoor/outdoor | [UNCERTAIN] | Illumination shift |
| MOTSynth | Partial (synthetic) | Partial | Variable | [LIKELY] | Synthetic urban | Public [LIKELY] | Synthetic pre-training |

**Legend:** YES = explicitly labeled; No = not available; [UNCERTAIN] = verify before use.

**Recommendation for AuditTrack experiments:**
- Priority 1 (required): MOT17, DanceTrack, BDD100K-MOT
- Priority 2 (add if accessible): KITTI, MOT20, SportsMOT
- Priority 3 (investigate): LMOT, CroHD

---

### Table 3: Open Questions Where Literature Is Insufficient

The following questions are not answered by existing literature and require AuditTrack's own experiments:

**Q1: How do SORT-family failure category distributions change across BDD100K domain strata (weather x time-of-day)?**
- Literature gap: No paper reports per-domain failure attribution for SORT-family trackers on BDD100K.
- Required experiment: Run AuditTrack on BDD100K-MOT; stratify failure reports by `weather` and `timeofday` metadata; compute failure category distributions per stratum.

**Q2: Do image quality features (Laplacian variance, BRISQUE, dark channel) reliably predict failure category shifts?**
- Literature gap: No paper correlates image quality metrics with tracking failure mode distributions.
- Required experiment: Compute image quality features per sequence; compute Spearman correlation with `appearance_ambiguity` and `detection_miss` failure fractions.

**Q3: What is the optimal parameter configuration (tau_match, tau_conf, w_app, max_age) for each domain condition?**
- Literature gap: Scattered ablations in individual tracker papers; no unified domain-parametric analysis.
- Required experiment: Parameter sweep (tau_match x tau_conf x w_app x domain) on MOT17 + DanceTrack + BDD100K; report HOTA and failure category distributions per condition.

**Q4: Does decision margin (gap between best and second-best assignment cost) predict downstream ID switch probability?**
- Literature gap: No prior paper computes or evaluates decision margin as an association confidence proxy.
- Required experiment: For each matched pair in AuditTrack's audit log, record decision margin and ground-truth outcome (correct/incorrect match). Compute AUC of margin as a predictor of correct association.

**Q5: How does the dominant cost component shift under environmental domain shift (fog vs. nighttime vs. rain)?**
- Literature gap: AuditTrack's DOMAIN_SHIFT_COST_ANALYSIS.md provides theoretical predictions but no empirical validation.
- Required experiment: Run AuditTrack on BDD100K sequences stratified by weather; compute dominant_component distribution per stratum; validate against theoretical predictions.

**Q6: Do different SORT-family trackers have domain-specific failure mode signatures, or do all trackers fail in the same way under the same domain conditions?**
- Literature gap: Cross-tracker failure comparison under controlled domain conditions has never been published.
- Required experiment: Run AuditTrack with multiple tracker adapters (SORT, ByteTrack, BoT-SORT, StrongSORT) on the same domain-stratified sequences; compare failure category distributions to identify tracker-specific vs. domain-invariant failure patterns.

**Q7: Is ClarityTrack's environment-specific parameter switching recoverable by AuditTrack's post-hoc audit without modifying the tracker?**
- Literature gap: ClarityTrack's environment detection mechanism is embedded in the tracker; AuditTrack provides an external audit.
- Required experiment: Run AuditTrack on sequences that ClarityTrack targets; verify that AuditTrack's domain features correctly identify the environment class that ClarityTrack would detect.

---

## Bibliographic Summary for AuditTrack Paper

The following papers are cited in this review and should be verified for inclusion in the AuditTrack LaTeX paper:

**Core tracking benchmarks and metrics:**
1. Milan et al., MOT16/17, arXiv 2016 [CONFIDENT]
2. Dendorfer et al., MOT20, arXiv 2020 [CONFIDENT]
3. Sun et al., DanceTrack, CVPR 2022 [CONFIDENT]
4. Luiten et al., HOTA, IJCV 2021 [CONFIDENT]
5. Luiten et al., TrackEval toolkit, 2020 [CONFIDENT]

**SORT-family trackers:**
6. Bewley et al., SORT, ICIP 2016 [CONFIDENT]
7. Wojke et al., DeepSORT, ICIP 2017 [CONFIDENT]
8. Zhang et al., ByteTrack, ECCV 2022 [CONFIDENT]
9. Cao et al., OC-SORT, CVPR 2023 [CONFIDENT]
10. Aharon et al., BoT-SORT, arXiv 2022 [CONFIDENT]
11. Du et al., StrongSORT, TMM 2023 [CONFIDENT]
12. Yang et al., Hybrid-SORT, AAAI 2024 [LIKELY]

**Domain generalization:**
13. Yu et al., BDD100K, CVPR 2020 [CONFIDENT]
14. Geiger et al., KITTI, CVPR 2012 [CONFIDENT]
15. Cui et al., SportsMOT, ICCV 2023 [CONFIDENT]
16. Wang et al., LTrack/LMOT, CVPR 2024 [LIKELY]
17. Qin et al., GeneralTrack, CVPR 2024 [LIKELY]
18. Xu et al., DAUMOT, INRIA 2023 [LIKELY]
19. Gulrajani & Lopez-Paz, DomainBed, ICLR 2021 [CONFIDENT]

**Image quality features:**
20. Mittal et al., BRISQUE, TIPS 2012 [CONFIDENT]
21. Mittal et al., NIQE, SPL 2013 [CONFIDENT]
22. He et al., Dark Channel Prior, CVPR 2009 [CONFIDENT]
23. Lucas & Kanade, optical flow, IJCAI 1981 [CONFIDENT]

**Failure analysis and XAI:**
24. Bolya et al., TIDE, ECCV 2020 [CONFIDENT]
25. Selvaraju et al., Grad-CAM, ICCV 2017 [CONFIDENT]
26. Lundberg & Lee, SHAP, NeurIPS 2017 [CONFIDENT]
27. Koh et al., Concept Bottleneck Models, ICML 2020 [CONFIDENT]
28. Eyuboglu et al., Domino, ICLR 2023 [CONFIDENT]
29. ClarityTrack, Scientific Reports 2024/2025 [LIKELY]
30. Dendorfer et al., MOTChallenge IJCV 2021 [CONFIDENT]

---

*End of Domain-Aware Literature Review. Prepared 2026-04-27. All claims marked with confidence level; [UNCERTAIN] claims require verification before use in the AuditTrack paper.*
