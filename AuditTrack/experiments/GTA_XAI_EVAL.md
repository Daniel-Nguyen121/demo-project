# GTA_XAI_EVAL: Detailed XAI Evaluation Protocol

**Document type:** XAI evaluation methodology
**Last updated:** 2026-04-21

**Fixes applied:**
- Edge model = YOLOv11-s (not -m)
- Failure taxonomy = 11 categories from XAI_MECHANISM
- Notation = w_iou / w_app / w_conf everywhere
- Server precision = FP16
- Server FPS = 90-120 on A100
- Calibration = 500 images

---

## 1. Overview

The XAI evaluation answers one question: **Are AuditTrack's explanations faithful to its decisions?**

Four metrics are measured:
1. **Ablation Rate (AR):** Does removing the claimed dominant factor actually change the decision?
2. **Explanation Consistency (EC):** Are explanations stable across equivalent runs?
3. **Completeness (CP):** How often does a single factor dominate the decision?
4. **AUROC for failure prediction:** Do explanation features predict real tracking errors?

All evaluation is performed on **MOT17-train** (7 sequences with ground truth).

---

## 2. Ablation Faithfulness Test

### 2.1 Rationale

If the explanation says "this match was primarily driven by IoU (62% of cost)," then removing the IoU component should change the assignment. If the assignment does not change, the explanation is misleading -- the stated dominant factor was not actually necessary for the decision.

### 2.2 Procedure

```
For each frame F in MOT17-train:
    Run AuditTrack-Full, record audit log
    For each matched pair (track_i, detection_j) in frame F:
        1. Identify dominant cost component D = argmax(w_iou * C_iou, w_app * C_app, w_conf * C_conf)
        2. Create ablated cost matrix:
           - Set weight of D to 0
           - Renormalize remaining weights to sum to 1
           - Recompute cost matrix for this frame
        3. Re-run Hungarian assignment on the ablated cost matrix
        4. Check: is (track_i, detection_j) still matched?
           - YES: ablation did NOT change the decision -> explanation is potentially unfaithful for this pair
           - NO:  ablation DID change the decision -> explanation is faithful for this pair
        5. Record result

AR = (number of pairs where ablation changed the decision) / (total number of matched pairs)
```

### 2.3 Important Details

- **Only re-run the Hungarian solver**, not the entire tracker. The KF predictions and detections remain fixed; only the cost matrix changes.
- **Renormalization:** When w_iou is zeroed, the remaining weights (w_app, w_conf) are scaled so they sum to the original total. E.g., if w_iou=0.50 is zeroed, w_app becomes 0.35/0.50 = 0.70 and w_conf becomes 0.15/0.50 = 0.30.
- **Edge case -- IoU-only mode:** When w_app=0 and w_conf=0 (edge variant), every match has IoU as the dominant factor. Ablating IoU removes all cost information, so AR = 1.0 trivially. Report this case separately with a note.
- **Edge case -- large margin:** If the margin between the best and second-best match is very large (>0.5), ablation is less likely to change the match even if the dominant factor is meaningful. Report AR stratified by margin bins: [0, 0.1), [0.1, 0.3), [0.3+).

### 2.4 Expected Outcome

- **Target:** AR > 0.60
- **Interpretation:** In >60% of cases, the claimed dominant factor is actually necessary for the current assignment.
- **If AR < 0.60:** The explanations are over-stating the importance of individual components. This could happen if all cost terms are highly correlated (e.g., IoU and appearance both agree).

### 2.5 Limitation: Global Assignment Effects

The Hungarian solver performs global optimization. Zeroing the dominant cost for pair (i,j) changes the cost matrix, which may cause reassignment of other pairs (k,l) where k != i and l != j. The ablation test captures the LOCAL effect (did this specific pair change?), but cascading effects on other pairs are not measured. This is acknowledged as a limitation.

**Partial mitigation:** Report the total number of pairs that changed assignment (not just pair (i,j)) when ablating the dominant factor for pair (i,j). If many pairs change, the global assignment effect is significant.

---

## 3. Consistency Test

### 3.1 Rationale

A faithful explanation should be deterministic: given the same input, the same explanation should be produced. Additionally, small perturbations to the input should produce similar explanations.

### 3.2 Exact Consistency (Determinism Check)

```
Run AuditTrack-Full on MOT17-train sequence S, 3 times with identical input.
For each frame F, each matched pair (i,j):
    Compare dominant_factor labels across 3 runs
    EC_exact = (number of pairs with identical dominant factor across all 3 runs) / (total pairs)
```

**Expected:** EC_exact = 1.00 (AuditTrack uses deterministic detector inference and Hungarian solver).

**If EC_exact < 1.00:** Investigate source of non-determinism (e.g., GPU floating-point non-determinism, thread scheduling in TensorRT). Report and explain.

### 3.3 Perturbation Consistency

```
For each frame F in MOT17-train:
    Create 3 perturbed versions: F' = F + N(0, sigma^2), sigma = 1.0 (pixel-level Gaussian noise)
    Run AuditTrack-Full on each perturbed frame
    For each object that is tracked in all 3 perturbed runs:
        Collect the set of dominant_factor labels across 3 runs
        Compute Jaccard similarity of dominant factor sets:
            J = |intersection of dominant factor sets| / |union of dominant factor sets|

EC_perturbed = mean Jaccard similarity across all objects and frames
```

**Target:** EC_perturbed > 0.95

**Interpretation:** Small pixel noise should not flip the dominant factor. If it does, the explanation is fragile and untrustworthy.

### 3.4 Stratified Analysis

Report EC_perturbed stratified by:
- **Dominant fraction:** High (>0.7) vs Low (<0.5). Expect higher consistency when the dominant factor contributes a large fraction.
- **Decision margin:** High (>0.3) vs Low (<0.1). Expect higher consistency when the margin is large.

---

## 4. Completeness Test

### 4.1 Rationale

An explanation is "complete" if it identifies a single primary driver of the decision. If all three cost components contribute roughly equally (33% each), the explanation "the dominant factor is X" is not very informative.

### 4.2 Procedure

```
For each matched pair (i,j) in MOT17-train:
    Compute dominant_fraction = max(w_iou * C_iou, w_app * C_app, w_conf * C_conf) / final_cost
    Record dominant_fraction

CP = (number of pairs with dominant_fraction > 0.50) / (total pairs)
```

### 4.3 Extended Analysis

Report the full distribution of dominant_fraction:
- Histogram with bins [0.33, 0.40), [0.40, 0.50), [0.50, 0.60), [0.60, 0.70), [0.70, 0.80), [0.80, 1.00]
- Mean, median, and standard deviation of dominant_fraction

**Edge case:** When appearance is disabled (w_app=0), the cost is `w_iou * C_iou + w_conf * C_conf` with weights 0.85 and 0.15. The IoU term almost always dominates (dominant_fraction > 0.85). Report the appearance-enabled and appearance-disabled cases separately.

### 4.4 Expected Outcome

- **Target:** CP > 0.70 (appearance enabled), CP > 0.95 (appearance disabled)
- **Interpretation:** In >70% of cases, one cost component accounts for more than half of the total cost. The explanation can point to a clear primary factor.

---

## 5. Comparison Baselines

### 5.1 Grad-CAM on Detector

**Setup:**
- Apply Grad-CAM to the YOLOv11-m detection head for each detection
- Target layer: last convolutional layer before the detection head
- Produce spatial heatmap per detection showing which input regions influenced the confidence

**XAI evaluation adaptation:**
- **Ablation test (adapted):** Mask the top-10% activated pixels (from Grad-CAM heatmap) with mean pixel value. Re-run detection. Measure how often the detection confidence drops by >0.2.
- **Consistency:** Re-run Grad-CAM on 3 perturbed inputs. Compute Jaccard similarity of top-10% activation regions.
- **Completeness:** Not directly applicable (Grad-CAM produces a spatial heatmap, not a factor decomposition). Report as `--`.
- **AUROC:** Use mean Grad-CAM activation over the detection bbox as a feature. Train logistic regression to predict IDSW.

**Key comparison point:** Grad-CAM explains WHERE the detector looked (spatial), while AuditTrack explains WHY a specific association was made (cost decomposition). These answer fundamentally different questions.

### 5.2 Random Attribution

**Setup:**
- For each matched pair, randomly assign the dominant factor as "iou", "appearance", or "confidence" with equal probability (1/3 each)
- Random dominant_fraction drawn from Uniform(0.33, 1.0)

**XAI evaluation:**
- **Ablation test:** Randomly zero one of the three cost components. Measure AR. Expected: AR ~ 0.33 (random chance of picking the right component).
- **Consistency:** EC = ~0.33 under perturbation (random label assignment changes each run).
- **Completeness:** CP depends on the random dominant_fraction distribution. Expected: ~0.50.
- **AUROC:** Use random features for logistic regression. Expected: AUROC ~ 0.50 (chance).

**Purpose:** Establishes the floor for all metrics. If AuditTrack barely exceeds random, the explanations are not meaningful.

### 5.3 Uniform Attribution

**Setup:**
- For each matched pair, assign equal weight (1/3) to each cost component
- dominant_factor = "none" (no single factor dominates)
- dominant_fraction = 0.33 for all pairs

**XAI evaluation:**
- **Ablation test:** AR = 0.00 (since all factors are equally weighted, removing any one of them changes the cost by the same amount -- but the ranking is more likely to remain stable since one-third is removed symmetrically).
- **Consistency:** EC = 1.00 (deterministic assignment of "none").
- **Completeness:** CP = 0.00 (by definition, no factor exceeds 0.50 when all are equal).
- **AUROC:** Use uniform features (all 0.33). Expected: AUROC = 0.50.

**Purpose:** Shows that a "trivial explanation" (everything is equal) scores perfectly on consistency but fails on ablation and completeness.

---

## 6. AUROC for Failure Prediction

### 6.1 Rationale

If the cost decomposition captures meaningful structure, then explanation features should predict when tracking will fail. Specifically, certain patterns in the cost breakdown should be associated with ID switches.

### 6.2 Feature Construction

For each matched pair at frame F, construct a feature vector:

```
features = [
    dominant_fraction,           # how dominant the top factor is
    margin,                      # decision margin over second-best
    iou_cost,                    # raw IoU cost
    appearance_cost,             # raw appearance cost (0 if disabled)
    confidence_cost,             # raw confidence cost
    w_iou * iou_cost / final_cost,    # IoU contribution fraction
    w_app * app_cost / final_cost,    # appearance contribution fraction
    w_conf * conf_cost / final_cost,  # confidence contribution fraction
    is_stage2,                   # 1 if matched in Stage 2
    track_age,                   # frames since track birth
    detection_confidence,        # raw detector confidence
]
```

### 6.3 Label Construction

For each matched pair at frame F:
- **Positive (1):** An ID switch occurs for this track within the next 5 frames
- **Negative (0):** No ID switch occurs for this track within the next 5 frames

### 6.4 Training Protocol

- **Model:** Logistic regression (sklearn LogisticRegression, C=1.0, penalty='l2')
- **Cross-validation:** 5-fold, stratified by sequence (each fold holds out 1-2 sequences)
- **Metrics:** AUROC (primary), AUPRC (secondary, for imbalanced classes), precision@0.5, recall@0.5

### 6.5 Expected Outcome

- **Target:** AUROC > 0.65
- **Interpretation:** Explanation features have predictive value for tracking failures. If AUROC > 0.75, the features are strongly predictive.
- **If AUROC < 0.65:** The explanation features do not capture failure-relevant information. The cost decomposition is truthful (it IS the actual cost) but not diagnostic.

### 6.6 Ablation of Prediction Features

Run logistic regression with subsets of features to identify which explanation features are most predictive:

| Feature subset | Expected behavior |
|---------------|-------------------|
| margin only | High predictive value (low margin = high IDSW risk) |
| dominant_fraction only | Moderate (low dominance = ambiguous match) |
| iou_cost only | Moderate (high IoU cost = poor spatial match) |
| appearance_cost only | High for DanceTrack, low for MOT17 |
| All features | Best AUROC |

---

## 7. Comparison Summary Table

The final output is Table 2 in the paper:

| Method | AR | EC | CP | AUROC |
|--------|:--:|:--:|:--:|:-----:|
| AuditTrack cost decomposition | [TBD, target >0.60] | [TBD, target >0.95] | [TBD, target >0.70] | [TBD, target >0.65] |
| Grad-CAM (on detector) | [TBD] | [TBD] | -- | [TBD] |
| Random attribution | ~0.33 | ~0.33 | ~0.50 | ~0.50 |
| Uniform attribution | ~0.00 | 1.00 | 0.00 | ~0.50 |

---

## 8. Implementation Notes

### 8.1 Computational Cost

| Step | Time estimate | Notes |
|------|-------------|-------|
| AuditTrack run on MOT17-train | ~30 min | Full logging, ~5300 frames across 7 sequences |
| Ablation faithfulness (all pairs) | ~2-3 hours | Re-run Hungarian per ablation per match; CPU-bound |
| Consistency test (6 runs total) | ~3 hours | 3 exact + 3 perturbed runs |
| Completeness analysis | ~10 min | Simple statistics on audit logs |
| Grad-CAM extraction | ~1 hour | Forward+backward pass per detection |
| AUROC training + evaluation | ~30 min | Logistic regression is fast |

**Total: ~7-8 hours** (mostly CPU-bound ablation tests)

### 8.2 Known Limitations

1. **Global assignment effect:** The ablation test measures local faithfulness (does this pair's assignment change?), not global faithfulness (do ALL assignments remain correct?). Acknowledged in the paper.

2. **Correlated cost terms:** If IoU and appearance costs are highly correlated, removing one may not change the assignment because the other compensates. This is not a flaw of the explanation -- it reflects genuine redundancy in the cost function. Report correlation between C_iou and C_app.

3. **Grad-CAM apples-to-oranges:** Grad-CAM explains detection, not association. The comparison is deliberately unfair to illustrate that detection-level XAI is insufficient for association-level questions. Frame this honestly in the paper.

4. **Small sample size for AUROC:** MOT17-train has ~5300 frames but only a small fraction contain IDSW events. The positive class is highly imbalanced. Use AUPRC as a secondary metric and report class balance.

### 8.3 Contingency Plans

| Scenario | Action |
|----------|--------|
| AR < 0.50 | Investigate whether cost terms are correlated. Report AR stratified by margin. Consider tighter ablation (zero + add penalty) instead of just zeroing. |
| AUROC < 0.60 | Report honestly. The cost decomposition is still faithful (it IS the computation) even if not predictive. Reframe: "faithful but not diagnostic." |
| EC_perturbed < 0.90 | Investigate perturbation sensitivity. Report as a limitation. May indicate that dominant factor assignments are unstable near decision boundaries. |

---

*End of XAI evaluation protocol.*
