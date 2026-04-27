# GTA_Track Method Validation Summary
**Date:** 2026-04-21
**Score:** 7.5/10 — Conditionally ready for Wave 2 after 6 fixes

---

## Component Completeness (Task 1)

| Component | Score | Status |
|-----------|:-----:|--------|
| YOLOv11-m detector | 5/5 | Complete |
| Standard Kalman Filter | 5/5 | Complete |
| ByteTrack association | 4/5 | Minor: Stage 2 bypass needs clarification |
| Cost decomposition | 5/5 | Complete |
| Failure attribution | 4/5 | INCONSISTENT taxonomy (6 vs 11 categories) |
| Audit logger | 5/5 | Complete |
| Edge variant | 3/5 | INCONSISTENT model (-m vs -s) |
| Appearance head | 4/5 | Complete |

## 6 Blocking Fixes Required (Task 2-3)

| # | Issue | Fix |
|---|-------|-----|
| 1 | Edge model: METHOD says -m, EDGE says -s | Standardize to YOLOv11-s for edge |
| 2 | Failure taxonomy: 6 categories vs 11 | Adopt XAI_MECHANISM's 11-category taxonomy as canonical |
| 3 | Notation: iou_cost vs motion_cost, w_iou vs w_m | Standardize to w_iou/w_app/w_conf everywhere |
| 4 | Server precision: FP32 vs FP16 | Standardize to FP16 for server |
| 5 | Server FPS: 40-80 vs 90-120 | Use EDGE_VARIANT's estimates (based on hardware specs) |
| 6 | Calibration: 1000 vs 500 images | Standardize to 500 (EDGE_VARIANT's recommendation) |

## Independence Check (Task 5): CLEAN

| Pair | Overlap |
|------|:-------:|
| GTA_Track ↔ CSP | **NONE** — no prompts, no composition, no per-axis adaptation |
| GTA_Track ↔ GMOT_Bench | **NONE** — no 8-way protocol, no P(X,Y|C,E,D), no diagnostic metrics |

## Top 5 Reviewer Risks (Task 7)

| # | Risk | Severity | Mitigation |
|---|------|----------|------------|
| 1 | "Just ByteTrack with logging" | HIGH | Quantitative faithfulness evaluation (ablation rate, ECE, AUROC) |
| 2 | "No algorithmic novelty" | HIGH | Frame as systems paper — venue expects engineering, not algorithms |
| 3 | "XAI is locally faithful but globally incomplete" (Hungarian non-locality) | MODERATE | Acknowledge as limitation; show per-pair explanations are still useful |
| 4 | "Edge claims need real hardware" | HIGH | Hardware measurement protocol is specified; must execute |
| 5 | "Failure attribution is rule-based, not learned" | MODERATE | Argue this is a feature — rules are interpretable, learned classifiers are not |

## Verdict
Method design is solid and independent. After applying 6 consistency fixes, ready for Wave 2 (experiments + deployment + manuscript).
