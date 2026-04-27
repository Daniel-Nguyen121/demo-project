# AuditTrack Next Action Plan
**Date:** 2026-04-25
**Status:** Implementation Sprint complete. Entering Advanced Research and Refactor Sprint.

---

## Immediate Priority: Advanced Research and Refactor Sprint

The implementation code is complete (Phases 0-8 done). The next unblocked work strengthens the
framework's theoretical grounding, enriches the explanation model, and prepares a stronger LaTeX
paper for WACV 2027.

---

## Sprint Overview: 12 Phases

### Phase 1: Research Sprint (Parallel — 7 Survey Files)

**Goal:** Cover SORT-family tracker evolution, plugin components, explanation literature, and
failure analysis literature from 2020–now.

| Survey File | Topic | Target Papers |
|-------------|-------|:-------------:|
| `research/SORT_FAMILY_SURVEY_2020_NOW.md` | All SORT-family trackers 2020–now | 30-40 |
| `research/PLUGIN_TAXONOMY_SURVEY.md` | Plugin components across SORT-family | 20-25 |
| `research/APPEARANCE_REID_SURVEY.md` | Appearance models, ReID for tracking | 15-20 |
| `research/MOTION_GEOMETRY_SURVEY.md` | Motion prediction, geometry, Kalman variants | 15-20 |
| `research/CONTEXT_TRANSFORMER_SURVEY.md` | Context-aware and transformer tracking | 15-20 |
| `research/MULTI_STAGE_TRACKING_SURVEY.md` | Multi-stage association strategies | 15-20 |
| `research/FAILURE_TAXONOMY_LITERATURE.md` | Failure taxonomy in MOT/visual tracking | 15-20 |

### Phase 2: Plugin Taxonomy Design

**Output:** `method/PLUGIN_TAXONOMY_DESIGN.md`

Define 10 plugin categories:
1. Appearance/ReID (embedding-based)
2. Motion/geometry (velocity, prediction)
3. Context-aware (scene, crowd)
4. Multi-stage association (cascades)
5. Camera motion compensation (CMC/ECC)
6. Confidence filtering (two-stage detection gating)
7. Lifecycle management (birth/death heuristics)
8. Re-identification (re-entry after occlusion)
9. Observation-centric correction (OC-SORT style)
10. Learned association (end-to-end cost functions)

For each: explanation support level (native / stage-aware / proxy / surrogate).

### Phase 3: Explanation Hierarchy Redesign

**Output:** `method/EXPLANATION_HIERARCHY.md`

6-mode explanation hierarchy:
1. **Direct cost decomposition** — native components, structurally faithful
2. **Feature contribution** — per-feature gradient-style importance within appearance cost
3. **Stage-aware decomposition** — cost by assignment stage (high/low confidence, cascade)
4. **Plugin-score attribution** — raw plugin module scores before normalization
5. **Proxy explanation** — learned approximation when native cost is opaque
6. **Surrogate behavioral attribution** — decision tree/LIME-style post-hoc

Priority: 1 > 2 > 3 > 4 > 5 > 6 (use highest-fidelity mode available).

### Phase 4: Weighting Policy v2

**Output:** `method/weighting/WEIGHTING_POLICY_V2.md`

Extend current capability-aware masking to include explanation quality tiers:
- Tier 1 (native): w_k^T = w_k · 1[k∈S_T] / Z_T  (current policy)
- Tier 2 (stage-aware): per-stage weighting for multi-stage trackers
- Tier 3 (proxy): downweighted proxy contributions flagged in audit log
- Tier 4 (surrogate): behavioral attribution, flagged as post-hoc in audit log

Weighting priority: native → stage-aware → capability → plugin → proxy → surrogate

### Phase 5: Future Tracker Adaptation Framework

**Output:** `method/ADAPTER_CAPABILITY_REGISTRY.md`

Define:
- Capability declaration schema for adapters (JSON/YAML)
- Feature registry: maps tracker name → available cost components → explanation tier
- Adaptation guide for non-SORT trackers (Tier 3: fundamental redesign)
- Required interface for each explanation tier

### Phase 6: Failure Taxonomy Justification

**Output:** `theory/FAILURE_TAXONOMY_JUSTIFICATION.md`

For each of the 11 failure categories, provide:
- Formal definition
- Literature evidence (at least 2-3 citations per category)
- Distinguishing features from adjacent categories
- Multi-label attribution rationale (a frame can have multiple causes)
- AUROC validation targets (≥0.7 for each cause)

### Phase 7: Expanded Experiment Design

**Output:** `experiments/ADVANCED_EXPERIMENT_PLAN.md`

5 experiment blocks:

| Block | Name | GPU-hours | Key Metric |
|:-----:|------|:---------:|------------|
| 1 | Cross-tracker failure profiles | ~6h | Failure rate per category per tracker |
| 2 | Plugin-aware cost analysis | ~2h | Cost contribution by plugin type |
| 3 | Stage-aware decomposition | ~2h | Stage contribution breakdown |
| 4 | Domain-aware failure shift | ~2h | Cost profile shift under fog/density/blur |
| 5 | Parameter sensitivity | ~2h | AUROC vs threshold sweep |

### Phase 8: LaTeX Manuscript Update

**Output:** Updated `latex/AUDITTRACK_FULL_LATEX_v7.tex`

Sections to update:
- Abstract: add plugin-aware, stage-aware framing
- Introduction: motivation for explanation hierarchy
- Method Section 3.3: plugin taxonomy + 6 explanation modes
- Method Section 3.4: weighting policy v2
- Method Section 3.5: faithfulness (add proxy/surrogate tiers)
- Experiments: add 2 new blocks (plugin-aware, stage-aware)
- Related Work: add SORT-family survey citations (new papers from 2020-now)
- Appendix: adapter capability registry, failure taxonomy justification

### Phase 9: Review Loop

**Output:** Review files under `reviews/round7/`, `reviews/round8/`, `reviews/round9/`

- Minimum 3 full review rounds
- 7-reviewer panel (methods, experiments, XAI, MOT domain, deployment, writing, rebuttal)
- Convergence target: ≥7.5/10 overall
- No round ends without addressing all "fatal" issues

### Final Phase: Summary Reports

**Output:**
- `reports/AUDITTRACK_ADVANCED_REFACTOR_SUMMARY.md`
- `reports/REMAINING_RISKS.md`
- `reports/NEXT_IMPLEMENTATION_ACTIONS.md`

---

## Execution Order

```
Phase 1 (Research, 7 surveys) ──── parallel
        │
        ▼
Phase 2 (Plugin Taxonomy) ───────── can start after Phase 1
Phase 3 (Explanation Hierarchy) ─── can start after Phase 2
Phase 4 (Weighting Policy v2) ───── can start after Phase 3
Phase 5 (Adapter Registry) ──────── can start after Phase 2
Phase 6 (Failure Taxonomy) ──────── can start after Phase 1
Phase 7 (Experiment Design) ──────── can start after Phase 2
        │
        ▼
Phase 8 (LaTeX v7) ──────────────── needs 2-7 complete
        │
        ▼
Phase 9 (Review Loop, ≥3 rounds) ── needs Phase 8
        │
        ▼
Final Reports
```

Phases 2, 5, 6, 7 can run in parallel after Phase 1.
Phase 3 needs Phase 2; Phase 4 needs Phase 3.

---

## What Is NOT Changing

The following are locked and must NOT be modified:

| Item | Locked Value |
|------|-------------|
| Framework identity | Tracker-agnostic audit framework, NOT a tracker |
| Scope | 7 SORT-family trackers only |
| Core weighting | Option B: capability-aware masking + renormalization |
| 11-category failure taxonomy | The categories themselves are locked; justification is added |
| Independence from CSP/GMOT_Bench | Zero overlap enforced |
| Venue | WACV 2027 Applications Track |

---

## Success Criteria

| Phase | Success Signal |
|:-----:|----------------|
| 1 | 7 survey files written, ≥100 total papers covered |
| 2 | Plugin taxonomy covers all 7 SORT-family trackers |
| 3 | Explanation hierarchy has clear tier criteria |
| 4 | Weighting policy v2 handles all 4 tiers consistently |
| 5 | Adapter registry covers SORT-family + 3 non-SORT examples |
| 6 | Every failure category has ≥2 literature citations |
| 7 | 5 experiment blocks fully specified with expected outputs |
| 8 | LaTeX v7 has no `[TBD]` in method section; only in results |
| 9 | Review score ≥7.5/10 after 3 rounds |
