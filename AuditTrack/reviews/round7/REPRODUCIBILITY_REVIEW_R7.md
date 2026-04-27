# Reproducibility Review — AuditTrack v7
**Reviewer role:** Reproducibility Reviewer (external researcher perspective)
**Date:** 2026-04-25
**Paper:** AUDITTRACK_FULL_LATEX_v7.tex (1523 lines)
**Source files reviewed:** src/ directory + IMPLEMENTATION_SPEC.md

---

## Overall Score: 5.5 / 10

**Verdict: Major Revision**

The framework design is coherent and the implementation spec is unusually thorough for a pre-release codebase. Seven adapter files exist in compiled form (`.pyc` confirmed), and JSONL log structure is demonstrated with a concrete example. However, the paper currently cannot be reproduced in full because: (1) virtually every quantitative result in the paper is a `\tbd{}` placeholder, making outcome verification impossible; (2) the YOLOX-X detector configuration is underspecified; (3) the code availability statement provides no URL or license; and (4) the statistical tests referenced in the text are not fully specified. These gaps collectively prevent an external researcher from running the pipeline and comparing against published numbers.

---

## Per-Item Assessment

### 1. Code Availability Statement

**Assessment: Inadequate (2/5)**

The paper states at line 890:
> "All code, adapter implementations, audit logs, and analysis scripts will be released upon acceptance."

This is a future-tense conditional promise, not an actionable artifact. Specific problems:

- **No repository URL.** There is no GitHub/GitLab URL, DOI, or Zenodo link, even as a placeholder (e.g., `[anonymized for review]`). Reviewers and readers cannot assess whether the code exists or is in a publishable state.
- **No license.** The license governing reuse, modification, and redistribution of the adapter code is unspecified. For an audit tool intended for safety-critical deployment (the paper cites the EU AI Act), licensing is especially important.
- **No pip-installable package name.** The implementation spec describes `src/audittrack/` as a package but no `setup.py`, `pyproject.toml`, or conda recipe is mentioned in the paper.
- **"All code" is vague.** Which analysis scripts? The paper references `scripts/run_audit.py` and `scripts/compare_trackers.py` in the implementation spec but these are not mentioned in the paper body. A researcher would not know what scripts are needed.

**Minimum fix:** Add a placeholder URL (e.g., "Code available at: [URL redacted for anonymous review]"), state the intended license (e.g., MIT or Apache 2.0), and enumerate what the release will contain.

---

### 2. Adapter Implementation Reproducibility

**Assessment: Partially Adequate (3.5/5)**

The paper describes three interception strategies (Section 3.3, lines 381-384):
1. Direct attribute access (SORT, OC-SORT, Deep OC-SORT): reads `self.trackers`, `iou_batch()` after each step
2. Method decoration (DeepSORT, StrongSORT): wraps cascade matching to capture per-round cost matrices
3. Hook injection (ByteTrack, BoT-SORT): post-step hook captures Stage-1 and Stage-2 cost matrices

The source file `sort_adapter.py` confirms Strategy 1 works as described. The `bytetrack_adapter.py` shows the two-stage structure. Table S2 (Appendix) lists key internal attributes accessed per tracker.

**Gaps that would impede re-implementation:**

- **Monkey-patching is mentioned but not specified.** For DeepSORT and StrongSORT, "method decoration" wraps `cascade_matching`. Neither the method name nor the exact capture point (before/after which line of the source) is documented in the paper. A researcher would need to inspect the tracker's source independently. This is a meaningful barrier given that DeepSORT (`nwojke/deep_sort`) has multiple forks.
- **"Hook injection" for ByteTrack/BoT-SORT is implemented via mock.** The `bytetrack_adapter.py` reveals that the adapter uses a `MockBYTETracker` when `byte_tracker` is not installed. The mock's `update()` stores `_last_iou_s1`, `_last_iou_s2`, etc. on `self`. The real `BYTETracker` (ifzhang/ByteTrack) does NOT store these attributes — so the hook strategy amounts to patching the real tracker to expose intermediate state. The paper describes this as a "post-step hook" but the actual mechanism requires modifying the real tracker's code or using a fork. This is a significant undisclosed implementation dependency.
- **Tracker version fragility.** The paper says "specific commit hashes... documented in the release" (Appendix, line 1516) but gives no hashes in the paper itself. Strategy A ("post-step reading") will silently break if a tracker renames an internal attribute (e.g., `trackers` → `_trackers`). No version pinning is stated in the paper body, only a promise that hashes will appear at release time.
- **BoT-SORT CMC capture.** The CMC/ECC proxy (Tier 3) captures a "before/after cost comparison." The mechanism for this comparison is not described; it is listed only as "CMC matrix capture" in Table S2.

**Positive:** The ~50-100 LOC claim per adapter is verifiable from source. The `AuditableTracker` ABC interface is clearly specified with all 7 abstract methods (lines 313-329), enabling independent re-implementation. The `IMPLEMENTATION_SPEC.md` provides full dataclass definitions.

---

### 3. Failure Taxonomy Reproducibility

**Assessment: Mostly Adequate (3.5/5)**

The 11 rules are enumerated in Section 3.4 (lines 446-451) with explicit threshold values:
- detection_miss: IoU > 0.5 (confirmed in `failure.py` line 146)
- appearance_ambiguity: top-2 appearance costs differ by < 0.1 (confirmed: line 208)
- occlusion: GT visibility < 0.3 OR IoU with another GT > 0.5 (confirmed: lines 156, 162-167)
- motion_surprise: Mahalanobis innovation norm > 3.0x (confirmed: line 183)
- threshold_mismatch: best_cost > threshold AND best_cost < threshold * 1.5 (source: lines 220-225)
- confidence_drop: min detection confidence < 0.3 (source: line 232)
- Priority order is fixed and documented

**Gaps:**

- **The `threshold_mismatch` rule boundary is underspecified in the paper.** The paper states "correct match existed but was rejected by cost threshold" (line 446), but the source code adds an upper bound: `best_cost < threshold * 1.5`. This 1.5x multiplier is not documented in the paper. A researcher independently implementing this rule would miss it.
- **The `confidence_drop` threshold (0.3) appears in source but not the paper.** The paper names the category but does not give the numerical threshold for what constitutes a "confidence drop." The value is in `failure.py` line 232 but not in the main text.
- **FP sub-rules use IoU = 0.3 (not 0.5).** The detector_hallucination rule for false positives uses `max_iou < 0.3` (source line 266), while detection_miss uses `max_iou < 0.5`. This difference is undocumented in the paper — Table 1 caption mentions "IoU > 0.5" as the failure threshold but this applies only to IDSW/FRAG.
- **`background_confusion` rule requires `distractor_bboxes`** (source line 284). The paper does not explain how distractor bounding boxes are obtained or whether they come from MOT17/20/DanceTrack annotations.
- **AUROC validation implementation is fully specified** in `failure.py` (lines 343-384): `LogisticRegression(max_iter=1000, solver='lbfgs')`, 5-fold `cross_val_score`, `scoring='roc_auc'`, from scikit-learn. This is a reproducibility strength.

---

### 4. Dataset Accessibility

**Assessment: Adequate (4/5)**

MOT17, MOT20, and DanceTrack are all publicly accessible via the MOTChallenge website and the DanceTrack GitHub/evaluation server. The paper cites them correctly.

**Positive:** Line 512 explicitly states: "Pre-computed detections are stored to disk, ensuring that differences in tracking metrics reflect association behavior rather than detection variation." The implementation spec entry point (`scripts/run_audit.py`) accepts `--detections path/to/cached_detections/`. This is a sound reproducibility practice.

**Gaps:**
- **Detection file format is not described.** The script accepts `--detections path/`, but the expected directory structure, file naming convention, and array format (`.npy` files are mentioned in Appendix line 1517 but not the array shape or whether they include confidence scores, class IDs, etc.) is not specified.
- **No checksum or version hash for pre-computed detections.** The detection files are the bridge between detector and tracker; any difference (e.g., NMS threshold, input image scale) changes all downstream results. These files should be released with the code.
- **Train vs. validation split is not specified.** The paper mentions "MOT17-train" (line 634) for AUROC evaluation but does not clarify whether the tracking performance numbers come from the MOT17 training set or test set submission. DanceTrack's test/val split policy is similarly unspecified.

---

### 5. YOLOX-X Detector Setup

**Assessment: Inadequate (2/5)**

The paper mentions "YOLOX-X detector" in the setup (line 509) and Appendix (line 1517: "YOLOX-X, trained on respective training splits"). This is critically underspecified.

**Specific gaps:**

- **No model variant checkpoint.** YOLOX-X has multiple released checkpoints: COCO-pretrained (87.8M params), MOT17-finetuned (ByteTrack checkpoint), MOT20-finetuned (ByteTrack checkpoint), and DanceTrack-finetuned versions. These produce substantially different detections. The paper does not specify which checkpoint is used for each dataset.
- **No training details for "respective training splits."** "Trained on respective training splits" is ambiguous — does this mean fine-tuning the COCO-pretrained YOLOX-X on MOT17-train? With which hyperparameters? Starting from which checkpoint? ByteTrack's YOLOX-X for MOT17 uses a specific training recipe that differs from the original YOLOX-X paper.
- **No NMS settings.** NMS threshold affects the number and quality of detections, directly affecting tracker comparisons.
- **No input resolution.** YOLOX-X results depend on input image resolution (e.g., 800x1440 for MOT17 in ByteTrack vs. different for DanceTrack).
- **No confidence threshold.** The detection confidence threshold sent to the trackers is not specified.

The phrase "shared YOLOX-X detector" (line 509) implies one detector for all seven trackers and all three datasets, which is unusual. Different trackers were originally trained and evaluated with their own detector checkpoints. If all seven trackers share one detector configuration, the paper should explain this design choice and specify that configuration precisely.

This is the single largest reproducibility gap. Two researchers implementing this paper with different YOLOX-X checkpoints would produce completely different tracking results with no way to know which is correct.

---

### 6. Audit Log Format

**Assessment: Good (4/5)**

The audit log format is the best-specified component in the paper.

**Strengths:**
- A concrete JSONL example is provided in Appendix Section 6 (lines 1481-1489) showing all fields for a cost_decomposition record.
- The `AuditLogger` class in `logger.py` is fully implemented with field-by-field serialization visible in `_serialize_decomp()`, `_serialize_stage()`, and `_serialize_lifecycle()`.
- The file naming convention is specified: `{log_dir}/{tracker_name}/{dataset}/{sequence}/audit_{level}_{timestamp}.jsonl`.
- Log level filtering table (IMPLEMENTATION_SPEC.md Section 6.3) specifies exactly which fields appear at each verbosity.
- The header/footer record types are implemented and documented.

**Gaps:**
- **No JSON schema (`.json` or OpenAPI) for validation.** A researcher parsing logs programmatically cannot validate structural correctness without running the full pipeline.
- **`cost_matrix_snapshot` type is unspecified in the example.** The example shows a `cost_decomposition` record, but `full` mode also includes `cost_matrix_snapshot` (the full N×M matrix). The format (row-major list of lists?) is implied from `_NumpyEncoder` but not stated.
- **No example of the `header` and `footer` record types** in the appendix. The implementation shows these exist (`log_header()`, `log_footer()`), but their schema is not illustrated.
- **Compact mode top-K ordering is by ascending margin** (source line 215: `sorted(st.matches, key=lambda m: m.margin)`). This means compact mode returns the K most ambiguous matches. This is not stated in the paper.

---

### 7. New Experiment Blocks 6-7 Reproducibility

**Assessment: Inadequate (2/5)**

Section 4.6 (lines 791-839) introduces plugin-aware analysis (Block 6) and stage-aware decomposition (Block 7). Both Tables (tab:plugin_analysis, tab:stage_analysis) are entirely `\tbd{}` placeholders — no numerical results exist.

**Block 6 (Plugin-aware analysis) gaps:**
- The method for attributing failure type to a dominant cost component is described at a high level ("computing the fraction of errors for which each cost component is the dominant term in the failing assignment") but no script or code module implements this. The `CrossTrackerComparator` in `cross_tracker.py` is not described in the paper, and no `scripts/plugin_analysis.py` is mentioned.
- "Dominant term in the failing assignment" is ambiguous: is this the cost component with the highest weighted contribution in the failed match, or in the subsequent incorrect match?

**Block 7 (Stage-aware analysis) gaps:**
- The paper claims Stage-2 failures are separately attributable, but the `FailureAttributor.classify_error()` interface (failure.py, line 56) does not accept a `stage` parameter. The connection between stage-level assignment data and failure attribution is not implemented in the visible source.
- No script that produces Table tab:stage_analysis is identifiable from the codebase.
- The `ByteTrackAdapter` correctly exposes `get_all_cost_matrices()` and `get_all_assignments()` with per-stage data, but there is no demonstrated pipeline from per-stage assignments to the per-stage failure counts in Table tab:stage_analysis.

Both blocks require additional code (likely an analysis script calling `FailureAttributor` with stage-filtered data) that is not present in the codebase and not described in the paper with enough detail to re-implement independently.

---

### 8. Statistical Tests

**Assessment: Partially Adequate (3/5)**

The paper references two statistical tests:

**Chi-squared test (line 784):**
> "the cross-tracker profiles should show statistically distinguishable failure distributions (chi-squared test, p < 0.01)"

Gaps:
- Which implementation? (scipy.stats.chi2_contingency? scipy.stats.chisquare?)
- Two-tracker pairwise tests or omnibus test across all 7 trackers?
- What are the cells of the contingency table? (11 categories × 7 trackers? Or pairwise 2×11?)
- Is a correction for multiple comparisons applied (Bonferroni, FDR)?
- One-tailed or two-tailed? (chi-squared is inherently two-sided, but the paper's phrasing of a directional hypothesis creates ambiguity.)

**KS test:**
The abstract mentions "KS test" indirectly through the mention of margin distributions, but a KS test is not explicitly stated in the experiments section. If it is used for margin distribution comparisons, the same specification gaps apply (which margins, which pairs of trackers, implementation, correction).

**AUROC for failure attribution (lines 632-634):**
This is the best-specified statistical component. The implementation uses `sklearn.model_selection.cross_val_score` with `scoring='roc_auc'`, 5-fold CV, `LogisticRegression(max_iter=1000, solver='lbfgs')`. Fully reproducible from source code.

---

## Top 3 Reproducibility Gaps

### Gap 1: YOLOX-X Detector Specification (Critical)
The specific checkpoint (COCO-pretrained vs. MOT17-finetuned vs. custom), training dataset, input resolution, NMS threshold, and confidence threshold are all unspecified. Since all seven trackers share this detector, this single gap invalidates all quantitative comparisons. An external researcher could reproduce the framework's architecture but could not reproduce a single number in Tables 2-4 or the failure profiles.

### Gap 2: All Quantitative Results Are Placeholders (Critical)
Every result table in the paper — tracking metrics (Table 3), failure profiles (Table 2), faithfulness metrics (Table 4), overhead numbers (Table 5), case study numbers (Section 4.5), AUROC (Table S3), per-sequence results (Table S4), MOT20/DanceTrack profiles (Table S5), sensitivity analysis (Table S6), edge overhead (Table S7) — contains only `\tbd{}`. There is nothing to verify. A reviewer or reader has no basis to assess whether the claimed framework overhead is <5ms or <50ms, whether the AUROC exceeds 0.65, or whether the cross-tracker profiles show the hypothesized patterns. The paper's claims are currently entirely hypothetical.

### Gap 3: Real Tracker Adapter Mechanism Undisclosed (Serious)
The `ByteTrackAdapter` (and by extension `BoTSORTAdapter`) uses a `MockBYTETracker` that exposes `_last_iou_s1`/`_last_iou_s2` attributes. The real `BYTETracker` does not expose these. The adapter for the real tracker would require either (a) a modified fork of ByteTrack, or (b) monkey-patching the tracker's `update()` method. Neither approach is documented in the paper. This gap means a researcher trying to adapt AuditTrack to the real ByteTrack library would not know how to proceed. The same issue likely applies to the BoT-SORT CMC capture and StrongSORT cascade capture.

---

## Secondary Concerns

- **Tracker version fragility:** No commit hashes, package versions, or dependency pinning are provided in the paper (the appendix promises them "upon release"). Strategy A adapters (direct attribute access) will fail silently if an upstream tracker refactors internal variable names.
- **Missing `StrongSORTAdapter` mention of NSA Kalman:** Table S2 lists "NSA Kalman noise logged" as a quirk for StrongSORT. This is not explained anywhere in the paper. If NSA-Kalman modifies the innovation covariance, the `motion_surprise` detection rule in `failure.py` may produce incorrect results for StrongSORT.
- **Abstract contains two `\tbd{}` values** (ablation rate and overhead), so even the abstract is incomplete.
- **Figure 1 is a text box placeholder**, not an actual figure. Figures 2, 3, and 4 are also text boxes. No real experimental visualizations exist.
- **`ClarityTrack` reference (line 1106):** Listed as "ClarityTrack Authors" in the bibliography — not a real citation, which raises a concern about the paper's completeness even outside reproducibility.

---

## What IS Reproducible (Positive Findings)

1. **Framework architecture:** The `AuditableTracker` ABC, dataclass schemas, and cost decomposition math are fully specified and implementable from the paper plus implementation spec.
2. **Failure attribution taxonomy logic:** The 11-category classification rules with most thresholds are specified precisely enough to re-implement (with the caveats in Section 3 above).
3. **JSONL log format:** Concrete enough that a parser could be written from the paper alone, using the Appendix example.
4. **AUROC validation:** Fully specified implementation in source code.
5. **Adapter correctness criteria:** The byte-identity check and `sum(weights * components) = combined` within 1e-6 are verifiable once adapters and tracker versions are pinned.
6. **Overhead measurement protocol (Appendix):** 100-frame warm-up, 1000-frame timed run, 3 trials, `cuda.synchronize()` — well-specified.
7. **Weighting math:** Eq. 2 and Table S1 fully specify the capability-aware renormalization. Reproducible from paper alone.

---

## Recommendations

**Before submission:**

1. **Produce all `\tbd{}` values.** The paper should not be submitted with placeholder numbers. Run the experiments.
2. **Specify YOLOX-X checkpoint, resolution, NMS threshold, and confidence threshold** for each dataset. Reference the exact checkpoint file (e.g., by model hub URL or hash).
3. **Change the code availability statement** to include: (a) a repository URL (anonymized for review is acceptable), (b) the intended license, and (c) a list of released artifacts.
4. **Document the real-tracker hook mechanism** for ByteTrack, BoT-SORT, and StrongSORT. If the real trackers require a small patch, provide the patch in the supplementary.
5. **Specify statistical test details**: scipy function, one- vs. two-tailed, multiple comparison correction.
6. **Document detection file format**: directory structure, `.npy` array shape, field meanings.
7. **Add one sentence clarifying the threshold_mismatch 1.5x rule and the FP IoU=0.3 threshold** in the paper body.
8. **Produce real figures** (Figures 1-4 are all placeholder text boxes in v7).
