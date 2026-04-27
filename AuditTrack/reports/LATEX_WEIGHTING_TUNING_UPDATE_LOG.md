# LATEX_WEIGHTING_TUNING_UPDATE_LOG: v5 -> v6 Changes

**Date:** 2026-04-23
**Source:** AUDITTRACK_FULL_LATEX_v5.tex
**Target:** AUDITTRACK_FULL_LATEX_v6.tex

---

## Changes Applied

### 1. Capability-Aware Weighting (Method Section, after Sec 3.3 Adapters)

**What:** Added capability-aware masking + renormalization formula (Eq. 2) and effective weights table (Table 3).

**Content added:**
- Equation: $w_k^T = w_k \cdot \mathbbm{1}[k \in \mathcal{S}_T] / Z_T$
- Explanation of masking semantics: unavailable components get zero weight, remaining weights renormalized to sum to 1
- Base weights stated: IoU=0.50, appearance=0.35, confidence=0.15
- New Table (tab:effective_weights): 7 trackers x 4 columns showing $\mathcal{S}_T$, $w_{\text{iou}}^T$, $w_{\text{app}}^T$, $Z_T$
- Observation: current 7 trackers collapse to two configurations (IoU-only: 1.000; IoU+app: 0.588/0.412)

**Source documents:** WEIGHTING_POLICY.md (Option B), WEIGHTING_FORMULAS.md (Sections 3, 5, 6)

**Location:** After line ~340 (Table tab:adapters description)

---

### 2. Baseline Fairness Paragraph (Experiment Section 4.1 Setup)

**What:** Replaced single-sentence detector description with full baseline fairness statement.

**Content added:**
- Published default hyperparameters for all trackers
- Shared YOLOX-X detector to isolate tracker-specific effects
- Byte-identical output verification
- Hyperparameter sensitivity analysis reference (Appendix Table S5, +/-20% variation)

**Source documents:** BASELINE_TUNING_PROTOCOL.md, BASELINE_FAIRNESS_DECISION.md

**Location:** Experiments Setup paragraph, replacing detector-only sentence

---

### 3. Theory-Motivated Analysis Subsection (new Section 4.x)

**What:** Added new subsection "Theory-Motivated Failure Analysis" before Discussion section.

**Content added:**
- Three testable predictions connecting tracker architecture to failure patterns:
  (1) Motion-only trackers -> higher spatial ambiguity in dense scenes
  (2) Appearance-assisted trackers -> appearance-driven IDSW under visual degradation
  (3) Observation-centric trackers -> lower fragmentation under occlusion
- Failure profile as "design fingerprint" concept
- Validation approach: chi-squared test (p < 0.01), cross-dataset comparison

**Source documents:** TRACKER_CAPABILITY_ANALYSIS.md, THEORY_EXPLANATION_SYNTHESIS.md, PARAMETER_TO_FAILURE_ANALYSIS.md

**Location:** New subsection between Experiments and Discussion (Sec 4.x, label: sec:theory_analysis)

---

### 4. Non-SORT Scope Limitation Update (Discussion Section)

**What:** Expanded "SORT-family only" limitation paragraph with specific technical challenges and extension path.

**Content added:**
- Explicit statement: audit abstraction layer designed for explicit cost matrices
- End-to-end transformers (MOTR, TrackFormer): require intercepting implicit attention-based associations
- Graph-based trackers (MPNTrack): may preserve structural faithfulness with minor modifications, but unvalidated
- Clear future work statement

**Source documents:** NON_SORT_SCOPE_POLICY.md

**Location:** Discussion and Limitations section, "SORT-family only" paragraph

---

## Additional Changes

### Package Addition
- Added `\usepackage{bbm}` for `\mathbbm{1}` indicator function symbol

### Version Header
- Updated from v5 to v6 with change summary in file header comments

---

## Files Modified
- `/latex/AUDITTRACK_FULL_LATEX_v6.tex` (new file, based on v5)

## Files Read (Input)
- `method/weighting/WEIGHTING_POLICY.md`
- `method/weighting/WEIGHTING_FORMULAS.md`
- `method/baseline/BASELINE_TUNING_PROTOCOL.md`
- `method/baseline/BASELINE_FAIRNESS_DECISION.md`
- `theory/PARAMETER_TO_FAILURE_ANALYSIS.md`
- `theory/TRACKER_CAPABILITY_ANALYSIS.md`
- `theory/THEORY_EXPLANATION_SYNTHESIS.md`
- `reports/NON_SORT_SCOPE_POLICY.md`

---

## Review Summary (Round 6)

Average score: **8.2 / 10** across 6 perspectives.
No fatal issues. Main risk: page budget (~0.5 pages added).
See `reviews/round6/review.md` for full assessment.
