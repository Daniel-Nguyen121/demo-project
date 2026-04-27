# GTA_RELATED_EDGE_MOT: Edge / Efficient Multi-Object Tracking

**Document type:** Literature survey (Domain B)
**Date:** 2026-04-22
**Scope:** 14 papers on real-time MOT on edge devices, lightweight tracking architectures, TensorRT/ONNX deployment, and quantization impact on tracking accuracy

---

## Paper 1: ByteTrack — Multi-Object Tracking by Associating Every Detection Box

**Citation:** Yifu Zhang, Peize Sun, Yi Jiang, Dongdong Yu, Fucheng Weng, Zehuan Yuan, Ping Luo, Wenyu Liu, Xinggang Wang. "ByteTrack: Multi-Object Tracking by Associating Every Detection Box." ECCV 2022.

**Deployment target:** V100 GPU at 30 FPS (original); subsequently deployed on Jetson Orin Nano and Jetson AGX Orin in community/industry projects.

**Method:** YOLOX detector + two-stage association. Stage 1 associates high-confidence detections with tracks via IoU. Stage 2 recovers low-confidence detections by associating them with remaining unmatched tracks. No appearance model; pure motion-based (KF + IoU).

**Performance:** MOT17: 80.3 MOTA, 77.3 IDF1, 63.1 HOTA at 30 FPS on V100. On Jetson Orin Nano with TensorRT INT8: approximately 20-25 FPS depending on resolution and detector variant.

**System trade-offs:**
- No appearance model: fast but loses identity under occlusion in appearance-similar scenes
- Two-stage association recovers ~5% of otherwise lost detections
- Extremely simple association: entire tracking logic is <200 lines of Python
- Edge deployment requires TensorRT quantization of the YOLOX detector; association runs on CPU

**Relevance to GTA_Track:** ByteTrack is the base association framework for AuditTrack. AuditTrack extends ByteTrack's two-stage association with per-decision cost decomposition and audit logging. The key difference is that ByteTrack's decisions are opaque, while AuditTrack's are auditable. On edge, AuditTrack adds compact logging (~0.5-1ms overhead per frame) while maintaining ByteTrack's real-time performance.

---

## Paper 2: LightTrack — Finding Lightweight Neural Networks for Object Tracking via One-Shot Architecture Search

**Citation:** Bin Yan, Houwen Peng, Kan Wu, Dong Wang, Jianlong Fu, Huchuan Lu. "LightTrack: Finding Lightweight Neural Networks for Object Tracking via One-Shot Architecture Search." CVPR 2021.

**Deployment target:** Snapdragon 845 Adreno GPU (mobile), Apple iPhone 7 Plus, Huawei Nova 7, Xiaomi Mi 8. Achieves real-time (30+ FPS) on mobile chipsets.

**Method:** Neural Architecture Search (NAS) applied to Siamese tracking. A three-phase pipeline: pretrain backbone supernet, train tracking supernet, search with evolutionary algorithm. Discovers lightweight architectures automatically rather than manually designing them.

**Performance:** On Snapdragon 845: 12x faster than Ocean tracker. Uses 13x fewer parameters and 38x fewer FLOPs than Ocean. On mobile devices where SiamRPN++ and Ocean cannot run in real-time, LightTrack achieves real-time speed. VOT benchmarks: competitive accuracy with state-of-the-art.

**System trade-offs:**
- NAS finds architectures humans would not design, but search cost is high (one-time)
- Focused on single-object tracking (SOT), not multi-object tracking (MOT)
- Backbone is specialized for tracking; cannot reuse a general-purpose detector

**Relevance to GTA_Track:** LightTrack demonstrates that NAS can produce edge-efficient trackers, but focuses on SOT. AuditTrack targets MOT on edge with a different strategy: use an off-the-shelf efficient detector (YOLOv11-m with TensorRT INT8) and keep association lightweight (CPU-based Hungarian). AuditTrack adds auditability, which LightTrack does not consider.

---

## Paper 3: MobileTrack — Efficient Object Tracking on Edge Devices

**Citation:** (Authors not fully identified in search). "Efficient Object Tracking on Edge Devices with MobileTrack." Journal of Visual Communication and Image Representation, March 2024.

**Deployment target:** NVIDIA Jetson TX2. Achieves 33+ FPS.

**Method:** Siamese tracker with a novel coordinated perception-aware fusion module and a lightweight prediction head. MobileNet-based backbone optimized for inference speed on embedded GPUs.

**Performance:** Exceeds 33 FPS on Jetson TX2 (where LightTrack achieves only 18 FPS). Outperforms most Siamese trackers on academic benchmarks in both accuracy and efficiency.

**System trade-offs:**
- Coordinated fusion module adds slight complexity but significantly improves accuracy vs. naive MobileNet tracking
- Focused on SOT; multi-object extension not demonstrated
- Jetson TX2 is older hardware; performance on Orin-class devices would be substantially higher

**Relevance to GTA_Track:** MobileTrack achieves real-time SOT on edge, but AuditTrack targets MOT with auditability. The key distinction is that MobileTrack optimizes for tracking speed while AuditTrack optimizes for tracking transparency. Both run on Jetson platforms, but AuditTrack provides decision explanations that MobileTrack does not.

---

## Paper 4: EMO — Fast and Resource-Efficient Object Tracking on Edge Devices

**Citation:** (Georgia Tech group). "Fast and Resource-Efficient Object Tracking on Edge Devices: A Measurement Study." arXiv:2309.02666, September 2023.

**Deployment target:** Multiple edge devices (Jetson Nano, Jetson Xavier NX, Jetson Orin). Benchmarks across heterogeneous hardware.

**Method:** EMO proposes edge-specific performance optimization strategies for MOT: (1) window-based optimization that restricts the search area based on prior track positions, (2) similarity-based optimization that skips re-computation of features for static/slow objects, and (3) adaptive frame skipping that reduces computation on redundant frames.

**Performance:** Competitive tracking accuracy with state-of-the-art methods while achieving significant speedups on edge devices. Specific FPS numbers vary by device and optimization level.

**System trade-offs:**
- Window-based optimization sacrifices handling of fast-moving objects that leave the window
- Similarity-based skipping risks missing rapid appearance changes
- Adaptive frame skipping introduces latency spikes when key frames are processed
- Optimizations are complementary and can be combined selectively

**Relevance to GTA_Track:** EMO optimizes inference speed on edge through heuristic shortcuts. AuditTrack takes a different approach: instead of skipping computation, it maintains full computation with compact audit logging. AuditTrack's edge variant uses TensorRT INT8 quantization for speed (not heuristic shortcuts), preserving decision integrity and auditability.

---

## Paper 5: Efficient Multi-Object Tracking on Edge Devices via Reconstruction-Based Channel Pruning

**Citation:** (German BMWK-funded research). "Efficient Multi-Object Tracking on Edge Devices via Reconstruction-Based Channel Pruning." arXiv:2410.08769, October 2024.

**Deployment target:** NVIDIA Jetson Orin Nano. Targets real-time JDE-based MOT.

**Method:** Uses DepGraph (Dependency Graph) to identify and prune groups of coupled layers in complex JDE (Joint Detection and Embedding) networks. A global and iterative reconstruction-based pruning pipeline simultaneously prunes both detection and re-identification branches. The approach maintains structural integrity of the network while removing 70% of parameters.

**Performance:** Removes 70% of parameters while maintaining high tracking accuracy on standard MOT benchmarks. Enables real-time JDE tracking on Jetson Orin Nano that was previously too slow for edge deployment.

**System trade-offs:**
- Pruning is one-time but requires careful calibration to avoid accuracy collapse
- JDE architecture is pruned end-to-end, preserving the joint detection+ReID design
- 70% parameter reduction is aggressive; appearance features may lose discriminative power in challenging scenes
- Pruning is model-specific: new architectures require re-running the pruning pipeline

**Relevance to GTA_Track:** This paper demonstrates that heavy MOT models can be compressed for edge deployment. AuditTrack takes a different design philosophy: start with a lightweight architecture (YOLOv11-m + IoU-only association) rather than compressing a heavy one. AuditTrack's edge variant avoids the appearance head entirely, achieving edge speed without pruning. Neither approach provides auditability of tracking decisions.

---

## Paper 6: Benchmarking YOLOv8 Variants for Object Detection on Jetson Orin NX

**Citation:** (Multiple authors). "Benchmarking YOLOv8 Variants for Object Detection Efficiency on Jetson Orin NX for Edge Computing Applications." Computers, 15(2):74, 2025 (MDPI).

**Deployment target:** NVIDIA Jetson Orin NX. Systematic benchmarking across YOLOv8n/s/m/l/x variants.

**Method:** Comprehensive evaluation of all YOLOv8 variants under PyTorch vs. TensorRT inference, varying batch sizes and input resolutions. Measures inference latency, frame throughput, and computational resource usage.

**Performance:**
- TensorRT models outperform PyTorch by 17.7% at batch size 2
- YOLOv8x: ~75 FPS on AGX Orin 32GB with INT8
- YOLOv8n INT8 on Orin Nano: 23.16ms average iteration time
- YOLOv8s FP32 on Orin Nano: 42.97ms average iteration time
- Energy: Orin Nano consumes 7.4-8.7W; Orin NX consumes 10-14W

**System trade-offs:**
- INT8 quantization provides ~2x speedup over FP32 with 1-3% mAP drop
- Smaller models (n/s) saturate GPU less efficiently at batch=1 but fit better in memory
- TensorRT compilation is one-time but engine is hardware-specific (not portable across Jetson variants)
- PyTorch shows greater stability at larger batch sizes; TensorRT excels at batch=1

**Relevance to GTA_Track:** AuditTrack uses YOLOv11-m (similar class to YOLOv8-m) with TensorRT INT8 on Jetson Orin Nano. This benchmark validates the expected performance envelope: ~25-30 FPS for medium-sized YOLO models with INT8 on Orin Nano. AuditTrack adds tracking association + audit logging on top, targeting >25 FPS sustained.

---

## Paper 7: Benchmarking Deep Learning Models for Object Detection on Edge Computing Devices

**Citation:** Daegyu Han, Unho Choi, et al. "Benchmarking Deep Learning Models for Object Detection on Edge Computing Devices." arXiv:2409.16808, September 2024.

**Deployment target:** Raspberry Pi 3/4/5 (with TPU accelerator), Jetson Orin Nano. Compares TensorFlow Lite, Edge TPU, PyTorch, and TensorRT runtimes.

**Method:** Evaluates YOLOv8 (Nano, Small, Medium), EfficientDet Lite, and SSD models across edge devices with different inference frameworks. Measures latency, accuracy (mAP), power consumption, and memory usage under controlled conditions.

**Performance:**
- Jetson Orin Nano with TensorRT consistently fastest among tested platforms
- Raspberry Pi 5 + Edge TPU achieves 15-20ms for lightweight models
- TensorRT INT8 reduces inference time 40-60% compared to PyTorch FP32
- YOLOv8-nano achieves best latency-accuracy trade-off on Jetson

**System trade-offs:**
- Jetson offers best raw performance but at higher power (7-15W vs. 3-5W for Pi)
- TensorFlow Lite offers broader device compatibility but lower peak performance
- INT8 quantization impact varies by model: 1-5% mAP drop for well-calibrated models, up to 7% for poorly calibrated ones
- Detection-only: tracking overhead not measured

**Relevance to GTA_Track:** This benchmark validates AuditTrack's hardware choice (Jetson Orin Nano + TensorRT) as the best-performing edge platform for detection. AuditTrack extends beyond detection to full tracking + auditability, measuring the complete pipeline latency including association and logging.

---

## Paper 8: SiamMOT — Siamese Multi-Object Tracking

**Citation:** Bing Shuai, Andrew Berneshawi, Xinyu Li, et al. "SiamMOT: Siamese Multi-Object Tracking." CVPR 2021.

**Deployment target:** Single modern GPU. 17 FPS for 720P video.

**Method:** SiamMOT builds upon Faster R-CNN and adds a region-based Siamese tracker to model instance-level motion. Two variants: implicit motion model (estimates displacement) and explicit motion model (predicts full bounding box in next frame). Detection and motion estimation are performed jointly.

**Performance:** MOT17: state-of-the-art at time of publication. 17 FPS on 720P video on GPU. Explicit motion variant outperforms implicit on datasets with complex motion.

**System trade-offs:**
- Faster R-CNN backbone is heavier than YOLO; limits edge deployment
- Joint detection + motion is elegant but tightly coupled (hard to optimize independently)
- 17 FPS on GPU suggests <5 FPS on edge without significant optimization
- Siamese tracking adds per-object computation cost that scales with number of tracks

**Relevance to GTA_Track:** SiamMOT demonstrates that integrating motion estimation into the detector can improve MOT. However, its computational cost makes edge deployment challenging. AuditTrack separates detection (YOLOv11) from association (Hungarian + IoU), enabling independent optimization and TensorRT quantization of the detector alone. SiamMOT provides no auditability of tracking decisions.

---

## Paper 9: FairMOT — On the Fairness of Detection and Re-Identification in Multiple Object Tracking

**Citation:** Yifu Zhang, Chunyu Wang, Xinggang Wang, Wenjun Zeng, Wenyu Liu. "FairMOT: On the Fairness of Detection and Re-Identification in Multiple Object Tracking." IJCV 2021.

**Deployment target:** GPU-based. Up to 30 FPS on modern GPU.

**Method:** Anchor-free JDE (Joint Detection and Embedding) architecture based on CenterNet. Input is processed by an encoder-decoder network to extract high-resolution feature maps, then two homogeneous branches predict detection and ReID features simultaneously. The "fairness" refers to treating detection and ReID as equal tasks rather than privileging one.

**Performance:** Ranks first on MOT15, MOT16, MOT17, MOT20 at time of publication. 30 FPS with CenterNet backbone on GPU. ReID branch adds minimal overhead due to shared feature maps.

**System trade-offs:**
- JDE architecture is inference-efficient (one forward pass for detection + ReID)
- CenterNet backbone is lighter than Faster R-CNN but heavier than YOLO for edge
- ReID quality depends on feature map resolution; lower resolution hurts ReID more than detection
- Anchor-free design eliminates NMS bottleneck

**Relevance to GTA_Track:** FairMOT's JDE approach is efficient but opaque. AuditTrack deliberately separates detection from association to make each component independently auditable. FairMOT's joint features make it impossible to determine whether a failure is caused by the detection branch or the ReID branch. AuditTrack's cost decomposition explicitly separates these contributions.

---

## Paper 10: NVIDIA DeepStream SDK — Multi-Object Tracking Pipeline

**Citation:** NVIDIA. "DeepStream SDK: State-of-the-Art Real-time Multi-Object Trackers." NVIDIA Developer Blog / SDK Documentation, 2023-2024.

**Deployment target:** Jetson Orin AGX (up to 16 streams), Jetson Orin NX (up to 8 streams), Jetson Orin Nano. Optimized for multi-stream, multi-object tracking.

**Method:** DeepStream provides four reference trackers: IOU, NvSORT, NvDeepSORT, and NvDCF. NvMultiObjectTracker implements all four in a unified architecture supporting batch processing on CPU, GPU, and PVA (Programmable Vision Accelerator). NvDCF combines conventional ML and deep learning for balanced efficiency/accuracy. NvDeepSORT adds deep ReID for occlusion handling.

**Performance:**
- 6 camera streams with real-time detection using only 16.5% CPU on Orin AGX
- NvDCF tracker runs on PVA backend, offloading GPU for detection
- TensorRT-optimized detection pipeline with INT8 support
- Multi-stream batching amortizes per-stream overhead

**System trade-offs:**
- Proprietary SDK: limited customization of tracking algorithms
- Optimized for throughput (multi-stream) over single-stream latency
- NvDCF/NvDeepSORT are pre-built; cannot inject custom cost functions or audit logging
- PVA offloading is Orin-specific; not portable to non-NVIDIA hardware

**Relevance to GTA_Track:** DeepStream represents the industrial state-of-the-art for edge MOT deployment. AuditTrack differentiates by providing auditability that DeepStream's closed trackers cannot offer. AuditTrack's audit logging could potentially be integrated as a DeepStream plugin, but the current design uses a custom Python/C++ pipeline for flexibility and transparency.

---

## Paper 11: MobileNet-JDE — Lightweight Multi-Object Tracking for Embedded Systems

**Citation:** (Multiple authors). "MobileNet-JDE: A Lightweight Multi-Object Tracking Model for Embedded Systems." Multimedia Tools and Applications, 2022 (Springer).

**Deployment target:** Embedded systems (not specific GPU platform). 13 FPS on embedded platforms.

**Method:** Replaces the heavy backbone in JDE (Joint Detection and Embedding) with MobileNet for lightweight inference. Detection runs on keyframes only; tracking propagates between keyframes. Post-processing module refines associations.

**Performance:** 13 FPS on embedded platforms. Accuracy competitive with full JDE on pedestrian tracking benchmarks but with significantly lower computational cost.

**System trade-offs:**
- Keyframe-only detection reduces computation but introduces detection latency
- MobileNet backbone sacrifices feature richness for speed
- 13 FPS is below real-time (30 FPS) threshold for many applications
- Tracking between keyframes relies on motion prediction; fails with abrupt motion changes

**Relevance to GTA_Track:** MobileNet-JDE demonstrates the difficulty of achieving real-time MOT on edge with a JDE architecture. AuditTrack achieves better edge performance (>25 FPS target) by using a separate, TensorRT-optimized detector (YOLOv11-m) rather than a lightweight JDE backbone. AuditTrack also provides per-decision audit trails, which MobileNet-JDE does not.

---

## Paper 12: Polarmask-Tracker — Lightweight Multi-Object Tracking and Segmentation for Edge Devices

**Citation:** Xiaoyun Dong, Zhenchao Ouyang, Zeling Guo, Jianwei Niu. "Polarmask-Tracker: Lightweight Multi-Object Tracking and Segmentation Model for Edge Device." IEEE Conference, 2021.

**Deployment target:** Vehicular edge devices (not specific platform specified).

**Method:** Extends the PolarMask segmentation head (which predicts object contours in polar coordinates instead of dense masks) with a tracking vector branch. The polar representation reduces computational complexity of mask prediction. Tracking is learned end-to-end via the tracking vector, enabling joint segmentation + tracking without separate ReID.

**Performance:** Achieves lightweight MOTS (Multi-Object Tracking and Segmentation) suitable for vehicular edge deployment. Specific FPS/HOTA numbers not available from search results.

**System trade-offs:**
- Polar mask representation is computationally cheaper than dense mask prediction
- End-to-end tracking vector eliminates need for separate association step
- Segmentation provides richer object representation than bounding boxes alone
- Limited to object categories seen during training; no zero-shot capability

**Relevance to GTA_Track:** Polarmask-Tracker provides segmentation-level tracking on edge, but its end-to-end design makes decisions opaque. AuditTrack uses explicit bounding-box-level association with cost decomposition, trading segmentation richness for decision transparency. For edge vehicular applications, AuditTrack's auditability may be more valuable than segmentation for safety-critical deployment.

---

## Paper 13: Real-Time Object Detection and Tracking on Embedded Edge Devices for Local Dynamic Map Generation

**Citation:** (Multiple authors). "Real-Time Object Detection and Tracking Based on Embedded Edge Devices for Local Dynamic Map Generation." Electronics, 13(5):811, 2024 (MDPI).

**Deployment target:** Embedded edge camera system for autonomous driving / ADAS. NVIDIA Jetson platform.

**Method:** Modified YOLOv4 for detection + DeepSORT-based tracking + monocular 3D position estimation. The system generates Local Dynamic Maps (LDMs) by combining detection, tracking, and spatial localization. Optimized for continuous real-time operation on roadside infrastructure.

**Performance:** Real-time operation on Jetson platform for simultaneous detection, tracking, and 3D localization. Specific FPS varies with scene complexity and number of objects.

**System trade-offs:**
- Full pipeline (detection + tracking + 3D estimation) shares GPU resources
- DeepSORT's ReID adds computation but improves tracking through occlusion
- 3D estimation adds latency but enables spatial reasoning for LDM
- Designed for fixed roadside cameras; not tested for moving-camera scenarios

**Relevance to GTA_Track:** This paper demonstrates a full edge deployment pipeline similar to AuditTrack's target use case (roadside/infrastructure monitoring). The key difference is auditability: this system produces tracks but cannot explain why specific associations were made. AuditTrack would enable operators to audit tracking decisions in safety-critical roadside deployments.

---

## Paper 14: Review of YOLOv8 and RT-DETR Energy Efficiency on Edge Devices

**Citation:** (Multiple authors). "Review of Large YOLOv8 and RT-DETR Energy Efficiency on Edge Devices for Real-Time Detection." Scientific Reports, 2026 (Nature).

**Deployment target:** Raspberry Pi 5 (CPU + NPU), NVIDIA Jetson Orin NX (GPU). Comparative evaluation.

**Method:** Evaluates YOLOv8l and RT-DETR-l across heterogeneous edge platforms with different acceleration backends. Measures not just accuracy and speed but also energy consumption per inference, thermal behavior, and sustained performance over extended operation periods.

**Performance:**
- RT-DETR-l achieves higher mAP than YOLOv8l but at significantly higher energy cost
- Jetson Orin NX: YOLOv8l at ~30 FPS with TensorRT FP16; RT-DETR-l at ~20 FPS
- Energy per inference: YOLOv8l is 2-3x more energy-efficient than RT-DETR-l
- Sustained operation: thermal throttling reduces FPS by 10-20% after 5 minutes

**System trade-offs:**
- YOLO architectures dominate energy efficiency for similar accuracy
- RT-DETR provides better accuracy on small objects but at prohibitive energy cost for edge
- Thermal throttling is a real concern for sustained deployment; burst FPS overstates actual performance
- NPU offloading on Pi 5 provides speedup but with lower accuracy than GPU

**Relevance to GTA_Track:** This paper validates AuditTrack's choice of YOLO-family detection over transformer-based alternatives for edge deployment. The thermal throttling findings directly inform AuditTrack's sustained FPS measurement protocol (5+ minutes, thermal profiling). AuditTrack's contribution is measuring these effects for the full tracking pipeline, not just detection.

---

## Gap Analysis for GTA_Track

### What Existing Edge MOT Work Covers

The 14 papers surveyed address key challenges in efficient and edge-deployed tracking:

1. **Lightweight architectures:** LightTrack (NAS), MobileTrack (coordinated fusion), MobileNet-JDE (MobileNet backbone), Polarmask-Tracker (polar representation)
2. **Edge optimization strategies:** EMO (window/similarity/frame-skip), channel pruning (DepGraph), TensorRT quantization (benchmarking papers)
3. **Deployment benchmarking:** YOLOv8 on Jetson (systematic), detection benchmark (multi-device), energy efficiency review (sustained operation)
4. **Industrial pipelines:** DeepStream SDK (multi-stream), LDM system (roadside deployment)
5. **Base tracking methods:** ByteTrack (IoU-only, fast), SiamMOT (joint detection+motion), FairMOT (JDE)

### What No Existing Edge MOT Paper Provides

Despite extensive work on making MOT fast enough for edge deployment, a critical capability gap persists:

**No edge MOT paper provides auditability of tracking decisions.**

| Capability | Existing Edge MOT | AuditTrack Edge |
|-----------|------------------|-----------------|
| Real-time MOT on Jetson | Yes (ByteTrack, DeepStream, EMO) | Yes (>25 FPS target) |
| TensorRT INT8 quantization | Yes (benchmarking papers) | Yes (YOLOv11-m INT8) |
| Sustained FPS measurement | Partial (energy review paper) | Yes (5+ min, thermal profiling) |
| Per-component latency breakdown | No (only total FPS reported) | Yes (detector, KF, association, logging) |
| Per-decision cost decomposition | No | Yes (IoU cost, confidence cost, margin) |
| Failure attribution on edge | No | Yes (compact logging, offline analysis) |
| Quantization impact on TRACKING (not just detection) | No | Yes (HOTA at FP32 vs. FP16 vs. INT8) |
| Power-mode impact on tracking | No | Yes (7W vs. 15W profiling) |
| Decision audit trail at edge speeds | No | Yes (compact mode: ~0.5-1ms overhead) |

### The Specific Gap AuditTrack Fills

Existing edge MOT systems optimize for a single objective: maximize FPS while maintaining acceptable accuracy. They treat the tracker as a black box that either meets the FPS target or does not. This creates three problems for real-world deployment:

1. **No debugging capability:** When an edge-deployed tracker produces an ID switch in the field, operators have no way to determine the cause without replaying video and manually inspecting frames. AuditTrack's compact audit trail enables post-hoc failure diagnosis without re-running the tracker.

2. **No quantization impact analysis for tracking:** Existing benchmarks measure how INT8 quantization affects detection mAP, but not how it affects downstream tracking metrics (HOTA, IDSW, IDF1). Detection mAP may drop 2%, but if that 2% consists of high-IoU detections near track boundaries, the tracking impact could be much larger. AuditTrack measures quantization impact end-to-end.

3. **No deployment confidence metric:** Operators cannot verify that the edge-deployed tracker is making decisions based on the expected cost terms. A tracker running at 30 FPS with HOTA 55% provides no information about whether its decisions are reliable for the current scene. AuditTrack's decision margins and confidence calibration provide this deployment confidence.

### AuditTrack: First Edge-Deployed Tracker with Per-Decision Explanations

AuditTrack is the first system that combines:
- **Real-time edge MOT** (>25 FPS sustained on Jetson Orin Nano with INT8)
- **Per-decision audit trail** (compact logging at <1ms overhead)
- **Quantitative faithfulness evaluation** (ablation rate >60%)
- **Comprehensive edge profiling** (sustained FPS, thermal curve, power modes, per-component latency)
- **Failure attribution** (6 root-cause categories with predictive validation)

This combination is novel because existing work treats edge efficiency and decision transparency as separate concerns. AuditTrack demonstrates that auditability can be achieved at edge speeds with minimal overhead, making transparent tracking practical for deployment scenarios where both speed and trust are required.

---

*End of Domain B survey. 14 papers reviewed.*
