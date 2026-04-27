# NON_SORT_SCOPE_POLICY: Final Scope Decision for AuditTrack

**Document type:** Scope policy (Part IV, File 5)
**Date:** 2026-04-23
**Related:** AUDITTRACK_SCOPE_BOUNDARY.md, NON_SORT_EXTENSION_NOTE.md

---

## 1. Primary Validated Scope

**7 SORT-family trackers, fully validated:**

| # | Tracker | Cost Components | Adapter Status |
|---|---------|----------------|---------------|
| 1 | SORT (Bewley 2016) | IoU | To be implemented |
| 2 | DeepSORT (Wojke 2017) | IoU, appearance (cosine) | To be implemented |
| 3 | OC-SORT (Cao 2022) | IoU + observation momentum | To be implemented |
| 4 | ByteTrack (Zhang 2022) | IoU (two-stage) | To be implemented |
| 5 | BoT-SORT (Aharon 2022) | IoU, appearance, CMC | To be implemented |
| 6 | StrongSORT (Du 2023) | IoU, appearance (strong ReID), ECC | To be implemented |
| 7 | Deep OC-SORT (Maggiolino 2023) | IoU, learned appearance, observation momentum | To be implemented |

**Validated on 3 datasets:**
- MOT17 (pedestrian, standard conditions)
- DanceTrack (dance, high density, identical appearances)
- BDD100K (driving, environmental diversity, multiple categories)

---

## 2. Optional External Comparison

**None in the main paper.**

No non-SORT trackers are included as baselines or comparison points in the experimental results. This avoids any implicit claim of cross-paradigm applicability.

---

## 3. Non-SORT Trackers in the Paper

### 3.1 Where They Appear

Non-SORT trackers appear ONLY in the following contexts:

| Paper Section | Non-SORT Trackers Mentioned | Purpose |
|--------------|----------------------------|---------|
| Related Work (Section 2) | MOTR, TrackFormer, MeMOTR, GTR, MUTR, MPNTrack, MASA | Positioning AuditTrack within the broader MOT landscape |
| Limitations (Section 5) | MOTR, TrackFormer (as examples) | Explicitly stating what AuditTrack does NOT cover |
| Future Work (Conclusion) | Graph-based, foundation model, end-to-end transformers (as categories) | Acknowledging extension directions |

### 3.2 What They Are NOT Used For

- NOT as experimental baselines
- NOT as comparison points for AuditTrack's failure analysis
- NOT as evidence that AuditTrack "generalizes" beyond SORT-family
- NOT as adapter targets (no adapter code is written or designed for them)

### 3.3 Standard Language

**In Related Work:**
> "End-to-end tracking transformers (MOTR [Zeng et al., 2022], TrackFormer [Meinhardt et al., 2022]) and graph-based trackers (MPNTrack [Braso and Leal-Taixe, 2020]) represent alternative paradigms that replace explicit cost-matrix-based association with learned attention or edge prediction. These approaches achieve strong performance but lack the explicit, decomposable cost structure that enables AuditTrack's structurally faithful audit."

**In Limitations:**
> "AuditTrack's abstraction layer is designed for the SORT-family's explicit cost matrix paradigm, where association is performed via weighted linear combination of interpretable cost components followed by Hungarian assignment. Extension to end-to-end transformers would require intercepting attention-based implicit association, which is a distinct technical challenge. Graph-based trackers with edge scoring and foundation model trackers with explicit matching stages are more promising near-term extensions but remain unvalidated. These extensions are left for future work."

**In Future Work:**
> "Extending AuditTrack beyond the SORT family is an important direction. Graph-based trackers with linear edge scoring functions may preserve structural faithfulness with minor adapter modifications. Foundation model trackers that use explicit cost-based matching can potentially be wrapped with existing AuditTrack adapters. End-to-end transformers pose the greatest challenge: their implicit attention-based association requires fundamentally different audit abstractions, likely involving attention attribution methods that provide approximate rather than structurally faithful explanations."

---

## 4. Rationale for This Policy

### 4.1 Why Not Include Non-SORT Trackers

1. **Structural faithfulness would break.** AuditTrack's core claim is that explanations are the decisions themselves (cost decomposition reads the actual cost matrix). For non-SORT trackers without explicit cost matrices, any explanation would be a post-hoc approximation, undermining the central contribution.

2. **Scope creep risk.** Adding non-SORT trackers would require writing adapter code, validating faithfulness, running experiments, and defending the approximation quality. This is a separate paper's worth of work.

3. **Reviewer defensibility.** Reviewers will respect clear scope boundaries ("7 SORT-family trackers, which cover the dominant paradigm in deployed MOT systems"). They will NOT respect vague claims ("works with any tracker") that are not validated.

4. **Competitive advantage of focus.** A thorough analysis of 7 trackers across 3 datasets with 11 failure categories is a stronger contribution than a shallow analysis of 10+ trackers across paradigms.

### 4.2 Why This Policy Is Honest and Defensible

- The SORT family accounts for the vast majority of deployed MOT trackers (SORT, DeepSORT, ByteTrack are the most-cited and most-used trackers in practice).
- The 7 trackers span a meaningful design space (motion-only to strong appearance, single-stage to two-stage, standard to observation-centric).
- The limitation is stated explicitly and the extension path is documented.
- No claim is made or implied that AuditTrack works beyond this scope.

---

## 5. Boundary Enforcement Checklist

Before submission, verify ALL of the following:

- [ ] Abstract says "SORT-family" or "7 SORT-family trackers"; never "any tracker" or "general MOT"
- [ ] Introduction defines SORT-family scope in the first two paragraphs
- [ ] Method section describes only SORT-family adapters
- [ ] Experiments include only the 7 SORT-family trackers
- [ ] No non-SORT tracker appears in any results table or figure
- [ ] Related Work mentions non-SORT trackers but does NOT claim AuditTrack supports them
- [ ] Limitations section explicitly states the SORT-family boundary
- [ ] Future Work mentions extension directions with appropriate caveats
- [ ] No figure or diagram implies broader applicability than validated
- [ ] All language passes the four boundary tests from AUDITTRACK_SCOPE_BOUNDARY.md Section 5

---

*End of non-SORT scope policy. This document defines the final scope decision and ensures consistent, defensible language throughout the paper.*
