# WEIGHTING_POLICY: Cost Weight Strategy Analysis for AuditTrack

**Document type:** Design decision analysis -- weighting policy for multi-component cost decomposition
**Date:** 2026-04-23
**Parent document:** AUDITTRACK_FRAMEWORK_DESIGN.md (Layer 3, CostDecomposition)

---

## 1. Problem Statement

AuditTrack decomposes the assignment cost matrix into per-component contributions (IoU, appearance, confidence, CMC, momentum, etc.). To produce a unified cost and identify the **dominant factor** driving each association decision, the framework must combine these components with weights.

The challenge: **different trackers expose different subsets of cost components.** SORT exposes only IoU. DeepSORT exposes IoU and appearance. BoT-SORT exposes IoU, appearance, and CMC metadata. A single fixed weight vector cannot apply uniformly.

This document evaluates four candidate weighting strategies and selects the mainline approach.

---

## 2. Candidate Strategies

### 2.1 Option A: Fixed Global Weights

**Definition:**
Apply a single weight vector to all trackers and all domains:

```
w_iou = 0.50,  w_app = 0.35,  w_conf = 0.15
```

If a tracker does not expose a component, its weight is still allocated but the raw cost defaults to zero.

**Pros:**
- Simplest possible implementation (3 lines of code)
- Fully interpretable: the weights are constants, documented once
- No data dependency, no configuration

**Cons:**
- When a tracker lacks appearance (e.g., SORT), w_app = 0.35 is wasted -- the weighted cost for appearance is always zero, but the denominator includes it, distorting the dominant-fraction metric
- `dominant_fraction` for SORT would always show IoU as dominant with fraction = 0.50 / (0.50 + 0 + 0) after normalization, but the pre-normalization cost sum is wrong
- Cannot meaningfully compare dominant-component distributions across trackers with different component sets

**Verdict:** Rejected for mainline. The distortion of dominant-fraction when components are missing makes cross-tracker comparison unreliable.

---

### 2.2 Option B: Capability-Aware Masking + Renormalization (RECOMMENDED)

**Definition:**
For each tracker T, identify the set of available cost components S_T. Mask out unavailable components and renormalize the base weights so they sum to 1.0 over the available set.

**Base weight vector (prior):**

```
w = {iou: 0.50, appearance: 0.35, confidence: 0.15}
```

**Effective weight for tracker T:**

```
w_k^T = w_k * 1[k in S_T] / Z_T

where Z_T = sum_{k in S_T} w_k
```

This ensures:
1. Only available components receive nonzero weight
2. Weights sum to 1.0 for every tracker
3. The relative priority ordering (IoU > appearance > confidence) is preserved within each subset

**Per-tracker effective weights (see WEIGHTING_FORMULAS.md for full derivation):**

| Tracker | S_T | w_iou^T | w_app^T | w_conf^T |
|---------|-----|---------|---------|----------|
| SORT | {iou} | 1.000 | -- | -- |
| DeepSORT | {iou, appearance} | 0.588 | 0.412 | -- |
| OC-SORT | {iou} | 1.000 | -- | -- |
| ByteTrack | {iou} | 1.000 | -- | -- |
| BoT-SORT | {iou, appearance} | 0.588 | 0.412 | -- |
| StrongSORT | {iou, appearance} | 0.588 | 0.412 | -- |
| Deep OC-SORT | {iou, appearance} | 0.588 | 0.412 | -- |

**Pros:**
- Clean, interpretable: the weight vector is part of the audit trail; practitioners can read and verify it
- No data requirements: weights are deterministic given the tracker's declared capability set
- Handles the core challenge: different trackers, different component sets, uniform framework
- Preserves relative ordering of base weights within any subset
- Cross-tracker comparison is fair: dominant-fraction is computed over the active component set only

**Cons:**
- Does not adapt to scene conditions (density, occlusion level, lighting)
- Base weights (0.50, 0.35, 0.15) are hand-chosen; changing them changes all effective weights

**Verdict:** Selected as mainline. The interpretability and zero-data-dependency properties align with AuditTrack's "structurally faithful" design philosophy.

---

### 2.3 Option C: Capability-Aware + Condition-Aware Heuristic

**Definition:**
Extends Option B with scene-level adjustments applied per-frame or per-sequence:

```
if density(frame) > tau_density:
    w_iou *= (1 + alpha_density)    # motion more reliable in crowds
if avg_confidence(frame) < tau_conf:
    w_conf *= (1 + alpha_conf)      # penalize low-confidence associations harder
# Renormalize after adjustment
```

**Adjustment parameters:**
- `tau_density`: crowd density threshold (default: 15 objects/frame)
- `alpha_density`: IoU boost factor (default: 0.2)
- `tau_conf`: low-confidence threshold (default: 0.4)
- `alpha_conf`: confidence penalty boost (default: 0.3)

**Pros:**
- Adapts to scene conditions: dense scenes favor IoU, low-confidence scenes penalize weak detections
- Still interpretable in principle: adjustments are rule-based, not learned
- Can improve diagnostic quality in extreme conditions

**Cons:**
- Introduces 4+ tunable heuristic parameters (tau_density, alpha_density, tau_conf, alpha_conf)
- These parameters may themselves need tuning per dataset, creating a meta-optimization problem
- Harder to audit: the weight vector is no longer a simple function of tracker capability; it also depends on scene statistics
- Complicates reproducibility: two researchers running the same tracker on the same data could get different audit outputs if they use different heuristic thresholds

**Verdict:** Appendix-only extension. Shown as an optional improvement for practitioners who want scene-adaptive diagnostics. Not part of the main contribution.

---

### 2.4 Option D: Learned Meta-Weighting

**Definition:**
Train a small MLP (or linear model) to predict optimal weights from a feature vector:

```
input = [tracker_capability_vector, scene_stats]
       = [has_iou, has_app, has_conf, has_cmc, has_momentum,
          density, avg_conf, avg_iou, occlusion_rate, ...]

output = [w_iou, w_app, w_conf, ...]  (softmax-normalized)
```

Training objective: maximize correlation between dominant-component prediction and actual error cause (using ground-truth failure attribution as supervision).

**Pros:**
- Optimal adaptation: the weight predictor learns the best weighting for each (tracker, scene) combination
- Could discover non-obvious interactions (e.g., appearance weight should increase in low-density nighttime scenes)

**Cons:**
- **Contradicts the "structurally faithful" claim.** AuditTrack's core value proposition is that explanations are faithful by construction -- they read the actual cost matrix. Introducing a learned weight predictor creates a new black box: why did the model choose w_iou = 0.62 for this frame? The weight predictor itself needs explanation.
- Requires training data: labeled (tracker, scene, optimal_weight) tuples, which do not exist and would need to be generated via grid search
- Loss of interpretability: the weight function is no longer a simple formula; it is a neural network
- Small model risk: if the MLP is too simple, it reduces to Option C; if complex, it overfits
- Evaluation circularity: if weights are optimized to predict failure causes, the failure attribution becomes self-referential

**Verdict:** Rejected. The fundamental incompatibility with AuditTrack's design philosophy (zero learnable parameters, structural faithfulness) makes this option unsuitable.

---

## 3. Decision Summary

| Option | Status | Reason |
|--------|--------|--------|
| A: Fixed global | Rejected | Distorts dominant-fraction for trackers with missing components |
| **B: Capability-aware masking** | **Mainline** | **Interpretable, zero-data, handles variable component sets** |
| C: Condition-aware heuristic | Appendix extension | Adds value but introduces tunable parameters; optional |
| D: Learned meta-weighting | Rejected | Contradicts structural faithfulness; introduces learned black box |

---

## 4. Implementation Notes for Option B

### 4.1 Weight Registration

Each tracker adapter declares its available components via `get_cost_component_names()`. The audit engine computes effective weights at initialization time:

```python
def compute_effective_weights(base_weights: Dict[str, float],
                               available_components: List[str]) -> Dict[str, float]:
    active = {k: v for k, v in base_weights.items() if k in available_components}
    Z = sum(active.values())
    if Z == 0:
        raise ValueError("No active cost components")
    return {k: v / Z for k, v in active.items()}
```

### 4.2 Audit Trail Entry

Every audit log record includes the effective weight vector:

```json
{
    "component_weights": {"iou": 0.588, "appearance": 0.412},
    "weight_policy": "capability_aware_masking",
    "base_weights": {"iou": 0.50, "appearance": 0.35, "confidence": 0.15},
    "available_components": ["iou", "appearance"],
    "normalization_constant": 0.85
}
```

This makes the weighting fully transparent and reproducible.

### 4.3 Extensibility

When a new cost component is introduced (e.g., a future tracker adds a "social force" cost term), the practitioner:
1. Assigns a base weight (e.g., w_social = 0.10)
2. Adds it to the base weight dictionary
3. The masking + renormalization handles everything else automatically

No retraining, no threshold tuning, no model updates.

---

## 5. Appendix: Option C Details (For Reference)

### 5.1 Scene-Adaptive Adjustment Rules

| Condition | Adjustment | Rationale |
|-----------|------------|-----------|
| `density > 15 objects/frame` | `w_iou *= 1.2` | In crowds, spatial proximity is the strongest cue |
| `avg_confidence < 0.4` | `w_conf *= 1.3` | Low-confidence detections need heavier penalization |
| `occlusion_rate > 0.3` | `w_app *= 1.15` | Under occlusion, appearance becomes more important for re-id |
| `motion_variance > threshold` | `w_iou *= 0.8` | Erratic motion makes IoU less reliable |

### 5.2 Why This Is Appendix-Only

The heuristic thresholds (15, 0.4, 0.3) and boost factors (1.2, 1.3, 1.15, 0.8) are not grounded in theory. They would need empirical validation on each dataset. Including them in the mainline would weaken the claim of "no tunable parameters in the audit framework."

---

*End of weighting policy analysis. See WEIGHTING_FORMULAS.md for mathematical formulation and WEIGHTING_DECISION_REPORT.md for final decision record.*
