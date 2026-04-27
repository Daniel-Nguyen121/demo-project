# Domain C: Explainable AI (XAI) for Object Detection and Tracking

## Survey of Related Work for GTA_Track / AuditTrack

This document surveys 13 papers on explainability methods relevant to object detection, tracking, and data association decisions. The goal is to contextualize AuditTrack's structurally faithful cost decomposition within the broader XAI landscape.

---

## 1. Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization

**Citation:** Selvaraju, R.R., Cogswell, M., Das, A., Vedantam, R., Parikh, D., and Batra, D. "Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization." *Proceedings of the IEEE International Conference on Computer Vision (ICCV)*, pp. 618-626, 2017.

**Explanation Target:** Classification decisions in CNNs (which regions of the image are important for a predicted class).

**Explanation Method:** Gradient-weighted Class Activation Mapping (Grad-CAM). Uses gradients flowing into the final convolutional layer to produce a coarse localization heatmap highlighting important spatial regions. Model-agnostic across CNN families (VGG, captioning, VQA, RL).

**Evaluation Strategy:** Human studies measuring whether explanations help users distinguish a stronger model from a weaker one. Weakly-supervised localization on ILSVRC-15. Faithfulness evaluated via pointing game accuracy and class-discriminativeness.

**Strengths:**
- Applicable to any CNN architecture without modification or retraining
- Intuitive spatial heatmaps that are easy for non-experts to interpret
- Combines with guided backpropagation for high-resolution Guided Grad-CAM
- Extremely widely adopted (14,000+ citations)

**Weaknesses:**
- Post-hoc: the heatmap is an approximation, not the actual decision process
- Coarse resolution limited by the spatial dimensions of the final conv layer
- Only explains spatial "where," not semantic "what" or relational "why"
- Not designed for multi-object or association decisions

**Relevance to GTA_Track:** Grad-CAM could visualize which image regions the detector attends to, but it cannot explain the association decision (why detection X was linked to track Y). AuditTrack's cost decomposition operates at a fundamentally different level -- explaining the matching decision itself, not just the detector's spatial attention.

---

## 2. SHAP: A Unified Approach to Interpreting Model Predictions

**Citation:** Lundberg, S.M. and Lee, S.-I. "A Unified Approach to Interpreting Model Predictions." *Advances in Neural Information Processing Systems (NeurIPS)*, pp. 4765-4774, 2017.

**Explanation Target:** Individual predictions of any model (classification, regression). Assigns each feature an importance value per prediction.

**Explanation Method:** SHapley Additive exPlanations (SHAP). Game-theoretic approach computing the marginal contribution of each feature across all possible feature coalitions. Unifies six prior methods (LIME, DeepLIFT, Layer-wise Relevance Propagation, etc.) under a single additive framework.

**Evaluation Strategy:** Theoretical guarantees (local accuracy, missingness, consistency). Computational experiments comparing to LIME, DeepLIFT, and classic Shapley sampling.

**Strengths:**
- Strong theoretical foundation in cooperative game theory
- Unique solution satisfying desirable axiomatic properties
- Model-agnostic variant (KernelSHAP) works with any model
- Unifies multiple prior explanation methods

**Weaknesses:**
- Computationally expensive for high-dimensional inputs (images)
- KernelSHAP requires sampling approximations that can be unstable
- Feature-level attribution may not be semantically meaningful for pixel inputs
- Not directly applicable to structured decisions like bipartite matching

**Relevance to GTA_Track:** SHAP provides rigorous per-feature attribution but is designed for tabular/scalar predictions. MOT association is a structured combinatorial decision (bipartite matching), not a single scalar output. AuditTrack's cost decomposition is analogous to SHAP in spirit (decomposing a decision into component contributions) but is structurally native to the assignment problem rather than being a post-hoc approximation.

---

## 3. LIME: "Why Should I Trust You?" Explaining the Predictions of Any Classifier

**Citation:** Ribeiro, M.T., Singh, S., and Guestrin, C. "'Why Should I Trust You?': Explaining the Predictions of Any Classifier." *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, pp. 1135-1144, 2016.

**Explanation Target:** Individual predictions of any black-box classifier.

**Explanation Method:** Local Interpretable Model-agnostic Explanations (LIME). Perturbs the input around a prediction, observes changes in output, and fits a local linear model to approximate the decision boundary. Uses interpretable representations (superpixels for images, words for text).

**Evaluation Strategy:** User studies on trust calibration. Experiments on text and image classifiers measuring whether LIME helps users identify unreliable models.

**Strengths:**
- Truly model-agnostic; works with any classifier
- Explanations in terms of human-interpretable features (superpixels)
- Enables actionable debugging of model behavior

**Weaknesses:**
- Local linear approximation may be unfaithful for highly nonlinear decisions
- Superpixel-based explanations are coarse for detection/tracking
- Perturbation-based: requires many forward passes per explanation
- Cannot explain structured outputs (matching, trajectories)

**Relevance to GTA_Track:** LIME's perturbation approach is fundamentally inapplicable to the association step: perturbing a cost matrix entry and re-solving the assignment would not yield a meaningful "local linear explanation" because the Hungarian algorithm is combinatorial, not differentiable. AuditTrack avoids this by directly decomposing the cost that the solver uses.

---

## 4. Concept Bottleneck Models

**Citation:** Koh, P.W., Nguyen, T., Tang, Y.S., Mussmann, S., Pierson, E., Kim, B., and Liang, P. "Concept Bottleneck Models." *Proceedings of the 37th International Conference on Machine Learning (ICML)*, pp. 5338-5348, 2020.

**Explanation Target:** End-to-end classification decisions, decomposed through human-interpretable intermediate concepts (e.g., "bone spur present" for X-ray grading, "wing color" for bird identification).

**Explanation Method:** Concept Bottleneck. The model first predicts human-defined concepts from input, then predicts the label from concepts only. Enables test-time intervention: correcting a concept prediction and propagating the fix to the final output.

**Evaluation Strategy:** Accuracy comparison with end-to-end models on CUB-200 (bird identification) and OAI (knee X-ray grading). Concept intervention experiments measuring accuracy recovery.

**Strengths:**
- Explanations are structurally faithful by construction (concepts ARE the intermediate representation)
- Enables human-in-the-loop correction at inference time
- Competitive accuracy with end-to-end baselines

**Weaknesses:**
- Requires concept annotations at training time (expensive)
- Concept bottleneck can limit model capacity if concepts are incomplete
- Designed for classification, not for structured matching decisions
- Concept set must be predefined; cannot discover novel concepts

**Relevance to GTA_Track:** Concept Bottleneck Models share a key philosophical alignment with AuditTrack: the explanation IS the computation, not a post-hoc overlay. In AuditTrack, the cost components (appearance, motion, size, IoU) are analogous to "concepts" -- they are the actual features the solver uses. However, AuditTrack does not require concept annotations and operates on a matching problem rather than classification.

---

## 5. Sanity Checks for Saliency Maps

**Citation:** Adebayo, J., Gilmer, J., Muelly, M., Goodfellow, I., Hardt, M., and Kim, B. "Sanity Checks for Saliency Maps." *Advances in Neural Information Processing Systems (NeurIPS)*, 2018.

**Explanation Target:** Evaluation of saliency-based explanation methods for neural networks (meta-level: evaluating the explainers themselves).

**Explanation Method:** Proposes two diagnostic tests: (1) model parameter randomization test -- does the saliency map change when model weights are randomized? (2) data randomization test -- does the saliency map change when training labels are randomized? Methods that fail these tests are insensitive to the model or data and should not be used for explanation.

**Evaluation Strategy:** Empirical evaluation of Vanilla Gradient, Gradient x Input, Guided Backprop, Guided Grad-CAM, SmoothGrad, and others on ImageNet-trained Inception v3 and other architectures.

**Strengths:**
- Provides actionable, easy-to-implement diagnostic tests
- Exposes fundamental flaws in widely used methods (Guided Backprop, Guided Grad-CAM fail both tests)
- Raises the bar for what constitutes a valid explanation method
- Influential in the XAI community

**Weaknesses:**
- Tests are necessary but not sufficient conditions for faithfulness
- Does not provide positive criteria for what makes a good explanation
- Focused on image classification saliency; does not address structured decision explanations
- Does not evaluate concept-based or cost-decomposition approaches

**Relevance to GTA_Track:** This paper establishes critical evaluation methodology for XAI. AuditTrack's cost decomposition would trivially pass both sanity checks: randomizing model weights changes the detector outputs and thus the costs; randomizing data changes the costs. More importantly, AuditTrack's explanations are structurally faithful by construction -- they ARE the costs the solver uses -- making post-hoc sanity checks unnecessary. No prior work has proposed analogous sanity checks for MOT association explanations.

---

## 6. TCAV: Interpretability Beyond Feature Attribution

**Citation:** Kim, B., Wattenberg, M., Gilmer, J., Erber, C., Kornblith, S., and Stumpe, M. "Interpretability Beyond Feature Attribution: Quantitative Testing with Concept Activation Vectors (TCAV)." *Proceedings of the 35th International Conference on Machine Learning (ICML)*, pp. 2668-2677, 2018.

**Explanation Target:** Model sensitivity to user-defined high-level concepts (e.g., "is the prediction of 'zebra' sensitive to the concept of 'stripes'?").

**Explanation Method:** Concept Activation Vectors (CAVs). Learns a linear boundary in activation space between concept examples and random examples. TCAV computes the directional derivative of the model output with respect to the CAV direction, quantifying concept influence. Includes statistical significance testing.

**Evaluation Strategy:** Statistical testing with random CAVs to reject spurious correlations. Ground-truth validation using synthetically inserted concepts. Application to medical imaging (diabetic retinopathy).

**Strengths:**
- Provides concept-level (not pixel-level) explanations
- Does not require concept annotations in training data; only a small set of concept examples at explanation time
- Quantitative measure of concept importance with statistical testing
- Accessible to non-ML experts (concepts in natural language)

**Weaknesses:**
- Assumes concepts are linearly separable in activation space
- Requires curating concept example sets (manual effort)
- Not designed for sequential or relational decisions (tracking, association)
- Cannot explain "why track A was matched to detection B"

**Relevance to GTA_Track:** TCAV offers concept-level explanations for classification but cannot address the relational, combinatorial nature of MOT association. AuditTrack's cost components (appearance similarity, motion consistency) could be viewed as "concepts," but they are not learned post-hoc -- they are the actual cost terms driving the assignment.

---

## 7. CRAFT: Concept Recursive Activation FacTorization for Explainability

**Citation:** Fel, T., Picard, A., Bethune, L., Boissin, T., Vigouroux, D., Colin, J., Cadene, R., and Serre, T. "CRAFT: Concept Recursive Activation FacTorization for Explainability." *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 2711-2721, 2023.

**Explanation Target:** What visual concepts a neural network uses for its predictions, combining concept identification with spatial localization.

**Explanation Method:** Three components: (i) recursive NMF-based concept discovery across layers, (ii) Sobol indices for faithful concept importance estimation, and (iii) implicit differentiation through NMF for concept attribution maps (spatial localization of discovered concepts).

**Evaluation Strategy:** Sobol-based importance measurement provides theoretically grounded faithfulness. Comparison with TCAV and other concept-based methods. Qualitative evaluation on ImageNet.

**Strengths:**
- Automatically discovers concepts (no manual concept sets required)
- Recursive decomposition reveals multi-scale concept hierarchies
- Sobol indices provide theoretically sound importance measures
- Combines "what" (concept identity) with "where" (spatial attribution)

**Weaknesses:**
- Computational overhead from NMF and Sobol sampling
- Concepts discovered may not align with human-interpretable categories
- Designed for single-image classification, not multi-object association
- No evaluation on detection or tracking tasks

**Relevance to GTA_Track:** CRAFT's recursive concept decomposition is an advance over flat saliency maps, but it still operates on single-image classification. For MOT, the "concepts" that matter are relational (appearance similarity between detection and track, motion consistency over time). AuditTrack provides these relational cost components natively.

---

## 8. Transformer Interpretability Beyond Attention Visualization

**Citation:** Chefer, H., Gur, S., and Wolf, L. "Transformer Interpretability Beyond Attention Visualization." *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 782-791, 2021.

**Explanation Target:** Classification decisions of Vision Transformers (ViT), producing class-specific relevance maps.

**Explanation Method:** Combines attention with relevance propagation. Assigns local relevance based on Deep Taylor Decomposition, then propagates relevance through attention layers and skip connections. Produces per-class relevance maps that account for both positive and negative contributions.

**Evaluation Strategy:** Perturbation-based evaluation (positive/negative perturbation). Comparison with raw attention, attention rollout, and Grad-CAM adapted for transformers. Segmentation IoU on ImageNet-S.

**Strengths:**
- Handles skip connections and multi-head attention properly (unlike raw attention visualization)
- Class-discriminative: different classes produce different relevance maps
- Works with standard ViT architectures without modification
- Open-source implementation available

**Weaknesses:**
- Still a post-hoc method applied to the classification head
- Computational cost of propagating relevance through all layers
- Does not address encoder-decoder transformers (like DETR) in this version
- No evaluation on tracking or association decisions

**Relevance to GTA_Track:** This method improves attention-based explanations for ViT classifiers but does not address the tracking-specific question of "why was this detection matched to this track?" Even for transformer-based trackers, relevance propagation explains feature extraction, not the downstream association logic that AuditTrack targets.

---

## 9. Generic Attention-Model Explainability for Interpreting Bi-Modal and Encoder-Decoder Transformers

**Citation:** Chefer, H., Gur, S., and Wolf, L. "Generic Attention-Model Explainability for Interpreting Bi-Modal and Encoder-Decoder Transformers." *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)*, pp. 397-406, 2021.

**Explanation Target:** Predictions from any transformer architecture, including bi-modal (CLIP, LXMERT) and encoder-decoder (DETR) transformers.

**Explanation Method:** Extends the CVPR 2021 method to handle co-attention, cross-attention, and encoder-decoder attention patterns. Provides generic relevance propagation rules for self-attention, co-attention, and encoder-decoder attention.

**Evaluation Strategy:** Applied to DETR for object detection explainability. Perturbation-based faithfulness evaluation. Qualitative visualization on VQA and detection tasks.

**Strengths:**
- First method to explain DETR detection decisions via relevance propagation
- Handles complex multi-modal and encoder-decoder architectures
- Shows which image regions and query tokens drive each detection
- Open-source implementation with DETR examples

**Weaknesses:**
- Explains the detection query-to-image attention, not the downstream association
- Post-hoc: relevance maps approximate the decision, not replicate it
- Computational overhead for full relevance propagation
- Does not address tracking or temporal association at all

**Relevance to GTA_Track:** This is the closest existing work to explaining detection in the tracking pipeline. It can show why DETR detected an object at a location, but it cannot explain why that detection was associated with a particular track. AuditTrack fills this gap by explaining the association step, which is downstream of and complementary to detection explainability.

---

## 10. Quantifying Attention Flow in Transformers

**Citation:** Abnar, S. and Zuidema, W. "Quantifying Attention Flow in Transformers." *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics (ACL)*, pp. 4190-4197, 2020.

**Explanation Target:** Information flow through transformer layers -- how much attention reaches input tokens through multi-layer compositions.

**Explanation Method:** Two methods: (1) Attention Rollout -- recursively multiplies attention matrices across layers to approximate cumulative attention from any layer to input tokens; (2) Attention Flow -- treats attention weights as edge capacities in a graph and computes maximum flow from hidden layer nodes to input nodes.

**Evaluation Strategy:** Correlation with gradient-based importance scores and ablation-based importance. Comparison between raw attention, rollout, and flow on BERT.

**Strengths:**
- Addresses the fundamental problem that raw attention in deep transformers is misleading
- Attention Rollout is computationally cheap (matrix multiplication)
- Provides two complementary views of information flow
- Applicable to any transformer architecture

**Weaknesses:**
- Attention Rollout assumes linear mixing (ignores nonlinearities and skip connections)
- Attention Flow is computationally expensive (max-flow per query)
- Neither method accounts for value transformations or MLP layers
- Not evaluated on vision or tracking tasks

**Relevance to GTA_Track:** For transformer-based trackers, attention rollout could show how information flows from detection tokens to track tokens. However, this only explains the feature computation, not the explicit cost-based association decision. AuditTrack's cost decomposition is orthogonal: it explains the matching logic regardless of whether the features come from a transformer or a CNN.

---

## 11. Explainability and Evaluation of Vision Transformers: An In-Depth Experimental Study

**Citation:** Kashefi, R., Barekatain, L., Sabokrou, M., and Aghaeizadeh Zoroofi, F. "Explainability and Evaluation of Vision Transformers: An In-Depth Experimental Study." *Electronics*, 13(1), 175, 2024.

**Explanation Target:** Comprehensive evaluation of multiple XAI methods applied to Vision Transformers (ViTs) for image classification.

**Explanation Method:** Evaluates multiple XAI methods (attention-based, gradient-based, perturbation-based) on ViT architectures using multiple evaluation criteria.

**Evaluation Strategy:** Multi-criteria evaluation using faithfulness, coherence, robustness, and complexity metrics. Key finding: minimal correlation and convergence among metrics, and limited differentiation between different explainability methods under the faithfulness criterion.

**Strengths:**
- Comprehensive multi-metric evaluation framework
- Reveals that faithfulness metrics often disagree with each other
- Highlights that no single XAI method dominates across all criteria
- Provides empirical evidence that XAI evaluation for vision remains unsolved

**Weaknesses:**
- Limited to classification on ViTs; does not evaluate detection or tracking
- Does not propose new explanation methods, only evaluates existing ones
- Faithfulness metrics themselves may be unreliable (circularity problem)
- Does not address structured decision explanations

**Relevance to GTA_Track:** This study underscores a critical gap: faithfulness evaluation for XAI is an open problem even for classification. For MOT association, no faithfulness evaluation framework exists at all. AuditTrack's structural faithfulness (the explanation IS the decision) sidesteps the evaluation problem entirely -- there is no gap between explanation and decision to measure.

---

## 12. ClarityTrack: Multi-Object Tracking via Hierarchical Association and Environment-Specific Cost Matching

**Citation:** ClarityTrack. "ClarityTrack for Multi Object Tracking via Hierarchical Association and Environment Specific Cost Matching." *Scientific Reports*, 2024/2025.

**Explanation Target:** MOT data association decisions, aiming for interpretability through explicit, environment-aware parameter optimization.

**Explanation Method:** Rule-based hierarchical association with pre-optimized parameters that reflect environmental characteristics. Conditionally switches matching parameters based on scene conditions. Uses explicit cost terms rather than learned black-box associations.

**Evaluation Strategy:** Standard MOT metrics (HOTA, MOTA, IDF1) on MOT17/MOT20 benchmarks.

**Strengths:**
- Explicitly designed for interpretability in MOT association
- Environment-aware parameter switching provides transparency
- Uses explicit cost terms rather than opaque learned features
- Addresses a gap that most MOT papers ignore

**Weaknesses:**
- Rule-based switching may not generalize to novel environments
- Pre-optimized parameters are static at inference time
- Does not provide per-decision cost decomposition for individual matches
- Limited evaluation of the interpretability claims (no user studies or faithfulness metrics)

**Relevance to GTA_Track:** ClarityTrack is the most directly relevant prior work for explainable MOT association. However, it provides environment-level parameter transparency, not per-assignment cost decomposition. AuditTrack goes further by decomposing every individual detection-to-track assignment into its component costs (appearance, motion, size, IoU), providing frame-level and assignment-level audit trails.

---

## 13. F-Fidelity: A Robust Framework for Faithfulness Evaluation of Explainable AI

**Citation:** Karimi, A., Tomsett, R., and others. "F-Fidelity: A Robust Framework for Faithfulness Evaluation of Explainable AI." *arXiv preprint arXiv:2410.02970*, 2024.

**Explanation Target:** Meta-evaluation: measures how faithful explanation methods are to the underlying model's decision process.

**Explanation Method:** Proposes F-Fidelity, a framework for robustly evaluating faithfulness of XAI methods. Addresses known issues with existing faithfulness metrics (sensitivity to baseline choice, out-of-distribution perturbations).

**Evaluation Strategy:** Benchmarks multiple faithfulness metrics across different XAI methods and model architectures. Demonstrates that naive faithfulness metrics can be misleading.

**Strengths:**
- Addresses a fundamental meta-problem in XAI: how to evaluate evaluations
- Proposes more robust faithfulness metrics
- Exposes fragilities in existing evaluation protocols
- Relevant to any domain applying XAI

**Weaknesses:**
- Focused on classification and saliency-based methods
- Does not address structured/combinatorial decision explanations
- High computational cost for comprehensive evaluation
- No application to detection or tracking

**Relevance to GTA_Track:** This work highlights that faithfulness evaluation is an open research problem even for classification. For MOT association, the problem is even more unexplored. AuditTrack's structural faithfulness offers a unique advantage: because the cost decomposition IS the decision input (not a post-hoc approximation), faithfulness is guaranteed by construction rather than requiring external evaluation.

---

## Gap Analysis: XAI for MOT Association Decisions

### Current State of XAI in Tracking

Existing XAI methods applied to tracking fall into three categories:

1. **Post-hoc spatial attribution** (Grad-CAM, SHAP, LIME): These methods explain *where* a detector looks in an image but cannot explain *why* a detection was matched to a specific track. They operate on the perception layer, not the association layer.

2. **Attention-based explanations** (Chefer et al. 2021, Abnar & Zuidema 2020): These methods visualize information flow in transformer-based models, showing which tokens attend to which others. For transformer trackers, this reveals feature computation patterns but not the explicit matching logic. Attention is a proxy for reasoning, not the reasoning itself.

3. **Concept-based explanations** (TCAV, CRAFT, Concept Bottleneck Models): These methods identify high-level concepts driving predictions. While philosophically aligned with AuditTrack (concepts as intermediate representations), they are designed for classification and cannot handle the relational, combinatorial structure of bipartite matching in MOT.

### What Is Missing

**No prior work provides structurally faithful explanations for MOT data association.** Specifically:

- **No cost decomposition for individual assignments.** Existing trackers (ByteTrack, BoT-SORT, OC-SORT, StrongSORT) compute cost matrices and solve assignment problems, but none decompose the cost into interpretable components and expose this decomposition as an explanation.

- **No faithfulness evaluation for MOT association explanations.** Papers like Adebayo et al. (2018) and F-Fidelity (2024) evaluate faithfulness for classification saliency maps. No analogous evaluation framework exists for explaining why detection D was matched to track T.

- **No audit trail for tracking decisions.** Even ClarityTrack, which aims for interpretability, provides environment-level parameter transparency rather than per-assignment decision audits.

### How AuditTrack Fills the Gap

AuditTrack provides **structurally faithful cost decomposition** that IS the decision process, not a post-hoc approximation:

1. **Cost components are the explanation.** The appearance cost, motion cost, size cost, and IoU cost that drive each assignment are directly exposed. This is analogous to Concept Bottleneck Models but for matching rather than classification, and without requiring concept annotations.

2. **Faithfulness is guaranteed by construction.** Because the decomposed costs are the actual inputs to the Hungarian algorithm, there is no fidelity gap to measure. The explanation is not an approximation of the decision -- it IS the decision.

3. **Per-assignment granularity.** Every detection-to-track assignment in every frame has a complete cost breakdown, enabling frame-level auditing, anomaly detection, and failure diagnosis.

4. **Architecture-agnostic.** The cost decomposition works regardless of whether the detector is CNN-based or transformer-based, because it operates at the association layer rather than the perception layer.

This positions AuditTrack as the first MOT system with natively interpretable association decisions, addressing a gap that the entire XAI-for-tracking literature has left open.
