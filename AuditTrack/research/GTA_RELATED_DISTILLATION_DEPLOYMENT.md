# Domain D: Knowledge Distillation, Model Compression, and Deployment for Detection/Tracking

## Survey of Related Work for GTA_Track

This document surveys 11 papers on knowledge distillation, model compression (pruning, quantization), and efficient deployment relevant to the GTA_Track detection and tracking pipeline.

---

## 1. Distilling the Knowledge in a Neural Network

**Citation:** Hinton, G., Vinyals, O., and Dean, J. "Distilling the Knowledge in a Neural Network." *arXiv preprint arXiv:1503.02531*, 2015. (Presented at NeurIPS 2014 Deep Learning Workshop.)

**Compression Method:** Knowledge Distillation (KD) via soft targets. The student network is trained to match the teacher's softened output distribution (using a temperature parameter T in the softmax), transferring "dark knowledge" from the teacher's output probabilities.

**Source -> Target Model:** Ensemble of large models -> single compact model. Demonstrated on MNIST and a large-scale speech recognition system at Google.

**Accuracy Retention:** Near teacher-level accuracy. For speech recognition, the distilled model matched the ensemble's performance while being deployable in real-time.

**Speed Improvement:** Inference cost reduced from ensemble (N forward passes) to single model (1 forward pass). Exact speedup depends on the student architecture chosen.

**Deployment Platform:** General-purpose (CPU/GPU). Originally motivated by production deployment at Google.

**Relevance to GTA_Track:** This foundational paper establishes the paradigm GTA_Track can use for compressing its detector. A large, accurate detection model (e.g., YOLO-X or RT-DETR) can serve as teacher, distilling knowledge into a smaller student model suitable for edge deployment with TensorRT. The soft-target approach preserves information about inter-class similarities that hard labels discard.

---

## 2. FitNets: Hints for Thin Deep Nets

**Citation:** Romero, A., Ballas, N., Kahou, S.E., Chassang, A., Gatta, C., and Bengio, Y. "FitNets: Hints for Thin Deep Nets." *Proceedings of the International Conference on Learning Representations (ICLR)*, 2015.

**Compression Method:** Feature-based knowledge distillation with intermediate "hints." The student is trained to match not only the teacher's output but also the teacher's intermediate feature representations. Adaptation layers bridge dimensional mismatches between teacher and student hidden layers.

**Source -> Target Model:** Wide/shallow teacher -> thin/deep student. The student can be deeper (more layers) but narrower (fewer parameters per layer) than the teacher.

**Accuracy Retention:** The thin-deep student achieves comparable or superior accuracy to the wider teacher on CIFAR-10/100 and SVHN, despite having significantly fewer parameters.

**Speed Improvement:** Up to 10x parameter reduction with maintained accuracy. Thinner networks have lower per-layer compute cost.

**Deployment Platform:** General-purpose GPU/CPU.

**Relevance to GTA_Track:** FitNets' intermediate hint learning is particularly relevant for detection distillation, where feature-level alignment (backbone features, neck features) can transfer richer spatial information than output-level KD alone. However, recent work shows FitNets struggles with transformer-based backbones (e.g., Swin Transformer), which is a consideration if GTA_Track uses transformer-based detectors.

---

## 3. Contrastive Representation Distillation (CRD)

**Citation:** Tian, Y., Krishnan, D., and Isola, P. "Contrastive Representation Distillation." *Proceedings of the International Conference on Learning Representations (ICLR)*, 2020.

**Compression Method:** Contrastive learning-based distillation. Instead of minimizing KL divergence between teacher and student outputs, CRD trains the student to capture structural information in the teacher's representation space using a contrastive objective. Positive pairs are teacher-student representations of the same input; negatives are representations of different inputs.

**Source -> Target Model:** Various teacher-student pairs evaluated: ResNet-110 -> ResNet-20, ResNet-32x4 -> ResNet-8x4, WRN-40-2 -> WRN-16-2, and cross-architecture pairs (ResNet -> MobileNet/ShuffleNet).

**Accuracy Retention:** Consistently outperforms standard KD, FitNets, AT, SP, and other distillation methods across all tested pairs on CIFAR-100. Top-1 accuracy improvements of 1-3% over vanilla KD.

**Speed Improvement:** Dependent on student architecture. Cross-architecture distillation (ResNet-32x4 -> ShuffleNetV1) achieves significant compression.

**Deployment Platform:** General-purpose. Benchmarked with the RepDistiller framework covering 12+ KD methods.

**Relevance to GTA_Track:** CRD's contrastive objective better preserves the structural relationships in feature space, which is critical for detection where spatial feature distributions matter. For GTA_Track, CRD could improve distillation quality when compressing the detector backbone, especially for cross-architecture distillation (e.g., large ResNet teacher to lightweight MobileNet student).

---

## 4. Learning Efficient Object Detection Models with Knowledge Distillation

**Citation:** Chen, G., Choi, W., Yu, X., Han, T., and Chandraker, M. "Learning Efficient Object Detection Models with Knowledge Distillation." *Advances in Neural Information Processing Systems (NeurIPS)*, pp. 742-751, 2017.

**Compression Method:** Multi-component distillation specifically designed for object detection. Introduces: (1) weighted cross-entropy loss to handle class imbalance in detection, (2) teacher-bounded regression loss for bounding box distillation, and (3) adaptation layers for intermediate feature hint learning. Uses Faster R-CNN as the detection framework.

**Source -> Target Model:** Large Faster R-CNN (e.g., VGG-16 or ResNet-101 backbone) -> compact Faster R-CNN (e.g., AlexNet or reduced VGG backbone).

**Accuracy Retention:** Consistent improvement in accuracy-speed trade-offs across PASCAL VOC, KITTI, ILSVRC, and MS-COCO. The compact student with distillation approaches or matches the teacher's mAP while being significantly faster.

**Speed Improvement:** 2-4x inference speedup depending on the teacher-student backbone pair.

**Deployment Platform:** GPU inference (Faster R-CNN pipeline).

**Relevance to GTA_Track:** This is the foundational paper for detection-specific knowledge distillation. Its key insight -- that detection requires special handling of class imbalance and bounding box regression in the distillation loss -- directly applies to GTA_Track's detector compression. The weighted cross-entropy and teacher-bounded regression losses could be adapted for YOLO-family distillation.

---

## 5. CrossKD: Cross-Head Knowledge Distillation for Object Detection

**Citation:** Wang, J., Chen, Y., Zheng, Z., Li, X., Cheng, M.-M., and Hou, Q. "CrossKD: Cross-Head Knowledge Distillation for Object Detection." *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2024.

**Compression Method:** Cross-head prediction mimicking. Routes the student's intermediate head features through the teacher's detection head, then forces the resulting "cross-head predictions" to mimic the teacher's actual predictions. This resolves the contradiction between ground-truth supervision and distillation targets that plagues standard prediction mimicking.

**Source -> Target Model:** GFL with various backbone pairs. Primary experiments: GFL ResNet-101 teacher -> GFL ResNet-50 student. Also tested with heterogeneous backbones (Swin-T teacher -> ResNet-50 student).

**Accuracy Retention:** Boosts GFL ResNet-50 from 40.2 to 43.7 AP on MS COCO (+3.5 AP), outperforming all prior KD methods for detection. Works with both homogeneous and heterogeneous backbone pairs.

**Speed Improvement:** Student retains ResNet-50 inference speed (no additional inference cost from the distillation -- the teacher head is only used during training).

**Deployment Platform:** GPU inference. No additional inference overhead since cross-head routing is training-only.

**Relevance to GTA_Track:** CrossKD represents the state-of-the-art in detection KD as of 2024. Its key innovation -- resolving the contradiction between GT supervision and teacher supervision -- is directly applicable to GTA_Track's detector distillation pipeline. The +3.5 AP improvement with no inference overhead makes this a strong candidate for GTA_Track's compression strategy.

---

## 6. PointDistiller: Structured Knowledge Distillation Towards Efficient and Compact 3D Detection

**Citation:** Zhang, L., Dong, R., Tai, H.-S., and Ma, K. "PointDistiller: Structured Knowledge Distillation Towards Efficient and Compact 3D Detection." *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2023.

**Compression Method:** Structured distillation for point cloud-based 3D detectors. Two components: (1) local distillation using dynamic graph convolution to extract and transfer local geometric structure, and (2) reweighted learning strategy that highlights crucial points/voxels to improve distillation efficiency. Addresses the challenge that image-based KD methods fail on sparse, irregular point cloud data.

**Source -> Target Model:** Large 3D detector (e.g., full PointPillars or CenterPoint) -> 4x compressed student. Tested on both voxel-based (CenterPoint, SECOND) and raw-point-based (PointPillars) detectors.

**Accuracy Retention:** 4x compressed PointPillars student achieves +2.8 BEV mAP and +3.4 3D mAP improvements with distillation, actually exceeding the teacher by +0.9 and +1.8 mAP respectively. Outperforms 7 prior KD methods.

**Speed Improvement:** 4x model compression (parameter reduction). Inference speedup proportional to backbone size reduction.

**Deployment Platform:** Autonomous driving platforms (nuScenes, KITTI benchmarks).

**Relevance to GTA_Track:** While GTA_Track operates on 2D detection, PointDistiller's structured distillation philosophy -- preserving local geometric relationships rather than naively matching features -- is applicable. The reweighted learning strategy (focusing distillation on important spatial regions) could be adapted for 2D detection to emphasize distillation quality on small or occluded objects that are critical for tracking.

---

## 7. LightTrack: Finding Lightweight Neural Networks for Object Tracking via One-Shot Architecture Search

**Citation:** Yan, B., Peng, H., Wu, K., Wang, D., Fu, J., and Lu, H. "LightTrack: Finding Lightweight Neural Networks for Object Tracking via One-Shot Architecture Search." *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 2021.

**Compression Method:** Neural Architecture Search (NAS) for tracker compression. Uses one-shot NAS to jointly search for lightweight backbone and head architectures specialized for the tracking task. The search space includes channel numbers, kernel sizes, and layer connectivity patterns.

**Source -> Target Model:** Handcrafted SOTA trackers (SiamRPN++, Ocean) as baselines -> NAS-discovered lightweight tracker.

**Accuracy Retention:** Achieves superior tracking accuracy compared to SiamRPN++ and Ocean on LaSOT, GOT-10k, and TrackingNet benchmarks, despite dramatic compression.

**Speed Improvement:** 12x faster than Ocean on Snapdragon 845 Adreno GPU (38 FPS vs 3.2 FPS). Uses 13x fewer parameters and 38x fewer FLOPs.

**Deployment Platform:** Mobile/edge: Snapdragon 845 (Adreno GPU), demonstrating practical real-time tracking on mobile chipsets.

**Relevance to GTA_Track:** LightTrack demonstrates that NAS can find extremely efficient tracker architectures for mobile deployment. For GTA_Track, a similar NAS-based approach could complement knowledge distillation: use KD to train a compact model, then use NAS to further optimize the architecture for the target deployment platform (e.g., NVIDIA Jetson with TensorRT).

---

## 8. YOLOv6+: Simple and Optimized Object Detection Model for INT8 Quantized Inference on Mobile Devices

**Citation:** YOLOv6+. "YOLOv6+: Simple and Optimized Object Detection Model for INT8 Quantized Inference on Mobile Devices." *Signal, Image and Video Processing*, Springer, 2025.

**Compression Method:** Architecture optimization specifically for INT8 quantization friendliness on mobile devices. Introduces regression normalization to address performance degradation in the detection head during TFLite INT8 conversion. Addresses the problem that different modules have different dynamic ranges, leading to quantization error.

**Source -> Target Model:** YOLOv6 FP32 -> YOLOv6+ INT8 (TFLite). Comparison with YOLOv8 INT8.

**Accuracy Retention:** Outperforms original YOLOv6 and YOLOv8 in INT8 precision. Achieves comparable speed in FP/INT8 while improving mAP and quantization-friendliness.

**Speed Improvement:** Real-time INT8 inference on mobile devices. Specific FPS depends on the mobile platform.

**Deployment Platform:** Mobile devices via TFLite INT8 quantization.

**Relevance to GTA_Track:** This paper directly addresses the challenge GTA_Track faces: deploying YOLO-family detectors with INT8 quantization while preserving accuracy. The regression normalization technique for quantization-friendly detection heads is particularly relevant, as detection head quantization is often the bottleneck for maintaining bounding box accuracy in INT8.

---

## 9. Model Compression for Real-Time Object Detection Using Rigorous Gradation Pruning

**Citation:** Model compression study. "Model Compression for Real-Time Object Detection Using Rigorous Gradation Pruning." *iScience*, 27(12), 2024.

**Compression Method:** Rigorous Gradation Pruning (RGP). Uses a desensitized first-order Taylor approximation to assess filter importance, enabling precise pruning of redundant convolutional kernels. Iteratively reassesses layer significance to protect essential layers from over-pruning.

**Source -> Target Model:** Standard object detection CNNs -> pruned variants with fewer filters per layer.

**Accuracy Retention:** Maintains detection accuracy while significantly reducing model size. The iterative reassessment prevents the accuracy collapse common with aggressive one-shot pruning.

**Speed Improvement:** Reduced FLOPs proportional to pruning ratio. Exact speedups depend on the target model and pruning rate.

**Deployment Platform:** Resource-constrained environments; compatible with further quantization for edge deployment.

**Relevance to GTA_Track:** Pruning is complementary to knowledge distillation and quantization. For GTA_Track, a three-stage compression pipeline is feasible: (1) distill from a large teacher to a compact student, (2) prune redundant filters from the student, (3) quantize to INT8/FP16 for TensorRT. RGP's iterative approach to avoiding over-pruning is important for preserving detection quality on small or occluded objects critical for tracking.

---

## 10. NVIDIA TensorRT: Best Practices for Inference Optimization

**Citation:** NVIDIA. "Best Practices for TensorRT Performance." *NVIDIA TensorRT Documentation*, 2024. Available at: https://docs.nvidia.com/deeplearning/tensorrt/latest/performance/best-practices.html

**Compression Method:** Inference optimization SDK combining: (1) layer and tensor fusion (merging sequential operations into single GPU kernels), (2) precision calibration (FP32/FP16/INT8 with calibration datasets), (3) kernel auto-tuning (selecting optimal GPU kernels for each layer), (4) dynamic tensor memory management, and (5) multi-stream execution.

**Source -> Target Model:** Any trained model (PyTorch, TensorFlow, ONNX) -> optimized TensorRT engine.

**Accuracy Retention:** FP16: negligible accuracy loss (<0.1% typically). INT8 with proper calibration: <1% accuracy loss for well-designed models. Quantization-Aware Training (QAT) achieves near-FP32 accuracy in INT8.

**Speed Improvement:** Up to 6x faster inference with just framework integration. Specific improvements: Adobe achieved 60% latency reduction. YOLO models typically see 2-4x speedup with FP16, 3-6x with INT8.

**Deployment Platform:** NVIDIA GPUs: data center (A100, H100), edge (Jetson Orin/AGX), automotive (DRIVE platform).

**Relevance to GTA_Track:** TensorRT is the target deployment runtime for GTA_Track. Key considerations: (1) export the distilled student model to ONNX, (2) optimize with TensorRT using INT8 calibration on representative tracking data, (3) use dynamic batching for variable numbers of detections per frame, (4) leverage FP16 for the association cost computation if INT8 introduces unacceptable rounding in cost values. The TensorRT Model Optimizer (released publicly in 2024) provides QAT and pruning tools that integrate directly into the PyTorch training loop.

---

## 11. NVIDIA TensorRT Model Optimizer: Quantization, Pruning, and Distillation

**Citation:** NVIDIA. "Accelerate Generative AI Inference Performance with NVIDIA TensorRT Model Optimizer, Now Publicly Available." *NVIDIA Technical Blog*, May 2024. Repository: https://github.com/NVIDIA/Model-Optimizer

**Compression Method:** Unified library providing: (1) Post-Training Quantization (PTQ) to FP8/INT8/INT4, (2) Quantization-Aware Training (QAT), (3) structured and unstructured pruning with sparsity, (4) knowledge distillation integration. Supports direct export to TensorRT and TensorRT-LLM.

**Source -> Target Model:** Any PyTorch model -> compressed model optimized for TensorRT deployment.

**Accuracy Retention:** QAT achieves near-FP32 accuracy for INT8. Sparsity (2:4 structured) typically retains >99% accuracy with 50% weight sparsity.

**Speed Improvement:** Combined quantization + sparsity can achieve 4-8x inference speedup on Ampere+ GPUs. Specific results depend on model architecture and target precision.

**Deployment Platform:** NVIDIA GPUs via TensorRT. Available as a free PyPI wheel since May 2024.

**Relevance to GTA_Track:** This is the most directly actionable tool for GTA_Track's deployment pipeline. The workflow would be: (1) train the distilled student detector in PyTorch, (2) apply QAT using TensorRT Model Optimizer to prepare for INT8 deployment, (3) optionally apply 2:4 structured sparsity for additional speedup on Ampere GPUs, (4) export to TensorRT engine. This single tool covers the entire compression-to-deployment pipeline.

---

## Summary Table

| Paper | Method | Domain | Compression Ratio | Accuracy Impact | Relevance |
|-------|--------|--------|-------------------|-----------------|-----------|
| Hinton et al. 2015 | Soft-target KD | General | Ensemble -> single | Near-teacher | Foundational paradigm |
| FitNets (Romero et al. 2015) | Feature hints | General | Up to 10x params | Comparable | Intermediate feature transfer |
| CRD (Tian et al. 2020) | Contrastive KD | General | Architecture-dependent | +1-3% over KD | Structural representation |
| Chen et al. 2017 | Detection KD | Object Detection | 2-4x speedup | Near-teacher mAP | Detection-specific losses |
| CrossKD (Wang et al. 2024) | Cross-head mimicking | Object Detection | No inference overhead | +3.5 AP | SOTA detection KD |
| PointDistiller (Zhang et al. 2023) | Structured 3D KD | 3D Detection | 4x compression | Exceeds teacher | Geometric-aware distillation |
| LightTrack (Yan et al. 2021) | NAS | SOT Tracking | 13x params, 38x FLOPs | Superior to baselines | Mobile tracker deployment |
| YOLOv6+ (2025) | Quantization-friendly arch | Detection | INT8 quantization | Improved over YOLOv6/v8 | Mobile INT8 deployment |
| RGP (2024) | Structured pruning | Detection | Variable pruning rate | Maintained | Complementary to KD+quant |
| TensorRT (NVIDIA 2024) | Inference optimization | Any model | FP16/INT8 | <1% loss (INT8) | Target runtime |
| TRT Model Optimizer (2024) | QAT + pruning + sparsity | Any PyTorch model | 4-8x combined | Near-FP32 | End-to-end tool |

---

## Recommended GTA_Track Compression Pipeline

Based on this survey, the recommended compression and deployment pipeline for GTA_Track is:

### Stage 1: Knowledge Distillation
- **Method:** CrossKD (CVPR 2024) for detection-specific distillation, potentially combined with CRD for backbone feature distillation.
- **Teacher:** Full-precision, high-accuracy detector (e.g., YOLO-X-L or RT-DETR-L).
- **Student:** Compact detector (e.g., YOLO-X-S or YOLO-Nano variant).
- **Expected gain:** +2-4 AP over training student from scratch.

### Stage 2: Pruning (Optional)
- **Method:** Structured pruning using RGP or NVIDIA Model Optimizer's pruning tools.
- **Target:** Remove 20-40% of filters from the distilled student.
- **Expected gain:** 1.3-1.7x additional speedup with <0.5 AP loss.

### Stage 3: Quantization
- **Method:** Quantization-Aware Training (QAT) using NVIDIA TensorRT Model Optimizer.
- **Precision:** INT8 for backbone and neck; FP16 for detection head (if INT8 causes unacceptable bbox regression degradation, following YOLOv6+ insights).
- **Expected gain:** 2-3x speedup over FP32 with <1% AP loss.

### Stage 4: TensorRT Export
- **Method:** Export to ONNX, then build TensorRT engine with INT8 calibration.
- **Platform:** NVIDIA Jetson Orin (edge) or T4/A10 (server).
- **Expected total pipeline speedup:** 4-8x over the original teacher model, with 1-2 AP loss.

### Key Consideration for GTA_Track
The association cost computation (appearance, motion, size, IoU) in AuditTrack should remain in FP32 or FP16 to preserve the interpretability of cost decompositions. Quantizing cost values to INT8 could introduce rounding artifacts that reduce the meaningfulness of the audit trail. The detector can be aggressively compressed, but the association logic should maintain higher numerical precision for both accuracy and explainability.
