# THEORY_EXPLANATION_SYNTHESIS: Connecting Parameter, Domain, and Capability Analyses

**Document type:** Synthesis document (Part III, File 4)
**Date:** 2026-04-23
**Parent documents:** PARAMETER_TO_FAILURE_ANALYSIS.md, DOMAIN_SHIFT_COST_ANALYSIS.md, TRACKER_CAPABILITY_ANALYSIS.md

---

## 1. How the Three Analyses Connect

The three theory documents form a layered explanation of tracking failures:

```
LEVEL 3: TRACKER CAPABILITY
  "Different trackers have different vulnerability surfaces"
  (Fingerprint hypothesis: design -> failure profile)
       |
       | interacts with
       v
LEVEL 2: DOMAIN SHIFT
  "Different domains stress different cost components"
  (Environmental, category, density shifts)
       |
       | parameterized by
       v
LEVEL 1: PARAMETER SENSITIVITY
  "Parameter changes move the failure distribution"
  (tau_match, tau_conf, w_app, max_age)
```

**The connection:** A tracker's failure profile (Level 3) is a function of its design AND the domain (Level 2) AND its parameter settings (Level 1). AuditTrack makes all three levels observable through cost decomposition, decision margins, and failure attribution.

### 1.1 Concrete Example

Consider DeepSORT on DanceTrack (dance competition footage):

- **Level 1 (Parameters):** DeepSORT uses lambda_ ~0.0 (appearance-dominant with IoU gating). The IoU threshold gates spatially plausible matches; appearance breaks ties.
- **Level 2 (Domain):** DanceTrack has (a) high density (many dancers), (b) identical appearances (matching uniforms), (c) complex non-linear motion (choreography). This is an environmental + density shift relative to MOT17 pedestrians.
- **Level 3 (Capability):** DeepSORT's appearance component HURTS because all dancers look alike. The appearance cost between wrong pairs is low, actively pushing the tracker toward IDSW. A motion-only tracker (SORT) may actually have fewer appearance-induced IDSW here.

**What AuditTrack reveals at each level:**
- L1: Decision margins are narrow; appearance cost is non-discriminative (similar values for correct and incorrect pairs)
- L2: Dominant component shifts from appearance (on MOT17) to IoU (on DanceTrack)
- L3: Failure profile shows high `appearance_ambiguity` for DeepSORT on DanceTrack, while SORT's profile is unchanged (it never uses appearance)

---

## 2. What the Paper Should Claim vs. What Is Conceptual

### 2.1 Claims Backed by Design + Empirics

These claims can be stated definitively in the paper, supported by both the theoretical framework and experimental results:

| Claim | Theory Support | Empirical Validation |
|-------|---------------|---------------------|
| AuditTrack's cost decomposition faithfully reflects the tracker's decision process | Structural (reads actual cost matrix) | Ablation rate > 60%; byte-identical tracking output |
| Different trackers produce different failure profiles on the same dataset | Capability analysis (design -> fingerprint) | 7-tracker comparison on MOT17/DanceTrack/BDD100K |
| The failure profile changes predictably under domain shift | Domain shift analysis (shift type -> cost impact) | Cross-dataset failure profile comparison |
| Cost decomposition reveals the dominant factor in each association decision | Direct from CostDecomposition data structure | Statistics over dominant_component field |

### 2.2 Claims Stated as Hypotheses (Conceptual)

These are supported by theoretical reasoning but not fully validated. Present as hypotheses or expected behaviors:

| Hypothesis | Theory Support | What Would Validate It |
|-----------|---------------|----------------------|
| The failure profile is a sufficient fingerprint to identify the tracker design | Capability analysis | Train a classifier on failure profiles; accuracy >> chance |
| Optimal parameters vary by domain in predictable ways | Parameter + domain analysis | Parameter sweep across domains showing different optima |
| Appearance features always hurt when appearance quality is below a threshold | Parameter analysis (w_app) + domain analysis | Find the appearance quality threshold below which SORT beats DeepSORT |
| The failure profile change magnitude measures domain sensitivity | Capability + domain analysis | Correlate profile change with domain distance metrics |

### 2.3 Things NOT to Claim

| Non-Claim | Reason |
|-----------|--------|
| Formal guarantees on failure prediction accuracy | No formal proofs; semi-formal analysis only |
| Universal applicability beyond SORT-family | Structural faithfulness requires explicit cost matrix |
| That the 11-category taxonomy is exhaustive | Heuristic-based; there may be failure modes not captured |
| That the parameter-failure relationships are exact | Approximations with stated assumptions |

---

## 3. Empirically Testable Predictions

### 3.1 High-Priority (Should appear in the paper)

| # | Prediction | Experiment | Section |
|---|-----------|------------|---------|
| P1 | SORT and DeepSORT produce statistically different failure profiles on MOT17 | Chi-squared test on 11-category distributions | Cross-tracker comparison |
| P2 | Appearance_ambiguity category is higher for DeepSORT than SORT on DanceTrack | Direct comparison of failure attribution counts | Cross-tracker comparison |
| P3 | Mean decision margin is lower on DanceTrack than MOT17 for all trackers | AuditTrack margin statistics | Domain analysis |
| P4 | Dominant component shifts from appearance to IoU under environmental shift (BDD100K-night vs. MOT17) | Dominant_component distribution comparison | Domain analysis |
| P5 | ByteTrack's confidence_drop failures are unique (not present in single-stage trackers) | Check confidence_drop counts across trackers | Tracker-specific analysis |

### 3.2 Medium-Priority (Supplementary or discussed briefly)

| # | Prediction | Experiment |
|---|-----------|------------|
| P6 | IDSW increases super-linearly with scene density | Density-stratified IDSW analysis on DanceTrack sequences |
| P7 | StrongSORT's failure profile is dominated by detection failures (association is near-saturated) | Failure category proportions for StrongSORT |
| P8 | Parameter sweeps on tau_match produce different optimal values on MOT17 vs. DanceTrack | Parameter sensitivity analysis |

### 3.3 Low-Priority (Future work)

| # | Prediction | Experiment |
|---|-----------|------------|
| P9 | Failure profile change under domain shift predicts tracker ranking change | Multi-domain experiment with ranking analysis |
| P10 | A simple w_app adaptation rule based on AuditTrack's appearance discriminability metric can improve tracking | Online w_app adjustment based on per-frame cost statistics |

---

## 4. How the Theory Section Should Be Framed in the Paper

### 4.1 Recommended Structure

The theory should NOT appear as a standalone "Theory" section with formal definitions and lemmas. Instead, it should be woven into the paper as **design motivation**:

**Section 3 (Method) -- after describing the framework architecture:**

> "The design of AuditTrack's cost decomposition and failure attribution is motivated by the following observations about SORT-family tracker behavior:
>
> (1) Parameter sensitivity: Tracking failure modes shift predictably with parameter changes. For example, decreasing the IoU threshold increases ID switches because more wrong-identity pairs pass the matching gate [brief formula]. AuditTrack's decision margin metric captures this directly.
>
> (2) Domain vulnerability: Different cost components degrade differently under domain shift. Appearance features lose discriminability under environmental degradation while IoU-based matching remains relatively robust. AuditTrack's per-component cost statistics make this shift measurable.
>
> (3) Design fingerprints: Each tracker's architectural choices (motion-only vs. appearance-assisted, single vs. two-stage) create a characteristic failure distribution that is invisible to aggregate metrics but directly observable through AuditTrack's failure attribution."

### 4.2 What NOT to Do

- Do NOT present formal theorems or lemmas. The mock review process already killed "decorative theory."
- Do NOT present long derivations. The semi-formal analysis in the theory documents is internal design rationale, not paper content.
- Do NOT claim theoretical guarantees. Say "motivated by" and "empirically validated" rather than "proved" or "guaranteed."
- Do NOT make the theory section longer than 0.5 columns. The insights should be concise and immediately connected to the framework design.

### 4.3 Where Each Analysis Appears

| Analysis Document | Paper Location | Format |
|------------------|---------------|--------|
| PARAMETER_TO_FAILURE_ANALYSIS | Section 3.x (design motivation) | 1-2 paragraphs with the parameter-failure summary table (condensed) |
| DOMAIN_SHIFT_COST_ANALYSIS | Section 4.x (experiment analysis) | Discussion of cross-dataset results, referencing the shift-cost predictions |
| TRACKER_CAPABILITY_ANALYSIS | Section 4.x (cross-tracker comparison) | Interpretation of failure profile differences, connecting to design choices |
| THEORY_EXPLANATION_SYNTHESIS (this doc) | NOT in paper | Internal synthesis only; the three analyses appear in their respective paper sections |

---

## 5. Relationship to Related Work

The theoretical framework positions AuditTrack relative to three bodies of work:

### 5.1 vs. XAI Methods (GradCAM, SHAP, LIME)

AuditTrack's cost decomposition is structurally faithful (reads actual decisions), not post-hoc approximate. The theory explains WHY structural faithfulness matters: because the parameter-failure relationships are mediated by the cost matrix, reading the actual cost matrix captures the actual causal pathway. A post-hoc approximation would introduce an explanation gap.

### 5.2 vs. Tracking Benchmarks (TrackEval, MOTChallenge)

Benchmarks report aggregate metrics. The theory shows that aggregate metrics (HOTA, MOTA) cannot distinguish between fundamentally different failure causes (detection miss vs. appearance ambiguity vs. motion surprise). AuditTrack's failure attribution provides the missing decomposition.

### 5.3 vs. Tracker Design Papers

Individual tracker papers (SORT, DeepSORT, ByteTrack, etc.) analyze their own design choices but do not provide a unified framework for cross-tracker comparison. The capability analysis provides this unified view, and AuditTrack makes it empirically measurable.

---

## 6. Checklist for Paper Writing

Before submitting, verify:

- [ ] Theory appears as design motivation, not standalone formal section
- [ ] All claims from Section 2.1 (backed by design + empirics) have corresponding experiments
- [ ] All hypotheses from Section 2.2 are clearly marked as hypotheses, not claims
- [ ] Non-claims from Section 2.3 are NOT implied anywhere in the paper
- [ ] High-priority predictions (P1-P5) are validated in the experiments section
- [ ] The parameter-failure summary table appears (condensed) in the method or supplementary
- [ ] Domain shift analysis is used to interpret cross-dataset results, not as standalone theory
- [ ] Failure fingerprint concept is introduced in method, validated in experiments
- [ ] No formal theorems, lemmas, or proofs appear in the paper

---

*End of theory synthesis. This document is internal guidance for paper writing; its content should appear distributed across Sections 3 and 4 of the paper, not as a separate theory section.*
