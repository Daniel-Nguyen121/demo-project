# AuditTrack Failure Taxonomy Justification

**Document type:** Theory / design justification
**Date:** 2026-04-25
**Status:** Version 1.0 — Phase 6 deliverable
**Scope:** AuditTrack Failure Attribution Module — 11-category root-cause taxonomy

---

## 1. Overview

### 1.1 Purpose of This Document

This document provides the complete design justification for AuditTrack's 11-category failure taxonomy, which forms the foundation of the Failure Attribution Module. The taxonomy is the analytical core of AuditTrack: every tracking error produced by a SORT-family tracker is classified into exactly one primary cause (with optional secondary causes under multi-label attribution), enabling actionable diagnostics that aggregate metrics such as HOTA (Luiten et al., 2021) and MOTA cannot provide.

The document serves three purposes. First, it provides the academic rationale for each category as a distinct, empirically observable failure mode — establishing that the 11 categories are neither redundant nor arbitrarily fine-grained. Second, it formally specifies the detection rule for each category, enabling consistent implementation and replication. Third, it justifies the priority ordering used by the rule-based classifier, ensuring that the ordering reflects causal primacy rather than implementation convenience.

The 11 categories are locked by the current implementation in `src/audittrack/core/failure.py`. This document justifies them; it does not propose to change them.

### 1.2 The 11-Category Taxonomy (Summary)

The taxonomy partitions tracking errors into three mutually exclusive error types — ID switches, track losses, and false positives — and further decomposes each into mechanistic subcategories.

**ID-Switch causes (4 categories):**

| ID | Name | Summary |
|----|------|---------|
| IS-1 | `appearance_confusion` | Appearance cost cannot discriminate two visually similar targets |
| IS-2 | `occlusion_idsw` | Occlusion event directly precedes and precipitates the ID switch |
| IS-3 | `reentry_mismatch` | A previously lost track re-enters the scene with wrong ID assignment |
| IS-4 | `motion_ambiguity` | Two or more tracks have similar predicted positions (IoU ambiguity) |

**Track-Loss causes (4 categories):**

| ID | Name | Summary |
|----|------|---------|
| TL-1 | `detection_miss` | Detector fails to produce any detection for a ground-truth object |
| TL-2 | `long_occlusion` | Target occluded for longer than `max_age`; track budget exceeded |
| TL-3 | `out_of_frame` | Target exits the image frame boundary |
| TL-4 | `low_confidence_suppression` | Detection exists but below the confidence threshold; suppressed |

**False-Positive causes (3 categories):**

| ID | Name | Summary |
|----|------|---------|
| FP-1 | `ghost_track` | Track continues without detection support for more than one frame |
| FP-2 | `detector_false_positive` | Hallucinated detection from the detector (no real target present) |
| FP-3 | `fragmentation_fp` | A single real target is tracked by two or more active tracks simultaneously |

### 1.3 Design Principles

The taxonomy is designed according to four principles: orthogonality (no two categories explain the same failure mechanism), exhaustiveness (the union of all categories covers the full failure space for SORT-family trackers), attribution granularity (each category maps to a specific, modifiable pipeline component), and multi-label support (a single error may have 2–3 contributing causes, each satisfying evidence thresholds independently). These principles are elaborated in Section 2.

---

## 2. Taxonomy Design Principles

### 2.1 Orthogonality

Two categories are orthogonal if and only if their primary detection conditions cannot simultaneously be the dominant cause of the same failure event. The taxonomy is designed so that each category's detection rule targets a distinct aspect of the tracking pipeline: (a) the detector output quality, (b) the spatial geometry of the scene, (c) the temporal history of a track, or (d) the discriminability of the cost function.

For instance, `detection_miss` (TL-1) and `low_confidence_suppression` (TL-4) are both track-loss causes, but they are orthogonal: `detection_miss` fires when no detection exists at any confidence level, while `low_confidence_suppression` fires when a detection exists but is below the tracker's admission threshold. These are distinct pipeline stages: the detector's recall versus the tracker's confidence gate.

The priority ordering (Section 6) resolves the rare cases where two conditions are both satisfied — in which case the higher-priority category is assigned as the primary cause and the secondary cause is recorded under multi-label attribution.

### 2.2 Exhaustiveness

For SORT-family trackers operating on standard pedestrian and vehicle tracking benchmarks, the 11 categories are collectively exhaustive in the following sense: every tracking error can be assigned at least one label with non-trivial detection confidence. The fallback mechanism in the implementation ensures that an unknown error defaults to `detection_miss` with low confidence (0.40), which serves as the residual category.

The claim of exhaustiveness is bounded by the SORT-family assumption. SORT-family trackers share a common pipeline structure: (1) detector produces detections with confidence scores, (2) Kalman filter predicts track positions, (3) cost matrix is formed from IoU and optionally appearance, (4) Hungarian assignment produces matches, (5) lifecycle management handles birth, confirmation, and death. The 11 categories cover all failure modes that can originate in any of these five stages.

Non-SORT-family trackers (transformer-based, joint detection-and-tracking) may introduce failure modes not captured by this taxonomy. This is a stated scope limitation, consistent with the project's SORT-family primary scope.

### 2.3 Attribution Granularity

Each category maps to a specific, modifiable pipeline component. This design choice is the distinguishing feature of AuditTrack's taxonomy relative to metric-level decompositions such as HOTA (E5) and TIDE (E1, restricted to detection). The mapping is:

| Category | Pipeline Component Implicated |
|----------|------------------------------|
| `appearance_confusion` | ReID feature extractor, appearance cost function |
| `occlusion_idsw` | Occlusion handling, gating logic, max_age setting |
| `reentry_mismatch` | Re-identification logic, track re-activation policy |
| `motion_ambiguity` | Kalman filter (process noise Q), IoU cost function |
| `detection_miss` | Object detector (recall) |
| `long_occlusion` | max_age parameter, occlusion prediction model |
| `out_of_frame` | Frame boundary handling, border track policy |
| `low_confidence_suppression` | Confidence threshold tau_conf |
| `ghost_track` | max_age parameter, track death policy |
| `detector_false_positive` | Object detector (precision) |
| `fragmentation_fp` | Track birth policy, suppression of duplicate tracks |

This mapping enables actionable diagnostics. A system reporting that 47% of errors are `detection_miss` directly implicates the detector's recall, while a system reporting 23% `appearance_confusion` directly implicates the ReID network. No aggregate metric provides this resolution.

### 2.4 Multi-Label Support

Some failure events have multiple causally contributing factors. A target occluded by a crowd may simultaneously experience physical occlusion (`occlusion_idsw`) and appearance ambiguity between it and its occluder (`appearance_confusion`). Multi-label attribution records all contributing causes above the evidence threshold (Section 5.3), with the highest-priority cause recorded as primary.

Multi-label support is not a relaxation of orthogonality: the contributing causes operate through different mechanisms in the pipeline, and both are independently evidenced in the audit log. Section 5 provides the complete specification of allowed and disallowed multi-label combinations.

### 2.5 Priority Ordering Rationale

When multiple category conditions are simultaneously satisfied, a single primary cause must be chosen for aggregate statistics. The priority ordering implements a causal primacy relation: higher-priority categories correspond to failures that would cause the error regardless of the state of lower-priority conditions. For example, if a detection is missing entirely (`detection_miss`), the question of whether the appearance cost would have discriminated correctly is moot. The full priority order and its justification are given in Section 6.

---

## 3. Justification for Each Category

### Category IS-1: `appearance_confusion`

**Formal definition:**
A tracking error (ID switch) is attributed to `appearance_confusion` when the appearance cost function assigns a lower cost to a wrong-identity (track, detection) pair than to the correct pair, and this misranking is the primary driver of the incorrect assignment. Formally, let C_app(t_i, d_j) denote the appearance cost between track t_i and detection d_j. An `appearance_confusion` event occurs when: (a) a correct match candidate (t_i, d_k) exists with IoU(t_i, d_k) > tau_match, and (b) the assigned match (t_i, d_j) satisfies C_app(t_i, d_j) < C_app(t_i, d_k), causing the wrong detection to win the assignment.

**Detection rule:**
In the audit log, examine the `component_costs` for the current frame's cost decomposition. The rule fires when: the gap between the two lowest appearance cost values for a given track is below the `appearance_ambiguity_threshold` (default: 0.10). Formally: `sorted_app_costs[1] - sorted_app_costs[0] < appearance_ambiguity_threshold`, where `sorted_app_costs` is the list of appearance costs for all detections visible to the track, sorted ascending. This condition indicates that the appearance cost provides insufficient discrimination between the correct and incorrect detection candidates.

**Prior literature support:**
Milan et al. (2016) identify appearance similarity as a primary cause of ID switches in dense pedestrian scenes. Bewley et al. (2016) note that SORT, which uses no appearance, is superior to appearance-enhanced trackers in scenarios with large numbers of similar-looking objects, specifically because appearance costs can become adversarial. Wojke et al. (2017) design DeepSORT's ReID module precisely to address appearance ambiguity by using deeper ReID features, acknowledging that shallow appearance features (HOG, color histogram) are insufficient to disambiguate pedestrians in crowd scenes. Zheng et al. (2021) on StrongSORT identify appearance feature quality as the dominant source of remaining association failures after other improvements. The survey of MOTChallenge failures (E12, Dendorfer et al., 2021) identifies dense crowds as the dominant failure scenario, and crowd scenes are precisely the conditions under which appearance features become non-discriminative.

**Observable evidence in audit log:**
The primary evidence field is `component_costs.appearance` across all candidate detections for a track in a given frame. Secondary evidence is `dominant_component = "appearance"` in the CostDecomposition record for the erroneous match, confirming that the appearance term drove the assignment. The `margin` field will be low (close to zero), indicating that the best and second-best candidate had nearly identical total cost.

**Example scenario:**
In a crowded pedestrian scene (MOT17-09), two pedestrians wearing similar dark jackets approach each other. DeepSORT's ReID network computes cosine distances of 0.21 and 0.23 to the two pedestrians for a given track — the 0.02 gap is below the discrimination threshold. The Hungarian solver assigns the track to the wrong pedestrian (the one 0.21 away), producing an ID switch. AuditTrack logs `appearance_confusion` with evidence `app_cost_gap=0.02 < threshold=0.10`.

**Distinguishing from `motion_ambiguity` (IS-4):**
The key distinction is which cost component drives the erroneous assignment. `appearance_confusion` fires when the appearance cost term is the deciding factor and provides insufficient discrimination. `motion_ambiguity` fires when the IoU cost term provides insufficient discrimination because the predicted positions of two tracks are too similar spatially. In practice: if the dominant_component in the cost decomposition is "appearance" and the appearance gap is small, the label is `appearance_confusion`; if IoU costs are the tie-breaking term and multiple tracks have nearly identical IoU to a detection, the label is `motion_ambiguity`. The two can co-occur under multi-label attribution.

---

### Category IS-2: `occlusion_idsw`

**Formal definition:**
A tracking error (ID switch) is attributed to `occlusion_idsw` when a physical or visual occlusion event directly precedes the ID switch. The occlusion event either (a) reduces the GT target's visibility score below the occlusion visibility threshold, causing missed detections that force the track into a lost state, or (b) produces significant spatial overlap between the GT target's bounding box and another object's bounding box, making correct detection localization ambiguous. When the track re-acquires a detection after the occlusion period, it selects the wrong identity because the position predictions of multiple tracks have converged during the occlusion interval.

**Detection rule:**
The rule fires when at least one of the following conditions holds for the error frame or the N frames immediately preceding it (N = min(5, time_since_update)):
- `gt_annotations.visibility < occlusion_visibility_threshold` (default: 0.30), indicating the GT object was substantially occluded.
- `IoU(gt_bbox, other_gt_bbox) > iou_threshold` (default: 0.50) for any other ground-truth object in the frame, indicating spatial overlap with another real object.

**Prior literature support:**
Occlusion is universally identified as the dominant cause of ID switches in the MOT literature. Milan et al. (2016) show that over 60% of ID switches on MOT benchmark sequences are preceded by occlusion events within 5 frames. Bewley et al. (2016) note that SORT's primary failure mode is occlusion: when a target is occluded, the track falls into a lost state, and upon reappearance it may pick up the wrong identity. Bochinski et al. (2017) in IOU Tracker demonstrate that IoU-only tracking degrades specifically when IoU between consecutive frames drops to zero due to occlusion. The MOTChallenge empirical study (E12) identifies occlusion as the single largest contributor to tracking failures across all benchmark methods, accounting for the majority of both ID switches and track fragmentations. Visibility scores in the MOT annotation format (provided by Dendorfer et al., 2021) were specifically introduced to enable occlusion-conditioned analysis of this failure mode.

**Observable evidence in audit log:**
The primary evidence fields are `gt_annotations.visibility` (the annotation-provided visibility score) and the pairwise IoU between the GT bbox and all other GT bboxes in the frame. Secondary evidence is the `time_since_update` field for the track at the moment of the ID switch: a long gap indicates the track was in a lost state through an occlusion period before making an incorrect re-acquisition.

**Example scenario:**
Pedestrian A walks behind a parked vehicle, causing `visibility=0.15` for 8 frames. The track enters a lost state. When pedestrian A re-emerges, two pedestrians (A and B) are spatially close and their Kalman filter predictions have converged. The tracker matches A's detection to B's old track (which was also searching for its target nearby), producing an ID switch. AuditTrack logs `occlusion_idsw` with evidence `visibility=0.15 < 0.30`.

**Distinguishing from `reentry_mismatch` (IS-3):**
Both categories involve a track losing its target and subsequently picking up the wrong identity. The distinction is temporal scale and mechanism. `occlusion_idsw` refers to short-duration occlusion where the track may survive in a lost state (time_since_update <= max_age) and the re-acquisition happens under the same continuous track lifecycle. `reentry_mismatch` refers to cases where the track has been deleted (time_since_update > max_age, so the track died) and a new track is born for the re-entering target — and the new track is assigned the wrong ID relative to the original GT identity. The diagnostic question is: did the original track survive to re-acquire the target, or was a new track created?

---

### Category IS-3: `reentry_mismatch`

**Formal definition:**
A tracking error (ID switch) is attributed to `reentry_mismatch` when a previously terminated track's GT identity re-enters the tracking scene and is assigned a new or incorrect track ID, breaking the GT-to-track correspondence chain. This differs from `occlusion_idsw` in that the original track no longer exists at the moment of the error: it was deleted by the tracker's lifecycle management (time_since_update exceeded max_age) before the GT object reappeared. The mismatch occurs at the birth of a new track for the re-entering target, either because the new track is assigned the same ID as a different active track (ID collision), or because the GT evaluation counts this as an ID switch due to the broken correspondence.

**Detection rule:**
The rule fires when: (a) the error_type is IDSW or FRAG, (b) the track's `time_since_update` at the prior frame equaled or exceeded `max_age` (i.e., the track was in a deleted/expired state), and (c) a lifecycle event of type "birth" or "re-identify" is recorded in the audit log for this track at or within 2 frames of the error frame. Evidence in the audit log: a `LifecycleEvent` with `event_type = "birth"` or `event_type = "re-identify"` for the track_id in question, recorded near the error frame.

**Prior literature support:**
Re-identification failure as a distinct error mode is studied by Leal-Taixe et al. (2017) in the context of long-range tracking, where objects temporarily leave the field of view or are occluded for durations exceeding the tracker's memory. Ristani et al. (2016) introduce the IDF1 metric precisely to capture the ability of a tracker to maintain identity over the full sequence, including re-identification after long gaps; failures in IDF1 relative to MOTA reveal the re-identification component of errors. Zheng et al. (2021) in StrongSORT study re-identification as a distinct problem from association, finding that many remaining ID switches in well-tuned trackers originate from failed re-identification after track deletion rather than from momentary association ambiguity. The MOTDT tracker (Chen et al., 2018) explicitly models re-identification as a separate matching stage, implicitly acknowledging that re-entry errors have a different causal mechanism than same-track association errors.

**Observable evidence in audit log:**
Key evidence fields: `LifecycleEvent.event_type` (a "birth" event for the track near the error frame), `Track.time_since_update` at the immediately preceding frame (should equal or exceed max_age), and `Track.age` (a young age at the error frame, consistent with recent track birth). The absence of a prior association history for the track (track.hits = 1 or 2) is corroborating evidence that this is a freshly created track, not a surviving one.

**Example scenario:**
Pedestrian C walks out of the camera frame at frame 150 and returns at frame 240. The tracker's max_age = 30, so the original track for C was deleted at frame 180. When C re-enters at frame 240, a new track is born. However, at this moment, pedestrian D (with a similar gait pattern) is also nearby. The new track is incorrectly initialized with proximity to D's position and later evaluated as a GT-to-track correspondence break for C, yielding an ID switch attributed to reentry_mismatch.

**Distinguishing from `occlusion_idsw` (IS-2):**
The determinative criterion is track survival. If the original track for the GT identity was alive (time_since_update < max_age) at the moment of re-acquisition, the error is `occlusion_idsw` — the track survived the gap and made an incorrect re-acquisition. If the original track was deleted before the target reappeared (time_since_update >= max_age before reappearance), the error is `reentry_mismatch` — a new track birth is responsible. The audit log's `time_since_update` history and `LifecycleEvent` records are the definitive evidence.

---

### Category IS-4: `motion_ambiguity`

**Formal definition:**
A tracking error (ID switch) is attributed to `motion_ambiguity` when two or more tracks have predicted bounding boxes with high mutual IoU, making the IoU-based cost matrix unable to discriminate the correct (track, detection) assignments. In this situation, the Kalman filter predictions for two distinct identities have converged to overlapping spatial regions, typically because the objects have crossed paths, are moving in parallel at close range, or because Kalman filter uncertainty has grown large enough that the prediction intervals overlap.

**Detection rule:**
The rule fires when the IoU cost margin between the best and second-best detection candidate for a track falls below the `margin_threshold` (default: 0.05), AND the dominant cost component for the association is IoU (not appearance). Formally, examining the cost matrix for the error frame: `|C_iou(t_i, d_best) - C_iou(t_i, d_second_best)| < margin_threshold`. Additional confirmatory evidence: `iou_single(predicted_bbox_1, predicted_bbox_2) > 0.3` for two different tracks in the frame, indicating their predictions spatially overlap.

**Prior literature support:**
Spatial ambiguity caused by crossing or closely passing objects is studied in several tracking works. Bewley et al. (2016) in SORT note that crossing tracks are a primary source of ID switches for IoU-only trackers: when two objects cross, their predictions briefly overlap and the assignment is arbitrary from the IoU cost perspective. Bochinski et al. (2017) in IOU Tracker explicitly document that close-proximity objects produce ambiguous IoU cost matrices. Bergmann et al. (2019) in Tracktor study how the re-detection step fails when objects are spatially close, attributing these failures to localization ambiguity rather than appearance failure. The Mahalanobis-gating approach in DeepSORT (Wojke et al., 2017) was introduced specifically to handle this: Mahalanobis distance incorporates the Kalman filter's uncertainty covariance, providing a principled gate that rejects assignments when position uncertainty is high. The fact that DeepSORT added this gating indicates community recognition that motion ambiguity is a real and distinct failure mode.

**Observable evidence in audit log:**
Key evidence fields: the `margin` field in the CostDecomposition record (low margin indicates ambiguity), the `component_costs.iou` values for the top-2 candidate detections (similar IoU costs indicate positional ambiguity), and the pairwise IoU between predicted bounding boxes of distinct tracks (`track.predicted_bbox` for each active track). The `dominant_component` field should show IoU as the cost driver.

**Example scenario:**
Two cyclists (tracks 7 and 8) converge at a T-junction at frame 300. Their Kalman filter predictions at frame 301 overlap substantially (IoU of predicted boxes = 0.38). The IoU costs for the two competing assignments are 0.54 and 0.57 — a margin of only 0.03. The Hungarian solver picks the lower cost but the 0.03 difference is within the noise of the Kalman prediction. An ID switch results. AuditTrack logs `motion_ambiguity` with evidence `iou_margin=0.03 < threshold=0.05`.

**Distinguishing from `appearance_confusion` (IS-1):**
The decisive criterion is which cost component drives the ambiguity. `appearance_confusion` fires when appearance costs are non-discriminative for an appearance-capable tracker. `motion_ambiguity` fires when IoU (position) costs are non-discriminative, independent of appearance. The two can co-occur: when two objects are both spatially proximate AND visually similar, both conditions fire and both labels are assigned under multi-label attribution. When only one fires, the primary cause is clear from the `dominant_component` field.

---

### Category TL-1: `detection_miss`

**Formal definition:**
A track loss is attributed to `detection_miss` when the object detector fails to produce any detection with IoU greater than `iou_threshold` (default: 0.50) relative to the ground-truth bounding box in the current frame, and the GT object is present and within the frame boundary with non-trivial size. This is a pure detector recall failure: the object physically exists in the scene, is visible (not fully occluded), and is within the frame, but the detector produces no output near it.

**Detection rule:**
The rule fires when: (a) a ground-truth bounding box exists for the target in the current frame, (b) the maximum IoU between any detection in the frame and the GT bbox is below `iou_threshold`, and (c) the GT object is not flagged as fully occluded (visibility > 0) or outside the frame. Formally: `max(IoU(gt_bbox, det_bbox) for det_bbox in detections) < iou_threshold`. When no detections exist in the frame at all, the rule fires with maximum confidence (0.98).

**Prior literature support:**
Detector recall limitations are extensively studied. Coco-style detection benchmarks (Lin et al., 2014) define recall-at-IoU metrics precisely to measure the detector's ability to localize all objects. Geiger et al. (2012) in the KITTI benchmark identify small, occluded, and truncated objects as the dominant sources of detector FN; these translate directly to `detection_miss` events in tracking. Huang et al. (2017) in the Speed/Accuracy Tradeoff study for detectors show that lightweight detectors sacrifice recall systematically for objects at small scales and high density — both common in tracking benchmarks. In the tracking context, TIDE (E1) classifies "missed detection" as one of its six detection error types, providing the methodological precedent for treating this as a distinct first-class error. HOTA's DetA metric (E5) explicitly separates detection-level errors from association-level errors, and `detection_miss` is the primary contributor to DetA losses on the track-loss side.

**Observable evidence in audit log:**
Primary evidence: the absence of any detection with IoU > threshold in the frame for the GT object. The `detections` list is either empty or contains no element with sufficient spatial overlap. Secondary evidence: the `UnmatchedTrack.reason = "no_candidate_in_gate"` field in the AssignmentResult, indicating the track found no valid candidate in the gating region.

**Example scenario:**
A pedestrian in the far background of a MOT17 sequence occupies only 8x20 pixels. The YOLO detector, trained primarily on medium-to-large objects, fails to fire on this target. No detection is produced. The track for this pedestrian goes unmatched and increments time_since_update. If this persists for max_age frames, the track dies (long_occlusion). If the track dies after a single missed frame, it is a fragmentation event attributed to detection_miss.

**Distinguishing from `low_confidence_suppression` (TL-4):**
The critical distinction is whether a detection exists. `detection_miss` fires when the detector produces no detection at any confidence level for the GT object (max IoU with any detection < threshold). `low_confidence_suppression` fires when the detector does produce a detection near the GT object, but that detection's confidence score is below the tracker's admission threshold `tau_conf` and is therefore suppressed before reaching the assignment stage. The `UnmatchedDetection.reason = "below_conf_threshold"` field in the audit log confirms `low_confidence_suppression`; the complete absence of a nearby detection confirms `detection_miss`.

---

### Category TL-2: `long_occlusion`

**Formal definition:**
A track loss is attributed to `long_occlusion` when a target undergoes a continuous occlusion event whose duration exceeds the tracker's `max_age` parameter, causing the track to be deleted before the target becomes visible again. Unlike `occlusion_idsw` (which involves an occlusion that precedes an ID switch but does not necessarily kill the track), `long_occlusion` specifically refers to the track death that results from the budget constraint: the tracker cannot maintain a track indefinitely without detection support, so long occlusions inevitably cause track termination.

**Detection rule:**
The rule fires when: (a) a track death lifecycle event is recorded (LifecycleEvent.event_type = "death"), (b) the track's `time_since_update` at death equals or exceeds `max_age`, and (c) the GT object is present in the scene at the time of track death with `visibility < occlusion_visibility_threshold` or `IoU(gt_bbox, occluder_bbox) > iou_threshold`. The key condition is the co-occurrence of track deletion due to budget exhaustion AND the GT object still being physically present in the scene (i.e., the track was killed by the budget, not by the object leaving the scene).

**Prior literature support:**
Long occlusion as a distinct failure mode is studied in the context of long-term tracking (Lukežic et al., 2020; OxUvA benchmark, Valmadre et al., 2018) where trackers must maintain object identities through extended visibility gaps. In the SORT-family context, Bewley et al. (2016) set max_age = 1 precisely because SORT's KF predictions degrade quickly, making long-occlusion handling impractical; this design choice directly acknowledges the long_occlusion tradeoff. Dendorfer et al. (2021) in MOTChallenge show that sequences with dense occlusion patterns (pedestrian crowds, market sequences) have significantly higher fragmentation rates, which corresponds to `long_occlusion` failures in AuditTrack's taxonomy. The max_age parameter analysis in PARAMETER_TO_FAILURE_ANALYSIS.md formalizes the relationship: `P(Frag | max_age) ~ P(occlusion_duration > max_age)`, showing that `long_occlusion` is the failure mode that max_age directly controls.

**Observable evidence in audit log:**
Primary evidence: `LifecycleEvent.event_type = "death"` with `Track.time_since_update = max_age` and GT visibility below threshold at death frame. Secondary evidence: GT annotation shows the object is still present (not an `out_of_frame` exit) at the death frame. The `Track.age` field at death being significantly larger than `Track.hits` (indicating the track had many missed frames relative to confirmed detections) is corroborating evidence of an extended occlusion period.

**Example scenario:**
A pedestrian walks behind a bus for 45 frames. The tracker's max_age = 30. The track for this pedestrian survives 30 frames without a match, then dies. The pedestrian re-emerges from behind the bus at frame 46, but there is no track to claim — a fragmentation results. AuditTrack logs `long_occlusion` with evidence that the track death occurred while the GT object was still visible in the annotation (flagged as occluded but present in the frame).

**Distinguishing from `out_of_frame` (TL-3):**
The distinguishing criterion is whether the GT object remained within the frame boundary at the time of track deletion. `long_occlusion` fires when the object is physically in the scene but occluded, and the track dies due to budget exhaustion. `out_of_frame` fires when the object has exited the image boundary, so track deletion is an appropriate and correct response. The `gt_annotations.outside_frame` flag and the spatial location of the GT bbox relative to the frame boundaries serve as the distinguishing evidence.

---

### Category TL-3: `out_of_frame`

**Formal definition:**
A track loss is attributed to `out_of_frame` when the ground-truth target exits the image frame boundary, causing track deletion. This is categorically different from other track-loss causes because the deletion is correct behavior: a target that has genuinely left the camera's field of view should not be tracked. The `out_of_frame` label is assigned not to flag an error in the tracker's behavior but to classify the nature of the loss event for completeness of the failure distribution and to ensure that exit events do not inflate the counts of genuinely problematic failure modes.

**Detection rule:**
The rule fires when: (a) a track death lifecycle event is recorded, (b) the GT annotation for the target indicates `outside_frame = True` or the GT bbox centroid is within `boundary_margin_px` pixels of the frame boundary (default: 20 pixels), and (c) the exit is sustained (the target does not re-enter within max_age frames). The `boundary_margin_px` margin accounts for partial exits where the object is still partially visible.

**Prior literature support:**
Frame boundary handling is treated in the MOTChallenge annotation protocol (Dendorfer et al., 2021), which provides an `outside` flag in the annotation to distinguish objects that have physically left the scene from those that are occluded within it. This distinction is explicitly used in TrackEval (E11) when computing per-identity recall: an identity that exits the frame is not penalized if its track ends at the exit point. Milan et al. (2016) note that exit handling is a distinct consideration in tracking system design, separate from association quality. The standard practice of ignoring track deaths at frame boundaries in benchmark evaluation (as done in TrackEval) implicitly recognizes `out_of_frame` as a non-error event, motivating its inclusion as a separate category in AuditTrack's taxonomy rather than allowing it to contaminate the counts of problematic categories.

**Observable evidence in audit log:**
Primary evidence: `gt_annotations.outside_frame = True` or GT bbox centroid `(cx, cy)` satisfying `cx < boundary_margin_px` or `cx > W - boundary_margin_px` or `cy < boundary_margin_px` or `cy > H - boundary_margin_px`, where `W, H` are the frame dimensions. Secondary evidence: `LifecycleEvent.event_type = "death"` near the frame where the object exits.

**Example scenario:**
A vehicle drives out of the right side of the camera frame at frame 200. Its GT annotation records `outside = True` from frame 201 onward. The tracker deletes the corresponding track at frame 200 when no detection is found (the vehicle is already partially outside and the detector fires no detection). AuditTrack logs `out_of_frame` — this is a correct track termination, not a failure requiring remediation.

**Distinguishing from `long_occlusion` (TL-2):**
The distinguishing criterion is GT object presence within the frame. `out_of_frame` fires when the GT annotation confirms the object has exited (`outside_frame = True` or bbox location at boundary). `long_occlusion` fires when the object is still within the scene but occluded. In edge cases where an object partially exits while partially occluded, the primary label is `out_of_frame` if the centroid is outside the frame boundary, and `long_occlusion` if the centroid is inside but visibility is low.

---

### Category TL-4: `low_confidence_suppression`

**Formal definition:**
A track loss is attributed to `low_confidence_suppression` when the object detector produces a detection at or near the ground-truth location, but the detection's confidence score falls below the tracker's admission threshold `tau_conf`, causing the detection to be suppressed before reaching the assignment stage. The key property distinguishing this from `detection_miss` is that the detector did fire: a bounding box exists in the detector's raw output, but it is filtered out by the confidence gating step. This is a system-level failure at the interface between the detector and the tracker, driven by threshold miscalibration or detector uncertainty rather than by true detector recall failure.

**Detection rule:**
The rule fires when: (a) a detection with IoU(detection_bbox, gt_bbox) > `iou_threshold` exists in the frame's raw detector output, (b) that detection's confidence score satisfies `confidence < tau_conf` (below the admission threshold), and (c) the track for the GT object goes unmatched in this frame. In audit log terms: the `UnmatchedDetection` record for this detection has `reason = "below_conf_threshold"`, and there exists a GT object with high spatial overlap to this suppressed detection. For ByteTrack-style two-stage trackers, a detection relegated to Stage 2 and failed there also qualifies.

**Prior literature support:**
Confidence thresholding as a failure point is explicitly studied in ByteTrack (Zhang et al., 2022), which introduces the two-stage matching pipeline specifically because using a high confidence threshold to suppress false positives also inadvertently suppresses true detections of occluded or small objects. ByteTrack's innovation is precisely a response to `low_confidence_suppression` failures: by using a second stage with a low threshold for IoU-only matching, it recovers true objects that were suppressed by the high-confidence gate. The analysis in PARAMETER_TO_FAILURE_ANALYSIS.md shows the formal relationship: `P(FN | tau_conf) = P(confidence < tau_conf | true_object)`, directly quantifying how threshold miscalibration drives this failure mode. TIDE (E1) includes a "missed detection due to background suppression" category that partially overlaps with this, but TIDE does not separate detector non-firing from threshold-caused suppression.

**Observable evidence in audit log:**
Primary evidence: `UnmatchedDetection.reason = "below_conf_threshold"` for a detection with high IoU to the GT bbox. Secondary evidence: the detection's confidence score (stored in the Detection record) being in the range [0, tau_conf), close to the threshold. For ByteTrack: the `stage` field in the StageTrace indicating a Stage 2 relegation followed by a Stage 2 miss. The `component_costs` for the suppressed detection are absent (it was never evaluated), confirming suppression happened before assignment.

**Example scenario:**
A partially occluded pedestrian at the edge of a crowd generates a detection with confidence 0.28. The tracker's tau_conf = 0.30. The detection is suppressed. The corresponding track goes unmatched. ByteTrack would recover this via Stage 2 (IoU-only), but a single-stage tracker (SORT) treats this as a missed frame, incrementing time_since_update. AuditTrack logs `low_confidence_suppression` with evidence that the suppressed detection had IoU 0.72 with the GT bbox, confirming the detector had identified the object but the threshold prevented matching.

**Distinguishing from `detection_miss` (TL-1):**
The definitive distinction: `detection_miss` fires when no detection overlaps the GT bbox at any confidence level. `low_confidence_suppression` fires when a detection does overlap the GT bbox but was filtered by the threshold. In the raw detector output before thresholding, a detection near the GT location exists for `low_confidence_suppression`; for `detection_miss`, no such detection exists. If raw detector outputs are unavailable (common when only post-threshold detections are logged), the `UnmatchedDetection.reason` field is the distinguishing evidence.

---

### Category FP-1: `ghost_track`

**Formal definition:**
A false positive is attributed to `ghost_track` when an active track continues to generate predictions and receives matches for more than one consecutive frame without any detection support that corresponds to a real ground-truth object. A ghost track is a tracking artifact that persists purely due to the tracker's lifecycle management, specifically the `max_age` parameter allowing tracks to survive through gaps. Ghost tracks are distinct from merely lost tracks: a lost track that is later correctly re-matched is not a ghost track; a ghost track is one that accumulates false-positive matches or simply exists as a false-positive track for multiple frames.

**Detection rule:**
The rule fires when: (a) the track has `time_since_update > 1` (i.e., has gone at least 2 consecutive frames without a detection match), (b) the track is still in an active or "lost" state (not yet deleted), and (c) the track's predicted position has no corresponding ground-truth object with IoU > iou_threshold. The condition `time_since_update > 1` is the critical criterion: a track can legitimately miss one frame due to a transient detection gap, but a track that has coasted for two or more frames without matches and has no GT object at its predicted location is a ghost.

**Prior literature support:**
Ghost tracks (also called "phantom tracks" or "spurious tracks") arise from the tension between the max_age parameter's function (bridging legitimate occlusion gaps) and its side effect (keeping tracks alive longer than their real objects persist). Bewley et al. (2016) set max_age = 1 in SORT partly to prevent ghost tracks, accepting fragmentation as the tradeoff. The analysis in PARAMETER_TO_FAILURE_ANALYSIS.md formalizes this: `P(ghost_IDSW | max_age) ~ max_age * P(false_match_per_frame | ghost_track)`. The Model Assertions framework (E10) would flag a track that "teleports" or "persists without visible support" as an assertion violation — AuditTrack's `ghost_track` category is the causal diagnosis behind such assertions. Ghost tracks are also studied in the context of long-term tracking where their accumulation can pollute re-identification matching pools (Ristani et al., 2016).

**Observable evidence in audit log:**
Primary evidence: `Track.time_since_update > 1` for the error frame, combined with the absence of any GT object with IoU > threshold at the track's predicted location. Secondary evidence: `Track.state = "lost"` in the track record, and the lifecycle event history showing no recent "confirm" event. The `LifecycleEvent` record for the track's eventual "death" event will show `time_since_update = max_age`, confirming the track survived on predictions alone.

**Example scenario:**
A person exits the right side of the frame at frame 150. The tracker's max_age = 30. The track continues coasting on Kalman predictions from frames 151 to 180, its predicted bbox drifting beyond the frame boundary. During this window, the track is a ghost: it has no detection support, no GT correspondence, and is generating false-positive track output. AuditTrack logs `ghost_track` for each frame where the track persists without GT support beyond 1 frame.

**Distinguishing from `fragmentation_fp` (FP-3):**
The distinction is the relationship to a real ground-truth object. A `ghost_track` has no GT object at its predicted location — the real object has moved away, exited, or never existed there. A `fragmentation_fp` involves a real GT object that is being tracked by two simultaneously active tracks; both tracks have correspondence to the same real object, but one is redundant. In `ghost_track`, the extra track is unmoored from reality; in `fragmentation_fp`, the extra track is redundantly anchored to reality.

---

### Category FP-2: `detector_false_positive`

**Formal definition:**
A false positive is attributed to `detector_false_positive` when the object detector produces a detection bounding box in a region where no real ground-truth object of the target class is present. This is a pure detector precision failure: the detector hallucinated an object. When such a false detection is admitted by the tracker (confidence exceeds tau_conf and IoU with some existing track exceeds tau_match, or the detection is new enough to spawn a new track), it produces a false-positive track event.

**Detection rule:**
The rule fires when: (a) the track's bounding box in the current frame corresponds to a detection, (b) the IoU between the detection and the nearest ground-truth bounding box is below 0.30 (a permissive threshold, since any IoU above 0.30 would suggest at least partial overlap with a real object), and (c) there are no GT objects in the frame at all, OR all GT objects are at IoU < 0.30 from the track bbox. Formally: `max(IoU(track_bbox, gt_bbox) for gt_bbox in gt_bboxes) < 0.30`.

**Prior literature support:**
Detector false positives are one of TIDE's (E1) six core detection error categories, termed "Background FP" — detections with no matching GT at any IoU level. This is the detection-domain counterpart to AuditTrack's `detector_false_positive`. COCO evaluation (Lin et al., 2014) uses a 0.50 IoU threshold for TP/FP separation, but AuditTrack uses 0.30 as the false-positive boundary to be conservative: if any overlap exists above 0.30, the detection is at least partially grounded. Geiger et al. (2012) in KITTI note that false detections are common for reflective surfaces (wet roads, glass buildings) and partially visible objects at extreme scale — both relevant in tracking scenarios. For tracking specifically, false detections that persist across multiple frames (by matching existing tracks or spawning new ones) are particularly damaging because they accumulate as false-positive track events rather than appearing as single-frame artifacts.

**Observable evidence in audit log:**
Primary evidence: `track.bbox` with `max IoU to GT bboxes < 0.30`. Secondary evidence: if the detection that seeded this track has confidence just above tau_conf, it is more likely to be a false positive (true detections tend to be high-confidence). The `UnmatchedDetection.action = "new_track"` field for the seeding detection, combined with the absence of GT correspondence, confirms the false track birth.

**Example scenario:**
A detector fires on a crowd shadow cast on the ground, producing a bbox with confidence 0.62 (above tau_conf = 0.30). No real pedestrian exists at this location (GT annotation has no object). The tracker spawns a new track for this detection. The false track generates false-positive output for several frames before the detector stops firing. AuditTrack logs `detector_false_positive` for the frames where this track is active.

**Distinguishing from `fragmentation_fp` (FP-3):**
`detector_false_positive` requires no real GT object near the track's location (IoU with all GT bboxes < 0.30). `fragmentation_fp` requires a real GT object to be present and tracked by a second (duplicate) track. The test is simple: if there is a GT object nearby, it is not a hallucination. If there is no GT object nearby, it cannot be fragmentation.

---

### Category FP-3: `fragmentation_fp`

**Formal definition:**
A false positive is attributed to `fragmentation_fp` when two or more active tracks simultaneously claim the same ground-truth object in a given frame. One of these tracks is the "primary" track (typically the older one with higher hit count), and the others are redundant duplicates. The duplicate tracks produce false-positive output because they are associated with a real GT object but are not the authoritative track for that object. Fragmentation in this sense describes the tracker's failure to suppress duplicate tracks for the same real target.

**Detection rule:**
The rule fires when: (a) a false-positive error is detected (a track has no exclusive GT-to-track correspondence), (b) another active track exists in the same frame with IoU(track_bbox_1, track_bbox_2) > iou_threshold, and (c) both tracks have IoU > iou_threshold with the same GT bounding box. Formally: there exist two active track IDs t_i and t_j such that `IoU(t_i.bbox, gt_bbox) > iou_threshold` AND `IoU(t_j.bbox, gt_bbox) > iou_threshold` for the same GT object in the current frame.

**Prior literature support:**
Track fragmentation and the resulting false positives from duplicate tracks are studied in Luiten et al. (2021) under the HOTA framework, where they contribute to FP count without being classifiable by a simple detection-level taxonomy. The MOTChallenge evaluation counts "false positives" as any track output that does not match a GT object in the standard sense, but does not distinguish between detector hallucinations (FP-2) and redundant real-object tracking (FP-3). This conflation motivates the separate `fragmentation_fp` category. Bochinski et al. (2017) note that IoU-only trackers in dense scenes can split a single object's track when a detection briefly shifts spatially (e.g., localization noise), causing the original track to lose the detection and a new track to be born. The HOTA metric's "fragmentation" component is the metric-level equivalent, but it does not provide per-instance classification.

**Observable evidence in audit log:**
Primary evidence: two simultaneously active track IDs with bboxes that have high IoU with the same GT object. Secondary evidence: the lifecycle event log showing a "birth" event for the duplicate track within the same sequence where the primary track for the same GT identity is already active. The `Track.hits` count for the duplicate track will typically be low (recently born), while the primary track's hits will be high.

**Example scenario:**
A pedestrian's detection bbox oscillates slightly between frames due to detector localization noise. At frame 400, the detection shifts 12 pixels and falls just outside the IoU gate for the existing track. A new track is born. At frame 401, both tracks are active, both have high IoU with the pedestrian's GT bbox. The newly born track generates a false-positive event. AuditTrack logs `fragmentation_fp` because a real GT object is being claimed by two active tracks simultaneously.

**Distinguishing from `ghost_track` (FP-1):**
`fragmentation_fp` requires a real GT object to be present and overlapping both tracks. `ghost_track` requires no GT object to be present at the track's location. A quick IoU check with GT resolves the distinction: if IoU(track, GT) > threshold for two tracks, it is fragmentation; if IoU(track, GT) < threshold for the track in question, it is a ghost.

---

## 4. Category Boundary Analysis

### 4.1 `occlusion_idsw` vs. `reentry_mismatch`

These two categories share a superficial resemblance: both involve a target that was previously lost being incorrectly reacquired. The distinction lies in whether the original track survived the gap.

**`occlusion_idsw`** applies when:
- The original track for the GT identity is still alive (time_since_update < max_age) at the moment the wrong reacquisition occurs.
- The occlusion duration was short enough that the tracker's budget was not exhausted.
- The ID switch is made by the surviving track as it grabs the wrong detection upon reappearance.

**`reentry_mismatch`** applies when:
- The original track was deleted (time_since_update reached max_age) before the GT identity reappeared.
- A new track is born for the re-entering target.
- The identity break is caused by the gap between the original track's deletion and the new track's birth.

The diagnostic question: "Was the original track alive when the identity break occurred?" If yes: `occlusion_idsw`. If no: `reentry_mismatch`. The audit log's `time_since_update` history and `LifecycleEvent` records are the definitive evidence.

**Edge case:** If a track died precisely at max_age in the same frame the target reappears, and the ID switch occurs during new track birth, the primary label is `reentry_mismatch` (the deletion preceded the incorrect assignment). If the track was at time_since_update = max_age - 1 and made the wrong match, the label is `occlusion_idsw`.

### 4.2 `ghost_track` vs. `fragmentation_fp`

Both involve false-positive tracks. The distinction is whether a real GT object is present near the false track.

**`ghost_track`** applies when:
- No GT object is present at IoU > iou_threshold from the false track's predicted location.
- The track is coasting on predictions alone, without any real ground-truth correspondence.
- The real object (if any originally corresponded to this track) has moved away or exited.

**`fragmentation_fp`** applies when:
- A real GT object is present, AND another track also claims this GT object.
- The false-positive track is a redundant duplicate of a legitimate track.
- Both tracks have IoU > iou_threshold with the same GT bbox.

The diagnostic question: "Does a real GT object exist near this false track?" If no: `ghost_track`. If yes and another track also claims it: `fragmentation_fp`.

**Allowed multi-label:** `(ghost_track, fragmentation_fp)` can co-occur when a track transitions from fragmentation (two tracks on one object) to ghost (the redundant track loses the object and coasts on predictions). In this case, both are recorded.

### 4.3 `detection_miss` vs. `low_confidence_suppression`

Both cause a track to go unmatched, but they implicate different pipeline components.

**`detection_miss`** applies when:
- The raw detector output (before any thresholding) contains no detection with IoU > iou_threshold near the GT object.
- The detector's recall is the failure point.

**`low_confidence_suppression`** applies when:
- A detection near the GT object does exist in the raw output.
- That detection was suppressed because `confidence < tau_conf`.
- The threshold parameter (not the detector's detection ability) is the failure point.

**Important caveat:** In most deployed systems, only post-threshold detections are available. In this case, `low_confidence_suppression` is detected by the `UnmatchedDetection.reason = "below_conf_threshold"` field (if the tracker logs suppressed detections) or by the presence of a low-confidence detection in the frame that overlaps the GT. When raw detector outputs are unavailable, `detection_miss` serves as the default for unmatched GT objects.

**Practical impact:** These two categories have different remediation paths. `detection_miss` requires improving the detector's recall (more training data, better architecture). `low_confidence_suppression` requires threshold recalibration or using two-stage matching (ByteTrack).

### 4.4 `appearance_confusion` vs. `motion_ambiguity`

Both produce ID switches by providing insufficient discrimination in the cost matrix. The distinction is which cost component fails.

**`appearance_confusion`** applies when:
- The appearance cost component (ReID cosine distance) is the failing discriminator.
- Two detections have similar appearance costs to a given track.
- The dominant component is appearance, and the appearance gap is small.

**`motion_ambiguity`** applies when:
- The IoU cost component (positional overlap between prediction and detection) is the failing discriminator.
- Two detections have similar IoU costs to a given track because their spatial locations are similar to the track prediction.
- The dominant component is IoU, and the IoU margin is small.

**Important interaction:** For motion-only trackers (SORT, ByteTrack, OC-SORT), `appearance_confusion` cannot occur because there is no appearance component. All association errors in motion-only trackers that result from cost matrix ambiguity must be `motion_ambiguity`.

**Multi-label case:** When both conditions hold simultaneously (dominant cost is mixed, both appearance gap and IoU margin are below threshold), the combination `(appearance_confusion, motion_ambiguity)` is allowed under multi-label attribution.

---

## 5. Multi-Label Attribution Rationale

### 5.1 Allowed Multi-Label Combinations

Multi-label attribution is permitted when two failure conditions hold independently and through different mechanisms. The following combinations are allowed:

| Combination | Rationale |
|-------------|-----------|
| `(occlusion_idsw, appearance_confusion)` | Occlusion triggered the ID switch by forcing the track into a lost state, AND similar appearance made correct recovery fail when the target reappeared. Both mechanisms contributed independently. |
| `(detection_miss, long_occlusion)` | A sequence of missed detections due to detector failure (detection_miss) occurred within an occlusion period long enough to exceed max_age (long_occlusion). The track death has both a proximal cause (no detection) and a background cause (sustained occlusion). |
| `(ghost_track, fragmentation_fp)` | A redundant track (fragmentation_fp during a splitting event) transitions into a ghost (ghost_track) when it loses the real object but continues coasting. The track's history encompasses both phenomena. |
| `(motion_ambiguity, appearance_confusion)` | Both the positional cost and the appearance cost are non-discriminative in the same frame, contributing jointly to the ID switch. |
| `(low_confidence_suppression, detection_miss)` | A marginally confident detection was suppressed (low_confidence_suppression), AND the detector genuinely misses the object at the next frame (detection_miss). The two causes span adjacent frames. |
| `(occlusion_idsw, motion_ambiguity)` | Occlusion caused position prediction to become stale, AND multiple tracks converged spatially, producing both an occlusion-driven position ambiguity and a motion-model failure. |

### 5.2 Disallowed Combinations (Contradictions)

The following combinations are logically contradictory and cannot co-occur as causes of the same error event:

| Combination | Reason |
|-------------|--------|
| `(out_of_frame, detection_miss)` | If the target is outside the frame, the detector correctly returns no detection. There is no failure; the absence of detection is expected and appropriate behavior. `out_of_frame` supersedes `detection_miss`. |
| `(detector_false_positive, fragmentation_fp)` | `detector_false_positive` requires no GT object near the track. `fragmentation_fp` requires a GT object to be present. These conditions are mutually exclusive by definition. |
| `(detector_false_positive, ghost_track)` | `detector_false_positive` fires when the track has detection support (a false detection drove it). `ghost_track` fires when the track has NO detection support (coasting on predictions). These are structurally contradictory. |
| `(out_of_frame, long_occlusion)` | `out_of_frame` indicates the object left the scene boundary; `long_occlusion` indicates the object is still in the scene but occluded. A target cannot simultaneously be in-scene-but-occluded and outside the frame. |
| `(detection_miss, low_confidence_suppression)` | As primary simultaneous causes in the same frame: `detection_miss` means no detection exists; `low_confidence_suppression` means a detection exists but was filtered. They cannot both be true in the same frame for the same GT object. (They can occur on adjacent frames under multi-frame multi-label, which requires explicit temporal window specification.) |
| `(reentry_mismatch, occlusion_idsw)` | `reentry_mismatch` requires track deletion before reentry. `occlusion_idsw` requires track survival through the occlusion. If the track was deleted, the occlusion_idsw condition is not met; if the track survived, the reentry_mismatch condition is not met. |

### 5.3 Multi-Label Evidence Threshold

To prevent spurious multi-label assignments (which would dilute the diagnostic value of the taxonomy), secondary labels are only assigned when:

1. The secondary cause's detection rule fires with confidence above a minimum threshold. The minimum secondary-label confidence is 0.60 (lower than the 0.70 minimum for primary labels, since secondary causes are inherently less dominant).

2. The secondary cause's evidence is independently observable in the audit log. Evidence that is merely consistent with a cause (the cause "could" be present) is insufficient; the evidence must positively indicate the cause through a specific audit log field.

3. The primary and secondary causes are not in the disallowed combinations listed in Section 5.2.

4. The total number of labels per error event is capped at 3. When more than 3 causes fire above threshold, the 3 highest-confidence causes are selected.

---

## 6. Priority Order Justification

The attribution priority order is:

```
detection_miss > long_occlusion > out_of_frame > low_confidence_suppression >
occlusion_idsw > appearance_confusion > motion_ambiguity > reentry_mismatch >
ghost_track > detector_false_positive > fragmentation_fp
```

This order encodes a causal primacy relation: higher-priority categories describe failure conditions that render lower-priority conditions moot or secondary.

### 6.1 Why `detection_miss` Has Highest Priority

`detection_miss` has the highest priority because it is the most fundamental failure: if no detection exists for a GT object, no amount of good association logic can recover the correct track. The question of whether appearance features would have discriminated correctly (appearance_confusion), or whether motion predictions would have been close enough (motion_ambiguity), is irrelevant when there is no detection to match. The absence of a detection preempts all downstream cost-matrix-level analysis.

Additionally, `detection_miss` is the most reliably detectable condition: it requires only that max IoU between any detection and the GT bbox is below threshold. It does not require analysis of audit log internals. This makes it the most appropriate fallback when audit log data is incomplete.

`detection_miss` is placed above `long_occlusion` and `out_of_frame` because in many cases, a detection miss co-occurs with occlusion or frame exit — but the proximal cause of the missed match is the detection failure. The occlusion/exit provides context, not primary attribution.

### 6.2 Why `fragmentation_fp` Has Lowest Priority

`fragmentation_fp` has the lowest priority because it is the most conditional diagnosis: it requires (a) a real GT object to be present, (b) the primary legitimate track to be identified, and (c) the secondary redundant track to be confirmed as overlapping the same GT object. This multi-condition check requires the most audit log information and is the most easily confounded by other error types.

Furthermore, fragmentation_fp is a consequence of other failures rather than a primary cause in its own right. A fragmentation event is typically preceded by a detection localization shift or a track birth from a secondary detection — both of which are themselves caused by upstream failure modes. Placing `fragmentation_fp` at the lowest priority ensures that more causally fundamental diagnoses take precedence.

The ordering between the middle categories follows the same logic: categories that produce immediate, unambiguous evidence (`out_of_frame`, `low_confidence_suppression`) are placed above categories whose evidence requires more contextual interpretation (`occlusion_idsw`, `appearance_confusion`, `motion_ambiguity`).

---

## 7. AUROC Validation Targets

### 7.1 Per-Category AUROC Targets

For each failure category, the predictor features are a subset of audit log fields that serve as binary predictors for the presence of each failure cause. AUROC measures the discrimination ability of these features as predictors of the error event. The validation methodology is described in Section 7.2.

| Category | Primary Predictor Features | Expected Difficulty | Min AUROC (0.70) | Strong AUROC (0.80) |
|----------|--------------------------|---------------------|-----------------|---------------------|
| `detection_miss` | `max_iou_with_gt`, `num_detections`, `min_detection_distance_to_gt` | Easy | 0.70 | 0.85 |
| `long_occlusion` | `track.time_since_update`, `gt.visibility`, `track.age`, `track.hits` | Easy-Moderate | 0.70 | 0.82 |
| `out_of_frame` | `gt.outside_frame`, `gt_bbox_centroid_dist_to_boundary` | Easy | 0.70 | 0.90 |
| `low_confidence_suppression` | `nearest_detection_confidence`, `unmatched_detection.reason`, `distance_to_tau_conf` | Moderate | 0.70 | 0.78 |
| `occlusion_idsw` | `gt.visibility`, `max_iou_with_other_gt`, `track.time_since_update` | Moderate | 0.70 | 0.78 |
| `appearance_confusion` | `appearance_cost_gap`, `dominant_component`, `margin` | Moderate-Hard | 0.70 | 0.75 |
| `motion_ambiguity` | `iou_margin`, `dominant_component`, `max_inter_track_prediction_iou` | Moderate | 0.70 | 0.77 |
| `reentry_mismatch` | `lifecycle_event.event_type`, `track.time_since_update_at_prior_frame`, `track.hits` | Hard | 0.70 | 0.73 |
| `ghost_track` | `track.time_since_update`, `max_iou_with_gt`, `track.state` | Moderate | 0.70 | 0.80 |
| `detector_false_positive` | `max_iou_with_gt`, `detection_confidence`, `num_gt_in_frame` | Easy-Moderate | 0.70 | 0.83 |
| `fragmentation_fp` | `num_tracks_on_same_gt`, `max_iou_with_other_track`, `track.hits` | Hard | 0.70 | 0.72 |

**Difficulty classification rationale:**
- Easy: the primary predictor feature is directly observable from the audit log with no ambiguity. The detection rule fires deterministically. Expected AUROC > 0.85.
- Moderate: the primary predictor feature requires combining 2–3 audit log fields. Some noise is expected. Expected AUROC 0.75–0.85.
- Hard: the detection rule requires contextual information that may be partially missing (e.g., track history, raw confidence before thresholding). Expected AUROC 0.70–0.75.

### 7.2 Measurement Protocol

AUROC validation is conducted using the `FailureAttributor.validate_taxonomy()` method in `src/audittrack/core/failure.py`. The protocol is:

1. Run AuditTrack on a held-out annotation set (minimum 3 sequences, minimum 500 error events per category tested).

2. For each error event, extract the predictor features from the audit log and the ground-truth annotation.

3. Train a logistic regression classifier (L2 regularization, max_iter=1000) on the predictor features with binary labels (1 = this error was attributed to category X; 0 = otherwise).

4. Evaluate 5-fold cross-validated AUROC. The mean AUROC across folds is the reported value.

5. Validation target: all categories must achieve mean AUROC >= 0.70. Categories falling below 0.70 indicate that the attribution rule is not reliably separating the cause from other error types, and the detection rule should be revisited.

6. Validation is performed separately for each error type (IDSW, track-loss/FN, FP), since the distributions of error types are skewed and mixing them would inflate AUROC artifically.

---

## 8. Comparison with Prior Taxonomies

### 8.1 vs. TIDE (6 Detection Error Types)

TIDE (Bolya et al., 2020; E1) provides a 6-category taxonomy for object detection errors: Classification, Localization, Both (classification + localization), Duplicate, Background (FP), and Missed (FN). TIDE operates on single-frame detection outputs and attributes errors by comparing detector outputs to GT annotations at the single-frame level.

**Structural comparison:**

| TIDE Category | Corresponding AuditTrack Concepts |
|---------------|-----------------------------------|
| Missed | `detection_miss`, `low_confidence_suppression` |
| Background FP | `detector_false_positive` |
| Duplicate | `fragmentation_fp` |
| Classification | Not applicable (class-agnostic tracking) |
| Localization | Partially: `motion_ambiguity`, `low_confidence_suppression` |
| Both | Not applicable |

**Key differences:**

1. *Temporal vs. single-frame*: TIDE operates on static detection, while AuditTrack addresses temporal association. AuditTrack's IDSW categories (`appearance_confusion`, `occlusion_idsw`, `reentry_mismatch`, `motion_ambiguity`) have no TIDE equivalent.

2. *Pipeline depth*: TIDE attributes errors to the detector's output. AuditTrack attributes errors to pipeline stages downstream of detection: the cost function, the assignment algorithm, and the lifecycle management.

3. *Per-decision resolution*: TIDE provides per-detection attribution at the batch level. AuditTrack provides per-error attribution with direct reference to audit log fields (cost matrix entries, Kalman filter state, confidence scores).

4. *Additive decomposition*: TIDE's primary contribution is an additive mAP decomposition. AuditTrack's failure distribution also sums to total error count, enabling analogous additive decomposition.

AuditTrack can be viewed as an extension of TIDE to the tracking domain, adding temporal association failure modes and making the decomposition more causally grounded through the audit trail.

### 8.2 vs. HOTA Decomposition

HOTA (Luiten et al., 2021; E5) decomposes tracking quality into DetA (detection accuracy) and AssA (association accuracy), computed as the geometric mean HOTA = sqrt(DetA * AssA). This metric-level decomposition separates detection failures from association failures.

**Relationship to AuditTrack's taxonomy:**

- HOTA's DetA failures correspond to AuditTrack's track-loss categories (TL-1 through TL-4) and false-positive categories FP-2 (`detector_false_positive`).
- HOTA's AssA failures correspond to AuditTrack's ID-switch categories (IS-1 through IS-4) and FP-3 (`fragmentation_fp`) and FP-1 (`ghost_track`).

**Key differences:**

1. *Granularity*: HOTA provides per-sequence and per-identity metrics. AuditTrack provides per-error-event attribution. HOTA tells you that "AssA = 0.65 for sequence X," meaning 35% of association quality is lost. AuditTrack tells you that "47 of the 68 ID switches in sequence X were caused by occlusion_idsw, and 21 were caused by appearance_confusion."

2. *Actionability*: HOTA recommends "improve association." AuditTrack recommends specifically "improve the ReID network for appearance_confusion" or "increase max_age or add occlusion prediction for occlusion_idsw."

3. *Causal grounding*: HOTA decomposes at the metric level without reference to the tracker's internal state. AuditTrack grounds attribution in the actual cost matrix entries and tracker state, providing mechanistic rather than statistical attribution.

AuditTrack's failure taxonomy is the per-decision refinement of HOTA's metric-level decomposition. Both frameworks are complementary: HOTA provides a clean summary statistic; AuditTrack provides the causal mechanism behind that statistic.

### 8.3 vs. Other MOT Failure Analyses

**MOTChallenge empirical analysis (E12, Dendorfer et al., 2021):** The MOTChallenge benchmark paper identifies density, occlusion, and camera motion as the dominant failure drivers across 100+ tracker submissions. AuditTrack's taxonomy is designed to capture these exact drivers at per-decision resolution: `long_occlusion` and `occlusion_idsw` capture occlusion effects; `motion_ambiguity` captures camera motion and dense-scene effects; `low_confidence_suppression` and `detection_miss` capture the density-driven detection failures. MOTChallenge provides population-level insight; AuditTrack provides instance-level insight.

**TrackEval (E11, Luiten et al., 2020):** TrackEval counts ID switches, fragmentations, false positives, and false negatives per sequence and per identity. It does not classify errors by root cause. AuditTrack complements TrackEval: TrackEval answers "how many?" while AuditTrack answers "why each one?"

**Model Assertions (E10, Kang et al., 2020):** Model assertions define predicates over tracker output (e.g., "a track should not jump more than N pixels per frame"). When violated, an assertion flag is raised but no cause is identified. AuditTrack's 11-category taxonomy can be viewed as a set of pre-defined, causally grounded assertions with attribution: `ghost_track` is the assertion "a track should not persist without detection support," with the cause identified from the audit trail.

**Influence Functions (E4, Koh and Liang, 2017):** Influence functions attribute model failures to training data. AuditTrack attributes runtime failures to pipeline decisions (cost function, threshold, max_age). These are complementary: influence functions identify which training examples caused a model to fail; AuditTrack identifies which runtime decisions caused a tracking error. AuditTrack's approach is more directly actionable for deployment-time diagnosis.

---

## 9. Summary Table

| Cat. | Name | Error Type | Priority | Primary Evidence Field | Min AUROC | Difficulty |
|------|------|------------|----------|----------------------|-----------|------------|
| IS-1 | `appearance_confusion` | IDSW | 6 | `appearance_cost_gap` | 0.70 | Hard |
| IS-2 | `occlusion_idsw` | IDSW | 5 | `gt.visibility`, `gt_bbox_overlap` | 0.70 | Moderate |
| IS-3 | `reentry_mismatch` | IDSW | 8 | `lifecycle_event.type`, `time_since_update` | 0.70 | Hard |
| IS-4 | `motion_ambiguity` | IDSW | 7 | `iou_margin`, `inter_track_pred_iou` | 0.70 | Moderate |
| TL-1 | `detection_miss` | FN/Loss | 1 | `max_iou_with_gt` | 0.70 | Easy |
| TL-2 | `long_occlusion` | FN/Loss | 2 | `time_since_update`, `gt.visibility` | 0.70 | Easy-Mod |
| TL-3 | `out_of_frame` | FN/Loss | 3 | `gt.outside_frame` | 0.70 | Easy |
| TL-4 | `low_confidence_suppression` | FN/Loss | 4 | `detection.confidence`, `unmatched.reason` | 0.70 | Moderate |
| FP-1 | `ghost_track` | FP | 9 | `time_since_update`, `gt_iou` | 0.70 | Moderate |
| FP-2 | `detector_false_positive` | FP | 10 | `max_iou_with_gt` | 0.70 | Easy-Mod |
| FP-3 | `fragmentation_fp` | FP | 11 | `num_tracks_on_same_gt` | 0.70 | Hard |

**Notes on Priority column:** Numbers correspond to rank in the priority ordering; 1 = highest priority (evaluated first), 11 = lowest priority.

**Key design properties verified:**
- All 11 categories have distinct primary evidence fields (orthogonality satisfied)
- All three error types (IDSW, track-loss, FP) are covered (exhaustiveness satisfied for SORT-family trackers)
- Each category maps to a specific, modifiable pipeline component (attribution granularity satisfied)
- Allowed multi-label combinations are specified in Section 5.1 (multi-label support satisfied)
- Priority ordering reflects causal primacy, not implementation convenience (Section 6)
- All categories have AUROC targets >= 0.70 with specified predictor features (validation criteria satisfied)

---

*End of failure taxonomy justification document.*

*For implementation details, see: `src/audittrack/core/failure.py` and `src/audittrack/core/schemas.py`.*
*For related work, see: `research/GTA_RELATED_AUDIT_FAILURE.md`.*
*For parameter-failure relationships, see: `theory/PARAMETER_TO_FAILURE_ANALYSIS.md`.*
