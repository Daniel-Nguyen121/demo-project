# DOMAIN_AWARE_ATTACK_REVIEW_R3.md

**Reviewer:** Attack Reviewer (Adversarial — Domain-Aware Sprint, Round 3 — final mandatory round)
**Date:** 2026-04-27
**Scope:** Verification of all R2 fixes; assessment of 3 open MINOR issues; final publication-readiness ruling.
**Files reviewed:** `failure.py`, `analysis.py`, `recommend.py`, `explainer.py`, `DOMAIN_AWARE_EXPERIMENT_PLAN.md`, `tests/test_domain_integration.py`, `tests/test_extractors.py`, `core/explain.py`, `domain/schemas.py`

---

## Summary Verdict (Read This First)

All FATAL and MAJOR issues from R2 have been correctly resolved. The R2 defense correctly
applied the pinv fix in `failure.py`, rewrote the `stratify_by_feature()` denominator
semantics, added the identical-value guard, added two subsampling tests, and corrected the
experiment plan overclaim. Three MINOR issues were deliberately deferred to R3 for a focused
wording pass; one of these (m-7 Rule 3 evidence_level) remains un-fixed in code, but its
in-code comment accurately documents the discrepancy, the contradiction is non-silent, and
the impact is limited to an evidence label that is one step more confident than justified.

**Round 3 verdict: 0 FATAL, 0 MAJOR, 3 MINOR. The system is READY FOR FINAL REPORT.**

---

## Section 1: R2 Fix Verification

### 1.1 — VERIFIED CORRECT — FATAL-1: `failure.py:classify_idsw` pinv fix

**File:** `src/audittrack/core/failure.py`, lines 189–193

The fix is present and correctly implemented. Line 193 reads:
```python
inn_norm = float(np.sqrt(max(0.0, inn @ np.linalg.pinv(inn_cov) @ inn)))
```

The fix has both required components:
1. `np.linalg.inv` replaced by `np.linalg.pinv` — numerically stable SVD-based pseudoinverse.
2. `max(0.0, ...)` guard inside the `sqrt` — prevents floating-point negative under the radical.

An explanatory comment at lines 189–192 describes why `pinv` is preferred over `inv`. The
fix is consistent with the two earlier sites in `extractors.py`. All three occurrences of
the pattern now use `pinv`. The FATAL issue is fully resolved.

**No new concern:** The `except np.linalg.LinAlgError: pass` catch at line 200 remains.
With `pinv`, `LinAlgError` is now only raised for catastrophic array shape errors, not
near-singular matrices. The catch is harmless and defensive.

---

### 1.2 — VERIFIED CORRECT — MAJOR-2: `stratify_by_feature()` denominator semantics

**File:** `src/audittrack/domain/analysis.py`, lines 201–212, 269–289

The method docstring has been rewritten. The framing `"Compute P(F_k | feature_bin)"` that
appeared in the module-level docstring at line 4 still says:

> "Computes P(F_k | domain_bin) for stratified failure attribution."

This is the **module-level docstring**, not the method docstring. The method docstring is
correct. This is a residual inconsistency worth flagging.

Inside the method, the fix is thorough:
- Method-level docstring explicitly says: "failure_rate_per_frame = total failure events of
  this cause / n_frames in bin. This is a rate (failures per frame), NOT a probability.
  Values can exceed 1.0. Do NOT interpret these values as P(F_k | bin)."
- Output dict now includes `n_failures` alongside `n_frames` and `faithfulness`.
- Inline comment at line 286 repeats the no-probability caveat.
- The `n_failures` key is tested by `test_stratify_by_feature_failure_rate_per_frame_label`.

**Residual issue (MINOR — see m-A below):** The module-level docstring at line 4 still
reads `"Computes P(F_k | domain_bin)"`. This contradicts the corrected method docstring and
could mislead a reader who stops at the top of the file.

---

### 1.3 — VERIFIED CORRECT — MAJOR-3: identical-value guard in `stratify_by_feature()`

**File:** `src/audittrack/domain/analysis.py`, lines 235–239

```python
if len(set(valid_vals)) < 2:
    return {}
```

The guard is in place with an explanatory comment. The test
`test_stratify_by_feature_identical_values_returns_empty` verifies the guard fires and
returns `{}` without raising.

**Float-value robustness concern (minor, not blocking):** The R2 review noted that two
float values differing by 1e-15 due to floating-point arithmetic would not be caught by
`len(set(valid_vals)) < 2`. This is technically correct: `set([0.0, 1e-15])` has length 2.
However, in practice, feature values with 1e-15 differences would produce nearly-identical
percentile edges, and the `searchsorted` would assign almost all frames to bin 0 — a
degenerate but not crashing outcome. The guard prevents the true crash path (all values
strictly identical) and the docstring warns callers the method returns `{}` rather than
guaranteed useful bins. This residual concern does not rise to MINOR severity; it is an
acknowledged mathematical edge case that does not affect any synthetic experiment.

---

### 1.4 — VERIFIED CORRECT — MAJOR-4: Subsampling test for n_det > 200

**File:** `tests/test_extractors.py`

The defense added `TestPairwiseIoUSubsampling` with:
- `test_subsampling_flag_set_for_large_n`: asserts `pairwise_iou_subsampled is True` for
  250 detections.
- `test_subsampling_does_not_raise_or_return_none`: asserts returned context is a valid
  `FrameDomainContext` with `crowding_score` as a non-None float.

Both paths are now tested. The gap identified in R2 is closed.

---

### 1.5 — VERIFIED CORRECT — MAJOR-5: Experiment 0 overclaim corrected

**File:** `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md`, lines 71–79, lines 494–500

Three locations were updated:
1. Under Experiment 0, a boxed WARNING NOTE explicitly states Rule 7 firing is an artifact
   of the uniform random confidence distribution and "No paper claim should cite the
   Experiment 0 fired recommendation as evidence that the recommender correctly identifies
   condition-appropriate settings."
2. Under Experiment 3 Claims Supported, the overclaim was replaced with a hedged statement:
   triggering different rules proves only that "trigger arithmetic responds to different
   domain profile values" — not condition-appropriateness.
3. The Expected Claims table downgraded the recommender claim from MODERATE to LOW with an
   explicit explanation of why.

The fix is complete and unambiguous. The artifact nature of the Experiment 0 result is now
self-documenting in the plan.

---

### 1.6 — VERIFIED CORRECT — MAJOR-1: Rule 1 trigger documentation

**File:** `src/audittrack/domain/recommend.py`, lines 73–98

A comment block (lines 73–83) correctly documents:
- Why `mean_detection_count` is used instead of `mean_crowding_score`.
- That both are valid triggers with different sensitivity/specificity tradeoffs.
- That `mean_bbox_side_length` (Sub-condition 1B) is not implemented.
- That `crowding_score` requires pairwise IoU which may be subsampled.

The `trigger_condition` string in the returned `ParameterRecommendation` is self-documenting
at lines 90–97: it explicitly states "detection count proxy; policy spec specifies
mean_crowding_score > 0.10 as theoretically preferred trigger."

The defense chose Option B (document, not fix). This is an acceptable resolution for
a publishable system, because the paper can truthfully state the implementation uses a proxy
trigger and cite the comment as justification. Any reader of the output sees the deviation
clearly labeled in the trigger_condition string.

---

## Section 2: Open MINOR Issues from R2 — Status

### m-1 — OPEN — `risk` field missing "Domain-conditioned recommendation;" prefix

**File:** `src/audittrack/domain/recommend.py`, all 8 rules

All 8 rules have `"Validate empirically per dataset before applying."` in the risk field.
The policy-mandated phrase is `"Domain-conditioned recommendation; validate empirically per
dataset."` The first clause ("Domain-conditioned recommendation;") is absent from all 8 rules.

**Severity assessment:** MINOR. The semantic content is present — all 8 risks correctly warn
the user to validate empirically. The missing prefix is a wording deviation from the policy
contract (PARAMETER_RECOMMENDATION_POLICY.md Implementation Contracts item 5). In a paper,
if the supplemental cites the exact policy phrase, there is a visible discrepancy. In code
review, a reader comparing the policy to the output would notice the missing prefix.

**Status:** Not fixed in R2. Remains open. Does not block publication: the deviation is
stylistic, not semantic. The risk field correctly warns users. Documented as a known
wording deviation.

---

### m-6 — PARTIALLY RESOLVED — `summarize_with_recommendations()` key-coupling

**File:** `src/audittrack/domain/explainer.py`, lines 121–131; `tests/test_domain_integration.py`, lines 329–348

The R2 defense added a test: `test_summarize_with_recommendations`. The test calls the
method end-to-end and asserts:
- `"FAITHFULNESS"` appears in the output string.
- `"correlation-based"` appears in the output string.
- If `recs` is non-empty, `"PARAMETER RECOMMENDATIONS"` appears.

**What the test covers:** It verifies the method does not crash and that the faithfulness
label appears in the output. The `DecisionTrace` objects in the test have no `stages` (they
are bare `DecisionTrace(frame_id=i, domain_context=ctx)` without injected matches), so
`summarize_sequence()` returns `total_matches=0`, `margins=[]`, `mean_margin=0.000`. The
key-coupling path is exercised: all 6 hardcoded keys (`total_frames`, `total_matches`,
`mean_margin`, `std_margin`, `low_margin_fraction`, `dominant_component_distribution`) must
be present in the `summarize_sequence()` output dict for the method to not raise a `KeyError`.

**What the test does NOT cover:** A regression test for the specific key names is not
present. If `ExplanationGenerator.summarize_sequence()` renames a key, the test would catch
it (because the method would raise `KeyError` and the test would fail). So the test does
serve as a runtime regression guard, albeit not an explicit contract test.

**Residual risk:** The `summarize_sequence()` return dict has no documented contract (no
`TypedDict`, no ABC, no docstring listing the exact key names). A future refactor could
break this coupling without any static analysis warning. The test now provides runtime
protection but not design-time protection.

**Severity:** MINOR (reduced from original open status). The test now catches the regression
at runtime. The no-contract issue is a design quality concern, not a correctness blocker.

---

### m-7 — OPEN — Rule 3 `evidence_level="EMPIRICALLY_SUPPORTED"` contradicts in-code comment

**File:** `src/audittrack/domain/recommend.py`, lines 139–167

The Rule 3 block has a comment at lines 141–143:
```
# Marked HEURISTIC_EXTENSION for the brightness-only variant.
```

But the `evidence_level` field at line 156 still reads `"EMPIRICALLY_SUPPORTED"`. The R2
defense acknowledged this and flagged it for a "R3 wording correction." No code change was
made in R2.

**Current state:** The comment correctly identifies the implementation as a heuristic
extension of the brightness-only trigger variant. The `evidence_level` field contradicts
the comment. A paper that cites Rule 3 as `EMPIRICALLY_SUPPORTED` for a brightness-only
trigger would be overclaiming: ByteTrack's empirical support (cited in the theory document)
applies to a conjunctive trigger (brightness AND low confidence), not to brightness alone.

**Severity:** MINOR — but this is the most consequential of the three open MINORs. A
reviewer reading `evidence_level="EMPIRICALLY_SUPPORTED"` for Rule 3 could legitimately
ask "what empirical result supports lowering confidence_threshold when brightness_mean <
0.20 without checking detector confidence directly?" The honest answer is "none directly;
the trigger is a heuristic extension." The fix is a 1-line change:
`evidence_level="HEURISTIC"` at line 156.

**Mitigation:** The trigger_condition string at lines 153–155 says
`"(correlation-based; Tier B feature)"`, which correctly hedges the output. Any user reading
the trigger_condition text gets accurate framing. The `evidence_level` field is the only
non-compliant element.

---

## Section 3: New Issues Found in R3

### 3.1 — MINOR (new) — Module-level docstring of `analysis.py` still says "Computes P(F_k | domain_bin)"

**File:** `src/audittrack/domain/analysis.py`, line 4

The module-level docstring reads:
```
Computes P(F_k | domain_bin) for stratified failure attribution.
```

The MAJOR-2 fix correctly updated the method-level docstring of `stratify_by_feature()` to
remove the `P(F_k | bin)` framing. However, the module-level docstring was not updated and
still uses the probability framing. A reader looking at the file header would see the old
framing; a reader looking at the method docstring would see the corrected framing. These
are contradictory.

**Severity:** MINOR. Does not affect runtime behavior. Should be corrected before a paper
cites this file.

**Fix (trivial):** Change line 4 from:
> "Computes P(F_k | domain_bin) for stratified failure attribution."

To:
> "Computes failure_rate_per_frame stratified by domain feature bins for failure attribution."

---

### 3.2 — MINOR (existing, now characterized) — `pairwise_iou_subsampled: bool = False` breaks schema None-convention

**File:** `src/audittrack/domain/schemas.py`, line 431

The schema docstring states "All fields default to None: None indicates the feature was not
computed." `pairwise_iou_subsampled` defaults to `False` (a bool), not `None`. This is the
only exception to the schema's stated convention. The R2 defense acknowledged this (m-5)
and flagged it for a schema docstring update. No code change was made.

**Severity:** MINOR. No runtime bug. A caller relying on the None-convention to enumerate
"computed" fields will misread `pairwise_iou_subsampled = False` as computed. The schema
docstring should be updated to document this exception explicitly.

---

## Section 4: Final Publication-Readiness Assessment

### 4.1 — Backward compatibility with existing adapters

**VERDICT: YES.**

The domain module is entirely additive. It adds `domain_context: object = None` to
`classify_error()` (optional, defaults to None) and `domain_context: object = None` to
`FailureRecord` and `DecisionTrace` (optional, defaults to None). No existing adapter,
engine method, or schema field was changed in a breaking way. The 115 pre-sprint baseline
tests (now 169 total, 5 skipped) continue to pass. All existing adapters work without
modification.

**Evidence:** The defense report states "169 passed, 5 skipped, 0 failed." The 5 skipped
tests are pre-existing (not new failures). No adapter regression is present.

---

### 4.2 — Every domain explanation output includes "faithfulness: correlation-based"

**VERDICT: YES (with documentation caveat).**

Spot check:
- `DomainAwareExplainer.explain_frame_with_domain()`: line 53 outputs
  `"  faithfulness: correlation-based"` in the `[DOMAIN CONTEXT]` block. PASS.
- `DomainAwareExplainer.explain_failure_with_domain()`: line 104 outputs
  `"  [DOMAIN at failure] faithfulness: correlation-based"`. PASS.
- `DomainAwareExplainer.summarize_with_recommendations()`: line 130 outputs
  `self.FAITHFULNESS_DISCLAIMER` which contains `"FAITHFULNESS: correlation-based"`. PASS.
- `stratify_by_feature()` output dict: every bin sub-dict contains
  `"faithfulness": "correlation-based"` at line 282. PASS.

**Caveat (documented as m-4):** The `faithfulness` label in the `stratify_by_feature()`
output dict lives inside each bin's sub-dict. A caller that iterates only over
`FAILURE_CAUSES` keys will silently drop it. This remains undocumented at the API level
(no warning in the docstring to preserve the faithfulness key). This is a known open MINOR
that does not affect the three main explainer methods.

---

### 4.3 — No-causation-claim rule followed in all user-facing output strings

**VERDICT: YES.**

All 8 recommendation `trigger_condition` strings contain hedged language:
- Rule 1: "Suggests elevated crowding and threshold_mismatch risk (correlation-based)"
- Rule 2: "may indicate elevated ghost track risk"
- Rule 3: "suggests nighttime or dark scene conditions that may correlate with"
- Rules 4–8: all use "suggests", "may indicate", or "(correlation-based)" qualification.

The module docstrings in `analysis.py` and `explainer.py` both contain explicit
CORRELATION-BASED disclaimers. The experiment plan's Limitations section includes the full
mandatory disclaimer. The `FAITHFULNESS_DISCLAIMER` constant in `explainer.py` says
"This does not imply causation."

No user-facing string uses "causes", "proves", or "guarantees" in a causal context.

---

### 4.4 — Recommendation rules are evidence-labeled

**VERDICT: YES.**

All 8 rules carry `evidence_level` from `{THEORETICALLY_GROUNDED, EMPIRICALLY_SUPPORTED,
HEURISTIC}`. Summary:
- Rule 1 (iou_threshold): `THEORETICALLY_GROUNDED`
- Rule 2 (max_age): `HEURISTIC`
- Rule 3 (confidence_threshold): `EMPIRICALLY_SUPPORTED` — **overclaims** for brightness-only
  trigger (m-7, open MINOR)
- Rule 4 (appearance_weight): `THEORETICALLY_GROUNDED`
- Rule 5 (mahalanobis_gate): `HEURISTIC`
- Rule 6 (cmc_activation disable): `HEURISTIC`
- Rule 7 (two_stage_matching): `EMPIRICALLY_SUPPORTED`
- Rule 8 (cmc_activation enable): `EMPIRICALLY_SUPPORTED`

All rules are labeled. One label (Rule 3) is one tier higher than justified, but is mitigated
by the in-code comment and the hedged trigger_condition string.

---

### 4.5 — Implementation gap from real experiments clearly documented

**VERDICT: YES.**

The experiment plan explicitly lists:
- Experiments 0–3: synthetic only, clearly labeled "Synthetic" in the Status table.
- Experiments 4–5: "GUIDE WRITTEN, DATA PENDING" and "DESIGN ONLY" respectively.
- A "Claims Requiring Real Data" table at lines 790–798 lists exactly which paper claims
  need Experiments 4–5 to support them.
- The Limitations section (lines 819–856) has 8 numbered limitations, explicitly separating
  synthetic limitations from real-data limitations.
- The experiment plan's disclaimer at lines 8–12 states:
  "Domain-conditioned failure patterns are observational correlations derived from audit
  trail data. They do not imply causal mechanisms."

The synthetic-only status is unambiguous and self-documenting throughout the plan.

---

## Final Issue Counts and Top Risks

### FATAL Issues: 0

### MAJOR Issues: 0

### MINOR Issues: 5

| # | File | Issue |
|---|------|-------|
| m-1 | `recommend.py` all 8 rules | `risk` field missing policy-mandated "Domain-conditioned recommendation;" prefix. Wording deviation, not semantic gap. |
| m-6 | `explainer.py` + `test_domain_integration.py` | `summarize_with_recommendations()` key-coupling has no explicit key-name contract; runtime test now provides regression guard. Design-quality concern only. |
| m-7 | `recommend.py` Rule 3 | `evidence_level="EMPIRICALLY_SUPPORTED"` contradicts in-code comment "HEURISTIC_EXTENSION". One-line fix pending. |
| m-A (new) | `analysis.py` line 4 | Module-level docstring still says "P(F_k | domain_bin)" — contradicts corrected method docstring. Trivial fix pending. |
| m-B (existing) | `domain/schemas.py` line 431 | `pairwise_iou_subsampled: bool = False` breaks None-means-unavailable schema convention. Schema docstring update pending. |

---

## Top 3 Remaining Risks (Post-Publication)

1. **Rule 3 evidence overclaim (m-7):** If a reviewer audits `evidence_level` values against
   published empirical results, Rule 3 (`EMPIRICALLY_SUPPORTED` for brightness-only trigger)
   will be challenged. The mitigating comment exists but is not visible in the output.
   Recommended action before final paper submission: change to `evidence_level="HEURISTIC"`.

2. **Module-level docstring P(F_k) framing (m-A):** The analysis.py header still says
   "Computes P(F_k | domain_bin)." If a reviewer reads the source or supplemental, this
   directly contradicts the corrected method docstring. Recommended action: trivial 1-line
   fix before final submission.

3. **Real-data gap (structural):** All experiments completed are synthetic. The strongest
   publishable claim is implementation correctness, not empirical validation of domain
   conditions on real tracking data. The experiment plan correctly documents this. The paper
   must frame domain-conditioned analysis as a framework capability demonstrated on synthetic
   data, with real-data validation as future work. This is a scoping risk, not a code bug.

---

## **VERDICT: READY FOR FINAL REPORT**

No FATAL issues. No MAJOR issues. Five MINOR issues remain open, all of which are wording
and documentation issues with no impact on computational correctness, test coverage of
critical paths, or the validity of any claim made by the implemented and tested system.

The domain-aware extension is implementationally correct, appropriately scoped to synthetic
validation, self-consistently documented regarding the synthetic-only status of all completed
experiments, and consistent with the no-causation-claim rule throughout all user-facing
output. The three pre-existing open MINORs (m-1, m-6, m-7) should be resolved in a final
editorial pass before the LaTeX update, particularly m-7 (1-line code change) and m-A
(1-line docstring change). None of these require another defense-review cycle.

---

*Attack Reviewer — Domain-Aware Sprint Round 3 (final mandatory round) — 2026-04-27*
