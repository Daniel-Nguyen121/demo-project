# AUDITTRACK_LATEX_REFACTOR_LOG: v3 -> v4 Rewrite Changelog

**Document type:** Refactor log
**Date:** 2026-04-22
**Files affected:**
- `/mnt/disk2/home/tungnd/GTA_Track_idea/GTA_Track_bad-results/GTA_Track/latex/AUDITTRACK_FULL_LATEX_v4.tex` (NEW)
- `/mnt/disk2/home/tungnd/GTA_Track_idea/GTA_Track_bad-results/GTA_Track/reports/NON_SORT_EXTENSION_NOTE.md` (NEW)

---

## 1. Summary of Changes

### Fundamental Repositioning: Tracker -> Framework
The most significant change is the complete repositioning from "an auditable tracker" (v3) to "a tracker-agnostic audit framework" (v4). This affects every section of the paper.

---

## 2. Section-by-Section Changes

### Title
- **v3:** "AuditTrack: Auditable Multi-Object Tracking with Per-Decision Cost Decomposition and Verified Edge Deployment"
- **v4:** "AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking"
- **Rationale:** The new title emphasizes framework nature and tracker-agnosticism. "Verified Edge Deployment" removed from title (edge is now a secondary capability, not a contribution).

### Abstract
- **v3:** Described AuditTrack as "an auditable multi-object tracker." Focused on a single tracker with edge deployment.
- **v4:** Describes AuditTrack as "a lightweight, tracker-agnostic audit framework that wraps any SORT-family multi-object tracker." Focuses on 7 trackers, cross-tracker analysis, and structural faithfulness.
- **Key change:** "wraps any SORT-family tracker" replaces "an auditable tracker." "7 SORT-family trackers" replaces single-tracker framing.

### Introduction
- **v3:** Introduced AuditTrack as a tracking system with auditable instrumentation. Cost decomposition used a fixed 3-term equation (IoU + appearance + confidence). Four contributions: (1) cost decomposition, (2) failure attribution, (3) XAI evaluation, (4) edge deployment.
- **v4:** Introduces AuditTrack as a framework with three layers. Cost decomposition uses a general K-component equation. Four contributions: (1) tracker-agnostic audit abstraction, (2) structural faithfulness, (3) 11-category failure attribution, (4) cross-tracker failure profile analysis.
- **Key changes:**
  - "Key insight" paragraph added explaining why SORT-family is the right scope
  - General cost equation (Eq. 1) replaces fixed 3-term equation
  - Cross-tracker failure profiles introduced as a key capability
  - Edge deployment removed as a contribution (now in deployment subsection)
  - "Our tracker" language eliminated throughout

### Related Work
- **v3:** 4 subsections (MOT, XAI, Edge, Failure Analysis), inline in main.tex.
- **v4:** 5 subsections (MOT, XAI, Edge, Failure Analysis, Positioning), using the reviewed related_work.tex content (rated 8.25/10). Added Sec 2.5 (Positioning) with comparison table.
- **Key change:** Related work now explicitly positions AuditTrack as a framework, not a tracker. Table 1 (positioning comparison) added.

### Method / Framework Section
- **v3:** "AuditTrack System" (Sec 3) described a 7-stage tracking pipeline with cost decomposition and audit logging as instrumentation on a single ByteTrack-based system.
- **v4:** "AuditTrack Framework" (Sec 3) describes a 3-layer architecture:
  - 3.1 Overview (three layers)
  - 3.2 Audit Abstraction Layer (AuditableTracker interface)
  - 3.3 Tracker Adapters (7 adapters, cost component availability matrix)
  - 3.4 Audit Engine (cost decomposition, decision trace, failure attribution, audit log)
  - 3.5 Structural Faithfulness (why explanation IS the decision)
  - 3.6 Deployment (edge-aware audit modes)
- **Key changes:**
  - Figure 1 changed from "7-stage pipeline" to "3-layer architecture"
  - Cost component availability matrix (Table 1) is new
  - AuditableTracker interface described with 7 abstract methods
  - Variable-width cost decomposition (K components) replaces fixed 3-term
  - Adapter design principles documented
  - Edge deployment demoted from separate section to subsection

### Experiments
- **v3:** 6 trackers (AuditTrack-Full, AuditTrack-Edge, ByteTrack, OC-SORT, BoT-SORT, Deep OC-SORT). Tables for tracking performance, XAI, failure attribution (single tracker), edge deployment, ablations.
- **v4:** 7 trackers (SORT, DeepSORT, OC-SORT, ByteTrack, BoT-SORT, StrongSORT, Deep OC-SORT). Tables for:
  - Table 2: Cross-tracker failure profiles (7 x 11 categories) --- NEW, CENTRAL TABLE
  - Table 3: XAI faithfulness (methods x metrics) --- kept
  - Table 4: Framework overhead (7 trackers x 3 modes) --- NEW FORMAT
  - Table 5: Standard tracking performance (7 trackers x 3 datasets) --- expanded
- **Key changes:**
  - Cross-tracker failure profiles (Table 2) is the new central experiment
  - Failure profile insights subsection added with hypotheses
  - Overhead table now shows all 7 trackers x 3 audit modes
  - Tracking performance table now clearly states "wrapped by AuditTrack" to avoid attribution confusion
  - Edge deployment results moved to supplementary
  - Ablation studies removed from main paper (framework has no tunable parameters to ablate)
  - Audit-guided improvement case study retained

### Discussion and Limitations
- **v3:** 7 limitation paragraphs including fixed cost weights, edge appearance trade-off, no user study.
- **v4:** 6 limitation paragraphs focused on framework scope:
  - "This is just logging" defense (preemptive reviewer response)
  - Hungarian non-locality (kept from v3)
  - Ground truth required for failure attribution (kept)
  - SORT-family only (NEW, explicit scope boundary)
  - Heuristic failure classification defense (NEW)
  - No user study (kept)
- **Key changes:**
  - "Fixed cost weights" removed (weights belong to the base tracker, not the framework)
  - "Edge trades appearance for speed" removed (not a framework limitation)
  - "SORT-family only" added as explicit limitation
  - "Just logging" defense added proactively

### Conclusion
- **v3:** Concluded with tracker-centric language ("auditable multi-object tracker").
- **v4:** Concludes with framework-centric language ("tracker-agnostic audit framework"). Emphasizes cross-tracker analysis as the novel capability.

### Bibliography
- **v3:** ~75 references.
- **v4:** ~85 references. Added: MOTR, graph-based tracking (MPNTrack), MeMOTR, design patterns (Gamma et al.), EU AI Act. Removed: quantization-specific references (Jacob, Nagel), compression references (Hinton KD, FitNets, CRD), efficient architecture references (MobileNets, EfficientNet) that were only relevant to the edge-tracker framing.

### Supplementary
- **v3:** 8 appendices focused on single-tracker results and edge deployment.
- **v4:** 8 appendices focused on multi-tracker framework validation:
  - S1: Adapter implementation details (NEW)
  - S2: Cause-prediction validation (kept)
  - S3: Per-sequence tracking results (expanded to 7 trackers)
  - S4: Cross-tracker failure profiles on MOT20/DanceTrack (NEW)
  - S5: Threshold sensitivity matrix (kept)
  - S6: Audit log examples (NEW)
  - S7: Edge overhead (moved from main)
  - S8: Reproducibility checklist (updated)

---

## 3. Figures Changed

| Figure | v3 Content | v4 Content |
|--------|-----------|-----------|
| Fig 1 | 7-stage tracking pipeline | 3-layer framework architecture |
| Fig 2 | Cost decomposition example (single tracker) | Cross-tracker failure heatmap (7 trackers x 11 categories) |
| Fig 3 | Failure distribution (single tracker) | Cost decomposition side-by-side (SORT vs BoT-SORT, same frame) |
| Fig 4 | Edge deployment comparison | Audit-guided improvement case study |

---

## 4. Tables Changed

| Table | v3 Content | v4 Content |
|-------|-----------|-----------|
| Tab 1 | Tracking performance (6 trackers x 4 datasets) | Cost component availability matrix (7 trackers) --- MOVED TO METHOD |
| Tab 2 | XAI faithfulness | Cross-tracker failure profiles (7 trackers x 11 categories) --- NEW CENTRAL TABLE |
| Tab 3 | Failure attribution (single tracker, 7 sequences) | XAI faithfulness (kept) |
| Tab 4 | Edge deployment (7 configs) | Framework overhead (7 trackers x 3 modes) --- RESTRUCTURED |
| Tab 5 | Ablation studies | Standard tracking performance (7 trackers x 3 datasets) |

---

## 5. Language Changes (Global)

| v3 Pattern | v4 Replacement | Count |
|-----------|----------------|-------|
| "our tracker" | "our framework" or "AuditTrack wraps..." | ~30 instances |
| "AuditTrack achieves X HOTA" | "[Tracker] wrapped by AuditTrack achieves X HOTA" | ~10 instances |
| "the tracker's cost function" | "the base tracker's cost function" | ~15 instances |
| "AuditTrack-Full / AuditTrack-Edge" | Removed (these were tracker variants, not framework modes) | ~20 instances |
| "we deploy on Jetson" | "the framework's compact mode adds <Xms on Jetson" | ~5 instances |

---

## 6. Files Created

1. **`AUDITTRACK_FULL_LATEX_v4.tex`** --- Complete rewritten paper (this document)
2. **`NON_SORT_EXTENSION_NOTE.md`** --- Scoping note for future non-SORT extensions
3. **`AUDITTRACK_LATEX_REFACTOR_LOG.md`** --- This refactor log

---

## 7. Known TODOs

All experimental results are marked `\textcolor{red}{[TBD]}`. The following experiments must be run before submission:

1. Run all 7 trackers on MOT17/MOT20/DanceTrack with shared YOLOv11-m detections
2. Compute failure attribution for all 7 trackers (cross-tracker profiles)
3. Measure XAI faithfulness metrics (ablation rate, consistency, completeness, AUROC)
4. Measure framework overhead (7 trackers x 3 modes on A100 + Jetson)
5. Verify byte-identical tracking outputs with/without framework
6. Run audit-guided improvement case study on ByteTrack + MOT17-05
7. Generate Figure 1 (3-layer architecture diagram)
8. Generate Figure 2 (cross-tracker failure heatmap)
9. Generate Figure 3 (cost decomposition side-by-side)
10. Generate Figure 4 (case study before/after)

---

*End of refactor log. This document tracks all changes from v3 (single-tracker) to v4 (framework) positioning.*
