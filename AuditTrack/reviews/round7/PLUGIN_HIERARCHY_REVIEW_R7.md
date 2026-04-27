# Plugin Taxonomy and Explanation Hierarchy Review — Round 7
**Reviewer role:** Plugin and Explanation Hierarchy Reviewer
**Paper:** AuditTrack v7 — `AUDITTRACK_FULL_LATEX_v7.tex`
**Supporting design documents reviewed:**
- `method/PLUGIN_TAXONOMY_DESIGN.md`
- `method/EXPLANATION_HIERARCHY.md`
- `method/weighting/WEIGHTING_POLICY_V2.md`

**Date of review:** 2026-04-25

---

## Score: 5 / 10

The v7 plugin/hierarchy additions are partially successful. The four-tier framework is a genuine conceptual contribution and its integration into the paper is logically sound in outline. However, the additions have three serious problems that prevent a higher score: (1) the paper collapses a 6-mode explanation hierarchy into 4-tier tier labels, creating terminology that does not match the design documents; (2) the "10 plugin categories with tier assignments" described in the mission brief do not appear in the paper as a table or structured list — the paper gives only per-tracker bullet points; and (3) the stage-aware note referenced in the mission is absent from the paper body (it does not appear in Section 3.2 or elsewhere as a per-stage weight claim). Each finding is detailed below.

---

## Per-Addition Assessment

### 1. Plugin Taxonomy Subsection (Section 3.4, new in v7)

**What the paper contains (lines 390–413):**
A two-paragraph subsection defining "plugin" conceptually, followed by four bullet-point tier definitions, then five per-tracker bullet points listing tier assignments. No table of 10 plugin categories.

**Clarity of the 4-tier framework definitions:**
The tier definitions are brief but readable. Tier 1 (Native), Tier 2 (Stage-aware), Tier 3 (Proxy), Tier 4 (Surrogate) are each given in one sentence with a faithfulness qualifier. A general reader can understand the spectrum: Tier 1 = explanation IS the computation; Tier 4 = explanation is an approximation. This is sufficient for a WACV paper. However:

- **No explicit "decreasing faithfulness" framing.** The paper lists the four tiers as bullet points but never states "this represents a decreasing gradient of structural faithfulness." Without this one sentence, non-XAI readers — the expected majority at WACV — will not understand why the ordering matters. The design document (WEIGHTING_POLICY_V2.md and EXPLANATION_HIERARCHY.md) makes this explicit; the paper does not.
- **The table of 10 plugin categories is missing from the paper entirely.** The design document PLUGIN_TAXONOMY_DESIGN.md defines 10 named plugins (IoU/Distance, Appearance/ReID, Kalman Motion, Confidence Gating, Camera Motion Compensation, Confidence-Threshold Gating, Mahalanobis Gating, Cascade Matching, NSA Kalman, Feature Gallery Management) with individual tier assignments, rationales, and per-tracker breakdowns. None of this appears in the paper. The mission review brief calls for checking "the table of 10 plugin categories with tier assignments" — that table does not exist in the submitted LaTeX. The paper offers only per-tracker tier bullet points (5 bullets, not 10 plugin rows). This is a significant gap between the design spec and the paper.
- **Does the subsection add scientific content beyond Table 1 (cost component availability)?** Partially. Table 1 shows which trackers have which cost components. The plugin taxonomy adds tier/faithfulness classification to those components. However, because the paper's per-tracker bullets overlap heavily with Table 1's rows, a reader may see it as duplicative. The taxonomy would add clear incremental value if it appeared as a structured table cross-referencing the 10 design-document plugins against their tiers. Without that table, the "new scientific content" is modest.

**Assessment: Partially implemented. The 4-tier framework is defined but the supporting plugin-category table from the design spec is not present in the paper. The subsection is thin relative to what the design documents specify.**

---

### 2. Explanation Hierarchy Paragraph (Section 3.4 / Audit Engine Section 3.5)

**What the paper contains (lines 424–427 in the Audit Engine subsection):**
Four sentences describing Mode 1, Mode 3, Mode 4, and Modes 5–6 reservation. Mode 2 (feature contribution) is entirely absent from the paper text.

**Are the 6 modes clearly distinct?**
No. The paper text never numbers the modes explicitly as "6 modes." The design document EXPLANATION_HIERARCHY.md defines a structured 6-mode hierarchy. The paper reduces this to:
- Mode 1: named and described.
- Mode 2: not mentioned at all in the paper.
- Mode 3: named "stage-aware decomposition."
- Mode 4: named "plugin attribution."
- Modes 5–6: grouped as "reserved for future work."

A reader of the paper alone cannot understand the 6-mode system. The distinction between Mode 2 (feature contribution — breaking the appearance cost into per-dimension contributions) and Mode 4 (plugin-score attribution — estimating before/after plugin cost delta) is non-trivial and scientifically interesting, but Mode 2 is invisible in the paper. This is a genuine omission: Mode 2 is scientifically novel (it constitutes a direct mathematical decomposition of the cosine distance without a surrogate model, maintaining Tier 1 faithfulness) and should appear in the paper.

**Is the statement "All 7 trackers operate within Modes 1-4; Modes 5-6 arise only for architectures beyond scope" present in the paper?**
Not in that exact form. The paper says "Tier 5 and Tier 6 modes are reserved for future non-SORT trackers with partially or fully learned cost functions" (line 413), and the Audit Engine section says "Modes 5–6 for non-SORT trackers are reserved for future work." This is semantically equivalent but not stated as explicitly as the mission brief implies. The statement as written in the paper correctly excludes Modes 5–6 for the 7 validated trackers. The claim is correct, but its placement (at the end of a bullet list, then buried in the Audit Engine section) reduces its impact.

**The terminology mismatch between "Tiers" and "Modes" creates confusion.** The plugin taxonomy subsection (Section 3.4) uses Tier 1/2/3/4 to describe plugin access faithfulness. The Audit Engine section uses Mode 1/2/3/4/5/6 to describe explanation generation methods. These are different classification axes in the design documents (EXPLANATION_HIERARCHY.md Table 1.2 shows tiers mapped to modes, but non-uniformly — e.g., Tier 2 maps to Mode 3 and also Mode 4 partially). The paper merges these two systems without distinguishing them, and in Section 3.4 writes "Tier 5 and Tier 6 modes," mixing both terminologies in a single phrase. A reviewer unfamiliar with the design spec will read "Tiers" and "Modes" as synonyms, which they are not.

**Assessment: Incomplete and internally inconsistent with the design document. Mode 2 (feature contribution) is missing. The Tier/Mode terminology conflation is a latent source of reviewer confusion. The statement about 7 trackers operating within Modes 1–4 is present but weakly positioned.**

---

### 3. Stage-Aware Decomposition Note (Section 3.2 Adapter Section)

**What the mission brief specifies:**
"Is the per-stage weight claim ('Stage 1 uses full capability-aware weights, Stage 2 is IoU-only') stated clearly?"

**What the paper contains:**
The explicit per-stage weight claim "Stage 1 uses full capability-aware weights, Stage 2 is IoU-only" does NOT appear anywhere in the paper. The search for such a claim yielded no matches in the LaTeX source. The paper discusses multi-stage trackers and stage-aware decomposition in: (a) the Audit Abstraction Layer section where it notes "the interface also exposes the number of assignment stages" (line 310); (b) the Adapter section which states "hook injection (ByteTrack, BoT-SORT): a post-step hook captures Stage-1 and Stage-2 cost matrices" (line 382); (c) the Audit Engine section (lines 425, 429); and (d) the per-tracker bullet list under the plugin taxonomy (e.g., "BoT-SORT: IoU + appearance (T1); Stage-2 IoU (T2)").

The per-tracker bullet for BoT-SORT does implicitly communicate the claim — BoT-SORT Stage 1 has Tier 1 IoU + Tier 1 appearance, while Stage 2 has Tier 2 IoU only — but the claim is never stated in a unified declarative sentence. The WEIGHTING_POLICY_V2.md document states this precisely in its worked example (Section 4.3): "Stage 1: S = {iou, appearance}, Stage 2: S = {iou}." That precision does not appear in the paper.

**Does the absence/weak statement contradict anything else in the paper?**
No contradiction is created, but there is an implicit tension: the paper (Section 3.3 Adapters, footnote 1) states that "weights collapse to two configurations: IoU-only and IoU+appearance" based on the entire tracker's component set. This is the v1 weighting policy view. The v2 stage-aware view (that BoT-SORT has IoU-only weights in Stage 2) is actually more nuanced than this footnote implies. The footnote's two-configuration claim is not wrong (it reflects the v1 per-tracker view) but it is in mild tension with the richer per-stage view described in the plugin taxonomy. The footnote should caveat that stage-aware trackers have per-stage weight vectors, not a single tracker-level vector.

**Assessment: The stage-aware note as envisioned in the mission brief is absent from Section 3.2. Its content is distributed implicitly across several sections but never stated as a clear, unified claim. This weakens the coherence of the weighting policy discussion.**

---

## Internal Consistency Check

### Finding IC-1: Section 3.4 (Plugin Taxonomy) vs. Section 3.3 (Structural Faithfulness) — Reference Check

Section 3.4 defines four tiers of plugins. Section 3.3 (Structural Faithfulness) defines two levels of explanation fidelity: "Structural faithfulness" (applies to cost decomposition) and "Empirical faithfulness" (applies to failure attribution). This two-level framework in Section 3.3 was written before the four-tier taxonomy in Section 3.4.

**Inconsistency:** Section 3.3 states "We distinguish two levels of explanation fidelity." Section 3.4 then adds a four-tier framework with three levels of faithfulness (structural, empirical, approximation). These do not contradict each other — the Section 3.3 binary distinction can be viewed as a coarsening of the four-tier framework — but a reader will notice that Section 3.3 says "two levels" while Section 3.4 implies four. This appears contradictory without a bridging sentence.

**Required fix:** Section 3.3 should either be updated to acknowledge the four tiers introduced in 3.4 (noting that the two-level binary is a simplification), or a sentence in Section 3.4 should explicitly map the four tiers onto the two fidelity levels: "Tiers 1 and 2 correspond to structural faithfulness (Section 3.3); Tiers 3 and 4 correspond to empirical/post-hoc faithfulness."

### Finding IC-2: "All 7 trackers use only Tier 1 and Tier 2" — Correctness

The paper (line 406) states: "All seven validated trackers use only Tier 1 and Tier 2 components---structural faithfulness is preserved across the full tracker set."

However, the per-tracker bullets immediately below list:
- **BoT-SORT:** "CMC/ECC (T3 proxy)"
- **Deep OC-SORT:** "observation-centric momentum (T3 proxy)"

This is a direct internal contradiction within Section 3.4: the paragraph says "only Tier 1 and Tier 2," while the bullets two lines later list Tier 3 components for BoT-SORT and Deep OC-SORT. This will be caught by any careful reviewer and constitutes a factual error or a framing mistake.

The design documents are consistent on this point: EXPLANATION_HIERARCHY.md (Section 1.2 and 1.4) states Modes 1–4 maintain structural faithfulness, and PLUGIN_TAXONOMY_DESIGN.md classifies CMC/ECC and OCM as Tier 3 (Proxy). The paper's claim that "structural faithfulness is preserved" may intend to assert that the audit framework's core structural claim (Tier 1 and Tier 2) covers the majority of each tracker's cost structure, with Tier 3 as additional estimated attribution — but this nuance is not communicated. As written, the sentence is false.

**Required fix:** Change "All seven validated trackers use only Tier 1 and Tier 2 components" to something like: "The primary cost decomposition for all seven trackers operates at Tier 1 or Tier 2, preserving structural faithfulness for the main association decision. BoT-SORT and Deep OC-SORT additionally employ Tier 3 proxy estimation for their CMC and OCM plugins respectively."

### Finding IC-3: 4-Tier Framework Alignment Across Documents

The four tiers are defined identically across the paper (Section 3.4), WEIGHTING_POLICY_V2.md (Section 2.1), and implicitly in EXPLANATION_HIERARCHY.md (Section 1.2 table). The tier names (Native, Stage-aware, Proxy, Surrogate) are consistent. The definitions are consistent. The tier assignment for the 7 trackers is consistent: SORT/DeepSORT/OC-SORT use T1; ByteTrack uses T1/T2; BoT-SORT uses T1/T2/T3; StrongSORT uses T1/T2/T3 (NSA Kalman is T4 in the design doc but T3 in the paper's "StrongSORT: IoU + appearance (T1); cascade matching (T2)" bullet — NSA Kalman is omitted from the paper's per-tracker list entirely).

**Inconsistency IC-3a:** The design document PLUGIN_TAXONOMY_DESIGN.md classifies NSA Kalman (Plugin 9) as Tier 4 (Surrogate). The EXPLANATION_HIERARCHY.md lists Mode 4 (Plugin-Score Attribution) as available for StrongSORT with "ECC+NSA." The paper's per-tracker bullet for StrongSORT reads "IoU + appearance (T1); cascade matching (T2)" — NSA Kalman is not mentioned. The paper's Audit Engine section (line 426) mentions "NSA-Kalman" as a Mode 4 plugin for StrongSORT. There is inconsistency in how NSA Kalman's tier is communicated: Tier 3 in EXPLANATION_HIERARCHY.md's tier table (Mode 4 is listed as Tier 1/2), Tier 4 in PLUGIN_TAXONOMY_DESIGN.md, and absent from the paper's per-tracker bullet.

**Inconsistency IC-3b:** The per-tracker bullet for the paper lists "BoT-SORT: Stage-2 IoU (T2)" — this implies that BoT-SORT Stage 2 is IoU-only, which is consistent with WEIGHTING_POLICY_V2.md (Section 4.3 worked example). However, the paper does not explain *why* Stage 2 is IoU-only (BoT-SORT drops appearance for distant/unmatched tracks in Stage 2). Without this explanation, the "(T2)" label is cryptic.

### Finding IC-4: Mode 2 (Feature Contribution) Omission

Mode 2 is listed in the design documents as available for DeepSORT, BoT-SORT, StrongSORT, and Deep OC-SORT. It is Tier 1 (structural). It is scientifically novel (mathematical decomposition of cosine distance without a surrogate). It is absent from the paper. This is not an internal inconsistency — the paper simply does not mention it — but it represents a missed opportunity for a contribution claim and creates a gap between the design documents and the paper.

### Finding IC-5: "Tier 5 and Tier 6 modes" — Terminology Mix

Line 413 reads: "Tier 5 and Tier 6 modes are reserved for future non-SORT trackers." The design system has 4 tiers (T1–T4) and 6 modes (M1–M6). "Tier 5 and Tier 6" do not exist in the design taxonomy. The intended meaning is "Modes 5 and 6." This is a terminology error introduced by collapsing the Tier/Mode distinction. The Audit Engine section correctly uses "Modes~5--6" (line 427), making the discrepancy visible within the same section.

---

## Faithfulness Gradient Communication

**Finding FG-1:** The paper does not contain a sentence that explicitly states the faithfulness gradient "Tier 1 → Tier 4 = decreasing structural faithfulness." For XAI specialists reading the paper, the gradient is implied. For the WACV audience (predominantly tracking practitioners, not XAI specialists), this will not be obvious. The design documents are explicit on this point. A single sentence — "Moving from Tier 1 to Tier 4, explanations become progressively less structurally faithful, trading off direct cost readout for estimated or post-hoc attribution" — would close this gap.

**Finding FG-2:** The paper uses the term "structurally faithful" correctly and consistently in Sections 3.3 and 3.4. The faithfulness concept is well-established by Section 3.3 before it is applied in Section 3.4. This ordering is correct.

**Finding FG-3:** The paper correctly identifies that for the 7 validated trackers, structural faithfulness is (mostly) preserved — the caveat being the IC-2 error above. If IC-2 is fixed, the faithfulness communication becomes accurate.

---

## Value Add vs. Complexity Cost

### Plugin Taxonomy Subsection

**Value add:** Medium. The four-tier classification provides a vocabulary for understanding what type of explanation the audit produces for each component. It positions AuditTrack relative to the XAI faithfulness literature (post-hoc vs. structural). It enables the paper to make a precise claim: "the association explanation IS the computation for Tier 1/2 components." This is a meaningful addition.

**Complexity cost:** Low-to-medium. The subsection is about 200 words in a two-column WACV format, which is modest. The main cost is the introduction of new terminology (4 tier names + 6 mode numbers) that must be tracked by the reader across multiple sections. Given that the tiers and modes are not consistently distinguished (IC-5), the complexity burden currently exceeds the value delivered.

**Recommendation: Keep in main paper with corrections.** Fix IC-2 (the "only T1 and T2" false statement), add the decreasing-faithfulness gradient sentence, add a bridging sentence to Section 3.3, and resolve the Tier/Mode terminology (either consolidate to one system or define both clearly). If the 10-plugin table from the design document can be compressed into a 5-row table showing the tier assignment of the 5 most diagnostically interesting plugins, add it — this would materially increase the scientific value of the subsection without adding much space. Without the table, the subsection is "a taxonomy without the taxonomy items."

### Explanation Hierarchy Paragraph

**Value add:** Low as currently written. The four sentences about Mode 1/3/4/5–6 in the Audit Engine section do not constitute a structured explanation hierarchy — they read as implementation notes. The omission of Mode 2 removes the most novel element. The Tier/Mode confusion (IC-5) undermines the presentation.

**Complexity cost:** Low (four sentences). But those four sentences add a new labeling system (Mode numbers) that appears nowhere else in the paper except these four lines, increasing reader cognitive load without proportional scientific payoff.

**Recommendation: Revise or move to supplementary.** Two options:
- **Option A (keep + expand):** Dedicate a full paragraph to the 6-mode hierarchy: define each mode in one sentence, state which trackers support which modes, and present the compatibility matrix from EXPLANATION_HIERARCHY.md Section 2.2 as a compact table (6 rows × 7 columns, fitting in one column). This would be genuine scientific content that differentiates AuditTrack from prior work.
- **Option B (move):** Move the mode descriptions to a supplementary section. In the main paper, retain only "The audit engine produces explanations at up to four levels of granularity and faithfulness; details are in Appendix X." This reduces complexity without omitting the content.
- Option A is preferred if space allows; Option B if the paper is at the 8-page limit.

### Stage-Aware Decomposition Note

**Value add:** Medium-to-high. The per-stage weight claim (Stage 1 uses {iou, appearance} weights, Stage 2 uses IoU-only) is substantive: it explains why Stage 2 explanations are structurally simpler than Stage 1, and it grounds the experimental results in Block 7 (Table `tab:stage_analysis`). The claim is currently implicit in per-tracker bullets but not stated as a unified claim.

**Complexity cost:** Low (one sentence in Section 3.2 or the capability-aware weighting paragraph).

**Recommendation: Keep in main paper.** Add one explicit sentence in the capability-aware weighting paragraph (Section 3.3 Adapters) stating: "For multi-stage trackers, the effective weight vector is stage-specific: Stage 1 of BoT-SORT applies full capability-aware weights $\{w_{\text{iou}}^{T,1}=0.588, w_{\text{app}}^{T,1}=0.412\}$, while Stage 2 falls back to IoU-only ($w_{\text{iou}}^{T,2}=1.0$) because appearance features are not used in the fallback pass." This directly grounds the footnote about weight configurations (which currently only describes the v1 per-tracker view) in the stage-aware v2 reality.

---

## Summary of Inconsistencies Requiring Correction Before Submission

| ID | Location | Issue | Severity |
|----|----------|-------|---------|
| IC-1 | Sec 3.3 vs. Sec 3.4 | Two-level fidelity (Sec 3.3) vs. four-tier framework (Sec 3.4): missing bridging sentence | Medium |
| IC-2 | Sec 3.4, line 406 | "All seven trackers use only Tier 1 and Tier 2" contradicts T3 bullets for BoT-SORT, Deep OC-SORT | High — factual error |
| IC-3a | Sec 3.4 per-tracker bullets | NSA Kalman (StrongSORT) absent from per-tracker tier list; tier assignment inconsistent across design docs | Medium |
| IC-3b | Sec 3.4 per-tracker bullets | BoT-SORT Stage-2 IoU (T2) label unexplained for readers | Low |
| IC-4 | Sec 3.4/3.5 | Mode 2 (feature contribution) entirely absent from paper; scientifically interesting and should be mentioned | Medium |
| IC-5 | Sec 3.4, line 413 | "Tier 5 and Tier 6 modes" — incorrect terminology (should be "Modes 5 and 6"); four tiers, six modes | High — terminology error |
| FG-1 | Sec 3.4 | No sentence stating Tier 1→4 = decreasing faithfulness gradient | Medium |
| Stage | Sec 3.2/3.3 | Stage-aware per-stage weight claim (Stage 1 full weights, Stage 2 IoU-only) absent from paper body | Medium |

---

## Overall Verdict

**The v7 plugin/hierarchy additions partially strengthen the paper but currently contain errors that would be caught by a diligent reviewer and would undermine credibility.**

- The four-tier framework is a conceptual contribution that belongs in the main paper and adds genuine value beyond Table 1. However, it requires the corrections above — especially IC-2 (the false "only T1/T2" claim) and IC-5 (Tier/Mode terminology error) — before they strengthen rather than weaken the paper.
- The explanation hierarchy as currently presented is under-developed: Mode 2 is missing, the Tier/Mode distinction is not maintained, and four sentences are insufficient to establish a "hierarchy." It currently neither strengthens nor weakens the paper — it adds clutter without scientific payoff. It should either be expanded (Option A above) or moved to supplementary (Option B).
- The stage-aware decomposition note is the easiest fix: one sentence would convert an implicit, scattered claim into a clear, unified statement that grounds the experimental Block 7 analysis.

**Net assessment:** The v7 additions as implemented neutralize the paper — they do not weaken the core contribution but they do not add the scientific depth that the design documents justify. With the corrections specified in this review, the additions would strengthen the paper by providing a principled vocabulary for faithfulness classification that distinguishes AuditTrack from post-hoc XAI alternatives.

**Recommended actions before next round:**
1. Fix IC-2 (critical: remove or qualify the "only T1 and T2" claim).
2. Fix IC-5 (critical: replace "Tier 5 and Tier 6 modes" with "Modes 5 and 6").
3. Add bridging sentence in Sec 3.3 mapping the two fidelity levels onto the four tiers.
4. Add the faithfulness gradient sentence in Sec 3.4.
5. Add the stage-aware weight claim in the capability-aware weighting paragraph.
6. Either add Mode 2 to the paper or explicitly note it in the explanation hierarchy paragraph.
7. Consider adding a compact plugin-tier table (5–6 rows) to replace or supplement the per-tracker bullets, making the "taxonomy" claim of the subsection title credible.
