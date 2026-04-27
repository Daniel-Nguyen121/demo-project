# PHASE9_V71_PATCH_REPORT

**Date:** 2026-04-25
**Agent:** LaTeX Patch Agent (Round 7 → v7.1)
**Source file:** `AUDITTRACK_FULL_LATEX_v7.tex` (1523 lines)
**Output file:** `AUDITTRACK_FULL_LATEX_v7.1.tex` (1531 lines)

---

## Summary

All 16 specified fixes were applied (IC-1 through IC-5, FIX-1 through FIX-9, and the MINOR comma-splice fix). No fixes failed or required partial application.

---

## Fixes Applied

### IC-1 (CRITICAL): False Tier claim — APPLIED
**Original (line 406):** "All seven validated trackers use only Tier~1 and Tier~2 components---structural faithfulness is preserved across the full tracker set."
**Replaced with:** "All seven validated trackers require only Tiers~1, 2, and~3; Tier~4 (surrogate) is not required for any currently validated SORT-family tracker."

### IC-2 (CRITICAL): "Tier 5 and Tier 6" — APPLIED
**Original (line 413):** "Tier~5 and Tier~6 modes are reserved for future non-SORT trackers with partially or fully learned cost functions."
**Replaced with:** "Modes~5 and~6 are reserved for future non-SORT trackers with partially or fully learned cost functions."

### IC-3 (CRITICAL): Structural faithfulness qualifier — APPLIED
Added the following clarification paragraph in Section 3.5 (Structural Faithfulness), after the "the explanation IS the decision" statement and its new FIX-6 qualifier:
> "Structural faithfulness applies to Tier~1 and Tier~2 components---those that directly contribute scalar costs to the association matrix. Tier~3 components (CMC/ECC for BoT-SORT and StrongSORT; observation-centric momentum for OC-SORT and Deep OC-SORT) use proxy attribution, which carries an approximation; these are flagged with a `proxy: true` field in the audit log."

### IC-4 (CRITICAL): ByteTrack Stage 2 characterization — APPLIED
The Block 7 description now reads:
> "For ByteTrack (IoU-only throughout both stages), the stage distinction reflects detection confidence routing: Stage~1 matches active tracks against high-confidence detections ($\tau_{\text{high}}$), while Stage~2 matches remaining tracks against low-confidence detections. For BoT-SORT, Stage~2 additionally restricts to IoU-only matching (appearance is not applied to low-confidence detections)."

### IC-5: Confidence weight disclosure — APPLIED
Added after the capability-aware weighting paragraph in Section 3.2:
> "Note that $w_{\text{conf}} = 0.15$ is masked to zero for all seven currently validated trackers, since none uses detection confidence as an explicit association cost term. This weight is reserved for future trackers that incorporate confidence-based cost."

### FIX-1: ABC interface — add get_stage_count() — APPLIED
- Added `\item \texttt{get\_stage\_count()}: Number of association stages (1 for SORT/DeepSORT/OC-SORT; 2 for ByteTrack/BoT-SORT).` to the bullet list.
- Added `@abstractmethod\ndef get_stage_count(self) -> int` to the verbatim code block.
- Updated Figure 1 caption to list 8 abstract methods (was 7).
- Updated Section 3.2 opening sentence to say "eight abstract methods" (was seven).

### FIX-2: Stage-aware weight claim for BoT-SORT — APPLIED
Added after the adapter correctness paragraph in Section 3.2:
> "For BoT-SORT Stage~2 specifically, the capability set reduces from $\mathcal{S}_T = \{\text{iou}, \text{app}\}$ to $\mathcal{S}_{T}^{(2)} = \{\text{iou}\}$, yielding $w_{\text{iou}}^{T,2} = 1.000$. This is the only tracker in the validated set where effective weights differ by stage."

### FIX-3: Remove duplicate HOTA sentence — APPLIED
Deleted the second HOTA sentence (originally line 199):
> "The HOTA factorization into $\text{DetA} \times \text{AssA}$ provides aggregate-level separation but cannot classify individual association errors by root cause~\cite{luiten2021hota}."
The first sentence was revised to incorporate the "cannot classify individual association errors" point inline.

### FIX-4: Delete ultralytics2024yolov11 — APPLIED
The entire `\bibitem{ultralytics2024yolov11}` block (originally lines 1250–1253) was removed from the bibliography.

### FIX-5: Fix Table S5/S6 cross-reference — APPLIED
Changed `Table~S5` to `Table~S6` in the setup paragraph (Section 4.1) where the hyperparameter sensitivity analysis is referenced. The appendix Table S6 (Threshold Sensitivity Matrix) is the correct target.

### FIX-6: Qualify "IS the decision" claim — APPLIED
In Section 3.5 (Structural Faithfulness), after "Therefore, \textbf{the explanation IS the decision}.", added:
> "Precisely: the cost decomposition reads the \emph{actual costs computed by the tracker}---the explanation is the tracker's computation, not \ours{}'s analytical reweighting. The base weights $w_k$ in Eq.~\ref{eq:capability_weight} define an audit-layer analysis lens; they are not the tracker's own optimization weights (which vary internally per implementation and are not exposed by the SORT-family API)."

### FIX-7: Permutation baseline for ablation faithfulness — APPLIED
Added at the end of the ablation faithfulness paragraph in Section 4.3:
> "For trackers with a single cost component (SORT, ByteTrack, OC-SORT), ablation trivially yields AR = 1.0 as a mathematical identity; we report this alongside a \emph{permutation baseline} (ablate a randomly chosen component rather than the claimed dominant component) to confirm that dominance identification adds information beyond the trivial single-component case."

### FIX-8: Tracker exclusion rationale — APPLIED
Added a "Tracker exclusion rationale" bold paragraph in Section 3.4 (Plugin Taxonomy), after the per-tracker tier profile bullets:
> "FairMOT and similar joint detection-ReID approaches are excluded because their detection and appearance costs are jointly optimized and cannot be separably decomposed into a linear cost matrix. Hybrid-SORT is excluded from the validated set (though cited in related work) because its adaptive weighting module prevents deterministic cost attribution; adapting it is future work."

### FIX-9: Version comment header — APPLIED
Changed line 5:
`% Version: v7 -- Applied v6 review fixes...`
to:
`% Version: v7.1 -- Critical IC fixes from Round 7 review: fixed Tier/Mode numbering, ByteTrack stage characterization, faithfulness qualifier, ABC interface, ablation baseline description.`

### MINOR: Fix comma-splice in SparseTrack sentence — APPLIED
Split the run-on sentence at "Hybrid-SORT)" into two sentences. The new sentence reads:
> "More recent additions including SparseTrack~\cite{liu2023sparsetrack}, MotionTrack~\cite{qin2023motiontrack}, and UCMCTrack~\cite{yi2024ucmctrack} continue to expand the family's coverage of motion and spatial association strategies."

---

## Fixes That Could Not Be Cleanly Applied

None. All 16 specified fixes were applied exactly as specified.

---

## Verification Results

| Check | Expected | Result |
|-------|----------|--------|
| "All seven validated trackers use only Tier 1 and Tier 2" appears | 0 | 0 — PASS |
| "Tier 5" or "Tier 6" in paper body | 0 | 0 — PASS |
| `get_stage_count()` in ABC bullet list | present | present — PASS |
| `get_stage_count()` in verbatim code block | present | present — PASS |
| `ultralytics2024yolov11` in bibliography | 0 | 0 — PASS |
| Duplicate HOTA sentence | 0 | 0 — PASS |
| Table S6 cross-reference in setup section | S6 | S6 — PASS |
| `proxy: true` faithfulness qualifier | present | present — PASS |
| ByteTrack IoU-only throughout both stages | present | present — PASS |
| Confidence weight disclosure | present | 2 matches — PASS |
| BoT-SORT Stage 2 weight claim | present | present — PASS |
| "IS the decision" qualifier | present | present — PASS |
| Permutation baseline in ablation section | present | present — PASS |
| FairMOT/Hybrid-SORT exclusion rationale | present | present — PASS |
| Version header updated | v7.1 | v7.1 — PASS |
| SparseTrack comma-splice fixed | two sentences | two sentences — PASS |
| "Modes~5 and~6" (not Tier 5 and 6) | present | present (2 occurrences) — PASS |

---

## Notes on Additional Consistency

- Figure 1 caption updated from "7 abstract methods" to "8 abstract methods" to reflect the addition of `get_stage_count()`.
- Section 3.2 opening updated from "seven abstract methods" to "eight abstract methods."
- The `Modes~5--6` reference in the Audit Engine section (originally line 427) was already correct in v7 and was preserved unchanged.
- Line count: v7 = 1523 lines, v7.1 = 1531 lines (net +8 lines from additions minus deletions).

---

*Report generated by: LaTeX Patch Agent — AuditTrack Round 7 → v7.1*
