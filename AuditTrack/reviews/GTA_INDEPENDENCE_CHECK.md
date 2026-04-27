# GTA_Track Independence Check

**Document type:** Independence audit of paper_draft_v1.md against CSP and GMOT_Bench
**Date:** 2026-04-21
**Audited file:** `/mnt/disk2/home/tungnd/GTA_Track_idea/GTA_Track_bad-results/GTA_Track/writing/paper_draft_v1.md`

---

## 1. Audit vs CSP (v4, EXPERIMENT-READY)

CSP's locked contributions:
1. Compositional shift hypothesis for MOT
2. CSP method (per-axis low-rank prompts, additive composition)
3. Observation 1 (composition error bound via column-space overlap)
4. Empirical validation on GMOT-Bench protocol

### Check: Compositional adaptation

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "compositional adaptation" | NO | PASS |
| "compositional shift" | NO | PASS |
| "compositional" (any context) | NO | PASS |
| "domain adaptation" (as contribution) | NO | PASS |
| "test-time adaptation" | NO | PASS |

**Result:** No compositional adaptation language appears anywhere in the draft.

### Check: Per-axis prompts

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "per-axis prompt" | NO | PASS |
| "low-rank prompt" | NO | PASS |
| "LoRA" | NO | PASS |
| "prompt tuning" | NO | PASS |
| "axis-specific" | NO | PASS |

**Result:** No per-axis prompt language appears anywhere in the draft.

### Check: Composition theory

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "composition theory" | NO | PASS |
| "column-space overlap" | NO | PASS |
| "error bound" (theoretical) | NO | PASS |
| "generalization bound" | NO | PASS |

**Result:** No composition theory language appears anywhere in the draft.

### Check: "Following [GMOT-Bench]" formulation

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "Following [GMOT-Bench]" | NO | PASS |
| "GMOT-Bench protocol" | NO | PASS |
| "GMOT-Bench" (any context) | NO | PASS |
| "generic multi-object tracking" (as protocol) | NO | PASS |

**Result:** The draft does not reference GMOT-Bench at all. AuditTrack uses standard MOT benchmarks (MOT17, MOT20, DanceTrack, BDD100K) and does not adopt the GMOT-Bench evaluation protocol.

### CSP Overlap Verdict: **NONE**

The paper draft contains zero overlap with CSP's contributions. AuditTrack does not claim any form of domain adaptation, compositional methods, prompt tuning, or theoretical bounds. The paper is a systems/XAI paper, while CSP is a methods/theory paper. These are on entirely different contribution axes.

---

## 2. Audit vs GMOT_Bench (v4, EXPERIMENT-READY)

GMOT_Bench's locked contributions:
1. P(X,Y|C,E,D) three-axis generalization formulation
2. 8-condition factorial evaluation protocol with confound transparency
3. Per-axis diagnostic metrics (delta_k, iota interactions, robustness profiles)
4. Multi-tracker diagnostic findings
5. Benchmark toolkit release

### Check: 8-way factorial protocol

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "factorial protocol" | NO | PASS |
| "8-condition" | NO | PASS |
| "factorial evaluation" | NO | PASS |
| "confound transparency" | NO | PASS |

**Result:** No factorial protocol language appears. AuditTrack uses standard per-dataset evaluation, not factorial experimental design.

### Check: P(X,Y|C,E,D) formulation

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "P(X,Y|C,E,D)" | NO | PASS |
| "three-axis generalization" | NO | PASS |
| "category, environment, density" (as formal axes) | NO | PASS |
| Probabilistic generalization formulation | NO | PASS |

**Result:** The P(X,Y|C,E,D) formulation does not appear in any form -- not as a contribution, not as related work, and not as background. AuditTrack's formulation is the cost decomposition equation C = w_iou * C_iou + w_app * C_app + w_conf * C_conf, which is an entirely different mathematical object.

### Check: Per-axis diagnostic metrics

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "delta_k" (per-axis delta) | NO | PASS |
| "delta_C, delta_E, delta_D" | NO | PASS |
| "iota interactions" | NO | PASS |
| "interaction terms" | NO | PASS |
| "robustness profiles" | NO | PASS |

**Result:** No per-axis diagnostic metrics appear. AuditTrack's metrics are: ablation rate, explanation consistency, completeness, and failure-prediction AUROC -- all specific to XAI evaluation, not generalization diagnostics.

### Check: Interaction terms

| Term | Present in paper_draft_v1.md? | Status |
|------|:-----------------------------:|--------|
| "interaction effect" | NO | PASS |
| "two-way interaction" | NO | PASS |
| "three-way interaction" | NO | PASS |
| "factorial interaction" | NO | PASS |

**Result:** No interaction term language appears.

### GMOT_Bench Overlap Verdict: **NONE**

The paper draft contains zero overlap with GMOT_Bench's contributions. AuditTrack does not use the P(X,Y|C,E,D) formulation, the factorial evaluation protocol, per-axis diagnostic metrics, or interaction terms. AuditTrack's evaluation is structured around XAI faithfulness metrics and failure attribution, which are entirely different from GMOT_Bench's generalization diagnostics.

---

## 3. Shared Elements (Acceptable)

The following elements appear in AuditTrack and also in CSP/GMOT_Bench. All are standard infrastructure, not contributions.

| Element | AuditTrack usage | CSP usage | GMOT_Bench usage | Independence risk |
|---------|-----------------|-----------|-------------------|:-----------------:|
| YOLOv11 detector | YOLOv11-m (server), YOLOv11-s (edge) | Shared detector (class-agnostic) | Shared detector | NONE -- standard detector, different variants |
| ByteTrack association | Base association framework | Standard baseline | Standard baseline | NONE -- community baseline |
| MOT17 dataset | Evaluation benchmark | Evaluation benchmark | Evaluation benchmark | NONE -- community benchmark |
| DanceTrack dataset | Evaluation benchmark | Evaluation benchmark | Evaluation benchmark | NONE -- community benchmark |
| BDD100K dataset | Evaluation benchmark | Evaluation benchmark (if used) | Evaluation benchmark | NONE -- community benchmark |
| HOTA/MOTA metrics | Standard evaluation | Standard evaluation | Standard evaluation | NONE -- community metrics |
| Hungarian assignment | Core solver (not claimed as novel) | Not a contribution | Not a contribution | NONE -- textbook algorithm |
| Kalman filter | Motion model (not claimed as novel) | Not a contribution | Not a contribution | NONE -- textbook algorithm |

**Assessment:** All shared elements are standard community infrastructure. No shared element constitutes a contribution in any of the three papers.

---

## 4. Contribution Axis Separation

| Paper | Contribution axis | Core novelty | Evaluation focus |
|-------|------------------|-------------|-----------------|
| **AuditTrack** | Systems + XAI | Auditable tracking with cost decomposition, failure attribution, verified edge deployment | Faithfulness metrics (AR, EC, CP, AUROC), failure taxonomy, deployment profiling |
| **CSP** | Methods + Theory | Compositional shift adaptation via per-axis low-rank prompts | Generalization across compositional shifts, composition error bounds |
| **GMOT_Bench** | Benchmark + Protocol | Three-axis factorial evaluation protocol for generalization | Per-axis diagnostics (delta_k), interaction effects, multi-tracker comparison |

The three papers occupy non-overlapping contribution spaces:
- AuditTrack asks: "Why did the tracker make this decision, and how does it run on edge hardware?"
- CSP asks: "How can a tracker adapt to compositional distribution shifts?"
- GMOT_Bench asks: "How should we evaluate tracker generalization across structured axes?"

---

## 5. Final Verdicts

| Pair | Overlap Rating | Evidence |
|------|:--------------:|----------|
| AuditTrack vs CSP | **NONE** | Zero compositional/adaptation/prompt/theory language in draft. Different contribution axis (XAI+systems vs methods+theory). |
| AuditTrack vs GMOT_Bench | **NONE** | Zero factorial/P(X,Y|C,E,D)/per-axis-delta/interaction language in draft. Different contribution axis (XAI+systems vs benchmark+protocol). |

**Overall assessment:** The paper_draft_v1.md is fully independent from both CSP and GMOT_Bench. No remediation actions are required. The shared infrastructure (YOLOv11, ByteTrack, standard benchmarks, standard metrics) is community-standard and does not create any independence concerns.

---

*End of independence check.*
