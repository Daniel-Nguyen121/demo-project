# AuditTrack Weighting Policy v2: Multi-Tier Extension

**Document type:** Method design specification — weighting policy extension for non-native cost components
**Date:** 2026-04-25
**Status:** DRAFT — Phase 4, Advanced Research and Refactor Sprint
**Parent documents:** WEIGHTING_POLICY.md, WEIGHTING_FORMULAS.md
**Supersedes:** Sections 5.3–5.6 notes in WEIGHTING_FORMULAS.md (CMC, NSA Kalman, OCM are now formally specified)

---

## 1. Overview

### 1.1 Purpose of v2

The v1 weighting policy (Option B: capability-aware masking + renormalization) handles cost components that appear directly in a tracker's cost matrix as scalar values. This covers the majority of SORT-family behavior but leaves three classes of components formally underspecified:

1. **Stage-aware components:** costs computed within a specific association stage of a multi-stage tracker (e.g., ByteTrack Stage 1 vs. Stage 2, BoT-SORT close vs. distant tracks)
2. **Proxy components:** plugin modules (CMC/ECC, NSA Kalman, OCM) that modify a primary cost variable rather than contributing a separate scalar cost term
3. **Surrogate components:** fully opaque modules where even I/O inspection is insufficient; post-hoc attribution is the only viable approach

v2 defines a **4-Tier Explanation Framework** that extends v1 to cover all three classes while preserving full backward compatibility.

### 1.2 v1 Policy Recap

The v1 policy (from WEIGHTING_FORMULAS.md) defines:

**Base weight vector:**
```
w = { iou: 0.50,  appearance: 0.35,  confidence: 0.15 }
```

**Effective weight for tracker T:**
```
w_k^T = w_k · 1[k ∈ S_T] / Z_T
where Z_T = sum_{k ∈ S_T} w_k
```

**Properties guaranteed by v1:**
- sum_{k ∈ K} w_k^T = 1.0 for every tracker T
- w_k^T = 0 for all k ∉ S_T
- Relative ordering preserved: w_k^T / w_j^T = w_k / w_j for all k, j ∈ S_T
- Zero learnable parameters; deterministic given S_T

**Per-tracker results under v1:**
| Tracker | S_T | w_iou^T | w_app^T | w_conf^T |
|---------|-----|---------|---------|----------|
| SORT | {iou} | 1.000 | -- | -- |
| DeepSORT | {iou, appearance} | 0.588 | 0.412 | -- |
| OC-SORT | {iou} | 1.000 | -- | -- |
| ByteTrack | {iou} | 1.000 | -- | -- |
| BoT-SORT | {iou, appearance} | 0.588 | 0.412 | -- |
| StrongSORT | {iou, appearance} | 0.588 | 0.412 | -- |
| Deep OC-SORT | {iou, appearance} | 0.588 | 0.412 | -- |

### 1.3 What v2 Adds

v2 introduces the following extensions beyond v1:

| Extension | What it covers | Trackers affected |
|-----------|---------------|-------------------|
| Tier 2: Stage-aware weights | Per-stage weight vectors for multi-stage trackers | ByteTrack, BoT-SORT, DeepSORT (cascade), StrongSORT (cascade) |
| Tier 3: Proxy weights | Estimated contribution of CMC, NSA Kalman, OCM | BoT-SORT, StrongSORT, OC-SORT, Deep OC-SORT |
| Tier 4: Surrogate weights | Post-hoc attribution for opaque components | Future trackers with fully opaque internals |

v2 does **not** change:
- The base weight vector
- The v1 formula for Tier 1 components
- Any existing audit log fields
- The structural faithfulness property for Tier 1 components

---

## 2. 4-Tier Explanation Framework

### 2.1 Tier Definitions

| Tier | Name | Definition | Structural Faithfulness |
|------|------|------------|------------------------|
| **1** | **Native** | Component produces a scalar cost directly in the tracker's cost matrix, accessible at runtime without modification | Full — reads actual cost values |
| **2** | **Stage-aware** | Component appears in a specific association stage of a multi-stage tracker; cost is accessible per-stage by querying the stage-specific cost matrix | Structural — reads actual stage cost values; stage identity is faithful |
| **3** | **Proxy** | Component's effect is estimated from observable I/O (before/after comparison, ablation, or input correlates); not directly accessible as a scalar cost, but empirically validated via controlled observation | Empirical — validated estimation; not direct readout |
| **4** | **Surrogate** | Component is fully opaque; post-hoc behavioral attribution via interpretable approximation methods (LIME, decision trees, etc.); approximation only, not a direct or estimated cost measurement | Approximation only — faithfulness is not guaranteed |

**Formal definitions:**

A component k is **Tier 1 (Native)** for tracker T if and only if:
```
∃ f_k : (track_state, detection) → ℝ  s.t.  c_k(i,j) = f_k(track_i, det_j)
and  f_k is directly computed in T's cost matrix pipeline
```

A component k is **Tier 2 (Stage-aware)** for tracker T if and only if:
```
∃ s ∈ {1,...,S_T} s.t.  c_k^(s)(i,j)  is a scalar in stage s's cost matrix
and  k is not available across all stages simultaneously
```

A component k is **Tier 3 (Proxy)** for tracker T if and only if:
```
c_k(i,j) cannot be read directly or stage-locally,
but  proxy_k(i,j) = E[c_k(i,j) | observable_IO]  is estimable with confidence > τ_min
where τ_min = 0.6  (minimum acceptable confidence factor)
```

A component k is **Tier 4 (Surrogate)** for tracker T if and only if:
```
Tier 1, 2, and 3 conditions all fail,
and  k's effect on association behavior can be approximated by a post-hoc model
```

### 2.2 Tier Assignment Rules

For a given tracker T and component k, tier assignment follows this decision procedure:

```
function assign_tier(T, k):
    if k appears as a scalar in T's cost matrix at any stage:
        if k appears in all stages uniformly:
            return Tier 1
        else:
            return Tier 2
    elif k modifies a Tier-1 cost variable and the modification is observable via I/O:
        if estimate_confidence(k, T) >= τ_min:
            return Tier 3
        else:
            return Tier 4
    else:
        return Tier 4
```

**Key rules:**
1. Tier assignment is per-(component, tracker) pair, not global. The same component may have different tiers across trackers.
2. A component with a Tier-2 appearance in some stages and Tier-1 appearance in others is classified as Tier 2 (the more restrictive tier applies).
3. Plugin modules that modify the input to a cost function (e.g., CMC shifts the predicted bbox before IoU computation) are Tier 3 by default unless a per-stage breakdown is available.
4. Tier assignment must be declared in the tracker adapter's `get_component_tier_profile()` method.

### 2.3 Priority Ordering

When multiple explanation tiers are applicable for a component (e.g., a tracker exposes both a direct stage cost and a proxy estimate), the highest-fidelity tier takes precedence:

```
Priority: Tier 1 (Native) > Tier 2 (Stage-aware) > Tier 3 (Proxy) > Tier 4 (Surrogate)
```

This ensures the audit always uses the most structurally faithful explanation available. The lower-tier estimate may optionally be logged alongside the higher-tier value for validation purposes (see Section 5.4).

---

## 3. Tier 1: Native Components (v1 policy, unchanged)

### 3.1 Formula

For tracker T with native component set S_T^(1) ⊆ S_T:

```
w_k^T = w_k · 1[k ∈ S_T^(1)] / Z_T^(1)

where:
  S_T^(1) = { k ∈ S_T : k is Tier 1 for tracker T }
  Z_T^(1) = sum_{k ∈ S_T^(1)} w_k
```

The combined cost for a (track i, detection j) pair is:

```
C^(1)(i, j) = sum_{k ∈ S_T^(1)} w_k^T · c_k(i, j)
```

This is identical to the v1 formula. No changes.

### 3.2 Implementation

The v1 Python implementation is unchanged:

```python
def compute_effective_weights(base_weights: Dict[str, float],
                               available_components: List[str]) -> Dict[str, float]:
    active = {k: v for k, v in base_weights.items() if k in available_components}
    Z = sum(active.values())
    if Z == 0:
        raise ValueError("No active cost components")
    return {k: v / Z for k, v in active.items()}
```

Called with `available_components = get_tier1_components(T)`.

### 3.3 Audit Log Fields

All existing v1 audit log fields are preserved without modification:

```json
{
    "weight_policy": "capability_aware_masking_v1",
    "base_weights": {"iou": 0.50, "appearance": 0.35, "confidence": 0.15},
    "available_components": ["iou", "appearance"],
    "component_weights": {"iou": 0.588, "appearance": 0.412},
    "normalization_constant": 0.85,
    "component_costs": {"iou": 0.15, "appearance": 0.22},
    "weighted_costs": {"iou": 0.088, "appearance": 0.091},
    "final_cost": 0.179,
    "dominant_component": "appearance",
    "dominant_fraction": 0.508
}
```

**Concrete example — DeepSORT (Tier 1 only):**

DeepSORT has S_T^(1) = {iou, appearance}. Both components are directly accessible in the cost matrix. No Tier 2, 3, or 4 treatment is needed. The v1 formula applies exactly.

---

## 4. Tier 2: Stage-Aware Components

### 4.1 Problem: Multi-Stage Trackers

Multi-stage trackers such as ByteTrack and BoT-SORT run separate Hungarian assignment steps for different subsets of tracks and detections. Each stage has its own cost matrix, potentially with a different component set.

The v1 policy assigns a single weight vector per tracker, which is accurate only when all stages use the same component set. When stages differ in their component sets — e.g., BoT-SORT Stage 1 uses {iou, appearance} while Stage 2 falls back to {iou} only — a stage-uniform weight vector misrepresents Stage 2's cost structure.

v2 formalizes stage-aware weight vectors to resolve this.

**Notation extensions for Tier 2:**

| Symbol | Definition |
|--------|-----------|
| S | Total number of association stages for tracker T |
| s | Stage index, s ∈ {1, ..., S} |
| S_T^(s) | Set of cost components available in stage s of tracker T |
| w_k^{T,s} | Effective weight for component k in stage s of tracker T |
| Z_T^(s) | Normalization constant for stage s of tracker T |
| D^(s) | Detection set for stage s (e.g., high-confidence detections for s=1) |
| TR^(s) | Track set for stage s (e.g., confirmed tracks for s=1) |

### 4.2 Stage Weight Vector Definition

For stage s of tracker T, define the stage-specific active component set as:

```
S_T^(s) = { k ∈ K : k is available as a scalar cost in stage s }
```

Note that S_T^(s) may differ across stages. The full tracker component set is:

```
S_T = union_{s=1}^{S} S_T^(s)
```

The stage normalization constant is:

```
Z_T^(s) = sum_{k ∈ S_T^(s)} w_k
```

### 4.3 Per-Stage Formula

For stage s with active component set S_T^(s), the stage-aware effective weight is:

```
w_k^{T,s} = w_k · 1[k ∈ S_T^(s)] / Z_T^(s)
```

The combined cost for a (track i, detection j) pair in stage s is:

```
C^(s)(i, j) = sum_{k ∈ S_T^(s)} w_k^{T,s} · c_k^(s)(i, j)
```

Each stage's assignment is performed independently over its own cost matrix:

```
A^(s) = Hungarian( C^(s)[TR^(s) × D^(s)] )
```

The overall assignment is the union of per-stage assignments, with later stages operating on the residual unmatched sets from earlier stages:

```
TR^(s+1) = TR^(s) \ matched_tracks(A^(s))
D^(s+1)  = D^(s)  \ matched_detections(A^(s))
```

**Conceptual relationship to v1:**

The Tier 2 formula is identical in structure to the Tier 1 formula; the difference is that S_T^(s) and Z_T^(s) are stage-specific rather than tracker-global. When all stages have the same component set (S_T^(1) = ... = S_T^(S)), the Tier 2 formula reduces exactly to v1.

**Worked example — BoT-SORT:**

Stage 1 (close tracks, high-confidence detections):
```
S_BoTSORT^(1) = {iou, appearance}
Z_BoTSORT^(1) = 0.50 + 0.35 = 0.85
w_iou^{BoTSORT,1}        = 0.50 / 0.85 = 0.588
w_appearance^{BoTSORT,1} = 0.35 / 0.85 = 0.412
```

Stage 2 (distant/unmatched tracks, remaining detections):
```
S_BoTSORT^(2) = {iou}
Z_BoTSORT^(2) = 0.50
w_iou^{BoTSORT,2} = 0.50 / 0.50 = 1.000
```

The audit reports stage 2 as IoU-only, accurately reflecting the tracker's fallback behavior.

**Worked example — ByteTrack:**

Stage 1 (high-confidence detections, D^(1) = { det_j : conf_j ≥ τ_high }):
```
S_ByteTrack^(1) = {iou}
w_iou^{ByteTrack,1} = 1.000
```

Stage 2 (low-confidence detections, D^(2) = { det_j : τ_low ≤ conf_j < τ_high }):
```
S_ByteTrack^(2) = {iou}
w_iou^{ByteTrack,2} = 1.000
```

ByteTrack's two stages are conceptually identical in terms of weight vectors; the difference lies in the detection sets D^(1), D^(2), not in the cost components. Stage identity is still recorded to enable per-stage failure analysis.

### 4.4 Cross-Stage Aggregation

For sequence-level statistics, per-stage costs must be aggregated. Define the stage-aware dominant component as:

```
dominant^(s)(i, j) = argmax_{k ∈ S_T^(s)} [ w_k^{T,s} · c_k^(s)(i, j) ]
```

The aggregate dominant component distribution across all stages is:

```
dist_dominant(k) = ( sum_{s=1}^{S} count_{(i,j) ∈ A^(s)} 1[dominant^(s)(i,j) = k] )
                   / total_matches
```

Where `total_matches = sum_{s=1}^{S} |A^(s)|`.

Cross-stage comparison provides diagnostic insight into how association behavior changes between stages. Specifically, a shift in dominant component from Stage 1 to Stage 2 (e.g., appearance → iou) reveals that the tracker's fallback strategy relies on weaker evidence.

### 4.5 Audit Log Fields

v2 adds the following fields to the existing CostDecomposition record. All new fields are optional; their absence indicates Tier 1 processing.

```json
{
    "type": "cost_decomposition",
    "frame_id": 42,
    "track_id": 7,
    "detection_idx": 3,
    "stage": 2,

    "tier": 2,
    "stage_component_set": ["iou"],
    "stage_weights": {"iou": 1.000},
    "stage_normalization_constant": 0.50,

    "component_costs": {"iou": 0.18},
    "component_weights": {"iou": 1.000},
    "weighted_costs": {"iou": 0.18},
    "final_cost": 0.18,

    "dominant_component": "iou",
    "dominant_fraction": 1.000,
    "decision": "matched",
    "margin": 0.08
}
```

New fields:

| Field | Type | Description |
|-------|------|-------------|
| `tier` | int | Explanation tier used: 1, 2, 3, or 4 |
| `stage_component_set` | list[str] | S_T^(s): component keys active in this stage |
| `stage_weights` | dict(str -> float) | w_k^{T,s}: stage-specific effective weights |
| `stage_normalization_constant` | float | Z_T^(s): sum of base weights for this stage's component set |

The existing `stage` field (int, already present in v1 schema) serves as the stage index.

**DecisionTrace extension for Tier 2:**

The `stages[s]` entry in the DecisionTrace record is extended with:

```json
{
    "stage": 2,
    "tier": 2,
    "stage_component_set": ["iou"],
    "stage_weights": {"iou": 1.000},
    "stage_normalization_constant": 0.50,
    "num_tracks": 4,
    "num_detections": 3,
    "num_matches": 2,
    "...": "..."
}
```

### 4.6 Per-Tracker Stage Weight Specifications

#### ByteTrack — 2 stages (high-confidence / low-confidence)

```
S = 2
Stage 1 (high-confidence detections, D^(1) = {det_j : conf_j >= track_thresh}):
  S_ByteTrack^(1) = {iou}
  Z_ByteTrack^(1) = 0.50
  w_iou^{ByteTrack,1} = 1.000
  Note: tracks eligible = confirmed tracks + tentative tracks

Stage 2 (low-confidence detections, D^(2) = {det_j : det_thresh <= conf_j < track_thresh}):
  S_ByteTrack^(2) = {iou}
  Z_ByteTrack^(2) = 0.50
  w_iou^{ByteTrack,2} = 1.000
  Note: tracks eligible = Stage-1 unmatched confirmed tracks only
```

Key diagnostic insight: both stages have identical weight vectors. Stage-level failure analysis focuses on the difference in detection quality (high vs. low confidence) rather than weighting differences.

#### BoT-SORT — 2 stages (close tracks / distant tracks)

```
S = 2
Stage 1 (IoU + appearance fusion, close tracks):
  S_BoTSORT^(1) = {iou, appearance}
  Z_BoTSORT^(1) = 0.50 + 0.35 = 0.85
  w_iou^{BoTSORT,1}        = 0.50 / 0.85 = 0.588
  w_appearance^{BoTSORT,1} = 0.35 / 0.85 = 0.412
  Note: "close" = IoU distance below proximity_thresh (default: 0.5)

Stage 2 (IoU-only fallback, distant/unmatched tracks):
  S_BoTSORT^(2) = {iou}
  Z_BoTSORT^(2) = 0.50
  w_iou^{BoTSORT,2} = 1.000
  Note: CMC-adjusted IoU is used; CMC effect is Tier 3 (see Section 5)
```

Key diagnostic insight: Stage 2 fallback to IoU-only indicates that appearance features were not available or not reliable enough for the remaining unmatched tracks. A high fraction of matches in Stage 2 suggests appearance is underperforming.

#### DeepSORT — Cascade by track age (effectively N stages)

DeepSORT uses a cascade matching strategy where tracks are processed in order of increasing age (number of frames since last detection). The cascade has `max_age` levels (default: 70), but the cost structure is identical at every level.

```
S = max_age  (default: 70)
Stage s (tracks with age = s):
  S_DeepSORT^(s) = {iou, appearance}  for all s ∈ {1,...,max_age}
  Z_DeepSORT^(s) = 0.85               for all s
  w_iou^{DeepSORT,s}        = 0.588   for all s
  w_appearance^{DeepSORT,s} = 0.412   for all s
  Note: gate = Mahalanobis distance gate applied before cost computation

Cascade aggregated weight vector (same across all levels):
  w_iou^{DeepSORT}        = 0.588
  w_appearance^{DeepSORT} = 0.412
```

Audit handling: DeepSORT's cascade is a priority ordering of the same cost structure, not a change in cost components. The tier = 2 designation is retained to log the cascade stage index for each match, enabling age-stratified failure analysis (e.g., "IDSW concentrated in older tracks"). The effective weight vector is constant across cascade levels.

#### StrongSORT — Cascade similar to DeepSORT, with Tier-3 NSA Kalman and ECC

```
S = max_age  (default: 30)
Stage s (tracks with age = s):
  S_StrongSORT^(s) = {iou, appearance}  for all s
  Z_StrongSORT^(s) = 0.85               for all s
  w_iou^{StrongSORT,s}        = 0.588   for all s
  w_appearance^{StrongSORT,s} = 0.412   for all s

Additional Tier-3 proxy components (separate from stage weights):
  ECC effect: proxy_ecc  (Section 5.2)
  NSA Kalman effect: proxy_nsa  (Section 5.2)
```

The base cascade structure is identical to DeepSORT. ECC (camera alignment) and NSA Kalman (noise-adaptive prediction) modify c_iou indirectly; they are handled by the Tier 3 proxy framework rather than stage weighting.

---

## 5. Tier 3: Proxy Components

### 5.1 Problem: Opaque-Effect Components (CMC, NSA Kalman, OCM)

Several SORT-family trackers include plugin modules that improve association quality without producing a separate scalar cost term. Instead, these modules modify the input to an existing cost function:

| Plugin | Tracker(s) | Effect | Modifies |
|--------|-----------|--------|----------|
| CMC (Camera Motion Compensation) | BoT-SORT | Aligns predicted bboxes to camera frame before IoU | c_iou input (track predicted bbox) |
| ECC (Enhanced Correlation Coefficient) | StrongSORT | Camera alignment, similar to CMC | c_iou input (track predicted bbox) |
| NSA Kalman (Noise-Scale Adaptive) | StrongSORT | Adapts Kalman filter noise to detection confidence | c_iou input (track state covariance) |
| OCM (Observation-Centric Momentum) | OC-SORT, Deep OC-SORT | Interpolates lost track trajectories with observed motion | c_iou input (track predicted bbox) |

Under v1, these effects are logged as metadata but assigned zero explicit weight in the cost decomposition. This is technically correct (the effect is embedded in c_iou) but diagnostically incomplete: a CMC failure that causes a wrong IoU prediction is indistinguishable from a true spatial mismatch.

Tier 3 provides a principled method to **estimate the contribution** of these plugin effects and include them as named components in the audit decomposition with an explicit uncertainty annotation.

### 5.2 Proxy Estimation Method

**General principle:** The proxy contribution of plugin P is the difference in the primary cost value with and without P active:

```
proxy_P(i, j) = c_primary_without_P(i, j) - c_primary_with_P(i, j)
```

A positive proxy_P value indicates the plugin reduced the cost (improved association quality). A negative value indicates the plugin increased the cost (degraded quality for this pair).

**CMC proxy (BoT-SORT, StrongSORT):**

Let c_iou_pre denote the IoU cost computed from the raw Kalman prediction (before CMC alignment), and c_iou_post denote the IoU cost computed after CMC transformation:

```
proxy_cmc(i, j) = c_iou_pre(i, j) - c_iou_post(i, j)
```

Implementation: the tracker adapter captures both the pre-CMC prediction and the CMC-aligned prediction, computes IoU for each against the detection, and logs the difference.

**NSA Kalman proxy (StrongSORT):**

Let c_iou_std denote IoU cost with a standard constant-velocity Kalman filter, and c_iou_nsa denote IoU cost with NSA Kalman (noise adapted to detection confidence):

```
proxy_nsa(i, j) = c_iou_std(i, j) - c_iou_nsa(i, j)
```

Implementation: the adapter retains the standard KF prediction alongside the NSA prediction. The NSA Kalman adjusts the noise covariance matrix Q based on detection confidence; the modified prediction mean is compared against the standard prediction mean.

**OCM proxy (OC-SORT, Deep OC-SORT):**

Let c_iou_kf denote IoU cost with raw Kalman filter prediction, and c_iou_ocm denote IoU cost with observation-centric momentum-adjusted prediction:

```
proxy_ocm(i, j) = c_iou_kf(i, j) - c_iou_ocm(i, j)
```

Implementation: OC-SORT computes a virtual trajectory by interpolating between the last confirmed observation and the current Kalman prediction. The adapter computes IoU for both the raw KF prediction and the OCM-adjusted prediction.

**Important interpretation note:**

The proxy value is a *difference contribution*, not a standalone cost. It measures how much the plugin changes the primary cost relative to a no-plugin baseline. For the audit decomposition, proxy contributions are reported separately from the primary cost component to preserve additive interpretability:

```
c_iou_post(i, j) = c_iou_baseline(i, j) - proxy_P(i, j)
```

The decomposition records c_iou_baseline and proxy_P as separate entries, so their weighted contributions sum to the same total as recording c_iou_post alone.

### 5.3 Proxy Weight Formula

Define the proxy base weight w_proxy_base as the fraction of the primary component's base weight that is attributed to the plugin:

```
w_proxy^T = w_proxy_base · confidence_factor

where:
  w_proxy_base ∈ (0, w_primary)           (set per plugin; see tracker profiles below)
  confidence_factor ∈ [0, 1]              (estimated per frame/sequence; see Section 5.4)
  w_primary = base weight of the primary cost component the plugin modifies
```

**Base weight assignments for validated plugins:**

| Plugin | Primary component | w_primary | w_proxy_base | Rationale |
|--------|------------------|-----------|-------------|-----------|
| CMC | iou | 0.50 | 0.10 | CMC is a correction; its effect is secondary to raw IoU |
| ECC | iou | 0.50 | 0.10 | Same as CMC |
| NSA Kalman | iou | 0.50 | 0.08 | Noise adaptation has smaller effect magnitude than alignment |
| OCM | iou | 0.50 | 0.12 | OCM can significantly change predictions for lost tracks |

When a proxy is active, the primary component's effective weight is reduced by the proxy weight, and the proxy weight is added as a separate entry. The total weight remains 1.0:

```
w_iou_baseline^T = w_iou^T - w_proxy^T / (1 + w_proxy_base / w_iou^T)
```

For practical implementation, the full renormalization is computed over the augmented component set:

```
S_T^augmented = S_T ∪ { proxy names for active plugins }
w_k^T = w_k^augmented / Z_T^augmented
```

where w_k^augmented follows the base weight assignments above, and Z_T^augmented = sum of base weights over the augmented set.

**Worked example — BoT-SORT with CMC proxy active:**

Without proxy:
```
S_BoTSORT = {iou, appearance}, Z = 0.85
w_iou^{BoTSORT} = 0.588, w_app^{BoTSORT} = 0.412
```

With CMC proxy (w_cmc_base = 0.10):
```
S_BoTSORT^augmented = {iou_baseline, cmc, appearance}
Base weights: {iou_baseline: 0.50, cmc: 0.10, appearance: 0.35}
Z^augmented = 0.50 + 0.10 + 0.35 = 0.95
w_iou_baseline^{BoTSORT} = 0.50 / 0.95 = 0.526
w_cmc^{BoTSORT}          = 0.10 / 0.95 = 0.105
w_appearance^{BoTSORT}   = 0.35 / 0.95 = 0.368
```

The CMC contribution to the cost decomposition is:

```
weighted_cost_cmc(i, j) = w_cmc^{BoTSORT} · proxy_cmc(i, j)
                         = 0.105 · (c_iou_pre(i,j) - c_iou_post(i,j))
```

### 5.4 Uncertainty Quantification

The confidence_factor reflects the quality of the proxy estimate. It is computed per association pair (or, for efficiency, per frame or per sequence depending on the logging level).

**Per-pair confidence factors:**

For CMC/ECC:
```
confidence_factor_cmc(i, j) = 1 - |proxy_cmc(i, j)| / (|proxy_cmc(i, j)| + c_iou_post(i, j) + ε)
```
High confidence when the CMC adjustment is small relative to the residual IoU cost (CMC made a minor correction). Low confidence when CMC dominates (the adjustment is large; the baseline without CMC would be very different).

A simpler alternative (used in the reference implementation):

```
confidence_factor = min(1.0, n_frames_with_reliable_cmc / n_total_frames)
```

Where `n_frames_with_reliable_cmc` is the count of frames where the CMC homography estimation returned a low reprojection error (below a threshold set in the adapter configuration).

**For NSA Kalman:**
```
confidence_factor_nsa = detection_confidence_of_det_j
```
NSA Kalman's adaptation is proportional to detection confidence; low-confidence detections produce unreliable NSA corrections.

**For OCM:**
```
confidence_factor_ocm = min(1.0, (max_age - track_age) / max_age)
```
OCM is most reliable for recently lost tracks (low age since loss). Old tracks have accumulated momentum error; the proxy estimate is less trustworthy.

**Minimum confidence threshold:**

If confidence_factor < τ_min (= 0.6), the proxy is degraded to Tier 4 (surrogate) treatment and a warning is added to the audit log. The proxy weight is set to zero and the effect is omitted from the cost decomposition.

### 5.5 Audit Log Fields (with confidence annotation)

Tier 3 components are recorded in a separate section of the CostDecomposition record, clearly distinguished from Tier 1/2 components:

```json
{
    "type": "cost_decomposition",
    "frame_id": 42,
    "track_id": 7,
    "detection_idx": 3,
    "stage": 1,
    "tier": 3,

    "component_costs": {
        "iou_baseline": 0.21,
        "appearance": 0.22
    },
    "component_weights": {
        "iou_baseline": 0.526,
        "appearance": 0.368
    },
    "weighted_costs": {
        "iou_baseline": 0.110,
        "appearance": 0.081
    },

    "proxy_components": {
        "cmc": {
            "proxy_value": 0.06,
            "proxy_weight": 0.105,
            "weighted_proxy_cost": 0.006,
            "confidence_factor": 0.82,
            "estimation_method": "pre_post_iou_difference",
            "tier": 3
        }
    },

    "final_cost": 0.197,
    "dominant_component": "iou_baseline",
    "dominant_fraction": 0.559,

    "tier_profile": {
        "iou_baseline": 1,
        "appearance": 1,
        "cmc": 3
    }
}
```

New fields for Tier 3:

| Field | Type | Description |
|-------|------|-------------|
| `proxy_components` | dict | Map from proxy component name to its record |
| `proxy_components[P].proxy_value` | float | Raw proxy_P(i,j) estimate |
| `proxy_components[P].proxy_weight` | float | w_proxy^T · confidence_factor |
| `proxy_components[P].weighted_proxy_cost` | float | proxy_weight · proxy_value |
| `proxy_components[P].confidence_factor` | float | ∈ [0,1]; quality of the proxy estimate |
| `proxy_components[P].estimation_method` | string | Method used: "pre_post_iou_difference", "ablation", etc. |
| `proxy_components[P].tier` | int | Always 3 for proxy components |
| `tier_profile` | dict | Tier assignment for each component in this record |

---

## 6. Tier 4: Surrogate Components (Future Only)

### 6.1 When Tier 4 Applies

Tier 4 applies when:
1. A component has no direct scalar representation in any stage's cost matrix (Tier 1 and 2 inapplicable), **and**
2. No reliable proxy estimation method exists, either because the I/O boundary is inaccessible or because confidence_factor < τ_min for all candidate proxy methods.

For the current 7 validated SORT-family trackers, no component reaches Tier 4 in normal operation. Tier 4 is specified for:
- Future trackers with fully neural end-to-end association (e.g., attention-based transformer trackers where the "cost" is a learned similarity score without interpretable decomposition)
- Adversarial scenarios where a tracker's cost computation is deliberately obfuscated
- Proxy degradation: when a Tier-3 estimate falls below τ_min and is downgraded

### 6.2 Surrogate Weight Method

When Tier 4 is invoked, the surrogate contribution of component k is estimated using a post-hoc interpretable approximation:

**Method 1: LIME-style local approximation**

For a given (track i, detection j) pair, perturb the input features and observe changes in the tracker's assignment decision. Fit a linear model:

```
Δ_decision ≈ sum_k β_k · Δ_feature_k
```

The surrogate weight is proportional to the fitted coefficient magnitude:

```
w_k^{T,surrogate} = |β_k| / sum_j |β_j|
```

**Method 2: Decision-tree attribution**

Fit a shallow decision tree on a window of N recent frames to predict assignment outcome from feature values. The Gini importance of each feature serves as its surrogate weight.

**Method 3: Gradient-based attribution (for differentiable trackers)**

If the tracker's cost function is differentiable, compute the gradient of the cost with respect to each input feature at the observed feature values:

```
w_k^{T,surrogate} ∝ |∂C(i,j) / ∂feature_k|
```

**Selection rule:** Use the highest-quality method available. Log the method name in the audit record.

**Limitation:** Surrogate weights are approximations of behavioral attribution, not structural decompositions of the cost matrix. Two surrogate estimates for the same (track, detection) pair may differ depending on the approximation method and window size.

### 6.3 Surrogate Audit Log Fields

```json
{
    "type": "cost_decomposition",
    "frame_id": 42,
    "track_id": 7,
    "detection_idx": 3,
    "stage": 1,
    "tier": 4,

    "surrogate_components": {
        "neural_similarity": {
            "surrogate_method": "lime",
            "surrogate_weight": 0.71,
            "surrogate_confidence": 0.58,
            "window_size": 20,
            "faithfulness_r2": 0.64,
            "tier": 4
        }
    },

    "faithfulness_warning": true,
    "faithfulness_warning_message": "Tier 4 surrogate: weights are behavioral approximations, not structural cost decompositions. Results may not be reproducible across runs.",

    "tier_profile": {
        "neural_similarity": 4
    }
}
```

New fields for Tier 4:

| Field | Type | Description |
|-------|------|-------------|
| `surrogate_components` | dict | Map from surrogate component name to its record |
| `surrogate_components[k].surrogate_method` | string | "lime", "decision_tree", or "gradient" |
| `surrogate_components[k].surrogate_weight` | float | Estimated weight from post-hoc model |
| `surrogate_components[k].surrogate_confidence` | float | ∈ [0,1]; confidence in the surrogate estimate |
| `surrogate_components[k].window_size` | int | Number of frames used for local model fitting (LIME/tree) |
| `surrogate_components[k].faithfulness_r2` | float | R² of the surrogate model against the observed decisions |
| `faithfulness_warning` | bool | Always true for Tier 4 records |
| `faithfulness_warning_message` | string | Human-readable faithfulness caveat |

### 6.4 Faithfulness Warning

All Tier 4 audit records must include a faithfulness warning. The AuditTrack framework makes the following **hard guarantees** only for Tier 1 and Tier 2:
- The reported weights reflect the tracker's actual cost structure
- Two identical (track, detection, tracker) tuples produce identical audit records
- The weighted cost sum equals the tracker's actual combined cost

For Tier 3, these guarantees are partially relaxed:
- The proxy estimate may differ from the true plugin contribution by an amount bounded by the confidence_factor
- Reproducibility is maintained (same inputs → same proxy estimate), but accuracy is not guaranteed

For Tier 4, none of the above guarantees hold. Tier 4 results should be treated as diagnostic suggestions, not definitive attributions.

**Paper disclosure requirement:** Any paper results relying on Tier 4 attribution must explicitly disclose the surrogate method and faithfulness_r2 values.

---

## 7. Tier Compatibility Matrix

The following table documents the tier assignment for every (component, tracker) pair across the 7 validated SORT-family trackers. The symbol conventions are:

| Symbol | Meaning |
|--------|---------|
| T1 | Tier 1 — Native scalar cost in cost matrix |
| T2 | Tier 2 — Stage-aware (available per stage) |
| T2* | Tier 2 — Cascade (same component set at every age level; logged for age stratification) |
| T3 | Tier 3 — Proxy estimation from I/O comparison |
| T4 | Tier 4 — Surrogate (future) |
| -- | Component not applicable to this tracker |

| Component | Tier | SORT | DeepSORT | ByteTrack | OC-SORT | BoT-SORT | StrongSORT | Deep OC-SORT |
|-----------|------|------|----------|-----------|---------|----------|------------|--------------|
| IoU cost | 1 | T1 | T1 | T1 | T1 | T1 | T1 | T1 |
| Appearance cost | 1 | -- | T1 | -- | -- | T1 | T1 | T1 |
| Stage structure | 2 | -- | T2* | T2 | -- | T2 | T2* | -- |
| CMC effect | 3 | -- | -- | -- | -- | T3 | -- | -- |
| ECC effect | 3 | -- | -- | -- | -- | -- | T3 | -- |
| NSA Kalman effect | 3 | -- | -- | -- | -- | -- | T3 | -- |
| OCM effect | 3 | -- | -- | -- | T3 | -- | -- | T3 |
| Neural cost (future) | 4 | -- | -- | -- | -- | -- | -- | -- |

**Notes:**
1. "Stage structure (T2)" for ByteTrack means the stage index is logged per match; the weight vector is constant across stages (both stages use {iou}). The T2 designation enables stage-stratified failure analysis even though weights do not differ.
2. "Stage structure (T2*)" for DeepSORT and StrongSORT means cascade-by-age; the weight vector is constant across cascade levels but the age level is logged for age-stratified analysis.
3. BoT-SORT has a genuine T2 weight change: Stage 1 uses {iou, appearance}, Stage 2 falls back to {iou} only. This is the primary motivation for the Tier 2 extension.
4. OCM for OC-SORT is listed as T3 (optional); the v1 spec noted it as "the adapter may optionally expose both costs." Under v2, this optional exposure is now formalized as a Tier 3 proxy.
5. "Neural cost (future)" indicates the T4 column is reserved for future trackers with opaque neural association.

**Structural faithfulness by tier:**

| Tier | Cost values faithful? | Weight formula faithful? | Reproducible? |
|------|----------------------|--------------------------|--------------|
| T1 | Yes — direct readout | Yes — masking + renorm | Yes |
| T2 | Yes — per-stage readout | Yes — stage-aware masking + renorm | Yes |
| T3 | Approximate — I/O difference | Yes — proxy formula | Yes |
| T4 | No — behavioral approximation | Approximate | Conditionally |

---

## 8. Backward Compatibility (v1 -> v2)

v2 is fully backward compatible with v1. This section formally defines the compatibility relationship.

### 8.1 Formal Backward Compatibility Statement

**Theorem (v2 reduces to v1 on Tier-1-only trackers):**

For any tracker T where all cost components are Tier 1 (S_T = S_T^(1), no Tier 2/3/4 components), the v2 policy produces identical outputs to the v1 policy:

```
v2_output(T, frame) = v1_output(T, frame)  for all frames
```

Proof: The v2 Tier 1 formula (Section 3.1) is identical to the v1 formula (WEIGHTING_FORMULAS.md Section 3). For Tier-1-only trackers, no Tier 2/3/4 code paths are activated. No new fields are populated (they default to null/absent). The existing audit log fields are unchanged.

**Corollary:** SORT, and any tracker that exposes only scalar Tier-1 costs, is completely unaffected by v2. No code changes are needed in their adapters.

### 8.2 Field-Level Compatibility

| Field | v1 | v2 | Change |
|-------|----|----|--------|
| `component_costs` | Present | Present | No change |
| `component_weights` | Present | Present | No change |
| `weighted_costs` | Present | Present | No change |
| `final_cost` | Present | Present | No change |
| `dominant_component` | Present | Present | No change |
| `dominant_fraction` | Present | Present | No change |
| `decision` | Present | Present | No change |
| `margin` | Present | Present | No change |
| `stage` | Present | Present | No change |
| `tier` | Absent | **New, optional** | Absent = Tier 1 implied |
| `stage_component_set` | Absent | **New, optional** | Absent = single-stage implied |
| `stage_weights` | Absent | **New, optional** | Absent = v1 weights implied |
| `stage_normalization_constant` | Absent | **New, optional** | Absent = Z_T^(1) implied |
| `proxy_components` | Absent | **New, optional** | Absent = no proxies |
| `surrogate_components` | Absent | **New, optional** | Absent = no surrogates |
| `tier_profile` | Absent | **New, optional** | Absent = all Tier 1 implied |
| `faithfulness_warning` | Absent | **New, optional** | Absent = no warning |

**Rule:** Any v2 parser that encounters an absent optional field must interpret it as the v1 default. Any v1 parser that encounters an unknown field must ignore it (per standard JSON forward compatibility).

### 8.3 Adapter Interface Compatibility

v1 adapter interface:
```python
def get_cost_component_names(self) -> List[str]:
    ...
```

v2 extends this with an optional method:
```python
def get_component_tier_profile(self) -> Dict[str, int]:
    """Returns tier assignment for each component. Default: all Tier 1."""
    return {k: 1 for k in self.get_cost_component_names()}

def get_stage_component_sets(self) -> Dict[int, List[str]]:
    """Returns component set per stage. Default: single stage with all components."""
    return {1: self.get_cost_component_names()}

def get_proxy_estimators(self) -> Dict[str, Callable]:
    """Returns proxy estimation functions. Default: empty (no proxies)."""
    return {}
```

All three methods have sensible defaults. A v1 adapter that does not override them will behave identically to v1.

### 8.4 Audit Engine Version Field

v2 audit logs include a version field in the header record to distinguish v1 from v2:

```json
{
    "type": "header",
    "framework_version": "2.0.0",
    "weighting_policy_version": "v2",
    "...": "..."
}
```

v1 logs have `"framework_version": "1.0.0"` and no `"weighting_policy_version"` field. Downstream tools can use these fields to apply the correct parsing rules.

---

## 9. Implementation Plan

### 9.1 Phase Breakdown

| Phase | Components | Affected trackers | Effort |
|-------|-----------|-------------------|--------|
| 9.1.1 Tier 2 — Stage indexing | Audit all stage indices and log per-match | ByteTrack, BoT-SORT, DeepSORT, StrongSORT | Low |
| 9.1.2 Tier 2 — Stage weight vectors | Compute stage-specific S_T^(s) and w_k^{T,s} | BoT-SORT (genuine weight change) | Medium |
| 9.1.3 Tier 3 — CMC proxy | Implement pre/post IoU capture in BoT-SORT adapter | BoT-SORT | Medium |
| 9.1.4 Tier 3 — ECC + NSA Kalman proxy | Implement pre/post IoU capture in StrongSORT adapter | StrongSORT | Medium |
| 9.1.5 Tier 3 — OCM proxy | Implement KF vs OCM IoU capture in OC-SORT, Deep OC-SORT | OC-SORT, Deep OC-SORT | Medium |
| 9.1.6 Tier 4 — Skeleton | Implement LIME-based surrogate; not used in main experiments | Future | High |
| 9.1.7 Backward compatibility tests | Verify v1 adapters produce identical outputs under v2 engine | All 7 trackers | Low |

### 9.2 Adapter Changes Required

| Tracker | Changes needed | New fields in audit log |
|---------|---------------|------------------------|
| SORT | None | None |
| DeepSORT | Add cascade stage index to log | `stage`, `tier` = 2 |
| ByteTrack | Add stage index (already partially done) | `stage`, `tier` = 2, `stage_weights` |
| OC-SORT | Add OCM proxy estimation | `proxy_components.ocm` |
| BoT-SORT | Add Stage 2 weight vector + CMC proxy | `stage_weights`, `proxy_components.cmc` |
| StrongSORT | Add cascade stage index + ECC proxy + NSA proxy | `stage`, `tier`, `proxy_components.ecc`, `proxy_components.nsa` |
| Deep OC-SORT | Add OCM proxy estimation | `proxy_components.ocm` |

### 9.3 Priority Order

The implementation priority follows the impact on the paper's experimental claims:

1. **Tier 2 for BoT-SORT** (highest priority): BoT-SORT's Stage 2 fallback to IoU-only is a genuine weighting change that affects cross-tracker comparison results. This must be implemented before the main experimental runs.

2. **Tier 3 for CMC (BoT-SORT) and OCM (OC-SORT, Deep OC-SORT)**: These proxies enable failure attribution for the most diagnostically interesting components. CMC failures and OCM momentum errors are expected to appear in the experimental results.

3. **Tier 2 for ByteTrack and DeepSORT/StrongSORT (cascade)**: Stage indexing for diagnostic stratification. Lower urgency; main results are not affected since weight vectors are constant across cascade levels.

4. **Tier 3 for ECC/NSA Kalman (StrongSORT)**: Lower urgency; these are second-order effects compared to CMC/OCM.

5. **Tier 4 skeleton**: Future work; not required for the current submission.

### 9.4 Validation Criteria

A v2 implementation is considered correct when:
- [ ] v1 adapters produce byte-identical audit outputs under v2 engine (backward compatibility test)
- [ ] BoT-SORT Stage 2 records contain `stage_weights = {"iou": 1.000}` and `stage_normalization_constant = 0.50`
- [ ] BoT-SORT Stage 1 records contain `stage_weights = {"iou": 0.588, "appearance": 0.412}`
- [ ] CMC proxy values are non-null for frames where CMC is active in BoT-SORT
- [ ] Confidence factors are in [0, 1] for all proxy records
- [ ] `sum(weighted_costs.values()) + sum(proxy.weighted_proxy_cost for proxy in proxy_components.values()) == final_cost` within 1e-6

---

## 10. Summary

v2 extends the AuditTrack weighting policy from a single-tier framework (Tier 1 only) to a 4-tier framework that covers the full spectrum of SORT-family cost components:

| Tier | Name | Faithfulness | Current scope |
|------|------|-------------|---------------|
| 1 | Native | Full | All 7 trackers (primary cost components) |
| 2 | Stage-aware | Structural | ByteTrack, BoT-SORT, DeepSORT, StrongSORT |
| 3 | Proxy | Empirical | BoT-SORT (CMC), StrongSORT (ECC, NSA), OC-SORT (OCM), Deep OC-SORT (OCM) |
| 4 | Surrogate | Approximation | Future only |

**Key design decisions:**
- Tier priority order ensures the most faithful available explanation is always used
- The proxy formula (pre/post I/O difference) is grounded in the same structural reasoning as the v1 masking formula: it measures what the component actually contributes, not a proxy for a proxy
- Backward compatibility is unconditional: SORT and all Tier-1-only trackers are completely unaffected
- The confidence_factor mechanism provides principled uncertainty quantification for Tier 3, preventing unreliable proxy estimates from polluting the audit record
- Tier 4 is specified but quarantined: its use triggers a mandatory faithfulness warning and must be disclosed in any paper results

**Relationship to the paper contribution:**

v2 does not change AuditTrack's primary contribution (the audit abstraction layer, cost decomposition, and cross-tracker comparison framework). It refines the weighting policy to handle components that were previously logged as metadata only. The practical effect is that BoT-SORT's two-stage behavior and the CMC/OCM/NSA plugin effects become first-class audit citizens — they appear in the cost decomposition with explicit weights and confidence annotations, enabling more precise failure attribution for these trackers.

---

## Appendix A: Notation Reference

| Symbol | Definition | First defined |
|--------|-----------|---------------|
| T | A specific tracker instance | WEIGHTING_FORMULAS.md |
| K | Universal set of all possible cost component types | WEIGHTING_FORMULAS.md |
| S_T | Set of cost components available in tracker T | WEIGHTING_FORMULAS.md |
| w_k | Base (prior) weight for component k | WEIGHTING_FORMULAS.md |
| w_k^T | Effective weight for component k in tracker T (Tier 1) | WEIGHTING_FORMULAS.md |
| Z_T | Normalization constant for tracker T (Tier 1) | WEIGHTING_FORMULAS.md |
| c_k(i, j) | Raw cost of component k between track i and detection j | WEIGHTING_FORMULAS.md |
| C(i, j) | Final combined cost between track i and detection j | WEIGHTING_FORMULAS.md |
| S | Number of association stages for tracker T | This document |
| s | Stage index, s ∈ {1,...,S} | This document |
| S_T^(s) | Set of cost components active in stage s | This document |
| w_k^{T,s} | Effective weight for component k in stage s | This document |
| Z_T^(s) | Normalization constant for stage s | This document |
| D^(s) | Detection set for stage s | This document |
| TR^(s) | Track set for stage s | This document |
| proxy_P(i,j) | Proxy contribution of plugin P for pair (i,j) | This document |
| w_proxy^T | Proxy weight for tracker T | This document |
| confidence_factor | Quality weight for proxy estimate ∈ [0,1] | This document |
| τ_min | Minimum acceptable confidence factor (= 0.6) | This document |

---

## Appendix B: Per-Tracker Tier Profiles (Complete)

#### SORT
```
Tier profile: all Tier 1
  iou: Tier 1 (direct scalar in cost matrix)
Stages: 1
Proxy components: none
Surrogate components: none
v2 changes vs v1: none
```

#### DeepSORT
```
Tier profile:
  iou: Tier 1
  appearance: Tier 1
  stage (cascade by age): Tier 2*
Stages: max_age (default: 70), constant component set across stages
Stage weights:
  S_DeepSORT^(s) = {iou, appearance}  for all s
  w_iou^{DeepSORT,s} = 0.588, w_app^{DeepSORT,s} = 0.412  for all s
Proxy components: none
Surrogate components: none
v2 changes vs v1: stage index logged per match; weight vectors unchanged
```

#### ByteTrack
```
Tier profile:
  iou: Tier 1
  stage structure: Tier 2
Stages: 2
  Stage 1: S^(1) = {iou}, w_iou^{ByteTrack,1} = 1.000
  Stage 2: S^(2) = {iou}, w_iou^{ByteTrack,2} = 1.000
Proxy components: none
Surrogate components: none
v2 changes vs v1: stage weights explicitly logged; weight vectors unchanged
```

#### OC-SORT
```
Tier profile:
  iou: Tier 1
  ocm: Tier 3 (optional; activate via adapter config)
Stages: 1
Proxy components:
  ocm: proxy_ocm(i,j) = c_iou_kf(i,j) - c_iou_ocm(i,j)
       w_ocm_base = 0.12, confidence_factor = f(track_age)
Surrogate components: none
v2 changes vs v1: OCM proxy now formally specified and optionally logged
```

#### BoT-SORT
```
Tier profile:
  iou: Tier 1
  appearance: Tier 1
  stage structure: Tier 2
  cmc: Tier 3
Stages: 2
  Stage 1: S^(1) = {iou, appearance}, w_iou = 0.588, w_app = 0.412
  Stage 2: S^(2) = {iou},             w_iou = 1.000
Proxy components:
  cmc: proxy_cmc(i,j) = c_iou_pre_cmc(i,j) - c_iou_post_cmc(i,j)
       w_cmc_base = 0.10, confidence_factor = f(homography_reprojection_error)
Surrogate components: none
v2 changes vs v1: Stage 2 weight vector change (1.000 vs 0.588); CMC proxy added
```

#### StrongSORT
```
Tier profile:
  iou: Tier 1
  appearance: Tier 1
  stage (cascade by age): Tier 2*
  ecc: Tier 3
  nsa_kalman: Tier 3
Stages: max_age (default: 30), constant component set
Stage weights:
  S_StrongSORT^(s) = {iou, appearance}  for all s
  w_iou^{StrongSORT,s} = 0.588, w_app^{StrongSORT,s} = 0.412  for all s
Proxy components:
  ecc:         proxy_ecc(i,j) = c_iou_pre_ecc(i,j) - c_iou_post_ecc(i,j)
               w_ecc_base = 0.10
  nsa_kalman:  proxy_nsa(i,j) = c_iou_standard_kf(i,j) - c_iou_nsa_kf(i,j)
               w_nsa_base = 0.08, confidence_factor = det_confidence_j
Surrogate components: none
v2 changes vs v1: ECC and NSA Kalman proxies formally specified and logged
```

#### Deep OC-SORT
```
Tier profile:
  iou: Tier 1
  appearance: Tier 1
  ocm: Tier 3
Stages: 1
Proxy components:
  ocm: proxy_ocm(i,j) = c_iou_kf(i,j) - c_iou_ocm(i,j)
       w_ocm_base = 0.12, confidence_factor = f(track_age)
Surrogate components: none
v2 changes vs v1: OCM proxy formally specified and logged
```

---

*End of Weighting Policy v2. This document extends WEIGHTING_FORMULAS.md and WEIGHTING_POLICY.md. Implementation should proceed in the priority order defined in Section 9.3.*
