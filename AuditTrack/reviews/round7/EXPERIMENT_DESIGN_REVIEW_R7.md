# AuditTrack v7 — Experiment Design Review (Round 7)

**Reviewer role:** Experiment Design Reviewer
**Document reviewed:** `AUDITTRACK_FULL_LATEX_v7.tex` (1523 lines) + `ADVANCED_EXPERIMENT_PLAN.md`
**Review date:** 2026-04-25
**Score: 5.5 / 10**
**Verdict: Major Revision**

---

## 1. Executive Summary

The experimental design is architecturally sound and shows strong methodological ambition. The paper identifies the right experiments for its claims, and the advanced experiment plan (Blocks 6-10) is notably detailed. However, the paper is currently a **skeleton with virtually no executed numbers**. Every primary table (Tables 2, 3, 4) is entirely filled with `\tbd{}` placeholders, the abstract contains two `\tbd{}` values in its core quantitative claims, and both case studies in Section 4.5 are narrated hypothetically rather than empirically. This is not a minor issue of a few missing numbers — the entire empirical foundation of the paper is absent. At this stage of preparation, the paper cannot be evaluated as a scientific contribution because there is nothing to evaluate.

Beyond the placeholder problem, five structural design issues warrant attention: a weakly specified ablation faithfulness test, a questionable overhead measurement strategy for the edge deployment claim, an underspecified statistical testing framework in the main paper, a prediction threshold that may be difficult to falsify in practice, and a discrepancy between the experiment plan's richer Block 6 table design and the simplified table actually placed in the paper.

---

## 2. Score: 5.5 / 10

| Dimension | Score | Rationale |
|-----------|-------|-----------|
| Claim-experiment alignment | 7/10 | Correct experiment types chosen; tables well-structured |
| Placeholder density | 1/10 | Zero empirical results in all primary tables |
| Statistical methodology | 6/10 | Good detail in plan; underspecified in main paper |
| New experiment blocks (6-7) | 7/10 | Well-motivated; table designs mostly correct |
| Ablation faithfulness design | 5/10 | Logical gap in AR interpretation; partial |
| Overhead measurement | 5/10 | A100 context inappropriate for edge claim |
| Falsifiability of predictions | 6/10 | 2x threshold defensible but fragile |

---

## 3. Contribution-to-Experiment Mapping

| # | Contribution (from Sec. 1) | Validating Experiment | Location | Sufficiency |
|---|----------------------------|-----------------------|----------|-------------|
| C1 | Tracker-agnostic audit abstraction; 7 adapters | Byte-identity test (no table); adapter correctness (Table S2) | Sec. 3.4 prose; Supp. Table S2 | **Weak** — byte-identity claim is asserted in text but has no table or figure. Table S2 provides implementation details but not correctness evidence. A quantitative correctness table (e.g., decomposition consistency: sum of weighted components equals combined cost within 1e-6 tolerance, confirmed across all frames and trackers) is described in the text but absent from any table. |
| C2 | Structurally faithful cost decomposition | Table 3 (XAI faithfulness: AR, EC, CP, AUROC); Figure 3 (cost decomposition example) | Sec. 4.3 | **Weak** — Table 3 is entirely `\tbd{}`. The AR definition is clear but the interpretation has a logical gap (see Section 6). The comparison baselines (Grad-CAM, Random, Uniform) are named but their AR/EC/CP values are also all `\tbd{}`, so relative standing is unknown. |
| C3 | 11-category failure attribution taxonomy | Table 2 (cross-tracker failure profiles); Figure 2 (heatmap); Table S3 (AUROC logistic regression) | Sec. 4.2, 4.3 | **Weak** — Table 2 is entirely `\tbd{}` (77 data cells). The cause-prediction AUROC (Table S3) is the only quantitative validation of the taxonomy and is also `\tbd{}`. The inter-annotator agreement metric mentioned in Sec. 3.4 has no corresponding table anywhere. |
| C4 | Cross-tracker failure profile analysis | Table 2; Figure 2 (heatmap); chi-squared test (p < 0.01) | Sec. 4.2, 4.4, 4.6 | **Weak** — Same as C3. All empirical content is absent. Additionally, the chi-squared test is mentioned in Section 4.4 prose but is not given a dedicated table row with statistic and p-value. |

**Summary:** All four contributions map to well-chosen experiments, but none has been executed. Sufficiency cannot be assessed as "Sufficient" for any contribution until real numbers exist. The design sufficiency (if executed correctly) would plausibly be Sufficient for C3 and C4, and Weak-to-Sufficient for C1 and C2. The current state is uniformly Weak due to missing data.

---

## 4. TBD Placeholder Inventory

**Total `\tbd{}` instances found:** Approximately 195 individual occurrences across the main paper and supplementary. The following groups all instances.

### 4.1 Abstract (2 instances) — CRITICAL

| Location | Line | Content | Protocol Clear? | Ambiguity |
|----------|------|---------|-----------------|-----------|
| Abstract | 65 | `ablation rate \tbd{}\%` | Yes — defined in Sec. 4.3 | Straightforward once experiments run |
| Abstract | 66 | `less than \tbd{}ms overhead per frame` | Yes — Block 10 protocol | Straightforward once Block 10 runs |

**Assessment:** These are gate-critical. The abstract is the first thing a reviewer reads. Submitting with these blank would result in immediate desk rejection.

### 4.2 Related Work (1 instance)

| Location | Line | Content | Protocol Clear? | Ambiguity |
|----------|------|---------|-----------------|-----------|
| Sec. 2.3 | 186 | Overhead target (`\tbd{}ms`) in related work positioning sentence | Yes | Must match abstract value; should be finalized first |

### 4.3 Table 2: Cross-Tracker Failure Profiles (77 data cells)

All 77 cells in the 11-category × 7-tracker table are `\tbd{}`, plus 7 Total-errors cells and 7 IDSW cells = **91 placeholders** in this table alone.

**Protocol clarity:** The measurement protocol is fully specified in the experiment plan (Block 3 of the original pipeline + Block 8 for additional datasets). Each cell is `count(category_k) / total_errors(T, D)`. The failure attribution algorithm uses a priority-ordered rule set. This is mechanically straightforward to fill once the tracker runs are complete.

**Ambiguity concerns:** Moderate. Three categories use thresholds that are not validated as optimal:
- `appearance_ambiguity`: threshold of 0.1 on top-2 appearance cost difference. Why 0.1? What is the sensitivity? Block 9 tests ±20% parameter sensitivity but not specifically the appearance ambiguity threshold.
- `occlusion`: GT visibility < 0.3 or IoU with another GT > 0.5. The OR condition means a highly occluded but isolated object is classified as occluded under the visibility branch. This dual-branch classification is unclear in edge cases where both conditions fire.
- `motion_surprise`: KF innovation norm > 3× innovation covariance. This is a 3-sigma threshold from the KF literature; its application here is appropriate but should be cited.

### 4.4 Table 3: XAI Faithfulness (15 data cells)

All 15 cells for AuditTrack, Grad-CAM, Random attribution, and Uniform attribution are `\tbd{}`, except the two fixed Uniform attribution values (AR=0.00, CP=0.00, EC=1.00 are pre-determined by definition — but EC and AUROC for Uniform attribution are still `\tbd{}`).

**Protocol clarity:** AR is clearly defined. EC perturbation test is well-specified (Gaussian noise σ=1.0, 3 runs, Jaccard similarity). CP is clearly defined (fraction with dominant fraction > 0.50). AUROC is clearly defined (5-fold logistic regression, target > 0.65).

**Ambiguity concern:** The Grad-CAM baseline is conceptually problematic. Grad-CAM explains a detector's spatial attention, not association costs. Applying AR/EC/CP metrics to Grad-CAM requires clarification: what does "dominant component" mean for Grad-CAM? What cost matrix does it ablate? The paper does not explain how Grad-CAM is adapted to the AR/EC/CP framework. This is not a filling-in problem — it is a design ambiguity that could surface as a reviewer objection.

### 4.5 Table 4: Framework Overhead (42 data cells)

All 42 cells (7 trackers × 3 modes × 2 columns each: ms and %↓) are `\tbd{}`.

**Protocol clarity:** Fully specified in Block 10. 100-frame warmup, 1000-frame timed run, 3 trials, cuda.synchronize(). Straightforward to fill.

### 4.6 Figure 3 (Cost Decomposition Side-by-Side) (5 instances)

All cost values, dominant component, and margin values in the figure caption spec are `\tbd{}`.

**Protocol clarity:** Requires running SORT and BoT-SORT on a specific MOT17 frame and reading the JSONL output. Trivially straightforward once the tracker runs exist.

### 4.7 Figure 4 (Case Study) + Section 4.5 Prose (10 instances)

All quantitative values in the ByteTrack case study (threshold_mismatch percentage, IDSW count, reduction percentage, HOTA change, before/after percentages) and StrongSORT case study (appearance_ambiguity percentage for both trackers) are `\tbd{}`.

**Protocol clarity:** The ByteTrack case study is well-specified: run ByteTrack on MOT17-05 with full logging, apply failure attribution, relax threshold from 0.8 to 0.7, re-run, compare. However:

**Ambiguity concern (moderate-high):** The case study outcome is presented as a demonstration of AuditTrack's utility, but the text pre-commits to a specific narrative ("threshold_mismatch is the dominant cause," "IDSW decreases"). If threshold_mismatch is not the dominant cause on MOT17-05 for ByteTrack, the case study text would need to be rewritten, not just filled in. The paper should state "we will select a sequence where threshold_mismatch is prominent" or should allow for the actual dominant failure type to determine the narrative.

### 4.8 Table S3 (AUROC Logistic Regression) and Other Supplementary Tables

- Table S3: 8 data cells (`\tbd{}`). Protocol fully clear.
- Table S4 (per-sequence results): All values `\tbd{}`. Protocol clear.
- Table S5 (failure profiles on MOT20 and DanceTrack): All values `\tbd{}`. Protocol clear.
- Table S6 (threshold sensitivity): 35 data cells `\tbd{}`. Protocol clear (Block 9).
- Table S7 (Jetson overhead): 11 data cells `\tbd{}`. Protocol clear.

### 4.9 Block 6 Tables (plugin analysis): 10 data cells `\tbd{}`

Protocol fully specified in ADVANCED_EXPERIMENT_PLAN.md Section 2.

### 4.10 Block 7 Tables (stage analysis): 8 data cells `\tbd{}`

Protocol fully specified in ADVANCED_EXPERIMENT_PLAN.md Section 3.

### Summary Assessment of Placeholder Ambiguity

| Category | # Instances | Straightforward to Fill? | Requires Design Clarification? |
|----------|-------------|--------------------------|-------------------------------|
| Abstract overhead claim | 2 | Yes | No |
| Table 2 (failure profiles) | ~91 | Yes | Moderate (threshold choices) |
| Table 3 (XAI faithfulness) | 15 | Mostly | Yes (Grad-CAM baseline ill-defined) |
| Table 4 (overhead) | 42 | Yes | No |
| Figures 3, 4 and case study prose | ~15 | Mostly | Yes (case study pre-commits to narrative) |
| Supplementary tables | ~56 | Yes | No |
| Block 6 / Block 7 tables | 18 | Yes | No |

**The Grad-CAM baseline in Table 3 is the most ambiguous placeholder** — it cannot be filled in by "just running the experiment" because the metric definitions do not apply to Grad-CAM in a straightforward way. This must be resolved by either (a) removing Grad-CAM from Table 3 or (b) explicitly defining how AR/EC/CP are adapted for spatial saliency maps.

---

## 5. Evaluation of Block 6 (Plugin-Aware) and Block 7 (Stage-Aware)

### 5.1 Block 6: Plugin-Aware Cost Analysis

**Experiment well-specified?** Yes. The ADVANCED_EXPERIMENT_PLAN.md Section 2 provides complete methodology: event collection procedure, contingency table structure, chi-squared test with Bonferroni correction (p < 0.0125 for 4 trackers), effect size (Cramer's V), and explicit handling of the degenerate IoU-only case.

**Table design correctness:**
The paper's Table 6 (tab:plugin_analysis) has rows for: DeepSORT×MOT17, DeepSORT×DanceTrack, BoT-SORT×MOT17, StrongSORT×MOT17, Deep OC-SORT×MOT17.

This design is **partially misaligned with the experiment plan**:
- The experiment plan specifies running both MOT17-train and DanceTrack-val for all trackers. The paper's table only includes DanceTrack for DeepSORT, not for BoT-SORT, StrongSORT, or Deep OC-SORT. This undercuts the claim that DanceTrack's high appearance similarity amplifies appearance dominance — you need all four appearance-capable trackers on DanceTrack to make that argument robustly.
- The paper's table also omits chi-squared statistics, p-values, and Cramer's V, all of which the experiment plan specifies and which are necessary for the chi-squared claim in Section 4.4.
- The "Dominant: Other" column in the paper's table is poorly labeled. For BoT-SORT and Deep OC-SORT, "Other" means CMC/ECC or OCM proxies. It should say "Dominant: CMC/OCM" or be footnoted.

**Concerns:**
1. The dominant-component computation uses AuditTrack's analytical weights (w_iou=0.50, w_app=0.35), not the tracker's internal weights. DeepSORT internally uses λ≈0, placing near-full weight on appearance. This means AuditTrack's dominance assessment will frequently differ from the tracker's actual decision driver for DeepSORT. A footnote acknowledges this, but it creates a confounding factor: "Block 6 shows appearance is dominant at IDSW events" may partly reflect the choice of audit weights rather than real tracker behavior.
2. H6.1 targets P(dominant=app | idsw) > 0.40 for all four appearance trackers. Given that w_app = 0.412 in the two-component normalization, this threshold is essentially testing whether appearance dominance at IDSW exceeds its baseline weight — a weak threshold. The experiment plan notes this is a "starting target" but the paper should be explicit about effect sizes.

### 5.2 Block 7: Stage-Aware Decomposition

**Experiment well-specified?** Yes. The experiment plan specifies KS tests for IoU cost distribution differences between stages, ghost-track rate comparison (two-proportion z-test), and the structural sanity check (H7.3: all BoT-SORT stage 2 records should show dominant_component = "iou").

**Table design correctness:**
The paper's Table 7 (tab:stage_analysis) has rows for ByteTrack stage 1/2 and BoT-SORT stage 1/2, with columns: det_miss, thresh, conf_drop, other.

Issues:
- The table omits N_decisions and fraction_true_positive, which the experiment plan specifies as necessary to interpret the failure fractions. Without knowing how many decisions each stage handles, the raw failure fractions are uninterpretable. Stage 2 handles far fewer decisions than Stage 1; a high conf_drop fraction at Stage 2 could reflect 5 events out of 50 total.
- The "other" column merges all non-specified failure categories. For a paper making claims about stage-specific failure profiles, this lumping is too coarse. At minimum, separate columns for occlusion and motion_surprise would sharpen the story.
- KS test statistics and p-values (specified in the experiment plan) are absent from the paper table. Without them, the stage-separation claim lacks quantitative support.
- H7.3 (BoT-SORT Stage 2 must have dominant_component = "iou") is a sanity check for implementation correctness but is described in the paper as a result ("Stage-2 isolation reveals how second-pass association handles residual failures"). This blurs the line between an implementation verification and a scientific finding.

**A structural concern:** For BoT-SORT, Stage 1 uses IoU + appearance; Stage 2 uses IoU-only. The conf_drop column is marked "--" for Stage 1 and populated for Stage 2. But conf_drop is defined as "detection confidence below high threshold, correct match possible in Stage 1." By definition, Stage 2 processes low-confidence detections. Saying "Stage 2 has higher conf_drop" is tautological — it is definitionally true, not empirically surprising. The paper needs to reframe this as a validation that the attribution algorithm correctly classifies conf_drop to Stage 2 events, not as a novel finding.

---

## 6. Quantitative Prediction Falsifiability

### 6.1 The Prediction

Section 4.4 states: "the ratio of appearance-related IDSW failures to total IDSW failures should be at least 2× higher for DeepSORT on DanceTrack compared to MOT17."

### 6.2 Is the 2× Threshold Well-Chosen?

**The threshold is defensible but potentially trivial.** DanceTrack was specifically designed to have high appearance similarity (uniform dance costumes), which is precisely the condition that should stress appearance models. The direction of the prediction (DanceTrack worse for appearance-capable trackers) is well-established in the community and would surprise no reviewer. The 2× threshold therefore needs to be assessed against base rates.

If the appearance_ambiguity fraction on MOT17 is, say, 15% of IDSW for DeepSORT, then 2× = 30% on DanceTrack. If MOT17 is 5%, then 2× = 10%. The threshold is structurally sensitive to the denominator. The paper should specify a baseline prediction (e.g., "we predict the appearance_ambiguity fraction exceeds 30% on DanceTrack") rather than a ratio, since ratios of small fractions can be numerically satisfied trivially.

**Falsifiability:** The prediction is falsifiable in principle, but with a caveat. If on DanceTrack the dominant failure cause for DeepSORT shifts to detection_miss (because YOLOX-X struggles with non-pedestrian domains), then even a large absolute increase in appearance_ambiguity could fall below 2× if detection_miss dominates and dilutes the denominator. The prediction conflates two variables: the appearance_ambiguity absolute fraction and the total IDSW rate.

**Recommendation:** State the prediction as an absolute threshold: "the appearance_ambiguity fraction for DeepSORT on DanceTrack will exceed 25% of IDSW failures" (or whatever the team's pilot data suggests is appropriate). This is directly falsifiable without depending on the ratio denominator.

### 6.3 How Hard is it to Falsify?

**Moderately hard to falsify in the intended direction, but easy to falsify if appearances are not the bottleneck.** The prediction fails if:
- YOLOX-X has significantly higher detection miss rates on DanceTrack (likely, since DanceTrack involves non-pedestrian motion that may be out-of-distribution for the pedestrian-trained detector).
- The appearance_ambiguity threshold (top-2 cost difference < 0.1) is too conservative for DanceTrack's feature space, causing many ambiguous cases to be classified as threshold_mismatch instead.

The second point is particularly concerning: the 0.1 threshold on appearance cost difference was presumably set for MOT17-scale appearance variations. On DanceTrack where all dancers look similar, the appearance model may produce costs clustered near zero for all pairs, making the top-2 difference reliably below 0.1 — and thus the category would fire frequently. But if the appearance model is completely confused, all appearance costs approach 0, and IoU would dominate. This creates a scenario where the appearance model failure is invisible to the taxonomy.

---

## 7. Statistical Tests: Chi-Squared Assessment

### 7.1 Main Paper Claim (Section 4.4)

The paper states: "The failure distribution should be statistically distinguishable (chi-squared test, p < 0.01)."

**Appropriateness:** A chi-squared test for independence between tracker identity and failure category distribution is appropriate. Specifically: given an N×K contingency table (N=7 trackers, K=11 categories, cells = error counts), chi-squared tests whether tracker identity is independent of failure category distribution.

**Problems:**
1. **No degrees of freedom stated.** For a 7×11 table, df = (7-1)×(11-1) = 60. This is quite high and will almost always yield p < 0.01 given the large frame counts. The test is nearly certain to pass by default — it says little about effect size.
2. **No effect size measure.** Chi-squared alone for a large contingency table is uninformative. Cramer's V (as used in Block 6's plan) should also be reported for the main cross-tracker test.
3. **No specification of test implementation.** Are counts per tracker per category the cell counts? Or fractions? Are we treating each error event as an independent observation (problematic for IDSW events from the same video sequence, which are correlated)?
4. **Per-tracker vs. aggregate testing ambiguity.** The paper mentions chi-squared in the context of "failure distributions should be statistically distinguishable." This could mean: (a) a single omnibus test on the 7×11 table, or (b) pairwise tests between trackers. The paper does not specify.

**Verdict:** The chi-squared test as described in the main paper is underspecified and, given the large sample sizes, likely to pass trivially. The experiment plan's Block 6 version (chi-squared within each tracker, testing failure_type vs. dominant_component, 2×2 table, Bonferroni-corrected) is much better designed. The main paper should either reference this or clarify its own test.

### 7.2 Independence Assumption

Chi-squared requires independent observations. IDSW events from the same sequence are correlated (a tracker in difficulty tends to produce bursts of IDSW events). This violates the independence assumption. The paper should either:
- Use sequence-level summary statistics as the unit of analysis (7 sequences per dataset × 7 trackers = 49 "observations") and apply a multinomial test on proportions, or
- Acknowledge the within-sequence correlation and use a mixed-effects or bootstrap approach, or
- Explicitly note the violation and argue that the sample size is large enough that the bias is negligible.

None of these alternatives are currently discussed.

---

## 8. Ablation Faithfulness Test: Design Assessment

### 8.1 Definition Recap

The Ablation Rate (AR) test: "For each matched pair, identify the dominant cost component, zero its weight (renormalizing remaining weights), and re-run the Hungarian assignment on the modified cost matrix. AR = fraction of matches that change."

### 8.2 Is AR a Good Faithfulness Measure?

**The test is conceptually sound but has a significant interpretive gap.**

**What AR actually measures:** Whether removing the dominant component changes the global assignment. This is an interventional test — it intervenes on the weights and measures outcome change.

**The gap:** The paper claims "AR close to 1.0" means "the explanation is faithful." But AR depends on the decision margin. Matches with large margins (the dominant component is far ahead) will resist ablation because even after zeroing that component, the remaining costs may still favor the same pair. AR close to 1.0 may simply mean the data has many high-margin decisions, not that the dominant component is the "real reason." Conversely, AR close to 0.0 could indicate that all decisions have large margins and are robust to ablation — not that the explanation is unfaithful.

**The stratification by decision margin (mentioned in the paper)** partially addresses this concern: "We stratify by decision margin: pairs with small margins (< 0.1) should be more sensitive to ablation." This is a correct and important qualification, but the paper should report AR stratified by margin quartile, not just report a single global AR. The expected pattern is: AR(small margin) >> AR(large margin). If this pattern holds, the faithfulness claim is much more defensible.

**The Hungarian non-locality problem:** The paper itself acknowledges this in Section 5.2: "The Hungarian algorithm performs global optimal assignment over the entire cost matrix... changing one pair's cost can cascade through the entire assignment." This means AR measures something between "this component changed this specific match" and "this component changed some match in the frame." When the paper reports "AR measures how often the match changes," it means the global assignment changes for some pair, not necessarily the specific pair whose component was zeroed. The faithfulness claim for a specific (track, detection) pair is therefore not directly validated by AR.

**Recommendation:** Report AR at three levels:
1. AR_pair: fraction of target pairs (track, detection) where the ablated match changes.
2. AR_frame: fraction of frames where any match changes.
3. AR_stratified: both of the above broken down by margin quartile.
The paper currently defines only AR_pair in the caption but the measurement protocol says "re-run the Hungarian assignment" which produces AR_frame. These should be distinguished.

### 8.3 Is "AR close to 1.0" Achievable for AuditTrack by Construction?

There is a philosophical concern: because AuditTrack reads the actual cost matrix and the dominant component is identified as the highest weighted cost term, zeroing that term is exactly the intervention most likely to change the assignment (by construction). This creates a favorable circularity: if the dominant component is always the one that matters most, then AR will be high by design. AuditTrack's AR is not comparable to Grad-CAM's AR (which must match a detector explanation to an association decision across layers). The table places them side-by-side, which may be misleading.

---

## 9. Overhead Measurement Methodology

### 9.1 The Claim

The paper claims "less than \tbd{}ms overhead per frame" and positions this as supporting "auditability and real-time performance can coexist on resource-constrained hardware" (Sec. 2.3, line 186).

The measurements are taken on an A100 GPU (80 GB, server-class). The edge deployment is a Jetson Orin Nano (8 GB, 15 W), tested with ByteTrack only on one sequence (MOT17-02). Results appear only in Appendix Table S7.

### 9.2 The Problem

**The abstract and related work claim supports "edge deployment" but the primary measurement evidence is from a server GPU.** This is a fundamental mismatch:

- A100 overhead measurements (Table 4, main paper) give absolute numbers (e.g., "1.2 ms/frame in compact mode"). On an A100 running a tracker at 300 FPS, 1.2 ms is 36% overhead — very significant. But on an A100 running at 50 FPS, 1.2 ms is 6%. The absolute ms value is meaningless without the base tracker FPS, which is also `\tbd{}` in Table 4.
- Table 4 reports % FPS reduction, which is better than absolute ms. But the A100 numbers do not transfer to the Jetson: the Jetson runs at different base FPS (typically 10-30 FPS for ByteTrack), and the overhead cost structure is different (memory bandwidth-bound, not compute-bound).
- The edge deployment claim in the abstract ("less than \tbd{}ms overhead per frame") should cite the Jetson numbers, not the A100 numbers. If the Jetson Compact overhead is 3 ms at 15 FPS, that is 4.5% overhead and supports the claim. If it is 8 ms, the claim fails.

### 9.3 Specific Issues

1. **ByteTrack-only on Jetson is insufficient.** Appendix Table S7 tests only one tracker (ByteTrack) on the Jetson. Since tracker complexity varies substantially (StrongSORT with cascade matching and NSA Kalman filter is much heavier than SORT), the single-tracker Jetson test is weak evidence for the general claim.

2. **Overhead percentage on Jetson is not shown.** Table S7 shows "FPS w/o Audit" and "FPS w/ Audit" but not the overhead_fraction percentage. Adding this column would allow direct comparison with the 5% target stated in Block 10.

3. **The "Compact mode" claim should be the headline metric.** The paper describes Compact mode as "edge-compatible" but the headline abstract claim does not specify mode. This should be: "AuditTrack's compact audit mode adds less than X ms (Y% overhead) per frame on NVIDIA Jetson Orin Nano."

4. **FULL mode overhead may surprise readers.** If FULL mode adds, say, 8 ms per frame and the base tracker runs at 30 FPS (33 ms/frame), FULL mode overhead is 24% — substantial. The paper should explicitly state that FULL mode is not intended for edge/real-time deployment.

### 9.4 Recommendation

Promote the Jetson Table S7 to the main paper (Table 4 or as a dedicated edge-deployment table). Present both A100 and Jetson results. Separate the server and edge deployment claims explicitly. The abstract should reference the Jetson numbers for the edge claim.

---

## 10. Top 3 Experimental Concerns

### Concern 1: Complete Absence of Empirical Results (FATAL)

The paper has zero executed numbers in any primary table (Tables 2, 3, 4) and zero executed numbers in either case study. The abstract contains two unfilled claims. The paper cannot be submitted, reviewed, or meaningfully evaluated in its current state. This is not a minor revision concern — it is a prerequisite for any subsequent review. All 4 contributions are currently rated Weak not because the experimental design is poor, but because nothing has been measured.

**Action required:** Run all experiments. Estimated compute: 52 A100-hours + 5 hours Jetson (per experiment plan). Fill all `\tbd{}` placeholders before any further design review is relevant.

### Concern 2: Grad-CAM Baseline in Table 3 is Conceptually Ill-Defined

The XAI faithfulness table (Table 3) includes Grad-CAM as a comparison baseline with AR, EC, and CP metrics. These metrics are defined in terms of cost matrix ablation (AR) and dominant cost component labels (EC). Grad-CAM does not produce cost component labels or operate on cost matrices. There is no specification in the paper or the experiment plan for how Grad-CAM is adapted to this framework.

The most likely interpretation is that Grad-CAM's spatial attention map is used to define a "dominant detection region" and then an analog of AR is computed by masking that region. But this makes the comparison between AuditTrack (which explains association) and Grad-CAM (which explains detection) not apples-to-apples. A reviewer will immediately raise this objection.

**Action required:** Either (a) remove Grad-CAM from Table 3 and clarify in text that Grad-CAM cannot be evaluated on AR/EC/CP because it operates at the detection layer, not the association layer; or (b) provide a precise definition of how AR/EC/CP are computed for Grad-CAM, with justification that the adaptation is fair.

### Concern 3: Case Study Pre-Commitment to Narrative

Section 4.5 narrates a case study where "threshold_mismatch is the dominant IDSW cause" on MOT17-05 for ByteTrack, and the proposed fix (relaxing threshold) successfully reduces IDSW. This narrative is written in the present tense as if it has been executed, but all numbers are `\tbd{}`.

If MOT17-05 does not have threshold_mismatch as the dominant failure type for ByteTrack, the entire case study narrative must be rewritten (not just filled in). This is a structural risk: the paper has committed to a specific finding before measuring it. The case study should instead be written as: "We will select the sequence and failure type that best illustrates the diagnostic workflow after running the experiments." Alternatively, the team should run the experiment immediately to verify the case study is plausible before the paper structure around it solidifies further.

**Action required:** Run ByteTrack on MOT17-05 immediately (a single sequence, ~15 minutes on A100) to verify that threshold_mismatch is indeed a prominent failure category. If not, select the appropriate sequence and failure category before the next revision.

---

## 11. Secondary Concerns

### 11.1 Weighting Policy Footnote Creates Reviewer Risk

The footnote in Section 3.2 states: "AuditTrack's effective weights may differ from the tracker's internal association weights (e.g., DeepSORT uses λ≈0 internally, placing near-full weight on appearance). AuditTrack reads the actual cost matrix and applies its own analytical weights."

This is a significant admission. For DeepSORT, the tracker's decision is dominated by appearance (λ≈0), but AuditTrack's decomposition weights are (0.588, 0.412). This means AuditTrack may report "IoU is dominant" for a match where DeepSORT's actual decision was entirely driven by appearance. The paper acknowledges this distinction but does not quantify how often the AuditTrack dominance label disagrees with the tracker's true dominant factor. This is a faithfulness question that is directly relevant to Contribution C2 but is not measured.

**Action required:** In Table 3, add a row or column for "tracker-agreement rate": fraction of matches where AuditTrack's dominant component matches what a manual inspection of the tracker's actual λ-weighted decision would identify as dominant. For SORT (single component) this is trivially 100%. For DeepSORT, it may be well below 100% if the tracker places near-zero weight on IoU internally but AuditTrack calls IoU dominant due to the analytical weights.

### 11.2 Inter-Annotator Agreement for Failure Attribution

Section 3.4 mentions that "empirical faithfulness" is validated by "cause-prediction AUROC and inter-annotator agreement." However, there is no table for inter-annotator agreement anywhere in the paper or supplementary. The 11-category rule-based taxonomy is deterministic (no human annotation required), so it is unclear what "inter-annotator agreement" means here. If it means agreement between the automated taxonomy and a human expert's labels, this requires a human annotation study that is currently undescribed. If it means the taxonomy is deterministic (only one "annotator" — the algorithm), this claim should be removed.

**Action required:** Clarify what "inter-annotator agreement" refers to. If no human annotation study is planned, remove the phrase. If one is planned, describe the protocol (how many frames annotated? how many annotators? what labels?).

### 11.3 Completeness Metric is Low-Information for IoU-Only Trackers

The CP (completeness) metric measures "fraction of matches where a single cost component accounts for more than half of the total cost." For SORT (IoU-only, single component), CP = 100% by construction. This makes CP uninformative for single-component trackers and primarily informative for multi-component trackers. The paper acknowledges this ("most informative for multi-component trackers") but still includes SORT in Table 3. The table should at minimum mark SORT's CP as "100% by construction" rather than `\tbd{}`.

### 11.4 Block 9 Rank Stability vs. Block 6 Weight Sensitivity

Block 9 tests rank stability of failure profiles under ±20% parameter sweeps and aims to show that "decomposition conclusions are robust." Block 6 reveals which component dominates at IDSW events using analytical weights (w_iou=0.588, w_app=0.412). If Block 6's dominance analysis is sensitive to the choice of w_app (which Block 9's Sweep B tests), then the Block 6 results could be undermined by Block 9's findings. The paper should explicitly state the dependency: "Block 9 validates that Block 6's dominance attributions are robust to weight perturbation."

### 11.5 Missing Tracker Performance Baselines (Table 3)

Table 3 (tracking performance) shows all 7 trackers on all 3 datasets but provides no comparison against published results. For WACV reviewers, it is standard to verify that the wrapped tracker reproduces published performance. The byte-identity claim ("tracking outputs are byte-identical with and without the framework attached") should be a verifiable statement, not just a prose assertion. Consider adding a column "Published HOTA" alongside "AuditTrack-wrapped HOTA" to make this verifiable.

---

## 12. Overall Verdict: MAJOR REVISION

The paper's experimental design is conceptually appropriate and the experiment plan is detailed. However, the paper cannot move forward without executing the experiments. The following prioritized action list is recommended:

### Immediate Actions (before next review round)

1. Run the single-sequence case study (ByteTrack on MOT17-05) to verify the narrative holds. This takes <30 minutes.
2. Clarify or remove the Grad-CAM baseline from Table 3.
3. Clarify the inter-annotator agreement mention in Section 3.4.

### Short-Term Actions (within 1-2 weeks)

4. Execute Blocks 1-5 (original pipeline, 37 A100-hours). Fill all Table 2, Table 3, Table 4, Table S3, Table S4 placeholders.
5. Execute Blocks 6-10 (advanced pipeline, 15 A100-hours). Fill Block 6 and Block 7 tables.
6. Add the tracker-agreement rate measurement for DeepSORT (Concern 11.1).

### Design-Level Actions (can be done before experiments)

7. Promote Jetson numbers to the main paper; revise abstract overhead claim to cite Jetson Compact mode results.
8. Revise the 2× DanceTrack prediction to an absolute threshold.
9. Expand AR reporting to three levels (pair, frame, margin-stratified).
10. Add chi-squared degrees of freedom, effect size (Cramer's V), and acknowledge correlation structure for the main paper chi-squared claim.
11. Fix Block 6 paper table to include DanceTrack rows for all four appearance-capable trackers and add statistical annotations.
12. Fix Block 7 paper table to add N_decisions column and KS statistics.

---

*Review completed: 2026-04-25*
*Reviewer: Experiment Design Reviewer, AuditTrack v7*
*Output file: `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/reviews/round7/EXPERIMENT_DESIGN_REVIEW_R7.md`*
