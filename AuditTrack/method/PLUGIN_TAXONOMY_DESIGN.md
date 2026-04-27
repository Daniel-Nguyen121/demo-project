# AuditTrack Plugin Taxonomy Design

**Document type:** Method design — plugin taxonomy for Phase 2 Advanced Research and Refactor Sprint
**Date:** 2026-04-25
**Parent documents:** AUDITTRACK_FRAMEWORK_DESIGN.md, AUDIT_ABSTRACTION_LAYER.md, TRACKER_ADAPTER_INTERFACE.md, WEIGHTING_POLICY.md, WEIGHTING_FORMULAS.md

---

## 1. Overview

### 1.1 What Is a Plugin?

In the AuditTrack framework, a **plugin** is a self-contained algorithmic module that a SORT-family tracker employs during the data-association pipeline. Plugins are distinguished from the base SORT loop — which consists of Kalman prediction, cost matrix construction, Hungarian assignment, and track lifecycle management — in that they represent optional or tracker-specific extensions that modify, augment, or gate the association decision.

The term "plugin" is used here as an analytical abstraction for the purposes of audit design; it does not necessarily correspond to a separately compiled software component in any base tracker implementation. A plugin may be:

- A distinct cost term added to the cost matrix (e.g., an appearance embedding distance computed by a ReID model)
- A transformation applied to inputs before the cost matrix is computed (e.g., camera motion compensation applied to track bounding boxes)
- A filtering or gating mechanism that restricts which (track, detection) pairs are considered (e.g., Mahalanobis distance gating)
- A structural modification to the association loop itself (e.g., cascade matching that orders the Hungarian assignments by track age)
- A modification to a component of the Kalman filter's statistical model (e.g., noise-scale-adaptive covariance adaptation)
- A management strategy for the feature store attached to each track (e.g., an exponential-moving-average feature gallery)

The critical design question for auditability is not merely whether a plugin exists in a tracker, but whether its effect on the association decision is observable, quantifiable, and attributable to a scalar cost contribution at the decision boundary. This determines each plugin's **explanation tier**.

### 1.2 Why Taxonomy Matters for Auditability

AuditTrack's core claim is that it provides **structurally faithful cost decomposition**: the audit log reflects the actual costs the tracker computed, not approximations or surrogates thereof. This faithfulness guarantee holds trivially for cost components that are scalar matrices directly readable from the tracker's internal state. However, many plugins affect association decisions in ways that are not directly expressed as a cost matrix entry — they modify inputs, gate candidates, structure the search order, or adapt internal parameters. Such plugins challenge the faithfulness guarantee in different ways, and the appropriate audit strategy differs accordingly.

Without a formal taxonomy, an audit implementation risks one of two failure modes:

1. **Over-claiming:** attributing explanation authority to a plugin whose effect on the decision is only approximated, not read faithfully
2. **Under-representing:** omitting a plugin entirely from the audit log because it does not produce a scalar cost, even though its effect on the decision is significant and documentable as metadata

A formal taxonomy solves both problems by assigning each plugin to one of four explanation tiers, each with a precisely defined audit strategy. The taxonomy also serves as a specification contract between the plugin designer (the tracker author) and the audit framework implementer (AuditTrack), clarifying exactly what the framework can and cannot commit to for each plugin type.

### 1.3 Scope: SORT-Family Only

This taxonomy is defined exclusively for the seven validated SORT-family trackers: SORT, DeepSORT, ByteTrack, OC-SORT, BoT-SORT, StrongSORT, and Deep OC-SORT. The scope restriction is intentional and principled.

SORT-family trackers share a structural property that enables AuditTrack's core contribution: they construct an explicit cost matrix as a weighted linear combination of per-component cost matrices, which is then passed to a combinatorial solver (Hungarian algorithm or greedy assignment). This linearity and separability is what makes per-component cost decomposition possible without approximation. End-to-end trackers (MOTR, TrackFormer, etc.) replace the explicit cost matrix with learned attention weights or regression outputs, which are not linearly separable and would require post-hoc approximation methods outside AuditTrack's design philosophy.

The ten plugin categories defined in this document cover all algorithmic extensions observed across the seven validated trackers. Extensions to non-SORT-family trackers, if pursued in future work, would require defining additional plugin categories or reclassifying existing ones, as documented in Section 8.

---

## 2. Explanation Tier Framework

### 2.1 Tier Definitions

The explanation tier of a plugin characterizes the relationship between that plugin's computational effect and the scalar cost value that AuditTrack reads at the association decision boundary. Four tiers are defined, ordered from highest to lowest explanation fidelity.

**Tier 1 (Native):** The plugin produces a scalar cost matrix that is directly readable at the association decision boundary and enters the combined cost matrix as an explicit, separately-labeled term. The audit engine reads this matrix directly. The explanation is structurally faithful: the reported cost is exactly the cost the tracker used. No approximation, proxy, or surrogate is required.

**Tier 2 (Stage-aware):** The plugin operates at a specific, identifiable stage of a multi-stage association loop. The cost is not a single scalar matrix across all decisions; it is accessible and interpretable separately per stage. The audit engine must maintain stage identity when reading costs, but within each stage, the reading is still direct and faithful.

**Tier 3 (Proxy):** The plugin's effect on the association decision is not expressed as a directly readable scalar cost, but it can be approximately decomposed through observable differences between the plugin's inputs and outputs (e.g., comparing the IoU computed with vs. without the plugin's input transformation). The explanation is an approximation, not a direct reading, but it is computable from quantities that are fully observable. The audit log must explicitly tag Tier 3 fields as proxy-derived rather than natively read.

**Tier 4 (Surrogate):** The plugin operates at a level that is opaque at the per-pair cost matrix. Its effect on the association decision cannot be directly observed or approximately decomposed from the tracker's accessible state without external modeling. Attribution must use post-hoc behavioral analysis comparing outcomes with and without the plugin, or comparing across trackers with and without the plugin. Tier 4 explanations are behavioral rather than structural.

### 2.2 Tier Criteria

The tier assignment process applies the following criteria in order:

**Criterion 1 (Direct cost accessibility):** Does the plugin produce a named, separately-labeled cost matrix that enters the combined cost as a linear term? If YES → Tier 1 or Tier 2. If NO → proceed to Criterion 2.

**Criterion 2 (Stage identity):** Does the plugin operate only within a specific stage of a multi-stage association loop, with the stage boundary explicitly available? If the plugin produces a cost matrix but only within one stage, and if stage identity is accessible → Tier 2.

**Criterion 3 (Observable proxy):** Can the plugin's effect be approximated by comparing observable quantities (bounding boxes, cost values, filter states) before and after the plugin's operation, without requiring external modeling? If YES → Tier 3.

**Criterion 4 (Behavioral attribution only):** If none of the above criteria are met, the plugin's audit contribution is limited to behavioral metadata: the fact that it was active, its configuration parameters, and observed differences in tracking outcomes attributable to it via ablation or cross-tracker comparison → Tier 4.

### 2.3 Tier Assignment Process

For each plugin encountered in a tracker adapter implementation, the adapter developer applies the four criteria in sequence and assigns the lowest tier number for which the criterion is satisfied (Tier 1 is the most informative assignment). The tier is then documented in the adapter's compliance record and the audit log schema for that plugin's fields is determined accordingly:

- Tier 1 fields: labeled as `cost_component` — these enter the CostDecomposition record and affect the dominant-component analysis
- Tier 2 fields: labeled as `cost_component_stage_N` — these enter the CostDecomposition record for stage N
- Tier 3 fields: labeled as `proxy_component` — these enter the CostDecomposition record with an explicit `proxy: true` flag; they do NOT affect the primary dominant-component analysis but are available for secondary diagnostic queries
- Tier 4 fields: labeled as `metadata` — these are logged alongside the CostDecomposition record but do not enter cost computation or dominant-component analysis; they inform failure attribution via behavioral comparisons

---

## 3. Plugin Taxonomy (10 Categories)

### Plugin 1: IoU/Distance

**Definition:** Spatial overlap or spatial distance cost between the Kalman-predicted bounding box of a track and the observed bounding box of a detection. This is the foundational cost component present in all SORT-family trackers. The standard formulation uses the Intersection-over-Union (IoU) distance `c_iou(i, j) = 1 - IoU(bbox_track_i, bbox_det_j)`, where higher values indicate less spatial overlap and thus higher association cost.

**Algorithm:**
Given predicted bounding box `b_i = (x1_i, y1_i, x2_i, y2_i)` for track `i` and detected bounding box `d_j = (x1_j, y1_j, x2_j, y2_j)` for detection `j`:

```
intersection_area = max(0, min(x2_i, x2_j) - max(x1_i, x1_j))
                  * max(0, min(y2_i, y2_j) - max(y1_i, y1_j))
union_area = area(b_i) + area(d_j) - intersection_area
IoU(i, j) = intersection_area / union_area
c_iou(i, j) = 1 - IoU(i, j)
```

Values range from 0 (perfect overlap) to 1 (no overlap). A maximum threshold (typically 0.7 for `c_iou`, i.e., IoU < 0.3) is applied to gate assignments.

**Cost contribution:** Scalar `c_iou(i, j)` for every (track, detection) pair in the cost matrix. This value enters the combined cost directly and is the most universally available cost signal across all seven trackers. In IoU-only trackers (SORT, ByteTrack, OC-SORT), it is the sole cost component and receives an effective weight of 1.000 after capability-aware renormalization.

**Explanation tier:** Tier 1 — Native
**Tier rationale:** The IoU distance matrix is explicitly computed and stored as a named array in every SORT-family tracker's cost matrix computation step. It is directly readable by the adapter without any approximation. It enters the combined cost as a linear term with a declared weight. All criteria for Tier 1 are satisfied.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Sole cost component | Yes — `iou_matrix` in `Sort.update()` | 1D cost, no other components |
| DeepSORT | Gating input + secondary cost | Yes — `iou_cost` in `Tracker._match()` | May be used as gate rather than primary cost depending on lambda_ |
| ByteTrack | Sole cost component, both stages | Yes — `iou_distance()` per stage | Separate matrices for Stage 1 and Stage 2 |
| OC-SORT | Sole cost component (with momentum modification) | Yes — `iou_batch()` on momentum-adjusted bboxes | Momentum modifies inputs, not the IoU formula itself |
| BoT-SORT | Primary cost, fused with appearance | Yes — `iou_distance()` on CMC-adjusted bboxes | CMC modifies inputs |
| StrongSORT | Primary cost, fused with appearance | Yes — `iou_cost` on ECC-aligned bboxes | ECC modifies inputs |
| Deep OC-SORT | Primary cost, fused with appearance | Yes — `iou_batch()` on OCM-adjusted bboxes | OCM modifies inputs |

**Audit implications:** AuditTrack reads the IoU cost matrix directly from every tracker adapter. The value logged in the `cost_component["iou"]` field of CostDecomposition is the exact value the tracker used in the assignment. The `proxy` flag is false. For trackers where IoU inputs are pre-processed by CMC, ECC, or OCM (see Plugins 4, 5), the IoU cost value already reflects that pre-processing; the raw KF-predicted IoU is optionally available as a separate proxy field for diagnostic comparison.

**Weighting policy:** The base weight for IoU is `w_iou = 0.50`. After capability-aware masking and renormalization, the effective weight `w_iou^T` is 1.000 for IoU-only trackers (SORT, OC-SORT, ByteTrack) and 0.588 for trackers with IoU and appearance (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT). The normalization formula is `w_iou^T = 0.50 / Z_T` where `Z_T = sum_{k in S_T} w_k`.

---

### Plugin 2: Appearance/ReID

**Definition:** Embedding-based similarity cost between the appearance feature vector of a track and the appearance feature vector of a detection. Appearance features are extracted by a ReID (re-identification) model and summarized per track as either a gallery (list of recent embeddings) or an exponential moving average. The cost is typically the minimum cosine distance between the detection's feature vector and any embedding in the track's feature store.

**Algorithm:**
Given track feature store `F_i = {f_i^1, ..., f_i^K}` (K stored embeddings) and detection feature vector `e_j`:

```
cosine_distance(a, b) = 1 - (a · b) / (|a| * |b|)
c_appearance(i, j) = min_{k=1..K} cosine_distance(f_i^k, e_j)
```

For EMA-based stores (StrongSORT), the track maintains a single vector `f_i = alpha * f_i_prev + (1 - alpha) * f_i_new` and the distance is computed against this single vector. Values range from 0 (identical appearance) to 2 (maximally dissimilar; in practice bounded by ~0.8–1.0 for negative pairs).

**Cost contribution:** Scalar `c_appearance(i, j)` for every (track, detection) pair in trackers that have an active ReID model. For trackers using cascade matching (DeepSORT, StrongSORT), this cost is computed per cascade round but the same formula applies within each round.

**Explanation tier:** Tier 1 — Native
**Tier rationale:** The appearance cost matrix is computed by a separate, named method in every tracker that uses ReID (e.g., `nn_matching.NearestNeighborDistanceMetric.distance()` in DeepSORT, `matching.embedding_distance()` in BoT-SORT). The matrix is a directly readable named array. It enters the combined cost as a linear term with a declared weight. All Tier 1 criteria are satisfied. The fact that appearance features are extracted by an external neural network does not affect the tier of the cost matrix itself — AuditTrack reads the distance matrix, not the feature extractor.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | No appearance model |
| DeepSORT | Primary cost; cosine dist with gallery | Yes — `metric.distance()` | Gallery-based minimum; Mahalanobis gate applied first |
| ByteTrack | Not used | N/A | No appearance model |
| OC-SORT | Not used | N/A | No appearance model |
| BoT-SORT | Secondary cost; cosine dist with EMA | Yes — `embedding_distance()` | Fused with IoU in Stage 1 only |
| StrongSORT | Secondary cost; stronger ReID embeddings | Yes — `metric.distance()` | BNNeck features; EMA feature store |
| Deep OC-SORT | Secondary cost; learned appearance distance | Yes — computed jointly with tracker | Jointly trained with tracking objective |

**Audit implications:** AuditTrack reads the appearance distance matrix directly from the adapter. The `cost_component["appearance"]` field in CostDecomposition contains this value. For trackers that do not have appearance (SORT, ByteTrack, OC-SORT), this field is `null` and the component is excluded from the active component set `S_T`. The absence is logged explicitly so that downstream failure attribution can flag `appearance_ambiguity` as "not attributable for this tracker."

**Weighting policy:** The base weight is `w_appearance = 0.35`. Effective weight `w_appearance^T = 0.412` for all four appearance-capable trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), derived as `0.35 / 0.85` where `Z_T = 0.85`. For trackers without appearance, `w_appearance^T = 0` and the component is masked from the cost computation.

---

### Plugin 3: Kalman Motion

**Definition:** The Kalman filter (KF) state prediction that produces the track's prior bounding box estimate for the current frame before any observation update. This prediction is the basis for the IoU cost computation (Plugin 1). While all seven trackers use a Kalman filter internally, this plugin captures the prediction step's output as an auditable signal — specifically, the predicted mean state and covariance — rather than a separate cost term.

**Algorithm:**
Following Bewley et al. (2016), the state vector `x = [u, v, s, r, du, dv, ds]^T` where `(u, v)` is the center, `s` is the scale, and `r` is the aspect ratio. The prediction step applies the constant-velocity model:

```
x_pred = F * x_prev
P_pred = F * P_prev * F^T + Q
```

where `F` is the state transition matrix, `P` is the covariance matrix, and `Q` is the process noise covariance. The predicted bounding box `b_pred` is derived from `x_pred` and used to compute IoU with detections.

**Cost contribution:** The Kalman motion plugin does not produce a separate cost matrix entry. Its contribution is indirect: it determines the predicted bounding box `b_pred` that is used as one operand of the IoU computation. The IoU cost value (Plugin 1) encodes the motion prediction quality implicitly. Optionally, the Kalman innovation `z = d_j - H * x_pred` (measurement minus prediction) and the Mahalanobis distance `(z^T * S^{-1} * z)` where `S = H * P_pred * H^T + R` are logged as metadata for motion surprise detection in failure attribution.

**Explanation tier:** Tier 3 — Proxy
**Tier rationale:** The Kalman prediction does not produce its own named cost matrix. Its effect is embedded in the IoU cost (Plugin 1) — a higher motion prediction error leads to a worse IoU score. The prediction quality can be approximately quantified by the Kalman innovation norm or the Mahalanobis distance, both of which are observable quantities. However, these are proxies for the motion prediction contribution, not direct cost matrix reads. The adapter computes them from the KF state and logs them with `proxy: true`. The `motion_surprise` failure attribution category (innovation norm > 3x innovation covariance) uses this proxy.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Standard KF, constant velocity | Yes — `kf.x`, `kf.P` on `KalmanBoxTracker` | Baseline formulation |
| DeepSORT | Standard KF + Mahalanobis gating | Yes — `kf.predict()` returns mean, covariance | Innovation available post-update |
| ByteTrack | Standard KF | Yes — `kalman_filter.predict()` on `STrack` | Same as SORT |
| OC-SORT | Standard KF + observation-centric override | Yes — `kf.x`, `kf.P` | OCM overrides KF prediction for lost tracks |
| BoT-SORT | Standard KF + CMC pre-correction | Yes — `kalman_filter.predict()` | CMC applied after KF prediction |
| StrongSORT | NSA Kalman (noise-scale-adaptive) | Yes — adapted `R` matrix per frame | NSA modifies `R` before each predict/update cycle |
| Deep OC-SORT | Standard KF + OCM override | Yes — `kf.x`, `kf.P` | Same OCM pattern as OC-SORT |

**Audit implications:** AuditTrack logs the Kalman state fields (`predicted_bbox`, `covariance`, `innovation`, `innovation_covariance`) in the Track schema as metadata. These fields are used by the failure attribution engine to detect `motion_surprise` events. The `innovation_norm / sqrt(trace(S))` ratio is computed and logged as `proxy_component["motion_prediction_error"]` in the CostDecomposition record with `proxy: true`. This is explicitly not a cost component and does not enter the capability-aware weighting formula.

**Weighting policy:** Kalman motion is not assigned a base weight in the `{iou: 0.50, appearance: 0.35, confidence: 0.15}` vector because it does not contribute a separate cost matrix entry. Its influence is accounted for through the IoU cost (Plugin 1). This design decision maintains consistency: if Kalman quality were given a separate weight, it would double-count the IoU cost. The proxy field `motion_prediction_error` is available for diagnostic queries but does not enter `w_k^T = w_k * 1[k in S_T] / Z_T`.

---

### Plugin 4: Camera Motion Compensation (CMC)

**Definition:** Camera motion compensation (CMC) corrects track bounding box predictions for camera ego-motion before the IoU cost is computed. Camera motion — panning, tilting, zooming — causes all objects to shift in the image frame even when they have not moved in the world frame. Without correction, the Kalman prediction for a stationary object can be significantly wrong, inflating the IoU cost and causing false dissociations. CMC estimates the frame-to-frame homography or affine transform and applies it to predicted track bounding boxes. BoT-SORT uses ECC (enhanced correlation coefficient) or sparse optical flow; StrongSORT uses ECC.

**Algorithm:**
Given frame-to-frame affine transform `H` (2×3 matrix) estimated from image content by ECC or sparse optical flow:

```
[b_x_corrected, b_y_corrected]^T = H[:, :2] * [b_x, b_y]^T + H[:, 2]
```

The corrected bounding box `b_corrected` is then used in place of the raw KF prediction when computing `c_iou`. The IoU cost (Plugin 1) is computed against the CMC-corrected box, not the raw KF-predicted box.

**Cost contribution:** CMC does not produce a separate cost matrix. It modifies the inputs to the IoU cost computation. The IoU cost value (Plugin 1) after CMC reflects both motion prediction quality and camera motion correction quality combined. The proxy contribution of CMC can be approximately quantified by comparing `c_iou(kf_predicted_bbox, detection)` vs. `c_iou(cmc_corrected_bbox, detection)` — the delta represents the IoU benefit attributable to CMC.

**Explanation tier:** Tier 3 — Proxy
**Tier rationale:** CMC modifies the inputs to the IoU computation rather than adding a separate cost term. The IoU matrix read by the adapter already incorporates the CMC correction; the raw KF-predicted IoU (without CMC) is not stored by default in either BoT-SORT or StrongSORT. The CMC effect can be computed as a proxy by recalculating IoU from the unadjusted KF bounding boxes, which are also accessible from the adapter. The delta `c_iou(kf) - c_iou(cmc)` is a proxy measure of CMC's contribution. The CMC transform matrix `H` is directly readable and logged as metadata.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | No CMC |
| DeepSORT | Not used | N/A | No CMC |
| ByteTrack | Not used | N/A | No CMC |
| OC-SORT | Not used | N/A | No CMC |
| BoT-SORT | ECC or sparse optical flow | Yes — `gmc.apply()` returns 2×3 affine matrix | Applied to track bboxes before IoU |
| StrongSORT | ECC only | Yes — camera alignment matrix | Same mechanism as BoT-SORT |
| Deep OC-SORT | Not used | N/A | No CMC (uses OCM instead for motion robustness) |

**Audit implications:** AuditTrack logs the CMC transform matrix in `metadata["cmc_matrix"]` (2×3 float array) and the CMC method in `metadata["cmc_method"]` (string: `"ecc"` or `"sparseOptFlow"`). The adapter also computes and logs the raw KF-predicted IoU (before CMC) as `proxy_component["iou_no_cmc"]` and the final CMC-corrected IoU as the standard `cost_component["iou"]`. The proxy delta `iou_no_cmc - iou` represents the IoU improvement attributable to CMC. When CMC compensation is large (delta > 0.1), this is flagged in the audit log as a `camera_motion_event`.

**Weighting policy:** CMC is not assigned a base weight. Its effect is embedded in the IoU cost (Plugin 1). The `proxy_component["iou_no_cmc"]` field is logged with `proxy: true` and does not participate in the capability-aware masking formula. This maintains the invariant that the CMC contribution is analyzed as an input transformation rather than an independent cost dimension.

---

### Plugin 5: Observation-Centric Correction

**Definition:** Observation-centric correction encompasses two related mechanisms introduced by OC-SORT (Cao et al., CVPR 2023) and extended in Deep OC-SORT: Observation-Centric Momentum (OCM) and Observation-Centric Recovery (OCR). Standard SORT uses the Kalman filter prediction as the track's state estimate, which can drift significantly when a track is occluded and receives no observations. OCM replaces the pure Kalman prediction with a momentum-adjusted estimate that incorporates the direction of recent observations, keeping the track's predicted position closer to its last observed location. OCR uses the last confirmed observation (rather than the Kalman prediction) as the basis for re-matching after occlusion.

**Algorithm:**
Let `o_{t-1}` be the last observed bounding box at time `t-1` and `p_t` be the Kalman prediction at time `t`. OC-SORT constructs a virtual trajectory that interpolates between the last observation and the Kalman prediction, weighted by elapsed time since last observation:

```
b_adjusted = (1 - delta) * o_{t-1} + delta * p_t
delta = time_since_last_observation / max_lost_age
```

For re-matching (OCR), the adjusted box `b_adjusted` is used in the IoU computation in place of the raw KF prediction. This makes the IoU cost sensitive to where the object was last seen, not where the Kalman filter predicts it might be after a lost period.

**Cost contribution:** Like CMC, OCM/OCR modifies the inputs to the IoU cost computation rather than producing a separate cost matrix entry. The IoU cost value (Plugin 1) reflects the OCM-adjusted bounding box position. The proxy contribution of OCM can be quantified by comparing `c_iou(kf_predicted, detection)` vs. `c_iou(ocm_adjusted, detection)`.

**Explanation tier:** Tier 3 — Proxy
**Tier rationale:** OCM/OCR modifies track bounding boxes before IoU computation, following the same pattern as CMC (Plugin 4). The modified IoU is directly readable; the raw KF-predicted IoU and the OCM-adjusted IoU can both be computed from accessible state variables (`kf.x`, `last_observation`, `time_since_update`). The delta between them approximates the OCM contribution. The proxy is computable without any external modeling, satisfying Tier 3 criteria.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | Standard KF only |
| DeepSORT | Not used | N/A | Standard KF only |
| ByteTrack | Not used | N/A | Standard KF only |
| OC-SORT | OCM + OCR | Yes — `last_observation`, `speed_direction` per `KalmanBoxTracker` | Virtual trajectory requires observation history |
| BoT-SORT | Not used | N/A | Uses CMC instead |
| StrongSORT | Not used | N/A | Uses ECC instead |
| Deep OC-SORT | OCM + OCR + learned appearance | Yes — same mechanism as OC-SORT | OCM combined with appearance model |

**Audit implications:** AuditTrack logs the OCM adjustment delta per track as `proxy_component["ocm_adjustment"]`, computed as the Euclidean distance between the raw KF-predicted center and the OCM-adjusted center in normalized image coordinates. The IoU improvement `c_iou(kf) - c_iou(ocm)` is logged as `proxy_component["ocm_iou_delta"]`. The `last_observation` bounding box and `time_since_update` count are logged in the Track metadata. When `time_since_update > 0` (i.e., the track is in a recovery phase), the OCR flag `metadata["using_ocr"] = true` is set in the audit record.

**Weighting policy:** OCM/OCR is not assigned a base weight in the capability-aware masking formula. Its effect is embedded in the IoU cost (Plugin 1) and logged as proxy fields. The `proxy_component["ocm_iou_delta"]` field does not enter `w_k^T = w_k * 1[k in S_T] / Z_T`. This is consistent with the treatment of CMC: both are input transformations that improve IoU measurement quality, not independent cost dimensions.

---

### Plugin 6: Confidence Gating

**Definition:** Confidence gating uses detection confidence scores to partition detections into high-confidence and low-confidence pools before association. Detections below a primary threshold `thresh_high` are excluded from the first association stage and handled separately in a second stage. This stratification prevents low-quality detections from corrupting the primary association step while still allowing them to match existing lost tracks in a subsequent stage.

**Algorithm:**
ByteTrack (Zhang et al., ECCV 2022) defines two thresholds:
```
high_conf_dets = {j : conf_j >= track_thresh}
low_conf_dets  = {j : det_thresh <= conf_j < track_thresh}
rejected_dets  = {j : conf_j < det_thresh}
```

Stage 1 matches confirmed and lost tracks against `high_conf_dets` using IoU cost. Stage 2 matches remaining confirmed tracks (unmatched from Stage 1) against `low_conf_dets` using IoU cost. BoT-SORT uses the same two-stage structure.

**Cost contribution:** Confidence gating does not produce a cost matrix entry for confidence itself; rather, it determines which (track, detection) pairs appear in each stage's cost matrix. A detection's confidence score affects which stage it participates in but not the IoU or appearance cost values within that stage. In this respect, confidence acts as a structural parameter of the association loop rather than a cost component.

**Explanation tier:** Tier 2 — Stage-aware
**Tier rationale:** Confidence gating operates by routing detections to specific association stages. Its effect is observable as a stage membership label for each detection. For any detection in Stage 2 (low-confidence), AuditTrack can attribute a potential failure to `confidence_drop`: the detection had the potential to match a track but was processed in the weaker, lower-priority Stage 2 association rather than Stage 1. This attribution is precise and non-approximate — it reads the stage membership directly. The cost within each stage remains Tier 1 (IoU). Confidence gating modifies the structure of the association loop, making it Tier 2 at the structural level.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | Single-stage only |
| DeepSORT | Not used | N/A | Single-stage cascade only |
| ByteTrack | Primary mechanism — defines Stage 1/2 split | Yes — `track_thresh`, `det_thresh` parameters; det-to-stage assignment in `update()` | Core ByteTrack contribution |
| OC-SORT | Not used | N/A | Single-stage only |
| BoT-SORT | Same two-stage structure as ByteTrack | Yes — Stage 1: high-conf + appearance; Stage 2: IoU-only with low-conf | Stage metadata accessible |
| StrongSORT | Not used as separate stages | N/A | Cascade matching by age, not by confidence |
| Deep OC-SORT | Not used | N/A | Single-stage only |

**Audit implications:** AuditTrack records the stage membership of every detection in the `UnmatchedDetection.action` field: `"deferred_to_stage2"` for low-confidence detections not matched in Stage 1. For matched detections, `Match.stage` records which stage produced the match. The failure attribution category `confidence_drop` is triggered when: (a) a ground-truth match was possible in Stage 1 (the GT detection had sufficient IoU with the track) but (b) the detection was classified as low-confidence and sent to Stage 2, where the match was lost.

**Weighting policy:** Confidence does not enter the capability-aware masking formula for ByteTrack or BoT-SORT, because it operates as a structural routing mechanism rather than a cost matrix entry. The base weight `w_confidence = 0.15` would activate only if a future tracker explicitly introduces a confidence cost term into the linear cost matrix. For ByteTrack and BoT-SORT, `S_T = {iou}` for single-component stages, yielding `w_iou^T = 1.000`. Appearance-capable stages in BoT-SORT yield `S_T = {iou, appearance}` with `w_iou^T = 0.588`, `w_app^T = 0.412`.

---

### Plugin 7: Mahalanobis Distance Gating

**Definition:** Mahalanobis distance gating uses the Kalman filter's state uncertainty (covariance matrix) to define a statistically principled exclusion zone around each track's predicted position. Track-detection pairs whose Mahalanobis distance exceeds a chi-squared threshold are excluded from the Hungarian assignment — their cost matrix entries are set to infinity (infeasible). This prevents appearance-based matching from reaching detections that are geometrically incompatible with the track's predicted motion, even if the appearance similarity is high.

**Algorithm:**
The Mahalanobis distance between predicted track state `mu_i` (in measurement space) and detection measurement `z_j` is:

```
D_M(i, j) = sqrt((z_j - mu_i)^T * S_i^{-1} * (z_j - mu_i))
```

where `S_i = H * P_i * H^T + R` is the innovation covariance (measurement prediction uncertainty). A gate is applied using the chi-squared distribution with 4 degrees of freedom (for 4D bounding box measurements):

```
gating_mask[i, j] = 1  if D_M(i, j) > chi2inv(0.95, df=4)   (gated out: infeasible)
                  = 0  otherwise                              (allowed: feasible)
```

**Cost contribution:** Mahalanobis gating does not add a cost term; it sets cost matrix entries to infinity for gated pairs. The gate status (gated or not gated) is a binary indicator per (track, detection) pair. In DeepSORT, gating is applied to the appearance cost matrix before the cascade assignment.

**Explanation tier:** Tier 4 — Surrogate
**Tier rationale:** Mahalanobis gating operates as a binary filter on the cost matrix rather than as a cost component. When a pair is gated out (cost set to infinity), the audit log records that the pair was infeasible but cannot decompose the gating decision into a continuous cost contribution — the cost is effectively infinite by construction, not a function of the continuous Mahalanobis distance value. The continuous Mahalanobis distance `D_M(i, j)` is readable from the tracker state and serves as a behavioral proxy for the likelihood that the pair would have been gated. However, for pairs that were not gated, the Mahalanobis distance is metadata rather than a cost driver. Post-hoc attribution is required to determine when gating contributed to a failure.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | No covariance-based gating |
| DeepSORT | Applied to appearance cost before cascade matching | Yes — `kf.gating_distance()` computes D_M for all pairs | Gating mask is a binary matrix |
| ByteTrack | Not used | N/A | No covariance-based gating |
| OC-SORT | Not used | N/A | No covariance-based gating |
| BoT-SORT | Not used as separate mechanism | N/A | IoU threshold serves as implicit gate |
| StrongSORT | Not used | N/A | No explicit Mahalanobis gating |
| Deep OC-SORT | Not used | N/A | No explicit Mahalanobis gating |

**Audit implications:** AuditTrack reads the `gating_mask` array from the DeepSORT adapter and stores it in `CostMatrix.gating_mask`. For every gated pair `(i, j)`, the audit record sets `gating_reason = "mahalanobis_chi2"` and logs `metadata["mahalanobis_distance"] = D_M(i, j)`. Failure attribution uses this to detect `threshold_mismatch` cases where the correct ground-truth match was gated out despite being geometrically plausible (e.g., when the Kalman covariance is overly conservative). The gating status does not enter the cost decomposition formula but informs the `UnmatchedTrack.reason = "no_candidate_in_gate"` classification.

**Weighting policy:** Mahalanobis gating is not assigned a base weight. It is metadata, not a cost component. The gating mask is logged as `metadata["gating_mask"]` alongside the CostDecomposition record. For all DeepSORT association decisions, the effective weight vector remains `{w_iou: 0.588, w_app: 0.412}` — gating affects which pairs are considered, not the weights of the components for considered pairs.

---

### Plugin 8: Cascade Matching

**Definition:** Cascade matching is a priority-ordered assignment strategy that processes tracks in multiple sequential rounds ordered by track age (time since last successful match). Tracks that have been matched recently (low `time_since_update`) are matched first against all available detections. In subsequent rounds, tracks with increasing `time_since_update` values are matched against the remaining unmatched detections. This priority ordering ensures that recently-seen tracks are not displaced by older, lower-confidence tracks when appearance similarity is ambiguous.

**Algorithm:**
DeepSORT and StrongSORT cascade assignment:

```
all_detections = D (full detection set)
for age in [1, 2, ..., max_age]:
    tracks_at_age = {i : time_since_update_i == age}
    cost_sub = cost_matrix[tracks_at_age, unmatched_D]
    new_matches, new_unmatched_tracks, new_unmatched_D =
        hungarian(cost_sub, threshold)
    matches += new_matches
    unmatched_D = new_unmatched_D
return matches, unmatched_tracks, unmatched_D
```

Each round uses the full appearance (and IoU gating) cost for its candidate tracks. Detections matched in earlier rounds are removed from consideration in later rounds.

**Cost contribution:** Cascade matching modifies the structure of the assignment loop rather than adding a cost term. Within each cascade round, the cost formula is unchanged (appearance + IoU gating). The cascade order is a structural priority that determines which (track, detection) pairs compete against each other, not a cost scalar.

**Explanation tier:** Tier 2 — Stage-aware
**Tier rationale:** Cascade matching introduces multiple association rounds with a declared, observable priority structure (track age ordering). The stage identity (which cascade round produced a match) is accessible from the adapter. Within each round, the cost computation is Tier 1 (appearance + IoU gating). The cascade structure itself is an organizational parameter that AuditTrack logs as `metadata["cascade_round"]` per match. Matches from later cascade rounds can be flagged as lower-priority, which is a structurally-grounded audit signal, not a proxy. The round assignment is exact, not approximate.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | Single-round Hungarian |
| DeepSORT | Primary association strategy | Yes — cascade rounds by `time_since_update` | Round index stored per match |
| ByteTrack | Not used | N/A | Two-stage by confidence, not cascade by age |
| OC-SORT | Not used | N/A | Single-round Hungarian |
| BoT-SORT | Not used | N/A | Two-stage by confidence |
| StrongSORT | Yes — cascade by age (similar to DeepSORT) | Yes — round index per match | Combined with strong ReID |
| Deep OC-SORT | Not used | N/A | Single-round Hungarian |

**Audit implications:** AuditTrack records `metadata["cascade_round"]` for every match produced by cascade matching. The `Match` object includes the cascade round as `Match.rank` (which cascade round within the per-track ordering). For failure attribution, `association_fn` events in DeepSORT and StrongSORT include the cascade round at which the correct match was attempted and rejected. If the correct match was only available in round N > 1 (because the track had `time_since_update = N`), this is logged to inform the analyst that the late-cascade matching priority may have contributed to a failure.

**Weighting policy:** Cascade matching does not modify the cost component weights. Within each cascade round, the effective weights for DeepSORT and StrongSORT are `{w_iou: 0.588, w_app: 0.412}`. The cascade structure is logged as structural metadata. It does not enter `w_k^T = w_k * 1[k in S_T] / Z_T`.

---

### Plugin 9: NSA Kalman Adaptation

**Definition:** Noise-Scale-Adaptive (NSA) Kalman filter, introduced by StrongSORT, adapts the observation noise covariance matrix `R` of the Kalman filter based on the confidence score of each detection update. High-confidence detections receive a smaller `R` (observations are trusted more), while low-confidence detections receive a larger `R` (observations are trusted less). This adapts the filter's belief update to reflect the varying reliability of detections, resulting in smoother track state estimates under noisy or uncertain detections.

**Algorithm:**
Standard Kalman filter uses a fixed observation noise covariance `R`. NSA Kalman adapts `R` per update step:

```
R_adapted = (1 - conf_j)^2 * R_base
```

where `conf_j` is the detection confidence for the matched detection at update step `j`. High confidence (`conf_j → 1`) drives `R_adapted → 0` (fully trust the observation); low confidence (`conf_j → 0`) drives `R_adapted → R_base` (ignore the observation). The adapted `R` is used only for the update step and does not persist across frames.

**Cost contribution:** NSA Kalman does not produce a cost matrix entry. It modifies the quality of the Kalman state estimate over time: tracks that have been updated from high-confidence detections will have more accurate predicted bounding boxes, leading to better IoU scores in subsequent frames. The audit effect is indirect and observable only across multiple frames as a track quality measure, not as a per-pair scalar.

**Explanation tier:** Tier 4 — Surrogate
**Tier rationale:** NSA Kalman's effect is deferred and distributed across multiple frames. Its impact on any single frame's IoU cost is a function of the entire history of detection confidence scores that have updated this track, not of any single scalar at the current decision boundary. The adapted `R` value for each update is readable, but the relationship between `R_adapted` and the resulting IoU improvement at future frames is a multi-step, non-linear function of the full track history. A Tier 3 proxy could be computed by comparing the predicted IoU with `R_adapted` vs. `R_base`, but this requires counterfactual Kalman simulation. For practical implementation, NSA Kalman is classified as Tier 4 with behavioral attribution: tracks managed with NSA Kalman in strong-confidence regimes are expected to have better association margins, which can be verified via cross-tracker comparison.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | Fixed R |
| DeepSORT | Not used | N/A | Fixed R |
| ByteTrack | Not used | N/A | Fixed R |
| OC-SORT | Not used | N/A | Fixed R |
| BoT-SORT | Not used | N/A | Fixed R |
| StrongSORT | NSA Kalman on every update | Yes — `R_adapted` computed per frame | `(1 - conf)^2 * R_base` formula |
| Deep OC-SORT | Not used | N/A | Fixed R |

**Audit implications:** AuditTrack logs the adapted `R_adapted` matrix for StrongSORT's update steps as `metadata["nsa_R_adapted"]` and the detection confidence used in the adaptation as `metadata["nsa_conf"]`. The adaptation factor `(1 - conf)^2` is also logged as `metadata["nsa_scale_factor"]`. For failure attribution, the behavioral hypothesis "NSA Kalman improves prediction quality for high-confidence tracks" can be tested by comparing the mean IoU cost of correctly-matched pairs across StrongSORT vs. trackers with fixed-`R` Kalman filters. This is a cross-tracker Tier 4 analysis.

**Weighting policy:** NSA Kalman is not assigned a base weight. It is classified as metadata and does not enter the capability-aware masking formula. Its contribution to association quality is accounted for indirectly through the IoU cost values produced by the Kalman-predicted bounding boxes.

---

### Plugin 10: Feature Gallery Management

**Definition:** Feature gallery management encompasses the strategies by which a track maintains its appearance feature store over time. Different trackers use qualitatively different gallery strategies: DeepSORT maintains a bounded-length list of recent feature vectors (raw gallery); BoT-SORT and StrongSORT maintain an exponential moving average (EMA) of feature vectors; some configurations maintain a quality-filtered gallery that retains only high-confidence observations. The gallery strategy determines the stability, diversity, and recency bias of the appearance model used in Plugin 2.

**Algorithm:**
Three primary gallery strategies are documented:

*Raw gallery (DeepSORT):*
```
gallery[track_i] = deque(maxlen=budget)  # e.g., budget=100
on_update: gallery[track_i].append(feat_j)
at_query: c_appearance(i, j) = min_{f in gallery[i]} cosine_dist(f, e_j)
```

*Exponential moving average (BoT-SORT, StrongSORT):*
```
f_track = alpha * f_track_prev + (1 - alpha) * feat_j_normalized
on_update: f_track = normalize(alpha * f_track + (1 - alpha) * feat_j)
at_query: c_appearance(i, j) = cosine_dist(f_track, e_j)
```

*Quality-filtered gallery (optional StrongSORT variant):*
```
if conf_j > quality_threshold:
    gallery[track_i].append(feat_j)
at_query: same as raw gallery
```

**Cost contribution:** Gallery management does not produce a cost matrix entry directly. It determines the value of the appearance cost `c_appearance(i, j)` (Plugin 2) for each query, because the track's representative feature vector is computed by the gallery strategy. The gallery's representation quality affects whether the appearance cost accurately captures the identity of a track after an occlusion period or identity confusion event.

**Explanation tier:** Tier 4 — Surrogate
**Tier rationale:** The gallery management strategy affects the appearance cost (Plugin 2) in a stateful, history-dependent manner. The current `c_appearance(i, j)` value does not reveal whether that value resulted from a stale EMA, a diverse gallery, or a quality-filtered gallery. Disentangling the gallery management contribution from the appearance cost contribution would require counterfactual simulation with different gallery strategies, which is beyond what AuditTrack can compute online. The gallery contents (the stored feature vectors or the EMA vector) are observable metadata, but their causal role in the current cost cannot be locally attributed. Behavioral attribution is required: across-sequence analysis comparing trackers with different gallery strategies (or before/after AFLink post-processing) constitutes the Tier 4 analysis.

**Trackers using this plugin:**
| Tracker | Usage | Accessible? | Notes |
|---------|-------|-------------|-------|
| SORT | Not used | N/A | No appearance model |
| DeepSORT | Raw gallery (budget=100) | Yes — `track.features` list | Min-distance querying |
| ByteTrack | Not used | N/A | No appearance model |
| OC-SORT | Not used | N/A | No appearance model |
| BoT-SORT | EMA (alpha configurable) | Yes — `track.curr_feat` (single EMA vector) | EMA querying |
| StrongSORT | EMA with optional quality filter | Yes — `track.features` (EMA vector) | AFLink post-processing available |
| Deep OC-SORT | EMA or learned gallery | Yes — `track.features` | Jointly trained representation |

**Audit implications:** AuditTrack logs the gallery strategy type as `metadata["gallery_type"]` (`"raw"`, `"ema"`, `"quality_filtered"`, or `"learned"`), the gallery size or EMA alpha as `metadata["gallery_size_or_alpha"]`, and the number of entries in the gallery at query time as `metadata["gallery_length"]`. For EMA-based trackers, the EMA vector's norm is logged as an indicator of feature stability. Re-identification failures (`appearance_ambiguity` category) are annotated with gallery metadata to enable post-hoc analysis of whether gallery staleness contributed to the failure.

**Weighting policy:** Gallery management is not assigned a base weight. It is classified as metadata within the appearance cost infrastructure. The appearance cost value `c_appearance(i, j)` (Plugin 2) that enters the capability-aware weighting formula already incorporates the gallery strategy's output. The gallery management metadata is available for secondary analysis but does not modify `w_k^T`.

---

## 4. Tracker Plugin Profiles

This section summarizes the plugin composition of each of the seven validated SORT-family trackers, the explanation tier of each active plugin, and the resulting audit coverage.

### SORT

**Active plugins:** IoU/Distance (P1), Kalman Motion (P3)
**Tier breakdown:** P1: Tier 1, P3: Tier 3
**Audit coverage:** SORT presents the baseline audit case. The cost decomposition is trivial — one component, effective weight 1.000. However, the audit log still provides valuable information: decision margins, lifecycle events (births and deaths), and Kalman motion error metadata (P3 proxy). The `motion_surprise` failure attribution category is applicable. No appearance-based failure categories apply.
**Capability set:** `S_SORT = {iou}`, `w_iou^SORT = 1.000`
**Stages:** 1
**Unique audit value:** Establishes the baseline cost structure for comparison with more complex trackers.

### DeepSORT

**Active plugins:** IoU/Distance (P1), Appearance/ReID (P2), Kalman Motion (P3), Mahalanobis Distance Gating (P7), Cascade Matching (P8), Feature Gallery Management (P10)
**Tier breakdown:** P1: Tier 1, P2: Tier 1, P3: Tier 3, P7: Tier 4, P8: Tier 2, P10: Tier 4
**Audit coverage:** DeepSORT has the richest plugin set among the seven trackers. Native decomposition covers IoU and appearance (both Tier 1). The cascade round is stage-aware (Tier 2). Mahalanobis gating and gallery management contribute metadata (Tier 4). The `appearance_ambiguity`, `motion_surprise`, and `threshold_mismatch` failure categories are all applicable.
**Capability set:** `S_DeepSORT = {iou, appearance}`, `w_iou^DeepSORT = 0.588`, `w_app^DeepSORT = 0.412`
**Stages:** 1 (with cascade rounds treated as sub-stages)
**Unique audit value:** Full two-component decomposition with cascade round attribution. The gating mask from P7 enables spatial compatibility audit.

### ByteTrack

**Active plugins:** IoU/Distance (P1), Kalman Motion (P3), Confidence Gating (P6)
**Tier breakdown:** P1: Tier 1 (per stage), P3: Tier 3, P6: Tier 2
**Audit coverage:** ByteTrack's defining contribution — two-stage association by confidence — is captured at Tier 2 through P6. The `confidence_drop` failure attribution category is uniquely applicable to ByteTrack (and BoT-SORT). IoU decomposition is Tier 1 within each stage. No appearance-based failure categories apply.
**Capability set:** `S_ByteTrack = {iou}` per stage, `w_iou^ByteTrack = 1.000` per stage
**Stages:** 2
**Unique audit value:** First tracker where `confidence_drop` failure attribution is applicable. Two-stage IoU comparison enables analysis of low-confidence detection handling.

### OC-SORT

**Active plugins:** IoU/Distance (P1), Kalman Motion (P3), Observation-Centric Correction (P5)
**Tier breakdown:** P1: Tier 1, P3: Tier 3, P5: Tier 3
**Audit coverage:** OC-SORT's observation-centric correction is captured at Tier 3 through P5. The proxy delta between raw KF IoU and OCM-adjusted IoU provides a diagnostic signal for the momentum correction's contribution. The `motion_surprise` failure category is applicable; the OCM metadata can indicate whether the observation-centric recovery was active during a failure.
**Capability set:** `S_OCSORT = {iou}`, `w_iou^OCSORT = 1.000`
**Stages:** 1
**Unique audit value:** OCM proxy field reveals whether motion correction helped or hurt for specific associations. OCR flag indicates re-matching after occlusion.

### BoT-SORT

**Active plugins:** IoU/Distance (P1), Appearance/ReID (P2), Kalman Motion (P3), Camera Motion Compensation (P4), Confidence Gating (P6), Feature Gallery Management (P10)
**Tier breakdown:** P1: Tier 1, P2: Tier 1, P3: Tier 3, P4: Tier 3, P6: Tier 2, P10: Tier 4
**Audit coverage:** BoT-SORT combines two-stage confidence gating (P6, Tier 2) with full IoU + appearance decomposition (P1 + P2, Tier 1), camera motion compensation (P4, Tier 3 proxy), and EMA gallery management (P10, Tier 4 metadata). This is the most information-rich tracker for audit purposes. All six core failure attribution categories are applicable.
**Capability set:** `S_BoTSORT = {iou, appearance}` (Stage 1), `S_BoTSORT = {iou}` (Stage 2), with `w_iou^BoTSORT = 0.588`, `w_app^BoTSORT = 0.412` (Stage 1)
**Stages:** 2
**Unique audit value:** CMC proxy delta (P4) combined with two-stage structure provides the most complete diagnostic coverage of the seven trackers.

### StrongSORT

**Active plugins:** IoU/Distance (P1), Appearance/ReID (P2), Kalman Motion (P3), Camera Motion Compensation (P4), Cascade Matching (P8), NSA Kalman Adaptation (P9), Feature Gallery Management (P10)
**Tier breakdown:** P1: Tier 1, P2: Tier 1, P3: Tier 3, P4: Tier 3, P8: Tier 2, P9: Tier 4, P10: Tier 4
**Audit coverage:** StrongSORT has the largest total plugin count (7 active). Native decomposition covers IoU and appearance (P1, P2). Cascade matching (P8) is Tier 2. CMC via ECC (P4) is Tier 3 proxy. NSA Kalman (P9) and gallery management (P10) are Tier 4 metadata. All core failure attribution categories are applicable.
**Capability set:** `S_StrongSORT = {iou, appearance}`, `w_iou^StrongSORT = 0.588`, `w_app^StrongSORT = 0.412`
**Stages:** 1 (with cascade rounds)
**Unique audit value:** NSA Kalman metadata (P9) enables track-level analysis of noise-adaptive behavior. Most complete non-two-stage tracker for audit purposes.

### Deep OC-SORT

**Active plugins:** IoU/Distance (P1), Appearance/ReID (P2), Kalman Motion (P3), Observation-Centric Correction (P5), Feature Gallery Management (P10)
**Tier breakdown:** P1: Tier 1, P2: Tier 1, P3: Tier 3, P5: Tier 3, P10: Tier 4
**Audit coverage:** Deep OC-SORT combines the appearance model of BoT-SORT/StrongSORT with the observation-centric correction of OC-SORT. Both IoU and appearance are Tier 1. OCM is Tier 3 proxy. Gallery management is Tier 4 metadata. The `appearance_ambiguity` and `motion_surprise` failure categories are applicable, along with the OCR flag.
**Capability set:** `S_DeepOCSORT = {iou, appearance}`, `w_iou^DeepOCSORT = 0.588`, `w_app^DeepOCSORT = 0.412`
**Stages:** 1
**Unique audit value:** Combines Tier 3 OCM proxy (from OC-SORT) with Tier 1 appearance decomposition. The joint learned appearance model interacts with OCM in ways logged via proxy and metadata fields.

---

## 5. Plugin Interaction Effects

The ten plugin categories do not operate independently. When multiple plugins are active in a single tracker, their outputs interact at the cost matrix boundary. This section documents the four most consequential interactions and their audit implications.

### 5.1 CMC + IoU Interaction

**Trackers affected:** BoT-SORT, StrongSORT

**Interaction mechanism:** Camera motion compensation (Plugin 4) corrects the track's predicted bounding box before IoU computation (Plugin 1). The result is that the IoU cost matrix reflects two combined effects: (a) the quality of the Kalman motion prediction and (b) the accuracy of the CMC-estimated camera transform. A high IoU cost after CMC could mean either that the Kalman prediction is poor (the object moved unusually fast) or that the CMC estimate is inaccurate (the camera motion was misestimated). The audit log cannot distinguish these two contributions from the IoU value alone.

**Audit strategy:** The adapter logs both the pre-CMC IoU (`proxy_component["iou_no_cmc"]`) and the post-CMC IoU (`cost_component["iou"]`). The delta `iou_no_cmc - iou_after_cmc` serves as the proxy measure of CMC's contribution. When the delta is large and positive (CMC significantly improved IoU), a `camera_motion_event` flag is set. When the delta is small, the CMC correction was negligible. Failure attribution for `motion_surprise` in BoT-SORT and StrongSORT should be interpreted in light of the `camera_motion_event` flag: a motion surprise after CMC may be a genuine motion nonlinearity, not a camera motion artifact.

**Limitation:** If CMC misestimates the camera transform (which can occur with featureless backgrounds or fast rotational motion), the CMC-corrected IoU may be worse than the raw KF-predicted IoU. This degradation is observable from the delta but is currently classified as a proxy artifact rather than a named failure category. Future work should define a `cmc_estimation_failure` category.

### 5.2 NSA Kalman + IoU Interaction

**Trackers affected:** StrongSORT

**Interaction mechanism:** NSA Kalman adaptation (Plugin 9) modifies the Kalman filter's measurement covariance `R` based on detection confidence at every update step, affecting the quality of the state estimate and thus the predicted bounding box used in IoU computation (Plugin 1). The IoU cost in the current frame reflects the cumulative effect of all past NSA adaptations on this track's Kalman state. Two tracks with identical predicted bounding boxes may have achieved those predictions via very different sequences of NSA-adapted updates, which is not reflected in the current frame's IoU value.

**Audit strategy:** The adapter logs the most recent NSA adaptation factor `(1 - conf)^2` and the adapted `R` matrix as metadata (Plugin 9, Tier 4). The audit engine maintains a per-track history of NSA scale factors over a configurable look-back window (`metadata["nsa_history_mean_scale"]`). Tracks with high mean NSA scale factor over the look-back window (indicating they were updated from low-confidence detections) are flagged as potentially having degraded Kalman predictions. Failure attribution for `motion_surprise` in StrongSORT should be conditioned on this flag.

**Limitation:** The multi-frame, cumulative nature of NSA Kalman's effect means that single-frame attribution is inherently imprecise for this interaction. A rigorous analysis requires either (a) counterfactual simulation with fixed `R` or (b) sequence-level statistical analysis comparing tracks with high vs. low mean NSA scale factors.

### 5.3 OCM + IoU Interaction

**Trackers affected:** OC-SORT, Deep OC-SORT

**Interaction mechanism:** Observation-centric correction (Plugin 5) replaces the Kalman prediction with a momentum-adjusted estimate during lost-track recovery phases. When a track has been lost for several frames, the OCM-adjusted position can differ significantly from the KF prediction, particularly if the object has been moving with consistent velocity. The IoU cost in recovery frames thus reflects OCM quality rather than Kalman prediction quality. These two cost sources (OCM quality vs. KF quality) are entangled in the single IoU cost value.

**Audit strategy:** The adapter logs both `cost_component["iou"]` (computed against OCM-adjusted box) and `proxy_component["iou_no_ocm"]` (computed against raw KF-predicted box). The delta `iou_no_ocm - iou_after_ocm` quantifies OCM's contribution per pair. The `metadata["using_ocr"] = true` flag indicates that the OCR recovery path is active (track has `time_since_update > 0`). Failure attribution for tracks in OCR mode should be interpreted differently from tracks in the normal tracking mode: an IDSW during OCR is more likely to indicate that the OCM momentum was pointing in the wrong direction than that the Kalman filter diverged.

**Limitation:** The OCM formula is a linear interpolation between last observation and KF prediction, weighted by elapsed time. For objects with non-constant velocity (acceleration, turning), this linear interpolation will systematically deviate from the true trajectory, and neither the KF prediction nor the OCM adjustment will be accurate. The `motion_surprise` failure category captures this, but the OCR flag helps distinguish whether the surprise occurred during normal tracking or recovery.

### 5.4 Appearance Gallery + ReID Interaction

**Trackers affected:** DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT

**Interaction mechanism:** The appearance cost (Plugin 2) is computed between the track's gallery representation and the detection's feature vector. The gallery representation is maintained by the Feature Gallery Management plugin (Plugin 10). These two plugins are tightly coupled: the appearance cost value is a function of both the quality of the ReID embedding model and the quality of the gallery representation. After a long occlusion, the gallery may contain stale features (outdated appearance due to illumination change, viewpoint shift, or occlusion-induced hallucination). Even a perfectly accurate ReID model would produce a high appearance cost if the gallery is stale.

**Audit strategy:** The audit log records the gallery age (frames since the most recent gallery update) as `metadata["gallery_age"]` and the gallery size or EMA smoothness as `metadata["gallery_length"]` / `metadata["gallery_alpha"]`. When the appearance cost is high and `gallery_age` is large, the `appearance_ambiguity` failure attribution category is tagged with `gallery_stale: true` as an additional diagnostic label. This enables post-hoc analysis to distinguish between failures caused by insufficient ReID discriminability (the model cannot distinguish similar-looking objects) and failures caused by gallery staleness (the model is comparing a fresh detection against an outdated track representation).

**Limitation:** Distinguishing gallery staleness from genuine appearance similarity requires knowledge of the ground-truth object appearance at the time of failure, which is not available during online tracking. The `gallery_age` heuristic is a proxy for staleness risk, not a precise staleness measurement. For rigorous analysis, offline ablation (manually updating gallery vs. freezing gallery) is required.

---

## 6. Implications for AuditTrack Design

The plugin taxonomy defined in Sections 3–5 has direct architectural implications for each of the four audit components in AuditTrack's Layer 3: CostDecomposition, DecisionTrace, FailureAttribution, and CrossTrackerComparison.

### 6.1 Native Decomposition (Tier 1)

Tier 1 plugins (IoU/Distance, Appearance/ReID) produce scalar cost matrices that are directly readable by the tracker adapter. The AuditTrack design for Tier 1 is as follows:

- **Schema:** Each Tier 1 component is a named field in `CostMatrix.components` (e.g., `components["iou"]`, `components["appearance"]`). The combined cost is `C(i,j) = sum_k w_k^T * components[k][i,j]` for `k in S_T`.
- **CostDecomposition record:** The `component_costs` field contains per-Tier-1-component values. The `dominant_component` and `dominant_fraction` fields are computed exclusively from Tier 1 components, with capability-aware weights applied.
- **Faithfulness guarantee:** For Tier 1 components, the explanation is structurally faithful — the logged cost is the exact value the tracker used. The faithfulness guarantee is stated explicitly in audit log records as `"tier_1_native": true`.
- **Implementation requirement:** Every adapter must expose all Tier 1 components via `get_cost_matrix().components`. Adapters that fail to expose a Tier 1 component must document the reason and classify the missed component as Tier 3 or Tier 4 with an explicit note.

### 6.2 Stage-Aware Decomposition Extension (Tier 2)

Tier 2 plugins (Confidence Gating, Cascade Matching) operate at the level of the association loop structure rather than the per-pair cost matrix. The design extension for Tier 2 is:

- **Schema:** `CostMatrix.stage` field is set to the stage index (1 or 2 for two-stage trackers; 1..max_age for cascade rounds in DeepSORT/StrongSORT). Per-stage CostMatrix objects are produced independently, each with their own `components` and `weights`.
- **DecisionTrace record:** The `StageTrace` list in `DecisionTrace` holds one entry per stage, each with a complete `CostDecomposition` listing for that stage. For ByteTrack and BoT-SORT, `StageTrace[0]` contains Stage 1 (high-confidence) results and `StageTrace[1]` contains Stage 2 (low-confidence) results. For DeepSORT and StrongSORT, `StageTrace[k]` contains cascade round `k+1` results.
- **Stage metadata:** Each detection in the audit log carries a `detection_stage` field (1 or 2 for confidence gating; `cascade_round` for cascade matching) indicating which stage processed it.
- **Failure attribution extension:** The `confidence_drop` category applies uniquely to Tier 2 confidence-gated stages. The cascade round is an additional context field for `association_fn` failures in cascade-matching trackers.

### 6.3 Proxy Explanation Extension (Tier 3)

Tier 3 plugins (Kalman Motion, Camera Motion Compensation, Observation-Centric Correction) contribute approximate explanatory signals computed from observable input/output comparisons. The design extension for Tier 3 is:

- **Schema:** Tier 3 contributions are stored in `CostDecomposition.proxy_components` (separate from `component_costs`). Every proxy entry is tagged with `proxy: true` to prevent confusion with structurally faithful Tier 1 values.
- **Audit log flag:** Every audit record that includes proxy fields includes `"proxy_fields_present": true` and a list of the proxy field names. Downstream users of the audit log must not treat proxy fields as structurally faithful.
- **Delta computation:** For CMC (Plugin 4) and OCM (Plugin 5), the adapter computes the raw (pre-transformation) IoU alongside the post-transformation IoU. The delta `c_iou_raw - c_iou_adjusted` is stored as the primary proxy value. When the delta is large, the transformation had a significant effect; when small, the transformation was negligible.
- **Proxy usage in failure attribution:** Tier 3 proxy fields inform the `motion_surprise` and `threshold_mismatch` failure categories. They are used as features in the logistic regression validation of failure attribution (AUROC > 0.65 threshold). If a proxy field has low predictive value, it is retained in the log but labeled as `low_diagnostic_value: true`.

### 6.4 Surrogate Attribution Extension (Tier 4)

Tier 4 plugins (Mahalanobis Distance Gating, NSA Kalman Adaptation, Feature Gallery Management) cannot be locally attributed at the per-pair cost boundary. The design extension for Tier 4 is:

- **Schema:** Tier 4 contributions are stored exclusively in `CostDecomposition.metadata` (or `Track.metadata`). They never appear in `component_costs` or `proxy_components`.
- **Audit log flag:** Each metadata field from a Tier 4 plugin is tagged with `tier_4_metadata: true` to make its audit role explicit.
- **Cross-tracker attribution:** The primary analytical use of Tier 4 fields is cross-tracker comparison. For example, comparing the failure distribution of DeepSORT (with Mahalanobis gating, P7) vs. BoT-SORT (without Mahalanobis gating) on the same sequences reveals the behavioral contribution of P7. This comparison is performed by the `CrossTrackerComparison` module using `failure_fractions` across trackers.
- **Sequence-level attribution:** NSA Kalman (P9) and Feature Gallery Management (P10) can be analyzed at the sequence level by correlating their metadata fields (NSA scale factor history, gallery age) with failure rates. This constitutes Tier 4 behavioral attribution and is documented as such.
- **Limitation acknowledgment:** Audit reports that reference Tier 4 attributions must include an explicit caveat stating that the attribution is behavioral (derived from aggregate comparisons) rather than structural (derived from the decision-boundary cost). This preserves the honesty of the framework's faithfulness claims.

---

## 7. Plugin Taxonomy Summary Table

| Plugin | Category | Tier | Trackers | Cost scalar | Weight contribution | Audit log field |
|--------|----------|------|----------|-------------|---------------------|-----------------|
| P1: IoU/Distance | Spatial overlap | Tier 1 (Native) | ALL 7 | `c_iou(i,j) = 1 - IoU(b_i, d_j)` | `w_iou^T`: 1.000 (IoU-only trackers), 0.588 (IoU+app trackers) | `cost_component["iou"]` |
| P2: Appearance/ReID | Embedding similarity | Tier 1 (Native) | DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT | `c_app(i,j) = min_gallery cosine_dist(f_i, e_j)` | `w_app^T = 0.412` for all 4 trackers | `cost_component["appearance"]` |
| P3: Kalman Motion | State prediction | Tier 3 (Proxy) | ALL 7 | Proxy: `motion_error = z_norm / sqrt(trace(S))` | Not assigned (embedded in IoU cost) | `proxy_component["motion_prediction_error"]` |
| P4: Camera Motion Compensation | Input transformation | Tier 3 (Proxy) | BoT-SORT, StrongSORT | Proxy: `iou_no_cmc - iou_after_cmc` (delta) | Not assigned (embedded in IoU cost) | `proxy_component["iou_no_cmc"]`, `metadata["cmc_matrix"]` |
| P5: Observation-Centric Correction | Input transformation | Tier 3 (Proxy) | OC-SORT, Deep OC-SORT | Proxy: `iou_no_ocm - iou_after_ocm` (delta) | Not assigned (embedded in IoU cost) | `proxy_component["iou_no_ocm"]`, `metadata["using_ocr"]` |
| P6: Confidence Gating | Stage routing | Tier 2 (Stage-aware) | ByteTrack, BoT-SORT | Stage membership label per detection | Not assigned; activates `confidence_drop` failure category | `metadata["detection_stage"]`, `CostMatrix.stage` |
| P7: Mahalanobis Distance Gating | Pair exclusion | Tier 4 (Surrogate) | DeepSORT | Binary gating mask; `D_M(i,j)` value | Not assigned; informs `threshold_mismatch` failure attribution | `metadata["gating_mask"]`, `metadata["mahalanobis_distance"]` |
| P8: Cascade Matching | Loop structure | Tier 2 (Stage-aware) | DeepSORT, StrongSORT | Cascade round index per match | Not assigned; stage metadata within effective weights | `metadata["cascade_round"]`, `Match.rank` |
| P9: NSA Kalman Adaptation | Filter adaptation | Tier 4 (Surrogate) | StrongSORT | None (deferred, multi-frame) | Not assigned; metadata only | `metadata["nsa_R_adapted"]`, `metadata["nsa_scale_factor"]` |
| P10: Feature Gallery Management | Feature store strategy | Tier 4 (Surrogate) | DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT | None (determines appearance cost via gallery) | Not assigned; metadata only | `metadata["gallery_type"]`, `metadata["gallery_age"]` |

**Summary statistics:**
- Tier 1 (Native): 2 plugins (P1, P2) — these enter CostDecomposition and capability-aware weighting
- Tier 2 (Stage-aware): 2 plugins (P6, P8) — these enter DecisionTrace stage metadata
- Tier 3 (Proxy): 3 plugins (P3, P4, P5) — these enter proxy_components with explicit `proxy: true` flag
- Tier 4 (Surrogate): 3 plugins (P7, P9, P10) — these enter metadata only; behavioral attribution via CrossTrackerComparison

---

## 8. Open Questions and Future Extensions

### 8.1 Tracker-Specific Weight Variants

The current weighting policy uses a fixed base vector `{iou: 0.50, appearance: 0.35, confidence: 0.15}` shared across all trackers. Several trackers (BoT-SORT, Deep OC-SORT) use configurable internal weights for their cost matrix combination. When a tracker's internal weights differ significantly from AuditTrack's analytical weights, the audit decomposition is an analytical overlay rather than a reconstruction of the tracker's exact computation (as noted in WEIGHTING_FORMULAS.md, Section 8). Future work should investigate whether per-tracker weight calibration (using each tracker's native internal weights as the audit weights) improves the diagnostic validity of the cost decomposition, at the cost of inter-tracker comparability.

### 8.2 Promotion of Tier 3 CMC/OCM Proxies to Tier 1

Both CMC (Plugin 4) and OCM (Plugin 5) are currently classified as Tier 3 because they modify IoU inputs rather than contributing named cost matrix entries. An alternative architecture for future trackers would expose CMC and OCM corrections as named, additive cost terms:

```
c_combined(i,j) = w_iou * c_iou_kf(i,j)
                + w_cmc * c_cmc_correction(i,j)
                + w_app * c_appearance(i,j)
```

where `c_cmc_correction(i,j) = c_iou_kf(i,j) - c_iou_cmc(i,j)` is the signed CMC contribution. This reformulation would promote CMC to Tier 1 without changing the combined cost value. Whether the added architectural complexity is justified by the diagnostic value of Tier 1 CMC attribution is an open design question for the next major framework revision.

### 8.3 Confidence as a Tier 1 Cost Component

The base weight `w_confidence = 0.15` was assigned in anticipation of trackers that use detection confidence as an explicit cost matrix term. Currently, none of the seven validated trackers include confidence as a direct additive cost term; ByteTrack and BoT-SORT use it for stage routing (Tier 2) rather than as a cost scalar (Tier 1). If future SORT-family trackers integrate confidence directly into the cost matrix (e.g., `cost(i,j) = w_iou * c_iou + w_app * c_app + w_conf * (1 - conf_j)`), the base weight `w_confidence = 0.15` would activate and the three-weight vector would fully instantiate for the first time. This scenario is anticipated in the weighting framework and requires no structural changes to AuditTrack.

### 8.4 Non-SORT-Family Extension Paths

The plugin taxonomy as defined applies strictly to SORT-family trackers that construct explicit linear cost matrices. Three extension directions have been identified for future work:

1. **Graph-based trackers (e.g., MOTR, TransTrack):** These replace the linear cost matrix with learned attention scores. Attention scores are approximately analogous to Tier 3 proxy costs, but their computation involves deep network layers without explicit per-component structure. A separate "attention plugin" category with Tier 3 or Tier 4 classification would be needed.

2. **Optical-flow-based trackers:** Trackers using dense optical flow for displacement estimation could expose a "flow cost" term analogous to IoU but measuring displacement consistency. This would qualify as Tier 1 if the flow cost is an explicit linear cost matrix term.

3. **Regression-based trackers (e.g., FairMOT):** Joint detection and re-identification via shared backbone produces appearance features as a by-product of detection. The separation between "detection cost" and "appearance cost" is less clear than in two-stage trackers. Adapting the taxonomy to regression-based trackers would require redefining the plugin boundaries to account for the joint architecture.

All non-SORT-family extensions remain outside AuditTrack's current scope and would require separate scope policy review per NON_SORT_SCOPE_POLICY.md.

### 8.5 Plugin Interaction Quantification

Section 5 documents four major plugin interaction effects qualitatively. A rigorous quantification methodology for these interactions — specifically, a method to decompose the observed IoU cost into contributions attributable to Kalman prediction, CMC correction, and OCM correction simultaneously — remains an open research problem. The additive proxy decomposition currently used is an approximation that assumes interaction effects are small. A Shapley-value-based decomposition (treating each input transformation as a coalition member) could provide a more principled attribution, but would increase online computational overhead from O(N) to O(2^N) per association where N is the number of active input transformations.

### 8.6 Tier Reassignment Under Adapter Architecture Changes

The tier assignments in this document assume that tracker adapters read tracker state post-hoc (Strategy A in AUDIT_ABSTRACTION_LAYER.md, Section 8.2). If adapters are implemented via monkey-patching (Strategy B), it may be possible to intercept intermediate values that are not stored by default, potentially elevating some Tier 3 plugins to Tier 1. For example, a monkey-patched BoT-SORT adapter could capture the raw KF-predicted IoU matrix before CMC correction, making the CMC contribution a natively-read delta rather than an approximated proxy. The cost of this promotion is increased adapter complexity and the possibility that monkey-patching subtly alters tracker behavior. The tier taxonomy should be re-evaluated whenever adapter implementation strategy changes.

---

*End of document. Version: 1.0. Date: 2026-04-25. Next review: following Phase 2 Advanced Research and Refactor Sprint completion.*
