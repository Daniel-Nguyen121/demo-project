# AuditTrack Adapter Capability Registry

**Document type:** Adapter capability declaration schema, feature registry, and implementation guide
**Date:** 2026-04-25
**Phase:** Advanced Research and Refactor Sprint — Phase 5
**Parent documents:** AUDITTRACK_FRAMEWORK_DESIGN.md, TRACKER_ADAPTER_INTERFACE.md, AUDIT_ABSTRACTION_LAYER.md

---

## 1. Overview

Every AuditTrack adapter must declare its capabilities explicitly. This registry defines:

1. **What a capability declaration is** — the YAML schema that each adapter supplies at initialization.
2. **What the three explanation tiers mean** — the depth at which a cost component can be explained.
3. **The canonical capability set for each of the 7 validated adapters** — the authoritative reference for what each adapter exposes.
4. **A checklist for new adapter authors** — the complete set of requirements per tier.
5. **Guidance for extending the framework to new trackers** — including cases where modules are opaque or non-SORT trackers are targeted in future work.
6. **A validation protocol** — the required tests every adapter must pass before being considered production-ready.

### 1.1 Why Explicit Capability Declarations Are Required

The AuditTrack framework handles variable-width cost structures uniformly: SORT exposes one cost component, BoT-SORT exposes two, and a future tracker may expose five. Two downstream systems depend on the capability set:

1. **Capability-aware weight masking.** The audit engine computes effective weights via:
   ```
   w_k^T = w_k · 1[k ∈ S_T] / Z_T   where Z_T = Σ_{k ∈ S_T} w_k
   ```
   with base weights `{iou: 0.50, appearance: 0.35, confidence: 0.15}`. This computation requires knowing S_T before any frame is processed.

2. **Cross-tracker comparison normalization.** Failure categories that are structurally inaccessible to a tracker (e.g., `appearance_ambiguity` for SORT) must be marked `null` rather than `0` in the cross-tracker output. The capability declaration drives this distinction.

An adapter that misreports its capabilities will produce silently incorrect audit logs. The declaration schema, tier system, and validation tests in this document collectively prevent that.

### 1.2 Relationship to the AuditableTracker Interface

The `AuditableTracker` ABC requires `get_capability_set() -> Set[str]`. The capability declaration YAML is the *external, human-readable* form of that set; the YAML is the source of truth, and `get_capability_set()` must return a value consistent with it. The validation test `test_capability_set()` (Section 7) enforces this consistency at runtime.

---

## 2. Capability Declaration Schema

### 2.1 YAML Schema Definition

Each adapter ships a YAML file named `{tracker_snake_case}_capabilities.yaml` alongside its Python module. This file is parsed at adapter initialization and used to configure the audit engine for that tracker.

```yaml
# Template: {tracker_snake_case}_capabilities.yaml
# All fields are required unless marked OPTIONAL.

tracker_name: "<canonical name>"           # e.g., "BoT-SORT", "DeepSORT"
tracker_version: "<version string>"        # e.g., "1.0", "2022.09"
repository: "<owner/repo on GitHub>"       # e.g., "NirAharon/BoT-SORT"
adapter_class: "<Python class name>"       # e.g., "BoTSORTAdapter"

# ──────────────────────────────────────────────────────────────────
# COST COMPONENTS
# ──────────────────────────────────────────────────────────────────
# One entry per cost component that may contribute to the assignment
# cost matrix. Components that are ABSENT from this tracker must be
# omitted entirely (do not include them with available: false unless
# there is a specific reason to document why they are absent — see
# notes field).

cost_components:
  iou:
    available: true                  # bool: is this component used?
    explanation_tier: 1              # int: 1 (native), 2 (stage-aware), 3 (proxy)
    base_weight: 0.50                # float: prior weight from global base {iou:0.50, appearance:0.35, confidence:0.15}
    access_method: "native"          # str: "native" | "monkey_patch" | "proxy"
    cost_type: "distance"            # str: "distance" (lower=better) | "similarity" (higher=better)
    attribute_path: "<Python dotted path to the matrix>"  # e.g., "self.tracker.iou_cost_matrix"
    notes: "<free text>"             # OPTIONAL: clarifying notes

  appearance:                        # OPTIONAL: omit if tracker has no appearance component
    available: true
    explanation_tier: 1
    base_weight: 0.35
    access_method: "native"
    cost_type: "distance"
    attribute_path: "<Python dotted path>"
    notes: "<type of features, e.g., cosine distance of 128-d ReID embeddings>"

  confidence:                        # OPTIONAL: omit if tracker has no confidence-weighted cost
    available: false
    explanation_tier: null
    base_weight: 0.15
    notes: "<explain how confidence is used, e.g., split criterion rather than cost term>"

# ──────────────────────────────────────────────────────────────────
# ASSOCIATION STAGES
# ──────────────────────────────────────────────────────────────────
# Declare each named assignment stage. Single-stage trackers have
# only stage_1. Omit stages that do not exist.

association_stages:
  stage_1:
    name: "<descriptive name>"             # e.g., "primary", "high_confidence"
    components: ["<component_key>", ...]   # which cost components are active
    criterion: "<filter condition>"        # e.g., "detection confidence >= tau_high"
    solver: "hungarian"                    # str: "hungarian" | "greedy" | "cascade"

  stage_2:                                 # OPTIONAL: present only for two-stage trackers
    name: "<descriptive name>"
    components: ["<component_key>", ...]
    criterion: "<filter condition>"
    solver: "hungarian"

# ──────────────────────────────────────────────────────────────────
# METADATA COMPONENTS
# ──────────────────────────────────────────────────────────────────
# Signals that are NOT cost components but are logged as metadata
# alongside the cost matrix (e.g., camera motion transforms, track
# state flags). These appear in the audit log but do not receive
# weights and do not participate in dominant-component computation.

metadata_components:
  cmc:                                     # OPTIONAL: camera motion compensation
    available: false
    type: "<type string>"                  # e.g., "transform_matrix", "flag", "scalar"
    notes: ""

  ocm:                                     # OPTIONAL: observation-centric momentum
    available: false
    type: "bbox_adjustment"
    notes: ""

  nsa_noise:                               # OPTIONAL: NSA Kalman noise adaptation
    available: false
    type: "scalar_per_track"
    notes: ""

# ──────────────────────────────────────────────────────────────────
# LIFECYCLE EVENT SUPPORT
# ──────────────────────────────────────────────────────────────────

lifecycle_events:
  birth: true
  confirm: false          # set true only if tracker has a tentative period
  lost: false             # set true only if tracker maintains a lost buffer
  re_identify: false      # set true only if tracker can re-match lost tracks by appearance
  death: true

# ──────────────────────────────────────────────────────────────────
# AUDIT LOG LEVEL SUPPORT
# ──────────────────────────────────────────────────────────────────

audit_log_level_support:
  full: true
  compact: true
  summary: true
```

### 2.2 Required Fields

The following fields are mandatory for every adapter:

| Field | Type | Description |
|-------|------|-------------|
| `tracker_name` | string | Canonical tracker name (used as key in cross-tracker comparisons) |
| `tracker_version` | string | Version of the base tracker implementation being wrapped |
| `repository` | string | GitHub `owner/repo` for the base tracker |
| `adapter_class` | string | Python class name of the adapter |
| `cost_components.iou` | mapping | IoU component declaration (every SORT-family tracker uses IoU) |
| `cost_components.iou.available` | bool | Must be `true` for all SORT-family trackers |
| `cost_components.iou.explanation_tier` | int | 1, 2, or 3 |
| `cost_components.iou.access_method` | string | How the adapter reads this component |
| `cost_components.iou.cost_type` | string | `"distance"` or `"similarity"` |
| `association_stages.stage_1` | mapping | At minimum one stage must be declared |
| `lifecycle_events.birth` | bool | Must be declared |
| `lifecycle_events.death` | bool | Must be declared |
| `audit_log_level_support` | mapping | Full/compact/summary support flags |

### 2.3 Optional Fields

| Field | When to Include |
|-------|----------------|
| `cost_components.appearance` | Tracker uses a ReID or learned appearance distance |
| `cost_components.confidence` | Confidence participates in the cost matrix (not merely as a detection filter) |
| `association_stages.stage_2` | Tracker performs two-stage assignment (ByteTrack-style) |
| `metadata_components.cmc` | Camera motion compensation is applied before IoU |
| `metadata_components.ocm` | Observation-centric momentum adjusts predicted bboxes |
| `metadata_components.nsa_noise` | NSA Kalman noise adaptation is logged per track |
| `lifecycle_events.confirm` | Tracker has a tentative period (min_hits > 1) |
| `lifecycle_events.lost` | Tracker maintains a lost-track buffer (max_age > 1) |
| `lifecycle_events.re_identify` | Tracker can re-match lost tracks using appearance |
| `cost_components.*.attribute_path` | Strongly recommended; required for Tier 1 and Tier 2 adapters |
| `cost_components.*.notes` | Recommended for any non-trivial access pattern |

---

## 3. Explanation Tier Declaration

### 3.1 Tier Definitions

The explanation tier quantifies how faithfully the audit log can explain the contribution of a cost component. There are three tiers for SORT-family trackers and a fourth reserved for future non-SORT work.

#### Tier 1 — Native

**Definition:** The component produces a scalar cost for each (track, detection) pair that is directly readable from a named attribute or variable in the tracker's internal data structures. No approximation, reconstruction, or surrogate is involved.

**Requirement:** The adapter reads `components[k]` by accessing `attribute_path` after each call to the base tracker's `update()` method. The read is a pure attribute access or a numpy slice; no recomputation occurs.

**Guarantee:** The audit log's `component_costs` entry for this component is the EXACT value the tracker used. The explanation IS the decision.

**Examples:** IoU cost matrix stored in `Sort.iou_matrix` after `Sort.update()`; cosine distance matrix stored in `NearestNeighborDistanceMetric._distances` in DeepSORT's matching cascade; BoT-SORT's `embedding_distance` matrix after `BoTSORT.update()`.

#### Tier 2 — Stage-Aware

**Definition:** The component is a direct product of the tracker's internals, but accessing it requires awareness of the tracker's multi-stage or cascade structure. The adapter must read the component at the correct stage, in the correct round of a cascade, or after the correct intermediate step. The value is still exact — no approximation — but the access logic is more complex than a single attribute lookup.

**Requirement:** The adapter uses monkey-patching or a hook to capture the value at the right point in the tracker's pipeline. The hook captures the value but does not modify it.

**Guarantee:** The audit log's `component_costs` entry is still exact. The added complexity is in the adapter, not in the explanation.

**Examples:** DeepSORT's cascade matching produces per-round assignment results; the adapter hooks into each round. ByteTrack's Stage 2 IoU matrix is only computed for unmatched tracks from Stage 1; the adapter hooks into the second call to `linear_assignment()`.

#### Tier 3 — Proxy

**Definition:** The component's contribution to the assignment decision cannot be extracted directly because it is either (a) fused into the combined cost in a way that the tracker does not store the per-component matrices, (b) produced by a neural module whose intermediate outputs are not exposed, or (c) computed via a non-linear combination that cannot be inverted exactly. The adapter estimates the contribution by proxy: comparing costs computed with and without the module, or by reading the module's input and output and computing an approximation.

**Requirement:** The adapter documents the proxy method explicitly in `notes` and quantifies the approximation error where possible. The audit log marks Tier 3 component entries with `"tier": 3` and `"is_proxy": true`. Downstream consumers of the log must treat these entries as estimates, not exact values.

**Guarantee:** The explanation is an approximation. The audit log is still valuable — it reveals the rough magnitude and direction of the component's contribution — but it does not carry the structural faithfulness guarantee of Tiers 1 and 2.

**Examples:** A tracker with a neural cost network that fuses IoU and appearance in a learned, non-linear way (see Section 6.2 for detailed treatment). A tracker where IoU prediction is itself a learned module. OC-SORT's observation-centric momentum, which modifies predicted bboxes rather than adding a separate cost term, is treated as Tier 2 when the adapter exposes both the raw KF-predicted IoU and the OCM-adjusted IoU; it becomes Tier 3 only if the raw KF cost is no longer stored.

#### Tier 4 — Not Applicable (Future Work)

**Definition:** The tracker does not use an explicit cost matrix at all. The association is produced by a learned attention mechanism, a graph neural network, or an end-to-end differentiable module. No meaningful per-component decomposition is possible at the cost-matrix level. Explanation would require a separate surrogate model (e.g., SHAP values over the attention weights), which is outside the current scope of AuditTrack.

**Status:** Reserved for future extension. Any tracker requiring Tier 4 is classified as a non-SORT tracker and handled per the policy in Section 6.3 and `NON_SORT_SCOPE_POLICY.md`.

### 3.2 How to Declare Tier

In the capability YAML, set `explanation_tier` under each `cost_component` to `1`, `2`, or `3`. Set `access_method` to `"native"` for Tier 1, `"monkey_patch"` for Tier 2, and `"proxy"` for Tier 3.

```yaml
cost_components:
  iou:
    available: true
    explanation_tier: 1          # direct read from attribute_path
    access_method: "native"
    attribute_path: "self.tracker.iou_matrix"

  appearance:
    available: true
    explanation_tier: 2          # captured via hook inside cascade
    access_method: "monkey_patch"
    attribute_path: "self._hooked_appearance_distances"  # stored by hook
    notes: "Captured via wrapper around NearestNeighborDistanceMetric.distance()"

  learned_fused:
    available: true
    explanation_tier: 3          # neural network fuses IoU and appearance
    access_method: "proxy"
    notes: "Proxy: cost_with_module - cost_without_module. Approximation error ~0.03 mean absolute."
```

---

## 4. Feature Registry: 7 Validated Adapters

This section provides the authoritative capability YAML for each of the 7 validated AuditTrack adapters. These YAMLs are the reference against which all implementations are tested.

---

### 4.1 SORT

```yaml
tracker_name: "SORT"
tracker_version: "1.0"
repository: "abewley/sort"
adapter_class: "SORTAdapter"

cost_components:
  iou:
    available: true
    explanation_tier: 1
    base_weight: 0.50
    access_method: "native"
    cost_type: "distance"
    attribute_path: "self.tracker.iou_matrix"
    notes: >
      Computed as 1 - IoU(predicted_bbox, detected_bbox) immediately before
      linear_sum_assignment() in Sort.update(). Stored as local variable
      'iou_matrix'; adapter hooks Sort.update() to capture it. No appearance
      or confidence component exists; appearance_ambiguity failure category
      is marked null in audit output.

association_stages:
  stage_1:
    name: "primary"
    components: ["iou"]
    criterion: "all detections"
    solver: "hungarian"

metadata_components:
  cmc:
    available: false
    type: null
    notes: "SORT does not perform camera motion compensation."
  ocm:
    available: false
    type: null
    notes: "SORT uses raw KF predictions; no observation-centric momentum."

lifecycle_events:
  birth: true
  confirm: false
  lost: false
  re_identify: false
  death: true

audit_log_level_support:
  full: true
  compact: true
  summary: true

adapter_notes: >
  SORT's max_age defaults to 1, meaning any single missed detection kills
  the track immediately. Lifecycle events are therefore limited to birth and
  death; there is no lost-buffer state. The effective weight for the iou
  component under capability-aware masking is w_iou^T = 0.50 / 0.50 = 1.000.
```

---

### 4.2 DeepSORT

```yaml
tracker_name: "DeepSORT"
tracker_version: "2017"
repository: "nwojke/deep_sort"
adapter_class: "DeepSORTAdapter"

cost_components:
  iou:
    available: true
    explanation_tier: 2
    base_weight: 0.50
    access_method: "monkey_patch"
    cost_type: "distance"
    attribute_path: "self._captured_iou_cost"
    notes: >
      Captured via a wrapper around min_cost_matching() in
      linear_assignment.py. DeepSORT uses IoU for the second phase of
      its cascade (recently-seen tracks first, then fall back to IoU).
      The adapter must capture the IoU matrix at each cascade round and
      tag it with the round index. Tier 2 because of cascade structure;
      the value itself is exact.

  appearance:
    available: true
    explanation_tier: 2
    base_weight: 0.35
    access_method: "monkey_patch"
    cost_type: "distance"
    attribute_path: "self._captured_appearance_cost"
    notes: >
      Cosine distance between track gallery embeddings and detection
      embeddings. Computed by NearestNeighborDistanceMetric.distance().
      Gallery stores the last N appearance vectors per track; the cost
      entry is the MINIMUM cosine distance across gallery entries
      (distance to the nearest gallery vector). Captured via wrapper
      around distance(). Tier 2 because cascade round index must be
      attached. Feature dimension: 128-d or 256-d depending on ReID model.

association_stages:
  stage_1:
    name: "cascade_matching"
    components: ["appearance"]
    criterion: >
      Cascade by track age (age 1 first, age 2 second, ..., up to max_age).
      Mahalanobis gate applied: pairs with Mahalanobis distance > chi2_threshold
      (95th percentile, 4 DoF) are excluded before Hungarian.
    solver: "cascade"
    notes: >
      DeepSORT's cascade is a single logical stage with multiple rounds. It
      is reported as stage_1 in the audit log with a per-round sub-index.
      This is distinct from ByteTrack's two-stage design, which uses two
      separate detection pools. The solver field is "cascade" to indicate
      that the round structure must be preserved in the audit record.

metadata_components:
  mahalanobis_gate:
    available: true
    type: "boolean_mask"
    notes: >
      Binary gate derived from KF Mahalanobis distance at the 95% chi-squared
      threshold (4 DoF, threshold ≈ 9.4877). Exposed as gating_mask in
      CostMatrix. True = gated out (infinity cost). Not a cost component;
      does not receive a weight. Exposed so that the audit log can flag
      pairs eliminated by gating before assignment.
  cmc:
    available: false
    type: null
    notes: "DeepSORT does not perform camera motion compensation."
  ocm:
    available: false
    type: null
    notes: "DeepSORT uses standard KF predictions; no OCM."

lifecycle_events:
  birth: true
  confirm: true
  lost: true
  re_identify: true
  death: true

audit_log_level_support:
  full: true
  compact: true
  summary: true

adapter_notes: >
  DeepSORT's default is appearance-first: the primary cost is cosine distance.
  The IoU matrix is used as a fallback and as part of the gate, not in a
  direct linear combination with appearance. The capability-aware masking
  formula yields w_iou^T = 0.50/0.85 ≈ 0.588, w_app^T = 0.35/0.85 ≈ 0.412.
  This is correct for dominant-component reporting; it does not override
  DeepSORT's internal cost formulation.
```

---

### 4.3 OC-SORT

```yaml
tracker_name: "OC-SORT"
tracker_version: "CVPR2023"
repository: "noahcao/OC_SORT"
adapter_class: "OCSORTAdapter"

cost_components:
  iou:
    available: true
    explanation_tier: 1
    base_weight: 0.50
    access_method: "native"
    cost_type: "distance"
    attribute_path: "self.tracker.iou_matrix"
    notes: >
      Computed as 1 - IoU(virtual_trajectory_bbox, detected_bbox). The virtual
      trajectory bbox incorporates observation-centric momentum (OCM): during
      lost periods, the predicted bbox is adjusted based on the direction and
      magnitude of previous observations rather than pure KF extrapolation.
      The adapter OPTIONALLY exposes both:
        iou_kf: 1 - IoU(raw_kf_predicted_bbox, det_bbox)
        iou_ocm: 1 - IoU(ocm_adjusted_bbox, det_bbox)  [stored as iou]
      When both are exposed, iou_kf appears in metadata_components, and iou
      refers to the OCM-adjusted value (the one actually used for assignment).

association_stages:
  stage_1:
    name: "primary"
    components: ["iou"]
    criterion: "all detections"
    solver: "hungarian"

metadata_components:
  ocm:
    available: true
    type: "bbox_adjustment"
    notes: >
      OC-SORT modifies the track's predicted bbox using observation-centric
      momentum before computing IoU. The adapter logs:
        ocm_delta_bbox: difference between KF-predicted and OCM-adjusted bbox
        last_observation_bbox: the most recent actual observed bbox
        speed_direction: unit vector of velocity direction (dx, dy) from observations
      These metadata fields allow the audit log to quantify how much the
      momentum correction changed the association cost, which is the primary
      diagnostic value of OC-SORT's design.
  iou_kf_vs_ocm:
    available: true
    type: "scalar_pair"
    notes: >
      When optional dual-IoU logging is enabled, this metadata field stores
      (raw_kf_iou_cost, ocm_adjusted_iou_cost) per (track, detection) pair,
      allowing downstream analysis to measure the OCM correction magnitude.
  cmc:
    available: false
    type: null
    notes: "OC-SORT does not perform explicit camera motion compensation."

lifecycle_events:
  birth: true
  confirm: false
  lost: true
  re_identify: false
  death: true

audit_log_level_support:
  full: true
  compact: true
  summary: true

adapter_notes: >
  OC-SORT has a single cost component (IoU), so capability-aware masking
  yields w_iou^T = 1.000. The OCM metadata adds diagnostic depth without
  affecting the cost decomposition. OC-SORT's observation-centric recovery
  (OCR) is logged as a lifecycle "re_identify" event with re_identify=false
  in the field above because OCR re-matches by motion, not appearance; it
  is reported in the lifecycle metadata as event type "ocr_recovery" to
  distinguish it from appearance-based re-identification.
```

---

### 4.4 ByteTrack

```yaml
tracker_name: "ByteTrack"
tracker_version: "ECCV2022"
repository: "ifzhang/ByteTrack"
adapter_class: "ByteTrackAdapter"

cost_components:
  iou:
    available: true
    explanation_tier: 2
    base_weight: 0.50
    access_method: "monkey_patch"
    cost_type: "distance"
    attribute_path: "self._captured_iou_cost_s1"  # stage 1; _s2 for stage 2
    notes: >
      ByteTrack calls iou_distance() twice: once in Stage 1 (high-confidence
      detections against all confirmed + lost tracks) and once in Stage 2
      (low-confidence detections against unmatched tracks from Stage 1).
      The adapter captures both matrices via a wrapper around
      matching.iou_distance(). Each CostMatrix object is tagged with
      stage=1 or stage=2. The stage attribute in CostMatrix.stage is
      the authoritative indicator of which detection pool was used.

association_stages:
  stage_1:
    name: "high_confidence"
    components: ["iou"]
    criterion: "detection confidence >= track_thresh (default 0.6)"
    solver: "hungarian"
    notes: >
      Considers all active (confirmed + lost) tracks against high-confidence
      detections only. The track pool includes both tracked_stracks and
      lost_stracks.

  stage_2:
    name: "low_confidence"
    components: ["iou"]
    criterion: "detection confidence < track_thresh AND >= det_thresh (default 0.1)"
    solver: "hungarian"
    notes: >
      Considers ONLY tracks unmatched from Stage 1 against low-confidence
      detections. The Stage 1 dependency is explicit: Stage 2 cannot be
      evaluated without first completing Stage 1. The audit log records
      which specific tracks and detections entered Stage 2. This is the
      primary diagnostic for 'confidence_drop' failure attribution.

metadata_components:
  confidence_split:
    available: true
    type: "scalar_per_detection"
    notes: >
      Each detection is tagged with which stage it was assigned to. This
      metadata allows downstream tools to identify detections that were
      deferred to Stage 2 and whether they were successfully matched there.
  cmc:
    available: false
    type: null
    notes: "ByteTrack does not perform camera motion compensation."
  ocm:
    available: false
    type: null
    notes: "ByteTrack uses standard KF predictions."

lifecycle_events:
  birth: true
  confirm: false
  lost: true
  re_identify: false
  death: true

audit_log_level_support:
  full: true
  compact: true
  summary: true

adapter_notes: >
  ByteTrack's defining feature is two-stage assignment. The 'confidence_drop'
  failure category is only diagnosable for ByteTrack (and BoT-SORT); it is
  null for single-stage trackers. The effective weight is w_iou^T = 1.000.
  Note that 'confirm' is false because ByteTrack's STrack transitions from
  unactivated to activated in a single frame with is_activated logic, not
  via a multi-frame tentative period. The birth event covers both the initial
  detection and the activation in the same frame for a newly tracked object.
```

---

### 4.5 BoT-SORT

```yaml
tracker_name: "BoT-SORT"
tracker_version: "1.0"
repository: "NirAharon/BoT-SORT"
adapter_class: "BoTSORTAdapter"

cost_components:
  iou:
    available: true
    explanation_tier: 1
    base_weight: 0.50
    access_method: "native"
    cost_type: "distance"
    attribute_path: "self._captured_iou_cost_s1"
    notes: >
      Computed as 1 - IoU(cmc_adjusted_bbox, detected_bbox). Camera motion
      compensation (CMC) is applied to track predictions BEFORE IoU computation.
      The adapter logs both the pre-CMC and post-CMC predicted bbox per track
      as metadata_components.cmc. The 'iou' component refers to the
      post-CMC value — the one the tracker actually used for assignment.

  appearance:
    available: true
    explanation_tier: 1
    base_weight: 0.35
    access_method: "native"
    cost_type: "distance"
    attribute_path: "self._captured_appearance_cost_s1"
    notes: >
      Cosine distance between ReID embeddings of tracks and detections.
      Computed by matching.embedding_distance(). Feature dimension depends
      on ReID model (typically 256-d or 512-d). Stage 1 only; Stage 2
      uses IoU-only (no appearance). Captured after BYTETracker.update()
      completes the Stage 1 embedding_distance() call.

association_stages:
  stage_1:
    name: "high_confidence"
    components: ["iou", "appearance"]
    criterion: "detection confidence >= track_thresh"
    solver: "hungarian"
    notes: >
      BoT-SORT uses fuse_score() which multiplies the IoU-distance matrix
      element-wise by (1 - detection_confidence). This modifies the IoU
      component in a way that is nonstandard relative to a pure additive
      weighting. The adapter exposes the pre-fuse IoU matrix as iou and the
      post-fuse combined cost as combined. The fuse_score transformation is
      documented in metadata_components.fuse_score.

  stage_2:
    name: "low_confidence"
    components: ["iou"]
    criterion: "detection confidence < track_thresh"
    solver: "hungarian"
    notes: >
      Stage 2 uses IoU-only. Appearance component is absent from Stage 2.
      The CostMatrix for Stage 2 has components = {"iou": ...} and
      weights = {"iou": 1.0}, regardless of the tracker's overall capability set.

metadata_components:
  cmc:
    available: true
    type: "transform_matrix"
    notes: >
      ECC (enhanced correlation coefficient) or sparse optical flow affine
      matrix, shape (2, 3), applied to track KF predictions before IoU.
      Attribute path: self.tracker.gmc.last_transform. Logged per frame
      (single matrix per frame, applied to all tracks). The audit log
      includes pre_cmc_bboxes and post_cmc_bboxes per track to allow
      quantification of the CMC correction magnitude.
  fuse_score:
    available: true
    type: "scalar_per_pair"
    notes: >
      BoT-SORT's fuse_score() multiplies IoU-distance by (1 - detection_conf).
      This is logged as metadata so downstream analysis can determine how
      much the confidence modulation changed each (track, detection) cost.
      The fuse-score value is: fused_iou[i,j] = iou_dist[i,j] * (1 - conf[j]).
  confidence_split:
    available: true
    type: "scalar_per_detection"
    notes: "Stage assignment flag per detection (Stage 1 or Stage 2)."

lifecycle_events:
  birth: true
  confirm: false
  lost: true
  re_identify: true
  death: true

audit_log_level_support:
  full: true
  compact: true
  summary: true

adapter_notes: >
  BoT-SORT has the richest metadata among the 7 validated adapters due to CMC
  and fuse_score logging. Effective weights: w_iou^T = 0.50/0.85 ≈ 0.588,
  w_app^T = 0.35/0.85 ≈ 0.412. The re_identify field is true because BoT-SORT
  maintains a lost-track buffer and can re-match lost tracks using appearance
  in Stage 1. The 'confirm' field is false for the same reason as ByteTrack.
```

---

### 4.6 StrongSORT

```yaml
tracker_name: "StrongSORT"
tracker_version: "TMM2023"
repository: "dyhBUPT/StrongSORT"
adapter_class: "StrongSORTAdapter"

cost_components:
  iou:
    available: true
    explanation_tier: 2
    base_weight: 0.50
    access_method: "monkey_patch"
    cost_type: "distance"
    attribute_path: "self._captured_iou_cost"
    notes: >
      Computed with ECC-aligned bboxes. ECC alignment is applied per-frame
      before cost computation. Tier 2 because StrongSORT uses cascade matching
      (like DeepSORT): the IoU matrix is computed per cascade round for the
      subset of unmatched tracks in that round. The adapter hooks each round.

  appearance:
    available: true
    explanation_tier: 2
    base_weight: 0.35
    access_method: "monkey_patch"
    cost_type: "distance"
    attribute_path: "self._captured_appearance_cost"
    notes: >
      Cosine distance using strong ReID features (BoT-inspired, BNNeck).
      Feature dimension is typically 2048-d pre-BNNeck or 256-d post-BNNeck.
      The adapter captures the distance matrix from StrongSORT's
      NearestNeighborDistanceMetric (same class as DeepSORT, stronger model).
      Cascade-round index is attached, same as for iou.

association_stages:
  stage_1:
    name: "cascade_matching"
    components: ["iou", "appearance"]
    criterion: "cascade by track age; appearance-primary with Mahalanobis gate"
    solver: "cascade"
    notes: >
      StrongSORT uses the same cascade matching as DeepSORT. The adapter
      reports per-round assignments as substages of stage_1 (stage=1,
      cascade_round=k). AFLink (optional post-processing) operates offline
      and is NOT part of the online audit; it is noted in adapter_notes.

metadata_components:
  cmc:
    available: true
    type: "transform_matrix"
    notes: >
      ECC (enhanced correlation coefficient) alignment matrix, shape (2, 3),
      applied to track predictions before IoU. Attribute path:
      self.tracker.ecc.last_transform. Logged per frame. Pre/post-ECC
      bboxes logged per track (same as BoT-SORT's CMC logging).
  nsa_noise:
    available: true
    type: "scalar_per_track"
    notes: >
      NSA (noise-scale-adaptive) Kalman filter scales the measurement noise
      covariance R by (1 - detection_confidence)^2. The adapter logs the
      effective R scaling factor per track per frame. This allows audit
      analysis to identify frames where low-confidence detections caused
      the KF to trust predictions less, potentially affecting the Mahalanobis
      gate in cascade matching.
  mahalanobis_gate:
    available: true
    type: "boolean_mask"
    notes: "Same as DeepSORT: 95th percentile chi-squared threshold, 4 DoF."

lifecycle_events:
  birth: true
  confirm: true
  lost: true
  re_identify: true
  death: true

audit_log_level_support:
  full: true
  compact: true
  summary: true

adapter_notes: >
  StrongSORT is the most information-rich adapter among the 7. It produces
  up to 7 signals per (track, detection) pair: iou, appearance, ECC delta,
  NSA noise, combined cost, margin, and cascade round. Effective weights:
  w_iou^T ≈ 0.588, w_app^T ≈ 0.412. AFLink is an OFFLINE post-processing
  step that links broken tracks using appearance similarity; it is not
  auditable online but can be analyzed post-hoc using the audit log's
  track-end records. GSI (Gaussian-smoothed interpolation) is also offline
  and outside the online audit scope.
```

---

### 4.7 Deep OC-SORT

```yaml
tracker_name: "Deep OC-SORT"
tracker_version: "2023"
repository: "GerardMaggworkcollino/Deep-OC-SORT"
adapter_class: "DeepOCSORTAdapter"

cost_components:
  iou:
    available: true
    explanation_tier: 1
    base_weight: 0.50
    access_method: "native"
    cost_type: "distance"
    attribute_path: "self.tracker.iou_matrix"
    notes: >
      Computed as 1 - IoU(ocm_adjusted_bbox, detected_bbox). OCM modifies
      predicted bboxes during lost periods, same mechanism as OC-SORT.
      The adapter OPTIONALLY logs iou_kf and iou_ocm as metadata for
      diagnostic comparison (same optional dual-IoU pattern as OC-SORT).

  appearance:
    available: true
    explanation_tier: 1
    base_weight: 0.35
    access_method: "native"
    cost_type: "distance"
    attribute_path: "self.tracker.appearance_cost_matrix"
    notes: >
      Learned appearance distance. Unlike DeepSORT/BoT-SORT which use
      separately trained ReID models, Deep OC-SORT's appearance model is
      trained end-to-end with the tracking objective. The adapter reads the
      distance matrix after it is computed in OCSort.update(). Feature
      dimension depends on the specific model variant. The cost is a
      learned distance, not classical cosine distance, but the audit schema
      treats it identically (lower = more similar).

association_stages:
  stage_1:
    name: "primary"
    components: ["iou", "appearance"]
    criterion: "all detections"
    solver: "hungarian"

metadata_components:
  ocm:
    available: true
    type: "bbox_adjustment"
    notes: >
      Same OCM metadata as OC-SORT: ocm_delta_bbox, last_observation_bbox,
      speed_direction per track. Logged alongside the cost matrix.
  dynamic_weights:
    available: true
    type: "scalar_pair_per_frame"
    notes: >
      Some Deep OC-SORT variants adapt w_iou and w_app based on track state
      (e.g., recently seen vs. long-lost). The adapter logs the actual
      (w_iou, w_app) pair used for each frame. When dynamic weights are in
      use, the capability-aware masking formula is applied to the dynamic
      values rather than the global base weights.
  iou_kf_vs_ocm:
    available: true
    type: "scalar_pair"
    notes: "Same optional dual-IoU diagnostic as OC-SORT."

lifecycle_events:
  birth: true
  confirm: false
  lost: true
  re_identify: true
  death: true

audit_log_level_support:
  full: true
  compact: true
  summary: true

adapter_notes: >
  Deep OC-SORT combines OC-SORT's motion robustness (OCM/OCR) with a learned
  appearance model. Both cost components are Tier 1 because the tracker stores
  both matrices natively in OCSort.update(). Effective weights:
  w_iou^T ≈ 0.588, w_app^T ≈ 0.412 (or the dynamic values logged per frame).
  re_identify is true because lost tracks can be re-matched by appearance
  via the learned distance, distinguishing this from OC-SORT which uses
  spatial-only OCR.
```

---

## 5. Adapter Implementation Checklist

The following checklists are organized by explanation tier. An adapter passes its tier checklist when all items are checked and all tests in Section 7 pass.

### 5.1 Tier 1 (Native) Checklist

- [ ] The capability YAML is present and all required fields are populated.
- [ ] `get_capability_set()` returns a set equal to `{k for k, v in yaml.cost_components.items() if v.available}`.
- [ ] For each Tier 1 component, `attribute_path` is a valid Python attribute access that resolves after each call to the base tracker's `update()`.
- [ ] `get_cost_matrix().components[k]` is byte-identical to reading `attribute_path` directly (no copy or reconstruction).
- [ ] `get_cost_matrix().combined` satisfies: `allclose(combined, Σ_k w_k^T · components[k], atol=1e-6)`.
- [ ] `get_cost_matrix().weights` matches the capability-aware effective weights, not the base weights.
- [ ] Running the adapter does not modify any attribute of the base tracker (verified by deep comparison of tracker state before and after `step()`).
- [ ] The tracking output (MOT format file) is byte-identical with and without the adapter.
- [ ] All `test_*` functions in Section 7 pass.

### 5.2 Tier 2 (Stage-Aware) Checklist

All items from Tier 1 checklist, plus:

- [ ] The monkey-patch or hook is installed in `__init__` and removed in a `close()` / `__exit__` method.
- [ ] Each hook stores the captured value in a well-named instance attribute (e.g., `self._captured_iou_cost`).
- [ ] The hook does NOT modify the value it captures before forwarding it (verified by comparing forwarded value to the return value in the original call stack).
- [ ] Each CostMatrix is tagged with the correct `stage` and (where applicable) `cascade_round` index.
- [ ] The adapter correctly handles edge cases: empty cost matrices (zero detections or zero tracks), single-row or single-column matrices, and skipped stages (Stage 2 not reached because all tracks matched in Stage 1).
- [ ] `test_stage_metadata()` (Section 7.4) passes for multi-stage trackers.

### 5.3 Tier 3 (Proxy) Checklist

All items from the Tier 2 checklist that apply, plus:

- [ ] The proxy method is fully documented in `notes` with a plain-English description of how the estimate is computed.
- [ ] The proxy approximation error is quantified (mean absolute error over a representative sequence, e.g., MOT17-02).
- [ ] Every `CostDecomposition` record for a Tier 3 component includes `"is_proxy": true` and `"proxy_method": "<method name>"`.
- [ ] The audit log header includes a `"proxy_components"` field listing all Tier 3 components and their estimated error bounds.
- [ ] A regression test is included that verifies the approximation error does not exceed the documented bound on MOT17-02.
- [ ] The adapter documentation explicitly warns consumers that Tier 3 costs are estimates and cross-tracker comparisons involving Tier 3 components should be interpreted with caution.

---

## 6. Adaptation Guide for New Trackers

### 6.1 SORT-Family Extensions (Tier 1–2)

A tracker is a SORT-family extension if it inherits the core pipeline: (1) Kalman filter prediction, (2) explicit cost matrix computation, (3) linear assignment (Hungarian or similar), (4) rule-based lifecycle management. All 7 validated adapters in this registry are SORT-family trackers.

**Step-by-step process for adapting a new SORT-family tracker:**

1. **Identify the cost matrix computation.** Find the function (typically named `update()`, `associate()`, or `match()`) where `linear_sum_assignment` or a Hungarian wrapper is called. The cost matrix is computed in the lines immediately before this call.

2. **Identify each cost component.** For each term in the cost formula (e.g., `iou_cost`, `embedding_cost`, `conf_penalty`), note its variable name and where it is stored. If it is stored as a local variable and not assigned to `self`, either (a) it can be read by temporarily storing it in a wrapper (Tier 2) or (b) it must be reconstructed (Tier 3).

3. **Determine the explanation tier.** If the matrix is in `self.xxx` after `update()`: Tier 1. If it requires hooking a call inside `update()`: Tier 2. If it cannot be extracted without recomputing it: Tier 3.

4. **Write the capability YAML.** Fill in all required fields, mark optional fields as applicable.

5. **Implement the adapter.** Subclass `AuditableTracker` and implement all 8 abstract methods. Use the ByteTrackAdapter skeleton in `AUDITTRACK_FRAMEWORK_DESIGN.md` Section 3.3 as the starting template.

6. **Run the validation protocol** (Section 7). Fix any failing tests.

7. **Submit a pull request** with the capability YAML, the adapter Python module, and the test file.

### 6.2 SORT-Family with Opaque Modules (Tier 3)

This section addresses the hardest case: a SORT-family tracker that includes a module whose internal computation cannot be directly read. The module's output affects the assignment cost matrix, but its contribution cannot be separated from the total cost without additional computation.

#### What Makes a Module "Opaque" vs. "Native"

The taxonomy has three levels:

**Native.** The module computes a scalar cost for each (track, detection) pair and stores it as a named attribute or local variable before the assignment solver is called. Reading the attribute after `update()` gives the exact contribution.

*Example: DeepSORT stores `self.metric._distances` (the cosine distance matrix) in `NearestNeighborDistanceMetric.distance()`.* The adapter reads this variable after each call. The value is exact.

**Proxy.** The module's contribution can be estimated by comparing costs computed with and without the module. The module can be enabled or disabled (or its output can be zeroed) without rerunning the full pipeline. The difference between the two cost matrices is the proxy for the module's contribution.

*Example: A tracker with an optional confidence penalty term.* If `use_conf_penalty=True`, the combined cost is `c[i,j] = iou[i,j] + alpha * (1 - conf[j])`. If the tracker does not store the penalty separately, the adapter runs `update()` once normally and once with the penalty disabled, then computes `penalty_cost = combined_normal - combined_no_penalty`. This is a proxy estimate; it is exact if the combination is additive and no other side effects exist.

**Opaque.** The module is fused into the cost in a way that cannot be decomposed without rerunning the forward pass of the module itself, and the module is not easily separable from the rest of the pipeline. Typically this occurs with:
- A neural cost network (an MLP or small CNN that takes concatenated track and detection features and outputs a scalar cost)
- Learned IoU prediction (a network that predicts the future IoU between a track and a detection, replacing the standard geometric IoU computation)
- A graph neural network over all tracks and detections simultaneously (the cost for one pair depends on all other pairs; individual contributions cannot be isolated)

#### Example 1: Tracker with a Neural Cost Network

Suppose a tracker uses a small 3-layer MLP that takes `[track_feat, det_feat, geometric_iou]` as input and outputs a single scalar cost per (track, detection) pair. The combined cost matrix is:
```
cost[i,j] = mlp(track_feat_i, det_feat_j, iou(pred_bbox_i, det_bbox_j))
```

There is no `iou_cost` matrix or `appearance_cost` matrix stored separately. The MLP fuses all inputs into a single output.

**Proxy decomposition approach:**
1. Evaluate the MLP on the actual inputs: obtain `cost_full[i,j]`.
2. Evaluate the MLP with `geometric_iou` replaced by a constant (e.g., 0.5): obtain `cost_no_iou[i,j]`.
3. Evaluate the MLP with `track_feat` and `det_feat` replaced by their mean values: obtain `cost_no_appearance[i,j]`.
4. Define proxy contributions:
   - `iou_proxy[i,j] = cost_full[i,j] - cost_no_iou[i,j]` (marginal contribution of IoU)
   - `appearance_proxy[i,j] = cost_full[i,j] - cost_no_appearance[i,j]` (marginal contribution of appearance)

**Limitation:** This proxy is only accurate if the MLP is approximately additive in its inputs. If the MLP uses multiplicative interactions (e.g., a dot product of track and detection features), the marginal contribution depends on the values of both inputs simultaneously, and the proxy underestimates or overestimates the true contribution. The adapter must document the proxy method and quantify the approximation error.

**Capability YAML entry:**
```yaml
  iou:
    available: true
    explanation_tier: 3
    access_method: "proxy"
    notes: >
      Neural cost network fuses iou and appearance inputs. Proxy computed as:
      iou_proxy[i,j] = cost_full[i,j] - cost_with_iou_replaced_by_mean[i,j].
      Approximation error on MOT17-02: mean absolute error = 0.031.
  appearance:
    available: true
    explanation_tier: 3
    access_method: "proxy"
    notes: >
      Same neural network. Proxy: cost_full - cost_with_appearance_replaced_by_mean.
      Approximation error on MOT17-02: mean absolute error = 0.027.
```

#### Example 2: Tracker with Learned IoU Prediction

Some trackers replace standard geometric IoU with a learned IoU predictor: a small CNN or MLP that predicts the IoU between a KF-predicted bbox and a detected bbox, potentially conditioned on image features. This is a single-component cost matrix (no appearance), but the IoU computation itself is opaque.

**Tier classification:** If the learned IoU predictor stores its per-pair output before the assignment solver (even if the output is "IoU-like" rather than exact geometric IoU), it is Tier 1 — the adapter reads the output matrix directly. If the output is computed inside the assignment function and not stored, it is Tier 2 (hook the predictor call). If the predictor's output is entangled with a pipeline that makes it impossible to hook without recomputing, it is Tier 3.

**Proxy decomposition approach for Tier 3 learned IoU:**
Run the tracker twice: once with the learned IoU predictor active (normal run), once with the geometric IoU substituted in place of the learned predictor (requires a configuration option or temporary monkey-patching). The learned IoU contribution is approximated as:
```
learned_iou_proxy[i,j] = learned_cost[i,j] - geometric_cost[i,j]
```
This proxy is exact if the tracker's pipeline is otherwise identical in both runs.

#### Example 3: Proxy Decomposition Validity Conditions

A proxy decomposition is valid (recommended for use in Tier 3 adapters) when all of the following hold:

1. **Additivity:** The module's contribution is approximately additive to the rest of the cost. Multiplicative interactions between components violate this assumption.
2. **Independence:** Zeroing or substituting one input does not affect the computation of other inputs. If the module uses shared hidden layers, this may not hold.
3. **Consistency:** The proxy estimate is stable across runs (same inputs → same proxy estimate). Stochastic modules (e.g., dropout during inference) violate this.
4. **Bounded error:** The approximation error (measured as mean absolute difference between proxy and true contribution on a representative sequence) is below 0.05. Larger errors should be reported and flagged in the audit log header.

When these conditions do not hold, the adapter should either (a) escalate to Tier 4 (not decomposable; flag as non-SORT-family behavior) or (b) document the proxy as "indicative only" and set `"proxy_reliability": "low"` in the capability YAML.

### 6.3 Non-SORT Trackers (Tier 4 — Future Work)

Non-SORT trackers (e.g., end-to-end trackers such as MOTR, TrackFormer, ByteTrackV2 with transformer association) do not use an explicit cost matrix. The association is produced by learned attention or a differentiable module whose per-pair contributions cannot be decomposed into named cost components without a surrogate model.

**Current scope:** AuditTrack does not claim support for Tier 4 trackers. Per `NON_SORT_SCOPE_POLICY.md`, any request to audit a non-SORT tracker is redirected to:
1. A scope boundary explanation: why the structural faithfulness guarantee does not apply.
2. A pointer to this section and Section 6.2 for guidance on what proxy support might look like.
3. A recommendation that Tier 4 support be treated as a separate future contribution, not an extension of the current framework.

**What would be needed for Tier 4 support (design sketch, not a commitment):**
- A surrogate explanation model (e.g., attention rollout, integrated gradients over the association module) that produces per-(track, detection) attribution scores.
- An approximation quality metric (e.g., faithfulness score measuring how well the surrogate's attributions predict which pair would be matched if inputs were modified).
- A new capability tier declaration: `explanation_tier: 4`, `access_method: "surrogate"`, with a `surrogate_model` field specifying the surrogate's architecture and training procedure.

This is expressly NOT part of the Phase 5 scope and must not be claimed in the paper without an independent contribution.

---

## 7. Validation Protocol

Every adapter — both the 7 validated adapters and any future additions — must pass all 5 required tests before being merged into the main codebase. The tests are organized from most fundamental (capability declaration consistency) to most performance-sensitive (overhead bound).

### 7.1 Required Tests for New Adapters

The 5 tests below are mandatory. They are implemented as `pytest` functions in `tests/test_adapter_{tracker_snake_case}.py`. Each test includes a pass/fail criterion and a diagnostic message for failure.

#### Test 1: `test_capability_set()`

**Purpose:** Verify that the declared capabilities (YAML) match the runtime capabilities (`get_capability_set()` output).

**Procedure:**
1. Load the capability YAML for the adapter.
2. Compute the expected capability set: `expected = {k for k, v in yaml.cost_components.items() if v["available"]}`.
3. Instantiate the adapter and call `adapter.get_capability_set()`.
4. Assert `adapter.get_capability_set() == expected`.

**Pass criterion:** Exact set equality.

**Failure diagnostic:** "Capability mismatch: YAML declares {expected}, adapter returns {actual}. Update either the YAML or `get_capability_set()` to match."

**Implementation note:** This test runs WITHOUT any tracker input (no frames processed); it validates the static declaration only.

#### Test 2: `test_cost_matrix_components()`

**Purpose:** Verify that `get_cost_matrix().components` contains exactly the declared cost components and no others.

**Procedure:**
1. Run the adapter for 10 frames on MOT17-02 (or the designated smoke-test sequence).
2. On each frame, call `cm = adapter.get_cost_matrix()`.
3. Assert `set(cm.components.keys()) == adapter.get_capability_set()`.
4. Assert each component matrix has the correct shape: `(len(cm.track_ids), len(cm.detection_indices))`.
5. Assert all component values are finite (no NaN, no inf, except in gated positions documented in `gating_mask`).

**Pass criterion:** All assertions pass for all 10 frames. Gated positions in `gating_mask` may have `inf` cost; all other positions must be finite.

**Failure diagnostic:** "Component key mismatch at frame {f}: declared {declared}, found {actual}." OR "Shape mismatch for component '{k}' at frame {f}: expected {expected_shape}, got {actual_shape}."

**Implementation note:** For multi-stage trackers (ByteTrack, BoT-SORT), this test is run for each stage's CostMatrix. The Stage 2 CostMatrix must have `stage=2` and its shape must match the number of unmatched tracks from Stage 1.

#### Test 3: `test_cost_decomposition_sums()`

**Purpose:** Verify that the weighted sum of components approximates the combined cost matrix within numerical tolerance.

**Procedure:**
1. Run the adapter for 10 frames.
2. On each frame, call `cm = adapter.get_cost_matrix()`.
3. Compute `reconstructed = sum(cm.weights[k] * cm.components[k] for k in cm.components)`.
4. Assert `np.allclose(cm.combined, reconstructed, atol=1e-5)`, ignoring positions where `gating_mask` is True.

**Pass criterion:** `allclose` holds for all non-gated positions across all 10 frames.

**Failure diagnostic:** "Cost decomposition sum mismatch at frame {f}, max absolute error = {err:.2e}. The combined cost matrix does not equal the weighted sum of declared components. Either the weights are wrong or a hidden component is not being declared."

**Special case for Tier 3 components:** For adapters with Tier 3 (proxy) components, this test is relaxed. Assert instead that the mean absolute error between `combined` and `reconstructed` is less than the documented approximation error bound in the capability YAML. Failure if `mean_absolute_error > yaml.cost_components[k].proxy_error_bound + 0.005`.

**Special case for BoT-SORT's `fuse_score`.** BoT-SORT applies `fuse_score()` to the IoU distance, which multiplies it by `(1 - det_conf)`. This means the "iou" component in the combined cost is the fused IoU, not the raw IoU distance. The test must be run using the post-fuse IoU matrix as the `iou` component value. The raw IoU is exposed only in metadata.

#### Test 4: `test_stage_metadata()`

**Purpose:** For multi-stage trackers (ByteTrack, BoT-SORT), verify that stage metadata is correctly recorded in `DecisionRecord`.

**Procedure:**
1. Run the adapter for 10 frames on a sequence where Stage 2 is reached (i.e., some tracks remain unmatched after Stage 1). MOT17-02 meets this criterion.
2. Assert that `get_cost_matrix()` returns separate CostMatrix objects for Stage 1 and Stage 2 on frames where Stage 2 was reached.
3. Assert that Stage 2's `track_ids` is a strict subset of Stage 1's unmatched track IDs.
4. Assert that Stage 2's `detection_indices` is disjoint from Stage 1's matched detection indices.
5. Assert that the union of `stage_1.matches + stage_1.unmatched_tracks + stage_2.matches + stage_2.unmatched_tracks` covers all track IDs that were active at the start of `update()`.
6. Assert that the union of `stage_1.unmatched_detections + stage_2.detections` covers all unmatched detections from Stage 1.

**Pass criterion:** All assertions pass for all 10 frames.

**Failure diagnostic:** "Stage 2 track pool contains track IDs not in Stage 1 unmatched list." OR "Detection coverage gap at frame {f}: detection {d} appears in neither stage."

**Applicability:** Run ONLY for adapters where `len(yaml.association_stages) >= 2`. Single-stage adapters skip this test.

#### Test 5: `test_audit_overhead()`

**Purpose:** Verify that the audit instrumentation adds less than 5% overhead to the tracker's frame processing time.

**Procedure:**
1. Run the BASE tracker (without adapter) for 100 frames on MOT17-02. Record per-frame times. Compute `fps_base = 100 / sum(times)`.
2. Run the adapter-wrapped tracker for 100 frames on the same sequence. Record per-frame times. Compute `fps_audit = 100 / sum(times)`.
3. Compute `overhead_percent = 100 * (fps_base - fps_audit) / fps_base`.
4. Assert `overhead_percent < 5.0`.

**Pass criterion:** Overhead < 5% at `log_level="full"`.

**Failure diagnostic:** "Audit overhead is {overhead_percent:.1f}%, exceeding the 5% threshold. Profile the adapter with cProfile and optimize the bottleneck. Common causes: (a) unnecessary numpy copy in get_cost_matrix(), (b) Python loops over individual matrix elements instead of vectorized operations, (c) unnecessary conversion between numpy dtypes."

**Notes on measurement validity:**
- Run on a dedicated CPU core with no other load (use `taskset` on Linux if needed).
- Use `torch.no_grad()` context if the tracker uses PyTorch (prevents gradient tracking from inflating audit times).
- Report the median frame time over 100 frames, not the mean (outliers from OS scheduling can inflate the mean).
- For trackers with GPU inference (ReID models), measure CPU time only for the adapter overhead (the GPU forward pass is tracker cost, not audit cost).

### 7.2 Capability Verification Tests

Beyond the 5 required tests, the following additional tests are STRONGLY RECOMMENDED for new adapters. They do not block merging but provide higher confidence in the adapter's correctness.

#### `test_no_tracker_state_mutation()`

**Purpose:** Verify that the adapter's read operations do not modify tracker state.

**Procedure:** Serialize the complete tracker state before calling `get_cost_matrix()`, `get_tracks()`, `get_assignments()`, and `get_track_lifecycle_events()`. Compare to state after all calls. Assert identical.

#### `test_output_identical_with_and_without_adapter()`

**Purpose:** Verify that wrapping a tracker with the adapter produces byte-identical tracking output.

**Procedure:** Run tracker on MOT17-02 without adapter; write MOT-format results. Run tracker on MOT17-02 with adapter; write MOT-format results. Assert both files are byte-identical.

#### `test_gating_mask_consistency()`

**Purpose:** For adapters that expose `gating_mask`, verify that gated pairs have `inf` cost in `combined`.

**Procedure:** On 10 frames, assert that `np.all(cm.combined[cm.gating_mask] == np.inf)`.

#### `test_lifecycle_completeness()`

**Purpose:** Verify that all births and deaths across a sequence are captured in lifecycle events.

**Procedure:** Run adapter for a full sequence. Count unique track IDs in all birth events. Count unique track IDs in all death events plus currently-active tracks at sequence end. Assert both equal the total number of unique track IDs produced by the tracker in its MOT output.

---

## 8. Summary Table

The following table summarizes the capability set, explanation tier, and effective weights for all 7 validated adapters.

| Adapter | Cost Components | Explanation Tiers | Stages | CMC/ECC | OCM | Re-ID | Effective w_iou | Effective w_app |
|---------|----------------|--------------------|--------|---------|-----|-------|-----------------|-----------------|
| SORT | iou | T1 | 1 | No | No | No | 1.000 | — |
| DeepSORT | iou, appearance | T2, T2 | 1 (cascade) | No | No | Yes | 0.588 | 0.412 |
| OC-SORT | iou | T1 | 1 | No | Yes (metadata) | No | 1.000 | — |
| ByteTrack | iou | T2 | 2 | No | No | No | 1.000 | — |
| BoT-SORT | iou, appearance | T1, T1 | 2 | Yes (ECC/SpOF) | No | Yes | 0.588 | 0.412 |
| StrongSORT | iou, appearance | T2, T2 | 1 (cascade) | Yes (ECC) | No | Yes | 0.588 | 0.412 |
| Deep OC-SORT | iou, appearance | T1, T1 | 1 | No | Yes (metadata) | Yes | 0.588 | 0.412 |

**Notes on the table:**
- Effective weights use capability-aware masking: `w_k^T = w_k · 1[k ∈ S_T] / Z_T` with base weights `{iou: 0.50, appearance: 0.35, confidence: 0.15}`.
- For trackers with only IoU: `Z_T = 0.50`, so `w_iou^T = 0.50 / 0.50 = 1.000`.
- For trackers with IoU and appearance: `Z_T = 0.50 + 0.35 = 0.85`, so `w_iou^T ≈ 0.588`, `w_app^T ≈ 0.412`.
- "CMC/ECC" = camera motion compensation is applied as a bbox transform before IoU, logged as metadata. It does not receive a weight in the cost decomposition.
- "OCM" = observation-centric momentum adjusts predicted bboxes; logged as metadata, not a separate cost component.
- "Re-ID" = lost tracks can be re-matched using appearance; drives the `re_identify` lifecycle event type.
- Tier codes: T1 = Native, T2 = Stage-Aware. No validated adapter currently uses Tier 3.

---

*End of adapter capability registry. This document is the authoritative reference for capability declarations in AuditTrack Phase 5 and beyond. Future adapters must comply with the schema, tier definitions, and validation protocol defined here.*
