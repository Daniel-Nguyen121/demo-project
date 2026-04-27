# PLAN_DOMAIN_AWARE.md — Domain-Aware AuditTrack Sprint

**Date:** 2026-04-27
**Version:** v1.0
**Sprint manager:** Chief Manager (Claude)
**Target:** Add domain/environment-aware explanation layer to AuditTrack v7.2

---

## 0. Context

AuditTrack v7.2 is text-complete (8.12/10 text quality). Its current capabilities:
- Per-decision cost decomposition (IoU, appearance, CMC, OCM)
- Structurally faithful explanation (Tier 1/2 components)
- 11-category failure attribution (rule-based)
- Cross-tracker failure profile comparison

**What it cannot do yet:**
- Explain WHY a failure pattern changed from one environment/domain to another
- Diagnose that "ID switches increased because scene density doubled" or "appearance features collapsed due to low light"
- Recommend parameter adjustments conditioned on observed domain/environment conditions

---

## 1. Sprint Goal

Extend AuditTrack with a **Domain-Aware Audit Layer** that:
1. Extracts measurable domain/context features per frame and per sequence
2. Attaches domain context to every DecisionTrace and FailureAttribution record
3. Enables domain-stratified failure analysis (e.g., "what is the failure profile in high-density frames?")
4. Provides conservative, evidence-labeled parameter recommendations conditioned on domain signatures
5. Is implemented, tested, and LaTeX-documented

**NOT a goal:** Automatic domain adaptation, new SOTA tracker, or duplicate of GMOT_Bench.

---

## 2. Existing Foundation (Do Not Duplicate)

| Asset | Location | Status |
|-------|----------|--------|
| Domain shift theory | `theory/DOMAIN_SHIFT_COST_ANALYSIS.md` | Exists, 210 lines |
| Parameter-failure analysis | `theory/PARAMETER_TO_FAILURE_ANALYSIS.md` | Exists, 256 lines |
| Tracker capability analysis | `theory/TRACKER_CAPABILITY_ANALYSIS.md` | Exists, 249 lines |
| Theory synthesis | `theory/THEORY_EXPLANATION_SYNTHESIS.md` | Exists, 180 lines |
| Failure taxonomy | `theory/FAILURE_TAXONOMY_JUSTIFICATION.md` | Exists, 634 lines |
| Source code (core) | `src/audittrack/core/` | 7 files, 115 tests pass |
| Source code (adapters) | `src/audittrack/adapters/` | 7 adapters |
| Advanced experiment plan | `experiments/ADVANCED_EXPERIMENT_PLAN.md` | Blocks 1-10 |

---

## 3. Sprint Phases

### Phase 1: Research and Design (Current)
**Goal:** Assess existing foundation, survey literature, design features
**Agents:** Project Auditor, Literature Research, Theory, Feature Engineering
**Output:** Initial audit report + literature review + theory extension + feature catalog
**Gate:** Chief Manager reviews — go/no-go for Phase 2

### Phase 2: Architecture Design
**Agents:** Architecture Agent (domain layer integration)
**Output:** DOMAIN_AWARE_AUDIT_LAYER.md, DOMAIN_CONTEXT_SCHEMA.md
**Gate:** No-break-existing-code constraint verified

### Phase 3: Implementation
**Agents:** Coder Agent (implement domain/ module + schema extension + engine integration)
**Gate:** All existing 115 tests still pass + new domain tests pass

### Phase 4: Experiments
**Agents:** Experiment Agent (design + smoke tests on available data)
**Gate:** At least 3 domain conditions testable without GPU experiments

### Phase 5: Review-Revise Loop (min 3 rounds)
**Agents:** Attack Reviewer → Defense Agent → relevant revision agents
**Gate:** No fatal overclaim, no implementation regression, all limitations stated

### Phase 6: LaTeX Update
**Agents:** LaTeX Writer
**Output:** AUDITTRACK_FULL_LATEX_DOMAIN_AWARE.tex

---

## 4. Key Design Constraints

1. **Backward compatibility:** New domain layer must be optional — existing adapters work without it
2. **No overclaiming:** Domain features show correlation, not causality, unless intervention confirmed
3. **SORT-family only:** Non-SORT trackers are future work
4. **Conservative recommendations:** Every parameter recommendation must state evidence, confidence, risk, and whether it is theory-/experiment-/heuristic-based
5. **Distinct from GMOT_Bench:** This is a per-sequence diagnostic tool, not a benchmark protocol

---

## 5. Agent Team

| Agent | Prompt File | Output |
|-------|-------------|--------|
| Project Auditor | `prompts/domain_aware/AGENT_DA_PROJECT_AUDITOR.md` | `reports/DOMAIN_AWARE_INITIAL_AUDIT.md` |
| Literature Research | `prompts/domain_aware/AGENT_DA_LITERATURE_RESEARCH.md` | `research/DOMAIN_AWARE_LITERATURE_REVIEW.md` |
| Theory | `prompts/domain_aware/AGENT_DA_THEORY.md` | `theory/DOMAIN_AWARE_THEORY.md` |
| Feature Engineering | `prompts/domain_aware/AGENT_DA_FEATURE_ENGINEERING.md` | `method/DOMAIN_CONTEXT_FEATURES.md` |
| Architecture | `prompts/domain_aware/AGENT_DA_ARCHITECTURE.md` | `method/DOMAIN_AWARE_AUDIT_LAYER.md` |
| Coder | `prompts/domain_aware/AGENT_DA_CODER.md` | `src/audittrack/domain/` + `reports/DOMAIN_AWARE_IMPLEMENTATION_LOG.md` |
| Tester | `prompts/domain_aware/AGENT_DA_TESTER.md` | `reports/DOMAIN_AWARE_TEST_REPORT.md` |
| Experiment | `prompts/domain_aware/AGENT_DA_EXPERIMENT.md` | `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md` |
| Attack Reviewer | `prompts/domain_aware/AGENT_DA_ATTACK_REVIEWER.md` | `reviews/DOMAIN_AWARE_ATTACK_REVIEW.md` |
| Defense | `prompts/domain_aware/AGENT_DA_DEFENSE.md` | `reports/DOMAIN_AWARE_DEFENSE_AND_REVISION.md` |
| LaTeX Writer | `prompts/domain_aware/AGENT_DA_LATEX_WRITER.md` | `latex/AUDITTRACK_FULL_LATEX_DOMAIN_AWARE.tex` |
| Reproducibility | `prompts/domain_aware/AGENT_DA_REPRODUCIBILITY.md` | `reports/DOMAIN_AWARE_REPRODUCIBILITY_CHECK.md` |

---

## 6. Sprint Status Board

| Phase | Status | Notes |
|-------|--------|-------|
| Phase 1 (Research/Design) | ✅ COMPLETE | All 4 reports written — gate passed |
| Phase 2 (Architecture) | 🔄 READY | Awaiting dispatch |
| Phase 3 (Implementation) | ⏳ PENDING | Awaits Phase 2 gate |
| Phase 4 (Experiments) | ⏳ PENDING | Awaits Phase 3 gate |
| Phase 5 (Review Loop) | ⏳ PENDING | Min 3 rounds required |
| Phase 6 (LaTeX) | ⏳ PENDING | Awaits stable method |
