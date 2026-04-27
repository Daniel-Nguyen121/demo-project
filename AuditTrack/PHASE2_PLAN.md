# PHASE2_PLAN.md — Domain-Aware AuditTrack Implementation + Experiments

**Date:** 2026-04-27
**Sprint:** Phase 2 of Domain-Aware AuditTrack
**Manager:** Chief Manager (Claude)
**Baseline:** 115 tests pass, 5 skipped

---

## 0. Code Inspection Summary (Completed)

### What exists (fully working):
- `core/schemas.py` — DetectionTrace, Track, CostMatrix, AssignmentResult, FailureRecord, DecisionTrace (no domain fields)
- `core/base.py` — AuditableTracker ABC with 7 abstract methods
- `core/cost.py` — CostDecompositionEngine
- `core/failure.py` — FailureAttributor (11-category, hard-coded waterfall)
- `core/explain.py` — ExplanationGenerator (match/unmatch/lifecycle/failure explanations)
- `core/logger.py` — AuditLogger (JSONL, FULL/COMPACT/SUMMARY/OFF levels)
- `engine.py` — AuditEngine (orchestrates tracker → cost → logger pipeline)
- `adapters/` — 7 adapters (SORT, ByteTrack, DeepSORT, OC-SORT, BoT-SORT, StrongSORT, Deep OC-SORT)
- `utils/bbox.py`, `utils/iou.py` — geometry utilities (reusable by domain module)
- `analysis/`, `io/`, `profiling/` — cross-tracker analysis, readers/writers, overhead profiler

### What does NOT exist (must build):
- `domain/` subpackage (entire module)
- `domain_context` field in `DecisionTrace`
- `domain_context` field in `FailureRecord`
- Any domain feature extractor
- Domain-conditioned failure analysis
- Parameter recommendation engine
- Domain-aware explainer

### Key architectural constraints observed:
- `schemas.py` is a leaf (imports nothing from audittrack) — safe to extend
- `engine.py` `audit_frame()` has a single `try/except Exception: pass` block — domain computation must be wrapped separately
- `failure.py` hard-coded waterfall will need careful extension to avoid breaking `test_failure.py`
- `explain.py` is simple — domain-aware explainer should subclass or wrap, not modify in-place

---

## 1. Phase 2 Objective

Build a working system that:
1. Extracts domain/context features per frame (Tier A: no image, Tier B: image, Tier C: GT)
2. Attaches `domain_context` to `DecisionTrace` and `FailureRecord`
3. Computes P(F_k | domain_bin) stratified failure analysis
4. Provides evidence-labeled parameter recommendations
5. Runs publishable experiments on MOT17 + DanceTrack + BDD100K (if accessible)
6. Generates final reports and LaTeX update

---

## 2. Architecture Design (To Be Completed by Architecture Agent)

### Approved hybrid architecture (pending Architecture Agent document):

```
src/audittrack/
├── core/
│   ├── schemas.py      ← PATCH: add Optional[domain_context] to DecisionTrace + FailureRecord
│   ├── failure.py      ← PATCH: pass domain_context through to FailureRecord
│   └── logger.py       ← PATCH: serialize domain_context block if not None
├── domain/             ← NEW SUBPACKAGE
│   ├── __init__.py
│   ├── schemas.py      (FrameDomainContext, TrackLocalContext, SequenceDomainProfile, DomainMetadata)
│   ├── extractors.py   (TierA, TierB, TierC, TierD extractors)
│   ├── analysis.py     (P(F_k | phi), stratified failure profiles)
│   ├── recommend.py    (DomainParameterRecommender)
│   └── explainer.py    (DomainAwareExplainer wraps ExplanationGenerator)
└── engine.py           ← PATCH: audit_frame() accepts optional domain_context kwarg
```

### Schema extension pattern (backward-compatible):
```python
# In core/schemas.py — domain_context is Optional[object] to avoid circular import
@dataclass
class DecisionTrace:
    ...  # existing fields unchanged
    domain_context: object = None  # populated by DomainContextExtractor, None if not used

@dataclass
class FailureRecord:
    ...  # existing fields unchanged
    domain_context: object = None  # propagated from DecisionTrace at attribution time
```

### Domain module import rule:
- `domain/` imports FROM `core/schemas.py` and `utils/`
- `core/` does NOT import FROM `domain/`
- No circular dependencies possible

---

## 3. Implementation Order (Coder Agent)

### Step 1: Domain Schemas (domain/schemas.py)
Define all dataclasses. No dependencies on core (except schemas). Must be importable standalone.

### Step 2: Core Schema Patch (core/schemas.py)
Add `domain_context: object = None` to DecisionTrace and FailureRecord.
Gate: 115 tests still pass after patch.

### Step 3: Tier A Extractors (domain/extractors.py, Tier A only)
Features computable from detections + tracks + cost matrix ONLY (no image, no GT):
- `detection_count`, `track_count`, `active_track_ratio`
- `mean_confidence`, `low_conf_ratio`, `high_conf_ratio`
- `mean_bbox_area`, `small_object_ratio`, `bbox_area_std`
- `pairwise_iou_mean`, `pairwise_iou_max`, `crowding_score`
- `low_margin_fraction`, `unmatched_ratio`
- `median_speed`, `median_acceleration` (from track history)

Gate: new `test_extractors.py` passes for Tier A.

### Step 4: Engine Patch (engine.py)
Modify `audit_frame()` signature:
```python
def audit_frame(self, frame_id: int, domain_context: object = None) -> DecisionTrace:
```
Attach domain_context to the DecisionTrace before returning.

Gate: 115 existing tests + new smoke test passes.

### Step 5: Logger Patch (core/logger.py)
In `log_frame()`, add:
```python
if trace.domain_context is not None:
    record["domain"] = _serialize_domain_context(trace.domain_context)
```

### Step 6: Tier B Extractors (domain/extractors.py, Tier B)
Features requiring image frames (numpy HxWxC or HxW):
- `brightness_mean`, `brightness_std`
- `contrast_rms`
- `sharpness_laplacian`
- `fog_proxy_score`, `rain_proxy_score`, `night_proxy_score`
- `optical_flow_magnitude` (if two consecutive frames provided)

Gate: new tests for Tier B pass. Timing: each feature < 5ms.

### Step 7: Domain Analysis (domain/analysis.py)
Compute P(F_k | domain_bin) using collected FailureRecord + FrameDomainContext pairs.
Stratify by: density bins, brightness bins, speed bins.
Output: SequenceDomainProfile.

### Step 8: Parameter Recommender (domain/recommend.py)
Rule-based: if domain_profile shows high density + high IDSW → recommend lower tau_match.
Each recommendation has: trigger_condition, suggested_param, current_value, risk, evidence_level.

### Step 9: Domain-Aware Explainer (domain/explainer.py)
Wraps ExplanationGenerator. Adds domain factor section to explanations.
Output always includes `"faithfulness": "correlation-based"`.

### Step 10: Integration Tests (tests/test_domain_integration.py)
End-to-end: synthetic sequence → extract domain features → attach to trace → log → analyze → recommend.

---

## 4. Testing Requirements

### Existing tests (must not regress):
```
115 passed, 5 skipped
```

### New test files to create:
- `tests/test_domain_schemas.py` — dataclass field validation, defaults, None safety
- `tests/test_extractors.py` — Tier A/B/C/D extractor correctness + timing
- `tests/test_domain_integration.py` — end-to-end pipeline with domain context

### Test gate:
```bash
PYTHONPATH=src python3 -m pytest tests/ -v --tb=short
# Must show: (115 + N_new) passed, 5 skipped, 0 failed
```

---

## 5. Experiment Design

### Research questions:
1. Do domain features (density, brightness, blur) correlate with SORT-family failure patterns?
2. Which features are most predictive of IDSW vs FN?
3. Do different trackers exhibit different domain-conditioned failure profiles?
4. Are parameter recommendations consistent with observed failure direction?

### Datasets:
| Dataset | Status | Domain Metadata | Priority |
|---------|--------|-----------------|----------|
| MOT17 | Synthetic OK for smoke | None (all pedestrian) | Medium |
| DanceTrack | Synthetic OK for smoke | High appearance ambiguity | Medium |
| BDD100K-MOT | Requires download setup | weather + timeofday labels | HIGH |
| MOT20 | Synthetic OK for smoke | High density | Medium |

### Experiment sequence:
1. **Smoke test** — synthetic frames, verify domain_context populated (no real data needed)
2. **Tier A validation** — MOT17 sequences, correlate density features with known IDSW rates
3. **Domain stratification** — BDD100K: stratify failure profiles by weather/time-of-day
4. **Controlled corruption** — add Gaussian blur/darkness to MOT17, measure feature response
5. **Cross-tracker domain comparison** — SORT vs ByteTrack vs DeepSORT on same domain conditions

### Output files:
```
experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md    ← Experiment Agent output
experiments/results/tier_a_correlations.csv
experiments/results/bdd100k_domain_stratification.csv
experiments/results/corruption_response.csv
experiments/results/cross_tracker_domain_comparison.csv
experiments/plots/density_vs_idsw.png
experiments/plots/brightness_vs_fn.png
experiments/plots/domain_failure_heatmap.png
reports/PHASE2_FINAL_REPORT.md
paper/audittrack_domain_aware_report.tex       ← LaTeX Agent output
```

---

## 6. Agent Assignments

| Agent | Task | Output | Status |
|-------|------|--------|--------|
| Architecture Agent | Domain integration design | `method/DOMAIN_AWARE_AUDIT_LAYER.md` | DISPATCHING |
| Coder Agent | Implement domain/ module | `src/audittrack/domain/` | PENDING gate |
| Tester Agent | Run test suite, report | `reports/DOMAIN_AWARE_TEST_REPORT.md` | PENDING code |
| Experiment Agent | Design + run experiments | `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md` | PENDING code |
| Reviewer Agent | Attack review (3 rounds) | `reviews/DOMAIN_AWARE_ATTACK_REVIEW.md` | PENDING experiments |
| Defense Agent | Respond to attacks | `reports/DOMAIN_AWARE_DEFENSE_AND_REVISION.md` | PENDING reviews |
| LaTeX Agent | Update paper | `paper/audittrack_domain_aware_report.tex` | PENDING review loop |

---

## 7. Acceptance Criteria

Phase 2 is complete ONLY when ALL of the following are true:

- [ ] `src/audittrack/domain/` exists with all 5 modules
- [ ] `domain_context` field exists in `DecisionTrace` and `FailureRecord`
- [ ] JSONL logs contain `"domain"` block when domain features are extracted
- [ ] 115 existing tests still pass (no regression)
- [ ] `test_domain_schemas.py`, `test_extractors.py`, `test_domain_integration.py` all pass
- [ ] Smoke test passes (100-300 frames, domain_context populated)
- [ ] At least one domain-stratified experiment completed with real or realistic data
- [ ] `reports/PHASE2_FINAL_REPORT.md` written
- [ ] Minimum 3 review-revision loops completed
- [ ] LaTeX update written

---

## 8. Phase 2 Status Board

| Step | Agent | Status | Notes |
|------|-------|--------|-------|
| Code inspection | Manager | DONE | 115 baseline tests confirmed |
| CLAUDE.md / RULE.md / PHASE2_PLAN.md | Manager | DONE | This document |
| Architecture design | Architecture Agent | DONE | 3 docs written |
| Domain schemas | Coder Agent | DONE | domain/schemas.py |
| Core patch (schemas) | Coder Agent | DONE | domain_context: object = None |
| Tier A extractors | Coder Agent | DONE | TierAExtractor complete |
| Engine patch | Coder Agent | DONE | audit_frame(domain_context=None) |
| Logger patch | Coder Agent | DONE | duck-typed serialization |
| Tier B extractors | Coder Agent | DONE | TierBExtractor complete |
| Analysis module | Coder Agent | DONE | DomainConditionedAnalyzer |
| Recommender | Coder Agent | DONE | 6 evidence-labeled rules |
| Domain explainer | Coder Agent | DONE | DomainAwareExplainer (wrapper) |
| Tests (new) | Coder Agent | DONE | 44 new tests; 159 total pass |
| Smoke test | PASSED | DONE | 159 passed, 5 skipped, 0 failed |
| Tester formal report | Tester Agent | IN PROGRESS | Dispatching |
| Experiments | Experiment Agent | IN PROGRESS | Dispatching |
| Review loop R1 | Reviewer + Defense | DONE | 2F+8M→all fixed |
| Review loop R2 | Reviewer + Defense | DONE | 1F+5M→all fixed |
| Review loop R3 | Reviewer | DONE | 0F+0M — READY |
| Minor fixes (m-7, m-A) | Manager | DONE | Rule 3 HEURISTIC, docstring |
| Final report | Manager | DONE | reports/PHASE2_FINAL_REPORT.md |
| LaTeX update | LaTeX Agent | DONE | paper/audittrack_domain_aware_report.tex (889 lines) |
