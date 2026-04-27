# AUDITTRACK_POSITIONING_V2: AuditTrack as a Tracker-Agnostic Audit Framework

**Document type:** Strategic positioning guide (v2 — framework repositioning)
**Date:** 2026-04-22
**Supersedes:** GTA_POSITIONING.md

---

## 1. New Title

**"AuditTrack: A Tracker-Agnostic Audit Framework for Interpretable Multi-Object Tracking"**

---

## 2. Paper Type

**Framework/systems paper with XAI emphasis.**

This is NOT a methods paper. This is NOT a tracker. AuditTrack is a lightweight instrumentation framework that wraps existing SORT-family trackers to make their decisions transparent and diagnosable.

---

## 3. Core Claim

> **AuditTrack is a lightweight, tracker-agnostic audit framework that wraps any SORT-family tracker to provide per-decision cost decomposition, automatic failure attribution, and runtime decision traces — enabling practitioners to understand, diagnose, and improve tracking systems without modifying the base tracker.**

### One-Sentence Elevator Pitch
> "We wrap seven different SORT-family trackers with a thin audit layer that reads their actual cost matrices, decomposes every association decision, classifies every failure into root causes, and reveals tracker-specific failure profiles — all without modifying the base tracker."

---

## 4. What AuditTrack IS

| Property | Description |
|----------|-------------|
| **A framework** | A software framework with a defined abstraction layer, adapter pattern, and audit engine |
| **A wrapper** | Wraps existing trackers; does not replace them |
| **An instrumentation layer** | Reads internal tracker state (cost matrices, assignments, track lifecycles) via adapters |
| **Tracker-agnostic** | Works with any SORT-family tracker that exposes cost matrices and assignments |
| **Cost decomposition engine** | Breaks down each association cost into its constituent terms (IoU, appearance, motion, CMC, etc.) |
| **Failure attribution system** | Classifies tracking errors into 11 root-cause categories using ground-truth + audit logs |
| **Audit logger** | Produces structured JSONL decision traces at configurable verbosity |

### Validated Tracker Support (7 trackers)

| Tracker | Year | Key Cost Components | Adapter Complexity |
|---------|------|--------------------|--------------------|
| SORT | 2016 | IoU only | ~50 lines |
| DeepSORT | 2017 | IoU + appearance (ReID) | ~80 lines |
| OC-SORT | 2022 | IoU + observation-centric momentum | ~70 lines |
| ByteTrack | 2022 | IoU (two-stage: high/low confidence) | ~80 lines |
| BoT-SORT | 2022 | IoU + appearance + camera motion compensation | ~100 lines |
| StrongSORT | 2023 | IoU + strong ReID + ECC | ~90 lines |
| Deep OC-SORT | 2023 | IoU + learned appearance + observation momentum | ~90 lines |

---

## 5. What AuditTrack is NOT

| Non-claim | Explanation |
|-----------|-------------|
| **NOT a new tracker architecture** | AuditTrack does not detect objects, predict motion, or compute assignments. It reads these from the wrapped tracker. |
| **NOT a replacement for any tracker** | Trackers run unmodified. AuditTrack is an add-on layer. |
| **NOT validated for non-SORT trackers** | End-to-end trackers (MOTR, TrackFormer), transformer-based trackers, and graph-based trackers are NOT supported. Extension to these is future work. |
| **NOT a benchmark or evaluation protocol** | AuditTrack produces audit data; it is not itself a benchmark. |
| **NOT a compositional adaptation method** | No domain adaptation, no compositional prompting, no test-time adaptation. |
| **NOT algorithmically novel** | Every component (cost decomposition, failure classification, logging) uses standard techniques. The contribution is the systematic framework. |
| **NOT claiming SOTA tracking accuracy** | Tracking accuracy is whatever the wrapped tracker achieves. AuditTrack does not modify it. |

---

## 6. Contributions (4)

### Contribution 1: Tracker-Agnostic Audit Abstraction Layer for SORT-Family MOT
A generic interface (`AuditableTracker`) that defines the minimal signals any SORT-family tracker must expose for auditability: detections, tracks, cost matrices with component breakdowns, assignments, and lifecycle events. Seven concrete adapters demonstrate that this interface covers the SORT-family design space.

### Contribution 2: Per-Decision Cost Decomposition with Structural Faithfulness Guarantee
For every (track, detection) pair in every frame, the framework decomposes the association cost into its constituent terms. The decomposition is structurally faithful because the audit layer reads the ACTUAL cost matrix the tracker computes — it does not approximate, reconstruct, or use a surrogate model. The explanation IS the decision.

### Contribution 3: 11-Category Failure Attribution Taxonomy for Association Errors
A systematic taxonomy that classifies every tracking error (ID switch, fragmentation, false positive, false negative) into one of 11 root-cause categories. Classification uses the audit trail + ground-truth annotations. Validated by predictive evaluation: cause-features predict ID switches with measurable AUROC.

### Contribution 4: Cross-Tracker Failure Profile Analysis
By wrapping 7 different trackers and running the same failure attribution pipeline, we reveal tracker-specific failure profiles: e.g., SORT suffers primarily from appearance-related errors (because it has no appearance model), while DeepSORT shifts errors toward motion-related failures (appearance resolves the easy cases, leaving hard motion cases). This cross-tracker analysis is a genuinely new capability that no single tracker can provide.

---

## 7. Competitive Positioning

### Against Standard Trackers (ByteTrack, OC-SORT, BoT-SORT, etc.)
- AuditTrack does **NOT** compete with these trackers
- AuditTrack **wraps** them — it is complementary, not adversarial
- The value proposition: "use your favorite SORT-family tracker AND get auditability for free"

### Against Foundation-Model Trackers (MASA, GeneralTrack, Z-GMOT)
- AuditTrack does NOT target these architectures
- These trackers use fundamentally different association mechanisms (attention, learned matching)
- Extension to non-SORT trackers is explicitly scoped as future work

### Against XAI-in-Vision Work
- Most XAI work targets classification/detection (GradCAM, SHAP, LIME)
- XAI for MOT association is nearly unexplored
- AuditTrack provides structurally faithful explanations (not surrogate/post-hoc) + quantitative evaluation
- Unique advantage: cross-tracker comparison reveals failure patterns invisible to single-tracker analysis

### Against MOT Analysis Tools
- TrackEval provides aggregate metrics (HOTA, MOTA, IDF1) but no per-decision explanations
- MOTChallenge provides benchmarks but no failure attribution
- AuditTrack provides per-decision audit trails + failure attribution + cross-tracker comparison

---

## 8. Prepared Reviewer Responses

**"This is just logging/instrumentation added to existing trackers."**
> The contribution is the systematic framework: (1) a generic abstraction layer that works across 7 trackers, (2) structurally faithful cost decomposition, (3) a validated failure attribution taxonomy, and (4) cross-tracker failure profile analysis that reveals tracker-specific weaknesses invisible to aggregate metrics. The abstraction layer design itself is non-trivial — it must accommodate trackers with different numbers of cost components, different assignment strategies (one-stage vs. two-stage), and different lifecycle policies.

**"Why not extend to non-SORT trackers?"**
> We explicitly scope to SORT-family because these trackers share a common architecture pattern (predict-match-update with explicit cost matrices) that makes the audit abstraction clean and the cost decomposition structurally faithful. End-to-end and transformer-based trackers use learned attention mechanisms where "cost decomposition" would require approximation (attention attribution), which would sacrifice the faithfulness guarantee. We consider this an important direction for future work.

**"Tracking results are not SOTA."**
> AuditTrack does not modify tracking accuracy. It wraps the base tracker unchanged. If you want SOTA tracking, use SOTA trackers — AuditTrack will wrap them too. Our contribution is orthogonal: auditability, not accuracy.

**"The failure attribution taxonomy is heuristic-based, not learned."**
> By design. A learned failure classifier would require training data (labeled failure causes), would be opaque (defeating the purpose of XAI), and would need calibration. Our rule-based taxonomy is transparent, deterministic, and validated by predictive evaluation (cause-features predict IDSW with measurable AUROC). Transparency of the explanation system is as important as transparency of the tracker.

---

## 9. Scope Boundaries (Hard Lines)

### Claimed and Validated
- 7 SORT-family trackers: SORT, DeepSORT, OC-SORT, ByteTrack, BoT-SORT, StrongSORT, Deep OC-SORT
- Per-decision cost decomposition with structural faithfulness
- 11-category failure attribution with predictive validation
- Cross-tracker failure profile comparison
- Audit overhead measurement (latency, storage) on server and edge hardware

### NOT Claimed
- Non-SORT tracker support (end-to-end, transformer-based, graph-based)
- Improved tracking accuracy
- Novel association algorithms
- Domain adaptation or compositional adaptation
- SOTA results on any benchmark
- Formal theoretical guarantees beyond structural faithfulness

### Future Work (Explicitly Scoped)
- Adapters for non-SORT trackers (MOTR, TrackFormer) — requires attention attribution
- Learned failure attribution with human-labeled cause ground truth
- Interactive audit visualization tool
- Real-time failure attribution (currently offline only)

---

## 10. Target Venues (Updated)

### Tier 1: Primary Targets

**1. WACV 2027 Applications Track** (BEST FIT)
- Why: Explicitly values practical systems, deployment, real-world analysis
- Strategy: Lead with cross-tracker audit framework. Show failure profiles across 7 trackers.
- The framework angle is STRONGER than the original single-tracker angle for this venue.

**2. IEEE Transactions on Intelligent Transportation Systems (TITS)**
- Why: Values deployment and practical tools for transportation practitioners
- Strategy: Emphasize that AuditTrack helps transportation engineers diagnose tracking failures in traffic monitoring systems without understanding tracker internals.

### Tier 2: Strong Alternatives

**3. ACCV 2026** — Well-executed systems work accepted here
**4. BMVC 2026** — Track record of practical systems papers

### Tier 3: Journal Backup

**5. Pattern Recognition** — Values thoroughness; cross-tracker analysis fits well

---

## 11. Key Narrative Shift

### OLD Narrative (v1)
"We built an auditable tracker and deployed it on edge hardware."
- Problem: Reviewers ask "why not just add logging to ByteTrack?"
- Problem: Only one tracker evaluated
- Problem: Edge deployment is the tracker's achievement, not the audit framework's

### NEW Narrative (v2)
"We built a framework that makes ANY SORT-family tracker auditable, and discovered that different trackers fail in characteristically different ways."
- Strength: Framework claim is harder to dismiss as "just logging"
- Strength: Cross-tracker analysis is genuinely new
- Strength: 7 trackers validated = broad applicability
- Strength: Failure profiles are actionable (practitioners learn WHICH tracker to use for WHICH scenario)

---

*End of positioning document v2. All writing must align with the framework positioning.*
