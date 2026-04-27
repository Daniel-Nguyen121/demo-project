# NON_SORT_EXTENSION_NOTE: Extending AuditTrack Beyond SORT-Family Trackers

**Document type:** Future work scoping note
**Date:** 2026-04-22
**Status:** Not validated; explicitly future work

---

## 1. Current Scope

AuditTrack v1 is validated exclusively for SORT-family trackers that share a common architecture:
- Predict track positions (Kalman filter or variant)
- Compute an explicit cost matrix as a weighted linear combination of interpretable terms
- Solve assignment via Hungarian algorithm (or greedy variant)
- Update tracks based on assignments

The structural faithfulness guarantee depends on the existence of an explicit cost matrix with decomposable components. This is the defining feature of SORT-family trackers and the foundation of AuditTrack's audit abstraction.

---

## 2. Non-SORT Tracker Categories

### 2.1 End-to-End Transformers (MOTR, TrackFormer, MeMOTR)

**Architecture:** Detection and tracking in a single transformer. "Track queries" attend to frame features; association is implicit via query propagation.

**Challenge for AuditTrack:**
- No explicit cost matrix exists. Association happens through attention mechanisms.
- "Cost" is distributed across multiple attention layers, not a single weighted sum.
- Decomposition would require attention attribution methods (Chefer et al., 2021), which are post-hoc approximations, not structurally faithful.

**Potential approach:**
- Define an attention-based "pseudo-cost matrix" from the cross-attention between track queries and detection features.
- Use attention rollout or relevance propagation to attribute association decisions.
- **Critical limitation:** This would be a post-hoc surrogate, NOT structurally faithful. The faithfulness guarantee would not hold. This must be clearly stated.

**Estimated effort:** 3-6 months research. Requires new audit abstraction layer methods: `get_attention_maps()`, `get_query_associations()`.

### 2.2 Graph-Based Trackers (MPNTrack, LPC_MOT)

**Architecture:** Build a graph where nodes are detections and edges represent potential associations. Use message-passing GNN to score edges. Solve as min-cost flow or edge classification.

**Challenge for AuditTrack:**
- Association is based on learned edge scores, not decomposable cost components.
- GNN message passing aggregates information across the graph, making per-edge attribution non-trivial.

**Potential approach:**
- Treat edge scores as "costs" and decompose edge features (spatial, appearance, temporal) analogously to SORT-family cost components.
- If the edge scoring function is a linear combination of features, structural faithfulness may hold.
- If edge scoring uses a nonlinear MLP, decomposition requires approximation (e.g., integrated gradients).

**Estimated effort:** 2-4 months. Closer to SORT-family because edge features are often interpretable.

### 2.3 Foundation Model Trackers (MASA, GeneralTrack)

**Architecture:** Use large pre-trained models (SAM, CLIP) for feature extraction, then apply matching on extracted features.

**Challenge for AuditTrack:**
- The matching step may still use Hungarian assignment on a cost matrix (good for AuditTrack).
- But the features are from opaque foundation models (bad for feature-level interpretation).

**Potential approach:**
- If the matching step is explicit cost-based, wrap it with existing AuditTrack adapters.
- For feature interpretation, integrate with concept-based XAI (TCAV, CRAFT) for the foundation model features.
- Two-level audit: association-level (AuditTrack) + feature-level (concept XAI).

**Estimated effort:** 1-3 months for the association-level audit (if cost matrix exists). Feature-level interpretation is a separate research direction.

### 2.4 Single-Object Trackers (SiamFC, DiMP, STARK)

**Architecture:** Template matching with correlation-based or attention-based scoring.

**Challenge for AuditTrack:**
- No multi-object assignment; association is one-to-one template matching.
- "Cost" is a single correlation/attention score, not a multi-component weighted sum.

**Potential approach:**
- Decompose the template matching score into spatial and appearance components.
- For transformer-based SOT (STARK), use attention attribution.

**Estimated effort:** 2-3 months. Requires rethinking the abstraction layer for single-object scenarios.

---

## 3. Feasibility Assessment

| Tracker Category | Cost Matrix Exists? | Structural Faithfulness Possible? | Adapter Effort | Research Risk |
|-----------------|:-------------------:|:--------------------------------:|:--------------:|:-------------:|
| SORT-family (current) | Yes | Yes (guaranteed) | 50-100 lines | None |
| Graph-based (linear edge scoring) | Partial | Likely | ~150 lines | Low |
| Foundation model (explicit matching) | Often | Likely | ~100 lines | Low-Medium |
| Graph-based (MLP edge scoring) | No | No (requires approximation) | ~200 lines + research | Medium |
| End-to-end transformer | No | No (requires surrogate) | ~300 lines + research | High |
| SOT (template matching) | Partial | Partial | ~100 lines | Medium |

---

## 4. Recommendation

**Short term (next paper):** Do NOT extend to non-SORT trackers. The framework's strength is the structural faithfulness guarantee, which only holds for explicit cost matrices. Diluting this with approximate methods weakens the core claim.

**Medium term (follow-up work):** Extend to graph-based trackers with linear edge scoring and foundation model trackers with explicit matching steps. These are low-hanging fruit that maintain most of the faithfulness guarantee.

**Long term (future research):** Investigate attention-based audit abstractions for end-to-end transformers. This is a fundamentally different problem (attention attribution vs. cost decomposition) and should be framed as a separate contribution, not a minor extension.

---

## 5. Language for the Paper

In the current WACV submission, use this language:

**In Limitations (Section 5):**
> "AuditTrack is explicitly scoped to SORT-family trackers that use explicit cost matrices with weighted linear combination. End-to-end trackers (MOTR, TrackFormer) use learned attention mechanisms where cost decomposition would require approximation, sacrificing the structural faithfulness guarantee. Extending to non-SORT architectures is important future work but requires fundamentally different audit abstractions."

**In Future Work (can be in Conclusion):**
> "Extending AuditTrack to non-SORT architectures---graph-based trackers with edge scoring, foundation model trackers with learned matching, and end-to-end transformers with attention-based association---is an important direction. Each category presents different challenges: graph-based trackers with linear edge scoring may preserve structural faithfulness, while end-to-end transformers would require attention attribution methods that provide only approximate explanations."

---

*End of non-SORT extension note. This document scopes future work and prevents overclaiming in the current submission.*
