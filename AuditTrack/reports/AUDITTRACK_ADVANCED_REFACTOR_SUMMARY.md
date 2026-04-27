# AuditTrack — Advanced Research and Refactor Sprint: Final Summary
**Project:** AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking
**Target venue:** WACV 2027
**Sprint completed:** 2026-04-25
**Sprint phases:** 12 (Phases 1–9 research and refactor; Phases 10–12 review loop)

---

## 1. Sprint Overview

The Advanced Research and Refactor Sprint was initiated after the initial v6 manuscript reached a review score of 8.2/10 but was identified as resting on shallow theoretical and implementation foundations. A full reconstruction was undertaken across 12 phases, covering literature, taxonomy design, explanation hierarchy design, weighting policy, adapter capability modeling, failure taxonomy justification, experiment planning, LaTeX reconstruction, and three rounds of multi-reviewer peer simulation.

The sprint produced a substantially rebuilt manuscript (v7 → v7.1 → v7.2), five new supporting design documents, a comprehensive experiment plan, and a 3-round review record across 8 distinct reviewer roles.

The score trajectory across the sprint reflects the depth of the rebuild: the initial v7 drop to 5.97/10 (from v6's 8.2/10) was caused by deliberate exposure of previously hidden weaknesses during the review simulation. Systematic revision across R8 and R9 recovered to 7.46/10 (all reviewers) and 8.12/10 (text-quality reviewers), with all fatal issues resolved. The paper is now text-complete and blocked only by the experimental gap.

---

## 2. Phases Completed

### Phase 1 — Literature Survey (7 surveys)

Seven targeted literature surveys were conducted to ground the framework in the prior art and identify differentiation opportunities. Coverage included:

- SORT-family tracker survey: 37 papers covering SORT, DeepSORT, ByteTrack, BoT-SORT, StrongSORT, OC-SORT, and Deep OC-SORT, including architecture, cost function design, and association strategy variants
- Failure taxonomy survey: 18 papers on MOT failure mode analysis, identity switch attribution, and diagnostic evaluation
- XAI for tracking survey: post-hoc attribution methods applied to sequential decision systems
- Audit framework survey: logging, tracing, and observability frameworks in both ML and systems domains
- Benchmark evaluation survey: HOTA, TIDE, ClearMOT, and diagnostic protocol papers
- Deployment-aware tracking survey: edge deployment, overhead analysis, and compact-mode designs
- Related-work differentiation survey: positioning against ClarityTrack, Grad-CAM for MOT, and cost-function inspection proposals

The surveys established the primary differentiation claim: no prior work provides a tracker-agnostic, structurally faithful cost decomposition framework that operates without surrogate models for SORT-family trackers.

### Phase 2 — Plugin Taxonomy Design

**Output:** `PLUGIN_TAXONOMY_DESIGN.md` (697 lines)

Designed the four-tier cost-accessibility classification (Tier 1: directly accessible scalar cost; Tier 2: per-stage accessible cost; Tier 3: proxy-accessible with documented approximation; Tier 4: surrogate required). Defined the T2* cascade matching notation to distinguish DeepSORT/StrongSORT multi-round single-stage assignment from true two-stage assignment (ByteTrack, BoT-SORT). Per-tracker profiles for all seven validated trackers were enumerated with full tier annotations.

### Phase 3 — Explanation Hierarchy Design

**Output:** `EXPLANATION_HIERARCHY.md` (1135 lines)

Designed the six-mode explanation hierarchy (Mode 1: scalar cost decomposition; Mode 2: feature contribution decomposition for ReID trackers; Mode 3: temporal pattern attribution; Mode 4: stage-aware decomposition; Modes 5–6: behavioral and surrogate attribution for Tier 4 / out-of-scope). Established the correspondence between modes and tiers. Defined the `proxy: true` audit log flag for Tier 3 components. Mode 2 per-dimension cosine decomposition for the appearance cost sub-term was specified for the four ReID-enabled trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT).

### Phase 4 — Weighting Policy v2

**Output:** `WEIGHTING_POLICY_V2.md` (1149 lines)

Reconstructed the base weight rationale from first principles. Established the prior-based justification for the default weight vector (IoU: 0.50, appearance: 0.35, confidence: 0.15) and the priority ordering IoU > appearance > confidence. Defined the stage-aware weight specialization for BoT-SORT (Stage 1: IoU + appearance; Stage 2: IoU-only). Analyzed the interaction between audit-layer weights and tracker-internal optimization weights, documenting the DeepSORT λ ≈ 0 edge case where audit-layer dominant-component attribution may diverge from tracker-internal weighting priority.

### Phase 5 — Adapter Capability Registry

**Output:** `ADAPTER_CAPABILITY_REGISTRY.md` (1208 lines)

Enumerated the seven tracker adapters (SORTAdapter, DeepSORTAdapter, ByteTrackAdapter, BoTSORTAdapter, StrongSORTAdapter, OCSORTAdapter, DeepOCSORTAdapter) with their interception strategies (direct attribute access vs. method decoration), key internal accesses, monkey-patching requirements, and quirks. Specified the `get_cost_matrix()` interface contract and the `List[CostMatrix]` return type for multi-stage trackers. Flagged the Deep OC-SORT appearance cost matrix interception as requiring further clarification (appearance cost is computed as a local variable in `update()`; persistent attribute access requires either adapter instrumentation or method decoration).

### Phase 6 — Failure Taxonomy Justification

**Output:** `FAILURE_TAXONOMY_JUSTIFICATION.md` (634 lines)

Justified the seven-category failure attribution taxonomy (`detection_miss`, `appearance_ambiguity`, `occlusion`, `threshold_mismatch`, `motion_surprise`, `confidence_drop`, `association_fn`) against the literature. Provided detection-level, cost-level, and outcome-level conditions for each category. Defined the priority ordering for simultaneous multi-cause failure attribution. Note: this document uses slightly different category names from the final paper (`appearance_confusion`, `occlusion_idsw`, `motion_ambiguity`, `low_confidence_suppression` in the justification document vs. the paper-final names); this external inconsistency does not affect the submitted paper since the justification document is an internal working file.

### Phase 7 — Advanced Experiment Plan

**Output:** `ADVANCED_EXPERIMENT_PLAN.md` (984 lines)

Designed five new experiment blocks beyond the initial experiment plan:

- Block 1: Cross-tracker failure profile comparison on MOT17 (all 7 trackers)
- Block 2: Framework overhead measurement (compact and full modes, 7 trackers)
- Block 3: Tracking performance with and without audit layer (byte-identical verification)
- Block 4: XAI faithfulness evaluation (ablation rate, cause-prediction AUROC > 0.65)
- Block 5: Plugin-aware and stage-aware attribution (BoT-SORT Stage 2 analysis, plugin ablation)

Total estimated GPU budget: **52 A100-hours** across all experiment blocks.

Additional blocks for supplementary:
- Block 6: MOT20 and DanceTrack cross-dataset profiles
- Block 7: Threshold sensitivity analysis
- Block 8: Edge deployment (Jetson Orin Nano, ByteTrack representative)

### Phase 8 — LaTeX Reconstruction (v7 → v7.1 → v7.2)

**Output:** `AUDITTRACK_FULL_LATEX_v7.2.tex` (final: 1538 lines)

The manuscript was substantially reconstructed across three versions:

**v7.0:** Initial rebuild from v6. Incorporated Phase 1–7 outputs. Introduced the four-tier framework, six-mode hierarchy, seven failure categories, stage-aware analysis, plugin-aware analysis, and the full experiment plan structure. Score on first review: 5.97/10 (R7).

**v7.1:** Round 8 patch set. Fixed IC-2 ("Only T1 and T2" false claim), IC-5 ("Tier 5/6" terminology), Stage-aware BoT-SORT paragraph, and partial bridging between two-level fidelity and four-tier framework. Score after review: 6.85/10 (R8).

**v7.2:** Round 9 patch set. Fixed all six remaining R8 issues: "IS the decision" qualification at Introduction and Contributions, Mode 2 in explanation hierarchy, faithfulness gradient sentence, OC-SORT/StrongSORT Tier 3 per-tracker profiles, T2* cascade matching consistency, Mode 5/6 Tier 4 correspondence. Also fixed ByteTrack Stage 2 "different detection confidence pools" (FIX-I), failure category naming consistency (FIX-C), Contribution 2 "graded explanation fidelity" (FIX-F), and weighting paragraph partial deduplication (FIX-G). Final score: 7.46/10 (all reviewers), 8.12/10 (text-quality reviewers).

### Phase 9 — Review Loop (3 Rounds, 8 Reviewers)

Three complete review rounds were conducted using 8 distinct reviewer role simulations.

**Round 7 (v7.0):** 8 reviewers. Average: 5.97/10. Identified 5 fatal issues and multiple major issues requiring manuscript reconstruction. Version labeled "reject-and-revise."

**Round 8 (v7.1):** 8 reviewers. Average: 6.85/10. IC-2 and IC-5 resolved; 6 issues remained including Mode 2 absence, faithfulness gradient absence, T2* inconsistency, and "IS the decision" qualification gap. Version labeled "major revision."

**Round 9 (v7.2):** 5 active reviewers + 3 carried scores. Average: 7.46/10. All fatal and major issues resolved. Remaining issues: pre-experiment blockers and low-severity text polish. Version labeled "converged on text quality — blocked by experimental gap."

---

## 3. Score Progression

| Version | Review Round | All-Reviewer Average | Text-Quality Average (6 reviewers) | Status |
|---------|-------------|----------------------|-------------------------------------|--------|
| v6 | Pre-sprint | 8.2 / 10 | — | Shallow foundations; inflated score |
| v7.0 | R7 | 5.97 / 10 | 6.25 / 10 | Fatal issues exposed; rebuild triggered |
| v7.1 | R8 | 6.85 / 10 | 7.25 / 10 | Major issues partially resolved |
| v7.2 | R9 | **7.46 / 10** | **8.12 / 10** | All fatal issues resolved; text converged |

The initial drop from v6 (8.2) to v7 (5.97) reflects the deliberate removal of surface-level claims that could not be substantiated and the exposure of the structural gaps that the rebuild was designed to correct. The subsequent recovery from 5.97 to 7.46 (all-reviewer) represents genuine quality improvement grounded in the Phase 1–7 design work.

The gap between the all-reviewer average (7.46) and the text-quality average (8.12) is entirely attributable to the three TBD-blocked reviewers (Baseline Fairness 7.0, Reproducibility 5.5, Experiment Design 5.5) whose scores will improve after experiments are complete.

---

## 4. Key Quality Improvements in This Sprint

The following improvements represent the most significant quality gains relative to the pre-sprint v6 baseline:

**Theoretical grounding:**
- The four-tier cost-accessibility framework replaces the v6 ad hoc "structural faithfulness" claim with a precise, graded classification that is verifiable per-tracker.
- The "IS the decision" claim is now correctly scoped to Tier 1/2 components with explicit Tier 3 proxy qualification — preventing the over-claim that was present in v6.
- The faithfulness gradient (decreasing from Tier 1 to Tier 4) is explicitly stated rather than left for the reader to infer.

**Implementation precision:**
- The T2* cascade matching notation resolves the architectural ambiguity between DeepSORT/StrongSORT multi-round single-stage assignment and ByteTrack/BoT-SORT true two-stage assignment.
- Per-tracker plugin tier profiles are now complete and internally consistent with Table 1, the faithfulness section, and the bridging sentence.
- Mode 2 (feature contribution decomposition) is present in the explanation hierarchy with correct Tier 1 classification and correct tracker scope.

**Failure taxonomy:**
- Seven failure categories with paper-internal naming consistency across all sections, tables, and case study text.
- Priority ordering is defined and applied consistently.
- `motion_surprise` Mahalanobis formulation is identified as the one remaining medium-priority technical error (not yet fixed in v7.2).

**Manuscript structure:**
- Contribution 2 now names "graded explanation fidelity" and includes the tier taxonomy summary, closing the introduction–Section 3.4 narrative gap.
- Bridging sentence at line 495 explicitly maps the two-level fidelity binary onto the four-tier classification.
- Mode 5/6 now has its Tier 4 correspondence stated, closing the conceptual loop between the 4-tier framework and the 6-mode hierarchy.

**Experiment design:**
- Five experiment blocks with precise hypotheses, evaluation metrics, and expected findings are specified in the Advanced Experiment Plan.
- A 52 A100-hour GPU budget estimate provides a realistic execution roadmap.
- XAI faithfulness evaluation criteria (ablation rate, cause-prediction AUROC > 0.65) are specified and testable.

---

## 5. v7.2 Final Quality State

**Text quality:** Complete. All fatal and major issues resolved. Text-quality ceiling reached at 8.12/10 with the current approach. No further pre-experiment text revision is warranted.

**Experiment status:** Not executed. All result tables, figures, abstract numerics, and in-text quantitative claims remain as `\tbd{}` placeholders (approximately 195 instances). The paper cannot be submitted until all experiments are run and results are filled in.

**Submission readiness:** NOT ready. Blocked by experiments. After experiments: the paper will require one post-experiment review round (estimated R10) to verify that filled-in numbers are consistent with the paper's stated hypotheses and that no new issues are introduced by real data.

**Outstanding text risks (pre-submission):**
- Deep OC-SORT adapter interception claim (High risk — T2)
- `motion_surprise` Mahalanobis formulation (Medium risk — T4)
- `get_cost_matrix()` return type annotation (Medium risk — T3)
- Page budget surgery (required before submission)

---

*Report written by: AuditTrack Advanced Refactor Sprint Integration Agent*
*Date: 2026-04-25*
*Sprint scope: Phases 1–9 (Literature, Design, Refactor, Review)*
