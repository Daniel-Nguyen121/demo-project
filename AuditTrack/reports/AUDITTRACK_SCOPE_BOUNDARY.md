# AUDITTRACK_SCOPE_BOUNDARY: Claimed vs. Non-Claimed Scope

**Document type:** Scope boundary specification
**Date:** 2026-04-22
**Purpose:** Define exactly what AuditTrack claims, what it does not claim, what is validated, and what is future work. Every statement in the paper must fall within "Claimed + Validated" scope.

---

## 1. Scope Overview

```
┌─────────────────────────────────────────────────────────┐
│                    SORT-Family MOT                       │
│  ┌───────────────────────────────────────────────────┐  │
│  │              VALIDATED SCOPE                       │  │
│  │  7 trackers: SORT, DeepSORT, OC-SORT,             │  │
│  │  ByteTrack, BoT-SORT, StrongSORT, Deep OC-SORT   │  │
│  │                                                    │  │
│  │  Audit capabilities:                               │  │
│  │  - Cost decomposition (structurally faithful)      │  │
│  │  - Failure attribution (11 categories, offline)    │  │
│  │  - Decision traces (JSONL, runtime)                │  │
│  │  - Cross-tracker failure profiles                  │  │
│  └───────────────────────────────────────────────────┘  │
│                                                          │
│  EXTENSION SCOPE (not validated):                        │
│  - Other SORT-family variants (C-BIoU, Hybrid-SORT)     │
│  - Online failure attribution                            │
│  - Interactive visualization                             │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│              NON-SORT MOT (OUT OF SCOPE)                 │
│  - End-to-end: MOTR, TrackFormer, MeMOTR               │
│  - Transformer-based: GTR, MUTR                          │
│  - Graph-based: MPNTrack, LPC_MOT                        │
│  - Foundation-model: MASA, GeneralTrack                  │
│  AuditTrack does NOT support these. Future work.         │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Claimed and Validated

These are statements the paper CAN make, backed by experiments.

| Claim | Evidence Required | Status |
|-------|-------------------|--------|
| AuditTrack wraps 7 SORT-family trackers | Adapter code + tracking output matches base tracker | To be validated |
| Cost decomposition is structurally faithful | Decomposition reads actual cost matrix; ablation rate > 60% | To be validated |
| Failure attribution classifies errors into 11 categories | Classification runs on all 7 trackers across MOT17/DanceTrack/BDD100K | To be validated |
| Cross-tracker failure profiles differ meaningfully | Statistical comparison of failure distributions across trackers | To be validated |
| Audit overhead is < 5% FPS on server, < 2% on edge (compact) | Measured FPS with/without audit logging | To be validated |
| Framework adds zero trainable parameters | Code inspection — no model weights in framework | Trivially true |
| Adapter code is < 100 lines per tracker | Line count of each adapter | Trivially true |
| JSONL audit logs are parseable and complete | Schema validation on produced logs | To be validated |

---

## 3. Claimed but NOT Validated (Extension Scope)

These are stated as reasonable extensions but NOT experimentally validated in the paper. They MUST be marked as "future work" or "expected to generalize."

| Extension | Why Not Validated | What Would Be Needed |
|-----------|-------------------|----------------------|
| Other SORT-family variants (C-BIoU, Hybrid-SORT, etc.) | Time/effort constraint; 7 trackers is sufficient for the claim | Write adapter + run experiments |
| Online (real-time) failure attribution | Currently requires ground-truth (offline only) | Design a proxy for GT-free error detection |
| Non-MOT tracking (SOT, VOT) | Different architecture; cost matrix concept does not directly apply | Rethink abstraction layer |
| Interactive audit visualization tool | Engineering effort, not research contribution | Build web-based log viewer |
| Automated tracker selection based on failure profiles | Requires large-scale cross-domain validation | Multi-domain experiment |

---

## 4. NOT Claimed (Out of Scope)

These are explicitly out of scope. The paper must NOT imply these.

| Non-Claim | Reason | Risk if Claimed |
|-----------|--------|-----------------|
| Support for end-to-end trackers (MOTR, TrackFormer) | No explicit cost matrix; attention-based matching has no clean decomposition | Reviewers will ask for proof; we cannot provide it |
| Support for transformer-based trackers (GTR, MUTR) | Same issue — learned attention ≠ explicit cost matrix | Faithfulness guarantee breaks |
| Improved tracking accuracy | Framework does not modify the tracker | Claiming improvement without evidence is dishonest |
| Novel association algorithm | We use whatever the wrapped tracker uses | Claiming novelty where there is none |
| Domain adaptation / generalization | Not part of the framework | CSP territory |
| Formal theoretical guarantees | No proofs; structural faithfulness is an empirical property | Mock reviews killed decorative theory |
| SOTA results on any benchmark | Accuracy is the tracker's, not the framework's | Misleading attribution |
| Comprehensive XAI framework for all of CV | Scoped to SORT-family MOT association only | Overclaiming |

---

## 5. Scope Boundary Tests

For any statement in the paper, apply these tests:

### Test 1: Framework vs. Tracker Attribution
**Question:** Is this a property of the framework or the wrapped tracker?
- "AuditTrack achieves 63.1 HOTA on MOT17" — WRONG (that is ByteTrack's HOTA)
- "ByteTrack wrapped by AuditTrack achieves 63.1 HOTA" — CORRECT
- "AuditTrack adds < 2ms overhead per frame" — CORRECT (framework property)

### Test 2: Validated vs. Extension
**Question:** Do we have experimental results for this claim?
- "AuditTrack works with SORT, DeepSORT, ..., Deep OC-SORT" — Must have adapter + results for ALL 7
- "AuditTrack could work with Hybrid-SORT" — Extension only; say "expected to generalize"

### Test 3: Structural vs. Empirical Faithfulness
**Question:** Is the faithfulness claim structural or does it need measurement?
- "Cost decomposition reads the actual cost matrix" — Structural (by code design)
- "Ablation rate > 60%" — Empirical (must be measured)
- Both should be stated; neither alone is sufficient

### Test 4: Non-SORT Applicability
**Question:** Does this claim extend beyond SORT-family?
- If yes: MUST be explicitly scoped as "within SORT-family" or marked as future work
- The paper should NEVER imply applicability to non-SORT trackers without the caveat

---

## 6. Boundary Enforcement in Writing

### Language Rules

| Instead of... | Write... |
|---------------|----------|
| "AuditTrack achieves X HOTA" | "ByteTrack/SORT/... wrapped by AuditTrack achieves X HOTA" |
| "Our tracker" | "The wrapped tracker" or "the base tracker" |
| "AuditTrack's detection module" | Remove — AuditTrack has no detection module |
| "We train AuditTrack on MOT17" | Remove — AuditTrack is not trained |
| "AuditTrack generalizes to any tracker" | "AuditTrack generalizes across 7 SORT-family trackers; non-SORT extension is future work" |
| "The framework provides SOTA tracking" | Never write this |

### Section-Specific Rules

**Abstract:** Must say "tracker-agnostic audit framework" not "auditable tracker." Must state "7 SORT-family trackers." Must NOT claim accuracy improvements.

**Introduction:** Must clearly state what the framework IS and IS NOT within the first two paragraphs. Must define SORT-family scope.

**Method:** Must present abstraction layer first, then adapters, then audit engine. Must NOT describe a single tracker pipeline.

**Experiments:** Must show results across multiple trackers. Must include cross-tracker failure profile comparison. Must show audit overhead is small.

**Limitations:** Must explicitly state: (1) SORT-family only, (2) offline failure attribution only, (3) heuristic-based failure classification, (4) no accuracy improvement claim.

---

## 7. Failure Profile as Key Differentiator

The strongest unique claim of the framework is the cross-tracker failure profile analysis. This is something NO existing tool provides:

| Analysis | What It Reveals | Why It Matters |
|----------|----------------|----------------|
| SORT failure profile | Dominated by appearance-related errors (no ReID) | Tells users: add ReID if you need to reduce IDSW |
| DeepSORT failure profile | Shifts to motion-related errors (ReID handles easy cases) | Tells users: improve motion model, not appearance |
| ByteTrack failure profile | Two-stage structure catches low-conf objects but introduces stage-boundary errors | Tells users: tune confidence thresholds carefully |
| OC-SORT failure profile | Observation-centric momentum helps but fails on non-linear motion | Tells users: consider learned motion for complex dynamics |
| BoT-SORT failure profile | CMC reduces camera-motion errors but adds computational cost | Tells users: enable CMC only for moving cameras |
| StrongSORT failure profile | Strong ReID minimizes appearance errors; remaining errors are structural | Tells users: tracker is near its ceiling; improve detector |
| Deep OC-SORT failure profile | Learned appearance + momentum covers many cases; residual errors are rare but hard | Tells users: diminishing returns from association improvements |

This analysis is the "killer experiment" — it provides actionable guidance that practitioners cannot get from HOTA/MOTA alone.

---

*End of scope boundary document. Every claim in the paper must pass the four boundary tests defined in Section 5.*
