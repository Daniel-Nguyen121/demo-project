# XAI Specialist Review — AuditTrack v7
**Review type:** XAI Quality and Claims Review
**Reviewer role:** XAI Specialist
**Paper:** AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking (WACV 2027 target)
**Version reviewed:** v7 (AUDITTRACK_FULL_LATEX_v7.tex, 1523 lines)
**Review date:** 2026-04-25

---

## Overall Score: 5.5 / 10

**Overall verdict: Major revision required**

The framework's core technical contribution — reading explicit cost matrices from SORT-family trackers — is sound and genuinely useful. However, the XAI claims require substantial tightening. The paper oscillates between legitimate structural guarantees and overclaimed "the explanation IS the decision" rhetoric that the footnote on audit vs. tracker weights quietly undermines. The explanation hierarchy is inconsistently mapped between the spec document and the paper body. The faithfulness evaluation methodology has a significant gap for the multi-component case. The AUROC threshold and logistic regression choice are underjustified. These are fixable issues, but they require substantive revision, not cosmetic edits.

---

## Per-Item Verdicts

---

### 1. Structural Faithfulness Claim: "The explanation IS the decision"

**Verdict: MAJOR CONCERN — claim is overclaimed and partially self-undermined**

The paper asserts the structural faithfulness claim at least five times in the main text (Sec. 1 key insight, Sec. 1 contribution 2, Sec. 3.4 header "the explanation IS the decision," Sec. 3.4 first paragraph, and again in the conclusions). The claim is stated most forcefully at line 464: "Therefore, the explanation IS the decision."

**The problem:** The footnote on line 354 directly complicates this claim in a way the main text never resolves:

> "AuditTrack's effective weights ($w_k^T$) are the audit decomposition weights used for diagnostic comparison across trackers. They may differ from the tracker's internal association weights (e.g., DeepSORT uses $\lambda \approx 0$ internally, placing near-full weight on appearance). AuditTrack reads the actual cost matrix and applies its own analytical weights; the explanation reflects the per-component cost magnitudes, not the tracker's own weighting decision."

This footnote reveals something critical: for trackers like DeepSORT where $\lambda \approx 0$ (meaning the tracker effectively uses appearance-only for association), AuditTrack re-weights the decomposition using its own prior (IoU: 0.588, appearance: 0.412). The "dominant component" identified by AuditTrack may therefore differ from the dominant factor in the tracker's actual decision. In the extreme case, the tracker used appearance almost exclusively, but AuditTrack's decomposition — due to its analytical reweighting — could report IoU as co-dominant or even primary.

**The structural faithfulness guarantee applies to the cost component values (what was computed), but NOT to the weighting attribution (what drove the decision).** The paper never explicitly states this distinction. The phrase "the explanation IS the decision" is false in the weighting sense for at least some trackers (DeepSORT, StrongSORT) unless the paper clearly qualifies that "the decision" refers to the cost matrix values, not the final assignment weights.

**What is needed:**
- Revise the "the explanation IS the decision" claim to be precise: "the component cost values are read directly from the tracker's actual computation; the analytical weighting used for attribution comparison is AuditTrack's own framework-level weighting, which may differ from the tracker's internal weighting."
- Either move the footnote content to the main text in Sec. 3.4, or remove the footnote and acknowledge the limitation in the Discussion section.
- The positioning table (Table 1) claims AuditTrack is "Faithful by Constr." in the same row where SHAP is listed as "Approx." This comparison becomes strained when AuditTrack's attribution weights are not the tracker's own weights.

---

### 2. New 6-Mode Explanation Hierarchy (v7 B2)

**Verdict: MODERATE CONCERN — inconsistent mapping between spec and paper; mode names are confused**

The paper body (Sec. 3.3 "Plugin Taxonomy and Explanation Tiers") introduces a **4-tier framework** with Tier 1 (Native), Tier 2 (Stage-aware), Tier 3 (Proxy), and Tier 4 (Surrogate). However, the paper also refers to "Mode 1" through "Mode 6" at lines 424–427 without defining what each mode number corresponds to. A reader of the paper body alone cannot determine what Mode 2 or Mode 5 means.

The EXPLANATION_HIERARCHY.md document (the spec) defines six named modes:
- Mode 1: Direct Cost Decomposition
- Mode 2: Feature Contribution
- Mode 3: Stage-Aware Decomposition
- Mode 4: Plugin-Score Attribution
- Mode 5: Proxy Explanation
- Mode 6: Surrogate Behavioral Attribution

The paper body at lines 424–427 only briefly mentions "Mode 1 (direct cost decomposition)," "Mode 3 (stage-aware decomposition)," and "Mode 4 (plugin attribution)" — skipping Mode 2 (Feature Contribution) entirely in the main narrative. Mode 2 is substantive (it covers ReID feature-level attribution for DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT) and its omission creates a gap.

**Additional mapping confusion:** The paper's Sec. 3.3 uses "Tier 3 (Proxy)" and "Tier 4 (Surrogate)" for its four-tier framework, while the spec uses "Tier 3 (Proxy)" for Mode 5 and "Tier 4 (Post-hoc)" for Mode 6. The numbering is consistent, but the paper text also states "Tier~5 and Tier~6 modes are reserved for future non-SORT trackers" (line 413) — which contradicts the spec's own table, which has only 4 tiers and 6 modes. This confuses modes with tiers.

**Tracker applicability:** The paper does state which modes are active per tracker (lines 424–427), and this correctly covers all 7 validated trackers within Modes 1–4. Lines 413 and 427 correctly note that Modes 5–6 are future scope. This part is adequately communicated.

**What is needed:**
- Add a single concise table or enumeration in Sec. 3.3 or a dedicated subsection listing all 6 modes with their names, faithfulness tier, and tracker applicability. The spec's compatibility matrix (Mode × Tracker) is exactly this — condense it and include it in the paper.
- Remove the "Tier 5 and Tier 6" language at line 413 (there are only 4 tiers; 5 and 6 are mode numbers). Use consistent terminology throughout.
- Include Mode 2 (Feature Contribution) in the description, since it applies to 4 of 7 trackers and adds genuine explanatory richness beyond Mode 1.

---

### 3. Ablation Faithfulness Evaluation Methodology

**Verdict: MODERATE-TO-MAJOR CONCERN — valid intuition but methodologically incomplete for the multi-component case**

The ablation rate (AR) test is described as: identify the dominant cost component, zero its weight, renormalize remaining weights, re-run Hungarian, measure whether the match changes. This is a reasonable adaptation of the XAI sanity check tradition (Adebayo et al., 2018) to the association domain.

**What works:** For single-component trackers (SORT, ByteTrack, OC-SORT — where IoU is the only component), zeroing IoU means zeroing all cost information. Re-running Hungarian on a zero matrix produces arbitrary/uniform assignments, so all matches would change. AR would be ~1.0 trivially for these trackers. The paper needs to stratify AR by tracker type and explicitly flag that single-component ablation is degenerate.

**What is problematic:**

(a) **Circular dominance claim.** The dominant component is identified as $\arg\max_k(w_k \cdot C_k)$, then its weight is zeroed and the assignment is re-run. But the dominant component is defined relative to AuditTrack's analytical weights, not the tracker's internal weights. For DeepSORT with $\lambda \approx 0$, AuditTrack assigns $w_{\text{app}} = 0.412$ — which may or may not correspond to "dominant" under the tracker's actual weighting. Thus, the ablation tests AuditTrack's dominance criterion, not the tracker's actual decision criterion.

(b) **Non-locality of Hungarian.** The paper acknowledges this in the Discussion (lines 851–856): "the global assignment may be influenced by costs of other pairs—changing one pair's cost can cascade through the entire assignment." The ablation re-runs the full Hungarian (correct), but this means AR measures sensitivity at the assignment level, not at the per-pair cost level. A match that changes under ablation may change because of cascading effects in other pairs, not because the dominant factor for that specific pair was truly dominant. The paper does not disentangle these two effects.

(c) **Degenerate behavior at small margins.** The paper proposes stratifying by decision margin (pairs with margin < 0.1 "should be more sensitive to ablation"). This is the right diagnostic, but the expected behavior should be stated more carefully: near-zero-margin pairs will change under almost any perturbation, not specifically because the dominant component was correctly identified. High-margin pairs provide a cleaner test of dominance.

(d) **No baseline for AR.** The comparison baselines in Table 2 include "uniform attribution" (AR = 0.00) and "random attribution," but without knowing the expected AR under a random dominance assignment, it is impossible to interpret a specific AR value (e.g., AR = 0.55) as evidence for or against faithfulness. A permutation baseline (randomly selecting which component to ablate rather than the claimed dominant one) would cleanly test whether the dominant label adds information.

**What is needed:**
- Add a permutation baseline to the AR experiment: ablate a randomly chosen non-dominant component instead of the claimed dominant one, and compare the two AR values. If dominant-component ablation yields significantly higher AR than random-component ablation, the dominance claim is validated.
- Exclude or separately report IoU-only trackers in the AR metric, since their ablation is degenerate.
- Add a brief analysis of how many AR changes are attributable to the specific pair vs. cascade effects (e.g., compare AR at the single-pair level by using a 1×M submatrix instead of the full N×M matrix for a targeted test).

---

### 4. Cause-Prediction AUROC: Threshold and Model Choice

**Verdict: MODERATE CONCERN — threshold is underjustified; logistic regression is acceptable but the framing needs tightening**

**The AUROC threshold (> 0.65):** The paper states: "Target: AUROC > 0.65, confirming that the taxonomy captures real failure structure rather than noise." This threshold is presented without justification. For a 5-fold CV binary classification task predicting IDSW events:

- AUROC = 0.50 corresponds to a random classifier.
- AUROC = 0.65 is only modestly above random (+30% above chance improvement).
- For a task where the features are directly derived from the audit signals (i.e., the taxonomy was designed to explain exactly these events), AUROC = 0.65 is a low bar. The taxonomy might be nearly perfectly designed for the task, in which case AUROC > 0.65 is trivially easy to achieve and therefore uninformative.
- Alternatively, if AUROC stays near 0.65 despite the taxonomy being designed for this task, it would suggest the taxonomy is poorly calibrated — which is a problem, not a success.

The threshold needs to be motivated by either: (a) a reference to similar classification tasks in the XAI literature with a comparable baseline, or (b) a power analysis, or (c) acknowledgment that 0.65 is the minimum below which the taxonomy would be considered uninformative, with a discussion of what higher values (e.g., 0.75, 0.85) would indicate.

**Logistic regression as the model:** This is acceptable and even preferable to complex models for this validation. The choice of a simple model prevents overfitting and ensures that AUROC reflects taxonomy quality rather than model expressiveness. However, the paper should state why logistic regression was chosen (interpretability, no additional feature engineering, linear separability assumption). It should also report: whether the IDSW prediction task is balanced (IDSW vs. non-IDSW frames likely has severe class imbalance) and whether AUROC-ROC or AUROC-PR was used. For highly imbalanced tasks, AUROC-ROC can be misleadingly optimistic; precision-recall AUC would be more informative.

**The feature construction is underspecified.** The paper says "a logistic regression trained on binary failure-category features (one per category)." This implies each of the 11 categories is a binary feature (error was assigned to this category: yes/no), and the prediction target is IDSW occurrence. But the same events that are classified as IDSW by TrackEval are what the taxonomy is being applied to — this risks leakage. The taxonomy categories are applied after error detection; the prediction target is the error itself. Clarification of the exact feature construction and whether the taxonomy labels are computed before or after error detection is essential to rule out circular evaluation.

---

### 5. CBM Analogy

**Verdict: MODERATE CONCERN — analogy is philosophically apt but technically imprecise in three ways**

The paper cites CBMs (Koh et al., 2020) as the philosophical precedent for AuditTrack's structural faithfulness claim. This is a reasonable high-level analogy: in CBMs, human-interpretable concepts are the intermediate representation, so "the explanation is the computation." The paper makes this connection at lines 101, 157–158, 178, and 227–228.

**Where the analogy holds:** Both frameworks achieve structural faithfulness by ensuring that the explanatory representation is the actual computational representation, not a post-hoc approximation. In CBMs, the concept bottleneck layer IS the prediction pathway. In AuditTrack, the cost components ARE the association pathway.

**Where the analogy breaks down:**

(a) **No human-defined concept annotations.** CBMs require human-labeled concepts at training time. AuditTrack reads machine-defined cost terms (IoU distance, cosine appearance distance) that are not human-defined concepts in the CBM sense. The paper acknowledges this (line 158: "CBMs target classification and require concept annotations at training time"), but then treats this as a mere scope difference. In fact, the alignment between "cost components" and "human-interpretable concepts" is assumed rather than demonstrated. IoU distance is interpretable to experts, but not to the lay practitioners mentioned in the regulatory compliance framing. The paper should be more explicit that its "concepts" are engineering-defined metrics, not human-validated concepts.

(b) **Relational vs. categorical decision.** CBMs explain a categorical classification output (a single label prediction). AuditTrack explains a bipartite matching decision — a combinatorial, non-local assignment. The "concept" in CBM leads directly to a class prediction; the "cost component" in AuditTrack is one factor in a global optimization. The paper acknowledges the non-locality issue in the Discussion but should note it explicitly when the CBM analogy is introduced in Sec. 1 and Sec. 2.2.

(c) **Concept completeness.** In CBMs, concept completeness (whether the concepts are sufficient to predict the label) is a known concern (Yeh et al., 2020 — this reference is missing). AuditTrack's "completeness" metric (CP in Table 2) — fraction of matches where a single component accounts for >50% of cost — is a different and weaker notion. It measures whether one component dominates the cost, not whether the cost components together fully explain the assignment outcome. For cases where CP is low (no dominant component), the explanation is genuinely incomplete. The paper should not conflate AuditTrack's CP metric with CBM concept completeness.

**What is needed:**
- In Sec. 1 (key insight) and Sec. 2.2, add a one-sentence qualification: "Unlike CBMs, cost components are engineering-defined rather than human-annotated, and the decision is combinatorial rather than categorical."
- Add the Yeh et al. (2020) reference on CBM completeness to contextualize AuditTrack's completeness metric.
- Ensure the CBM analogy is not used to imply that AuditTrack's explanation completeness matches CBM-level completeness.

---

### 6. Proxy Attribution (Tier 3): Boundary between Faithful and Approximate

**Verdict: MODERATE CONCERN — boundary is inadequately communicated in the paper body; the spec is clearer**

The paper correctly identifies that BoT-SORT and Deep OC-SORT have Tier 3 (proxy) components: CMC/ECC for BoT-SORT and observation-centric momentum (OCM) for Deep OC-SORT. These are listed in Sec. 3.3 (lines 410–412). However, the main text continues to assert "all seven validated trackers use only Tier 1 and Tier 2 components — structural faithfulness is preserved across the full tracker set" (line 406).

**This is contradictory.** The plugin tier profile on line 410 explicitly assigns Tier 3 (proxy) to BoT-SORT (CMC/ECC) and Deep OC-SORT (OCM). Yet line 406 claims all seven trackers maintain structural faithfulness. The explanation in the EXPLANATION_HIERARCHY.md spec is clearer: CMC and OCM modify track bounding box positions before the cost is computed, so the cost matrix values themselves remain readable — what is Tier 3 is the *plugin attribution* (estimating how much CMC changed the cost), not the cost matrix itself.

However, the paper body never explains this distinction. A reader of the paper who sees "BoT-SORT: IoU + appearance (T1); Stage-2 IoU (T2); CMC/ECC (T3 proxy)" reasonably concludes that BoT-SORT has some non-faithful components, contradicting the claim that "structural faithfulness is preserved across the full tracker set."

**The fix is straightforward but important:** The paper must clarify that the Tier classification refers to the faithfulness of the *plugin attribution* (Mode 4 Plugin-Score Attribution), not of the cost matrix values themselves. The cost matrix for BoT-SORT is always fully readable (Tier 1/2); only the attribution of the CMC plugin's effect on that cost requires proxy estimation (Tier 3). This is a materially different claim.

In the Structural Faithfulness section (Sec. 3.4), the paper states: "This distinction is important: the cost decomposition layer carries a structural guarantee, while the failure attribution layer carries an empirical one." This is a good start, but it does not address the Tier 3 plugin attribution case. A third level is needed: the cost decomposition is structurally faithful (Tier 1/2), plugin attribution for input-transforming plugins is empirically validated but approximate (Tier 3), and failure attribution carries empirical guarantees from the AUROC validation.

**What is needed:**
- Revise the claim at line 406 to: "All seven trackers' cost matrices are accessible at Tier 1 or Tier 2; only plugin attribution for input-transforming components (CMC/ECC in BoT-SORT, OCM in Deep OC-SORT) falls to Tier 3 (proxy estimate)."
- Add a clear sentence in Sec. 3.4 (Structural Faithfulness) that the three-level faithfulness hierarchy is: (1) cost component values — structural; (2) dominant-component attribution for input-transforming plugins — empirical/proxy; (3) failure cause attribution — empirical/AUROC-validated.

---

### 7. Quantitative Prediction: DanceTrack/MOT17 ≥2× IDSW Ratio

**Verdict: MODERATE CONCERN — falsifiable and motivated, but the specific threshold needs justification and the evaluation setup has gaps**

The falsifiable prediction at lines 786–787 states: "the ratio of appearance-related IDSW failures to total IDSW failures should be at least 2× higher for DeepSORT on DanceTrack compared to MOT17."

**What works:** The prediction is specific (2× ratio), involves a concrete comparison (DanceTrack vs. MOT17), targets a specific tracker (DeepSORT), and is grounded in the architectural reasoning that DanceTrack's high appearance similarity should expose appearance model weaknesses. This is genuinely falsifiable and testable. It is one of the paper's strongest XAI contributions — a prediction derived from framework-level reasoning that can be confirmed or disconfirmed by the experiments.

**What needs work:**

(a) **The 2× threshold is arbitrary.** Why 2× and not 1.5× or 3×? The choice is not grounded in a prior distribution of appearance-related IDSW rates on MOT17 or any base rate argument. If the MOT17 baseline rate of appearance-related IDSW for DeepSORT is, say, 5%, then 2× (10%) is a very modest prediction. If it is 30%, then 2× (60%) implies appearance ambiguity dominates DeepSORT's failures on DanceTrack — which would itself be a remarkable finding requiring careful discussion.

(b) **No reporting of the actual result.** All relevant cells in Table 2 (failure profiles) are marked \tbd{}. The prediction is stated but not evaluated. For a venue submission, the prediction must be accompanied by the result. A falsifiable prediction that remains untested is not a contribution — it is a placeholder.

(c) **The prediction concerns DeepSORT only.** An analogous prediction for SORT (which also lacks appearance features and should therefore show a consistent pattern) would strengthen the theory by providing a within-architecture control.

(d) **The chi-squared test mentioned at line 784** is appropriate for testing whether failure distributions are statistically distinguishable across trackers, but the paper does not specify: the null hypothesis, the expected cell counts (relevant for chi-squared validity), or what the degrees of freedom would be. The test specification needs to be complete.

---

## Top 3 XAI Concerns

### Concern 1 (Most Critical): Audit weights vs. tracker weights — the "IS the decision" claim is overclaimed

The footnote at line 354 reveals that AuditTrack applies its own analytical weights ($w_k^T$) that may differ substantially from the tracker's internal weights. For DeepSORT with $\lambda \approx 0$, the tracker's actual decision is driven almost entirely by appearance, but AuditTrack's decomposition assigns only 41.2% weight to appearance. The "dominant component" label produced by AuditTrack could therefore misattribute the causal driver of the assignment decision. This directly undermines the core claim "the explanation IS the decision" as stated five times in the paper. The claim must be qualified: the explanation IS the cost component values; the attribution weights are AuditTrack's own analytical framework weights, which may differ from the tracker's decision weights.

This is not a fatal flaw — it is a legitimate design choice (cross-tracker comparability requires a unified weighting scheme). But it must be disclosed prominently, not buried in a footnote.

### Concern 2 (High Importance): Ablation faithfulness lacks a permutation baseline and handles single-component trackers incorrectly

For IoU-only trackers (SORT, ByteTrack, OC-SORT), zeroing the sole cost component trivially changes all assignments. AR = ~1.0 for these trackers is not evidence of faithful explanation; it is a mathematical consequence of having no cost information. These trackers must be excluded or separately reported. For multi-component trackers, the ablation needs a permutation baseline (ablate a randomly selected non-dominant component) to demonstrate that dominance identification adds information beyond chance. Without this baseline, a reported AR value (e.g., 0.62) cannot be interpreted as evidence for or against the faithfulness of the dominance claim.

### Concern 3 (High Importance): Tier 3 proxy boundary is stated inconsistently in the paper

The paper simultaneously claims "structural faithfulness is preserved across the full tracker set" (line 406) and lists BoT-SORT and Deep OC-SORT as having Tier 3 (proxy) components (lines 410–411). This contradiction will be caught by any careful reviewer. The resolution exists (cost matrix values are always Tier 1; only plugin attribution for input-transforming components is Tier 3) but it is not stated in the paper. Without the clarification, the structural faithfulness claim appears to contradict the tracker tier profiles in the same paragraph.

---

## Secondary XAI Observations (Not Top 3 but Requiring Attention)

- **Mode 2 (Feature Contribution) is defined in the spec but absent from the paper body.** For 4 of 7 trackers, Mode 2 provides per-dimension ReID feature attribution beyond the aggregate appearance cost. This is a meaningful explanation enrichment that the paper omits. It should be included, even briefly.

- **The AUROC target of 0.65 needs either a prior reference or acknowledgment that it is a minimum-information threshold, not a quality benchmark.** Any higher values found empirically should be contextualized.

- **The logistic regression features risk circular evaluation.** The taxonomy is designed to explain IDSW events, and the features are the taxonomy labels for those events. The paper should clarify that failure attribution labels are computed for a held-out event set that the taxonomy design did not see.

- **The case study (Sec. 4.4) uses \tbd{} for all quantitative results.** A case study with no numbers is a narrative placeholder, not a validated demonstration. The XAI value of the framework is directly demonstrated here — filling in the numbers is essential.

- **No inter-annotator agreement is reported** for the failure taxonomy, despite being mentioned in the metric definition at line 519 ("inter-annotator agreement"). If human annotation was used to ground the taxonomy, the agreement metric is a critical validity check. If it was not, the mention should be removed.

- **The Hungarian non-locality limitation** is properly acknowledged in the Discussion (Sec. 5) and is appropriately framed as an open problem. This is a strength of the paper's self-critique.

- **ClarityTrack citation (line 173):** The citation format "ClarityTrack Authors" is not a valid academic citation. This needs a real author list, and the claim that it provides "environment-level transparency but not per-assignment cost decomposition" needs to be verified against the actual paper.

---

## Summary Assessment

| Focus Area | Verdict | Severity |
|---|---|---|
| 1. Structural faithfulness / "IS the decision" claim | Overclaimed; audit weights ≠ tracker weights | Major |
| 2. 6-mode hierarchy description | Inconsistent tier/mode terminology; Mode 2 missing from body | Moderate |
| 3. Ablation faithfulness methodology | Degenerate for single-component trackers; missing permutation baseline | Moderate-Major |
| 4. Cause-prediction AUROC | Threshold unjustified; class imbalance unaddressed; circular evaluation risk | Moderate |
| 5. CBM analogy | Philosophically apt; technically imprecise on concept type and completeness | Moderate |
| 6. Tier 3 proxy boundary | Contradicts Tier 1/2 faithfulness claim in same paragraph | Moderate |
| 7. DanceTrack ≥2× IDSW prediction | Falsifiable and well-motivated; threshold unjustified; result TBD | Moderate |

**Score: 5.5 / 10**

The framework idea is sound and the paper is better organized than v6. The fundamental XAI contribution — reading explicit cost matrices for structurally faithful association explanations — is valid and novel for the MOT domain. However, the overclaimed "IS the decision" rhetoric (when audit weights diverge from tracker weights), the degenerate ablation methodology for single-component trackers, the Tier 3 contradiction, and the unpopulated experimental tables constitute weaknesses that prevent acceptance in the current state.

The revisions needed are concrete and achievable. With a precise qualification of the structural faithfulness claim, a permutation baseline for AR, resolution of the Tier 3 contradiction, populated experimental results, and tightened AUROC framing, this paper could reach 7.5–8/10 XAI quality.

**Verdict: Major revision required.**
