# BASELINE_FAIRNESS_REVIEW_R7

**Document type:** Baseline Fairness Review — Round 7
**Date:** 2026-04-25
**Reviewer role:** Experimental Design Specialist / Baseline Fairness Reviewer
**Paper:** AuditTrack v7 — AUDITTRACK_FULL_LATEX_v7.tex (1523 lines)
**Target venue:** WACV 2027

---

## Overall Experimental Fairness Score: 7.0 / 10

---

## Executive Summary

The v7 paper applies a set of well-considered fairness mechanisms: shared YOLOX-X detector, pre-computed detection caching, published default hyperparameters, byte-identical output verification, and a hyperparameter sensitivity appendix. These collectively address the most basic cross-tracker fairness concerns. However, three structural issues prevent a higher score. First, the XAI comparison against Grad-CAM is methodologically asymmetric in a way that is not honestly disclosed. Second, the stage-aware comparison (Block 7) conflates architectural differences with performance differences without appropriate framing. Third, the hyperparameter sensitivity sweep is thin for a paper that leans heavily on failure profile stability as a claim. The paper also carries a residual detector-reference inconsistency from v6 and uses AuditTrack's own analytical weights for cross-tracker normalization without adequately warning that these weights may not reflect each tracker's actual decision process.

---

## Per-Item Verdict

### Item 1: Detector Consistency (R2 Fix from v6)

**Verdict: Substantially fixed, with one residual inconsistency.**

The main text is now consistent. The setup paragraph (line 509) correctly states "shared YOLOX-X detector," the main results table caption (line 731) repeats "All trackers use the same YOLOX-X detector," and the reproducibility checklist (line 1517) confirms "YOLOX-X, trained on respective training splits."

The single remaining inconsistency: the bibliography contains a citation `ultralytics2024yolov11` (lines 1250-1253) referencing "YOLOv11 Documentation." This citation is never called in the main text or appendix of v7, but its presence in the bibliography is an artifact of the v6 detector inconsistency. A reviewer scanning the bibliography will notice an entry for YOLOv11 and ask whether it was actually used. The entry should be removed or renamed to a detector that is actually used. The underlying BASELINE_TUNING_PROTOCOL.md correctly identifies YOLOv11-m as an ablation-only alternative detector, but the paper does not include this ablation in v7, so the citation serves no purpose.

**Risk:** Low, but a diligent reviewer will flag a dangling YOLOv11 bibliography entry as a sign of sloppy version control.

**Action required:** Remove or relegate `ultralytics2024yolov11` to a footnote explaining it is an ablation-only detector not reported in this version.

---

### Item 2: XAI Baselines (Grad-CAM, Random Attribution, Uniform Attribution)

**Verdict: Partially appropriate, but the comparison is architecturally unfair and this is not disclosed adequately.**

The three XAI baselines used for faithfulness evaluation (Table 3, lines 608-614) are:
- Grad-CAM (detector-level spatial attribution)
- Random attribution (random dominant-component assignment)
- Uniform attribution (equal weights across all components)

**What is appropriate:**

Random attribution correctly establishes the chance-level floor. Uniform attribution is a useful null: it tests whether any structure exists beyond "all components contribute equally." These two baselines are appropriate and defensible.

**What is unfair:**

The comparison against Grad-CAM is not a level playing field. Grad-CAM explains *where a detector looks* in an image; it operates on the detector's internal gradients and produces spatial heatmaps. AuditTrack reads actual cost matrices from the tracker's association module. These two methods do not operate on the same explanatory target. Grad-CAM is being evaluated on the AR (Ablation Rate), EC (Explanation Consistency), and AUROC metrics that were designed to evaluate association-level explanations. Grad-CAM cannot produce association-level explanations by design, so it will score low on every metric in Table 3. Claiming that AuditTrack "outperforms Grad-CAM" on association faithfulness metrics is comparing a screwdriver to a hammer: the screwdriver is not evaluated on pounding nails.

**The architectural advantage is structural, not earned:**

The paper's own Section 3.4 (Structural Faithfulness) states correctly that "the explanation IS the decision" for AuditTrack. This is a structural property that guarantees perfect faithfulness for cost decomposition. No post-hoc method can match this guarantee because they operate on approximations. Including Grad-CAM as a baseline in Table 3 gives the impression that AuditTrack is being validated against competitive alternatives, when in fact it is being validated against a method that cannot even attempt the task.

**What is missing:**

The most informative comparison would be against a *perturbation-based attribution baseline that operates on the same cost-matrix inputs*. For example: a SHAP-value estimate computed by re-running the Hungarian solver with each cost component permuted, which would at least be attempting the same problem. The paper acknowledges in the related work (lines 151-153) that SHAP "is computationally infeasible for bipartite matching," which is true --- but this means the paper should state clearly that no post-hoc method can be a fair competitor, rather than selecting one (Grad-CAM) that is not even trying to explain association decisions.

**A more honest framing:** The faithfulness evaluation should be presented as "AuditTrack versus the best approximation feasible for each method," with an explicit statement that Grad-CAM is included to establish a baseline for detector-level attribution and to highlight the explanatory gap between detection and association explanations. The current framing implies competitive comparison where none exists.

**Risk:** High. A reviewer familiar with XAI methods will immediately identify that Grad-CAM and AuditTrack are not explaining the same thing and will downgrade the validity of the evaluation.

**Action required:** Add a clear caveat in the XAI evaluation section stating that Grad-CAM explains detector attribution, not association decisions, and therefore its AR/EC/AUROC scores reflect explanatory scope mismatch rather than faithfulness quality. Consider replacing Grad-CAM with a "permutation-based IoU ablation" baseline that at least operates on cost-matrix inputs, even if it is expensive to compute at scale.

---

### Item 3: Cross-Tracker Fairness (Published Default Hyperparameters)

**Verdict: Reasonably fair, with a documented but un-mitigated imbalance in default quality.**

The use of published default hyperparameters enforces a uniform tuning policy and prevents cherry-picking. The BASELINE_FAIRNESS_DECISION.md document provides a rigorous rationale. Pre-computing and caching detections ensures that all 7 trackers receive identical inputs.

**The unmitigated imbalance:**

Published defaults are not equally well-tuned across all 7 trackers and all 3 datasets. ByteTrack, BoT-SORT, and StrongSORT have been extensively optimized by their authors for MOT17 and MOT20. SORT's defaults date to 2016 and are known to be suboptimal for modern detector outputs. OC-SORT's published defaults for MOT17 are well-characterized, but DanceTrack defaults are not in the original paper.

This creates a systematic bias: newer, more carefully engineered trackers benefit from better default calibration than older ones. A fair comparison would either (a) tune all trackers to comparable effort, or (b) explicitly acknowledge that the comparison measures "tracker with default configuration" rather than "tracker at its best." The paper chooses (b) --- this is defensible --- but the framing in the paper does not clearly state this limitation.

**The shared ReID model creates a different asymmetry:**

Section 2.2 of BASELINE_FAIRNESS_DECISION.md notes that all appearance-using trackers receive the same BoT ResNet50 features (Market-1501 pretrained). This is good for isolating association algorithms from ReID quality. However, it creates a specific disadvantage for Deep OC-SORT, whose jointly trained appearance model is specifically optimized for the dynamic weighting scheme (`w_assoc_emb`, `aw_param`). The main paper (lines 232-260 of BASELINE_INSTANCE_DEFINITION.md) acknowledges this and promises a separate ablation, but this ablation is not present in v7. The main results table therefore systematically underrepresents Deep OC-SORT's potential.

**Risk:** Medium. The default-quality imbalance is standard practice in the MOT community and reviewers typically accept it with appropriate framing. The missing Deep OC-SORT native-model ablation is more consequential because the paper promises it and does not deliver.

**Action required:** (1) Add a sentence to the setup section explicitly stating that the comparison measures tracker behavior at published default configurations, not peak achievable performance. (2) Either include the Deep OC-SORT native appearance model ablation or remove the promise of it.

---

### Item 4: Shared Detector Isolation

**Verdict: Well-implemented, but disclosure in the paper is minimal.**

The protocol is correctly specified in the supporting documents: detections are pre-computed once and cached to disk; all trackers read from the same detection files. This is exactly the right approach.

**The disclosure gap:**

The paper's setup section (lines 509-512) mentions the shared YOLOX-X detector and byte-identical verification, but the specific mechanism of pre-computed detection sharing is only mentioned once in a single sentence (line 512: "Pre-computed detections are stored to disk, ensuring that differences in tracking metrics reflect association behavior rather than detection variation"). This is the most important isolation mechanism in the experiment, and it deserves a more prominent presentation. A reviewer who misses this sentence will question whether HOTA differences could be explained by detection quality variation.

The reproducibility checklist (line 1517) mentions ".npy files" but does not specify that these are shared across all 7 trackers from a single detection run.

**Risk:** Low with the current text, but the single-sentence disclosure is easy to miss. Missing this sentence, a reviewer could incorrectly attribute cross-tracker differences to detection variation.

**Action required:** Consider explicitly stating "A single YOLOX-X detection run is shared across all 7 trackers; each tracker's pipeline begins from identical cached detections" or restructuring the setup section to make this mechanism more prominent.

---

### Item 5: Stage-Aware Analysis Fairness (Block 7, ByteTrack vs. BoT-SORT)

**Verdict: Scientifically interesting but framed as a comparison when it is actually an architectural characterization.**

Block 7 (lines 818-839) compares ByteTrack and BoT-SORT across Stage 1 and Stage 2. The comparison is presented as revealing "distinct failure profiles" per stage.

**The framing problem:**

Stage 1 and Stage 2 are designed to handle fundamentally different inputs: Stage 1 processes high-confidence detections; Stage 2 processes low-confidence detections that Stage 1 rejected. Comparing Stage 1 failure rates to Stage 2 failure rates within a single tracker is not a fair performance comparison --- it is a characterization of how the tracker handles two qualitatively different input distributions. Stage 2 will almost always appear "worse" by standard metrics because it is working with inherently noisier inputs.

More problematically, comparing ByteTrack Stage 2 to BoT-SORT Stage 2 is complicated by the fact that they use different cost functions at Stage 2: ByteTrack uses IoU-only at Stage 2, while BoT-SORT also uses IoU-only at Stage 2 but with the CMC correction already applied to the bounding boxes. So even the "same stage" comparison is not fully controlled.

**What the analysis is actually valid for:**

The analysis is valid as a descriptive characterization of each tracker's internal architecture. Saying "Stage 2 in ByteTrack shows higher `confidence_drop` errors by design" is a correct and useful observation. Saying "Stage 2 in ByteTrack performs worse than Stage 1 in BoT-SORT" is not a meaningful comparison, because they process different detection populations.

The paper's current framing (line 819: "Stage-1 and Stage-2 association decisions exhibit distinct failure profiles") is technically accurate. The risk is in Table S10 (Block 7 table), where readers may read the stage-by-stage failure counts as a tracker quality comparison rather than an architectural characterization.

**Risk:** Medium. The analysis is scientifically valuable as a descriptive tool, but the absence of an explicit caveat about "different input distributions per stage" invites misreading.

**Action required:** Add a caveat to the Block 7 section or table caption stating explicitly that Stage 1 and Stage 2 comparisons reflect differences in detection confidence range, not just tracker quality. For example: "Stage 2 handles low-confidence detections by design; elevated `confidence_drop` rates in Stage 2 are an architectural property, not a failure of the association algorithm."

---

### Item 6: Plugin-Aware Analysis Fairness (Block 6)

**Verdict: Defensible, but the sub-categorization into dominant components relies on audit-specific weights that may not reflect tracker intent.**

Block 6 (lines 794-816) analyzes which cost component dominates at IDSW failure events. The analysis is well-structured and the chi-squared testing approach is appropriate.

**The weight asymmetry issue:**

The dominant-component assignment in Block 6 uses AuditTrack's capability-aware analytical weights (w_iou=0.588, w_app=0.412 for appearance-capable trackers), not the tracker's own internal weights. For DeepSORT, the internal lambda parameter is approximately 0, placing near-full weight on appearance. Under AuditTrack's analytical weights, IoU and appearance are closer to equal weighting (0.588 vs. 0.412). This means that the "dominant component" labels in Block 6 will differ from what the tracker itself "believes" is dominant.

The paper acknowledges this discrepancy in a footnote (lines 354-355): "AuditTrack's effective weights are the audit decomposition weights used for diagnostic comparison across trackers. They may differ from the tracker's internal association weights." However, this footnote is in Section 3.2 and Block 6 in Section 4.6 does not cross-reference it. A reader of Section 4.6 in isolation will not know that "appearance is dominant" in the audit sense may not mean "appearance drove the tracker's decision" in the tracker's own weighting.

**The sub-categorization does not require additional ground-truth labeling:**

For Block 6, the dominant-component label comes directly from the cost matrix decomposition (no additional annotation needed). The `gallery_confusion` and `metric_ambiguity` sub-categories referenced in the task prompt do not appear in v7 of the paper --- this appears to be terminology from an earlier design iteration that was not incorporated into v7. The current Block 6 uses only "dominant: IoU" vs. "dominant: appearance" which requires no additional GT labeling beyond the standard MOT GT files.

**Risk:** Low-to-medium. The sub-categorization is defensible, but the uncited weight discrepancy between audit weights and tracker weights in Section 4.6 could confuse reviewers about what "appearance is dominant" actually means for DeepSORT.

**Action required:** Add a cross-reference in the Block 6 / Section 4.6 analysis to the footnote about audit vs. tracker weights, or briefly restate the distinction inline.

---

### Item 7: Hyperparameter Sensitivity Sweep Adequacy

**Verdict: Marginally adequate for coverage, but the reported sensitivity analysis (Appendix Table S6) is not clearly connected to the claim it is intended to support.**

The paper mentions (line 511) a hyperparameter sensitivity analysis at ±20% variation, referencing "Appendix, Table S5." The appendix (lines 1455-1474) shows Table S6 (labeled as S6 in the LaTeX, not S5 as referenced in the text — a minor cross-reference inconsistency), sweeping 5 parameters at ±20%.

**What the sweep covers:**

The sweep covers: IoU match threshold, cosine distance threshold, decision margin, visibility threshold, and KF innovation threshold. This is a 5-parameter sweep with 2 perturbation levels per parameter (±20%), totaling 10 configurations. As designed in HYPERPARAMETER_SENSITIVITY_PLAN.md, each parameter is swept at 5 values: {-20%, -10%, default, +10%, +20%}.

**What 5 sweep points mean in practice:**

Five sweep points around a single default gives a narrow view of the sensitivity landscape. For parameters like `match_thresh` (ByteTrack), the meaningful range is [0.64, 0.96] --- a span of 0.32. With only 5 points, each step is 0.08. This is sufficient to detect monotone trends but insufficient to detect non-monotone behavior (e.g., U-shaped sensitivity curves). The HYPERPARAMETER_SENSITIVITY_PLAN.md itself acknowledges this: OC-SORT's `inertia` parameter is expected to have "non-monotone" behavior. A 5-point sweep cannot characterize this adequately.

**The content gap:**

The Appendix Table S6 shows "absolute change in category assignment percentage" for each threshold perturbation. But the claim being supported is rank stability (from ADVANCED_EXPERIMENT_PLAN.md Block 9, H9.1: Spearman rank correlation > 0.80). Table S6 shows absolute category shifts, not rank correlations. These are different statistics. A large absolute shift in one category can coexist with high rank correlation (if all categories shift proportionally), or with low rank correlation (if shifts are concentrated). The paper does not report rank correlations, which are the proper metric for the stability claim.

**Additionally:**

The table label reference is inconsistent: the main text (line 511) references "Table S5" but the appendix labels the sensitivity table as Table S6. This could cause reviewer confusion.

**Risk:** Medium. The 5-point sweep is thin but adequate for a supplementary sensitivity check. The mismatch between the statistic reported (absolute change) and the claim made (rank stability) is a more fundamental concern. The cross-reference inconsistency (S5 vs. S6) is a mechanical error that will catch reviewer attention.

**Action required:** (1) Fix the S5/S6 cross-reference inconsistency. (2) Either add a Spearman rank correlation summary to the sensitivity table or change the claim from "rank stability" to "bounded absolute sensitivity." (3) Optionally add a sentence noting that the 5-point sweep is intended to detect large-scale sensitivity effects; finer-grained non-monotone analysis is deferred to future work.

---

## Top 3 Fairness Concerns

### Concern 1 (Highest Priority): XAI Baseline Scope Mismatch

The faithfulness evaluation (Table 3) compares AuditTrack against Grad-CAM on metrics that Grad-CAM cannot meaningfully address, because Grad-CAM explains detector spatial attribution while AuditTrack explains association decisions. This is not a competitive comparison --- it guarantees that AuditTrack will "win" by construction. The current framing inflates the perceived empirical validation of AuditTrack's faithfulness. A reviewer familiar with XAI methods will immediately identify this issue and may discount the entire evaluation section.

**This concern is the highest-priority item because it affects the credibility of the main XAI claim.**

### Concern 2 (High Priority): Hyperparameter Sensitivity Statistic Mismatch

The paper claims (setup section) that a sensitivity analysis validates robustness of failure profiles under ±20% parameter variation. The supporting appendix table reports absolute category percentage changes, which do not directly validate the rank-stability claim. The ADVANCED_EXPERIMENT_PLAN.md (Block 9) specifies Spearman rank correlations as the correct metric (H9.1: rho > 0.80), but these are not reported in v7. If the rank correlations are actually computed and available, they should be reported; if they are not yet computed, the claim in the main text should be softened to "bounded absolute sensitivity" rather than implying rank stability.

**This concern is high priority because it is a claim-evidence mismatch, not merely an omission.**

### Concern 3 (Medium Priority): Residual YOLOv11 Bibliography Entry

The bibliography contains an entry for YOLOv11 (`ultralytics2024yolov11`, lines 1250-1253) that is never cited in the main text or supplementary of v7. Given that the R2 fix from v6 was specifically to resolve a YOLOX-X vs. YOLOv11 inconsistency, a dangling YOLOv11 bibliography entry is an obvious red flag for reviewers checking whether the detector inconsistency was truly resolved. It is a low-effort fix but will be noticed.

**This concern is medium priority: easy to fix and disproportionately visible.**

---

## Item-by-Item Summary Table

| Item | Verdict | Severity | Action |
|------|---------|----------|--------|
| 1. Detector consistency | Substantially fixed; residual YOLOv11 bib entry | Low | Remove `ultralytics2024yolov11` |
| 2. XAI baselines | Unfair comparison scope; Grad-CAM explains detection, not association | High | Add explicit caveat or replace Grad-CAM baseline |
| 3. Cross-tracker fairness | Defensible; Deep OC-SORT native-model ablation promised but absent | Medium | Deliver ablation or remove promise |
| 4. Shared detector isolation | Well-implemented; minimal disclosure in text | Low | Expand single-sentence disclosure |
| 5. Stage-aware fairness (Block 7) | Valid characterization; risks being read as quality comparison | Medium | Add input-distribution caveat to Block 7 table |
| 6. Plugin-aware analysis (Block 6) | Defensible; weight discrepancy not cross-referenced | Low-Medium | Add cross-reference to weight footnote |
| 7. Hyperparameter sensitivity | Thin sweep; statistic mismatch with claim | Medium | Fix S5/S6 reference; add rank correlation or soften claim |

---

## Detailed Scoring Breakdown

| Dimension | Score | Rationale |
|-----------|:-----:|-----------|
| Detector isolation | 9/10 | Shared YOLOX-X with cached detections is the correct approach; minor disclosure gap |
| Tracker config fairness | 7/10 | Published defaults enforced; default quality imbalance acknowledged but not mitigated; missing Deep OC-SORT ablation |
| XAI baseline selection | 4/10 | Grad-CAM is not a fair comparator for association-level faithfulness; structural advantage not disclosed |
| Statistical rigor of sensitivity | 5/10 | 5 sweep points adequate for trend; reported statistic (absolute change) does not match stated claim (rank stability); reference error |
| Stage-aware fairness | 6/10 | Different input distributions conflated with tracker quality; missing explicit caveat |
| Plugin-aware fairness | 7/10 | Chi-squared tests appropriate; weight discrepancy not cross-referenced at point of use |
| Reproducibility provisions | 8/10 | Byte-identical verification, pinned commits, checksums documented; commit hashes still marked as TBD |
| **Composite** | **7.0/10** | |

---

## Overall Verdict: Minor Revision

The paper's experimental setup is substantially sound. The core isolation mechanisms (shared detector, cached detections, published defaults, byte-identical verification) are correctly implemented and provide a defensible cross-tracker comparison. The fundamental contribution --- structurally faithful cost decomposition --- does not require defeating post-hoc XAI methods in a competitive evaluation to be valid.

The issues identified are not fatal but require targeted corrections before the paper is ready for submission:

1. The XAI baseline framing needs an explicit acknowledgment that Grad-CAM is not attempting the same task as AuditTrack. This is the most urgent correction: without it, the evaluation section misrepresents the competitive landscape.

2. The sensitivity analysis needs either a rank-correlation supplement (the proper metric) or a reframed claim (bounded absolute sensitivity). The S5/S6 reference error must be fixed.

3. The residual YOLOv11 bibliography entry should be removed.

4. The Block 7 stage-aware comparison needs a caveat about differing input distributions.

None of these issues require new experiments. They are framing, cross-referencing, and presentation corrections that can be completed in a revision pass. The paper does not require major revision to the experimental design.

---

## Reviewer Note on Claimed Novelty vs. Evaluation Design

A separate observation that does not affect the fairness score but is relevant to revision strategy: the paper's strongest contribution (structurally faithful cost decomposition by reading actual cost matrices) is valid regardless of the XAI baseline comparison. The authors would strengthen the paper's position by leaning into this claim's uniqueness rather than attempting a competitive comparison. The paper should frame the faithfulness evaluation as "validation that the implementation is correct and consistent" (ablation rate, consistency under perturbation) rather than "outperforming alternatives that do not attempt the same task."

---

*End of Baseline Fairness Review R7.*
*Next required action: Apply corrections as described above, re-run review loop.*
