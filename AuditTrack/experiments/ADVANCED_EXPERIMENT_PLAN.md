# AuditTrack Advanced Experiment Plan

**Document type:** Advanced experiment plan — Phase 7 (Advanced Research and Refactor Sprint)
**Date:** 2026-04-25
**Extends:** GTA_EXPERIMENT_PIPELINE.md (Blocks 1-5, ~37 A100-hours)

---

## 1. Overview

### 1.1 New Blocks in This Sprint

This document specifies five experiment blocks introduced in Phase 7 of the AuditTrack research and refactor sprint. Two blocks are entirely new contributions to the evaluation portfolio; three are targeted enhancements to existing blocks.

| Block | Type | Title | Relationship to Prior Work |
|-------|------|-------|---------------------------|
| Block 6 | New | Plugin-Aware Cost Analysis | Extends cross-tracker analysis from Block 1/3 |
| Block 7 | New | Stage-Aware Decomposition | Exploits multi-stage structure exposed in Block 1 |
| Block 8 | Enhancement of Block 3 | Domain-Aware Failure Shift | Strengthens failure attribution with cross-dataset evidence |
| Block 9 | Enhancement of Block 5 | Parameter Sensitivity of Decomposition | Strengthens ablation block with rank-stability analysis |
| Block 10 | Enhancement of Block 4/5 | Audit Overhead Measurement | Precise logging overhead across all 7 trackers |

**Scientific motivation.** Blocks 1-5 establish that AuditTrack produces correct tracking results (Block 1), faithful and complete explanations (Block 2), and attributable failure categories (Block 3), with acceptable overhead (Blocks 4-5). Phase 7 adds three scientifically distinct claims:

1. The decomposition is diagnostically meaningful: dominant components predict which plugin drives different failure types, and this signal differs across trackers (Block 6).
2. For multi-stage trackers, decomposition reveals stage-level failure profiles, a granularity unavailable from accuracy metrics alone (Block 7).
3. The decomposition is stable: its diagnostic conclusions are robust to parameter perturbation, even when raw failure counts change (Block 9).

Block 8 provides the environmental context for these claims by documenting how failure profiles shift across dataset conditions. Block 10 provides a precise, per-tracker overhead characterization across four log levels.

### 1.2 Relationship to Existing Experiment Pipeline

The advanced blocks reuse all infrastructure from Blocks 1-5 and add no new dataset downloads or detector training runs. Specifically:

- **Shared detection caches:** All tracker runs in Blocks 6-10 use pre-computed detection outputs produced in Block 1 (detections/{dataset}_seed{S}/).
- **Shared audit logs:** Block 6, 7, 8 analysis re-reads the JSONL audit logs generated in Blocks 1 and 3.
- **Shared tracker checkpoints:** No additional model training is required.
- **Additive compute:** New GPU-hours arise only from tracker inference runs on new tracker-dataset combinations not covered in Blocks 1-5.

### 1.3 Total Compute Budget

| Source | A100-hours |
|--------|-----------|
| Original pipeline (Blocks 1-5) | 37.0 |
| Block 6: Plugin-Aware Cost Analysis | 3.0 |
| Block 7: Stage-Aware Decomposition | 2.0 |
| Block 8: Domain-Aware Failure Shift | 4.5 |
| Block 9: Parameter Sensitivity | 3.5 |
| Block 10: Audit Overhead | 2.0 |
| **Grand total** | **52.0** |

Edge device time (Jetson Orin Nano) is unchanged from Block 4: 5 hours. Block 10 Jetson runs are subsumed by Block 4 configurations.

---

## 2. Block 6: Plugin-Aware Cost Analysis

### 2.1 Research Question

Does AuditTrack's cost decomposition reveal which plugin component dominates different failure types, and does this pattern differ across trackers in a manner consistent with each tracker's architectural plugin set?

### 2.2 Hypothesis

**H6.1 (Appearance-dominant IDSW):** For appearance-capable trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), the appearance cost component will be the dominant cost component at IDSW failure frames more often than at non-failure frames. Specifically, the fraction of IDSW failures where appearance is the dominant component will exceed 0.40 for all four appearance trackers.

**H6.2 (IoU-dominant everything):** For IoU-only trackers (SORT, ByteTrack, OC-SORT), the IoU component is the sole available component (w_iou^T = 1.0) and thus trivially dominates all failure types. This is a structural property, not a predictive signal. We verify this computationally to confirm that the adapters report correct effective weight vectors.

**H6.3 (Cross-tracker divergence):** The chi-squared test of independence for (failure_type, dominant_component) will produce statistically significant results (p < 0.05) for appearance-capable trackers but will be degenerate (undefined or uninformative) for IoU-only trackers, because IoU-only trackers collapse the distribution to a single column.

These hypotheses are falsifiable: if appearance-capable trackers do not show elevated appearance dominance at IDSW frames (H6.1 fails), it suggests that the decomposition is not capturing failure-relevant signal, and the base weight vector requires re-examination.

### 2.3 Methodology

#### 2.3.1 Tracker Classification

| Tracker Class | Trackers | S_T | Dominant Component (possible) |
|---------------|----------|-----|-------------------------------|
| IoU-only | SORT, ByteTrack, OC-SORT | {iou} | Always iou (trivial) |
| Appearance-capable | DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT | {iou, appearance} | iou or appearance |

Note: None of the 7 trackers in the current suite expose confidence as an explicit cost-matrix component; the confidence term is absorbed into detection filtering. All effective weight vectors therefore collapse to one of two configurations: w_iou = 1.0 (IoU-only) or (w_iou = 0.588, w_app = 0.412) (appearance-capable).

#### 2.3.2 Failure Event Collection

For each tracker T and dataset D in {MOT17-train, DanceTrack-val}:

1. Run tracker T with AuditTrack full logging.
2. Use TrackEval to identify IDSW events and track-loss events (fragmentations + FN frames), using ground-truth annotations.
3. For each IDSW event at frame F, track id T_i:
   - Look up the JSONL audit record for frame F.
   - Identify the (track, detection) match record for T_i (the incorrect match).
   - Record: `(tracker, dataset, frame_id, failure_type="idsw", dominant_component, dominant_fraction)`.
4. For each track-loss event (track T_i disappears when GT is still present):
   - Look up the last frame before disappearance.
   - Record the dominant component of the last-seen match for T_i.
   - Record: `(tracker, dataset, frame_id, failure_type="track_loss", dominant_component, dominant_fraction)`.
5. As a control, sample an equal number of non-failure frames per tracker and record the same fields.

#### 2.3.3 Dominant-Component Breakdown Table

For each tracker, produce a contingency table:

```
failure_type    | dominant_iou | dominant_appearance | total
---------------------------------------------------------
idsw            |    N_11      |       N_12          |  N_1.
track_loss      |    N_21      |       N_22          |  N_2.
non_failure     |    N_31      |       N_32          |  N_3.
---------------------------------------------------------
total           |    N_.1      |       N_.2          |  N..
```

For IoU-only trackers, N_.2 = 0 by construction (single-column degenerate table). Report separately.

#### 2.3.4 Statistical Test

For each appearance-capable tracker:

- **Test:** Pearson chi-squared test for independence between `failure_type` (idsw vs. non-failure, ignoring track_loss for this comparison) and `dominant_component` (iou vs. appearance).
- **Null hypothesis H0:** Failure type and dominant component are statistically independent.
- **Alternative:** Failure type and dominant component are dependent (IDSW events are associated with elevated appearance dominance).
- **Statistic:** chi-squared with 1 degree of freedom (2x2 table).
- **Significance threshold:** p < 0.05, Bonferroni-corrected for 4 trackers: p_corrected < 0.0125.
- **Effect size:** Cramer's V = sqrt(chi2 / (N * 1)).

For IoU-only trackers, the test is not applicable (degenerate table). Report as "N/A (single-component tracker)."

### 2.4 Measurements

The following quantities are computed and recorded for every (tracker, dataset) combination:

| Measurement | Definition | Type |
|-------------|-----------|------|
| dominant_component | argmax_{k in S_T} [w_k^T * c_k(i,j)] | Categorical per event |
| dominant_fraction | max_{k in S_T} [w_k^T * c_k(i,j)] / C(i,j) | Scalar in (0, 1] |
| failure_type | "idsw", "track_loss", or "non_failure" | Categorical per event |
| contingency_table | Breakdown of (failure_type, dominant_component) counts | Table per tracker |
| chi2_statistic | Pearson chi-squared value | Scalar per tracker |
| chi2_pvalue | Associated p-value | Scalar per tracker |
| cramers_v | Effect size | Scalar per tracker |

All measurements are stored per-event in a CSV:
`results/block6/plugin_cost_events_{tracker}_{dataset}.csv`

### 2.5 Expected Outputs

#### Table 6: Plugin-Aware Dominant Component Breakdown

**Placement:** Main paper, Section 4.6 (or supplementary if space-limited)

**Structure:**
- Rows: 7 trackers, grouped by class (IoU-only vs. appearance-capable)
- Columns: P(dominant=iou | idsw), P(dominant=app | idsw), P(dominant=iou | non-failure), P(dominant=app | non-failure), chi2, p-value, Cramer's V
- Footer note: "IoU-only trackers are single-component; chi-squared is not applicable."
- Statistical values: p-values reported with asterisk notation (* p<0.05, ** p<0.01, *** p<0.001)

**Caption template:** "Plugin-aware dominant component analysis on [DATASET]. For each tracker, we report the conditional probability that a given cost component dominates at IDSW failures versus matched non-failure frames. Chi-squared tests independence between failure type and dominant component for appearance-capable trackers. Results confirm that appearance cost drives IDSW failures in appearance-capable trackers but not in IoU-only trackers."

#### Figure 6: Plugin-Aware Breakdown Bar Chart

**Placement:** Main paper (half-column or full-column)

**Content:**
- Grouped bar chart per tracker.
- Two groups per tracker: IDSW events and non-failure events.
- Each bar stacked by dominant_component (blue = iou, green = appearance).
- X-axis: trackers (7), grouped by class.
- Y-axis: fraction of events.
- Title annotation: "* p<0.0125" over appearance-capable trackers where test is significant.

**Tool:** matplotlib

### 2.6 GPU-Hours Estimate

| Task | Tracker Runs | A100-hours |
|------|-------------|-----------|
| Run 7 trackers on MOT17-train (full log, 1 seed) | 7 | 1.0 |
| Run 7 trackers on DanceTrack-val (full log, 1 seed) | 7 | 1.0 |
| Event extraction and chi-squared tests (CPU-bound) | -- | 0.0 |
| Figure generation (CPU-bound) | -- | 0.0 |
| Contingency | buffer | 1.0 |
| **Block 6 Total** | | **3.0** |

Note: MOT17-train runs may be reused from Block 3 if audit logs were retained. DanceTrack-val requires fresh runs as it was not covered in Blocks 1-3 at full logging level.

---

## 3. Block 7: Stage-Aware Decomposition

### 3.1 Research Question

For multi-stage trackers (ByteTrack and BoT-SORT), do stage 1 (high-confidence) and stage 2 (low-confidence) association decisions exhibit distinct failure profiles and cost distributions, as predicted by their architectural roles?

### 3.2 Hypothesis

**H7.1 (Stage 2 ghost tracks):** Stage 2 associations in ByteTrack are more likely to produce ghost-track false positives than stage 1 associations. We define a ghost-track event as a track that is matched in stage 2 but has no corresponding GT object with IoU > 0.3. The ghost-track rate at stage 2 will exceed the ghost-track rate at stage 1 by at least 2x.

**H7.2 (Stage 1 IoU cost distribution):** The IoU cost distribution at stage 1 stochastically dominates the IoU cost distribution at stage 2. That is, stage 1 decisions have lower IoU costs (better spatial overlap) than stage 2 decisions. A two-sample Kolmogorov-Smirnov test will reject the null hypothesis that both stages draw from the same IoU cost distribution (p < 0.01).

**H7.3 (BoT-SORT stage 2 appearance suppression):** For BoT-SORT, which uses IoU-only in its stage 2, the appearance cost component is entirely absent from stage 2 audit records (dominant_component = "iou" with dominant_fraction = 1.0 for all stage 2 decisions). This is a structural verification of the adapter's correctness.

**H7.4 (BoT-SORT stage 1 appearance advantage):** For BoT-SORT's stage 1 (appearance-capable), IDSW events will show a higher appearance dominance fraction compared to ByteTrack's stage 1 (IoU-only). This establishes that the appearance plugin specifically adds failure differentiation at the stage where it is active.

These hypotheses are independently falsifiable. H7.1 is falsifiable through standard precision analysis against GT. H7.2 is falsifiable through the KS test. H7.3 is a sanity check for implementation correctness. H7.4 requires comparing two trackers, not just two stages.

### 3.3 Methodology

#### 3.3.1 Multi-Stage Tracker Coverage

| Tracker | Stage 1 | Stage 2 | Stage 1 Cost | Stage 2 Cost |
|---------|---------|---------|-------------|-------------|
| ByteTrack | High-conf dets (conf >= tau_high = 0.6) | Low-conf dets (tau_low <= conf < tau_high) | IoU-only | IoU-only |
| BoT-SORT | High-conf dets, with appearance + CMC | Low-conf dets, IoU-only fallback | IoU + appearance | IoU-only |

#### 3.3.2 Per-Decision Stage Recording

For each tracker T in {ByteTrack, BoT-SORT}, dataset D in {MOT17-train, MOT20-val}:

1. Run T with AuditTrack full logging. The CostMatrix dataclass records the `stage` field (1 or 2) per assignment step.
2. For each matched pair (track_i, detection_j) in the audit log:
   - Record: `(tracker, dataset, frame_id, stage, dominant_component, dominant_fraction, iou_cost, appearance_cost, is_gt_matched, outcome)`.
   - `is_gt_matched`: Whether the detection has a GT correspondence with IoU > 0.3.
   - `outcome`: "true_positive", "ghost_track", "id_switch", "continued_track".
3. The `outcome` field requires cross-referencing with TrackEval ground-truth error log.

#### 3.3.3 Stage x Failure-Type Breakdown Table

For each tracker, produce a 2 x K table where rows are stages (1, 2) and columns are failure outcomes:

```
stage   | true_positive | ghost_track | idsw | continued_correct | total
-----------------------------------------------------------------------
stage 1 |    N_11       |    N_12     | N_13 |       N_14        |  N_1.
stage 2 |    N_21       |    N_22     | N_23 |       N_24        |  N_2.
```

Convert counts to fractions within each row (fraction of stage 1 decisions that are each outcome, etc.).

#### 3.3.4 Statistical Tests

**KS test for cost distributions (H7.2):**
- For each tracker, collect all IoU cost values from stage 1 decisions and all from stage 2 decisions.
- Compute: KS statistic D = sup_x |F_1(x) - F_2(x)|, where F_1 and F_2 are the empirical CDFs of stage 1 and stage 2 IoU costs.
- Two-sided KS test p-value.
- Significance threshold: p < 0.01.

**Ghost-track rate comparison (H7.1):**
- Compute ghost_track_rate_s = N_{s, ghost} / N_{s, total} for s in {1, 2}.
- Two-proportion z-test (or Fisher's exact if counts are small) comparing stage 1 and stage 2 ghost-track rates.
- Report: rate difference, 95% confidence interval, and p-value.

### 3.4 Measurements

| Measurement | Definition | Type |
|-------------|-----------|------|
| stage | 1 or 2 (assignment round) | Categorical per decision |
| iou_cost | c_iou(i,j) at the time of decision | Scalar per decision |
| appearance_cost | c_app(i,j) or 0 if unavailable | Scalar per decision |
| dominant_component | argmax of weighted costs | Categorical per decision |
| outcome | "true_positive", "ghost_track", "idsw", "continued_correct" | Categorical per decision |
| ghost_track_rate_per_stage | N_ghost / N_total for each stage | Scalar per (tracker, dataset, stage) |
| ks_stat | Two-sample KS statistic comparing stage 1 vs. stage 2 IoU costs | Scalar per (tracker, dataset) |
| ks_pvalue | Associated p-value | Scalar per (tracker, dataset) |

All raw decisions are stored per-tracker in:
`results/block7/stage_decisions_{tracker}_{dataset}.csv`

### 3.5 Expected Outputs

#### Table 7: Stage x Outcome Breakdown

**Placement:** Main paper, Section 4.7 (or supplementary)

**Structure:**
- Rows: stage 1 and stage 2 for ByteTrack and BoT-SORT (4 rows total, 2 per tracker)
- Columns: N_decisions, fraction_true_positive, fraction_ghost_track, fraction_idsw, ghost_rate_ratio (stage2/stage1)
- Statistical annotation: KS statistic and p-value in a footnote row per tracker.

**Caption template:** "Stage-aware association outcomes for multi-stage trackers on [DATASET]. Stage 2 (low-confidence) associations produce more ghost-track false positives than stage 1 associations. For BoT-SORT, appearance cost is absent from stage 2 records by construction (IoU-only fallback). KS test compares IoU cost distributions between stages."

#### Figure 7: Stage Cost Distributions (Box Plots)

**Placement:** Main paper or supplementary

**Content:**
- Two-panel figure (one panel per tracker: ByteTrack, BoT-SORT).
- Each panel: box plots of IoU cost distributions for stage 1 (blue) and stage 2 (orange).
- For BoT-SORT: additional box plot of appearance cost at stage 1 only (stage 2 has no appearance cost).
- Annotations: KS p-value between stage 1 and stage 2 IoU distributions.
- X-axis: cost component x stage combinations.
- Y-axis: cost value.

**Tool:** matplotlib (seaborn boxplot)

### 3.6 GPU-Hours Estimate

| Task | Tracker Runs | A100-hours |
|------|-------------|-----------|
| ByteTrack on MOT17-train (full log) | 1 | 0.25 |
| BoT-SORT on MOT17-train (full log) | 1 | 0.25 |
| ByteTrack on MOT20-val (full log) | 1 | 0.5 |
| BoT-SORT on MOT20-val (full log) | 1 | 0.5 |
| Stage decision extraction + KS tests (CPU) | -- | 0.0 |
| Figure generation (CPU) | -- | 0.0 |
| Contingency buffer | -- | 0.5 |
| **Block 7 Total** | | **2.0** |

Note: MOT17-train runs may be reused from Block 3 logs if stage information was recorded. If the Block 3 runs used COMPACT logging (which does not include stage-level records), fresh FULL logging runs are required.

---

## 4. Block 8 (Enhanced Block 3): Domain-Aware Failure Shift

### 4.1 Research Question

Do tracker failure profiles shift systematically when moving from moderate-density, appearance-distinct pedestrian scenes (MOT17) to dense crowd scenes (MOT20) and high-appearance-similarity motion scenes (DanceTrack)? And does the direction of the shift differ between appearance-capable and IoU-only trackers in a manner consistent with the architectural hypothesis?

### 4.2 Hypothesis

**H8.1 (DanceTrack appearance confusion):** On DanceTrack (high appearance similarity, low instance discriminability), the fraction of IDSW failures attributed to `appearance_ambiguity` will increase relative to MOT17 for all appearance-capable trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT). The expected direction: Delta_app_ambiguity(DanceTrack - MOT17) > 0.

**H8.2 (MOT20 motion ambiguity):** On MOT20 (dense scenes, frequent occlusion and spatial crowding), the fraction of failures attributed to `track_crossing` and `detection_miss` will increase relative to MOT17 for all trackers. The expected direction: Delta_motion_ambiguity(MOT20 - MOT17) > 0 for all 7 trackers.

**H8.3 (IoU-only trackers DanceTrack penalty):** IoU-only trackers (SORT, ByteTrack, OC-SORT) will show a larger increase in IDSW rate on DanceTrack relative to MOT17 compared to appearance-capable trackers, because they cannot leverage appearance features to disambiguate similar-looking instances. This is an indirect consequence of H8.1: when appearance dominates failures and the tracker has no appearance component, the failures are unaddressed.

These hypotheses are falsifiable. H8.1 requires that at least one failure category increases significantly on DanceTrack. H8.2 requires that at least one density-sensitive failure category increases on MOT20. H8.3 is falsifiable by comparing cross-dataset IDSW rate deltas across tracker classes.

### 4.3 Methodology

#### 4.3.1 Dataset Coverage

| Dataset | Characteristic | Primary failure hypothesis | GT available |
|---------|---------------|--------------------------|-------------|
| MOT17-train (7 seq) | Medium density (~30 obj/frame), pedestrians | Baseline | Yes |
| MOT20-train (4 seq) | Dense (>100 obj/frame), crowd scenes | motion_ambiguity, detection_miss | Yes |
| DanceTrack-val (subset, 10 seq) | Medium density, high appearance similarity | appearance_ambiguity | Yes |

Note: MOT20-train and DanceTrack-val are used instead of test splits because ground-truth annotations are required for failure attribution. Test-split results without GT are used only for Table 1 (tracking performance).

#### 4.3.2 Failure Profile Computation

For each tracker T and dataset D:

1. Run T on D with AuditTrack full logging.
2. Run TrackEval to produce per-frame error lists.
3. Apply the 11-category failure classification algorithm (from Block 3, GTA_EXPERIMENT_PIPELINE.md Section 3.4).
4. Compute: `failure_profile(T, D) = [f_1, ..., f_11]`, where `f_k = count(category_k) / total_errors(T, D)`.
5. This produces a 7 (trackers) x 3 (datasets) x 11 (categories) tensor of failure fractions.

#### 4.3.3 Shift Metric

For each tracker T and category k, define the shift as:

```
Delta_k(T, D2, D1) = failure_profile(T, D2)[k] - failure_profile(T, D1)[k]
```

Where D1 is the reference dataset (MOT17) and D2 is the target dataset (MOT20 or DanceTrack).

Positive Delta_k indicates category k becomes more prevalent under dataset D2 conditions relative to D1.

#### 4.3.4 Heatmap Visualization

Produce a 3-panel heatmap figure:
- Panel 1: failure_profile(T, MOT17) — 7 trackers x 11 categories.
- Panel 2: failure_profile(T, DanceTrack) — same shape.
- Panel 3: failure_profile(T, MOT20) — same shape.

Additionally, produce a shift heatmap:
- Panel 4: Delta(T, DanceTrack, MOT17) — signed differences.
- Panel 5: Delta(T, MOT20, MOT17) — signed differences.

Color scale for shift heatmaps: diverging (red = increase, blue = decrease, white = 0).

#### 4.3.5 Statistical Test

For each (category k, shift direction):
- Aggregate delta values across the 7 trackers (or the 4 appearance-capable trackers for H8.1).
- One-sample t-test (H0: mean delta = 0, two-sided).
- Report mean delta, 95% confidence interval, and t-test p-value.
- Apply Bonferroni correction for 11 categories: p_corrected < 0.05/11 = 0.0045.

### 4.4 Measurements

| Measurement | Definition | Type |
|-------------|-----------|------|
| failure_profile(T, D) | Vector of 11 fractions summing to 1.0 | Vector per (tracker, dataset) |
| Delta_k(T, D2, D1) | Signed shift in category k fraction | Scalar per (tracker, category, dataset-pair) |
| mean_delta_k | Mean shift across trackers for category k | Scalar per (category, dataset-pair) |
| t_stat, t_pvalue | One-sample t-test results | Scalar per (category, dataset-pair) |
| idsw_rate(T, D) | IDSW count / total frames | Scalar per (tracker, dataset) |

Output files:
- `results/block8/failure_profiles.json` — full 7 x 3 x 11 tensor.
- `results/block8/shift_matrix_{mot20,dancetrack}.csv` — Delta values.

### 4.5 Expected Outputs

#### Table 8: Domain-Aware Failure Profile Summary

**Placement:** Main paper, Section 4.3 (enhanced version of existing failure attribution section)

**Structure:**
- Rows: 7 trackers, sub-rows for MOT17 / DanceTrack / MOT20.
- Columns: top 3 failure categories per dataset configuration, plus IDSW rate.
- Footer: mean delta rows for DanceTrack vs. MOT17 and MOT20 vs. MOT17.
- Asterisks on cells where Bonferroni-corrected t-test is significant.

**Caption template:** "Domain-aware failure profile comparison across three datasets. Values are fraction of total errors attributed to each category. Cells with significant mean shift (Bonferroni-corrected t-test, p < 0.0045) are marked with *. On DanceTrack, appearance_ambiguity increases for appearance-capable trackers; on MOT20, track_crossing and detection_miss increase universally."

#### Figure 8: Failure Profile Shift Heatmap

**Placement:** Main paper (full-width) or supplementary

**Content:**
- 2-panel figure: Delta(DanceTrack, MOT17) and Delta(MOT20, MOT17).
- Each panel: 7 rows (trackers) x 11 columns (categories).
- Diverging colormap.
- Annotated with numeric values in each cell.
- Horizontal separator between IoU-only and appearance-capable tracker groups.

**Tool:** seaborn heatmap

### 4.6 GPU-Hours Estimate

| Task | Tracker Runs | A100-hours |
|------|-------------|-----------|
| 7 trackers on MOT20-train (full log, 1 seed) | 7 | 2.0 |
| 7 trackers on DanceTrack-val subset (full log, 1 seed) | 7 | 1.5 |
| Failure classification + shift analysis (CPU) | -- | 0.0 |
| Figure generation (CPU) | -- | 0.0 |
| Contingency buffer | -- | 1.0 |
| **Block 8 Total** | | **4.5** |

Note: MOT17-train runs are reused from Block 3. Only MOT20-train and DanceTrack-val require new tracker runs.

---

## 5. Block 9 (Enhanced Block 5): Parameter Sensitivity of Decomposition

### 5.1 Research Question

Are AuditTrack's decomposition conclusions robust to parameter perturbation? Specifically, when tracking parameters vary by up to 20% from default values, do the relative rankings of dominant failure components remain stable, even if absolute failure counts change?

### 5.2 Hypothesis

**H9.1 (Rank-stable dominance):** Across a ±20% parameter sweep of tau_match (IoU matching threshold), the Spearman rank correlation of failure_profile(tracker, default) vs. failure_profile(tracker, perturbed) will exceed 0.80 for all 7 trackers on MOT17-train.

**H9.2 (Rank-stable appearance weight):** Across a ±20% sweep of w_app (appearance weight in the audit decomposition, applicable to appearance-capable trackers), the Spearman rank correlation of the dominant_component distribution across categories will exceed 0.80. This tests whether the decomposition conclusions are sensitive to the specific base weight values chosen.

**H9.3 (Counts-unstable, ranks-stable):** Absolute failure counts (total IDSW, total track-loss) will vary by more than 5% across the sweep, demonstrating that parameter changes do have real effects — but the relative ordering of failure categories is preserved. This establishes that the decomposition captures structural information about the tracker's failure mode, not an artifact of a specific parameter configuration.

Hypothesis H9.3 is the most important: it distinguishes "robust decomposition with variable counts" from "trivially stable decomposition because parameters have no effect." Both the instability of counts (H9.3a) and the stability of ranks (H9.1, H9.2) must hold simultaneously for the claim to be meaningful.

### 5.3 Methodology

#### 5.3.1 Parameter Sweep Definition

**Sweep A: tau_match (IoU matching threshold)**

Default: tau_match = 0.8 (from audittrack_full configuration).

| Sweep point | tau_match | Relative change |
|-------------|----------|----------------|
| S1 | 0.64 | -20% |
| S2 | 0.72 | -10% |
| S3 | 0.80 | default |
| S4 | 0.88 | +10% |
| S5 | 0.96 | +20% |

**Sweep B: w_app (appearance base weight)**

Default: w_app = 0.35.

| Sweep point | w_app | w_iou (adjusted) | w_conf (fixed) | Relative change in w_app |
|-------------|-------|-----------------|----------------|--------------------------|
| S1 | 0.28 | 0.57 | 0.15 | -20% |
| S2 | 0.315 | 0.535 | 0.15 | -10% |
| S3 | 0.35 | 0.50 | 0.15 | default |
| S4 | 0.385 | 0.465 | 0.15 | +10% |
| S5 | 0.42 | 0.43 | 0.15 | +20% |

Note: w_app sweep applies only to appearance-capable trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT). For IoU-only trackers, the effective weight is always w_iou = 1.0, so this sweep has no effect. The decomposition rank is trivially rank-1 for IoU-only trackers regardless of base weights.

#### 5.3.2 Rank Correlation Computation

For each tracker T, each sweep parameter P, and each sweep point S:

1. Run T on MOT17-train with parameter P = S.
2. Compute failure_profile(T, S) = [f_1, ..., f_11].
3. Compute Spearman rank correlation: `rho(T, P, S) = spearmanr(failure_profile(T, default), failure_profile(T, S))`.

**Spearman rank correlation** is chosen over Pearson because it measures rank-order stability, not magnitude similarity. Two profiles can have different absolute failure counts but the same rank order (Spearman = 1.0), confirming that decomposition conclusions about which category dominates are unchanged.

#### 5.3.3 Count Instability Verification

For each sweep point S, compute:
- `total_idsw(T, S)` — total ID switch count.
- `total_loss(T, S)` — total track-loss count.
- Coefficient of variation: `CV = std(counts_over_sweep) / mean(counts_over_sweep)`.

**Target for H9.3:** CV > 0.05 for at least one of total_idsw or total_loss. This confirms that parameters do affect tracking.

#### 5.3.4 Additional Metric: Dominant-Component Stability

For each appearance-capable tracker T, sweep B:

- At each sweep point S, compute: `P_app(T, S) = fraction of IDSW failures where appearance is dominant`.
- Compute Spearman correlation of `[P_app(T, S1), ..., P_app(T, S5)]` with sweep index [1, 2, 3, 4, 5].
- If |rho| < 0.5: dominant-component assignment is not monotonically influenced by the appearance weight sweep (robust).
- If |rho| > 0.8: dominant-component assignment is strongly sensitive to the choice of base weights.

### 5.4 Measurements

| Measurement | Definition | Type |
|-------------|-----------|------|
| failure_profile(T, S) | 11-dimensional failure fraction vector at sweep point S | Vector per (tracker, sweep_point) |
| spearman_rho(T, P, S) | Spearman rank correlation between default and sweep-S profiles | Scalar per (tracker, param, sweep_point) |
| cv_idsw(T, P) | Coefficient of variation of IDSW count over sweep P | Scalar per (tracker, param) |
| cv_loss(T, P) | Coefficient of variation of track-loss count over sweep P | Scalar per (tracker, param) |
| p_app_dominant(T, S) | Fraction of IDSW events where appearance is dominant at sweep-S | Scalar per (tracker, sweep_point) |

Output files:
- `results/block9/rank_correlations_sweep_{tau_match,w_app}.json`
- `results/block9/count_cv_sweep_{tau_match,w_app}.json`

### 5.5 Expected Outputs

#### Table 9: Rank Stability Summary

**Placement:** Main paper, Section 4.5 (enhanced ablation section) or supplementary

**Structure:**
- Rows: 7 trackers.
- Column groups: Sweep A (tau_match) and Sweep B (w_app).
- Columns per sweep: min_rho, mean_rho, max_rho (across S1-S5 vs. default), CV_idsw, CV_loss.
- Highlight cells where mean_rho < 0.80 (potential stability concern) in italic.

**Caption template:** "Decomposition rank stability under ±20% parameter sweeps. Spearman rank correlation (rho) measures whether the relative ordering of failure categories changes across sweep values. CV measures whether absolute failure counts change (confirming that sweeps have real effects). High rho with high CV indicates that decomposition conclusions are robust even when raw failure counts vary."

#### Figure 9: Rank Correlation Curves

**Placement:** Supplementary

**Content:**
- Line plots of `spearman_rho(T, tau_match, S)` vs. sweep index S, one line per tracker.
- Horizontal dashed line at rho = 0.80 (stability threshold).
- Separate panel for sweep B (w_app), with IoU-only trackers omitted.

**Tool:** matplotlib

### 5.6 GPU-Hours Estimate

| Task | Tracker Runs | A100-hours |
|------|-------------|-----------|
| 7 trackers x 4 non-default sweep points (Sweep A, MOT17-train) | 28 | 2.0 |
| 4 appearance trackers x 4 non-default sweep points (Sweep B, MOT17-train) | 16 | 1.0 |
| Rank correlation computation (CPU) | -- | 0.0 |
| Figure generation (CPU) | -- | 0.0 |
| Contingency buffer | -- | 0.5 |
| **Block 9 Total** | | **3.5** |

---

## 6. Block 10: Audit Overhead Measurement

### 6.1 Research Question

What is the exact per-tracker, per-log-level overhead imposed by AuditTrack's audit layer, and does the overhead remain below 5% for the COMPACT and SUMMARY log levels across all 7 trackers?

### 6.2 Hypothesis

**H10.1 (COMPACT overhead < 5%):** For all 7 trackers on the A100 server configuration, the overhead fraction at COMPACT log level will be below 5%. Formally: `overhead_fraction_compact = (FPS_OFF - FPS_COMPACT) / FPS_OFF < 0.05`.

**H10.2 (SUMMARY overhead < 2%):** For all 7 trackers on the A100 server configuration, the overhead fraction at SUMMARY log level will be below 2%.

**H10.3 (FULL overhead acceptable):** For FULL log level, overhead may exceed 5% due to cost matrix serialization. The target is < 15% on A100.

**H10.4 (Overhead scales with cost-component count):** Trackers with more cost components (BoT-SORT, StrongSORT, Deep OC-SORT: {iou, appearance}) will have higher FULL-level overhead than IoU-only trackers (SORT, ByteTrack, OC-SORT: {iou}), because more components require more serialization per frame.

H10.4 is falsifiable if the measured overhead does not correlate with the number of exposed cost components.

### 6.3 Methodology

#### 6.3.1 Experimental Setup

- **Device:** A100 (40 GB), CUDA 12.x, PyTorch 2.x.
- **Dataset:** MOT17-02 (600 frames, medium density ~30 objects/frame). Looped to 1,000 measurement frames plus 100 warm-up frames.
- **Measurement protocol:**
  1. Warm-up: 100 frames (discarded, not timed).
  2. Timed run: 1,000 frames with per-frame wall-clock timing. `cuda.synchronize()` before and after each frame to eliminate GPU pipeline effects.
  3. Per-component breakdown: separately time (a) tracker inference, (b) cost decomposition extraction, (c) audit log serialization.
  4. Repeat 3 times with different random seeds for tracker initialization.
  5. Report: mean FPS and std across 3 runs.

#### 6.3.2 Log Level Definitions

| Log Level | Contents Serialized | Expected overhead |
|-----------|--------------------|--------------------|
| FULL | Full cost matrices (N_tracks x N_detections per component), all lifecycle events, all match decompositions | ~2-5 ms/frame |
| COMPACT | Top-3 decompositions per track, matched pairs only, margins | ~0.5-1 ms/frame |
| SUMMARY | Per-frame counts only (num_matches, num_unmatched, timing) | ~0.1 ms/frame |
| OFF | No audit log output | 0 ms/frame |

#### 6.3.3 Overhead Fraction Computation

For each tracker T and log level L:

```
FPS(T, L)             = 1000_frames / total_timed_wall_clock(T, L)
overhead_fraction(T, L) = (FPS(T, OFF) - FPS(T, L)) / FPS(T, OFF)
```

This fraction measures the relative FPS degradation due to the audit layer at level L, compared to running the tracker with logging disabled entirely.

#### 6.3.4 Per-Component Latency Attribution

For FULL log level, decompose the per-frame overhead into:
- `t_decompose`: time to extract cost decomposition from adapter (reads in-memory arrays).
- `t_serialize`: time to serialize the decomposition to JSONL format.
- `t_write`: time to write to disk (buffered I/O).
- `t_total_overhead = t_decompose + t_serialize + t_write`.

For COMPACT and SUMMARY, only `t_serialize` and `t_write` are non-trivial (decomposition is pre-computed by the tracker).

#### 6.3.5 Tracker Characterization Variables

| Tracker | Max cost components | Max tracks (typical) | Stage count |
|---------|--------------------|--------------------|------------|
| SORT | 1 | 20-50 | 1 |
| DeepSORT | 2 | 20-50 | 1 (cascade) |
| ByteTrack | 1 | 20-50 | 2 |
| OC-SORT | 1 | 20-50 | 1 |
| BoT-SORT | 2 | 20-50 | 2 |
| StrongSORT | 2 | 20-50 | 1 (cascade) |
| Deep OC-SORT | 2 | 20-50 | 1 |

The cost-matrix serialization size at FULL level scales approximately as: `bytes_per_frame ≈ N_tracks * N_dets * num_components * sizeof(float32)`. For N_tracks = N_dets = 30 and 2 components: 30 x 30 x 2 x 4 = 7.2 KB/frame.

### 6.4 Measurements

| Measurement | Definition | Type |
|-------------|-----------|------|
| FPS(T, L) | Frames per second at log level L, mean over 3 runs | Scalar per (tracker, level) |
| FPS_std(T, L) | Standard deviation of FPS over 3 runs | Scalar per (tracker, level) |
| overhead_fraction(T, L) | (FPS_OFF - FPS_L) / FPS_OFF | Scalar per (tracker, level) |
| t_decompose(T) | Mean time to extract decomposition per frame (ms) | Scalar per tracker |
| t_serialize(T, L) | Mean serialization time per frame at log level L (ms) | Scalar per (tracker, level) |
| t_write(T, L) | Mean disk-write time per frame at log level L (ms) | Scalar per (tracker, level) |

Output files:
- `results/block10/overhead_by_tracker_level.json`
- `results/block10/latency_breakdown_{tracker}.json`

### 6.5 Expected Outputs

#### Table 10: Audit Overhead by Tracker and Log Level

**Placement:** Main paper, Section 4.4 (enhanced deployment section) or supplementary

**Structure:**
- Rows: 7 trackers.
- Column groups: 4 log levels (FULL, COMPACT, SUMMARY, OFF).
- Columns per level: FPS (mean +/- std), overhead_fraction (%).
- Footer row: mean overhead_fraction across trackers per level.
- Cells where overhead_fraction >= 5% highlighted.

**Caption template:** "Audit overhead at four log levels on A100. overhead_fraction = (FPS_OFF - FPS_level) / FPS_OFF. COMPACT and SUMMARY levels remain below the 5% overhead target for all trackers. FULL level incurs higher overhead due to cost-matrix serialization, but remains below [X]% on the A100."

#### Figure 10: Overhead Fraction by Tracker and Level

**Placement:** Supplementary

**Content:**
- Grouped bar chart: 7 tracker groups, 3 bars per group (FULL, COMPACT, SUMMARY; OFF is the reference at 0%).
- Y-axis: overhead_fraction (%).
- Horizontal dashed line at 5% (target threshold).
- Color by log level.

**Tool:** matplotlib

### 6.6 GPU-Hours Estimate

| Task | Tracker Runs | A100-hours |
|------|-------------|-----------|
| 7 trackers x 4 log levels x 3 repetitions x 1,100 frames | 84 runs | 1.5 |
| Latency breakdown profiling (subset, FULL level only) | 7 | 0.5 |
| **Block 10 Total** | | **2.0** |

---

## 7. Table and Figure Specifications

### 7.1 New Tables (Blocks 6-10)

#### Table 6: Plugin-Aware Dominant Component Breakdown

| Field | Specification |
|-------|--------------|
| Rows | 7 trackers, separated by class (IoU-only / appearance-capable) |
| Columns | P(dom=iou \| idsw), P(dom=app \| idsw), P(dom=iou \| non-fail), P(dom=app \| non-fail), chi2, p-value, Cramer's V |
| Statistical values | Bonferroni-corrected p-values; asterisks: * p<0.0125, ** p<0.003 |
| N/A cells | IoU-only trackers: chi2, p-value, Cramer's V = "N/A" |
| Caption | See Section 2.5 |
| Placement | Main paper Section 4.6 or supplementary |

#### Table 7: Stage x Outcome Breakdown

| Field | Specification |
|-------|--------------|
| Rows | (ByteTrack, stage 1), (ByteTrack, stage 2), (BoT-SORT, stage 1), (BoT-SORT, stage 2) |
| Columns | N_decisions, frac_true_positive, frac_ghost_track, frac_idsw, ghost_rate_ratio, KS stat, KS p-value |
| Statistical values | KS p-value from two-sample test comparing stage 1 vs. stage 2 IoU cost distributions |
| Caption | See Section 3.5 |
| Placement | Main paper Section 4.7 or supplementary |

#### Table 8: Domain-Aware Failure Profile Summary

| Field | Specification |
|-------|--------------|
| Rows | 7 trackers x 3 datasets (21 rows, grouped by tracker) |
| Columns | Top-3 failure categories (columns selected as those with highest mean fraction across datasets), IDSW rate, mean_delta (vs. MOT17) |
| Statistical values | Bonferroni-corrected t-test asterisks on delta column: * p<0.0045 |
| Caption | See Section 4.5 |
| Placement | Main paper, replaces or extends existing Table 3 |

#### Table 9: Rank Stability Summary

| Field | Specification |
|-------|--------------|
| Rows | 7 trackers |
| Column groups | Sweep A (tau_match), Sweep B (w_app) |
| Columns per group | min_rho, mean_rho, max_rho, CV_idsw, CV_loss |
| Highlight | Cells where mean_rho < 0.80 in italic |
| Caption | See Section 5.5 |
| Placement | Supplementary (main paper: condensed version with mean_rho and CV_idsw only) |

#### Table 10: Audit Overhead by Tracker and Log Level

| Field | Specification |
|-------|--------------|
| Rows | 7 trackers + mean row |
| Column groups | FULL, COMPACT, SUMMARY, OFF |
| Columns per group | FPS (mean +/- std), overhead_fraction (%) |
| Highlight | Cells where overhead_fraction >= 5.0% highlighted |
| Caption | See Section 6.5 |
| Placement | Main paper Section 4.4 (enhanced), or supplementary |

### 7.2 New Figures (Blocks 6-10)

#### Figure 6: Plugin-Aware Breakdown Bar Chart

| Field | Specification |
|-------|--------------|
| Type | Grouped stacked bar chart |
| Rows/groups | 7 trackers on X-axis |
| Y-axis | Fraction of events (0.0-1.0) |
| Bars | Two groups per tracker: IDSW events and non-failure events, each stacked by dominant_component |
| Colors | IoU = #4C72B0 (blue), appearance = #55A868 (green) |
| Annotations | * over bars where chi-squared is significant (p < 0.0125) |
| Caption | "Dominant cost component at IDSW failure events vs. non-failure events, per tracker. For IoU-only trackers, IoU trivially dominates all events (shown in blue, no significance annotation). For appearance-capable trackers, appearance dominance is elevated at IDSW events (*p<0.0125, Bonferroni-corrected chi-squared)." |
| Placement | Main paper |
| Tool | matplotlib |

#### Figure 7: Stage Cost Distributions (Box Plots)

| Field | Specification |
|-------|--------------|
| Type | Box plots, 2 panels (ByteTrack, BoT-SORT) |
| X-axis | (stage 1, iou), (stage 2, iou), (stage 1, appearance — BoT-SORT only) |
| Y-axis | Cost value |
| Annotations | KS p-value between stage 1 IoU and stage 2 IoU distributions |
| Caption | "IoU cost distributions at stage 1 (high-confidence) and stage 2 (low-confidence) association. Stage 2 costs are significantly higher (p from KS test). For BoT-SORT, appearance cost exists only in stage 1 (stage 2 collapses to IoU-only)." |
| Placement | Main paper or supplementary |
| Tool | seaborn boxplot |

#### Figure 8: Failure Profile Shift Heatmap

| Field | Specification |
|-------|--------------|
| Type | 2-panel diverging heatmap |
| Rows | 7 trackers (with horizontal separator between IoU-only and appearance-capable groups) |
| Columns | 11 failure categories (abbreviated labels, rotated 45 degrees) |
| Colors | Diverging colormap (seaborn RdBu_r): red = increase, blue = decrease |
| Colorbar range | Symmetric around 0, clipped at ±0.15 |
| Cell text | Signed percentage values (e.g., "+8.2", "-3.1") |
| Annotations | Asterisks on cells where Bonferroni-corrected t-test is significant |
| Caption | "Failure profile shift when moving from MOT17 to DanceTrack (left) and MOT20 (right). Values are Delta = fraction(target) - fraction(MOT17). Red = category becomes more prevalent; blue = less prevalent. *p<0.0045 (Bonferroni-corrected one-sample t-test across 7 trackers)." |
| Placement | Main paper (full-width) |
| Tool | seaborn heatmap |

#### Figure 9: Rank Correlation Curves

| Field | Specification |
|-------|--------------|
| Type | Line plots, 2 panels (Sweep A, Sweep B) |
| X-axis | Sweep index (1-5, corresponding to -20% to +20%) |
| Y-axis | Spearman rho vs. default profile |
| Lines | One per tracker; IoU-only trackers in shades of blue, appearance-capable in shades of orange |
| Horizontal reference | Dashed line at rho = 0.80 (stability threshold) |
| Caption | "Spearman rank correlation of failure profiles at perturbed parameters vs. default. Most trackers maintain rho > 0.80 (stability threshold, dashed) across ±20% perturbation of tau_match (left) and w_app (right), even though absolute failure counts change." |
| Placement | Supplementary |
| Tool | matplotlib |

#### Figure 10: Overhead Fraction by Tracker and Level

| Field | Specification |
|-------|--------------|
| Type | Grouped bar chart |
| X-axis | 7 trackers |
| Y-axis | overhead_fraction (%) |
| Bars | 3 bars per tracker: FULL (red), COMPACT (orange), SUMMARY (green) |
| Reference line | Horizontal dashed line at 5% |
| Caption | "Audit layer overhead as a fraction of tracker throughput. COMPACT and SUMMARY levels remain below the 5% target (dashed line) for all 7 trackers." |
| Placement | Supplementary |
| Tool | matplotlib |

---

## 8. Statistical Test Plan

### 8.1 Per-Block Tests

| Block | Test | Null Hypothesis | Test Statistic | Significance |
|-------|------|----------------|---------------|-------------|
| 6 | Pearson chi-squared | failure_type and dominant_component are independent | chi2, 1 df | p < 0.05 (raw), p < 0.0125 (Bonferroni) |
| 6 | Chi-squared effect size | N/A | Cramer's V | Report regardless of significance |
| 7 | Two-sample KS test | Stage 1 and stage 2 IoU costs have the same distribution | KS statistic D | p < 0.01 |
| 7 | Two-proportion z-test | Ghost-track rates are equal between stages | z-statistic | p < 0.05 |
| 8 | One-sample t-test | Mean failure category shift (vs. MOT17) is zero | t-statistic, 6 df | p < 0.05 (raw), p < 0.0045 (Bonferroni) |
| 9 | Spearman rank correlation | N/A (no null; descriptive stability metric) | rho | Report rho; flag rho < 0.80 |
| 10 | Paired t-test (optional) | Mean FPS at COMPACT equals mean FPS at OFF | t-statistic, 2 df | p < 0.05 |

### 8.2 Multiple Comparison Correction

**Block 6:** Bonferroni correction over 4 appearance-capable trackers. Per-tracker threshold: p < 0.05/4 = 0.0125. Family-wide error rate (FWER) controlled at 0.05.

**Block 8:** Bonferroni correction over 11 failure categories. Per-category threshold: p < 0.05/11 = 0.0045. This is conservative because categories are partially dependent (they are fractions of the same total), so the correction is stronger than necessary. We apply it nevertheless for caution. If no categories pass at Bonferroni level, report uncorrected p-values as secondary evidence and acknowledge the limitation.

**Blocks 7, 9, 10:** Single or few tests per block; no correction required beyond the stated thresholds.

### 8.3 Significance Threshold

The primary significance threshold is alpha = 0.05 (FWER-controlled). All tests are two-sided unless the hypothesis specifies a direction (H7.1, H7.2 are one-sided on the direction of stage 2 > stage 1 ghost-track rate and stage 2 > stage 1 IoU cost respectively). For one-sided tests, the threshold is alpha = 0.05 on the specified tail.

Effect sizes (Cramer's V, Spearman rho, mean delta) are always reported alongside p-values regardless of significance, following current best practices for statistical reporting in ML venues.

When a test does not reach significance, we report the result as "no significant evidence for [hypothesis]" rather than claiming the null is true, and discuss power limitations given the sample sizes.

---

## 9. Integration with Existing Pipeline

### 9.1 Shared Detection Caches

All tracker runs in Blocks 6-10 reuse the pre-computed detection outputs from Block 1:

```
detections/{dataset}_seed{S}/   # detections/{mot17-train,mot20-train,dancetrack-val}_seed{42}/
```

Only one seed (seed 42) is used for Blocks 6-10, as the purpose of these blocks is to characterize the audit framework's diagnostic behavior (which does not vary with detector training seed) rather than to report mean tracking accuracy (which requires multiple seeds).

For MOT20-train and DanceTrack-val, which were not included in Block 1's detection pre-computation at full resolution, new detection exports are required:

```bash
for DATASET in mot20-train dancetrack-val; do
  python export_detections.py \
    --model checkpoints/yolov11m_seed42.pt \
    --dataset $DATASET \
    --precision fp16 \
    --output detections/${DATASET}_seed42/
done
```

This adds approximately 0.5 GPU-hours (already included in Block 8's estimate).

### 9.2 Execution Order

The advanced blocks have the following dependency structure:

```
Block 1 (done) ---> detection caches available
Block 3 (done) ---> MOT17-train failure classifications available
                     MOT17-train audit logs available

Block 10 can run in parallel with all others (no cross-block dependencies).
Block 9 requires only Block 1 detections (no dependency on Block 3).
Block 8 requires Block 3's classification algorithm (code dependency, not data dependency).
Block 6 requires all 7 trackers' audit logs on MOT17-train and DanceTrack-val.
Block 7 requires ByteTrack and BoT-SORT audit logs with stage information recorded.
```

Recommended execution order for efficient batching:

1. Pre-compute MOT20-train and DanceTrack-val detections (0.5h, prerequisite for Blocks 6, 8).
2. Run all tracker inference jobs in parallel: Block 6 runs (MOT17-train, DanceTrack-val, 7 trackers), Block 7 runs (MOT17-train, MOT20-val, ByteTrack, BoT-SORT), Block 8 runs (MOT20-train, DanceTrack-val, 7 trackers), Block 9 runs (MOT17-train, parameter sweeps).
3. Run Block 10 overhead measurements independently (can proceed as soon as the code is instrumented).
4. Run all CPU-side analysis scripts (chi-squared tests, KS tests, rank correlations, heatmap generation).

### 9.3 Total GPU Budget (Original + Advanced)

| Block | Description | GPU-hours |
|-------|------------|-----------|
| 1 | Tracking Performance (7 trackers x 4 datasets x 3 seeds) | 25.5 |
| 2 | XAI Evaluation (ablation faithfulness, consistency, completeness) | 3.5 |
| 3 | Failure Attribution (11-category classifier on MOT17-train) | 0.5 |
| 4 | Edge Deployment (7 configs x 4 sequences on Jetson Orin) | 1.0 (A100) + 5h Jetson |
| 5 | System Ablations (cost weight sweep, logging level, KF noise) | 6.5 |
| **Subtotal (original)** | | **37.0** |
| 6 | Plugin-Aware Cost Analysis (7 trackers, 2 datasets) | 3.0 |
| 7 | Stage-Aware Decomposition (ByteTrack, BoT-SORT, 2 datasets) | 2.0 |
| 8 | Domain-Aware Failure Shift (7 trackers, MOT20-train, DanceTrack-val) | 4.5 |
| 9 | Parameter Sensitivity (tau_match sweep, w_app sweep) | 3.5 |
| 10 | Audit Overhead (7 trackers x 4 log levels x 3 runs) | 2.0 |
| **Subtotal (advanced, Phase 7)** | | **15.0** |
| **Grand total** | | **52.0 A100-hours + 5h Jetson** |

The grand total of 52 A100-hours is achievable in under 3 calendar days on a single A100 GPU running continuously, or in under 12 hours if blocks can be batched across 4-8 parallel A100 instances. All CPU-side analysis is negligible in comparison.

---

## 10. Success Criteria

The following criteria determine whether the Phase 7 experiment blocks are complete and their results suitable for inclusion in the paper.

### 10.1 Block 6 Success Criteria

| Criterion | Target | Diagnostic Action if Missed |
|-----------|--------|----------------------------|
| H6.1: P(dominant=app \| idsw) > 0.40 for all 4 appearance trackers | >= 3 of 4 trackers exceed 0.40 | Investigate whether base weights require adjustment; check if appearance costs are near-zero on MOT17 |
| H6.1: Chi-squared significant (p < 0.0125) for >= 2 appearance trackers | >= 2 trackers | Report descriptive statistics; reframe as "trend" rather than "statistically established" |
| H6.2: IoU-only trackers show degenerate single-column contingency table | All 3 IoU-only trackers | If not, inspect adapter correctness — single-component trackers cannot have appearance-dominant events |
| Analysis complete | Full contingency tables produced for all 7 trackers on both datasets | N/A |

### 10.2 Block 7 Success Criteria

| Criterion | Target | Diagnostic Action if Missed |
|-----------|--------|----------------------------|
| H7.1: ghost_track_rate(stage 2) >= 2x ghost_track_rate(stage 1) for ByteTrack | Confirmed | Check if Stage 2 decisions are being correctly identified in audit log |
| H7.2: KS test rejects H0 for ByteTrack IoU cost distributions (p < 0.01) | Confirmed | If stage 1 and stage 2 IoU costs are indistinguishable, revisit the stage-labeling logic in the ByteTrack adapter |
| H7.3: All stage 2 BoT-SORT records have dominant_component = "iou" | 100% | Implementation bug in BoT-SORT adapter; requires fixing |
| Stage information recorded in audit log | stage field present in all JSONL records for multi-stage trackers | Ensure log_level=FULL for these runs |

### 10.3 Block 8 Success Criteria

| Criterion | Target | Diagnostic Action if Missed |
|-----------|--------|----------------------------|
| H8.1: appearance_ambiguity increases on DanceTrack vs. MOT17 for appearance-capable trackers | Positive mean delta for >= 3 of 4 appearance trackers | Check if DanceTrack-val GT annotations use the same visibility and bbox format as MOT17; recalibrate the appearance_ambiguity threshold |
| H8.2: track_crossing or detection_miss increases on MOT20 vs. MOT17 | Positive mean delta for at least one of these categories, for >= 5 of 7 trackers | If no category shifts, the dataset difficulty may not be captured by the current taxonomy — revise diagnostic criteria |
| Bonferroni-significant shift in >= 1 category | At least one category passes p < 0.0045 | Report uncorrected p-values; acknowledge power limitations |
| Failure profiles computed for all 7 trackers x 3 datasets | Complete 7 x 3 x 11 tensor | N/A |

### 10.4 Block 9 Success Criteria

| Criterion | Target | Diagnostic Action if Missed |
|-----------|--------|----------------------------|
| H9.1: mean_rho(Sweep A) > 0.80 for >= 6 of 7 trackers | Confirmed | Investigate which categories are most rank-unstable; they may be borderline categories that fluctuate near equal fractions |
| H9.2: mean_rho(Sweep B) > 0.80 for >= 3 of 4 appearance trackers | Confirmed | If rho < 0.80, decomposition conclusions change with appearance weight — this is an important limitation to report |
| H9.3: CV_idsw > 0.05 for >= 5 of 7 trackers | Confirmed | If tracking counts do not change with parameters, the sweep range was too narrow; expand to ±30% |
| H9.3: Count instability and rank stability hold simultaneously | Both H9.1 and H9.3 confirmed for the same trackers | If H9.1 passes but H9.3 fails: parameters have no effect, so "stability" is trivial; reframe the claim |

### 10.5 Block 10 Success Criteria

| Criterion | Target | Diagnostic Action if Missed |
|-----------|--------|----------------------------|
| H10.1: overhead_fraction(COMPACT) < 5% for all 7 trackers | All 7 pass | Profile the serialization bottleneck; consider switching from JSON to binary format (msgpack) for COMPACT level |
| H10.2: overhead_fraction(SUMMARY) < 2% for all 7 trackers | All 7 pass | Investigate disk I/O; consider buffered writes or in-memory accumulation with periodic flush |
| H10.3: overhead_fraction(FULL) < 15% for all 7 trackers on A100 | All 7 pass | Profile cost matrix serialization; consider lazy serialization (write only when audit analysis is triggered) |
| Measurements reproducible | FPS_std < 5% of FPS_mean across 3 runs | Ensure exclusive GPU access during benchmarking; disable other processes |

### 10.6 Overall Phase 7 Pass Criterion

Phase 7 is considered complete when:
1. All five blocks have produced their primary outputs (tables and figures) in the specified file paths.
2. At least 8 of the 10 block-level success criteria above are met.
3. All statistical tests have been applied with documented corrections.
4. Results have been incorporated into the paper draft (tables and figures placed in appropriate sections).
5. A completion report has been written to `reports/PHASE7_COMPLETION_REPORT.md`.

---

*End of Advanced Experiment Plan — Phase 7.*
*Document path: /mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/experiments/ADVANCED_EXPERIMENT_PLAN.md*
