# CLAUDE.md — AuditTrack Project

This file specializes the parent workspace policy for the AuditTrack project.

## Project identity
AuditTrack is a tracker-agnostic audit framework validated primarily on SORT-family trackers.

## Core contribution
- audit abstraction layer
- tracker adapters
- cost decomposition
- decision trace logging
- failure attribution
- optional deployment-aware observability

## Non-claims
- not a new benchmark
- not a new top-tier tracking algorithm
- not a universal framework for all trackers without adapters
- not a replacement for CSP or GMOT_Bench

## Mandatory workflow
- plan before action
- file-first outputs
- report after every agent
- tests before broad experiments
- docs must track real code
- LaTeX must be updated after real implementation and experiments

## Scope
Primary:
- SORT-family trackers

Optional extension:
- non-SORT-family trackers only through future adapters

## Dataset policy
- use only legally accessible datasets
- do not bypass login or terms
- if acquisition requires manual step, generate a clear setup guide

---

## Phase 2 Status (Domain-Aware Sprint)

**Sprint file:** `PHASE2_PLAN.md` | **Rules:** `RULE.md`

### Implemented modules
| Module | Path | Status |
|--------|------|--------|
| schemas | `src/audittrack/core/schemas.py` | FULLY IMPLEMENTED (no domain fields yet) |
| base ABC | `src/audittrack/core/base.py` | FULLY IMPLEMENTED |
| cost engine | `src/audittrack/core/cost.py` | FULLY IMPLEMENTED |
| failure attributor | `src/audittrack/core/failure.py` | FULLY IMPLEMENTED |
| explainer | `src/audittrack/core/explain.py` | FULLY IMPLEMENTED |
| logger | `src/audittrack/core/logger.py` | FULLY IMPLEMENTED |
| engine | `src/audittrack/engine.py` | FULLY IMPLEMENTED |
| adapters (7) | `src/audittrack/adapters/` | FULLY IMPLEMENTED |
| utils | `src/audittrack/utils/` | FULLY IMPLEMENTED |
| analysis | `src/audittrack/analysis/` | FULLY IMPLEMENTED |
| io | `src/audittrack/io/` | FULLY IMPLEMENTED |
| profiling | `src/audittrack/profiling/` | FULLY IMPLEMENTED |

### Missing modules (to be built in Phase 2)
| Module | Path | Status |
|--------|------|--------|
| domain schemas | `src/audittrack/domain/schemas.py` | MISSING |
| domain extractors | `src/audittrack/domain/extractors.py` | MISSING |
| domain analysis | `src/audittrack/domain/analysis.py` | MISSING |
| parameter recommender | `src/audittrack/domain/recommend.py` | MISSING |
| domain explainer | `src/audittrack/domain/explainer.py` | MISSING |
| domain_context field | `DecisionTrace.domain_context` | MISSING |
| domain_context field | `FailureRecord.domain_context` | MISSING |

### Agent status
| Agent | Output | Status |
|-------|--------|--------|
| Project Auditor | `reports/DOMAIN_AWARE_INITIAL_AUDIT.md` | COMPLETE |
| Literature Research | `research/DOMAIN_AWARE_LITERATURE_REVIEW.md` | COMPLETE |
| Theory | `theory/DOMAIN_AWARE_THEORY.md` | COMPLETE |
| Feature Engineering | `method/DOMAIN_CONTEXT_FEATURES.md` | COMPLETE |
| Architecture | `method/DOMAIN_AWARE_AUDIT_LAYER.md` | IN PROGRESS |
| Coder | `src/audittrack/domain/` | PENDING |
| Tester | `reports/DOMAIN_AWARE_TEST_REPORT.md` | COMPLETE |
| Experiment | `experiments/DOMAIN_AWARE_EXPERIMENT_PLAN.md` | COMPLETE |
| Reviewer (3 rounds) | `reviews/DOMAIN_AWARE_ATTACK_REVIEW_R{1,2,3}.md` | COMPLETE |
| Defense (2 rounds) | `reports/DOMAIN_AWARE_DEFENSE_R{1,2}.md` | COMPLETE |
| LaTeX | `paper/audittrack_domain_aware_report.tex` | COMPLETE |

### Test baseline
- Existing: **115 passed, 5 skipped** (confirmed 2026-04-27)
- New tests required: `test_domain_schemas.py`, `test_extractors.py`, `test_domain_integration.py`

### Experiment status
- Smoke test: NOT YET RUN (awaiting implementation)
- BDD100K download: NOT YET ACQUIRED (setup guide needed)
- MOT17 synthetic: AVAILABLE for smoke test
