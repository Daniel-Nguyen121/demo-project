# AuditTrack v7 — Combined Review (Round 7)

**Date:** 2026-04-25
**Document reviewed:** `AUDITTRACK_FULL_LATEX_v7.tex` (1523 lines)
**Target venue:** WACV 2027 Applications Track (8-page limit + references)
**Reviews synthesized:** 8 individual specialist reviews

---

## 1. Score Table

| Reviewer | Score | Verdict |
|---|:---:|---|
| Systems Reviewer | 7.5 / 10 | Minor Revision |
| XAI Specialist | 5.5 / 10 | Major Revision |
| Manuscript Reviewer | 7.2 / 10 | Minor Revision (mandatory page-budget surgery) |
| Baseline Fairness Reviewer | 7.0 / 10 | Minor Revision |
| Reproducibility Reviewer | 5.5 / 10 | Major Revision |
| MOT Domain Reviewer | 7.5 / 10 | Minor Revision |
| Experiment Design Reviewer | 5.5 / 10 | Major Revision |
| Plugin / Hierarchy Reviewer | 5.0 / 10 | Major Revision (with targeted corrections) |
| **Average** | **5.97 / 10** | **Major Revision** |

---

## 2. Fatal Issues (Must Fix Before Any Submission)

Issues that directly contradict the paper's claims or represent obvious errors that would trigger rejection.

---

**FATAL-01**
**Issue ID:** FATAL-01
**Description:** All primary experimental tables (Tables 2, 3, 4, Block 6, Block 7, and all supplementary tables S3–S7) are entirely populated with `\tbd{}` placeholders. The abstract itself contains two `\tbd{}` values (ablation rate and overhead, lines 65–66). The paper cannot be submitted or meaningfully reviewed without these numbers. This affects all four stated contributions simultaneously.
**Location:** Lines 65–66 (abstract); Tables 2, 3, 4, S3–S7 (throughout Sections 4.2–4.6 and Appendix)
**Fix:** Run all experiments before any submission attempt. Execute the full experiment pipeline (Blocks 1–10, estimated 52 A100-hours + 5 Jetson hours). Fill every `\tbd{}` instance. The measurement protocol is fully specified and unambiguous for most tables.

---

**FATAL-02**
**Issue ID:** FATAL-02
**Description:** The paper states at line 406: "All seven validated trackers use only Tier 1 and Tier 2 components — structural faithfulness is preserved across the full tracker set." This is a factual contradiction: the per-tracker bullet points two lines later (lines 408–412) explicitly list BoT-SORT with "CMC/ECC (T3 proxy)" and Deep OC-SORT with "observation-centric momentum (T3 proxy)." The claim "only Tier 1 and Tier 2" is false by the paper's own content. Any careful reviewer will catch this immediately and use it to question the accuracy of all other technical claims.
**Location:** Line 406 (false claim); lines 408–412 (contradicting evidence in the same paragraph)
**Fix:** Replace line 406 with: "The primary cost decomposition for all seven trackers operates at Tier 1 or Tier 2, preserving structural faithfulness for the main association decision. BoT-SORT and Deep OC-SORT additionally employ Tier 3 proxy estimation for their CMC/ECC and OCM plugins respectively; no Tier 4 (surrogate) components are required."

---

**FATAL-03**
**Issue ID:** FATAL-03
**Description:** Line 413 contains the phrase "Tier 5 and Tier 6 modes are reserved for future non-SORT trackers." The design taxonomy has exactly 4 tiers (T1–T4) and 6 modes (M1–M6). "Tier 5" and "Tier 6" do not exist. The intended meaning is "Modes 5 and 6." The Audit Engine section (line 427) correctly uses "Modes 5–6," making the terminology error visible within the same section. A reviewer familiar with the framework will read this as either a conceptual error or careless editing.
**Location:** Line 413 (plugin taxonomy subsection)
**Fix:** Replace "Tier 5 and Tier 6 modes" with "Modes 5 and 6" throughout. Add a clarifying sentence distinguishing the four-tier faithfulness classification from the six-mode explanation generation hierarchy.

---

**FATAL-04**
**Issue ID:** FATAL-04
**Description:** The failure taxonomy category names are inconsistent across three different locations in the paper: Section 3.4 (audit engine listing) uses `appearance_ambiguity`, `occlusion`, `motion_surprise`, `confidence_drop`; Table 2 column headers use a partially overlapping set; and the canonical FAILURE_TAXONOMY_JUSTIFICATION.md uses `appearance_confusion` (IS-1), `occlusion_idsw` (IS-2), `motion_ambiguity` (IS-4), `low_confidence_suppression` (TL-4). Furthermore, the paper's priority ordering of the 6 IDSW/Frag categories differs from the justification document's 11-category canonical ordering.
**Location:** Section 3.4 lines 446–450; Table 2 column headers; FAILURE_TAXONOMY_JUSTIFICATION.md
**Fix:** Adopt a single canonical set of category names throughout the entire paper, matching the justification document. Update Section 3.4, Table 2 column headers, Figure 2 axis labels, all case study prose, and any supplementary tables. The justification document names (`appearance_confusion`, `occlusion_idsw`, `motion_ambiguity`, `low_confidence_suppression`) are more descriptive and should be the canonical set.

---

**FATAL-05**
**Issue ID:** FATAL-05
**Description:** The "the explanation IS the decision" claim is stated five times in the main text (Section 1 key insight, Section 1 contribution 2, Section 3.4 header, Section 3.4 first paragraph, conclusion). The footnote at line 354 directly undermines it: AuditTrack applies its own analytical weights (w_iou=0.588, w_app=0.412) that can differ substantially from the tracker's internal weights. For DeepSORT with λ≈0 (near-full appearance weight internally), AuditTrack's decomposition assigns only 41.2% to appearance. The "dominant component" label produced by AuditTrack could therefore misattribute the causal driver. The structural faithfulness claim applies to cost component *values* — but not to the *weighting attribution* that determines which component "drove" the decision.
**Location:** Lines 97–101, 113, 464 (claim); line 354 (footnote that undermines it)
**Fix:** Qualify the claim precisely: "The cost component values are read directly from the tracker's actual computation (structural faithfulness). The analytical weights used for cross-tracker attribution comparison are AuditTrack's own framework-level weights, which may differ from the tracker's internal weights." Move the footnote content to the main text of Section 3.4, or prominently acknowledge the limitation in the Discussion. This is a design choice (cross-tracker comparability), not a flaw, but it must be disclosed as a main-text qualification, not a footnote.

---

**FATAL-06**
**Issue ID:** FATAL-06
**Description:** The XAI faithfulness table (Table 3) includes Grad-CAM as a comparison baseline evaluated on AR (Ablation Rate), EC (Explanation Consistency), and CP (Completeness) metrics. These metrics are defined in terms of cost matrix ablation and dominant cost component labels. Grad-CAM explains detector spatial attribution; it does not operate on cost matrices and cannot produce cost-component dominant labels. Comparing AuditTrack to Grad-CAM on association-level faithfulness metrics is comparing a screwdriver to a hammer: Grad-CAM is guaranteed to score low by construction, not because it is a poor faithfulness method, but because it does not attempt the task. This inflates the apparent empirical validation of AuditTrack and will be identified immediately by any XAI-familiar reviewer.
**Location:** Table 3 (lines approximately 608–614); Section 4.3 text
**Fix:** Either (a) remove Grad-CAM from Table 3 and add explicit text that no post-hoc method can be a fair competitor for association-level structural faithfulness (the structural guarantee makes competitive comparison inappropriate), or (b) reframe Grad-CAM as a "detection-level attribution baseline" that establishes the explanatory gap between detection and association granularity, with an explicit caveat that its AR/EC/CP scores reflect scope mismatch rather than faithfulness quality.

---

## 3. Fixable Text Issues (Fix in v7.1, No Experiments Needed)

Issues resolvable by text, wording, or structural changes only.

---

**TEXT-01**
**Description:** Duplicate HOTA sentences in Section 2.4. Lines 198–199 contain two consecutive sentences conveying identical information: "HOTA factorizes tracking quality into DetA × AssA..." and "The HOTA factorization into DetA × AssA provides aggregate-level separation..." This is an obvious editing artifact from v7's addition of line 199 without removing line 198.
**Location:** Lines 198–199 (Section 2.4)
**Fix:** Delete line 199 entirely. The first sentence is more concise and sufficient.

---

**TEXT-02**
**Description:** Run-on comma-splice sentence introducing SparseTrack, MotionTrack, and UCMCTrack in Section 2.1. The main clause ending at "(Hybrid-SORT)" is followed by a new independent clause joined only by a comma, creating a comma splice. The three new trackers are also syntactically ambiguous — a reader cannot determine whether they are the final items in the "through..." list or a new grammatical unit.
**Location:** Lines 140–141 (Section 2.1)
**Fix:** End the first sentence at "(Hybrid-SORT)." Begin a new sentence: "More recent additions including SparseTrack, MotionTrack, and UCMCTrack continue to expand the family's coverage of motion and spatial association strategies."

---

**TEXT-03**
**Description:** The capability-aware weighting paragraph (lines 351–354, Section 3.3) states the priority ordering "IoU (0.50) > appearance (0.35) > confidence (0.15)" twice — once in the equation description and once in the follow-on sentence — creating redundant repetition.
**Location:** Lines 351–354 (Section 3.3)
**Fix:** Merge the two sentences to eliminate the repeated numerical values. Keep one concise statement of the ordering.

---

**TEXT-04**
**Description:** The base weight specification (line 351: "IoU: 0.50, appearance: 0.35, confidence: 0.15") includes confidence (0.15) without noting that this component is always masked to zero across all 7 validated trackers. Table S1 confirms that no tracker's component set S_T includes confidence — the effective weight denominator is always 0.50 or 0.85. A reviewer checking the math will notice Z_T ≠ 1.0 and question whether a component was forgotten.
**Location:** Lines 351–352, 1355–1374 (Table S1)
**Fix:** Add a parenthetical after the confidence weight: "(confidence appears in the base prior for future tracker extensions; no validated tracker currently activates this component, as SORT-family trackers use confidence only for detection partitioning, not as an explicit cost term)."

---

**TEXT-05**
**Description:** The "Block 6" and "Block 7" labels in Section 4.6 are non-standard nomenclature for a WACV vision paper. Reviewers familiar with the field will find bolded "Block N" subsection titles unusual and potentially confusing with block diagram terminology.
**Location:** Section 4.6 (lines approximately 794, 818)
**Fix:** Replace "Block 6: Plugin-aware cost analysis." with "Plugin-Aware Cost Attribution." and "Block 7: Stage-aware decomposition" with "Stage-Aware Decomposition for Multi-Stage Trackers."

---

**TEXT-06**
**Description:** Section 4.6 (plugin-aware and stage-aware analysis) is positioned after the standard tracking performance table (Section 4.8) and theory-motivated analysis (Section 4.9), breaking logical flow. Plugin-aware analysis is a specialization of the cross-tracker failure profiles (Section 4.2–4.3) and should directly follow them.
**Location:** Section structure (Sections 4.6 through 4.9)
**Fix:** Move Section 4.6 to immediately after Section 4.3 (Failure Profile Insights). New order: 4.2 (Cross-tracker profiles) → 4.3 (Insights) → 4.4 (Plugin-Aware and Stage-Aware) → 4.5 (XAI Faithfulness) → 4.6 (Overhead) → 4.7 (Case Study) → 4.8 (Standard Performance) → 4.9 (Theory Analysis).

---

**TEXT-07**
**Description:** The appendix cross-reference is wrong: the main body Section 4.1 says "Table S5" for the hyperparameter sensitivity analysis, but Table S5 in the appendix is "Cross-tracker failure profiles on MOT20 and DanceTrack." The sensitivity matrix is Table S6. This factual cross-reference error will catch reviewer attention.
**Location:** Section 4.1 setup paragraph (main body); Appendix Table S5 and S6 labels
**Fix:** Change "Table S5" to "Table S6" wherever the sensitivity analysis is referenced in the main body.

---

**TEXT-08**
**Description:** The abstract's last sentence ("The framework additionally provides plugin-aware cost attribution and stage-aware decomposition for multi-stage trackers, revealing how each tracker plugin drives different failure types") reads as an afterthought appended to the abstract rather than an integrated finding.
**Location:** Line 67–68 (abstract)
**Fix:** Restructure as a fourth enumerated finding: "We additionally demonstrate plugin-aware cost attribution and stage-aware decomposition for multi-stage trackers (ByteTrack, BoT-SORT), revealing how individual algorithmic plugins drive distinct failure types."

---

**TEXT-09**
**Description:** The plugin taxonomy subsection (Section 3.4) and the structural faithfulness section (Section 3.3) are inconsistent: Section 3.3 states "We distinguish two levels of explanation fidelity" while Section 3.4 introduces a four-tier framework with three levels of faithfulness (structural, empirical, approximation). A bridging sentence is missing.
**Location:** Section 3.3 (faithfulness discussion); Section 3.4 (plugin taxonomy)
**Fix:** Add a sentence in Section 3.3 acknowledging the refinement: "Section 3.4 introduces a finer four-tier taxonomy where Tiers 1 and 2 correspond to structural faithfulness, and Tiers 3 and 4 correspond to empirical faithfulness." Alternatively, add the mapping sentence at the start of Section 3.4.

---

**TEXT-10**
**Description:** The stage-aware per-stage weight claim ("Stage 1 uses full capability-aware weights, Stage 2 is IoU-only for ByteTrack/BoT-SORT") is implied by per-tracker bullets but never stated explicitly as a unified declarative sentence. The current footnote (line 354) covers only the v1 per-tracker view. WEIGHTING_POLICY_V2.md specifies this precisely but the paper does not.
**Location:** Section 3.3 capability-aware weighting paragraph (lines 349–355)
**Fix:** Add one explicit sentence: "For multi-stage trackers, the effective weight vector is stage-specific: Stage 1 of BoT-SORT applies full capability-aware weights {w_iou=0.588, w_app=0.412}, while Stage 2 falls back to IoU-only (w_iou=1.0) because appearance features are not applied to the unmatched fallback pass."

---

**TEXT-11**
**Description:** Section 3.4 (Audit Engine) describes only Modes 1, 3, 4, and a reservation for Modes 5–6. Mode 2 (Feature Contribution — mathematical decomposition of the cosine distance into per-dimension ReID feature contributions, applicable to DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT) is entirely absent. Mode 2 is Tier 1 (structural faithfulness), scientifically novel, and applies to 4 of 7 validated trackers.
**Location:** Lines 424–427 (Audit Engine explanation hierarchy paragraph)
**Fix:** Add Mode 2 to the description: "Mode 2 (Feature Contribution) decomposes the appearance cost into per-dimension ReID feature contributions via direct mathematical decomposition of the cosine distance; this applies to DeepSORT, BoT-SORT, StrongSORT, and Deep OC-SORT."

---

**TEXT-12**
**Description:** The 4-tier framework lacks a sentence stating the decreasing faithfulness gradient. Without it, the Tier 1→4 spectrum reads as a flat categorization rather than a decreasing guarantee of structural faithfulness. WACV's primarily tracking-practitioner audience will not infer the gradient without explicit statement.
**Location:** Section 3.4 (plugin taxonomy, tier definition paragraph)
**Fix:** Add: "Moving from Tier 1 to Tier 4, explanations become progressively less structurally faithful, trading off direct cost readout for estimated or post-hoc attribution."

---

**TEXT-13**
**Description:** The implicit 5th contribution (the 4-tier plugin explanation taxonomy characterizing fidelity level) is added in Section 3.4 and Section 4.6 but is not named as a contribution in the introduction. A reviewer reading the intro will not anticipate this framework appearing in Section 3.4.
**Location:** Introduction contribution bullets (lines ~113–125); Section 3.4 (plugin taxonomy)
**Fix (Option A, recommended):** Fold into Contribution 2: rename from "Structurally faithful cost decomposition" to "Structurally faithful cost decomposition with graded explanation fidelity (4-tier taxonomy)." Requires one sentence addition and minor rewording of the contribution bullet.

---

**TEXT-14**
**Description:** Deep OC-SORT is assigned to the "direct attribute access" strategy (line 382), but its appearance model's per-frame distance matrices are computed inline inside `update()` and discarded — they are not persistent named attributes. If the adapter truly reads these via direct attribute access, the specific attribute must be named. If monkey-patching is required, the strategy must be reclassified as "method decoration" and Table S2 must be updated.
**Location:** Line 382 (adapter interception strategy); Table S2 line 1395 (where "None" is listed for monkey-patching)
**Fix:** Either (a) name the specific attribute accessed (e.g., `self._last_appearance_cost_matrix` if surfaced by the adapter), or (b) reclassify Deep OC-SORT to "method decoration" in line 382 and update Table S2 to show monkey-patching = Yes.

---

**TEXT-15**
**Description:** The FairMOT, Hybrid-SORT, and C-BIoU exclusion rationale is absent. All three are cited elsewhere in the paper but not validated. Reviewers will ask why Hybrid-SORT (cited in Section 2.1) and C-BIoU are not in the 7-tracker set.
**Location:** Section 3.2 (tracker selection) or Section 5 (Discussion/limitations)
**Fix:** Add 3–4 sentences explaining exclusion: FairMOT's joint detection-ReID architecture violates the cost-matrix separability assumption; Hybrid-SORT's adaptive weak-cue matching and C-BIoU are left for future extension.

---

**TEXT-16**
**Description:** The YOLOv11 bibliography entry (`ultralytics2024yolov11`, lines 1250–1253) is never cited in the main text or supplementary of v7. Given that the R2 fix from v6 specifically resolved a YOLOX-X vs. YOLOv11 inconsistency, a dangling YOLOv11 bibliography entry is a visible red flag.
**Location:** Bibliography (lines 1250–1253)
**Fix:** Remove the `ultralytics2024yolov11` entry, or relegate it to a footnote explaining it is an ablation-only detector not reported in this version.

---

**TEXT-17**
**Description:** The `ClarityTrack` citation (line 173, bibliography line ~1106) is listed as "ClarityTrack Authors" — not a valid academic citation format. The claim that it provides "environment-level transparency but not per-assignment cost decomposition" cannot be verified from this stub.
**Location:** Line 173 (Related Work); bibliography entry ~1106
**Fix:** Replace with a real citation (author list, venue, year) or, if the work is unpublished, replace with "to our knowledge, no prior work provides per-assignment cost decomposition in MOT" and remove the specific reference.

---

**TEXT-18**
**Description:** The `motion_surprise` rule in Section 3.4 ("Kalman filter innovation norm > 3× innovation covariance") is dimensionally imprecise: innovation is a vector, innovation covariance is a matrix. The correct test is the Mahalanobis distance: `innovation^T * S^{-1} * innovation > chi2_threshold`. Furthermore, this is a different failure mode from `motion_ambiguity` (IS-4, IoU margin < 0.05) in the taxonomy document. The paper appears to conflate or duplicate two distinct failure modes under different names.
**Location:** Section 3.4 line 446; FAILURE_TAXONOMY_JUSTIFICATION.md IS-4
**Fix:** Decide definitively whether `motion_surprise` and `motion_ambiguity` are one category or two. If one, use the Mahalanobis distance formulation precisely and align naming with the taxonomy doc. If two, add `motion_surprise` as a separate IS-5 category, update all taxonomy tables, and change the total from 11 to 12.

---

**TEXT-19**
**Description:** The ByteTrack Stage 2 description (Block 7, lines 819–820) implies a cost-function contrast between Stage 1 (richer) and Stage 2 (IoU-only). For ByteTrack specifically, both stages use IoU-only — ByteTrack has no appearance model at all. The distinction between stages is purely in the detection confidence range and track state, not in the cost function.
**Location:** Lines 819–820 (Block 7 stage-aware analysis)
**Fix:** Replace "Stage-2 associations...are expected to show higher rates of confidence_drop" with: "Stage 2 in ByteTrack processes low-confidence detections against unmatched tracks using the same IoU-only cost function as Stage 1; the diagnostic value of the stage-aware analysis lies in detection confidence stratification and track state, not in cost component differences."

---

**TEXT-20**
**Description:** The Block 7 table (stage-aware analysis) for BoT-SORT Stage 2 does not note that CMC in BoT-SORT is applied as a bounding-box preprocessing step at the start of each frame (before stage assignment). This means BoT-SORT Stage 2 IoU is computed on CMC-corrected boxes, not on raw Kalman-predicted boxes. The paper implies Stage 2 is pure IoU-on-raw-boxes.
**Location:** Stage-aware analysis (BoT-SORT) section and Table S10 / Block 7 table
**Fix:** Add a parenthetical or footnote: "CMC in BoT-SORT is applied as a frame-level bounding-box preprocessing step; Stage 2 IoU is therefore computed on CMC-corrected predictions."

---

**TEXT-21**
**Description:** The code availability statement (line 890) says only "All code...will be released upon acceptance" — no URL (even anonymized), no license, no enumeration of released artifacts. For a WACV Applications Track submission, this is insufficient.
**Location:** Line 890 (code availability)
**Fix:** Add: (a) "[URL redacted for anonymous review]" as a placeholder, (b) the intended license (MIT or Apache 2.0), and (c) a list of released artifacts (7 adapter files, audit engine, analysis scripts, cached detection files).

---

## 4. Experimental Gaps (Cannot Fix Without GPU / Running Experiments)

These issues require actual experiment results to resolve. They are listed here for completeness as pre-experiment stage gaps only.

---

**EXP-01 (Critical — Blocks 1–5, 37 A100-hours estimated)**
All 77 + 7 = 84 cells in Table 2 (cross-tracker failure profiles, 11 categories × 7 trackers × 3 datasets × multiple splits) are `\tbd{}`. This is the paper's primary empirical claim and the validation of the failure attribution taxonomy.

**EXP-02 (Critical — Block 10, 5 A100-hours estimated)**
All 42 cells in Table 4 (framework overhead, 7 trackers × 3 modes × 2 metrics) are `\tbd{}`. The abstract claims "less than TBD ms overhead per frame" — the headline claim of the paper's practical contribution.

**EXP-03 (Critical — Block 5, included in Blocks 1–5)**
All 15 cells in Table 3 (XAI faithfulness: AR, EC, CP, AUROC for AuditTrack + 3 baselines) are `\tbd{}`. The ablation rate (core faithfulness metric) is in the abstract. Note: before running, the Grad-CAM baseline protocol must be resolved (see FATAL-06 above).

**EXP-04 (Required — Block 8, ~8 A100-hours)**
All cells in Table S5 (cross-tracker failure profiles on MOT20 and DanceTrack) are `\tbd{}`. The cross-domain claim ("failure profiles shift predictably across datasets") is the theoretical prediction of the framework. DanceTrack is the critical stress test for appearance-based trackers.

**EXP-05 (Required — Block 6, included in advanced pipeline)**
All 10 cells in the Block 6 table (plugin-aware analysis: dominant component at IDSW events, per tracker × per dataset) are `\tbd{}`. The chi-squared statistical test cited in Section 4.4 also requires these numbers.

**EXP-06 (Required — Block 7, included in advanced pipeline)**
All 8 cells in the Block 7 table (stage-aware decomposition: Stage 1 vs. Stage 2 failure fractions for ByteTrack and BoT-SORT) are `\tbd{}`. Note: the conf_drop-at-Stage-2 result is tautological for ByteTrack (see FATAL-04 related note); the framing must be revised as a validation check rather than a novel finding.

**EXP-07 (Required — Block 3 single-sequence verification)**
The case study (Section 4.5) narrates that "threshold_mismatch is the dominant IDSW cause" on MOT17-05 for ByteTrack. If MOT17-05 does not show threshold_mismatch as dominant after running the experiment, the entire case study narrative must be rewritten. A single 15-minute A100 run (ByteTrack on MOT17-05) would verify or disprove this pre-commitment before the paper structure solidifies further.

**EXP-08 (Required — Jetson Orin Nano testing)**
Table S7 (edge overhead on Jetson Orin Nano) contains 11 `\tbd{}` cells, tested only for ByteTrack on MOT17-02. The edge deployment claim in the abstract and related work requires these numbers. Additionally, the paper should test at least 2–3 additional trackers on the Jetson, or explicitly state that ByteTrack is representative.

**EXP-09 (Required — Block 9, ~4 A100-hours)**
Table S6 (threshold sensitivity matrix) is entirely `\tbd{}`. The robustness claim ("failure profiles are stable under ±20% parameter variation") requires this data. The analysis must also be revised to report Spearman rank correlations (H9.1 target: rho > 0.80) rather than only absolute category percentage changes.

**EXP-10 (Required — tracker comparison)**
Table 3 (standard tracking performance) is entirely `\tbd{}`. For WACV reviewers, it is standard to verify that the wrapped tracker reproduces published HOTA. A "Published HOTA" vs. "AuditTrack-wrapped HOTA" comparison column would verify the byte-identity claim quantitatively.

---

## 5. Summary by Category

### Internal Consistency Errors
**N found: 8 critical, 5 moderate**
- Critical: FATAL-02 (Tier 1/2-only claim contradicted by own bullets), FATAL-03 (Tier 5/6 terminology error), FATAL-04 (taxonomy naming inconsistency across 3 locations), FATAL-05 ("IS the decision" claim undermined by own footnote), IC-1 (two fidelity levels vs. four tiers), IC-3a (NSA Kalman tier inconsistent across design docs vs. paper), Table S5/S6 cross-reference error (TEXT-07), motion_surprise vs. motion_ambiguity conflation (TEXT-18)
- The most dangerous are FATAL-02 and FATAL-03, which are direct self-contradictions that will be caught in reviewer pass 1

### XAI Claims
**N issues: 7 (3 major, 4 moderate)**
- Major: FATAL-05 (audit weights ≠ tracker weights undermines "IS the decision"), FATAL-06 (Grad-CAM baseline is architecturally invalid), ablation rate degenerate for single-component trackers (SORT, ByteTrack, OC-SORT: AR ≈ 1.0 by construction, not by faithfulness)
- Moderate: AUROC threshold of 0.65 unjustified (why not 0.75?); circular evaluation risk (taxonomy labels used as features to predict same events); missing permutation baseline for AR; CBM analogy imprecise on concept type and completeness notion

### Page Budget
**Assessment: MARGINAL — paper is at or slightly over 8 pages with placeholder figures; will exceed 8 pages when real figures replace placeholder text boxes.**
- v7 adds approximately 1.4 columns of new content (Section 3.4 plugin taxonomy ~0.6 columns; Section 4.6 with Tables 6 and 7 ~0.8 columns) without removing anything
- Three placeholder figures (Figs 2, 3, 4) are currently 2cm text boxes; real figures will each consume 0.8–1.2 columns
- Figure 1 is a full-width architecture diagram consuming approximately 1.0 column
- Recommended cuts: move Section 3.4 plugin taxonomy to appendix (−0.6 columns); collapse Tables 6 and 7 into one table (−0.3 columns); consider single-column Figure 1 (−0.4 columns). Combined savings: ~1.3 columns, creating adequate margin for real figures

### Reproducibility
**Key gaps (5 critical, 3 serious):**
1. YOLOX-X checkpoint completely unspecified — which pretrained checkpoint for each of the 3 datasets? NMS threshold? Input resolution? Confidence threshold? This single gap prevents any quantitative reproduction.
2. All quantitative results are placeholders — nothing to verify
3. ByteTrack/BoT-SORT real-tracker hook mechanism undisclosed — `MockBYTETracker` exposes `_last_iou_s1`/`_last_iou_s2` attributes but the real `BYTETracker` does not; the paper does not disclose that the real tracker requires patching
4. Code availability statement has no URL, no license, no artifact list
5. Statistical test implementation unspecified for chi-squared (scipy function? pairwise vs. omnibus? Bonferroni correction? independence assumption violated by within-sequence correlation?)
6. `threshold_mismatch` 1.5x multiplier in source code is not documented in the paper
7. `background_confusion` rule requires `distractor_bboxes` but source of these is undescribed
8. Train/val/test split usage for each dataset is unspecified

### MOT Domain Accuracy
**Key gaps (2 critical, 4 medium):**
1. Critical: FATAL-02 Tier 1/2-only claim contradicts own tracker profiles (BoT-SORT and Deep OC-SORT have Tier 3 components)
2. Critical: FATAL-04 taxonomy naming inconsistency — paper uses different names from canonical taxonomy document
3. Medium: ByteTrack Stage 2 described as "IoU-only (appearance suppressed)" which implies Stage 1 has appearance; ByteTrack has no appearance at all — both stages are IoU-only
4. Medium: CMC in BoT-SORT is a pre-processing step applied before stage assignment; Stage 2 IoU is computed on CMC-corrected boxes, not raw boxes
5. Medium: Missing moving-camera benchmark (MOT17 has only 3 moving-camera sequences; no dedicated moving-camera stress test for CMC evaluation)
6. Medium: FairMOT, Hybrid-SORT, C-BIoU exclusion not explained

---

## 6. Convergence Assessment

- **Current round average: 5.97 / 10**
- **Target: 7.5 / 10**
- **Gap to target: 1.53 points**
- **Estimated score after text-only fixes (Sections 2 and 3 above): 6.8 / 10**
  - Text fixes address the internal contradictions (FATAL-02, -03, -04) that multiple reviewers flagged as credibility-reducing; resolving these recovers approximately 0.4 points from the XAI and Plugin reviewers
  - The "IS the decision" qualification (FATAL-05) and Grad-CAM framing (FATAL-06) each recover approximately 0.2 points from the XAI reviewer
  - Taxonomy naming, run-on sentence, duplicate HOTA sentence, and other manuscript fixes recover approximately 0.1 points from the Manuscript reviewer
  - The Reproducibility and Experiment Design reviewers' scores are driven primarily by the placeholder problem; text-only fixes move their scores marginally (from 5.5 to ~6.0 each)
- **Remaining gap after text fixes: approximately 0.7 points, addressable only by running actual experiments**
  - The Reproducibility reviewer's score will recover to ~7.5 once experiments are run and reproducibility specifications are completed
  - The Experiment Design reviewer's score will recover to ~7.0 once tables are filled and the Grad-CAM baseline is resolved
  - The XAI reviewer's score will recover to ~7.5 once populated tables confirm the AUROC target and the ablation permutation baseline is added

---

## 7. Priority Fix List (Ordered by Impact on Aggregate Score)

The following 15 fixes are ranked by estimated impact on the aggregate reviewer score, combining severity weight, number of reviewers affected, and magnitude of score change.

| Rank | Fix ID | Description | Estimated Score Impact | Reviewers Affected |
|---:|---|---|---|---|
| 1 | EXP-01 through EXP-10 | Run all experiments and fill every `\tbd{}` placeholder | +1.2 pts | Reproducibility (+2.0), Experiment Design (+1.5), XAI (+0.5), Manuscript (+0.5), Systems (+0.5) |
| 2 | FATAL-02 | Fix false "only Tier 1 and Tier 2" claim (self-contradiction in same paragraph) | +0.25 pts | MOT Domain, Plugin/Hierarchy, XAI, Systems |
| 3 | FATAL-05 | Qualify "the explanation IS the decision" — disclose audit weights ≠ tracker weights as main text, not footnote | +0.25 pts | XAI, Experiment Design, Baseline Fairness |
| 4 | FATAL-06 | Remove or reframe Grad-CAM as a detection-layer baseline with explicit scope-mismatch caveat | +0.20 pts | Baseline Fairness, XAI, Experiment Design |
| 5 | FATAL-04 | Unify taxonomy category names across all paper sections and appendix | +0.15 pts | MOT Domain, Reproducibility, Manuscript |
| 6 | FATAL-03 | Fix "Tier 5 and Tier 6 modes" → "Modes 5 and 6" (terminology error) | +0.12 pts | Plugin/Hierarchy, XAI, MOT Domain |
| 7 | TEXT-01 | Delete duplicate HOTA sentence at lines 198–199 | +0.10 pts | Manuscript |
| 8 | TEXT-07 | Fix Table S5/S6 cross-reference error (sensitivity analysis labeled wrong) | +0.10 pts | Manuscript, Baseline Fairness |
| 9 | TEXT-09 + TEXT-12 | Add bridging sentence mapping 2-level fidelity → 4-tier framework; add faithfulness gradient sentence | +0.08 pts | Plugin/Hierarchy, XAI |
| 10 | TEXT-10 | Add explicit stage-aware per-stage weight claim sentence in Section 3.3 | +0.08 pts | Plugin/Hierarchy, Systems |
| 11 | TEXT-14 | Clarify Deep OC-SORT adapter interception strategy (attribute name or reclassify to method decoration) | +0.08 pts | Systems, Reproducibility |
| 12 | TEXT-02 | Fix run-on sentence introducing SparseTrack/MotionTrack/UCMCTrack | +0.06 pts | Manuscript |
| 13 | TEXT-11 | Add Mode 2 (Feature Contribution) to the explanation hierarchy paragraph | +0.06 pts | Plugin/Hierarchy, XAI |
| 14 | TEXT-16 + TEXT-17 | Remove dangling YOLOv11 bibliography entry; fix ClarityTrack citation | +0.05 pts | Baseline Fairness, Reproducibility, Manuscript |
| 15 | TEXT-15 | Add FairMOT / Hybrid-SORT / C-BIoU exclusion rationale (3–4 sentences) | +0.05 pts | MOT Domain |

**Critical path observation:** Fix #1 (run experiments) has by far the largest single impact but requires GPU time. Fixes #2–#6 are pure text changes that collectively recover approximately 0.97 points and can be done before experiments complete. Fixes #7–#15 are polishing items worth approximately 0.66 points combined.

**Recommended sequencing:**
1. Immediately (no GPU): Apply FATAL-02, FATAL-03, FATAL-04, FATAL-05, FATAL-06, TEXT-01, TEXT-02, TEXT-07, TEXT-09, TEXT-10, TEXT-11, TEXT-12, TEXT-14, TEXT-15, TEXT-16, TEXT-17 → produces v7.1 at estimated ~6.8/10
2. Short-term (GPU required): Run single-sequence case study (EXP-07, ~15 min), verify ByteTrack MOT17-05 narrative holds before next revision
3. Medium-term (GPU required): Execute Blocks 1–10, fill all placeholders → produces v8 targeting 7.5+/10

---

*Combined review synthesized from: SYSTEMS_REVIEW_R7.md, XAI_REVIEW_R7.md, MANUSCRIPT_REVIEW_R7.md, BASELINE_FAIRNESS_REVIEW_R7.md, REPRODUCIBILITY_REVIEW_R7.md, MOT_DOMAIN_REVIEW_R7.md, EXPERIMENT_DESIGN_REVIEW_R7.md, PLUGIN_HIERARCHY_REVIEW_R7.md*
*Synthesis date: 2026-04-25*
