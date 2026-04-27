# BASELINE_FAIRNESS_DECISION: Final Answers on Evaluation Fairness

**Document type:** Decision record
**Date:** 2026-04-23
**Status:** FINAL
**Parent document:** BASELINE_TUNING_PROTOCOL.md

---

## 1. Core Questions and Answers

### Q1: Is "tracker + config" the unit of comparison?

**YES.**

Each baseline is defined as a specific tracker implementation at a specific commit with a specific hyperparameter configuration. The unit of comparison is:

```
(tracker_name, repo_commit, hyperparameter_config, detector, reid_model)
```

All five elements are fixed per baseline instance. Changing any element produces a different baseline. The exact specification for each instance is recorded in BASELINE_INSTANCE_DEFINITION.md.

---

### Q2: How is fair tuning enforced?

**Via published defaults + shared detector + shared ReID.**

Three mechanisms ensure fairness:

| Mechanism | What It Controls | How |
|-----------|-----------------|-----|
| **Published defaults** | Hyperparameters | Each tracker uses the default configuration from its official repository or paper. No per-dataset tuning in the main experiments. |
| **Shared detector** | Detection quality | All trackers receive identical detections from the same YOLOX-X model with the same weights, confidence threshold, and NMS settings. Detections are cached to disk. |
| **Shared ReID model** | Appearance features | All appearance-using trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT) receive identical BoT ReID features from the same pretrained model. Features are cached alongside detections. |

This triple isolation ensures that observed differences in tracking metrics and failure profiles are attributable to the tracker's **association algorithm**, not to detector quality, ReID quality, or tuning effort.

---

### Q3: What is reported?

**Tracker alone (standard metrics) + tracker with AuditTrack (same metrics + audit outputs).**

For each tracker on each dataset:

| Column | Source | With AuditTrack | Without AuditTrack |
|--------|--------|:--------------:|:-----------------:|
| HOTA | TrackEval | Identical | Identical |
| MOTA | TrackEval | Identical | Identical |
| IDF1 | TrackEval | Identical | Identical |
| IDSW | TrackEval | Identical | Identical |
| Frag | TrackEval | Identical | Identical |
| FP | TrackEval | Identical | Identical |
| FN | TrackEval | Identical | Identical |
| Failure profile | AuditTrack | Available | Not available |
| Dominant component distribution | AuditTrack | Available | Not available |
| Decision margin statistics | AuditTrack | Available | Not available |
| Cross-tracker comparison | AuditTrack | Available | Not available |

The first 7 rows are identical in both conditions. AuditTrack adds diagnostic information (rows 8-11) without changing any metric.

---

### Q4: Does AuditTrack add accuracy impact?

**NO. Zero accuracy impact. AuditTrack is a wrapper, not a modifier.**

This is verified by the adapter correctness test (TRACKER_ADAPTER_INTERFACE.md, Section 4.1):

1. Run tracker WITHOUT AuditTrack adapter on MOT17-02
2. Run tracker WITH AuditTrack adapter on MOT17-02
3. Verify: tracking output files are **byte-identical**

If the output files differ by even a single byte, the adapter has a bug. The adapter is read-only by design: it calls `get_cost_matrix()`, `get_assignments()`, etc. to read internal state, but never calls any method that modifies state.

**Why this matters:** AuditTrack's contribution is diagnostic, not accuracy-improving. If it changed accuracy, reviewers would need to disentangle "is the improvement from the audit framework or from some implicit modification?" By guaranteeing zero accuracy impact, the evaluation is clean: metrics prove fairness, audit outputs prove diagnostic value.

---

## 2. Fairness Guarantees Summary

| Guarantee | How Enforced | Verification |
|-----------|-------------|-------------|
| Same detector for all trackers | Cached detections from shared YOLOX-X | Checksum on detection files |
| Same ReID features for all appearance trackers | Cached features from shared BoT model | Checksum on feature files |
| Published default hyperparameters | Configuration from official repos/papers | Documented in BASELINE_INSTANCE_DEFINITION.md |
| No per-dataset tuning | Protocol rule; exception only for missing defaults with 10-config budget | Tuning log recorded |
| AuditTrack does not modify tracking | Read-only adapter design | Byte-identical output verification |
| Consistent evaluation toolkit | TrackEval with pinned commit | Same binary for all trackers |
| Reproducible results | Pinned commits, cached detections, fixed seeds | Reproducibility checklist |

---

## 3. What AuditTrack Adds (Value Proposition)

Without AuditTrack, a practitioner sees:

```
ByteTrack:  HOTA=63.1, MOTA=74.2, IDF1=68.5, IDSW=12
SORT:       HOTA=55.2, MOTA=65.1, IDF1=58.3, IDSW=42
```

And concludes: "ByteTrack is better."

With AuditTrack, the practitioner also sees:

```
ByteTrack failure profile:
  detection_miss: 40%  (detector problem, not tracker)
  confidence_drop: 21% (detections pushed to weaker Stage 2)
  motion_surprise: 15% (fast objects)
  occlusion: 11%
  threshold_mismatch: 6%

SORT failure profile:
  detection_miss: 38%  (similar detector problem)
  occlusion: 24%       (no recovery mechanism)
  motion_surprise: 19% (no momentum compensation)
  threshold_mismatch: 12% (strict IoU threshold)
```

And concludes: "ByteTrack is better because its two-stage matching recovers low-confidence detections (reducing occlusion errors from 24% to 11%) and its higher track_buffer gives tracks time to survive brief disappearances. However, 40% of both trackers' errors come from detection misses -- improving the detector would benefit both trackers more than any association improvement."

This diagnostic depth is AuditTrack's contribution. It is orthogonal to accuracy.

---

## 4. Potential Reviewer Concerns and Responses

### "Why not tune each tracker for best performance?"

Per-dataset tuning would favor trackers with more tunable parameters (BoT-SORT, StrongSORT) over simpler ones (SORT). Since AuditTrack's contribution is diagnostic, not accuracy-oriented, published defaults provide a fairer comparison of inherent tracker capabilities.

### "Why use the same ReID model instead of each tracker's native model?"

Using each tracker's native ReID model would confound association algorithm quality with ReID model quality. The shared model isolates the association algorithm. We report an ablation with native models for completeness.

### "Does AuditTrack slow down tracking?"

Yes, by <5% FPS (measured). The overhead is pure instrumentation: reading cost matrices and assignments that already exist in memory. No additional computation is performed. The overhead test (TRACKER_ADAPTER_INTERFACE.md, Section 4.4) verifies this for each adapter.

### "Can AuditTrack handle end-to-end trackers (e.g., MOTR, TrackFormer)?"

No. AuditTrack is scoped to SORT-family trackers with explicit cost matrices and weighted linear combination. End-to-end trackers use learned attention mechanisms without explicit cost decomposition. Extending to end-to-end trackers would require surrogate explanations, which contradicts the structural faithfulness guarantee. This limitation is stated explicitly.

---

## 5. Decision Trail

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-04-23 | Published defaults as baseline | Fairness: no tuning advantage |
| 2026-04-23 | Shared YOLOX-X detector | Isolate tracker from detector |
| 2026-04-23 | Shared BoT ReID model | Isolate association from appearance model |
| 2026-04-23 | Byte-identical output verification | Prove zero accuracy impact |
| 2026-04-23 | Max 10 configurations for missing defaults | Bounded tuning budget |
| 2026-04-23 | All decisions finalized | This document |

---

*End of baseline fairness decision. This document confirms that the AuditTrack evaluation protocol is fair, reproducible, and transparent.*
