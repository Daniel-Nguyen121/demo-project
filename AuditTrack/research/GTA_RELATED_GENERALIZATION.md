# GTA_RELATED_GENERALIZATION: Domain Generalization & Robustness in MOT

**Document type:** Literature survey (Domain A)
**Date:** 2026-04-22
**Scope:** 13 papers on domain shift, cross-dataset tracking, robust MOT under environment change, and cross-domain generalization methods

---

## Paper 1: GeneralTrack — Towards Generalizable Multi-Object Tracking

**Citation:** Zheng Qin, Le Wang, Sanping Zhou, Panpan Fu, Gang Hua, Wei Tang. "Towards Generalizable Multi-Object Tracking." CVPR 2024.

**Research question:** What factors influence a tracker's ability to generalize across diverse scenarios, and how can a single tracker handle motion-dominant and appearance-dominant scenes without per-scenario customization?

**Method summary:** GeneralTrack proposes a point-wise to instance-wise relation framework that eliminates the need to manually balance motion and appearance cues for each scenario. The authors identify a set of tracking scenario attributes (object density, motion pattern, appearance similarity) and design an architecture that adapts its reliance on different association cues accordingly, learning to generalize across five benchmarks simultaneously.

**Key findings:**
- Achieves state-of-the-art on MOT17, MOT20, DanceTrack, BDD100K, and SportsMOT with a single model
- Demonstrates that existing trackers are narrowly tailored: motion-based trackers fail on DanceTrack, appearance-based trackers fail on BDD100K
- Scenario attributes are predictive of which association cue matters most

**Strengths:**
- First systematic investigation of what makes trackers generalize or fail across domains
- Single model across five diverse benchmarks without per-domain tuning
- Principled decomposition of scenario characteristics

**Weaknesses:**
- Requires all five datasets during training; zero-shot generalization to truly unseen domains is not evaluated
- High computational cost due to the full relational reasoning module
- Does not explain individual tracking decisions or provide failure diagnosis

**Gap:** GeneralTrack improves generalization but provides no mechanism to explain WHY it fails in specific cases. When it produces an ID switch on a new domain, the user cannot determine whether the failure is due to motion surprise, appearance ambiguity, or detection miss.

**Relevance to GTA_Track:** AuditTrack's failure attribution mechanism directly addresses this gap. When a GeneralTrack-style model fails under domain shift, AuditTrack's audit trail can pinpoint the root cause (e.g., "78% of IDSW on new domain are caused by appearance ambiguity"), enabling targeted improvement rather than blind retraining.

---

## Paper 2: MASA — Matching Anything by Segmenting Anything

**Citation:** Siyuan Li, Lei Ke, Martin Danelljan, et al. "Matching Anything by Segmenting Anything." CVPR 2024 (Highlight).

**Research question:** Can a universal instance appearance model be learned from unlabeled static images (via SAM) that enables zero-shot tracking association in any domain?

**Method summary:** MASA leverages the Segment Anything Model (SAM) to generate instance-level correspondences through exhaustive data transformations on static images, learning robust appearance matching without any tracking labels. A universal MASA adapter can be attached to any detector or segmentation model to enable zero-shot tracking. The method trains only on unlabeled images yet transfers to diverse video tracking benchmarks.

**Key findings:**
- Achieves better zero-shot association performance than methods trained with fully annotated in-domain video sequences
- Works across TAO, BDD100K, MOT17, and open-vocabulary detection settings
- The adapter is modular and can be combined with any detector backbone

**Strengths:**
- True zero-shot tracking: no video annotations needed
- Universal adapter architecture compatible with existing detectors
- Strong cross-domain generalization demonstrated on diverse benchmarks

**Weaknesses:**
- Requires SAM-generated pseudo-labels; quality depends on SAM's segmentation ability
- Computationally expensive at inference due to the adapter and feature extraction
- Association decisions are opaque: no explanation of why a particular match was made

**Gap:** MASA provides strong cross-domain matching but no auditability. When association fails, users cannot determine whether the failure stems from the adapter's appearance features, the underlying detector, or the matching threshold.

**Relevance to GTA_Track:** MASA demonstrates the value of universal matching; AuditTrack demonstrates the complementary value of transparent matching. The cost decomposition in AuditTrack makes every association decision auditable, which MASA-style opaque adapters cannot provide.

---

## Paper 3: IP-MOT — Instance Prompt Learning for Cross-Domain Multi-Object Tracking

**Citation:** Run Luo et al. "IP-MOT: Instance Prompt Learning for Cross-Domain Multi-Object Tracking." arXiv:2410.23907, October 2024.

**Research question:** Can instance-level prompt learning from vision-language models bridge the domain gap in query-based MOT without per-domain annotations?

**Method summary:** IP-MOT is an end-to-end transformer tracker that generates instance-level pseudo textual descriptions via prompt-tuning on a pre-trained vision-language model (e.g., CLIP). These descriptions are domain-invariant and used to guide detection and association. A query-balanced strategy with knowledge distillation further improves cross-domain generalization.

**Key findings:**
- Competitive same-domain performance on MOT17, MOT20, DanceTrack
- Significant improvement over query-based baselines (e.g., MOTRv2) in cross-domain settings by large margins
- Instance-level prompts are more discriminative than class-level textual descriptions

**Strengths:**
- Novel use of vision-language prompts for cross-domain MOT
- Instance-level descriptions are more informative than category-level labels
- Knowledge distillation improves generalization without extra inference cost

**Weaknesses:**
- Depends on CLIP-quality vision-language alignment; may not generalize to domains poorly represented in CLIP's training data
- Transformer-based end-to-end architecture is computationally heavy; not edge-deployable
- No interpretability mechanism for association decisions

**Gap:** IP-MOT improves cross-domain tracking accuracy but provides no diagnosis when cross-domain failures occur. Users cannot determine whether a failure is due to the prompt representation, the detector, or the matching stage.

**Relevance to GTA_Track:** AuditTrack's per-decision cost decomposition provides exactly the failure diagnosis that IP-MOT lacks. Under domain shift, AuditTrack's audit trail reveals whether failures concentrate in motion (IoU cost), appearance (cosine distance), or detection (confidence), enabling targeted remediation.

---

## Paper 4: DCTrack — Cross-Domain Tracking with Domain Adaptation-Based Normalization

**Citation:** (Based on Electronics 2025, MDPI). "Multi-Object Tracking Method Based on Domain Adaptation and Camera Motion Compensation." Electronics, 14(11):2238, 2025.

**Research question:** How can ReID generalization be improved across domains for MOT, and how can camera motion artifacts be eliminated to improve tracking accuracy?

**Method summary:** DCTrack introduces two modules: (1) DA-BIN (Domain Adaptation-based Batch Instance Normalization), which dynamically balances batch normalization and instance normalization through a learnable parameter to improve ReID generalization; and (2) CMC-GP (Camera Motion Compensation on Ground Plane), which projects Kalman filter predictions to the ground plane to eliminate pseudo-motion from camera movement. Three complementary loss functions simulate failure scenarios during training.

**Key findings:**
- HOTA of 67.3% and IDF1 of 65.8% on DanceTrack
- 2.5% HOTA improvement over SMILEtrack on MOT20
- DA-BIN improves ReID generalization without requiring target domain data

**Strengths:**
- Addresses both appearance (DA-BIN) and motion (CMC-GP) aspects of domain shift
- Learnable normalization balancing is elegant and adds minimal parameters
- Ground-plane projection is physically motivated and handles real camera motion

**Weaknesses:**
- DA-BIN requires knowing that domain shift will occur; no runtime detection of shift
- CMC-GP assumes a ground plane exists, limiting applicability to non-planar scenes
- No mechanism to attribute tracking failures to specific components

**Gap:** DCTrack improves components but does not explain which component (DA-BIN vs. CMC-GP vs. detector) causes each failure. Post-hoc failure diagnosis is absent.

**Relevance to GTA_Track:** AuditTrack's failure attribution classifies each error into root causes (appearance ambiguity, motion surprise, detection miss, etc.), providing exactly the component-level diagnosis that DCTrack's architecture improvements cannot offer on their own.

---

## Paper 5: DAUMOT — Domain Adaptation for Unsupervised Multiple Object Tracking

**Citation:** Yihong Xu et al. "DAUMOT: Domain Adaptation for Unsupervised Multiple Object Tracking." INRIA, 2023.

**Research question:** Can an existing pre-trained MOT method be adapted to a new target domain without any target annotations?

**Method summary:** DAUMOT alternates between tracking and adaptation: a source-pretrained model generates pseudo-labels on the target domain, then both source labels and target pseudo-labels are used to update the model. Two adversarial losses (adversarial sequence alignment and identity-detection disentanglement) bridge the source-target domain gap.

**Key findings:**
- Benefits demonstrated on two state-of-the-art MOT methods in MOT17-to-MOT20 and MOT20-to-MOT17 transfer
- Pseudo-labeling with adversarial alignment outperforms direct transfer and naive fine-tuning
- Identity-detection disentanglement prevents the adaptation from collapsing to detection-only optimization

**Strengths:**
- Truly unsupervised: no target annotations needed
- General framework applicable to any tracking-by-detection method
- Adversarial losses specifically designed for the MOT task (not just classification)

**Weaknesses:**
- Pseudo-label quality limits adaptation performance; noisy labels propagate errors
- Only evaluated on MOT17/MOT20 transfer (same domain family: pedestrian tracking)
- No explanation of which adaptation decisions improve or harm tracking

**Gap:** DAUMOT adapts models but provides no transparency into the adaptation process or resulting tracking decisions. Users cannot audit whether adapted tracking decisions are reliable.

**Relevance to GTA_Track:** AuditTrack's audit trail could be applied to DAUMOT-adapted models to verify that adaptation improves the right cost components and that post-adaptation failures have different root-cause distributions than pre-adaptation failures.

---

## Paper 6: Bag of Tricks for Domain Adaptive Multi-Object Tracking (SIA_Track)

**Citation:** Hsu-Kuang Chiu et al. "Bag of Tricks for Domain Adaptive Multi-Object Tracking." arXiv:2205.15609, 2022. (1st place, MOTSynth2MOT17 track, BMTT 2022 Challenge.)

**Research question:** How can a tracker trained on synthetic data (MOTSynth) be adapted to perform well on real data (MOT17) without real annotations?

**Method summary:** SIA_Track combines three domain adaptation strategies: (1) pseudo-labeling that generates imperfect labels for real data using a synthetic-trained model, (2) model soups (weight averaging) to aggregate weights from iterative pseudo-labeling rounds, and (3) cross-domain mixed sampling that blends synthetic and real images during training. The method operates under the tracking-by-detection paradigm.

**Key findings:**
- First place on MOTSynth-to-MOT17 challenge track
- Model soups (weight averaging) provides stable performance improvements across pseudo-labeling iterations
- Cross-domain mixed sampling is crucial for bridging the synthetic-to-real gap

**Strengths:**
- Practical and simple techniques that combine effectively
- Directly addresses the important synthetic-to-real domain gap
- Applicable to any detection-based tracker

**Weaknesses:**
- Focuses only on the detector adaptation; association is not adapted
- Evaluated only on synthetic-to-real transfer; cross-real-domain transfer not studied
- No insight into which tracking failures are caused by remaining domain gap vs. inherent scene difficulty

**Gap:** Adapts the detector but does not diagnose tracking association failures. No failure attribution to distinguish domain-gap errors from scene-difficulty errors.

**Relevance to GTA_Track:** AuditTrack's failure attribution can distinguish "detection miss" (likely domain-gap-related) from "appearance ambiguity" or "motion surprise" (likely scene-difficulty), providing the diagnostic granularity that bag-of-tricks approaches lack.

---

## Paper 7: OC-SORT — Observation-Centric SORT for Robust Multi-Object Tracking

**Citation:** Jinkun Cao, Jiangmiao Pang, Xinshuo Weng, Rawal Khirodkar, Kris Kitani. "Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking." CVPR 2023.

**Research question:** How can Kalman filter-based trackers be made robust to occlusion and non-linear motion without adding deep appearance models?

**Method summary:** OC-SORT replaces the estimation-centric approach of standard SORT with an observation-centric one. During occlusion, instead of trusting accumulated linear state estimates, OC-SORT computes a virtual trajectory using actual observations before and after the occlusion to correct filter parameters. Observation-Centric Re-Update (ORU) fixes accumulated errors, and Observation-Centric Momentum (OCM) enforces directional consistency.

**Key findings:**
- State-of-the-art on MOT17, MOT20, KITTI, and DanceTrack
- Runs at 700+ FPS on CPU (association only) with off-the-shelf detections
- Particularly strong on DanceTrack where motion is highly non-linear

**Strengths:**
- Simple, elegant solution to a fundamental problem in KF-based tracking
- No deep learning in association: extremely fast and lightweight
- Strong theoretical motivation for observation-centric correction

**Weaknesses:**
- Relies entirely on IoU for association; no appearance model limits performance when objects overlap spatially
- Robustness is specific to occlusion/non-linear motion; does not address appearance-domain shift
- No interpretability or failure attribution mechanism

**Gap:** OC-SORT is robust to specific failure modes (occlusion, non-linear motion) but provides no diagnosis of failures. Users cannot determine whether an ID switch was caused by a remaining KF error, a detection miss, or a threshold mismatch.

**Relevance to GTA_Track:** AuditTrack's cost decomposition and failure attribution provide exactly this diagnosis. As AuditTrack uses a similar KF + IoU + Hungarian pipeline, the audit trail reveals whether OC-SORT-style improvements would have prevented a given failure (e.g., "motion surprise caused 45% of IDSW; observation-centric correction would reduce this").

---

## Paper 8: DomainBed — In Search of Lost Domain Generalization

**Citation:** Ishaan Gulrajani, David Lopez-Paz. "In Search of Lost Domain Generalization." ICLR 2021.

**Research question:** Do domain generalization algorithms actually outperform empirical risk minimization (ERM) when evaluated under fair and consistent experimental conditions?

**Method summary:** DomainBed is a standardized benchmark suite containing seven datasets, fourteen domain generalization algorithms, and three model selection criteria. All algorithms are re-implemented and evaluated under identical conditions (same architectures, hyperparameter search budgets, and selection protocols) to enable fair comparison.

**Key findings:**
- When carefully implemented and tuned, ERM outperforms all domain generalization algorithms in terms of average performance
- No algorithm outperforms ERM by more than one point under fair comparison
- Model selection criteria matter as much as the algorithm choice
- Previous reported gains were largely due to inconsistent experimental conditions

**Strengths:**
- Rigorous methodology that exposed inflated claims in the DG literature
- Standardized framework enabling reproducible comparison
- Influential: shifted the field's understanding of what actually works

**Weaknesses:**
- Focused on image classification, not tracking or temporal tasks
- Does not address how DG findings translate to multi-task settings (detection + association)
- The "ERM is competitive" finding does not provide actionable guidance for improvement

**Gap:** DomainBed establishes that DG algorithms do not clearly help for classification. The analogous question for MOT (does domain adaptation help tracking?) remains unanswered, and no DomainBed-style standardized benchmark exists for tracking generalization.

**Relevance to GTA_Track:** DomainBed's methodological lessons apply directly: AuditTrack should report results under fair conditions and not overclaim generalization. More importantly, AuditTrack's failure attribution provides the diagnostic granularity that DomainBed-style evaluation lacks — instead of just measuring aggregate HOTA drop under domain shift, AuditTrack reveals which decision components degrade.

---

## Paper 9: UniTrack — Unified Tracking with a Single Appearance Model

**Citation:** Zhongdao Wang et al. "Do Different Tracking Tasks Require Different Appearance Models?" NeurIPS 2021.

**Research question:** Can a single, task-agnostic appearance model support multiple tracking tasks (SOT, MOT, VOS, MOTS, pose tracking) across domains?

**Method summary:** UniTrack consists of a shared base appearance model (trained in supervised or self-supervised fashion) and multiple parameter-free algorithmic heads (propagation and association) that operate on deep features. Task-specific solutions adapt these primitives to each tracking task without additional training.

**Key findings:**
- A single appearance model achieves competitive performance against specialized methods across all five tracking tasks
- Self-supervised representations (e.g., from MoCo) transfer well across tasks and domains
- The framework demonstrates that appearance representation generalizes better than task-specific engineering

**Strengths:**
- Elegant unified framework demonstrating cross-task and cross-domain generalization
- Parameter-free association heads make the system transparent and modular
- Demonstrates that representation quality is more important than task-specific design

**Weaknesses:**
- Performance is competitive but not state-of-the-art on any single task
- Does not provide failure analysis when the shared representation fails on specific domains
- Self-supervised features may not capture domain-specific discriminative information

**Gap:** UniTrack shows that shared representations generalize, but provides no mechanism to diagnose when and why the shared representation is insufficient for a specific domain or scenario.

**Relevance to GTA_Track:** AuditTrack's approach is complementary — while UniTrack focuses on what representations generalize, AuditTrack focuses on explaining why specific decisions fail. Together, they address the "what" and "why" of cross-domain tracking.

---

## Paper 10: Z-GMOT — Zero-Shot Generic Multiple Object Tracking

**Citation:** Kim Hoang Tran et al. "Z-GMOT: Zero-shot Generic Multiple Object Tracking." NAACL 2024 Findings.

**Research question:** Can a tracker operate on never-before-seen object categories using only textual descriptions, without predefined categories or initial bounding boxes?

**Method summary:** Z-GMOT introduces iGLIP (improved Grounded Language-Image Pretraining) for detecting unseen objects from textual descriptions, and MA-SORT for association combining motion and appearance cues. The Referring GMOT dataset provides videos with detailed textual attribute descriptions. The system operates in a zero-shot setting with no category-specific training.

**Key findings:**
- Tracks never-seen categories from textual descriptions alone
- MA-SORT integrating motion and appearance outperforms motion-only or appearance-only baselines
- Referring GMOT dataset enables benchmarking of open-vocabulary tracking

**Strengths:**
- True zero-shot tracking capability: no target-domain training data needed
- Language-guided detection enables open-vocabulary operation
- Introduces a new benchmark for evaluating generalization to unseen categories

**Weaknesses:**
- Depends heavily on the vision-language model's quality; fails when textual descriptions are ambiguous
- Not real-time: heavy vision-language backbone limits deployment
- Association decisions are opaque

**Gap:** Z-GMOT enables tracking unseen categories but provides no explanation of tracking decisions. When it fails on a new category, users cannot determine whether the failure is in detection (iGLIP) or association (MA-SORT).

**Relevance to GTA_Track:** AuditTrack's failure attribution separates detection failures from association failures, providing the diagnostic capability that Z-GMOT's pipeline lacks.

---

## Paper 11: Multi-Object Tracking in the Dark (LTrack)

**Citation:** Xinzhe Wang, Kang Ma, Qiankun Liu, Yunhao Zou, Yinqiang Zheng. "Multi-Object Tracking in the Dark." CVPR 2024.

**Research question:** How can multi-object tracking be made robust under low-light conditions where sensor noise and poor image quality degrade both detection and association?

**Method summary:** LTrack introduces an adaptive low-pass downsample module to enhance low-frequency image components while suppressing sensor noise, and a degradation suppression learning strategy that trains the model to extract invariant features under varying noise and quality degradation. The LMOT dataset provides paired low-light/normal-light videos with tracking annotations.

**Key findings:**
- Standard trackers degrade severely under low light (MOTA drops 15-30% from normal to low light)
- The adaptive low-pass module recovers most of the lost performance
- Degradation suppression learning provides robustness without requiring paired data at test time

**Strengths:**
- Addresses a critical real-world robustness gap (nighttime, indoor, adverse weather)
- Provides a new benchmark (LMOT) enabling systematic evaluation
- Physically motivated noise suppression approach

**Weaknesses:**
- Focused only on low-light; does not address other environmental changes (weather, viewpoint)
- Requires training with degraded data; not a test-time adaptation method
- No explanation of how low-light conditions affect specific tracking decisions

**Gap:** LTrack improves robustness under low light but does not diagnose which tracking decisions are affected by degradation. Users cannot distinguish between failures caused by image quality vs. inherent scene difficulty.

**Relevance to GTA_Track:** AuditTrack's confidence cost term directly reflects detector uncertainty, which increases under low-light conditions. The failure attribution module would classify low-light failures as "confidence drop" or "detection miss," providing the environmental-failure diagnosis that LTrack lacks.

---

## Paper 12: BoT-SORT — Robust Associations Multi-Pedestrian Tracking

**Citation:** Nir Aharon, Roy Orfaig, Ben-Zion Bobrovsky. "BoT-SORT: Robust Associations Multi-Pedestrian Tracking." arXiv:2206.14651, 2022.

**Research question:** How can motion and appearance information be combined with camera-motion compensation for robust multi-pedestrian tracking?

**Method summary:** BoT-SORT fuses IoU-based matching with ReID-based appearance matching, incorporates camera motion compensation (CMC) to handle camera vibration/movement, and uses an improved Kalman filter state vector. The approach combines conventional (KF, IoU, CMC) and deep learning (ReID) components for robust association.

**Key findings:**
- Ranks first on MOT17 and MOT20 test sets in MOTA (80.5), IDF1 (80.2), and HOTA (65.0)
- Camera motion compensation is critical for moving-camera scenarios
- Combined motion + appearance matching outperforms either alone

**Strengths:**
- Strong empirical results through principled combination of existing techniques
- Camera motion compensation addresses a practical deployment concern
- ReID integration improves association under occlusion

**Weaknesses:**
- ReID model adds computational cost and may not generalize across domains
- No mechanism to explain which cost component (IoU vs. ReID vs. CMC) drives each decision
- CMC requires feature point extraction, adding pipeline complexity

**Gap:** BoT-SORT combines multiple cues but does not decompose their contributions to individual decisions. Users cannot determine whether a specific match was driven by motion or appearance.

**Relevance to GTA_Track:** AuditTrack's cost decomposition is designed exactly to provide this transparency. Each matched pair's audit record shows the contribution of motion (IoU cost), appearance (cosine cost), and confidence, enabling practitioners to understand what drives each decision.

---

## Paper 13: SportsMOT — A Large Multi-Object Tracking Dataset in Multiple Sports Scenes

**Citation:** Yutao Cui, Chenkai Zeng, et al. "SportsMOT: A Large Multi-Object Tracking Dataset in Multiple Sports Scenes." ICCV 2023.

**Research question:** How do existing trackers perform on scenarios with fast/variable-speed motion and similar yet distinguishable appearance (as in team sports)?

**Method summary:** SportsMOT provides 240 videos across basketball, volleyball, and football with over 150K frames and 1.6M bounding boxes. The dataset is designed to stress-test both motion and appearance association with its two core properties: (1) fast and variable-speed motion requiring sophisticated motion modeling, and (2) similar yet distinguishable appearance requiring fine-grained appearance discrimination (e.g., distinguishing players on the same team).

**Key findings:**
- Existing motion-based trackers (ByteTrack, OC-SORT) struggle with fast non-linear sports motion
- Appearance-based trackers struggle with similar-looking players
- Dataset exposes the generalization gap: models tuned for pedestrian MOT fail on sports

**Strengths:**
- Large-scale benchmark exposing real generalization failures
- Multi-sport diversity tests robustness across different scenarios
- Clear experimental analysis of why existing trackers fail

**Weaknesses:**
- Diagnostic analysis is dataset-level (aggregate metrics), not decision-level
- Does not provide per-failure-type breakdown (motion vs. appearance vs. detection)
- Limited to sports domain; cross-domain evaluation not the primary focus

**Gap:** SportsMOT reveals that trackers fail across scenarios but does not provide per-decision failure diagnosis. The aggregate analysis tells users "trackers fail on sports" but not "this specific failure was caused by appearance ambiguity between players 5 and 7."

**Relevance to GTA_Track:** AuditTrack's failure attribution would provide exactly this per-decision diagnosis on SportsMOT: classifying each IDSW into appearance ambiguity, motion surprise, etc., enabling targeted improvements for sports tracking.

---

## Gap Analysis for GTA_Track

### What Existing Work Addresses

The 13 papers surveyed cover significant ground in generalization and robustness for MOT:

1. **Cross-domain generalization:** GeneralTrack, MASA, IP-MOT, and UniTrack demonstrate various approaches to building trackers that work across domains.
2. **Domain adaptation:** DAUMOT, SIA_Track (Bag of Tricks), and DCTrack provide methods to adapt trackers from source to target domains.
3. **Robustness under adversity:** OC-SORT handles occlusion and non-linear motion; LTrack handles low-light degradation; BoT-SORT handles camera motion.
4. **Evaluation methodology:** DomainBed establishes rigorous evaluation standards; SportsMOT exposes cross-scenario failures; Z-GMOT benchmarks zero-shot generalization.

### What No Existing Work Provides

Despite this progress, a critical capability is missing from ALL surveyed papers:

**No prior work provides per-decision failure attribution under domain shift.**

Specifically:

| Capability | Existing Work | AuditTrack |
|-----------|--------------|------------|
| Identifies that domain shift degrades tracking | Yes (all papers) | Yes |
| Improves accuracy under domain shift | Yes (GeneralTrack, MASA, IP-MOT, DCTrack, DAUMOT) | Not claimed |
| Explains WHY a specific ID switch occurred | No | Yes (cost decomposition) |
| Attributes each failure to a root cause category | No | Yes (6 failure categories) |
| Quantifies how close the correct match was | No | Yes (decision margin) |
| Provides actionable per-domain failure distributions | No | Yes (e.g., "78% of IDSW on DanceTrack = appearance ambiguity") |
| Validates explanations quantitatively (faithfulness) | No | Yes (ablation rate > 60%, AUC > 0.65) |

### The Specific Gap AuditTrack Fills

When a state-of-the-art tracker (GeneralTrack, MASA, or any other) is deployed on a new domain and its HOTA drops from 65% to 50%, practitioners face a diagnostic void:

1. **Is the detector failing?** (Domain shift degrades detection confidence or recall)
2. **Is the motion model failing?** (New domain has different motion patterns)
3. **Is the appearance model failing?** (New domain has different appearance distributions)
4. **Are the thresholds wrong?** (Thresholds tuned for source domain are too strict/loose)

No existing paper answers these questions at the per-decision level. AuditTrack's audit trail provides:
- Per-decision cost breakdown showing which term (IoU, appearance, confidence) drove each match
- Failure attribution classifying each error into detection miss, appearance ambiguity, motion surprise, threshold mismatch, occlusion, or confidence drop
- Aggregate failure distributions per domain, enabling targeted improvement strategies

This is the contribution that makes AuditTrack complementary to (not competitive with) the generalization methods surveyed above. A practitioner could deploy MASA for cross-domain matching AND AuditTrack's audit framework for failure diagnosis, combining the strengths of both approaches.

---

*End of Domain A survey. 13 papers reviewed.*
