# WEIGHTING_FORMULAS: Mathematical Formulation of Capability-Aware Cost Weighting

**Document type:** Mathematical specification for Option B (capability-aware masking + renormalization)
**Date:** 2026-04-23
**Parent document:** WEIGHTING_POLICY.md

---

## 1. Notation

| Symbol | Definition |
|--------|-----------|
| T | A specific tracker instance (e.g., SORT, DeepSORT, ByteTrack) |
| K | Universal set of all possible cost component types: {iou, appearance, confidence, cmc, momentum, ...} |
| S_T | Set of cost components available in tracker T, where S_T is a subset of K |
| w_k | Base (prior) weight for component k |
| w_k^T | Effective weight for component k in tracker T |
| Z_T | Normalization constant for tracker T |
| c_k(i, j) | Raw cost of component k between track i and detection j |
| C(i, j) | Final combined cost between track i and detection j |
| 1[P] | Indicator function: 1 if predicate P is true, 0 otherwise |

---

## 2. Base Weight Vector

The base (prior) weight vector encodes the default relative importance of each cost component:

```
w = { iou: 0.50,  appearance: 0.35,  confidence: 0.15 }
```

**Design rationale:**
- IoU receives the highest weight (0.50) because spatial overlap is the most universal and reliable association cue across all SORT-family trackers
- Appearance receives the second-highest weight (0.35) because ReID features, when available, are the strongest discriminative cue for identity preservation
- Confidence receives the lowest weight (0.15) because detection confidence is an indirect signal -- it affects association quality but is not a direct distance metric

These weights reflect a prior ordering: spatial > appearance > confidence. The exact values (0.50, 0.35, 0.15) are chosen to sum to 1.0 and maintain clear separation between tiers.

---

## 3. Capability-Aware Masking + Renormalization

### 3.1 Masking

For tracker T with available components S_T, mask out unavailable components:

```
w_k^masked = w_k * 1[k in S_T]
```

Components not in S_T receive zero weight.

### 3.2 Normalization Constant

```
Z_T = sum_{k in S_T} w_k = sum_{k in K} w_k * 1[k in S_T]
```

Z_T is the sum of base weights over available components only.

### 3.3 Effective Weight

```
w_k^T = w_k * 1[k in S_T] / Z_T
```

**Properties:**
- sum_{k in K} w_k^T = 1.0 (weights sum to unity for every tracker)
- w_k^T = 0 for all k not in S_T (unavailable components have zero weight)
- w_k^T / w_j^T = w_k / w_j for all k, j in S_T (relative ordering preserved within the available set)

---

## 4. Per-Pair Cost Computation

### 4.1 Combined Cost

For a (track i, detection j) pair under tracker T:

```
C(i, j) = sum_{k in S_T} w_k^T * c_k(i, j)
```

### 4.2 Cost Decomposition Record

The audit log records the contribution of each component:

```
decomposition(i, j) = { k: w_k^T * c_k(i, j)  for k in S_T }
```

Each entry in the decomposition represents the weighted contribution of component k to the total cost.

### 4.3 Dominant Factor

```
dominant(i, j) = argmax_{k in S_T} [ w_k^T * c_k(i, j) ]
```

The dominant factor is the component whose weighted cost contribution is largest for a given (track, detection) pair.

### 4.4 Dominant Fraction

```
dominant_fraction(i, j) = max_{k in S_T} [ w_k^T * c_k(i, j) ] / C(i, j)
```

Values close to 1.0 indicate a single component dominates the decision. Values close to 1/|S_T| indicate balanced contribution.

---

## 5. Per-Tracker Effective Weight Vectors

### 5.1 SORT

```
S_SORT = {iou}
Z_SORT = w_iou = 0.50

Effective weights:
  w_iou^SORT = 0.50 / 0.50 = 1.000

Cost: C(i,j) = 1.000 * c_iou(i,j)
Dominant: always "iou" with fraction = 1.000
```

### 5.2 DeepSORT

```
S_DeepSORT = {iou, appearance}
Z_DeepSORT = w_iou + w_appearance = 0.50 + 0.35 = 0.85

Effective weights:
  w_iou^DeepSORT        = 0.50 / 0.85 = 0.588
  w_appearance^DeepSORT  = 0.35 / 0.85 = 0.412

Cost: C(i,j) = 0.588 * c_iou(i,j) + 0.412 * c_appearance(i,j)
Dominant: depends on relative magnitudes of c_iou and c_appearance
```

### 5.3 OC-SORT

```
S_OCSORT = {iou}
Z_OCSORT = w_iou = 0.50

Effective weights:
  w_iou^OCSORT = 0.50 / 0.50 = 1.000

Cost: C(i,j) = 1.000 * c_iou(i,j)
Dominant: always "iou" with fraction = 1.000

Note: OC-SORT's observation-centric momentum modifies the bbox
predictions BEFORE IoU computation. The momentum effect is embedded
in c_iou, not as a separate cost term. The adapter may optionally
expose both c_iou_kf (raw Kalman prediction IoU) and c_iou_ocm
(momentum-adjusted IoU) for diagnostic comparison.
```

### 5.4 ByteTrack

```
S_ByteTrack = {iou}
Z_ByteTrack = w_iou = 0.50

Effective weights (per stage):
  Stage 1: w_iou^ByteTrack = 1.000  (high-confidence detections)
  Stage 2: w_iou^ByteTrack = 1.000  (low-confidence detections)

Cost: C(i,j) = 1.000 * c_iou(i,j)  (computed independently per stage)
Dominant: always "iou" with fraction = 1.000

Note: ByteTrack's two-stage architecture means two separate cost
matrices are produced per frame. Each stage independently uses the
same effective weight vector. The stage information is recorded
alongside the decomposition.
```

### 5.5 BoT-SORT

```
S_BoTSORT = {iou, appearance}
Z_BoTSORT = w_iou + w_appearance = 0.50 + 0.35 = 0.85

Effective weights:
  w_iou^BoTSORT        = 0.50 / 0.85 = 0.588
  w_appearance^BoTSORT  = 0.35 / 0.85 = 0.412

Cost: C(i,j) = 0.588 * c_iou(i,j) + 0.412 * c_appearance(i,j)

Note: BoT-SORT applies camera motion compensation (CMC) to track
predictions before IoU computation. The CMC transform is logged as
metadata but is not a separate cost component -- it modifies c_iou
inputs, not c_iou itself. Stage 2 (low-confidence) uses IoU-only,
so its effective weights collapse to w_iou = 1.000.
```

### 5.6 StrongSORT

```
S_StrongSORT = {iou, appearance}
Z_StrongSORT = w_iou + w_appearance = 0.50 + 0.35 = 0.85

Effective weights:
  w_iou^StrongSORT        = 0.50 / 0.85 = 0.588
  w_appearance^StrongSORT  = 0.35 / 0.85 = 0.412

Cost: C(i,j) = 0.588 * c_iou(i,j) + 0.412 * c_appearance(i,j)

Note: StrongSORT uses ECC (enhanced correlation coefficient) for
camera alignment, similar to BoT-SORT's CMC. ECC is logged as
metadata. StrongSORT also uses NSA Kalman (noise-scale-adaptive),
which modifies the Kalman filter noise based on detection confidence.
This affects c_iou indirectly through better bbox prediction but is
not a separate cost component.
```

### 5.7 Deep OC-SORT

```
S_DeepOCSORT = {iou, appearance}
Z_DeepOCSORT = w_iou + w_appearance = 0.50 + 0.35 = 0.85

Effective weights:
  w_iou^DeepOCSORT        = 0.50 / 0.85 = 0.588
  w_appearance^DeepOCSORT  = 0.35 / 0.85 = 0.412

Cost: C(i,j) = 0.588 * c_iou(i,j) + 0.412 * c_appearance(i,j)

Note: Deep OC-SORT combines OC-SORT's momentum-adjusted IoU with
learned appearance features. The effective weight vector is the same
as DeepSORT/BoT-SORT/StrongSORT since all expose {iou, appearance}.
However, the actual cost values (c_iou, c_appearance) differ because
Deep OC-SORT uses observation-centric momentum for IoU and a jointly
trained appearance model.
```

---

## 6. Summary Table: All Trackers

| Tracker | S_T | Z_T | w_iou^T | w_app^T | w_conf^T | Stages |
|---------|-----|-----|---------|---------|----------|--------|
| SORT | {iou} | 0.50 | 1.000 | -- | -- | 1 |
| DeepSORT | {iou, app} | 0.85 | 0.588 | 0.412 | -- | 1 (cascade) |
| OC-SORT | {iou} | 0.50 | 1.000 | -- | -- | 1 |
| ByteTrack | {iou} | 0.50 | 1.000 | -- | -- | 2 |
| BoT-SORT | {iou, app} | 0.85 | 0.588 | 0.412 | -- | 2 |
| StrongSORT | {iou, app} | 0.85 | 0.588 | 0.412 | -- | 1 (cascade) |
| Deep OC-SORT | {iou, app} | 0.85 | 0.588 | 0.412 | -- | 1 |

**Observation:** With the current 7 trackers, the effective weight vectors collapse to exactly two configurations:
1. IoU-only trackers: w_iou = 1.000
2. IoU + appearance trackers: w_iou = 0.588, w_app = 0.412

This is because none of the 7 trackers expose confidence as a *separate* cost component (confidence affects detection filtering, not the cost matrix). If a future tracker introduces confidence as an explicit cost term, the full 3-weight vector (0.50, 0.35, 0.15) would activate.

---

## 7. Edge Cases

### 7.1 All Components Available

If a tracker exposes all three base components:

```
Z_T = 0.50 + 0.35 + 0.15 = 1.00
w_k^T = w_k  (no renormalization needed)
```

### 7.2 Single Component Available

If a tracker exposes only one component k:

```
Z_T = w_k
w_k^T = w_k / w_k = 1.0
```

The single component receives full weight. Decomposition is trivial.

### 7.3 New Components Beyond the Base Set

If a tracker exposes a component not in the base weight dictionary (e.g., "social_force"), two options:

**Option 1 (default):** Assign a default base weight (e.g., 0.10) and add it to the dictionary:
```
w["social_force"] = 0.10
```

**Option 2 (explicit):** Require the practitioner to specify the base weight when registering the new component. This maintains full control.

### 7.4 Zero Raw Cost

If c_k(i, j) = 0 for some component k in S_T, the weighted contribution is zero but the weight is still active. The dominant factor will be another component. This is correct behavior: a zero IoU cost means the track and detection overlap perfectly, so IoU is not the "problem."

---

## 8. Relationship to Existing Tracker Implementations

Several trackers already implement weighted combination internally:

| Tracker | Internal Weighting | AuditTrack Effective Weights |
|---------|-------------------|------------------------------|
| DeepSORT | lambda_ (typically 0, meaning appearance-only with IoU gating) | w_iou = 0.588, w_app = 0.412 |
| BoT-SORT | Configurable IoU/appearance fusion | w_iou = 0.588, w_app = 0.412 |
| Deep OC-SORT | w_assoc_emb parameter | w_iou = 0.588, w_app = 0.412 |

**Important distinction:** The tracker's internal weights determine the actual cost matrix used for assignment. AuditTrack's effective weights determine how the audit engine *decomposes* and *reports* the cost. These are independent:

- The tracker uses its own weights to compute `combined_cost` (this is what drives the association decision)
- AuditTrack reads the per-component cost matrices and applies its effective weights to produce the audit decomposition
- If the tracker's internal weights differ from AuditTrack's effective weights, the audit decomposition is an analytical overlay, not a reconstruction of the tracker's exact computation

This is acceptable because AuditTrack's goal is **diagnostic comparison across trackers**, not exact reconstruction of each tracker's internal weighting. The fixed base weights ensure a consistent analytical lens.

---

*End of weighting formulas. This document provides the complete mathematical specification for implementing capability-aware cost weighting in the AuditTrack audit engine.*
