# AuditTrack LaTeX v7 Report

**Date:** 2026-04-25
**Agent:** LaTeX v7 Production Agent
**Output file:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.tex`
**Line count:** 1534 lines (v6 was 1413 lines; net addition: +121 lines)

---

## Changes from v6

### A. Review Fixes (R1-R6)

**R1 — Base weight rationale (DONE)**
Added one sentence after the base weight declaration in Sec. 3.2 (Tracker Adapters, capability-aware weighting paragraph): "These base weights reflect a prior over component importance grounded in the spatial-temporal structure of pedestrian tracking: geometric proximity (IoU) provides the strongest cue, appearance similarity provides secondary discrimination, and detection confidence provides a tie-breaking signal—a prior corroborated by ablation studies in DeepSORT and BoT-SORT."

**R2 — Detector name inconsistency (DONE)**
Changed Table~\ref{tab:tracking} caption from "YOLOv11-m FP16" to "YOLOX-X". Verified: zero occurrences of "YOLOv11-m FP16" remain. Three YOLOX-X references confirmed (setup paragraph, table caption, reproducibility checklist). The YOLOv11 bibliography entry is retained (it was pre-existing and unrelated to experiment setup), and the reproducibility checklist entry is now "YOLOX-X."

**R3 — Audit weights vs tracker internal weights (DONE)**
Added footnote immediately after the base weight values in Eq.~\ref{eq:capability_weight}: clarifies that audit weights $w_k^T$ are AuditTrack's analytical lens, not the tracker's internal association weights, with BoT-SORT as the example.

**R4 — Quantitative falsifiable prediction (DONE)**
Added two sentences at the end of Sec. 4.x (Theory-Motivated Failure Analysis): concrete $2\times$ prediction for DeepSORT appearance_ambiguity rate on DanceTrack vs. MOT17, with explicit falsifiability condition ($< 1.5\times$ ratio requires claim revision).

**R5 — Move Table 3 (effective weights) to appendix (DONE)**
Removed `tab:effective_weights` table from main body (Sec. 3.2). Added replacement inline sentence: "Table~S1 (Supplementary) shows the resulting effective weights; briefly, IoU-only trackers (SORT, ByteTrack, OC-SORT) receive $w_{\text{iou}}^T = 1.000$, while appearance-capable trackers receive $w_{\text{iou}}^T = 0.588$ and $w_{\text{app}}^T = 0.412$."  Added new Appendix Section (app:effective_weights) with the table labeled Table S1. Existing supplementary tables renumbered: S1→S2 (adapters), S2→S3 (cause-prediction), S3→S4 (per-sequence), S4→S5 (cross-tracker extra), S5→S6 (sensitivity), S6→S7 (edge overhead). Main text reference to "Table~S5" in Sec. 4.1 setup updated to "Table~S6."

**R6 — Soften MPNTrack claim (DONE)**
In Sec. 5 (Discussion), replaced "may preserve structural faithfulness with minor adapter modifications, but remain unvalidated" with "may be feasible to adapt with additional engineering effort, but structural faithfulness for graph-based association is an open question we leave for future work."

### B. New Method Content

**B1 — Plugin taxonomy subsection (DONE)**
Added `\subsection{Plugin Taxonomy and Explanation Tiers}` (Sec. 3.5) after the Structural Faithfulness subsection. Contains:
- Opening paragraph explaining the four-tier cost participation taxonomy
- Table~\ref{tab:plugin_taxonomy}: 10 plugin categories with tier and tracker assignments
- Closing paragraph on audit implications per tier

**B2 — Explanation hierarchy paragraph (DONE)**
Added six-mode explanation hierarchy paragraph in Sec. 3.4 (Structural Faithfulness), after the "Two levels of explanation fidelity" paragraph. Modes 1-6 described with tier linkage; note that all 7 validated trackers operate within Modes 1-4.

**B3 — Stage-aware decomposition note (DONE)**
Added "Stage-aware decomposition for two-stage trackers" paragraph in Sec. 3.2 (Tracker Adapters), after the adapter implementation mechanisms paragraph. Covers ByteTrack/BoT-SORT two-stage weighting differences and identifies this as a Tier 2 extension.

### C. New Experiment Section (Section 4.y)

**Block 6 + Block 7 (DONE)**
Added `\subsection{Plugin-Aware and Stage-Aware Analysis}` (Sec. 4.y, label: sec:plugin_stage) before Discussion.
- Block 6: Plugin-aware failure attribution with Table~\ref{tab:plugin_attribution} (gallery_confusion vs. metric_ambiguity decomposition)
- Block 7: Stage-aware cost analysis with Table~\ref{tab:stage_analysis} (Stage 1 vs Stage 2 for ByteTrack and BoT-SORT)

### D. Related Work Additions

**Sec. 2.1 addition (DONE)**
Added sentence citing SparseTrack, MotionTrack, UCMCTrack, and Hybrid-SORT after the generalization methods sentence, with diagnostic gap follow-up sentence.

**Sec. 2.4 HOTA strengthening (DONE)**
Added "—a decomposition that reveals which component limits overall performance, but cannot attribute individual decisions to root causes" after the HOTA DetA × AssA sentence.

### E. Bibliography

**New entries added (DONE):**
- `liu2023sparsetrack` — SparseTrack (NeurIPS 2023)
- `qin2023motiontrack` — MotionTrack (CVPR 2023)
- `yi2024ucmctrack` — UCMCTrack (AAAI 2024)

`meinhardt2022trackformer` and `zeng2022motr` were already present in v6 and are NOT duplicated.
`yang2024hybridsort` was already in v6 and is NOT duplicated.

Total bibliography entries: 81

### F. Version Bump

- Header updated to v7 with full change description
- Abstract updated with plugin-aware explanation hierarchy sentence (inserted after "(3) framework adds less than [TBD]ms overhead per frame.")

---

## Line Count

| File | Lines |
|------|-------|
| v6 | 1413 |
| v7 | 1534 |
| Delta | +121 |

---

## LaTeX Issues Found

1. **Duplicate citation in Sec. 2.1:** The sentence citing `yang2024hybridsort` appears twice in Sec. 2.1 — once in the opening paragraph (from v6) and once in the new added sentence. This is a minor redundancy but not a LaTeX error; it may draw reviewer attention. Recommend removing the second occurrence or merging into a single citation.

2. **Table S numbering:** Appendix table numbers S1-S7 are correct. The main text reference in Sec. 4.1 that previously said "Table~S5" now says "Table~S6" (sensitivity analysis) to account for the new S1 being the effective weights table. This is consistent.

3. **`\label{tab:adapter_details_supp}` placement:** In the appendix adapter table, the label was moved to after `\end{table}` in v6 (a quirk preserved from v6); moved inside the table environment in v7 for correctness.

4. **No `\wconf` macro used:** The `\wconf` macro is not defined (only `\wiou`, `\wapp`, `\wcmc` are defined). This is inherited from v6 and is not a new issue.

---

## Issues That Could Not Be Cleanly Resolved

1. **Duplicate diagnostic gap sentence in Sec. 2.1:** The instruction says to add the new sentence "after the existing sentence about generalization methods, before the final diagnostic gap sentence." The existing v6 already ends with "...but none explains why a specific association decision was made or failed." The new sentence added for v7 contains a nearly identical final clause ("none of these methods explains why a specific association decision was made or failed"). This creates a slight redundancy within the paragraph. Both sentences are retained as instructed; consolidation would require editorial judgment.

2. **TBD placeholders:** All `\tbd{}` markers from v6 are preserved. Experimental data is not yet available; these must be filled before submission.

3. **Page count estimate:** v7 adds approximately 0.7 columns of new content (plugin taxonomy subsection, stage-aware paragraph, Blocks 6-7, explanation hierarchy paragraph, related work additions). Combined with the v6 additions, the paper may exceed 8 pages in two-column IEEE format. The effective weights table was moved to the appendix (per R5) to compensate for some of the added content.
