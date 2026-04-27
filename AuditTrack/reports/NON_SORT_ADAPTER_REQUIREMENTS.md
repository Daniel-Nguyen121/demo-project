# NON_SORT_ADAPTER_REQUIREMENTS: What Would Be Needed for Non-SORT Support

**Document type:** Technical requirements analysis (Part IV, File 6)
**Date:** 2026-04-23
**Status:** Future work reference; NOT part of current implementation
**Related:** NON_SORT_SCOPE_POLICY.md, NON_SORT_EXTENSION_NOTE.md

---

## 0. Classification Scheme

Each non-SORT tracker category is classified into one of three feasibility tiers:

| Tier | Definition | Adapter Effort | Faithfulness |
|------|-----------|---------------|-------------|
| **Tier 1: Minor adapter** | Explicit cost/score matrix exists; adapter reads it directly | ~100-150 lines | Structural faithfulness preserved |
| **Tier 2: Significant adapter** | Scores exist but are not in a single cost matrix; extraction requires architectural knowledge and possibly intermediate hooks | ~200-300 lines + research | Partial faithfulness (component-level, not full decomposition) |
| **Tier 3: Fundamental redesign** | No explicit cost matrix; association is implicit in learned representations | New abstraction layer + research project | Post-hoc approximation only; structural faithfulness NOT preserved |

---

## 1. End-to-End Tracking Transformers

### 1.1 MOTR (Zeng et al., ECCV 2022)

**Architecture:** DETR-based. Track queries persist across frames. New detections are matched to existing tracks via query propagation (no explicit assignment step). Association is implicit: a track query that attends to a detection in the next frame continues tracking it.

**What would need to be intercepted:**
- Cross-attention scores between track queries and encoder features (per decoder layer)
- Query update mechanism (how track queries are modified between frames)
- Track query birth/death decisions (when new queries are spawned, when old ones are retired)

**Adapter requirements:**
- Hook into the transformer decoder to extract cross-attention weight matrices per layer
- Define a "pseudo-cost matrix" from attention: `pseudo_cost[i,j] = 1 - attention_score(track_query_i, detection_j)`
- The pseudo-cost is NOT the actual decision mechanism (attention is distributed across layers and heads)
- Would need attention rollout or attribution to aggregate across layers

**New interface methods needed:**
```python
get_attention_maps(layer: int, head: int) -> np.ndarray  # (N_queries, N_features)
get_query_states() -> List[QueryState]  # per-query embedding, age, confidence
get_query_associations() -> List[Tuple[int, int]]  # which query tracks which detection
```

**Classification: Tier 3 -- Fundamental redesign**

**Rationale:** The association is distributed across attention layers, not concentrated in a single cost matrix. Any decomposition would be a post-hoc approximation (attention attribution), not a faithful read of the decision mechanism. The structural faithfulness guarantee would break.

### 1.2 TrackFormer (Meinhardt et al., CVPR 2022)

**Architecture:** Similar to MOTR but uses a different query propagation scheme. Track queries from the previous frame are concatenated with new detect queries. The transformer decoder jointly processes all queries; tracks are maintained by query identity.

**What would need to be intercepted:**
- Same as MOTR: cross-attention scores, query states, query lifecycle
- Additionally: the concatenation mechanism (how old track queries interact with new detect queries)

**Adapter requirements:**
- Same as MOTR plus tracking query-detection alignment through the concatenated query set
- Self-attention between track queries and detect queries may reveal implicit "competition" (analogous to cost matrix rows)

**Classification: Tier 3 -- Fundamental redesign**

**Rationale:** Same as MOTR. The implicit attention-based association has no clean decomposition.

### 1.3 MeMOTR (Gao et al., CVPR 2023)

**Architecture:** Extension of MOTR with memory-based query enhancement. Track queries are augmented with long-term memory modules.

**What would need to be intercepted:**
- Everything from MOTR, plus memory read/write operations
- Memory attention scores (how memory contributes to association)

**Classification: Tier 3 -- Fundamental redesign**

**Rationale:** Even more complex than MOTR due to the additional memory mechanism.

---

## 2. Graph-Based Trackers

### 2.1 MPNTrack (Braso and Leal-Taixe, CVPR 2020)

**Architecture:** Builds a graph where nodes are detections across frames and edges represent potential associations. A message-passing GNN computes edge classification scores. Final associations are obtained by edge classification (binary: active/inactive) or min-cost flow.

**What would need to be intercepted:**
- Edge features before GNN (spatial distance, appearance similarity, temporal gap)
- Edge scores after GNN (the predicted association probability per edge)
- The final assignment (which edges are active)

**Adapter requirements:**
- Extract edge features: these are typically an interpretable concatenation of pairwise features (spatial, appearance, temporal)
- Extract edge scores: the GNN output per edge is a single score (association probability)
- If the edge scoring function is a linear combination of features: decomposition is straightforward
- If the edge scoring function is a multi-layer MLP: decomposition requires gradient-based attribution (integrated gradients, etc.)

**New interface methods needed:**
```python
get_edge_features() -> Dict[Tuple[int,int], Dict[str, float]]  # per-edge feature dict
get_edge_scores() -> Dict[Tuple[int,int], float]  # per-edge association probability
get_graph_structure() -> GraphTopology  # nodes, edges, temporal structure
```

**Classification: Tier 2 -- Significant adapter (if edge features are linear); Tier 3 (if MLP scoring)**

**Rationale:** The graph structure provides a natural "cost matrix" analog (edge scores = costs). If edge features are interpretable and combined linearly, structural faithfulness is achievable. If a nonlinear MLP transforms features into scores, the decomposition is only approximate.

### 2.2 LPC_MOT (Dai et al., 2022)

**Architecture:** Similar graph-based approach with lifted multicut optimization.

**Classification: Tier 2 -- Significant adapter**

**Rationale:** Same analysis as MPNTrack. The multicut solver operates on edge costs that may be decomposable.

### 2.3 GSDT (Wang et al., 2021)

**Architecture:** Graph-based with spatial-temporal detection features and GNN edge prediction.

**What would need to be intercepted:**
- Node features (detection embeddings)
- Edge prediction scores
- The graph topology and temporal connections

**Classification: Tier 2 -- Significant adapter**

**Rationale:** Edge prediction scores serve as an explicit cost analog. Decomposition feasibility depends on the edge scoring architecture.

---

## 3. Foundation Model Trackers

### 3.1 MASA (Matching Anything by Segmenting Anything, Li et al., 2024)

**Architecture:** Uses SAM for segmentation, then extracts instance features for matching. The matching step uses a learned similarity function on instance embeddings.

**What would need to be intercepted:**
- Instance embeddings from the SAM-based feature extractor
- Pairwise similarity scores between track embeddings and detection embeddings
- The matching decision (assignment from similarity matrix)

**Adapter requirements:**
- If matching uses a similarity matrix + Hungarian: wrap with existing AuditTrack cost matrix interface
- The "cost" is the negative similarity (or distance) between embeddings
- Decomposition: the similarity may be a single score (cosine similarity) -- no multi-component decomposition possible at the matching level
- Feature-level interpretation would require probing the SAM embeddings (separate research)

**Classification: Tier 1 -- Minor adapter (for the matching step); Tier 3 (for feature interpretation)**

**Rationale:** If the matching step is explicit (similarity matrix + assignment solver), it is functionally identical to a SORT-family tracker's cost matrix. The adapter would read the similarity matrix as a single-component cost. However, understanding WHY the similarity is high/low requires interpreting the foundation model features, which is a fundamentally different problem.

### 3.2 SAM 2 (Ravi et al., 2024)

**Architecture:** Segment Anything Model 2 with video tracking. Propagates object masks across frames using memory attention.

**What would need to be intercepted:**
- Memory bank contents (per-object stored representations)
- Cross-attention between current frame features and memory
- Mask propagation decisions

**Classification: Tier 2 -- Significant adapter (if matching is explicit); Tier 3 (if memory-based)**

**Rationale:** SAM 2's tracking relies on memory attention, which is closer to the end-to-end transformer paradigm than the explicit cost matrix paradigm. If there is a discrete matching step with scores, an adapter is feasible. If matching is purely through continuous memory attention, structural faithfulness is not achievable.

### 3.3 GeneralTrack / Universal Trackers

**Architecture:** Large pre-trained feature extractors + category-agnostic matching.

**What would need to be intercepted:**
- Feature embeddings
- Matching scores / cost matrix (if one exists)
- Assignment results

**Classification: Tier 1 (if explicit cost matrix) to Tier 2 (if matching is learned)**

**Rationale:** Depends entirely on whether the matching step uses an explicit cost matrix.

---

## 4. Summary Classification Table

| Tracker | Category | Cost Matrix? | Structural Faithfulness? | Tier | Estimated Effort |
|---------|----------|:------------:|:-----------------------:|:----:|:----------------:|
| **MOTR** | End-to-end transformer | No (attention-based) | No | **Tier 3** | 3-6 months research |
| **TrackFormer** | End-to-end transformer | No (attention-based) | No | **Tier 3** | 3-6 months research |
| **MeMOTR** | End-to-end transformer + memory | No (attention + memory) | No | **Tier 3** | 4-8 months research |
| **MPNTrack** | Graph-based | Partial (edge scores) | If linear scoring: yes | **Tier 2** | 2-4 months |
| **LPC_MOT** | Graph-based | Partial (edge scores) | If linear scoring: yes | **Tier 2** | 2-4 months |
| **GSDT** | Graph-based | Partial (edge scores) | Depends on architecture | **Tier 2** | 2-4 months |
| **MASA** | Foundation model + matching | Yes (similarity matrix) | Yes (at matching level) | **Tier 1** | 1-2 months |
| **SAM 2** | Foundation model + memory | Partial (memory attention) | Unlikely | **Tier 2-3** | 3-6 months |
| **GeneralTrack** | Foundation model + matching | Depends on implementation | Depends | **Tier 1-2** | 1-3 months |
| **SUSHI** | Hierarchical graph | Partial (hierarchical edges) | Partially | **Tier 2** | 2-4 months |

---

## 5. Required Abstraction Layer Extensions

### 5.1 For Tier 1 (Minor Adapter)

No changes to the core AuditableTracker interface. The existing `get_cost_matrix()` method works directly. The adapter simply reads the similarity/cost matrix from the tracker.

**Required work:**
- Write the adapter (~100-150 lines)
- Map the tracker's internal data structures to AuditTrack's Detection/Track/CostMatrix schemas
- Validate with the same correctness/consistency/overhead tests as SORT-family adapters

### 5.2 For Tier 2 (Significant Adapter)

Extensions to the AuditableTracker interface:

```python
class AuditableGraphTracker(AuditableTracker):
    """Extended interface for graph-based trackers."""

    @abstractmethod
    def get_edge_features(self) -> Dict[Tuple[int,int], Dict[str, float]]:
        """Return interpretable features for each edge in the association graph."""
        pass

    @abstractmethod
    def get_edge_scores(self) -> Dict[Tuple[int,int], float]:
        """Return the predicted association score for each edge."""
        pass

    @abstractmethod
    def get_graph_topology(self) -> 'GraphTopology':
        """Return the graph structure (nodes, edges, temporal connections)."""
        pass
```

**Required work:**
- Design the extended interface
- Determine whether edge scoring is decomposable (linear vs. MLP)
- If linear: implement per-feature decomposition (analogous to cost component decomposition)
- If MLP: implement gradient-based attribution (integrated gradients, etc.) and clearly state this is approximate
- Validate faithfulness (for linear: structural; for MLP: empirical only)

### 5.3 For Tier 3 (Fundamental Redesign)

A completely new abstraction layer:

```python
class AuditableAttentionTracker(ABC):
    """Interface for attention-based end-to-end trackers."""

    @abstractmethod
    def get_attention_maps(self, layer: int, head: int) -> np.ndarray:
        """Return cross-attention weights between queries and features."""
        pass

    @abstractmethod
    def get_query_states(self) -> List['QueryState']:
        """Return current state of all track/detect queries."""
        pass

    @abstractmethod
    def get_query_lifecycle(self) -> List['QueryLifecycleEvent']:
        """Return query birth/death/merge events."""
        pass

    @abstractmethod
    def get_pseudo_cost_matrix(self, method: str = "attention_rollout") -> 'CostMatrix':
        """
        Construct a pseudo-cost matrix from attention scores.
        WARNING: This is an APPROXIMATION, not structurally faithful.
        """
        pass
```

**Required work:**
- Design the attention-based audit abstraction (research problem)
- Implement attention attribution methods (rollout, relevance propagation, etc.)
- Define what "faithfulness" means in this context (cannot be structural; must define empirical faithfulness metrics)
- Validate empirically (correlation between attention-derived explanation and actual tracking decisions)
- This is a separate paper-level contribution

---

## 6. Priority Roadmap

| Priority | Category | Trackers | Timeline | Prerequisite |
|:--------:|----------|----------|----------|-------------|
| 1 (current) | SORT-family | All 7 | Current paper | None |
| 2 (near-term) | Foundation model with explicit matching | MASA, GeneralTrack | Follow-up work | Tier 1 adapter |
| 3 (medium-term) | Graph-based with linear scoring | MPNTrack, LPC_MOT | Follow-up work | Tier 2 interface extension |
| 4 (long-term) | End-to-end transformers | MOTR, TrackFormer | Separate paper | Tier 3 redesign |
| 5 (long-term) | Memory-based | MeMOTR, SAM 2 | Separate paper | Tier 3 redesign |

---

## 7. Key Takeaway for the Paper

The paper should state:

> "AuditTrack's adapter architecture is extensible by design. Foundation model trackers that use explicit matching steps (e.g., similarity matrix + Hungarian assignment) can be wrapped with minor adapter modifications (Tier 1). Graph-based trackers with interpretable edge features require interface extensions but may preserve structural faithfulness for linear scoring functions (Tier 2). End-to-end tracking transformers, where association is implicit in learned attention, would require a fundamentally different audit abstraction based on attention attribution -- this is important future work but a distinct research challenge (Tier 3)."

This framing is precise, honest, and shows the authors have thought carefully about the scope boundary.

---

*End of non-SORT adapter requirements. This document provides a technical roadmap for extending AuditTrack beyond the SORT family without overclaiming in the current paper.*
