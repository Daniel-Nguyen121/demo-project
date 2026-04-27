# HYPERPARAMETER_SENSITIVITY_PLAN: Parameter Sweep and Diagnostic Impact Analysis

**Document type:** Experimental plan for hyperparameter sensitivity analysis
**Date:** 2026-04-23
**Parent document:** BASELINE_TUNING_PROTOCOL.md

---

## 1. Purpose

This document defines the hyperparameter sensitivity analysis for each of the 7 baseline trackers. The goals are:

1. **Quantify tracking metric sensitivity:** How much does HOTA change when critical parameters are perturbed +/-20%?
2. **Quantify failure profile sensitivity:** How does the failure cause distribution shift when parameters change?
3. **Demonstrate AuditTrack's diagnostic value:** Show that the audit trail reveals *why* metrics change, not just *that* they change.

This analysis is a core contribution of the AuditTrack paper: standard metrics tell you "HOTA dropped by 2 points," while the audit trail tells you "HOTA dropped because threshold_mismatch errors increased by 40%, caused by the stricter IoU threshold rejecting correct matches."

---

## 2. General Protocol

### 2.1 Sweep Design

For each tracker:
- Select 2-3 critical parameters (the ones with highest expected impact)
- Sweep each parameter independently at 5 values: {default * 0.8, default * 0.9, default, default * 1.1, default * 1.2}
- This gives +/-20% perturbation around the default
- For boolean parameters: sweep {True, False}
- For categorical parameters: sweep all valid options

### 2.2 Evaluation

For each configuration:
1. Run the tracker on MOT17-train validation split (MOT17-02, MOT17-04, MOT17-05)
2. Compute HOTA, MOTA, IDF1, IDSW using TrackEval
3. Run AuditTrack failure attribution to produce the failure profile
4. Record the full audit trail at compact verbosity

### 2.3 Analysis

For each parameter sweep:
- Plot HOTA vs. parameter value (line plot with error bars across sequences)
- Plot failure profile distribution vs. parameter value (stacked bar chart)
- Identify which failure categories change the most (delta analysis)
- Show example audit trail entries that explain the shift

---

## 3. Per-Tracker Sensitivity Plans

### 3.1 SORT

**Critical parameters:** `max_age`, `iou_threshold`

| Parameter | Default | Sweep Values | Expected Effect |
|-----------|---------|-------------|-----------------|
| `max_age` | 1 | {1, 2, 3, 5, 8} | Higher values: fewer fragmentations, more FP from stale tracks |
| `iou_threshold` | 0.3 | {0.24, 0.27, 0.30, 0.33, 0.36} | Higher values: fewer FP matches, more FN/fragmentations |

**Expected audit trail changes:**
- Increasing `max_age`: `detection_miss` fragmentations decrease (tracks survive brief occlusions), but `threshold_mismatch` may increase if stale tracks match incorrect detections
- Increasing `iou_threshold`: `threshold_mismatch` increases (correct matches rejected), `motion_surprise` becomes more visible (fast-moving objects fail the stricter threshold)

---

### 3.2 DeepSORT

**Critical parameters:** `max_dist`, `max_iou_distance`

| Parameter | Default | Sweep Values | Expected Effect |
|-----------|---------|-------------|-----------------|
| `max_dist` | 0.2 | {0.16, 0.18, 0.20, 0.22, 0.24} | Stricter appearance gate: fewer appearance matches, more fragmentations |
| `max_iou_distance` | 0.7 | {0.56, 0.63, 0.70, 0.77, 0.84} | Stricter IoU gate: more gated-out pairs, more unmatched tracks |

**Expected audit trail changes:**
- Decreasing `max_dist`: `appearance_ambiguity` errors decrease (only very confident matches accepted), but `threshold_mismatch` increases (correct matches that happen to have appearance distance > threshold are rejected)
- Decreasing `max_iou_distance`: `motion_surprise` errors increase (fast objects with low IoU are gated out even if appearance matches)

---

### 3.3 ByteTrack

**Critical parameters:** `track_thresh`, `match_thresh`

| Parameter | Default | Sweep Values | Expected Effect |
|-----------|---------|-------------|-----------------|
| `track_thresh` | 0.5 | {0.40, 0.45, 0.50, 0.55, 0.60} | Changes the split between Stage 1 and Stage 2 detections |
| `match_thresh` | 0.8 | {0.64, 0.72, 0.80, 0.88, 0.96} | IoU matching strictness |

**Expected audit trail changes:**
- Decreasing `track_thresh`: more detections go to Stage 1, fewer to Stage 2; `confidence_drop` errors decrease (fewer detections relegated to weaker matching)
- Increasing `match_thresh`: `threshold_mismatch` increases (correct matches rejected by stricter threshold); decision margins decrease

---

### 3.4 OC-SORT

**Critical parameters:** `delta_t`, `inertia`

| Parameter | Default | Sweep Values | Expected Effect |
|-----------|---------|-------------|-----------------|
| `delta_t` | 3 | {1, 2, 3, 4, 5} | Window for observation-centric momentum; larger = smoother but laggier |
| `inertia` | 0.2 | {0.16, 0.18, 0.20, 0.22, 0.24} | Weight of velocity in association; higher = more motion-dependent |

**Expected audit trail changes:**
- Increasing `delta_t`: `motion_surprise` errors decrease (longer momentum window smooths out sudden changes), but `occlusion` recovery may degrade (stale momentum from occluded period)
- Increasing `inertia`: `motion_surprise` errors change non-monotonically (too much inertia causes overshoot, too little ignores useful velocity)

---

### 3.5 BoT-SORT

**Critical parameters:** `proximity_thresh`, `appearance_thresh`

| Parameter | Default | Sweep Values | Expected Effect |
|-----------|---------|-------------|-----------------|
| `proximity_thresh` | 0.5 | {0.40, 0.45, 0.50, 0.55, 0.60} | Spatial proximity gate for considering matches |
| `appearance_thresh` | 0.25 | {0.20, 0.22, 0.25, 0.28, 0.30} | Appearance similarity gate |

**Expected audit trail changes:**
- Increasing `proximity_thresh`: more candidate pairs considered, decision margins decrease (more ambiguous options); `appearance_ambiguity` may increase
- Decreasing `appearance_thresh`: stricter appearance gate; `threshold_mismatch` increases for appearance-based decisions

---

### 3.6 StrongSORT

**Critical parameters:** `mc_lambda`, `ema_alpha`

| Parameter | Default | Sweep Values | Expected Effect |
|-----------|---------|-------------|-----------------|
| `mc_lambda` | 0.98 | {0.90, 0.94, 0.98, 1.00} | Appearance vs. IoU weight in matching (1.0 = appearance only) |
| `ema_alpha` | 0.9 | {0.72, 0.81, 0.90, 0.95, 0.99} | Feature EMA decay; lower = more memory of old features |

**Expected audit trail changes:**
- Decreasing `mc_lambda`: more weight on IoU, less on appearance; dominant component shifts from appearance to IoU; `appearance_ambiguity` decreases, `motion_surprise` increases
- Decreasing `ema_alpha`: feature template updates faster; `appearance_ambiguity` may increase (template adapts to distractors) or decrease (template stays current)

---

### 3.7 Deep OC-SORT

**Critical parameters:** `w_assoc_emb`, `aw_param`

| Parameter | Default | Sweep Values | Expected Effect |
|-----------|---------|-------------|-----------------|
| `w_assoc_emb` | 0.75 | {0.60, 0.68, 0.75, 0.82, 0.90} | Weight of appearance embedding in association |
| `aw_param` | 0.5 | {0.40, 0.45, 0.50, 0.55, 0.60} | Adaptive weighting parameter |

**Expected audit trail changes:**
- Increasing `w_assoc_emb`: more reliance on appearance; dominant component shifts to appearance; `appearance_ambiguity` becomes more visible; `motion_surprise` errors may decrease (less reliance on spatial cues)
- `aw_param` modulates the balance dynamically; the audit trail shows frame-by-frame weight variation

---

## 4. Cross-Tracker Sensitivity Comparison

After completing all per-tracker sweeps, produce a cross-tracker comparison:

### 4.1 Sensitivity Magnitude Table

| Tracker | Param 1 | HOTA Range | Param 2 | HOTA Range | Max Sensitivity |
|---------|---------|-----------|---------|-----------|----------------|
| SORT | max_age | [X, Y] | iou_threshold | [X, Y] | +/- Z |
| DeepSORT | max_dist | [X, Y] | max_iou_distance | [X, Y] | +/- Z |
| ... | ... | ... | ... | ... | ... |

### 4.2 Failure Profile Shift Analysis

For each tracker, compute the failure profile at default parameters and at the most perturbed configuration. Report:

```
Delta(failure_profile) = profile(perturbed) - profile(default)
```

This shows which failure categories are most sensitive to hyperparameter choice. Categories that are stable across perturbations are inherent to the tracker architecture; categories that shift dramatically are tuning-dependent.

### 4.3 Diagnostic Value Demonstration

For 2-3 selected examples, produce a detailed narrative:

1. "ByteTrack with match_thresh=0.96 drops HOTA by 3.2 points"
2. Standard metrics say: IDSW increased from 12 to 28, FN increased from 1892 to 2340
3. AuditTrack says: `threshold_mismatch` errors increased from 6% to 31% of all errors. The stricter threshold rejected 16 correct matches where IoU was in the range [0.80, 0.96]. In 11 of these cases, the correct detection was the closest candidate (margin > 0.1), meaning the match was unambiguous but rejected by the threshold.
4. Actionable conclusion: the threshold is too strict for this scene's motion characteristics. A practitioner could adjust it with confidence.

---

## 5. Reporting Format

### 5.1 Per-Tracker Plot Package

For each tracker, produce:
1. **HOTA sensitivity curve:** HOTA vs. parameter value for each swept parameter
2. **Failure profile shift chart:** Stacked bar chart showing failure distribution at each parameter value
3. **Margin distribution shift:** Violin plot of decision margins at default vs. perturbed parameters
4. **Example audit entries:** 2-3 specific (frame, track, detection) triples showing how the audit trail differs between configurations

### 5.2 Summary Table

One table aggregating all trackers:

| Tracker | Most Sensitive Param | HOTA Range | Most Affected Failure Category | Category Shift |
|---------|---------------------|-----------|-------------------------------|---------------|

---

## 6. Computational Budget

| Item | Per Configuration | Per Tracker (5 values x 2 params) | Total (7 trackers) |
|------|------------------|----------------------------------|-------------------|
| Tracking (3 sequences) | ~2 min | ~20 min | ~2.3 hours |
| TrackEval metrics | ~30 sec | ~5 min | ~35 min |
| AuditTrack failure attribution | ~1 min | ~10 min | ~1.2 hours |
| **Total** | | | **~4 hours** |

All experiments run on a single GPU (for detection inference) + CPU (for tracking and audit). The sensitivity analysis is computationally lightweight because detections are cached.

---

*End of hyperparameter sensitivity plan. This analysis demonstrates AuditTrack's core diagnostic value: explaining why metrics change, not just that they change.*
