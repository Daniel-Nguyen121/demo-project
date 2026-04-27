# AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking

## Project Overview

AuditTrack is a lightweight, tracker-agnostic audit framework that wraps any SORT-family multi-object tracker to provide per-decision cost decomposition, automatic failure attribution, and runtime decision traces.

**Target venue:** WACV 2027 Applications Track
**Current status:** Experiment-ready (LaTeX v6, review score 8.2/10)
**Canonical location:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/`

---

## How to Navigate This Project

### Start Here (reading order)

| Order | File | Purpose |
|:-----:|------|---------|
| 1 | `GTA_VERSION_STATE.md` | Current version, status, locked contributions, scope |
| 2 | `writing/AUDITTRACK_POSITIONING_V2.md` | What AuditTrack is, what it is NOT, contributions |
| 3 | `method/AUDITTRACK_FRAMEWORK_DESIGN.md` | 3-layer architecture (abstraction → adapters → engine) |
| 4 | `method/TRACKER_ADAPTER_INTERFACE.md` | How each of 7 SORT-family trackers is wrapped |
| 5 | `latex/AUDITTRACK_FULL_LATEX_v6.tex` | The complete paper (current version) |
| 6 | `experiments/GTA_EXPERIMENT_PIPELINE.md` | 7 experiment blocks to run |

### If you want to understand...

| Topic | Read |
|-------|------|
| Why AuditTrack exists | `writing/AUDITTRACK_POSITIONING_V2.md` |
| The framework architecture | `method/AUDITTRACK_FRAMEWORK_DESIGN.md` |
| How adapters work per tracker | `method/TRACKER_ADAPTER_INTERFACE.md` |
| What audit outputs look like | `method/AUDIT_OUTPUT_SPEC.md` |
| The interface protocol | `method/AUDIT_ABSTRACTION_LAYER.md` |
| Cost weighting policy | `method/weighting/WEIGHTING_POLICY.md` |
| Weighting math | `method/weighting/WEIGHTING_FORMULAS.md` |
| Baseline fairness rules | `method/baseline/BASELINE_TUNING_PROTOCOL.md` |
| What experiments to run | `experiments/GTA_EXPERIMENT_PIPELINE.md` |
| How to implement the code | `IMPLEMENTATION_SPEC.md` (under `Audit-Track_source-code/`) |
| Literature foundation | `reports/GTA_LITERATURE_SYNTHESIS.md` |
| What is novel vs reused | `reports/GTA_NOVELTY_CLARIFICATION.md` |
| Why non-SORT trackers are excluded | `reports/NON_SORT_SCOPE_POLICY.md` |
| Theory behind failure analysis | `theory/THEORY_EXPLANATION_SYNTHESIS.md` |
| Review history | `reviews/round6/review.md` (latest) |

---

## Directory Structure

```
AuditTrack/
├── GTA_VERSION_STATE.md          # START HERE: version lock, status, scope
│
├── method/                        # Framework design (core technical content)
│   ├── AUDITTRACK_FRAMEWORK_DESIGN.md   # 3-layer architecture overview
│   ├── AUDIT_ABSTRACTION_LAYER.md       # Interface + schemas for tracker wrapping
│   ├── TRACKER_ADAPTER_INTERFACE.md     # Per-tracker adapter specs (7 trackers)
│   ├── AUDIT_OUTPUT_SPEC.md             # Output formats (JSONL, CSV, summary)
│   ├── baseline/                        # Baseline comparison policies
│   │   ├── BASELINE_TUNING_PROTOCOL.md      # Shared detector, published defaults
│   │   ├── BASELINE_INSTANCE_DEFINITION.md  # Exact config per tracker
│   │   ├── BASELINE_FAIRNESS_DECISION.md    # Final fairness answers
│   │   └── HYPERPARAMETER_SENSITIVITY_PLAN.md  # ±20% sweep plan
│   └── weighting/                       # Cost weighting policies
│       ├── WEIGHTING_POLICY.md              # Option B chosen (capability masking)
│       ├── WEIGHTING_FORMULAS.md            # Math: w_k^T = w_k·1[k∈S_T]/Z_T
│       └── WEIGHTING_DECISION_REPORT.md     # Why Option B, not A/C/D
│
├── experiments/                   # Experiment design (run before submission)
│   ├── GTA_EXPERIMENT_PIPELINE.md     # 7 experiment blocks, ~12 GPU-hours
│   ├── GTA_TABLE_SPEC.md             # 5 main + 3 supplementary tables
│   ├── GTA_FIGURE_PLAN.md            # 5 main + 4 supplementary figures
│   ├── GTA_XAI_EVAL.md               # Faithfulness, consistency, completeness
│   ├── GTA_FAILURE_ANALYSIS.md        # Density/occlusion/blur/shift analysis
│   ├── GTA_RUN_PLAN.md               # Day-by-day execution schedule
│   └── GTA_RESULT_INGESTION.md        # JSON→LaTeX pipeline for results
│
├── theory/                        # Semi-formal analysis
│   ├── PARAMETER_TO_FAILURE_ANALYSIS.md   # How τ_match, w_app, etc. affect failures
│   ├── DOMAIN_SHIFT_COST_ANALYSIS.md      # How fog/rain/density shift cost profiles
│   ├── TRACKER_CAPABILITY_ANALYSIS.md     # Failure fingerprints per tracker design
│   └── THEORY_EXPLANATION_SYNTHESIS.md    # How the 3 analyses connect + paper framing
│
├── research/                      # Literature surveys (~75 papers)
│   ├── GTA_RELATED_GENERALIZATION.md      # 13 papers: domain shift in MOT
│   ├── GTA_RELATED_EDGE_MOT.md            # 14 papers: edge/efficient MOT
│   ├── GTA_RELATED_XAI_TRACKING.md        # 13 papers: XAI for tracking
│   ├── GTA_RELATED_DISTILLATION_DEPLOYMENT.md  # 11 papers: compression/deployment
│   ├── GTA_RELATED_AUDIT_FAILURE.md       # 12 papers: failure analysis/auditing
│   └── GTA_RELATED_ASSOCIATION_UNCERTAINTY.md  # 12 papers: association/uncertainty
│
├── writing/                       # Narrative and positioning
│   ├── AUDITTRACK_POSITIONING_V2.md       # What AuditTrack IS/IS NOT, contributions
│   └── GTA_RELATED_WORK_BLUEPRINT.md      # 4-section structure for related work
│
├── latex/                         # LaTeX manuscript (WACV 2027 format)
│   ├── AUDITTRACK_FULL_LATEX_v6.tex       # CURRENT paper (~1300 lines, 85+ refs)
│   ├── GTA_SUBMISSION_READY_CHECKLIST.md  # Pre-submission checklist
│   └── sections/
│       └── related_work.tex               # Standalone related work section
│
├── deployment/                    # Edge deployment specs
│   ├── GTA_EDGE_PIPELINE.md           # TensorRT INT8 pipeline for Jetson Orin
│   └── GTA_BENCHMARK.md              # Benchmarking protocol (4 configs × 4 seqs)
│
├── supplementary/                 # Appendix planning
│   └── GTA_APPENDIX_PLAN.md          # 8 appendices (A-H) structure
│
├── reviews/                       # Review history (6 rounds)
│   ├── round1/combined_review.md      # Initial: 5.5/10 (tracker-centric)
│   ├── round2/combined_review.md      # After fixes: 7.0/10
│   ├── round3/research_review.md      # After literature: 7.8/10
│   ├── round4/full_paper_review.md    # After framework refactor: 7.07/10
│   ├── round5/review_r2.md           # After revision: 7.6/10
│   ├── round6/review.md              # After weighting/theory: 8.2/10 (LATEST)
│   ├── related_work_review.md         # Related work specific: 8.25/10
│   └── GTA_INDEPENDENCE_CHECK.md      # vs CSP: NONE, vs GMOT_Bench: NONE
│
├── reports/                       # Decision reports and logs
│   ├── AUDITTRACK_REFACTOR_AUDIT.md       # 47 contradictions found in old design
│   ├── AUDITTRACK_SCOPE_BOUNDARY.md       # Validated vs extension scope
│   ├── AUDITTRACK_LATEX_REFACTOR_LOG.md   # v3→v4 changelog
│   ├── GTA_LITERATURE_SYNTHESIS.md        # Cross-domain synthesis of 75 papers
│   ├── GTA_NOVELTY_CLARIFICATION.md       # Novel vs reused vs engineering
│   ├── GTA_METHOD_VALIDATION_REPORT.md    # Early method validation (historical)
│   ├── GTA_RELATED_WORK_LATEX_UPDATE_LOG.md  # Related work update details
│   ├── LATEX_WEIGHTING_TUNING_UPDATE_LOG.md  # Weighting integration details
│   ├── NON_SORT_SCOPE_POLICY.md           # Non-SORT trackers: future work only
│   ├── NON_SORT_ADAPTER_REQUIREMENTS.md   # What adapting MOTR etc. would take
│   ├── NON_SORT_EXTENSION_NOTE.md         # Extension feasibility note
│   ├── REFACTOR_COMPLETION.md             # Refactor sprint summary
│   ├── REORGANIZATION_LOG.md              # Directory cleanup log
│   ├── WEIGHTING_DECISION_REPORT.md       # → redirects to method/weighting/
│   ├── research_sprint_completion.md      # Research sprint summary
│   ├── validation_summary.md             # Early validation summary (historical)
│   └── wave1_recovery_report.md           # Initial file recovery (historical)
│
├── plans/                         # Sprint plans (historical)
│   ├── gta_plan.md                    # Original plan
│   ├── sprint_plan.md                 # Wave 1 plan
│   ├── wave2_plan.md                  # Wave 2 plan
│   ├── research_sprint_plan.md        # Research sprint plan
│   ├── related_work_sprint_plan.md    # Related work sprint plan
│   ├── refactor_sprint_plan.md        # Framework refactor plan
│   └── weighting_tuning_sprint_plan.md  # Weighting/tuning sprint plan
│
└── Audit-Track_source-code/       # Implementation code (future)
```

---

## Subfolder Purposes

| Folder | Purpose | When to use |
|--------|---------|-------------|
| `method/` | Core technical design of the framework | Read to understand how AuditTrack works |
| `method/baseline/` | Baseline tracker configurations and fairness rules | Read before running experiments |
| `method/weighting/` | Cost weight handling across different trackers | Read to understand cost decomposition math |
| `experiments/` | Experiment design, table/figure specs, run plans | Read to know what experiments to execute |
| `theory/` | Semi-formal analysis of parameters, domains, trackers | Read to understand failure analysis theory |
| `research/` | Literature surveys across 6 domains (~75 papers) | Read for background or to find references |
| `writing/` | Positioning and narrative guides | Read before writing or editing the paper |
| `latex/` | The actual paper manuscript | Edit when updating the paper |
| `deployment/` | Edge deployment pipeline and benchmarks | Read before Jetson experiments |
| `supplementary/` | Appendix structure | Read when writing supplementary material |
| `reviews/` | Review history across 6 rounds | Read to understand what was fixed and why |
| `reports/` | Decision records, synthesis, logs | Read to understand why decisions were made |
| `plans/` | Historical sprint plans | Reference only — shows project evolution |
| `Audit-Track_source-code/` | Implementation code | Write code here |

---

## Key Decisions (Locked)

| Decision | Choice | File |
|----------|--------|------|
| **Identity** | Tracker-agnostic framework, NOT a tracker | `writing/AUDITTRACK_POSITIONING_V2.md` |
| **Scope** | 7 SORT-family trackers only | `reports/NON_SORT_SCOPE_POLICY.md` |
| **Weighting** | Capability-aware masking + renormalization | `method/weighting/WEIGHTING_POLICY.md` |
| **Baselines** | Published defaults + shared YOLOX-X detector | `method/baseline/BASELINE_TUNING_PROTOCOL.md` |
| **Non-SORT** | Future work only, not validated | `reports/NON_SORT_SCOPE_POLICY.md` |
| **Faithfulness** | Structural (cost decomp) + empirical (failure attr) | `latex/AUDITTRACK_FULL_LATEX_v6.tex` Sec 3.5 |

## Contributions (Locked)

1. Tracker-agnostic audit abstraction for SORT-family MOT (7 trackers)
2. Structurally faithful cost decomposition (explanation IS the decision)
3. 11-category failure attribution taxonomy for association errors
4. Cross-tracker failure profile analysis

---

## What To Do Next

1. **Implement the framework** — follow `Audit-Track_source-code/` specs
2. **Run experiments** — follow `experiments/GTA_EXPERIMENT_PIPELINE.md` (~12 GPU-hours)
3. **Fill [TBD] placeholders** — follow `experiments/GTA_RESULT_INGESTION.md`
4. **Generate figures** — follow `experiments/GTA_FIGURE_PLAN.md`
5. **Final proofread** — check `latex/GTA_SUBMISSION_READY_CHECKLIST.md`
6. **Submit** — WACV 2027 (deadline ~Aug 2026)

---

## Related Projects (Independent)

| Project | Location | Venue |
|---------|----------|-------|
| CSP | `../CSP_and_GMOT_bench/CSP/` | CVPR 2027 |
| GMOT_Bench | `../CSP_and_GMOT_bench/GMOT_Bench/` | NeurIPS D&B 2026 |

Independence verified: NONE overlap between AuditTrack and either project.
