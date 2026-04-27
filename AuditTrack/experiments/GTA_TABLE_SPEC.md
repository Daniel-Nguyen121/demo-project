# GTA_TABLE_SPEC: Paper Table Specifications

**Document type:** Table format specifications for all paper tables
**Last updated:** 2026-04-21

**Fixes applied:**
- Edge model = YOLOv11-s (not -m)
- Failure taxonomy = 11 categories from XAI_MECHANISM
- Notation = w_iou / w_app / w_conf everywhere
- Server precision = FP16
- Server FPS = 90-120 on A100
- Calibration = 500 images

---

## Table 1: Tracking Performance Comparison

### Placement
Section 4.1 (Main Results)

### Caption
"Tracking performance on four benchmarks. All server-variant trackers use the same YOLOv11-m FP16 detector. AuditTrack-Edge uses YOLOv11-s INT8. Best result per dataset in **bold**, second-best \underline{underlined}. Mean +/- std over 3 seeds."

### Structure

**Rows:** 5 trackers (AuditTrack-Full, AuditTrack-Edge, ByteTrack, OC-SORT, BoT-SORT)
**Column groups:** 4 datasets (MOT17-test, MOT20-test, DanceTrack-test, BDD100K-val)
**Columns per dataset:** HOTA, DetA, AssA, MOTA, IDF1, IDSW (down-arrow), FPS (up-arrow)

### LaTeX Column Spec

```latex
\begin{table*}[t]
\centering
\caption{Tracking performance on four benchmarks...}
\label{tab:tracking_performance}
\resizebox{\textwidth}{!}{%
\begin{tabular}{l|ccccccc|ccccccc}
\toprule
& \multicolumn{7}{c|}{\textbf{MOT17-test}} & \multicolumn{7}{c}{\textbf{MOT20-test}} \\
\textbf{Tracker} & HOTA$\uparrow$ & DetA$\uparrow$ & AssA$\uparrow$ & MOTA$\uparrow$ & IDF1$\uparrow$ & IDSW$\downarrow$ & FPS$\uparrow$
                 & HOTA$\uparrow$ & DetA$\uparrow$ & AssA$\uparrow$ & MOTA$\uparrow$ & IDF1$\uparrow$ & IDSW$\downarrow$ & FPS$\uparrow$ \\
\midrule
AuditTrack-Full  & [TBD] & ... \\
AuditTrack-Edge  & [TBD] & ... \\
ByteTrack        & [TBD] & ... \\
OC-SORT          & [TBD] & ... \\
BoT-SORT         & [TBD] & ... \\
\bottomrule
\end{tabular}%
}
\end{table*}
```

**Note:** This table spans two pages or is split into two sub-tables (MOT17+MOT20 and DanceTrack+BDD100K) due to width constraints.

### Cell Format
- HOTA, DetA, AssA, MOTA, IDF1: `XX.X +/- X.X` (one decimal, std from 3 seeds)
- IDSW: integer, `XXXX +/- XX`
- FPS: integer, `XXX` (measured on A100 for server, Jetson for edge)

### Split Alternative (if too wide)

**Table 1a:** MOT17-test + MOT20-test (5 trackers x 14 columns)
**Table 1b:** DanceTrack-test + BDD100K-val (5 trackers x 14 columns)

---

## Table 2: XAI Evaluation

### Placement
Section 4.2 (Explainability Evaluation)

### Caption
"Faithfulness evaluation of explanation methods. AR = Ablation Rate (higher = more faithful), EC = Explanation Consistency, CP = Completeness, AUROC = failure prediction area under ROC curve. Evaluated on MOT17-train."

### Structure

**Rows:** 4 explanation methods
**Columns:** 4 metrics

### LaTeX Column Spec

```latex
\begin{table}[t]
\centering
\caption{Faithfulness evaluation of explanation methods...}
\label{tab:xai_eval}
\begin{tabular}{lcccc}
\toprule
\textbf{Method} & AR$\uparrow$ & EC$\uparrow$ & CP$\uparrow$ & AUROC$\uparrow$ \\
\midrule
AuditTrack cost decomposition & [TBD] & [TBD] & [TBD] & [TBD] \\
Grad-CAM (on detector)        & [TBD] & [TBD] & --    & [TBD] \\
Random attribution             & [TBD] & [TBD] & [TBD] & [TBD] \\
Uniform attribution            & 0.00  & 1.00  & 0.00  & [TBD] \\
\bottomrule
\end{tabular}
\end{table}
```

### Cell Format
- AR, EC, CP: `0.XX` (two decimals, fraction in [0,1])
- AUROC: `0.XX` (two decimals)
- `--` where metric is not applicable

---

## Table 3: Failure Attribution Distribution

### Placement
Section 4.3 (Failure Analysis)

### Caption
"Distribution of tracking errors by root cause on MOT17-train. The 11-category taxonomy spans ID switches (IDSW), track losses (Loss), and false positives (FP). Percentages are relative to total errors within each error type."

### Structure

**Rows:** 11 failure categories (grouped by error type)
**Columns:** Per-sequence counts + aggregate percentage

### LaTeX Column Spec

```latex
\begin{table}[t]
\centering
\caption{Distribution of tracking errors by root cause on MOT17-train...}
\label{tab:failure_distribution}
\begin{tabular}{ll|rrrrrrr|r}
\toprule
\textbf{Type} & \textbf{Category} & \rotatebox{70}{MOT17-01} & \rotatebox{70}{MOT17-02} & \rotatebox{70}{MOT17-05} & \rotatebox{70}{MOT17-09} & \rotatebox{70}{MOT17-10} & \rotatebox{70}{MOT17-11} & \rotatebox{70}{MOT17-13} & \textbf{All (\%)} \\
\midrule
\multirow{4}{*}{IDSW}
 & appearance\_ambiguity  & [TBD] & ... & [TBD]\% \\
 & track\_crossing        & [TBD] & ... & [TBD]\% \\
 & detector\_noise        & [TBD] & ... & [TBD]\% \\
 & threshold\_mismatch    & [TBD] & ... & [TBD]\% \\
\midrule
\multirow{4}{*}{Loss}
 & detection\_miss         & [TBD] & ... & [TBD]\% \\
 & prolonged\_occlusion    & [TBD] & ... & [TBD]\% \\
 & scene\_exit             & [TBD] & ... & [TBD]\% \\
 & confidence\_drop        & [TBD] & ... & [TBD]\% \\
\midrule
\multirow{3}{*}{FP}
 & detector\_hallucination & [TBD] & ... & [TBD]\% \\
 & double\_detection       & [TBD] & ... & [TBD]\% \\
 & background\_confusion   & [TBD] & ... & [TBD]\% \\
\midrule
& \textbf{Total errors}   & [TBD] & ... & 100\% \\
\bottomrule
\end{tabular}
\end{table}
```

### Cell Format
- Per-sequence cells: integer counts
- Aggregate column: `XX.X%` (one decimal)

---

## Table 4: Edge Deployment Benchmarking

### Placement
Section 4.4 (Deployment Evaluation)

### Caption
"Deployment benchmarking across device configurations. Edge configs use YOLOv11-s INT8; server configs use YOLOv11-m FP16. FPS measured over 1000 frames after 100-frame warm-up, averaged over 3 runs."

### Structure

**Rows:** 7 configurations (A-G)
**Columns:** Device, FPS (mean/p50/p95), Latency breakdown, Memory, Power

### LaTeX Column Spec

```latex
\begin{table*}[t]
\centering
\caption{Deployment benchmarking across device configurations...}
\label{tab:deployment}
\resizebox{\textwidth}{!}{%
\begin{tabular}{ll|cccc|ccccc|cc|cc}
\toprule
& & \multicolumn{4}{c|}{\textbf{FPS}} & \multicolumn{5}{c|}{\textbf{Latency (ms)}} & \multicolumn{2}{c|}{\textbf{Memory (MB)}} & \multicolumn{2}{c}{\textbf{Power (W)}} \\
\textbf{Config} & \textbf{Device}
  & Mean & p50 & p95 & p99
  & Det & Assoc & Log & Other & Total
  & GPU & RSS
  & Mean & Peak \\
\midrule
A: Edge-std    & Orin Nano 15W & [TBD] & ... \\
B: Edge-nolog  & Orin Nano 15W & [TBD] & ... \\
C: Edge-lowpwr & Orin Nano 7W  & [TBD] & ... \\
D: Edge-fulllog& Orin Nano 15W & [TBD] & ... \\
E: Server-full & A100          & [TBD] & ... \\
F: Server-noReID & A100        & [TBD] & ... \\
G: Server-nolog& A100          & [TBD] & ... \\
\bottomrule
\end{tabular}%
}
\end{table*}
```

### Cell Format
- FPS: integer (e.g., `32`)
- Latency: one decimal ms (e.g., `12.3`)
- Memory: integer MB (e.g., `1842`)
- Power: one decimal W (e.g., `12.3`); `--` for A100 (no tegrastats)

---

## Table 5: System Ablations

### Placement
Section 4.5 (Ablation Studies)

### Caption
"Ablation studies. (A) Appearance head effect. (B) Logging overhead. (C) Cost weight sensitivity. (D) Confidence threshold sensitivity. (E) Kalman filter noise sensitivity. Default config in gray."

### Structure

This is a composite table with 5 sub-sections.

### LaTeX Column Spec

```latex
\begin{table}[t]
\centering
\caption{Ablation studies...}
\label{tab:ablations}
\begin{tabular}{llcccc}
\toprule
\textbf{Ablation} & \textbf{Config} & HOTA$\uparrow$ & AssA$\uparrow$ & IDSW$\downarrow$ & FPS$\uparrow$ \\
\midrule
\multicolumn{6}{l}{\textit{(A) Appearance head}} \\
& App ON (MOT17)       & [TBD] & [TBD] & [TBD] & [TBD] \\
& App OFF (MOT17)      & [TBD] & [TBD] & [TBD] & [TBD] \\
& App ON (DanceTrack)  & [TBD] & [TBD] & [TBD] & [TBD] \\
& App OFF (DanceTrack) & [TBD] & [TBD] & [TBD] & [TBD] \\
\midrule
\multicolumn{6}{l}{\textit{(B) Logging level}} \\
& Full    & [TBD] & [TBD] & [TBD] & [TBD] \\
& Compact & [TBD] & [TBD] & [TBD] & [TBD] \\
& Off     & [TBD] & [TBD] & [TBD] & [TBD] \\
\midrule
\multicolumn{6}{l}{\textit{(C) Cost weight $w_{iou}$ sweep (MOT17 / DanceTrack)}} \\
& $w_{iou}$=0.30 & [TBD] / [TBD] & ... \\
& $w_{iou}$=0.40 & [TBD] / [TBD] & ... \\
& \cellcolor{gray!20} $w_{iou}$=0.50 & \cellcolor{gray!20} [TBD] / [TBD] & ... \\
& $w_{iou}$=0.60 & [TBD] / [TBD] & ... \\
& $w_{iou}$=0.70 & [TBD] / [TBD] & ... \\
& $w_{iou}$=0.85 & [TBD] / [TBD] & ... \\
\midrule
\multicolumn{6}{l}{\textit{(D) Confidence threshold $\tau_{high}$ / $\tau_{low}$}} \\
& 0.4 / 0.05 & [TBD] & ... \\
& 0.5 / 0.10 & [TBD] & ... \\
& \cellcolor{gray!20} 0.6 / 0.10 & \cellcolor{gray!20} [TBD] & ... \\
& 0.7 / 0.10 & [TBD] & ... \\
& 0.8 / 0.20 & [TBD] & ... \\
\midrule
\multicolumn{6}{l}{\textit{(E) KF noise (Q scale / R scale)}} \\
& 0.5x / 1.0x & [TBD] & ... \\
& \cellcolor{gray!20} 1.0x / 1.0x & \cellcolor{gray!20} [TBD] & ... \\
& 2.0x / 1.0x & [TBD] & ... \\
& 1.0x / 0.5x & [TBD] & ... \\
& 1.0x / 2.0x & [TBD] & ... \\
\bottomrule
\end{tabular}
\end{table}
```

### Cell Format
- HOTA, AssA: `XX.X` (one decimal)
- IDSW: integer
- FPS: integer
- Default config highlighted with gray background

---

## Supplementary Tables

### Table S1: Per-Sequence Tracking Performance (MOT17)

**Placement:** Supplementary material

**Caption:** "Per-sequence tracking results on MOT17-test for AuditTrack-Full."

**Rows:** 7 MOT17-test sequences (MOT17-01 through MOT17-14)
**Columns:** HOTA, DetA, AssA, MOTA, IDF1, IDSW, FP, FN, Frag

```latex
\begin{tabular}{l|ccccccccc}
\toprule
\textbf{Sequence} & HOTA & DetA & AssA & MOTA & IDF1 & IDSW & FP & FN & Frag \\
\midrule
MOT17-01 & [TBD] & ... \\
...
\bottomrule
\end{tabular}
```

### Table S2: Cause-Prediction Validation

**Placement:** Supplementary material

**Caption:** "Logistic regression AUC for predicting ID switches from failure category features. 5-fold cross-validation on MOT17-train."

**Rows:** Individual features + combined
**Columns:** AUC, Precision, Recall, F1

```latex
\begin{tabular}{l|cccc}
\toprule
\textbf{Features} & AUC & Precision & Recall & F1 \\
\midrule
appearance\_ambiguity only & [TBD] & ... \\
track\_crossing only       & [TBD] & ... \\
detector\_noise only       & [TBD] & ... \\
threshold\_mismatch only   & [TBD] & ... \\
All 4 IDSW categories      & [TBD] & ... \\
\bottomrule
\end{tabular}
```

### Table S3: Thermal Stability (Jetson)

**Placement:** Supplementary material

**Caption:** "Thermal stability on Jetson Orin Nano over 10-minute sustained operation. FPS reported at 1-min intervals."

**Rows:** 4 edge configs (A-D)
**Columns:** FPS at t=1,2,...,10 min, GPU temp at t=10 min, throttle events

```latex
\begin{tabular}{l|cccccccccc|cc}
\toprule
\textbf{Config} & 1m & 2m & 3m & 4m & 5m & 6m & 7m & 8m & 9m & 10m & Temp & Throttle \\
\midrule
A: Edge-std     & [TBD] & ... \\
B: Edge-nolog   & [TBD] & ... \\
C: Edge-lowpwr  & [TBD] & ... \\
D: Edge-fulllog & [TBD] & ... \\
\bottomrule
\end{tabular}
```

### Table S4: Detailed Cost Weight Sweep

**Placement:** Supplementary material

**Caption:** "Full cost weight sweep results on MOT17-val and DanceTrack-val."

**Rows:** 6 weight configs
**Columns:** w_iou, w_app, w_conf, HOTA(MOT17), AssA(MOT17), IDSW(MOT17), HOTA(Dance), AssA(Dance), IDSW(Dance)

---

## Summary of Tables

| Table | Section | Rows | Cols | Width | Notes |
|-------|---------|------|------|-------|-------|
| 1 (or 1a+1b) | 4.1 | 5 | 28 (7 per dataset) | Full width | May need split |
| 2 | 4.2 | 4 | 4 | Single column | Compact |
| 3 | 4.3 | 11+1 | 9 | Full width | Grouped by error type |
| 4 | 4.4 | 7 | 14 | Full width | Deployment configs |
| 5 | 4.5 | ~25 | 5 | Single column | Composite with sub-sections |
| S1 | Supp | 7 | 9 | Full width | Per-sequence |
| S2 | Supp | 5 | 4 | Single column | Cause prediction |
| S3 | Supp | 4 | 12 | Full width | Thermal |
| S4 | Supp | 6 | 9 | Full width | Weight sweep detail |

---

*End of table specification.*
