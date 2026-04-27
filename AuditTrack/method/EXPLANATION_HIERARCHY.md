# AuditTrack Explanation Hierarchy

**Document type:** Method specification — Explanation Model for the AuditTrack Audit Engine
**Date:** 2026-04-25
**Version:** 1.0
**Status:** Phase 3 Advanced Research and Refactor Sprint
**Parent documents:** AUDITTRACK_FRAMEWORK_DESIGN.md, AUDIT_OUTPUT_SPEC.md, WEIGHTING_FORMULAS.md

---

## 1. Overview

### 1.1 Purpose of This Document

This document specifies the complete six-mode explanation hierarchy for the AuditTrack audit engine. The hierarchy defines how the `ExplanationGenerator` class (currently implemented in `core/explain.py`) should produce explanations at different levels of granularity and faithfulness, depending on what signals are available from the wrapped tracker.

The document answers three questions:
1. **What** information does each explanation mode convey?
2. **When** is each mode available (which trackers support it)?
3. **How** should each mode be implemented (algorithm, schema extensions, development plan)?

The hierarchy is designed to be backward-compatible: all six modes extend the existing JSONL schema by adding optional fields. Modes 1–4 are sufficient for all 7 currently validated SORT-family trackers. Modes 5 and 6 are reserved for future trackers with partially or fully opaque cost functions.

### 1.2 The 6-Mode Hierarchy

The hierarchy is organized into four faithfulness tiers:

| Tier | Modes | Faithfulness | Description |
|------|-------|-------------|-------------|
| Tier 1 — Native | 1, 2, 4 (structural variant) | Structural | Explanation reads the actual computation |
| Tier 2 — Stage-aware | 3, 4 (proxy variant) | Structural per stage | Explanation reads per-stage computations |
| Tier 3 — Proxy | 5 | Empirical | Explanation approximates partially opaque components |
| Tier 4 — Post-hoc | 6 | Post-hoc behavioral | Explanation is a surrogate approximation |

The six modes in priority order:

| Mode | Name | Tier | Current Status |
|------|------|------|----------------|
| 1 | Direct Cost Decomposition | Tier 1 — Native | Implemented (`core/explain.py`) |
| 2 | Feature Contribution | Tier 1 — Native (extended) | Not yet implemented |
| 3 | Stage-Aware Decomposition | Tier 2 — Stage-aware | Not yet implemented |
| 4 | Plugin-Score Attribution | Tier 1/2 | Not yet implemented |
| 5 | Proxy Explanation | Tier 3 — Proxy | Not yet implemented |
| 6 | Surrogate Behavioral Attribution | Tier 4 — Post-hoc | Not yet implemented |

### 1.3 Priority Selection Rule

**The explanation system always attempts the highest applicable mode and degrades gracefully if required signals are unavailable.** The selection algorithm (detailed in Section 2.1) evaluates mode applicability in reverse priority order: Mode 1 is the universal fallback and is always available for the 7 validated trackers.

Priority selection is **additive, not exclusive**: a single association event can receive explanations at multiple modes simultaneously. For example, a BoT-SORT match at Stage 1 may receive a Mode 1 explanation (cost decomposition), a Mode 2 explanation (feature contribution breakdown), a Mode 3 explanation (Stage 1 context), and a Mode 4 explanation (CMC plugin attribution) — all recorded as distinct fields in the same JSONL record.

The **minimum explanation** for any event is Mode 1. Modes 2–4 enrich Mode 1 with additional signals; they do not replace it.

### 1.4 Relationship to Structural Faithfulness

AuditTrack's core claim is **structural faithfulness**: for all 7 validated SORT-family trackers, the cost decomposition IS the decision, not a post-hoc approximation. This claim is grounded in the fact that all 7 trackers use explicit, readable cost matrices with weighted linear combination (see AUDITTRACK_FRAMEWORK_DESIGN.md Section 7).

The six-mode hierarchy preserves and extends this claim:
- **Modes 1–4** maintain structural faithfulness: they read actual computation artifacts (cost matrices, plugin transforms, feature vectors). The explanation IS the computation.
- **Mode 5** weakens faithfulness to empirical: a proxy estimate is used for an opaque component, but the proxy is verified by ablation against real outputs.
- **Mode 6** further weakens faithfulness to post-hoc behavioral: a surrogate model approximates an opaque tracker's decisions from observable I/O, with no structural connection to the actual computation.

For the 7 validated SORT-family trackers, Modes 5 and 6 will never be invoked. They exist exclusively to handle future trackers that may include learned or otherwise opaque cost components.

---

## 2. Hierarchy Architecture

### 2.1 Mode Selection Algorithm

The mode selection algorithm runs at explanation generation time for each audit record. The algorithm determines which modes are applicable given the tracker type and available signals, then generates all applicable explanations.

```python
def select_modes(tracker_name: str, cost_matrix: CostMatrix,
                 plugin_metadata: dict, feature_gradients: Optional[np.ndarray],
                 is_multi_stage: bool) -> List[int]:
    """
    Determine applicable explanation modes for a (tracker, record) pair.
    Returns a list of applicable mode numbers, in ascending order.
    Always includes Mode 1 as the minimum.
    """
    applicable = [1]  # Mode 1 is always available

    # Mode 2: Feature Contribution
    # Requires: appearance features available AND (gradients OR per-dim distances)
    APPEARANCE_TRACKERS = {"DeepSORT", "BoT-SORT", "StrongSORT", "Deep OC-SORT"}
    if tracker_name in APPEARANCE_TRACKERS:
        has_features = (cost_matrix.components.get("appearance") is not None)
        has_gradients = (feature_gradients is not None)
        has_per_dim = plugin_metadata.get("appearance_per_dim_distances") is not None
        if has_features and (has_gradients or has_per_dim):
            applicable.append(2)

    # Mode 3: Stage-Aware Decomposition
    # Requires: multi-stage tracker (ByteTrack, BoT-SORT)
    MULTI_STAGE_TRACKERS = {"ByteTrack", "BoT-SORT"}
    if tracker_name in MULTI_STAGE_TRACKERS and is_multi_stage:
        applicable.append(3)

    # Mode 4: Plugin-Score Attribution
    # Requires: plugin metadata with measurable pre/post effect
    PLUGIN_TRACKERS = {"BoT-SORT", "StrongSORT", "OC-SORT", "Deep OC-SORT"}
    if tracker_name in PLUGIN_TRACKERS:
        has_cmc = plugin_metadata.get("cmc_pre_cost") is not None
        has_nsa = plugin_metadata.get("nsa_noise_scale") is not None
        has_ocm = plugin_metadata.get("ocm_bbox_delta") is not None
        if has_cmc or has_nsa or has_ocm:
            applicable.append(4)

    # Mode 5: Proxy Explanation
    # Reserved for future trackers with partially opaque cost components.
    # Not applicable to any of the 7 currently validated trackers.
    if plugin_metadata.get("opaque_component_estimate") is not None:
        applicable.append(5)

    # Mode 6: Surrogate Behavioral Attribution
    # Reserved for future end-to-end trackers.
    # Not applicable to any of the 7 currently validated trackers.
    if plugin_metadata.get("surrogate_model") is not None:
        applicable.append(6)

    return applicable
```

**Graceful degradation rule:** If a mode is selected but fails during generation (e.g., feature gradients are present but numerically degenerate), the engine logs a warning, drops that mode for the current record, and continues. The minimum Mode 1 explanation is never dropped.

### 2.2 Compatibility Matrix (Tracker × Mode Availability)

The following table shows mode availability across the 7 validated trackers. A tick (✓) means the mode is applicable; an em dash (—) means it is not.

| Mode | SORT | DeepSORT | ByteTrack | OC-SORT | BoT-SORT | StrongSORT | Deep OC-SORT |
|------|:----:|:--------:|:---------:|:-------:|:--------:|:----------:|:------------:|
| **1** Direct Cost Decomposition | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **2** Feature Contribution | — | ✓ | — | — | ✓ | ✓ | ✓ |
| **3** Stage-Aware Decomposition | — | — | ✓ | — | ✓ | — | — |
| **4** Plugin-Score Attribution | — | — | — | ✓ (OCM) | ✓ (CMC) | ✓ (ECC+NSA) | ✓ (OCM) |
| **5** Proxy Explanation | — | — | — | — | — | — | — |
| **6** Surrogate Behavioral Attribution | — | — | — | — | — | — | — |

Notes:
- SORT: Mode 1 only. Single IoU component; no plugins; single stage.
- DeepSORT: Modes 1 and 2. Appearance features available; cascade matching is not a "stage" in the ByteTrack sense but a multi-round single-stage.
- ByteTrack: Modes 1 and 3. IoU-only, but two distinct stages with separate cost matrices.
- OC-SORT: Modes 1 and 4. IoU-only, but OCM modifies bbox predictions; the pre-OCM vs. post-OCM delta is an attributable plugin effect.
- BoT-SORT: Modes 1, 2, 3, 4. The richest tracker in the hierarchy — multi-stage, appearance-capable, and CMC plugin.
- StrongSORT: Modes 1, 2, 4. Appearance-capable with ECC plugin and NSA Kalman; cascade, not two-stage.
- Deep OC-SORT: Modes 1, 2, 4. Appearance-capable with OCM plugin; single-stage.
- Modes 5 and 6 are not applicable to any currently validated tracker.

### 2.3 Graceful Degradation

The degradation chain defines which mode is used when a higher mode is unavailable:

```
Mode 6  →  Mode 5  →  Mode 1 (fallback)
Mode 5  →  Mode 1 (fallback)
Mode 4  →  Mode 1 (fallback)
Mode 3  →  Mode 1 (fallback)
Mode 2  →  Mode 1 (fallback)
Mode 1  →  (no further fallback; always available)
```

When degradation occurs, the JSONL record includes a `degradation_note` field indicating which mode was attempted and why it was not available. Example:

```json
{
  "explanation_mode": 1,
  "degradation_note": "Mode 2 attempted but no per-dim appearance distances available from adapter."
}
```

This makes degradation events auditable and reproducible.

---

## 3. Mode 1: Direct Cost Decomposition

### 3.1 Definition

Mode 1 is the foundational explanation mode. It reports the exact weighted cost components that drove the association decision for a (track, detection) pair. No approximation, surrogate, or reconstruction is involved: the explanation reads the tracker's actual cost matrix entries.

**Faithfulness type:** Structural. The explanation IS the computation.

**Availability:** All 7 validated SORT-family trackers. Mode 1 is always available.

**Implemented in:** `core/explain.py` — `ExplanationGenerator.explain_match()`

### 3.2 Algorithm

```
Input:  CostDecomposition record D for (track_id i, detection_idx j)
        D.component_costs    = { k: c_k(i,j) for k in S_T }
        D.component_weights  = { k: w_k^T    for k in S_T }
        D.weighted_costs     = { k: w_k^T * c_k(i,j) for k in S_T }
        D.final_cost         = sum(D.weighted_costs.values())
        D.dominant_component = argmax_k(D.weighted_costs)
        D.dominant_fraction  = max(D.weighted_costs.values()) / D.final_cost
        D.margin             = cost(second_best) - cost(this)

Output: Text explanation and structured JSONL fields

1. Sort components by descending weighted_cost.
2. For each component k in sorted order:
   a. Compute percentage: pct_k = weighted_costs[k] / final_cost * 100
   b. Format: "k=W (P%)" where W is the weighted cost and P is the percentage.
3. Format margin string.
4. Assemble human-readable text:
   "Track {i} matched detection {j}. Dominant: {dominant_component} ({dominant_fraction:.1%}).
    Breakdown: {component_1}={cost_1} ({pct_1}%), {component_2}={cost_2} ({pct_2}%)."
```

### 3.3 Formal Specification

Let T be the tracker, S_T the set of available cost components, and w_k^T the effective weight for component k (per WEIGHTING_FORMULAS.md).

**Cost decomposition identity:**
```
C(i, j) = sum_{k in S_T} w_k^T * c_k(i, j)
```

This identity is verified by the audit engine on every record. If the identity fails (floating-point tolerance 1e-6), the record is flagged with `cost_identity_check: false`.

**Dominant component:**
```
dom(i, j) = argmax_{k in S_T} [ w_k^T * c_k(i, j) ]
dom_frac(i, j) = w_{dom}^T * c_{dom}(i, j) / C(i, j)
```

**Decision margin:**
```
margin(i, j) = min_{j' != j} C(i, j') - C(i, j)
```
where j' ranges over all detection candidates considered for track i. A margin of 0 means an equally good match existed; a small positive margin indicates an ambiguous decision.

### 3.4 Output Format

Mode 1 adds no new JSONL fields beyond the baseline `CostDecomposition` schema (see AUDIT_OUTPUT_SPEC.md Section 2). The following fields are the Mode 1 output:

```json
{
  "type": "cost_decomposition",
  "explanation_mode": 1,
  "frame_id": 42,
  "track_id": 7,
  "detection_idx": 3,
  "stage": 1,
  "component_costs": {"appearance": 0.22, "iou": 0.15},
  "component_weights": {"appearance": 0.412, "iou": 0.588},
  "weighted_costs": {"appearance": 0.077, "iou": 0.075},
  "final_cost": 0.152,
  "dominant_component": "appearance",
  "dominant_fraction": 0.507,
  "decision": "matched",
  "margin": 0.12,
  "second_best_id": 11,
  "second_best_type": "detection",
  "explanation_text": "Track 7 matched detection 3. Dominant: appearance (50.7%). Breakdown: appearance=0.077 (51%), iou=0.075 (49%)."
}
```

**Human-readable example:**
> "Track 7 matched detection 3 (cost=0.152). Dominant: appearance (50.7%). Margin: 0.12. Breakdown: appearance=0.077, iou=0.075."

### 3.5 Implementation Reference

**File:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/explain.py`
**Class:** `ExplanationGenerator`
**Method:** `explain_match(decomp: CostDecomposition) -> str`

The method is currently complete and correct for Mode 1. The cost computation engine that produces `CostDecomposition` records is in `core/cost.py` — `CostDecompositionEngine.decompose_frame()`. No changes to the Mode 1 implementation are required.

---

## 4. Mode 2: Feature Contribution

### 4.1 Definition

Mode 2 decomposes the appearance cost into contributions from individual feature dimensions. Whereas Mode 1 treats the appearance cost as a single scalar, Mode 2 identifies which specific dimensions of the appearance embedding drove that cost, providing diagnostic value when investigating identity switches caused by appearance ambiguity.

**Faithfulness type:** Structural when per-dimension distances or feature gradients are available from the adapter (the explanation reads actual computation). Proxy when only the aggregate appearance cost is available and per-dimension attribution must be estimated.

**Availability:** Trackers with appearance features: DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT.

**Trigger condition:** Mode 2 is activated only when either (a) per-dimension cosine distances are exposed by the adapter, or (b) gradient information with respect to the appearance embedding is available. For the current 7 trackers, per-dimension distances are the primary mechanism.

### 4.2 Algorithm

Mode 2 operates on the appearance feature vectors of the track and detection, decomposing the aggregate cosine distance into per-dimension contributions.

```
Input:  f_track  ∈ R^D  — track appearance embedding (EMA or gallery representative)
        f_det    ∈ R^D  — detection appearance embedding
        c_app    ∈ R    — aggregate cosine distance (from Mode 1 decomposition)

Step 1: Compute per-dimension squared contribution.
        For cosine distance: d_cos(a, b) = 1 - (a · b) / (||a|| * ||b||)
        Normalize vectors: f̂ = f / ||f||
        Per-dimension signed contribution:
          δ_k = f̂_track[k] * f̂_det[k]  for k = 1..D
        (Sum of δ_k = cosine similarity; 1 - sum(δ_k) = cosine distance.)

Step 2: Identify top-K dimensions by |δ_k|.
        Sort dimensions k by descending |δ_k|.
        Report top-K (default K=10) as "most influential dimensions."

Step 3: Classify sign of contribution.
        δ_k > 0: dimension k increases similarity (reduces cost — favorable).
        δ_k < 0: dimension k decreases similarity (increases cost — unfavorable).

Step 4: If gradient information is available:
        Use Integrated Gradients or simple gradient magnitude as an alternative
        ranking criterion. Gradient-based ranking supersedes cosine-decomposition
        ranking when gradients are provided.

Output: top_feature_dims, per_dim_contributions, appearance_attribution_method
```

The key distinction from standard SHAP/attribution: this decomposition is computed directly from the feature vectors without any surrogate model. It is a mathematical decomposition of the cosine distance formula, not a post-hoc approximation. This maintains Tier 1 faithfulness.

### 4.3 Formal Specification

Let f_i ∈ R^D be the track embedding and f_j ∈ R^D the detection embedding.

**Cosine distance decomposition:**
```
d_cos(f_i, f_j) = 1 - (f_i · f_j) / (||f_i|| ||f_j||)
               = 1 - sum_{k=1}^{D} [f_i[k] / ||f_i||] * [f_j[k] / ||f_j||]
               = 1 - sum_{k=1}^{D} δ_k
```

where δ_k = f̂_i[k] * f̂_j[k] is the per-dimension cosine similarity contribution. The aggregate appearance cost satisfies:
```
c_app = 1 - sum_{k=1}^{D} δ_k
```

**Per-dimension cost contribution (cost interpretation):**
```
cost_k = -δ_k     (positive cost_k = dimension k increases distance = unfavorable)
cost_k_fraction = cost_k / c_app
```

**Top-K attribution:**
```
TopK = argsort_{k} |δ_k| descending, first K entries
```

### 4.4 Output Format

Mode 2 extends the `CostDecomposition` JSONL record with an `appearance_contribution` object:

```json
{
  "type": "cost_decomposition",
  "explanation_mode": [1, 2],
  "frame_id": 42,
  "track_id": 7,
  "detection_idx": 3,
  "component_costs": {"appearance": 0.22, "iou": 0.15},
  "weighted_costs": {"appearance": 0.077, "iou": 0.075},
  "final_cost": 0.152,
  "appearance_contribution": {
    "method": "cosine_decomposition",
    "feature_dim": 512,
    "top_k": 10,
    "top_dims": [23, 87, 145, 312, 401, 89, 201, 56, 478, 333],
    "per_dim_contributions": [-0.031, -0.028, 0.024, -0.019, 0.017,
                               -0.015, 0.014, -0.013, 0.012, 0.011],
    "top_k_fraction": 0.68,
    "unfavorable_dims_count": 6,
    "favorable_dims_count": 4,
    "gradient_available": false
  }
}
```

**Human-readable example:**
> "Appearance cost = 0.077 (aggregate cosine distance = 0.22). Top contributing feature dims: [23, 87, 145] account for 68% of appearance cost. 6 dimensions increase distance (unfavorable), 4 decrease it (favorable). Primary unfavorable dimension: dim 23 (contribution: -0.031)."

### 4.5 Implementation Reference

**Required changes to ExplanationGenerator:**
- Add `explain_feature_contribution(decomp: CostDecomposition, track_features: np.ndarray, det_features: np.ndarray) -> dict`
- Add `_cosine_decompose(f_i: np.ndarray, f_j: np.ndarray, top_k: int) -> dict`

**Required changes to Adapter:**
- Adapters for DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT must expose raw feature vectors via `get_cost_matrix()` or a new `get_feature_vectors()` method.
- The `Detection.features` and `Track.features` fields in `schemas.py` are already defined; adapters must populate them.

**Required changes to CostMatrix schema:**
- Add optional field `feature_vectors: Dict[str, Tuple[np.ndarray, np.ndarray]]` — a dictionary mapping component name (e.g., "appearance") to (track_feat_matrix, det_feat_matrix) where shapes are (N_tracks, D) and (N_dets, D).

---

## 5. Mode 3: Stage-Aware Decomposition

### 5.1 Definition

Mode 3 provides a per-stage breakdown for multi-stage trackers (ByteTrack and BoT-SORT). While Mode 1 explains each (track, detection) pair in isolation, Mode 3 contextualizes the match within the two-stage architecture: it answers the question "why was this match made in Stage 1 vs. Stage 2, and what does that mean?"

**Faithfulness type:** Structural per stage. Each stage has its own independently computed cost matrix; the explanation reads the actual stage-level computations.

**Availability:** ByteTrack and BoT-SORT only. These are the two validated trackers with explicit two-stage assignment.

**Key insight:** A detection matched in Stage 2 was implicitly rejected by Stage 1. The Stage 2 context carries diagnostic weight: a track matched only in Stage 2 (against a low-confidence detection) is more likely to be fragile than one matched in Stage 1. Mode 3 makes this implicit information explicit.

### 5.2 Algorithm

```
Input:  Multi-stage assignment log for a single frame:
          stage_1_matches     = list of (track_id, det_idx, cost) from Stage 1
          stage_1_unmatched_tracks    = list of track_ids
          stage_1_unmatched_dets      = list of det_idxs (high-conf detections)
          stage_2_matches     = list of (track_id, det_idx, cost) from Stage 2
          stage_2_unmatched_tracks    = list of track_ids (unmatched after both stages)
          stage_2_unmatched_dets      = list of det_idxs (low-conf detections)
          detection_confidence_split_threshold  (ByteTrack: track_thresh)

For each Stage 2 match (track_id i, det_idx j):
  1. Confirm that track_id i appears in stage_1_unmatched_tracks.
  2. Find i's best Stage 1 candidate: min cost in stage_1 cost matrix for row i.
  3. Determine Stage 1 rejection reason:
     - If best_stage1_cost > match_thresh: "cost_above_stage1_threshold"
     - If track was re-activated lost track: "track_from_lost_buffer"
  4. Retrieve detection j's confidence: confirm det_j.confidence < track_thresh.
  5. Compute Stage 2 match context:
     - Stage 2 cost for (i, j)
     - Stage 2 threshold (typically same as Stage 1 or lower)
     - Stage 2 detection classification: "low_confidence_detection"

For each Stage 1 unmatched track (not matched in either stage):
  1. Report Stage 1 best cost and threshold comparison.
  2. Note track goes to lost buffer.

Output: Per-stage context records attached to each match and unmatched event.
```

### 5.3 Formal Specification

Let S1 = {(i, j) : matched in Stage 1} and S2 = {(i, j) : matched in Stage 2}. By construction:
- S1 ∩ S2 = ∅ (a pair cannot be matched in both stages)
- For any (i, j) ∈ S2: i ∉ {track_id : (i, j') ∈ S1 for some j'} (Stage 2 tracks were unmatched in Stage 1)

**Stage transition condition (ByteTrack):**
```
det j assigned to Stage 2 ⟺ conf(det_j) < track_thresh
track i eligible for Stage 2 ⟺ i ∈ stage_1_unmatched_tracks
```

**Stage assignment quality metric:**
```
stage_quality(i, j) = 1 if (i, j) ∈ S1
                     = 2 if (i, j) ∈ S2
```

A track matched in Stage 2 to a low-confidence detection is flagged as `fragility_warning: true` in the output, since Stage 2 matches are intrinsically less reliable and more likely to contribute to fragmentation or identity switches.

### 5.4 Output Format

Mode 3 adds a `stage_context` object to each match record:

```json
{
  "type": "cost_decomposition",
  "explanation_mode": [1, 3],
  "track_id": 7,
  "detection_idx": 15,
  "stage": 2,
  "final_cost": 0.61,
  "dominant_component": "iou",
  "stage_context": {
    "stage_matched": 2,
    "stage1_best_cost": 0.82,
    "stage1_threshold": 0.70,
    "stage1_rejection_reason": "cost_above_stage1_threshold",
    "detection_confidence": 0.31,
    "detection_tier": "low_confidence",
    "fragility_warning": true,
    "fragility_reason": "Stage 2 match to low-confidence detection; elevated fragmentation risk."
  }
}
```

For Stage 1 unmatched tracks that were never matched:

```json
{
  "type": "unmatched_track",
  "explanation_mode": [1, 3],
  "track_id": 12,
  "stage_context": {
    "stage1_best_cost": 0.87,
    "stage1_threshold": 0.70,
    "stage1_rejection_reason": "cost_above_stage1_threshold",
    "stage2_eligible": true,
    "stage2_best_cost": 0.91,
    "stage2_threshold": 0.70,
    "final_disposition": "entered_lost_buffer"
  }
}
```

**Human-readable example:**
> "Track 7: not matched in Stage 1 (cost 0.82 > threshold 0.70). Matched in Stage 2 (cost 0.61, IoU dominant). Stage: low-confidence detection (conf=0.31). Warning: Stage 2 match — elevated fragmentation risk."

### 5.5 Implementation Reference

**Required changes to ExplanationGenerator:**
- Add `explain_stage_context(stage1_trace: StageTrace, stage2_trace: StageTrace, tracker_name: str) -> List[dict]`
- This method iterates Stage 2 matches and cross-references with Stage 1 unmatched tracks to build `stage_context` for each.

**Required changes to Adapter:**
- `ByteTrackAdapter` and `BoTSORTAdapter` must expose the detection confidence threshold (`track_thresh`) used for the Stage 1/Stage 2 split.
- The adapter already provides two `CostMatrix` objects per frame (one per stage); the existing schema supports this.

**Required changes to CostMatrix schema:**
- Add optional field `detection_tier: Optional[Dict[int, str]]` — mapping det_idx to "high_confidence" or "low_confidence" for ByteTrack-style trackers.

---

## 6. Mode 4: Plugin-Score Attribution

### 6.1 Definition

Mode 4 attributes the measurable contribution of specific plugin modules — Camera Motion Compensation (CMC/ECC in BoT-SORT/StrongSORT), Noise-Scale-Adaptive Kalman filtering (NSA Kalman in StrongSORT), and Observation-Centric Momentum (OCM in OC-SORT and Deep OC-SORT) — to the final cost of an association. The plugin contribution is quantified as the before/after change in cost induced by the plugin.

**Faithfulness type:** Structural when before/after cost values are directly read from the adapter (the adapter captures both pre-plugin and post-plugin matrices). Proxy when the plugin effect must be estimated from observable inputs and outputs without direct matrix access.

**Availability:** OC-SORT (OCM), BoT-SORT (CMC), StrongSORT (ECC + NSA Kalman), Deep OC-SORT (OCM). See the compatibility matrix in Section 2.2.

**Key insight:** Plugins modify either the bbox predictions (CMC, ECC, OCM) or the Kalman noise model (NSA). By capturing the cost matrix both before and after plugin application, AuditTrack can quantify exactly "how much did camera motion compensation reduce the IoU cost for this pair?" This is a structural question with a definite answer, not an approximation.

### 6.2 Algorithm

The attribution algorithm depends on the plugin type. Two sub-cases are defined:

**Sub-case A: Geometric plugin (CMC, ECC, OCM)**

These plugins modify bbox predictions before cost computation. Attribution proceeds as:

```
Input:  bbox_pre_plugin[i]    — track i's predicted bbox BEFORE plugin transform
        bbox_post_plugin[i]   — track i's predicted bbox AFTER plugin transform
        det_j.bbox             — detection j's bbox

1. Compute IoU cost without plugin:
     c_iou_pre = 1 - IoU(bbox_pre_plugin[i], det_j.bbox)
2. Compute IoU cost with plugin (= actual cost used):
     c_iou_post = 1 - IoU(bbox_post_plugin[i], det_j.bbox)
3. Plugin contribution:
     delta_iou = c_iou_pre - c_iou_post
     (positive delta = plugin reduced IoU cost = favorable)
4. Plugin attribution fraction:
     plugin_frac = delta_iou / c_iou_post  (fractional reduction from plugin)
```

**Sub-case B: Kalman noise plugin (NSA Kalman in StrongSORT)**

NSA Kalman adapts the measurement noise covariance R based on detection confidence. Attribution proceeds as:

```
Input:  noise_scale    — the NSA noise scaling factor applied to R
        det_confidence — detection confidence that drove the noise scale
        innovation     — KF innovation vector (measurement - prediction)
        innovation_cov — innovation covariance S (before NSA scaling)

1. NSA scales R_k = noise_scale^2 * R_default
2. Prediction uncertainty metric:
     sigma_pre_nsa  = sqrt(diag(S))     (without NSA scaling)
     sigma_post_nsa = sqrt(diag(S_nsa)) (with NSA scaling)
3. Attribution note:
     If det_confidence is high (> 0.8): NSA scale ≈ 0.1 → tighter prediction → more precise IoU
     If det_confidence is low (< 0.4):  NSA scale ≈ 1.0 → wider noise → more permissive gating
```

### 6.3 Formal Specification

**CMC/ECC/OCM plugin attribution:**
```
delta_plugin(i, j) = c_iou_pre(i, j) - c_iou_post(i, j)
```

where c_iou_pre is the IoU cost computed against the raw Kalman prediction, and c_iou_post is the IoU cost computed against the plugin-corrected bbox. delta_plugin > 0 means the plugin brought the track closer to the detection (favorable); delta_plugin < 0 means the plugin moved the track further (unfavorable, possible plugin error).

**NSA Kalman attribution:**
```
R_nsa = noise_scale(conf_j)^2 * R_default
noise_scale(c) = 1 - c  (monotone: high confidence → small noise scale → tight filter)
```

The NSA effect is not a cost delta but a prediction confidence quantifier. It is logged as context for understanding why the KF prediction was tight or loose.

### 6.4 Output Format

Mode 4 adds a `plugin_attribution` object to the relevant match records:

```json
{
  "type": "cost_decomposition",
  "explanation_mode": [1, 4],
  "track_id": 7,
  "detection_idx": 3,
  "component_costs": {"iou": 0.33, "appearance": 0.14},
  "weighted_costs": {"iou": 0.194, "appearance": 0.058},
  "final_cost": 0.252,
  "plugin_attribution": {
    "cmc": {
      "method": "ecc",
      "pre_cmc_iou_cost": 0.41,
      "post_cmc_iou_cost": 0.33,
      "delta_iou_cost": -0.08,
      "delta_fraction_of_final": 0.317,
      "interpretation": "CMC reduced IoU cost by 0.08 (19.5% reduction), moving track prediction closer to detection."
    },
    "nsa_kalman": {
      "noise_scale": 0.3,
      "detection_confidence": 0.70,
      "interpretation": "NSA Kalman noise scale 0.3 (conf=0.70): tight noise model, precise prediction."
    }
  }
}
```

For OCM attribution (OC-SORT, Deep OC-SORT):

```json
{
  "plugin_attribution": {
    "ocm": {
      "bbox_kf": [234.1, 445.2, 289.7, 532.1],
      "bbox_ocm": [236.8, 448.0, 292.4, 534.9],
      "pre_ocm_iou_cost": 0.38,
      "post_ocm_iou_cost": 0.31,
      "delta_iou_cost": -0.07,
      "ocm_direction": [0.021, 0.022, 0.021, 0.022],
      "interpretation": "OCM adjusted bbox by direction vector [0.021, 0.022] (observation-centric momentum). IoU cost reduced by 0.07."
    }
  }
}
```

**Human-readable examples:**
> "CMC alignment reduced IoU distance by 0.08 (pre-CMC: 0.41, post-CMC: 0.33). NSA Kalman noise scaling: 0.3 (low detection confidence → tighter prediction)."
> "OCM adjusted track bbox by observation momentum. IoU cost reduced from 0.38 to 0.31 (delta: -0.07)."

### 6.5 Implementation Reference

**Required changes to ExplanationGenerator:**
- Add `explain_plugin_attribution(decomp: CostDecomposition, plugin_metadata: dict) -> dict`
- Add sub-methods: `_explain_cmc(plugin_metadata)`, `_explain_nsa(plugin_metadata)`, `_explain_ocm(plugin_metadata)`

**Required changes to Adapters:**

| Adapter | Required New Data | How to Obtain |
|---------|------------------|---------------|
| `BoTSORTAdapter` | Pre/post-CMC bbox per track | Capture `self.tracker.tracked_stracks[i].tlbr` before and after `self.gmc.apply()` |
| `StrongSORTAdapter` | Pre/post-ECC bbox; NSA noise scale per detection | Capture before/after ECC; NSA scale from `track.noise_scale` attribute |
| `OCSORTAdapter` | Raw KF bbox and OCM-adjusted bbox | Capture `kf_predict()` output before OCM adjustment |
| `DeepOCSORTAdapter` | Same as OCSORTAdapter for OCM component | Same mechanism |

**Required changes to CostMatrix schema:**
- Add optional field `plugin_metadata: Optional[Dict[str, Any]]` — a dictionary containing raw plugin inputs/outputs to be parsed by `explain_plugin_attribution()`. The schema for each plugin key is:
  - `"cmc"`: `{"pre_bboxes": np.ndarray, "post_bboxes": np.ndarray, "transform": np.ndarray}`
  - `"nsa"`: `{"noise_scales": np.ndarray, "det_confidences": np.ndarray}`
  - `"ocm"`: `{"kf_bboxes": np.ndarray, "ocm_bboxes": np.ndarray, "directions": np.ndarray}`

---

## 7. Mode 5: Proxy Explanation

### 7.1 Definition

Mode 5 is reserved for future trackers where one or more cost components are partially opaque — for example, a tracker that uses a learned fusion module to combine IoU and appearance into a single cost scalar, where the individual component contributions are not directly accessible. Mode 5 estimates the contribution of the opaque component from observable input-output pairs.

**Faithfulness type:** Empirical. The explanation is an approximation verified by ablation against real outputs, but is not a direct reading of the computation.

**Availability:** Not applicable to any of the 7 currently validated SORT-family trackers. Modes 1–4 are structurally complete for all currently validated trackers. Mode 5 exists exclusively for future extension.

**Contrast with Mode 6:** Mode 5 assumes partial opacity — one or more components are opaque but the overall cost value is still readable. Mode 6 assumes total opacity — the entire cost function is a black box.

### 7.2 Algorithm

```
Input:  C_total(i, j)         — observable total cost for (track i, detection j)
        c_transparent_k(i, j) — observable costs for non-opaque components k ∈ S_known
        w_k                   — known weights for transparent components
        C_opaque(i, j)        — opaque component cost (NOT directly readable)

Step 1: Estimate the opaque component by residual subtraction:
     C_opaque_est(i, j) = C_total(i, j) - sum_{k in S_known} w_k * c_k(i, j)

Step 2: Estimate confidence of this estimate:
     (a) Collect a reference set of N pairs where the transparent contributions are known.
     (b) Compute residuals for all N pairs: R = C_total - sum(w_k * c_k for k in S_known).
     (c) Fit a Gaussian to R: mu_R, sigma_R.
     (d) Confidence score: conf = 1 - sigma_R / (C_total_mean)
         (low variance → high confidence in the residual estimate)

Step 3: Characterize the primary signal of the opaque component:
     (a) Compute correlation of C_opaque_est with candidate observable signals
         (e.g., embedding similarity, velocity magnitude, spatial proximity).
     (b) Report the highest-correlation signal as the "primary signal."

Step 4: Validate by ablation (offline):
     (a) If ground-truth annotations are available, remove the opaque component
         and measure the change in IDSW rate.
     (b) If the opaque component is zero-ablated and IDSW rate is unchanged,
         the component has no practical effect — report as "negligible."

Output: C_opaque_est, confidence, primary_signal, ablation_result
```

### 7.3 Formal Specification

Let S = S_known ∪ {opaque} be the full component set. The structural constraint is:
```
C(i, j) = sum_{k in S_known} w_k^T * c_k(i, j) + w_opaque^T * C_opaque(i, j)
```

The proxy estimate uses residual subtraction:
```
C_opaque_est(i, j) = [C(i, j) - sum_{k in S_known} w_k^T * c_k(i, j)] / w_opaque^T
```

This estimate is exact if the structural constraint holds exactly (linear combination) and approximate if the tracker uses a more complex fusion (e.g., non-linear gating, learned weighting). The empirical confidence score distinguishes between these cases.

**Validation metric (Empirical Consistency, EC):**
```
EC = 1 - Var[C_opaque_est(i, j) - C_opaque_true(i, j)] / Var[C_total(i, j)]
```
EC close to 1 means the proxy estimate is consistent with the true opaque cost (when ground truth is available). EC < 0.5 means the estimation is unreliable; Mode 5 should report low confidence.

### 7.4 Output Format

```json
{
  "type": "cost_decomposition",
  "explanation_mode": [1, 5],
  "track_id": 7,
  "detection_idx": 3,
  "component_costs": {"iou": 0.15, "opaque_neural": null},
  "proxy_explanation": {
    "opaque_component": "neural_cost_module",
    "estimated_cost": 0.12,
    "confidence": 0.71,
    "confidence_basis": "output_range_analysis_on_500_pairs",
    "primary_signal": "appearance_embedding_similarity",
    "primary_signal_correlation": 0.84,
    "ablation_result": null,
    "faithfulness_type": "empirical",
    "degraded_from": null
  }
}
```

**Human-readable example:**
> "Neural cost component estimated at 0.12 (confidence: 0.71 based on output range analysis). Primary signal: appearance embedding similarity (correlation 0.84). Note: this is a proxy estimate, not structural."

### 7.5 Implementation Reference

Mode 5 is a future development item. When a new tracker with partial opacity is introduced:

**Required changes to ExplanationGenerator:**
- Add `explain_proxy(decomp: CostDecomposition, transparent_costs: dict, total_cost: float, reference_pairs: list) -> dict`
- Add `_estimate_opaque_component(total_cost, transparent_costs, weights)` — implements residual subtraction
- Add `_compute_proxy_confidence(reference_pairs)` — implements Gaussian fitting on residuals

**Required changes to Adapter:**
- New adapter must flag opaque components: `opaque_components: List[str]` in the `AuditableTracker` interface.
- The `CostMatrix` schema extension: `opaque_component_names: Optional[List[str]]` — components whose matrices cannot be directly read.

---

## 8. Mode 6: Surrogate Behavioral Attribution

### 8.1 Definition

Mode 6 is the most general and least faithful explanation mode. It is designed for future end-to-end trackers where the entire cost function is a black box — for example, a transformer-based tracker that produces assignment scores through learned attention without any explicit cost matrix. Mode 6 trains a surrogate model on observable inputs and the tracker's assignment decisions, then uses the surrogate to attribute decisions to interpretable features.

**Faithfulness type:** Post-hoc behavioral. The explanation is an approximation of the tracker's decision boundary from the outside, with no structural connection to the internal computation.

**Availability:** Not applicable to any of the 7 currently validated SORT-family trackers. Mode 6 exists exclusively for future extension.

**Important caveat:** Mode 6 explanations cannot be claimed as structurally faithful. When Mode 6 is used, the JSONL output explicitly flags the explanation as post-hoc and reports surrogate accuracy. The AuditTrack structural faithfulness guarantee does NOT apply to Mode 6 explanations.

### 8.2 Algorithm

Mode 6 uses a LIME-style (Local Interpretable Model-agnostic Explanations) perturbation approach or a shallow decision tree surrogate trained on the tracker's assignment decisions.

```
Input:  Feature set X(i, j) = [iou(i,j), app_sim(i,j), velocity_match(i,j), ...]
        Assignment decision Y(i, j) ∈ {matched, unmatched}  (from the tracker's actual output)
        N_ref reference pairs from the same or similar sequences

Method A: LIME-style perturbation
  1. For each reference pair (i, j), perturb each feature in X(i, j) independently:
       X_perturbed_k(i, j) = X(i, j) but with feature k set to its mean value.
  2. Observe the change in assignment decision (from the actual tracker):
       delta_Y_k(i, j) = Y(X_perturbed_k) - Y(X_original)
  3. Importance score for feature k:
       importance_k = E_{(i,j)} [|delta_Y_k(i, j)|]

Method B: Shallow decision tree surrogate
  1. Collect (X(i,j), Y(i,j)) pairs for all N_ref reference pairs.
  2. Train a depth-3 decision tree on {X, Y}.
  3. Extract feature importances from the tree.
  4. Validate surrogate accuracy: 5-fold CV accuracy on held-out pairs.

Output: Feature importance ranking, surrogate accuracy (CV mean ± std),
        interpretation text
```

### 8.3 Formal Specification

Let the surrogate model f̂(X) approximate the tracker's decision function f(X). The surrogate is evaluated by its **approximation accuracy**:

```
AR = 1/|V| * sum_{(i,j) in V} 1[f̂(X(i,j)) == f(X(i,j))]
```

where V is the validation set and f(X(i,j)) is the tracker's actual decision.

**Faithfulness bound:** The explanation is meaningful only when AR > threshold_AR (default 0.70). If AR < threshold_AR, the surrogate does not accurately replicate the tracker's behavior, and the explanation is flagged as `low_confidence: true`.

**Feature importance (decision tree):**
```
importance_k = sum_{nodes n split on feature k} [impurity_reduction(n) * sample_fraction(n)]
```

Normalized to sum to 1.

### 8.4 Output Format

```json
{
  "type": "cost_decomposition",
  "explanation_mode": [6],
  "track_id": 7,
  "detection_idx": 3,
  "surrogate_attribution": {
    "method": "decision_tree",
    "surrogate_depth": 3,
    "n_reference_pairs": 1200,
    "cv_accuracy": 0.78,
    "cv_accuracy_std": 0.04,
    "faithfulness_type": "post_hoc",
    "structural_guarantee": false,
    "feature_importances": {
      "track_velocity_match": 0.43,
      "appearance_similarity": 0.31,
      "iou": 0.18,
      "detection_confidence": 0.08
    },
    "top_feature": "track_velocity_match",
    "low_confidence": false,
    "explanation_text": "Surrogate attribution: track velocity most influential (importance 0.43), appearance second (0.31). 5-fold CV accuracy: 0.78."
  }
}
```

**Human-readable example:**
> "Surrogate attribution: Track velocity most influential (importance 0.43), appearance second (0.31). 5-fold CV accuracy: 0.78. Warning: post-hoc explanation — no structural faithfulness guarantee."

### 8.5 Implementation Reference

Mode 6 is a future development item. When a new end-to-end tracker is introduced:

**Required changes to ExplanationGenerator:**
- Add `explain_surrogate(feature_matrix: np.ndarray, decision_labels: np.ndarray, method: str = "decision_tree") -> dict`
- Add `_train_surrogate_tree(X, y, depth: int) -> dict`
- Add `_lime_perturbation(X_ref, tracker_fn, feature_names: list) -> dict`

**Required changes to AuditableTracker interface:**
- Add optional method `get_observable_features(frame_id: int) -> np.ndarray` — returns interpretable feature vectors for all (track, detection) pairs.
- The surrogate is trained on these observable features, not the internal representation.

**Required changes to CostMatrix schema:**
- No changes required. Mode 6 operates on observable features, not cost matrix internals.

---

## 9. Mode Compatibility Matrix

The detailed compatibility matrix specifies, for each (mode, tracker) pair, whether the mode is available and at what faithfulness quality level.

| Mode | SORT | DeepSORT | ByteTrack | OC-SORT | BoT-SORT | StrongSORT | Deep OC-SORT |
|------|------|----------|-----------|---------|----------|------------|--------------|
| **1** Direct Cost | Structural | Structural | Structural | Structural | Structural | Structural | Structural |
| **2** Feature Contribution | N/A (no appearance) | Structural (cosine decomp) | N/A (no appearance) | N/A (no appearance) | Structural (cosine decomp) | Structural (cosine decomp) | Structural (cosine decomp) |
| **3** Stage-Aware | N/A (single stage) | N/A (cascade, not 2-stage) | Structural (2 stages) | N/A (single stage) | Structural (2 stages) | N/A (cascade, not 2-stage) | N/A (single stage) |
| **4** Plugin Attribution | N/A (no plugins) | N/A (no plugins) | N/A (no plugins) | Structural (OCM) | Structural (CMC) | Structural (ECC + NSA) | Structural (OCM) |
| **5** Proxy | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| **6** Surrogate | N/A | N/A | N/A | N/A | N/A | N/A | N/A |

**Quality level definitions:**
- **Structural:** Explanation reads actual computation artifacts. Faithfulness is guaranteed by construction.
- **Structural (cosine decomp):** Explanation is a mathematical decomposition of the cosine distance formula, directly derived from feature vectors. No approximation.
- **Structural (per stage):** Each stage has its own independently computed cost matrix; the Stage-Aware explanation reads the actual stage-level computations.
- **N/A:** Mode is not applicable because the required signals are absent from this tracker.

**Notes on edge cases:**

1. **DeepSORT cascade:** DeepSORT's cascade matching is a multi-round single-stage process, not a two-stage architecture in the ByteTrack sense. Stage 3 (Mode 3) is therefore not applicable to DeepSORT. The cascade structure is captured in the `AssignmentResult.solver = "cascade"` field and surfaced in Mode 1 output via per-round match records.

2. **BoT-SORT Stage 2:** BoT-SORT's Stage 2 uses IoU-only (no appearance). When a match occurs in Stage 2, Mode 2 (Feature Contribution) is not applicable to that specific match, even though Mode 2 is globally available for BoT-SORT. The mode selection algorithm checks the stage number before activating Mode 2.

3. **OC-SORT OCM attribution:** OC-SORT's observation-centric momentum is embedded in the IoU computation rather than being a separate cost term. Mode 4's geometric plugin attribution still applies, because the pre-OCM (raw KF bbox) and post-OCM (momentum-adjusted bbox) IoU costs are both computable. However, the "plugin effect" is attributed to the box prediction, not a separate cost component.

4. **Deep OC-SORT appearance model:** The appearance cost in Deep OC-SORT is produced by a learned model trained end-to-end with the tracking objective. The cosine decomposition in Mode 2 still applies (cosine distances are computed in the embedding space of the learned model), but the interpretation of feature dimensions differs from a pre-trained ReID model's dimensions. This is noted in the output via `appearance_attribution_method: "cosine_decomposition_learned_embedding"`.

---

## 10. Faithfulness Properties by Mode

This section formally characterizes the faithfulness of each explanation mode.

### Mode 1: Direct Cost Decomposition

| Property | Value |
|----------|-------|
| Faithfulness type | Structural |
| Evaluation method | Cost identity check: verify `sum(weighted_costs) == final_cost` within 1e-6 |
| Target metric (AR) | AR = 1.000 (exact, by construction) |
| Target metric (EC) | EC = 1.000 (exact, by construction) |
| Target metric (CP) | CP = 1.000 (explanation IS the computation) |
| Degrades to | None (Mode 1 is the universal fallback) |

**Faithfulness guarantee:** For any tracker with an explicit cost matrix (all 7 validated SORT-family trackers), Mode 1 explanations are guaranteed faithful by the read-not-reconstruct principle. The audit layer reads `cost_matrix.components[k][i, j]` directly — the value was computed by the tracker, not approximated.

### Mode 2: Feature Contribution

| Property | Value |
|----------|-------|
| Faithfulness type | Structural (when cosine decomposition is used with actual feature vectors) |
| Evaluation method | Cosine identity check: verify `1 - sum(delta_k for all k) == c_app` within 1e-6 |
| Target metric (AR) | AR = 1.000 (exact decomposition of cosine distance formula) |
| Target metric (EC) | EC = 1.000 (decomposition is algebraically exact) |
| Target metric (CP) | CP ≈ 0.85 (top-K dims capture ~85% of appearance cost variance in practice) |
| Degrades to | Mode 1 (if feature vectors are unavailable from adapter) |

**Faithfulness note:** If the adapter provides only the aggregate appearance cost (not raw feature vectors), Mode 2 cannot be generated and the system degrades to Mode 1. If gradient information is available, the gradient-based ranking may yield a different top-K than the cosine decomposition — both are structurally faithful but capture different notions of "contribution."

### Mode 3: Stage-Aware Decomposition

| Property | Value |
|----------|-------|
| Faithfulness type | Structural per stage |
| Evaluation method | Stage completeness check: verify that Stage 2 matches only contain tracks from Stage 1 `unmatched_tracks` |
| Target metric (AR) | AR = 1.000 per stage (each stage's cost matrix is read exactly) |
| Target metric (EC) | EC = 1.000 (stage assignment is deterministic given thresholds) |
| Target metric (CP) | CP = 1.000 (stage context is read from actual assignment logs) |
| Degrades to | Mode 1 (if tracker does not expose per-stage data, or single-stage tracker) |

### Mode 4: Plugin-Score Attribution

| Property | Value |
|----------|-------|
| Faithfulness type | Structural (when pre/post plugin bboxes are directly captured from adapter) |
| Evaluation method | Plugin delta check: verify `c_iou_post + delta_plugin ≈ c_iou_pre` within 1e-4 |
| Target metric (AR) | AR ≥ 0.98 (minor floating-point error from IoU recomputation) |
| Target metric (EC) | EC ≥ 0.98 (high consistency when bboxes are captured at correct hook points) |
| Target metric (CP) | CP ≈ 0.90 (pre/post delta captures most, not all, of plugin effect) |
| Degrades to | Mode 1 (if pre-plugin bboxes are not captured by adapter, or no plugins present) |

**Faithfulness note:** The structural faithfulness of Mode 4 depends critically on capturing the pre-plugin bbox at the correct hook point in the tracker's pipeline. If the adapter captures the post-plugin bbox as the "pre-plugin" value (e.g., due to incorrect hook placement), the delta will be zero and Mode 4 will silently report no plugin effect. The adapter testing protocol (TRACKER_ADAPTER_INTERFACE.md Section 4) must verify correct hook placement for plugin-enabled trackers.

### Mode 5: Proxy Explanation

| Property | Value |
|----------|-------|
| Faithfulness type | Empirical |
| Evaluation method | Residual consistency: measure Var[C_opaque_est - C_opaque_true] over reference set |
| Target metric (AR) | AR ≥ 0.75 (proxy should predict actual cost ranking correctly in ≥ 75% of cases) |
| Target metric (EC) | EC ≥ 0.65 (residual estimate should account for ≥ 65% of cost variance) |
| Target metric (CP) | CP ≥ 0.60 (proxy captures majority of practical contribution) |
| Degrades to | Mode 1 (if confidence < 0.5 or EC < 0.5; report that opaque component is not characterizable) |

### Mode 6: Surrogate Behavioral Attribution

| Property | Value |
|----------|-------|
| Faithfulness type | Post-hoc behavioral |
| Evaluation method | 5-fold cross-validation accuracy of surrogate vs. actual tracker decisions |
| Target metric (AR) | AR ≥ 0.70 (surrogate must replicate tracker decisions in ≥ 70% of cases) |
| Target metric (EC) | Not applicable (no structural connection) |
| Target metric (CP) | Not applicable (surrogate approximates, does not compute) |
| Degrades to | Informed no-explanation (report "fully opaque tracker — no faithful explanation available") |

**Post-hoc caveat:** When Mode 6 is the only applicable mode, the JSONL output includes a mandatory `post_hoc_warning` field stating that the explanation is a behavioral approximation with no structural guarantee. This is a design requirement to prevent users from over-trusting Mode 6 explanations.

---

## 11. Computational Overhead by Mode

Overhead estimates are relative to Mode 1 baseline overhead (~0.05 ms per matched pair on modern CPU hardware, based on the pure Python implementation in `core/explain.py`).

| Mode | Per-Pair Overhead | Per-Frame Overhead (20 tracks × 25 dets) | Notes |
|------|:-----------------:|:----------------------------------------:|-------|
| **1** Direct Cost | 0.05 ms (baseline) | ~0.05 ms | Pure Python dict operations |
| **2** Feature Contribution | +0.8 ms | ~0.8 ms | Cosine decomposition over D dims (D=512 typical); vectorized with NumPy |
| **3** Stage-Aware | +0.01 ms | ~0.01 ms | Dict lookup on precomputed stage maps |
| **4** Plugin Attribution (CMC/ECC) | +0.3 ms | ~0.3 ms | IoU recomputation for pre-plugin bboxes (20 bboxes) |
| **4** Plugin Attribution (NSA Kalman) | +0.01 ms | ~0.01 ms | Direct attribute read from adapter |
| **4** Plugin Attribution (OCM) | +0.3 ms | ~0.3 ms | Same as CMC — IoU recomputation for pre-OCM bboxes |
| **5** Proxy Explanation | +2.0 ms | ~2.0 ms | Residual subtraction + reference set statistics |
| **6** Surrogate Behavioral | +15 ms | ~15 ms | Decision tree inference on 500 feature vectors |

**Total overhead estimates by tracker:**

| Tracker | Applicable Modes | Estimated Total Overhead per Frame |
|---------|-----------------|-----------------------------------|
| SORT | 1 | ~0.05 ms |
| DeepSORT | 1, 2 | ~0.85 ms |
| ByteTrack | 1, 3 | ~0.06 ms |
| OC-SORT | 1, 4 (OCM) | ~0.35 ms |
| BoT-SORT | 1, 2, 3, 4 (CMC) | ~1.16 ms |
| StrongSORT | 1, 2, 4 (ECC+NSA) | ~1.16 ms |
| Deep OC-SORT | 1, 2, 4 (OCM) | ~1.16 ms |

**Context:** The tracker runtime itself is 10–30 ms/frame. The AuditTrack overhead with all applicable modes is ~1.2 ms/frame for the most mode-rich trackers (BoT-SORT, StrongSORT, Deep OC-SORT), representing 4–12% overhead. This is within the target of < 5 ms/frame stated in the framework design.

**Mode 5 and 6 overhead note:** Modes 5 and 6 are not applicable to the current 7 trackers, and their overhead estimates are provided for planning purposes only. Mode 6's 15 ms overhead would violate the 5 ms/frame target; for online use, Mode 6 should be generated offline on representative sample frames, not on every frame.

---

## 12. Implementation Roadmap

The implementation plan is ordered by priority: modes required for the most trackers first.

### 12.1 Mode 2: Feature Contribution

**Status:** Not implemented. Mode 1 is implemented and complete.

**Development effort estimate:** 8 hours

**Required changes:**

1. **`core/explain.py`** — Add `explain_feature_contribution()` method:
   - Input: `CostDecomposition`, `track_features: np.ndarray`, `det_features: np.ndarray`
   - Implement `_cosine_decompose(f_i, f_j, top_k=10)` using NumPy vectorized operations
   - Return structured dict matching the `appearance_contribution` JSONL schema in Section 4.4

2. **`core/schemas.py`** — Extend `CostMatrix`:
   - Add `feature_vectors: Optional[Dict[str, Tuple[np.ndarray, np.ndarray]]] = None`
   - This field carries `(track_feat_matrix, det_feat_matrix)` for appearance-capable trackers

3. **Adapters** (`adapters/deepsort.py`, `adapters/botsort.py`, `adapters/strongsort.py`, `adapters/deep_ocsort.py`):
   - Populate `CostMatrix.feature_vectors["appearance"]` with `(track_feats, det_feats)` from the tracker's internal feature arrays
   - For DeepSORT: source from `Track.features` (gallery representative) and `Detection.features`
   - For BoT-SORT/StrongSORT/Deep OC-SORT: source from `STrack.curr_feat` and detection feature embeddings

4. **`core/cost.py`** — Extend `CostDecompositionEngine.decompose_frame()`:
   - If `CostMatrix.feature_vectors` is not None and "appearance" is a component, invoke `explain_feature_contribution()` and attach result to `CostDecomposition`

**Testing:** Add unit test verifying cosine identity: `1 - sum(delta_k) == c_app` for synthetic feature vectors.

### 12.2 Mode 3: Stage-Aware Decomposition

**Status:** Not implemented. Stage data is captured in `DecisionTrace.stages` (list of `StageTrace`) but Stage 2 context is not cross-referenced with Stage 1.

**Development effort estimate:** 6 hours

**Required changes:**

1. **`core/explain.py`** — Add `explain_stage_context()` method:
   - Input: `stage1_trace: StageTrace`, `stage2_trace: StageTrace`, `detection_confidences: Dict[int, float]`, `match_threshold: float`
   - For each Stage 2 match, cross-reference Stage 1 unmatched tracks to build `stage_context`
   - Set `fragility_warning: true` for all Stage 2 matches

2. **`core/schemas.py`** — Extend `CostMatrix`:
   - Add `detection_tier: Optional[Dict[int, str]] = None` mapping `det_idx` to `"high_confidence"` or `"low_confidence"`

3. **Adapters** (`adapters/bytetrack.py`, `adapters/botsort.py`):
   - Populate `CostMatrix.detection_tier` using the tracker's internal confidence threshold split
   - ByteTrack: detection tier is determined by `args.track_thresh`; expose this threshold in `CostMatrix` metadata
   - BoT-SORT: same mechanism

4. **`core/engine.py`** — After producing `DecisionTrace` with two `StageTrace` objects:
   - Call `explain_stage_context(stage_traces[0], stage_traces[1], ...)` to attach stage context to all Stage 2 records

**Testing:** Add integration test on a ByteTrack sequence: verify that every Stage 2 match has a track_id that appears in the Stage 1 `unmatched_tracks` list.

### 12.3 Mode 4: Plugin-Score Attribution

**Status:** Not implemented. Plugin metadata fields are not currently populated by any adapter.

**Development effort estimate:** 12 hours (split across 4 adapters)

**Required changes:**

1. **`core/explain.py`** — Add `explain_plugin_attribution()` and sub-methods:
   - `_explain_cmc(plugin_metadata: dict) -> dict` — CMC delta computation
   - `_explain_nsa(plugin_metadata: dict) -> dict` — NSA noise scale reporting
   - `_explain_ocm(plugin_metadata: dict) -> dict` — OCM delta computation

2. **`core/schemas.py`** — Extend `CostMatrix`:
   - Add `plugin_metadata: Optional[Dict[str, Any]] = None`
   - Document expected keys: `"cmc"`, `"nsa"`, `"ocm"` with sub-field schemas

3. **Adapters:**

   | Adapter | Plugin | Hook Point | Effort |
   |---------|--------|-----------|--------|
   | `adapters/botsort.py` | CMC (ECC or sparse OptFlow) | Capture `tracked_stracks[i].tlbr` before and after `gmc.apply()` | 3 hours |
   | `adapters/strongsort.py` | ECC alignment | Same as BoT-SORT CMC; also capture `track.noise_scale` per detection | 3 hours |
   | `adapters/ocsort.py` | OCM | Capture `kf.predict()` output before `speed_direction` adjustment | 3 hours |
   | `adapters/deep_ocsort.py` | OCM (same as OC-SORT) | Same as OC-SORT adapter | 3 hours |

4. **`core/cost.py`** — Extend `CostDecompositionEngine.decompose_frame()`:
   - If `CostMatrix.plugin_metadata` is not None, invoke `explain_plugin_attribution()` and attach result

**Testing:**
- CMC/ECC: verify that `c_iou_pre - c_iou_post = delta_plugin` within 1e-4 using recomputed IoU from pre/post bboxes
- OCM: same verification
- NSA: verify noise scale decreases monotonically with detection confidence

### 12.4 Modes 5 and 6: Future Tracker Support

**Status:** Not implemented. Deferred until a tracker with partial or total opacity is introduced.

**Development effort estimate:**
- Mode 5: 16 hours (residual estimation, confidence scoring, reference set management)
- Mode 6: 24 hours (surrogate training, CV evaluation, LIME perturbation)

**Prerequisite for Mode 5:** A concrete future tracker with a partially opaque cost component. The `AuditableTracker` interface must be extended with `get_opaque_component_names() -> List[str]` before Mode 5 development begins.

**Prerequisite for Mode 6:** A concrete future end-to-end tracker that does not expose a cost matrix. The `AuditableTracker` interface must be extended with `get_observable_features() -> np.ndarray` before Mode 6 development begins.

**Backward compatibility:** Modes 5 and 6 add new JSONL fields (`proxy_explanation`, `surrogate_attribution`) that are absent from records for the current 7 trackers. All existing parsers are unaffected. Parsers for Mode 5/6 records must handle the presence of these fields gracefully.

---

*End of AuditTrack Explanation Hierarchy specification. This document provides sufficient detail for implementing Modes 2–4 for all 7 currently validated SORT-family trackers, and for extending to Modes 5–6 for future trackers.*

*Document prepared for Phase 3 — Advanced Research and Refactor Sprint.*
*AuditTrack project — WACV 2027 submission track.*
