# AUDITTRACK_REFACTOR_AUDIT: Phase 0 — Tracker-to-Framework Contradiction Audit

**Document type:** Systematic audit of all locations where AuditTrack is incorrectly described as a tracker
**Date:** 2026-04-22
**Purpose:** Identify every statement, assumption, and design decision that contradicts the new positioning of AuditTrack as a tracker-agnostic audit framework

---

## 1. Audit Summary

AuditTrack was originally designed and documented as a single integrated tracker (built on ByteTrack). The new positioning redefines AuditTrack as a **tracker-agnostic audit framework** that wraps any SORT-family tracker. This audit identifies every contradiction that must be resolved.

**Total contradictions found:** 47 across 6 files
**Severity levels:** CRITICAL (blocks framework claim), MAJOR (misleading), MINOR (cosmetic/terminology)

---

## 2. File-by-File Audit

### 2.1 GTA_METHOD_DESIGN.md

| # | Location | Current Text / Assumption | Problem | Severity | Required Change |
|---|----------|--------------------------|---------|----------|-----------------|
| 1 | Title line 1 | "AuditTrack System Design" | Implies a single system, not a framework | MAJOR | Rename to "AuditTrack Framework Design" |
| 2 | Section 0, line 1 | "AuditTrack is designed for a systems paper" | Framing as a monolithic system | MINOR | Reframe as framework |
| 3 | Section 0, criterion 1 | "it serves a clear purpose in the tracking pipeline" | Assumes a single pipeline | MAJOR | Should say "in the audit pipeline wrapping any tracker" |
| 4 | Component 1 | "YOLOv11-m Detector" as a component of AuditTrack | The detector is part of the base tracker, not the audit framework | CRITICAL | Detector is NOT part of AuditTrack; it belongs to the wrapped tracker |
| 5 | Component 2 | "Kalman Filter (standard)" as a component | KF belongs to the base tracker, not the framework | CRITICAL | Remove from framework; KF is the tracker's responsibility |
| 6 | Component 3 | "ByteTrack Two-Stage Association" as a component | Hardcodes ByteTrack as THE association method | CRITICAL | ByteTrack is ONE adapter target, not a framework component |
| 7 | Component 4 | "Cost Decomposition Module" with fixed w_iou, w_app, w_conf | Assumes a specific 3-term cost structure | MAJOR | Cost decomposition must be generic — read whatever terms the tracker uses |
| 8 | Component 7 | "Edge-Optimized Variant" | Edge optimization is tracker-specific, not framework-level | MAJOR | Edge deployment is a deployment concern of the base tracker; audit framework adds logging overlay |
| 9 | Component 8 | "Lightweight Appearance Head" as AuditTrack component | Appearance is the tracker's feature, not the framework's | CRITICAL | Remove — appearance head belongs to DeepSORT/BoT-SORT/etc. |
| 10 | Section 4 | "Inherited Components" lists ByteTrack, KF, Hungarian | Implies these are part of AuditTrack | MAJOR | These are part of whichever base tracker is wrapped |
| 11 | Section 5 | "What Is New" — all 6 items assume single-tracker context | Does not mention tracker-agnostic applicability | MAJOR | Reframe contributions as framework-level |
| 12 | Section 6 | "Cost Weight Configuration" with fixed 3-term weights | Framework should read weights from whatever tracker is used | MAJOR | Remove fixed weights; document that weights come from the tracker |
| 13 | Section 7 | "Training Protocol" for detector + appearance head | Framework does not train anything — it wraps pre-trained trackers | CRITICAL | Remove entirely; training is the tracker's concern |

### 2.2 GTA_PIPELINE_SPEC.md

| # | Location | Current Text / Assumption | Problem | Severity | Required Change |
|---|----------|--------------------------|---------|----------|-----------------|
| 14 | Title | "AuditTrack Inference Pipeline Specification" | Implies AuditTrack IS the inference pipeline | CRITICAL | AuditTrack wraps the inference pipeline, it IS NOT the pipeline |
| 15 | Section 1 | 7-step pipeline from detection to output | This is a ByteTrack pipeline, not a framework spec | CRITICAL | Separate: base tracker pipeline (any SORT-family) + audit overlay |
| 16 | Steps 1-4 | Detection, KF Predict, Cost Matrix, Hungarian | All tracker-internal steps presented as AuditTrack steps | CRITICAL | These are the tracker's steps; AuditTrack intercepts signals from them |
| 17 | Step 5 | "Audit Logger" embedded between assignment and KF update | Correct placement but assumes specific pipeline ordering | MAJOR | Define audit hooks generically: post-detection, post-prediction, post-assignment |
| 18 | Section 2 | Input Specification with fixed 640x640, letterboxing | Tracker-specific preprocessing | MAJOR | Framework is input-agnostic; it reads tracker outputs |
| 19 | Section 5 | Hyperparameters table (tau_high, tau_low, w_iou, etc.) | All ByteTrack-specific hyperparameters | CRITICAL | These belong to the ByteTrack adapter, not the framework |
| 20 | Section 9 | Configuration file assumes single tracker config | No notion of adapter selection or multi-tracker support | MAJOR | Config should specify which tracker + adapter to use |
| 21 | Section 10 | "Deployment Variants" — Full vs Edge | Tracker deployment variants, not framework variants | MAJOR | Framework has its own config (logging level); tracker has deployment variants |

### 2.3 GTA_XAI_MECHANISM.md

| # | Location | Current Text / Assumption | Problem | Severity | Required Change |
|---|----------|--------------------------|---------|----------|-----------------|
| 22 | Opening quote | "the XAI mechanism is built into the association pipeline itself" | Implies the tracker IS AuditTrack | MAJOR | Should say "the XAI mechanism reads the tracker's actual cost matrix" |
| 23 | Section 1.1 | Cost Breakdown with fixed 3-term structure (motion, appearance, confidence) | Assumes all trackers have exactly these 3 terms | MAJOR | Must generalize: some trackers have 1 term (SORT: IoU only), some have 5+ (BoT-SORT: IoU + appearance + CMC) |
| 24 | Section 1.2 | Decision Type table includes "re-identified" | Re-identification is tracker-specific (only DeepSORT/StrongSORT) | MINOR | Note that available decision types depend on the base tracker |
| 25 | Section 2 | Failure Attribution assumes single tracker's decisions | Classification rules reference specific cost terms | MAJOR | Rules must be parameterized by available cost components |
| 26 | Section 5 | "What This Is NOT" — does not mention tracker-agnostic scope | Misses the key framing | MAJOR | Add: "AuditTrack is NOT a tracker; it is a framework that wraps trackers" |
| 27 | Section 7 | Implementation roadmap assumes "tracker loop" modification | Framework should NOT modify the tracker | CRITICAL | Implementation should be adapter-based, not loop modification |

### 2.4 GTA_EDGE_VARIANT.md

| # | Location | Current Text / Assumption | Problem | Severity | Required Change |
|---|----------|--------------------------|---------|----------|-----------------|
| 28 | Entire document | Edge variant defined as part of AuditTrack | Edge deployment is a tracker concern; audit framework adds logging overlay | MAJOR | Reframe: edge profiling measures audit overhead on top of any tracker |
| 29 | Section 2.1 | "Full Pipeline (Server — A100)" as AuditTrack variant | AuditTrack is the audit layer, not the full pipeline | MAJOR | Separate tracker pipeline from audit overlay |
| 30 | Section 2.2 | "Edge Pipeline" hardcodes YOLOv11-s + IoU-only | This is a specific tracker config, not framework | MAJOR | Framework is agnostic to detector choice |
| 31 | Section 7 | Feature matrix mixes tracker features with audit features | Conflates framework and tracker capabilities | MAJOR | Separate into tracker feature matrix and audit feature matrix |

### 2.5 GTA_POSITIONING.md

| # | Location | Current Text / Assumption | Problem | Severity | Required Change |
|---|----------|--------------------------|---------|----------|-----------------|
| 32 | Section 2 | "An auditable multi-object tracker" | Describes AuditTrack as a tracker | CRITICAL | Must be "A tracker-agnostic audit framework" |
| 33 | Section 2 | Elevator pitch says "multi-object tracker" | Same problem | CRITICAL | Rewrite as framework |
| 34 | Section 3, C1 | "the system produces an audit record" | Implies monolithic system | MAJOR | "the framework intercepts and logs" |
| 35 | Section 3, C3 | "Verified Edge Deployment" as AuditTrack contribution | Edge deployment is the tracker's deployment; audit overhead measurement is the framework's contribution | MAJOR | Reframe as "audit overhead profiling on edge hardware" |
| 36 | Section 7 | "Against Standard Trackers" — positions as competitor | Framework should not compete with trackers; it wraps them | CRITICAL | Reposition: AuditTrack wraps these trackers, it does not compete with them |
| 37 | Section 7 | Reviewer response: "This is just ByteTrack with extra logging" | Response defends AuditTrack as a tracker, not a framework | CRITICAL | New response should emphasize: framework works with ANY SORT-family tracker |
| 38 | Section 8 | Title candidates all say "tracking" as if AuditTrack is a tracker | Title should say "audit framework" | CRITICAL | New title needed |

### 2.6 paper_draft_v2.md

| # | Location | Current Text / Assumption | Problem | Severity | Required Change |
|---|----------|--------------------------|---------|----------|-----------------|
| 39 | Title | "Auditable Multi-Object Tracking with Per-Decision Cost Decomposition..." | Implies AuditTrack IS a tracker | CRITICAL | "A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking" |
| 40 | Abstract | "We present AuditTrack, an auditable multi-object tracker" | Defines as tracker | CRITICAL | "We present AuditTrack, a tracker-agnostic audit framework" |
| 41 | Abstract | "deploy AuditTrack on a Jetson Orin Nano" | Implies deploying the tracker | MAJOR | "measure AuditTrack's overhead when wrapping trackers on edge hardware" |
| 42 | Section 1 (Intro) | "We design AuditTrack as a complete auditable tracking system" | Monolithic system claim | CRITICAL | Rewrite as framework that wraps existing trackers |
| 43 | Section 3 (Method) | Entire method section describes a single tracker pipeline | No framework abstraction layer | CRITICAL | Must describe: abstraction layer, adapters, audit engine |
| 44 | Section 4 (Experiments) | Only ByteTrack evaluated | No cross-tracker validation | CRITICAL | Must evaluate across 7 SORT-family trackers |
| 45 | Section 4 | Baselines are other trackers | Should compare audit framework ON different trackers | CRITICAL | Cross-tracker audit comparison is the key experiment |
| 46 | Section 5 | "Limitations" does not mention tracker-agnostic scope | Missing scope boundary | MAJOR | Add validated scope (SORT-family) and non-validated scope (E2E, transformer) |
| 47 | Throughout | Language: "our tracker", "the tracker produces" | Conflates framework with tracker | MAJOR | Consistent language: "the framework", "the wrapped tracker produces" |

---

## 3. Cross-Cutting Issues

### 3.1 Architectural Contradiction
The current design has NO abstraction layer. Every document assumes AuditTrack IS a specific tracker (ByteTrack + YOLOv11-m + KF + Hungarian). The framework claim requires:
- An abstract interface that defines what signals a tracker must expose
- Concrete adapters for each supported tracker
- An audit engine that consumes abstract signals, not ByteTrack-specific internals

### 3.2 Experimental Contradiction
The current experiment design evaluates ONE tracker. The framework claim requires:
- Wrapping at least 7 SORT-family trackers
- Showing that cost decomposition works across trackers with different cost components
- Cross-tracker failure profile comparison (the key novel experiment)

### 3.3 Contribution Contradiction
The current contributions include:
- "Verified Edge Deployment" — this is a tracker contribution, not a framework contribution
- "Quantitative XAI Evaluation" — methodology is sound but must be applied across trackers

The framework contributions should be:
1. Tracker-agnostic audit abstraction layer
2. Per-decision cost decomposition with structural faithfulness
3. Failure attribution taxonomy (11 categories)
4. Cross-tracker failure profile analysis

### 3.4 Training Contradiction
The current design includes training protocols for detector and appearance head. The framework trains NOTHING. It wraps pre-existing, pre-trained trackers.

---

## 4. Priority Resolution Order

1. **CRITICAL items first** (16 items): These directly contradict the framework claim
   - Rewrite architecture: abstraction layer + adapters + audit engine
   - Remove detector/KF/appearance from framework components
   - Rewrite title, abstract, and core claim
   - Add cross-tracker experiments

2. **MAJOR items** (24 items): These are misleading but not blocking
   - Update all language from "tracker" to "framework"
   - Separate tracker config from framework config
   - Reframe edge deployment as audit overhead measurement

3. **MINOR items** (7 items): Cosmetic/terminology fixes
   - Update section headers
   - Fix terminology consistency

---

## 5. Files Requiring Complete Rewrite vs. Patch

| File | Action | Reason |
|------|--------|--------|
| GTA_METHOD_DESIGN.md | **REPLACE** with AUDITTRACK_FRAMEWORK_DESIGN.md | Entire architecture changes |
| GTA_PIPELINE_SPEC.md | **REPLACE** with AUDIT_ABSTRACTION_LAYER.md + TRACKER_ADAPTER_INTERFACE.md | Pipeline is now generic |
| GTA_XAI_MECHANISM.md | **MAJOR PATCH** | Core XAI mechanism is sound but must be generalized |
| GTA_EDGE_VARIANT.md | **MINOR PATCH** | Edge profiling is valid but must be reframed as overhead measurement |
| GTA_POSITIONING.md | **REPLACE** with AUDITTRACK_POSITIONING_V2.md | Core claim changes |
| paper_draft_v2.md | **COMPLETE REWRITE** needed for v3 | Title, abstract, method, experiments all change |

---

*End of Phase 0 audit. All 47 contradictions must be resolved before the paper can credibly claim AuditTrack is a tracker-agnostic audit framework.*
