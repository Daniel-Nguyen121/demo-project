# AuditTrack Version State

## Version: v7 (TEXT-COMPLETE, EXPERIMENT-BLOCKED)
## Status: ADVANCED RESEARCH SPRINT COMPLETE — AWAITING EXPERIMENTS
## Lock Date: 2026-04-25
## Identity: Tracker-Agnostic Audit Framework (NOT a tracker)

---

## Current Artifacts

| Category | Key File | Version |
|----------|----------|:-------:|
| LaTeX paper | latex/AUDITTRACK_FULL_LATEX_v7.2.tex | **v7.2** (text-complete) |
| Framework design | method/AUDITTRACK_FRAMEWORK_DESIGN.md | v1 |
| Abstraction layer | method/AUDIT_ABSTRACTION_LAYER.md | v1 |
| Adapter interface | method/TRACKER_ADAPTER_INTERFACE.md | v1 |
| Audit outputs | method/AUDIT_OUTPUT_SPEC.md | v1 |
| Weighting policy | method/weighting/WEIGHTING_POLICY.md | v1 |
| Weighting formulas | method/weighting/WEIGHTING_FORMULAS.md | v1 |
| Positioning | writing/AUDITTRACK_POSITIONING_V2.md | v2 |
| Implementation spec | Audit-Track_source-code/IMPLEMENTATION_SPEC.md | v1 |
| Experiment pipeline | experiments/GTA_EXPERIMENT_PIPELINE.md | v1 (refactored) |
| Baseline protocol | method/baseline/BASELINE_TUNING_PROTOCOL.md | v1 |
| Related Work LaTeX | latex/sections/related_work.tex | v1 (8.25/10) |
| Source code | Audit-Track_source-code/src/ | v1 (115 tests passing) |
| Research surveys | research/ directory (7 surveys) | v1 complete |
| Plugin taxonomy | method/PLUGIN_TAXONOMY_DESIGN.md | v1 complete |
| Explanation hierarchy | method/EXPLANATION_HIERARCHY.md | v1 complete |
| Weighting policy v2 | method/weighting/WEIGHTING_POLICY_V2.md | v1 complete |
| Adapter registry | method/ADAPTER_CAPABILITY_REGISTRY.md | v1 complete |
| Failure taxonomy theory | theory/FAILURE_TAXONOMY_JUSTIFICATION.md | v1 complete |
| Advanced experiment plan | experiments/ADVANCED_EXPERIMENT_PLAN.md | v1 complete (52 A100-hours, Blocks 1-10) |

## Review Record

| Round | Score | Key Change |
|:-----:|:-----:|------------|
| v1 (tracker) | 5.5 | Initial tracker-centric |
| v2 (tracker+fixes) | 7.0 | XAI + case study |
| v3 (+research) | 7.8 | 85 references integrated |
| v4 (framework refactor) | 7.07 | Full rewrite as framework |
| v5 (polished) | 7.6 | Trimmed RW, faithfulness distinction |
| v6 (weighting+theory) | 8.2 | Capability-aware weighting, theory analysis |
| v7.0 (plugin+hierarchy) | 5.97 | 8 reviewers, Round 7 |
| v7.1 (IC fixes) | 6.85 | IC error fixes |
| v7.2 (text-complete) | **7.46** | Final text quality ceiling |

## Open Issues from v7.2 Review

1. **EXP-BLOCKER**: All result tables are TBD — requires 52 A100-hours GPU experiments
2. **REPR-1**: YOLOX-X detector spec (checkpoint, resolution, NMS) not in paper
3. **REPR-2**: ByteTrack/BoT-SORT hook mechanism not disclosed in paper
4. **SYS-1**: get_cost_matrix() return type ambiguity (CostMatrix vs. List[CostMatrix])
5. **SYS-2**: Deep OC-SORT direct attribute access claim unverifiable
6. **PAGE**: Page budget marginal — Section 3.4 should move to appendix before submission

## Independence

| Pair | Overlap |
|------|:-------:|
| AuditTrack ↔ CSP | NONE |
| AuditTrack ↔ GMOT_Bench | NONE |

## Contributions (LOCKED — framework-oriented)
1. Tracker-agnostic audit abstraction for SORT-family MOT (7 trackers)
2. Structurally faithful cost decomposition (explanation IS the decision)
3. 11-category failure attribution taxonomy for association errors
4. Cross-tracker failure profile analysis

## Validated Scope
SORT, DeepSORT, OC-SORT, ByteTrack, BoT-SORT, StrongSORT, Deep OC-SORT

## Prohibited Operations
- NO editing LaTeX or method files before experiment results
- NO changing contributions or scope
- NO importing CSP or GMOT_Bench contributions
- NO claiming AuditTrack is a "new tracker"

## Compute Requirements
- ~52 A100-hours (Blocks 1-10) + ~5 Jetson Orin hours
- Target: WACV 2027 Applications Track
- Estimated acceptance: 45-55%
