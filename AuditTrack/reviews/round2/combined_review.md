# AuditTrack: Round 2 Review of paper_draft_v2

**Paper:** AuditTrack: Auditable Multi-Object Tracking with Per-Decision Cost Decomposition and Verified Edge Deployment
**Target venue:** WACV 2027 Applications Track
**Draft version:** v2 (Round 1 fixes applied; all results [TBD])
**Review date:** 2026-04-21

---

## Part A: Verification of Round 1 Fixes

### RC1: Strengthen XAI beyond "logging"
**STATUS: APPLIED.** Section 3.2 now contains the "Structural faithfulness: beyond post-hoc XAI" subsection. The key argument -- that cost decomposition IS the decision process, not an approximation -- is clearly articulated. The paragraph explaining why structural faithfulness matters (the explanation cannot disagree with the decision) is well-written and contrasts explicitly with Grad-CAM and SHAP limitations. Reference [43] (Adebayo et al., saliency map sanity checks) strengthens the argument. This is a meaningful improvement that preempts the "just logging" critique.

### RC2: Add end-to-end diagnostic use case
**STATUS: APPLIED.** Section 4.7 "Case Study: Audit-Guided System Improvement" presents a complete closed-loop workflow: track -> audit -> diagnose (threshold_mismatch on MOT17-05) -> fix (relax tau_match from 0.8 to 0.7) -> verify (IDSW reduction). The framing as a diagnostic pipeline is effective. The concluding paragraph explicitly contrasts with manual video inspection. All quantitative values remain [TBD] pending experiments, which is expected. The narrative structure is sound.

### RC3: Fix epoch inconsistency
**STATUS: APPLIED.** All references to training epochs are now standardized to 80 epochs. This appears in: Section 3.5 (model optimization), Section 4.1 (detector training paragraph), Table 1 caption, Table 4 caption, Table 5 caption, and the reproducibility checklist. The justification cites CSP [44] and GMOT-Bench [45] for the 80-epoch convention. Consistent throughout the document.

### RC4: Reframe Grad-CAM comparison
**STATUS: APPLIED.** Section 4.3 now contains a dedicated "Reframing the Grad-CAM comparison" paragraph that explicitly states: "We compare against Grad-CAM not as an equivalent method but to illustrate that post-hoc feature attribution [...] is fundamentally different from decision-process explanation." The paragraph provides a concrete example ("why was track 5 matched to detection 12 instead of detection 7?") and frames the two methods as complementary. This is a clear improvement that preempts reviewer concerns about unfair comparison.

### RC5: Address edge variant audit thinness
**STATUS: APPLIED.** Section 3.5 now contains the "Audit value with single-term cost" paragraph. It explains that match margins, unmatched reasons, and failure attribution data remain available even with IoU-only cost. The reframing from "which cost component dominated?" to "how confident was the match?" is effective. The discussion of margins as fragile-assignment detectors adds practical motivation. Section 5 cross-references this discussion.

### RC6: Add threshold sensitivity for failure taxonomy
**STATUS: APPLIED.** Section 4.4 now includes a "Threshold sensitivity analysis" paragraph describing +/-20% perturbation of each threshold, with results to be reported in supplementary Table S5. The supplementary material section now includes "E. Threshold Sensitivity Matrix." The analysis design is appropriate -- varying thresholds independently and measuring category distribution shift is the standard approach. Quantitative results remain [TBD].

### RC7: Update related work with 2024-2025 references
**STATUS: APPLIED.** Related work expanded significantly:
- Section 2.1: Added concept bottleneck models [31] and self-explaining neural networks [32] as interpretable-by-design antecedents.
- Section 2.2: Added SparseTrack [35], BoTrack [36], and two other edge MOT references [33, 34].
- Section 2.3: Added automated debugging for perception [37, 38] and TrackFlow [39].
- New Section 2.4: Added MLOps/operational monitoring literature [40, 41, 42].
- Total: 16 new references ([31]-[46]), including multiple 2024 publications.

### RC8: Add Deep OC-SORT to baselines
**STATUS: APPLIED.** Deep OC-SORT [46] added as the sixth tracker in the comparison table (Section 4.1). The tracker table now has 6 rows. Deep OC-SORT is described as using "Deep features" for appearance and "IoU + deep appearance + motion" for cost function. The fair comparison paragraph explains why it is included: "to demonstrate that the transparency gap persists even in methods with learned components." All four benchmark tables (MOT17, MOT20, DanceTrack, BDD100K) include a Deep OC-SORT row.

### Summary of Fix Verification

| Fix | Status | Quality |
|-----|--------|---------|
| RC1: XAI beyond logging | Applied | Strong -- well-argued structural faithfulness claim |
| RC2: Diagnostic use case | Applied | Strong -- complete closed-loop workflow |
| RC3: Epoch consistency | Applied | Complete -- 80 epochs everywhere |
| RC4: Grad-CAM reframing | Applied | Good -- honest complementary framing |
| RC5: Edge audit thinness | Applied | Good -- margin-based diagnostics well-motivated |
| RC6: Threshold sensitivity | Applied | Good -- appropriate design, awaiting results |
| RC7: Updated references | Applied | Strong -- 16 new references, new subsection |
| RC8: Deep OC-SORT baseline | Applied | Complete -- integrated across all tables |

**All 8 fixes landed correctly.**

---

## Part B: Round 2 Review as WACV Reviewer

### Quick Assessment

**1. Did all 8 fixes land correctly?**
Yes. All 8 required changes are present and properly integrated into the draft. No fix is superficial or incomplete in its textual implementation.

**2. Score for the updated draft: 7.0 / 10**

Breakdown by reviewer perspective:
- Systems Reviewer: 7/10 (up from 6 -- diagnostic use case and Deep OC-SORT address key gaps)
- XAI Reviewer: 6.5/10 (up from 5 -- structural faithfulness argument and threshold sensitivity are significant improvements, but no user study remains a gap)
- Edge Deployment Reviewer: 6.5/10 (up from 6 -- edge audit discussion is better, epoch consistency resolved)
- Manuscript Quality Reviewer: 7.5/10 (up from 5 -- expanded related work, new section, better organization; still no results)
- **Average: 6.9/10, rounded to 7.0/10**

**3. Any remaining fatal issues?**

**YES -- one fatal issue persists:**

- **FATAL: No experimental results.** Every quantitative cell remains [TBD]. This is unchanged from v1 and remains the single blocking issue preventing submission. The paper cannot be reviewed or accepted without measured numbers. However, this is expected at this stage -- the v2 draft is the structural revision; experiments are the next phase.

**No new fatal issues were introduced by the fixes.**

**4. Top 3 remaining weaknesses**

**Weakness 1: All results still [TBD].** The paper remains a research plan. Every claim about competitive accuracy, XAI faithfulness, edge FPS, and failure attribution is unvalidated. The case study (Section 4.7) is particularly dependent on results -- if the threshold_mismatch category turns out to account for a small fraction of errors, or if the fix does not reduce IDSW meaningfully, the narrative collapses. Priority: CRITICAL. Must be resolved before any submission.

**Weakness 2: No user study for XAI utility.** The structural faithfulness argument (RC1) strengthens the theoretical case for AuditTrack's explanations, but the practical utility remains undemonstrated. The case study (RC2) is a step forward, but it is the authors demonstrating their own system -- not independent practitioners. A controlled study measuring time-to-diagnosis (with vs. without audit trail) for N=5-10 MOT practitioners would be highly impactful. The new "No user study" paragraph in Section 5 acknowledges this honestly, which is good, but does not resolve it. Priority: HIGH. Would significantly boost acceptance odds but is not strictly required for an applications track paper.

**Weakness 3: AUROC target of 0.65 remains low.** The failure taxonomy validation uses a logistic regression with AUC target > 0.65. As noted in Round 1, this is a weak bar. If the achieved AUC is 0.65-0.70, reviewers will question whether the taxonomy has real predictive power. If it exceeds 0.75, this concern diminishes. The threshold sensitivity analysis (RC6) helps -- it shows the taxonomy is not purely threshold-dependent -- but does not directly address the predictive power question. Priority: MEDIUM. If AUC comes in above 0.70, this is fine. If below 0.65, the taxonomy validation is unconvincing.

**5. Is this now ready for experiment execution?**

**YES.** The draft is structurally complete and ready for experiments. Specifically:

- All tables are defined with clear column headers and the right number of rows (6 trackers, 7 edge configs, 11 failure categories).
- The experimental protocol is fully specified (80 epochs, 4 datasets, 6 trackers, 3 seeds, TrackEval metrics).
- The case study workflow (Section 4.7) has a clear experimental procedure: run MOT17-05, extract failure distribution, identify threshold_mismatch percentage, apply fix, re-run, compare.
- The threshold sensitivity analysis (Section 4.4) has a clear protocol: vary each threshold by +/-20%, measure category distribution shift.
- The XAI evaluation (Section 4.3) metrics are well-defined and implementable.
- Edge deployment configs (Table 4) are fully specified.

The only dependency is that the case study (Section 4.7) may need narrative adjustment if threshold_mismatch is not the dominant failure mode on MOT17-05. The authors should be prepared to pivot to whichever failure mode actually dominates.

**6. Estimated WACV acceptance if experiments succeed?**

| Scenario | Probability | Conditions |
|----------|:-----------:|-----------|
| Best case | 45-55% | All targets met (HOTA within 1pt of baselines, AR > 0.60, edge FPS > 35, AUROC > 0.70, case study shows meaningful IDSW reduction), strong figures, Deep OC-SORT comparison is informative |
| Expected case | 30-40% | Most targets met, some metrics slightly below target (e.g., AUROC 0.65, edge FPS 28-32), case study shows moderate improvement, no user study |
| Worst case | 15-20% | Several targets missed (HOTA drops 3+ pts, AR < 0.50, edge FPS < 25), case study is underwhelming, reviewers still perceive XAI as trivial despite RC1 improvements |

**Improvement from v1:** The estimated acceptance probability has increased by approximately 5-8 percentage points across all scenarios, driven primarily by:
- The structural faithfulness argument (RC1) addressing the "just logging" critique
- The diagnostic use case (RC2) demonstrating practical value
- The expanded baselines (RC8) and related work (RC7) showing awareness of the broader landscape
- The threshold sensitivity analysis (RC6) adding rigor to the failure taxonomy

**Key risk factors:**
- The case study is the highest-risk new element. If threshold_mismatch is rare on MOT17-05, or if the fix does not produce a clear IDSW reduction, Section 4.7 will need significant rewriting.
- Deep OC-SORT comparison could backfire: if Deep OC-SORT substantially outperforms AuditTrack-Full (e.g., 5+ HOTA points on DanceTrack), the "competitive accuracy" claim weakens. The narrative defense ("we trade accuracy for auditability") is available but must be handled carefully.
- The paper is now ~9 pages of text (before figures), which is long for an 8-page paper. Once figures are added, careful trimming will be needed.

---

## Part C: Recommendations for Next Steps

1. **Execute experiments immediately.** The draft is ready. Run all trackers on all datasets with 80-epoch detectors and 3 seeds. Fill in Tables 1-5 and the case study.

2. **Run the case study flexibly.** Analyze the failure distribution on MOT17-05 first. If threshold_mismatch is not the dominant cause, rewrite the case study around whichever category dominates. The diagnostic workflow narrative works regardless of which failure mode is identified.

3. **Create figures early.** The system architecture diagram (Figure 1) and at least one concrete cost decomposition visualization (Figure 2) should be created before final writing. These will significantly improve readability.

4. **Monitor page count.** The v2 draft is longer than v1 due to the new content (RC1, RC2, RC5, RC6, RC7). Plan to cut approximately 0.5-1 page during final editing. Candidates for trimming: the cost weight sweep table (Table 5C) could move to supplementary; some Related Work text could be condensed.

5. **Consider a mini user study.** Even an informal study (5 colleagues diagnosing 3 ID switches with vs. without audit trail, measuring time and accuracy) would substantially strengthen the paper. This does not require IRB approval for an informal evaluation.

---

*End of Round 2 Review.*
