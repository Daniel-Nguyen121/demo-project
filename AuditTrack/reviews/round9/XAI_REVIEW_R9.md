# XAI Specialist Review — AuditTrack v7.2
**Review type:** XAI Quality and Claims Review (Round 9 — Final)
**Reviewer role:** XAI Specialist
**Paper:** AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking (WACV 2027 target)
**Version reviewed:** v7.2 (AUDITTRACK_FULL_LATEX_v7.2.tex, 1538 lines)
**Previous version:** v7.1 — Score 6.5/10, Minor revision
**Review date:** 2026-04-25

---

## Overall Score: 8.0 / 10

**Overall verdict: Accept (minor copy-editing outstanding)**

v7.2 successfully resolves all six issues carried over from Round 8. The two previously major problems — (a) the OC-SORT/StrongSORT Tier 3 mismatch between the plugin tier profiles and the faithfulness section, and (b) the complete absence of Mode 2 from the main text — are both cleanly fixed. The "IS the decision" qualifier now appears in the Introduction and in the Contributions item with an explicit Tier 1/2/3 scope, the faithfulness gradient is explicitly stated in one well-placed sentence, and Mode 5/6 now carries its Tier 4 correspondence. One minor unresolved precision issue remains (the DeepSORT dominant-component consequence is still unstated in the main text of Section 3.4), but it is present in the existing footnote at line 355 and does not constitute a blocking issue at this stage. The paper is substantively correct and internally consistent on all XAI claims. With only the minor notes below flagged for copy-editing, the paper can be submitted.

---

## Per-Issue Verdicts

---

### Issue 1 — [FIX-B] "IS the decision" unqualified at Introduction line 99 and Contributions line 122

**Verdict: FIXED**

In v7.1, the phrase "the explanation IS the decision" (or equivalent) appeared unqualified at line 99 (Key Insight) and line 122 (Contributions item 2), while the Section 3.4 qualifier was present but did not propagate back to those locations.

In v7.2, line 99 now reads:

> "This means that for SORT-family trackers, the explanation *is* the decision (for Tier~1 and Tier~2 cost components; Tier~3 proxy components use observable approximations): reading the actual cost components provides structurally faithful explanations without any approximation or surrogate model."

The parenthetical "(for Tier~1 and Tier~2 cost components; Tier~3 proxy components use observable approximations)" is a correct and sufficient qualification at the point of first assertion. A reader encountering this claim in the Introduction now immediately understands the scope.

Line 122 (Contributions item 2) now reads:

> "The explanation IS the decision---reading the actual costs the tracker computed (Tier~1/2 components) or closely observable proxies (Tier~3 components). Tier~1 and~2 components carry a structural faithfulness guarantee; Tier~3 components use proxy attribution; Tier~4 (surrogate) is not required for any validated tracker."

This is a fully graded description of fidelity, correctly distinguishing the three operative tiers. The Contributions item is now internally self-contained and does not require the reader to defer to Section 3.4 to understand the scope.

Both locations are fixed. The fix is well-executed.

---

### Issue 2 — [FIX-D] Mode 2 absent from explanation hierarchy

**Verdict: FIXED**

In v7.1, the Audit Engine section listed Modes 1, 3, 4, and 5–6, with Mode 2 entirely absent.

In v7.2, line 440 now reads:

> "Mode~2 (*feature contribution decomposition*) is active for trackers with ReID appearance features (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT), providing per-dimension cosine-distance decomposition of the appearance cost into per-feature-dimension contributions---a Tier~1 structural decomposition requiring no surrogate."

This sentence correctly: (a) names Mode 2 and gives it a descriptive label; (b) specifies which 4 of 7 trackers it applies to; (c) describes the technical content (per-dimension cosine decomposition of the appearance cost); and (d) correctly classifies it as Tier 1, establishing that the per-dimension decomposition reads actual feature values and carries no approximation penalty.

The fix is precise and complete. Mode 2 is now consistently present in the hierarchy alongside Modes 1, 3, 4, and 5–6.

---

### Issue 3 — [FIX-E] Faithfulness gradient not explicitly stated

**Verdict: FIXED**

In v7.1, the four-tier framework listed the tiers but did not state their relationship as a decreasing faithfulness gradient. The reader had to infer the gradient from the tier descriptions.

In v7.2, line 412 now reads:

> "This tier ordering reflects a decreasing faithfulness gradient: Tier~1 and~2 explanations carry a structural guarantee (the explanation reads the actual cost values), Tier~3 explanations carry an approximation with a documented proxy and a \texttt{proxy: true} audit flag, and Tier~4 would require surrogate modeling (not required for any currently validated tracker)."

This is an explicit and well-placed statement immediately following the four-tier list. The sentence names the gradient, characterizes each level (structural guarantee / documented proxy / surrogate), and notes that Tier 4 is not reached by any validated tracker — the three most important claims about the gradient hierarchy all appear in a single sentence. This is a clean and sufficient fix.

---

### Issue 4 — [New Issue A from R8] OC-SORT missing T3 entry; StrongSORT missing T3 entry in plugin tier profiles

**Verdict: FIXED**

In v7.1, the per-tracker plugin tier profile bullet for OC-SORT read "IoU (T1)" with no Tier 3 entry, contradicting the faithfulness section's statement that "observation-centric momentum for OC-SORT and Deep OC-SORT" is Tier 3. Similarly, StrongSORT's bullet listed only "IoU + appearance (T1); cascade matching (T2)" with no CMC/ECC Tier 3 entry, contradicting the faithfulness section's statement that "CMC/ECC for BoT-SORT and StrongSORT" is Tier 3.

In v7.2, the plugin tier profile bullets now read (lines 417, 419):

> "**OC-SORT:** IoU (T1); OCM (T3, proxy)."
>
> "**StrongSORT:** IoU + appearance (T1); cascade matching (T2$^*$); CMC/ECC (T3 proxy)."

Both bullets now match the faithfulness section statement at line 495. The internal contradiction that any careful reviewer would have caught is resolved. The fix is clean and consistent: all four trackers with Tier 3 components (OC-SORT, StrongSORT, BoT-SORT, Deep OC-SORT) now correctly list their Tier 3 entries in the profile bullets.

---

### Issue 5 — [FIX-A] Cascade matching T2* notation for DeepSORT/StrongSORT

**Verdict: FIXED**

In the Round 8 issue list this was described as "Cascade matching now T2* instead of T2 for DeepSORT/StrongSORT." In v7.2, the profile bullets at lines 418–419 read:

> "**DeepSORT:** IoU + appearance (T1); cascade matching (T2$^*$)."
>
> "**StrongSORT:** IoU + appearance (T1); cascade matching (T2$^*$); CMC/ECC (T3 proxy)."

And line 423 adds the explanatory footnote:

> "T2$^*$ denotes cascade matching (multiple rounds within a single assignment stage), which is architecturally distinct from two-stage assignment. Table~\ref{tab:adapters} marks these with $^*$."

The T2* notation with a supporting explanation is correctly placed and consistent with the adapter table (Table 1, footnote at line 380: "$^*$Cascade matching: multiple rounds within a single assignment stage."). The notation is now used consistently in both the tier profiles and the table, and the distinction from true two-stage assignment (ByteTrack/BoT-SORT T2) is explicitly drawn.

---

### Issue 6 — [FIX-H] Mode 5/6 clarification about Tier 4 correspondence

**Verdict: FIXED**

In v7.1, Modes 5 and 6 were described as "reserved for future non-SORT trackers with partially or fully learned cost functions" at line 419 and "reserved for future work" at line 436, but the connection to Tier 4 in the cost-accessibility classification was not stated.

In v7.2, line 425 now reads:

> "Modes~5 and~6 (behavioral and surrogate attribution) correspond to Tier~4 in the cost-accessibility classification; they arise only for architectures beyond the current SORT-family scope and are out of scope for this paper."

This sentence explicitly links the mode numbering to the tier classification (Mode 5/6 = Tier 4), gives the modes descriptive labels ("behavioral and surrogate attribution"), and explains why they are out of scope (architectures beyond the current SORT-family). A reviewer who asks "why do you have a 6-mode hierarchy but only use 4 modes?" now has a complete answer in one sentence.

---

## New Issues in v7.2

---

### Residual Issue A — DeepSORT dominant-component consequence still unstated in main body of Section 3.4

**Severity: Minor (copy-editing)**

The Round 8 review (New Issue D) identified that the Section 3.4 qualifier for "IS the decision" — while correctly noting that audit weights may differ from tracker internal weights — does not state the consequential implication: for DeepSORT (where $\lambda \approx 0$ places near-full internal weight on appearance), AuditTrack might identify IoU as the dominant audit component (audit weight 0.588 vs. 0.412 for appearance) while the tracker's internal decision was dominated by appearance exclusively.

In v7.2, the main text of Section 3.4 (lines 480–483) still reads:

> "Therefore, the explanation IS the decision. Precisely: the cost decomposition reads the *actual costs computed by the tracker*---the explanation is the tracker's computation, not AuditTrack's analytical reweighting. The base weights $w_k$ in Eq.~(2) define an audit-layer analysis lens; they are not the tracker's own optimization weights..."

The consequence for interpretation is not stated in the main text. It is, however, present in the footnote at line 355: "AuditTrack reads the actual cost matrix and applies its own analytical weights; the explanation reflects the per-component cost magnitudes, not the tracker's own weighting decision." The footnote cites the DeepSORT λ ≈ 0 case explicitly.

The consequence is thus accessible to a careful reader, but remains in a footnote rather than the main text. For a final submission, one sentence in the Section 3.4 qualifier would fully resolve this: e.g., "Consequently, for trackers with strong internal weighting asymmetries (e.g., DeepSORT where $\lambda \approx 0$), AuditTrack's dominant-component label reflects the audit analytical lens rather than the tracker's own weighting priority." This is a copy-editing note, not a blocking deficiency, because the information is present (in the footnote) and not absent from the paper. It does not introduce any inconsistency or incorrect claim. At review, a reader who reads footnotes will find the qualification; the main text qualifier in Section 3.4 prevents a reviewer from claiming the qualification is absent.

**Required action before submission:** One additional sentence in Section 3.4 main text (non-blocking; strongly recommended).

---

### Residual Issue B — All quantitative cells remain as \tbd{}

**Severity: Moderate (submission-blocking, but not an XAI quality issue)**

All numerical cells in Tables 2, 3, 4, 5, 6, 7, S1–S7, and all figures, remain as `\tbd{}` placeholders. This is an ongoing structural issue noted in all prior reviews and is understood to be pending experimental completion. It is not an XAI quality issue with the claims as written. The XAI claims (structural faithfulness by construction, ablation rate, cause-prediction AUROC target > 0.65) are correctly specified; the paper needs the experiments to fill in the numbers.

This note is recorded for completeness but is not scored against XAI quality.

---

## Consistency Check Across All Six Fixed Issues

The six issues from the Round 8 task were treated as a coherent set, and v7.2 applies them consistently:

1. The Tier 1/2/3 qualifier for "IS the decision" is now in all three relevant locations: Introduction (line 99), Contributions (line 122), and Section 3.4 (line 480+). The three formulations are mutually consistent.
2. Mode 2 is present in the audit engine description and is correctly classified as Tier 1 (not Tier 3 or Tier 4), which is accurate given that per-dimension cosine decomposition reads actual feature values.
3. The faithfulness gradient sentence appears immediately after the four-tier list and before the per-tracker profiles, which is the correct placement in the reading order.
4. OC-SORT and StrongSORT Tier 3 entries are now in the plugin profiles AND in Section 3.4's faithfulness qualifier — the two locations are now consistent.
5. The T2* notation is used consistently in both the tier profiles and the adapter table, with a single explanatory note at line 423.
6. Modes 5/6 now have their Tier 4 correspondence stated, which closes the conceptual loop between the 4-tier framework and the 6-mode hierarchy.

No new internal contradictions were introduced. The paper is now internally consistent on all XAI claims.

---

## Summary Assessment

| Issue | Source | Verdict in v7.2 | Severity |
|---|---|---|---|
| FIX-B: "IS the decision" unqualified in Intro/Contributions | R8 carry-over | **Fixed** | — |
| FIX-D: Mode 2 absent from explanation hierarchy | R8 carry-over | **Fixed** | — |
| FIX-E: Faithfulness gradient not stated | R8 carry-over | **Fixed** | — |
| New A (R8): OC-SORT and StrongSORT missing T3 entries | R8 carry-over | **Fixed** | — |
| FIX-A: Cascade matching T2* for DeepSORT/StrongSORT | R8 carry-over | **Fixed** | — |
| FIX-H: Mode 5/6 Tier 4 correspondence | R8 carry-over | **Fixed** | — |
| Residual A: DeepSORT dominant-component consequence (main text) | v7.2 residual | Not fixed (present in footnote only) | Minor |
| Residual B: All quantitative results still \tbd{} | Ongoing | Acknowledged, not an XAI issue | Moderate (submission-blocking, separate track) |

**Score: 8.0 / 10**

The paper has resolved all issues that were blocking XAI acceptability. The internal consistency of the faithfulness hierarchy, the completeness of the mode taxonomy, and the scope qualification for the central "IS the decision" claim are now all handled correctly. The two residual items do not undermine the XAI correctness of the paper: Residual A is a main-text copy-editing improvement (the consequence is already in a footnote), and Residual B (missing experimental numbers) is orthogonal to XAI claim quality.

**Final verdict: Accept (conditional on experimental results filling \tbd{} cells, and recommended copy-edit for Residual A).**

The XAI quality of the paper as written is sufficient for WACV 2027 submission. No further XAI review loops are required. The paper presents a correctly scoped, internally consistent, and well-argued XAI contribution for SORT-family MOT.
