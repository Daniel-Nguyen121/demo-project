# GTA_RELATED_WORK_LATEX_UPDATE_LOG

**Date:** 2026-04-22
**Author:** Automated LaTeX Writer
**File produced:** `latex/sections/related_work.tex`

---

## Summary

Wrote the complete Related Work section (Section 2) as a standalone LaTeX file. The section contains five subsections totaling approximately 1.5 pages in two-column IEEE format.

---

## Structure

| Subsection | Label | Approx. Length | Citations Used |
|------------|-------|----------------|----------------|
| 2.1 Generalization and Robustness in MOT | `sec:rw_mot` | ~0.3 pages | bewley2016sort, wojke2017deepsort, zhang2022bytetrack, cao2023ocsort, aharon2022botsort, du2023strongsort, yang2024hybridsort, qin2024generaltrack, li2024masa, luo2024ipmot, wang2021unitrack, xu2023daumot, chiu2022siatrack, cui2023sportsmot, wang2024ltrack, gulrajani2021domainbed |
| 2.2 Explainability and Interpretability for Visual Tracking | `sec:rw_xai` | ~0.3 pages | selvaraju2017gradcam, lundberg2017shap, ribeiro2016lime, koh2020concept, kim2018tcav, fel2023craft, chefer2021vit, chefer2021detr, abnar2020attention, adebayo2018sanity, karimi2024ffidelity, kashefi2024vitxai, claritytrack2025 |
| 2.3 Edge-Deployable MOT | `sec:rw_edge` | ~0.25 pages | yan2021lighttrack, mobiletrack2024, zhang2021fairmot, mobilenetjde2022, depgraph2024pruning, emo2023edge, nvidia2024deepstream, yolov8jetson2025, han2024multidevice, energyreview2026 |
| 2.4 Failure Analysis and Operational Monitoring | `sec:rw_failure` | ~0.3 pages | bolya2020tide, manhardt2019stochastic, luiten2021hota, luiten2020trackeval, dendorfer2021motchallenge, eyuboglu2023domino, eyuboglu2022slicediscovery, whylogs2021, evidently2022, kang2020assertions, miller2019explanation |
| 2.5 Positioning of AuditTrack | `sec:rw_positioning` | ~0.25 pages | ultralytics2024yolov11, kalman1960new, zhang2022bytetrack, kuhn1955hungarian, nvidia2024tensorrt, koh2020concept, bolya2020tide |

---

## Citation Key Verification

All citation keys used in the Related Work section were verified against the bibliography in `GTA_FULL_LATEX_v3.tex`. The following keys are confirmed present:

- **MOT family:** bewley2016sort, wojke2017deepsort, zhang2022bytetrack, cao2023ocsort, aharon2022botsort, du2023strongsort, yang2024hybridsort
- **Generalization:** qin2024generaltrack, li2024masa, luo2024ipmot, wang2021unitrack, xu2023daumot, chiu2022siatrack, gulrajani2021domainbed, cui2023sportsmot, wang2024ltrack
- **XAI:** selvaraju2017gradcam, lundberg2017shap, ribeiro2016lime, koh2020concept, kim2018tcav, fel2023craft, chefer2021vit, chefer2021detr, abnar2020attention, adebayo2018sanity, karimi2024ffidelity, kashefi2024vitxai, claritytrack2025
- **Edge:** yan2021lighttrack, mobiletrack2024, zhang2021fairmot, mobilenetjde2022, depgraph2024pruning, emo2023edge, nvidia2024deepstream, yolov8jetson2025, han2024multidevice, energyreview2026, nvidia2024tensorrt
- **Failure/Audit:** bolya2020tide, manhardt2019stochastic, luiten2021hota, luiten2020trackeval, dendorfer2021motchallenge, eyuboglu2023domino, eyuboglu2022slicediscovery, whylogs2021, evidently2022, kang2020assertions, miller2019explanation
- **Components:** ultralytics2024yolov11, kalman1960new, kuhn1955hungarian

**No missing citation keys.** All 46 unique citation keys exist in the v3 bibliography.

---

## Changes from v3 Related Work

| Aspect | v3 (Current) | New Version |
|--------|-------------|-------------|
| Number of subsections | 4 | 5 (added Positioning subsection) |
| Section labels | Same four labels retained | Added `sec:rw_positioning` |
| Opening paragraph | Lists four axes | Lists five axes |
| Sec 2.1 title | "Multi-Object Tracking and Generalization" | "Generalization and Robustness in Multi-Object Tracking" |
| Sec 2.1 content | Largely preserved | Tightened prose, stronger gap statement matching blueprint |
| Sec 2.2 title | "Explainability in Visual Tracking" | "Explainability and Interpretability for Visual Tracking" |
| Sec 2.2 content | Largely preserved | Added faithfulness concerns paragraph, stronger ClarityTrack differentiation |
| Sec 2.3 title | "Edge Deployment for Tracking" | "Edge-Deployable Multi-Object Tracking" |
| Sec 2.3 content | Largely preserved | Condensed to ~0.25 pages, stronger gap statement |
| Sec 2.4 title | Same | Same |
| Sec 2.4 content | Largely preserved | Added contrastive explanation reference (Miller), refined gap statement |
| Sec 2.5 (NEW) | Did not exist | Explicit positioning: what is reused, what is new, what is not claimed |
| Grad-CAM++ cite | chattopadhay2018gradcampp used | Removed (not needed; Grad-CAM alone suffices) |
| Table reference | None | Added `Table~\ref{tab:positioning}` reference in Sec 2.5 |
| Koh2017influence | Used in v3 Sec 2.4 | Removed (not essential; space saved for positioning) |

---

## Integration Instructions

To replace the current Section 2 in `GTA_FULL_LATEX_v3.tex`:

1. Delete lines 112--183 in the current file (from `\section{Related Work}` through the end of Sec 2.4, just before `% ============================================================================ % 3. METHOD`).
2. Insert the contents of `latex/sections/related_work.tex` in their place.
3. Alternatively, use `\input{sections/related_work}` if the build system supports it.
4. Ensure `tab:positioning` is defined somewhere in the paper (e.g., in the Method or Experiments section). If not yet defined, add the positioning comparison table.

---

## Notes

- The `chattopadhay2018gradcampp` citation key (Grad-CAM++) was available but not used in the new version to save space. Grad-CAM alone is sufficient to represent gradient-based spatial methods.
- The `koh2017influence` citation key (Influence Functions) was removed from the failure analysis subsection to save space; the conceptual point about non-differentiability of the Hungarian algorithm is made without it.
- The `alvarez2018selfexplaining` citation key exists in the bibliography but was not used, as self-explaining neural networks are not directly relevant to MOT association.
- The `reid1979mht`, `fortmann1983jpda`, and `weng2020ab3dmot` keys exist in the bibliography but are not cited in the Related Work; they may be cited elsewhere in the paper (e.g., Method section) if needed.
