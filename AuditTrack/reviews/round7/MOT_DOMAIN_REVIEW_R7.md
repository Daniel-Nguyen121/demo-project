# MOT Domain Review — AuditTrack v7
**Reviewer role:** Multi-Object Tracking Domain Specialist
**Document reviewed:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/latex/AUDITTRACK_FULL_LATEX_v7.tex` (1523 lines)
**Supporting document:** `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/theory/FAILURE_TAXONOMY_JUSTIFICATION.md`
**Review date:** 2026-04-25
**Round:** 7

---

## Overall Score: 7.5 / 10

**Verdict: Minor Revision**

The paper is technically solid and MOT-domain knowledge is generally accurate. Several specific technical claims require correction or clarification, and the tracker coverage argument needs modest strengthening. The failure taxonomy is well-grounded but contains one calibration concern and one naming inconsistency. The stage-aware analysis (new in v7) is correct for ByteTrack but oversimplified for BoT-SORT.

---

## 1. Tracker Family Coverage

### 1.1 The 7 Validated Trackers

The seven chosen trackers — SORT (2016), DeepSORT (2017), OC-SORT (2023), ByteTrack (2022), BoT-SORT (2022), StrongSORT (2023), Deep OC-SORT (2023) — cover the SORT-family design space reasonably well across the relevant axes:

| Axis | Coverage |
|------|----------|
| IoU-only | SORT, OC-SORT, ByteTrack |
| IoU + appearance | DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT |
| Single-stage | SORT, DeepSORT, OC-SORT, StrongSORT, Deep OC-SORT |
| Multi-stage | ByteTrack, BoT-SORT |
| CMC/ECC | BoT-SORT, StrongSORT |
| Observation-centric momentum | OC-SORT, Deep OC-SORT |
| Cascade matching | DeepSORT, StrongSORT |

**Assessment:** The tracker set is a valid and defensible selection for 2022–2023-era SORT-family trackers. The claim that it "covers the SORT-family design space" is substantially correct.

### 1.2 Notable Excluded Trackers

The following SORT-family trackers are not validated, and the paper is silent on why they were excluded:

**FairMOT (Zhang et al., IJCV 2021):**
FairMOT is a joint detection-and-re-identification network that does not separate detection from association in the SORT style — the association cost is not computed from an explicit multi-component cost matrix in the same manner. Its architectural departure (anchor-free detector fused with ReID head) means an AuditTrack adapter would require substantially different design. Excluding FairMOT is architecturally justified, but the paper should explicitly state this because FairMOT is one of the most-cited trackers in the era covered and reviewers will ask.

**C-BIoU (Wang et al., 2023):**
C-BIoU (Consistent Box IoU) extends SORT with a center and size consistency term. It is a purely IoU-variant tracker — easily wrappable — and would provide a useful data point for the IoU-only sub-family. Its absence is not fatal but slightly weakens the claim of comprehensive IoU-family coverage.

**Deep EIoU (He et al., 2024):**
Deep EIoU combines expanded IoU with appearance. It is a direct descendant of the SORT family with a concrete cost matrix. Omission is acceptable given the 2022–2023 scope but should be acknowledged.

**TraDes (Wu et al., CVPR 2021):**
TraDes introduces temporal attention-guided feature aggregation for association cost. Its cost structure is partially explicit (temporal warped features + appearance) but less cleanly decomposable than the seven covered trackers. Exclusion is defensible.

**Hybrid-SORT (Yang et al., AAAI 2024):**
Hybrid-SORT is already cited in the paper (Section 2.1) as part of the SORT family but is not validated. It uses adaptive weak-cue matching (combining IoU, appearance, and auxiliary cues like height/velocity) and would be a natural extension case. The paper should either add a brief justification for exclusion or add it as an eighth validated tracker.

**StrongSORT note on ECC:**
The paper shows CMC/ECC in the capabilities matrix for StrongSORT (checkmark at row CMC/ECC, col StrongSORT). This is technically correct: StrongSORT does use ECC for camera motion compensation. However, the paper's Table 1 caption and narrative do not distinguish between BoT-SORT's implementation (published GMC module, Sec 3.3 of BoT-SORT paper) and StrongSORT's ECC implementation (adapted from BoT-SORT). These are functionally equivalent but implementation-distinct — this distinction matters for the adapter and should be noted in Table S2.

**Recommendation:** Add a 3–4 sentence subsection (or a table note) in Section 3.2 or Section 5 explaining the exclusion rationale for the three most prominent omissions (FairMOT, Hybrid-SORT, C-BIoU). Specifically explain that FairMOT's architecture violates the cost-matrix separability assumption that underlies the audit abstraction layer.

---

## 2. Stage-Aware Analysis Accuracy

### 2.1 ByteTrack Stage 2 Characterization

**The paper states** (Block 7, Stage-aware analysis, and implicitly in Table 3/tab:stage_analysis): Stage 2 in ByteTrack handles "low-confidence detections and unmatched tracks."

**What the ByteTrack paper (Zhang et al., ECCV 2022) actually says:**
ByteTrack's two-stage association is:
- **Stage 1 (first association):** All track predictions (both high-state and low-state tracklets) vs. high-confidence detections (score > high\_thresh, typically 0.6). Cost function: IoU between predictions and detections. Kalman predictions serve as the position proxy. No appearance features are used in Stage 1 for the baseline published configuration.
- **Stage 2 (second association):** Unmatched tracks from Stage 1 (specifically: tracks that were not matched in Stage 1 and are in a "lost" state, i.e., `strack_pool` minus confirmed) vs. low-confidence detections (low\_thresh ≤ score < high\_thresh, typically 0.1–0.6). Cost function: **IoU only**. Appearance features are explicitly **not used** for low-confidence detections in the published ByteTrack implementation.

**Assessment of the paper's claim:**
The paper's characterization that Stage 2 is "IoU-only (appearance and CMC components are not applied to low-confidence detections)" is **technically accurate** with respect to the published ByteTrack code and paper. ByteTrack does not have appearance features at all — it is listed as IoU-only across both stages in Table 1 — so the "appearance not applied" statement is trivially true but should not be presented as a design choice specific to Stage 2. The paper implies a contrast (Stage 1 = richer cost, Stage 2 = IoU-only) that, for ByteTrack specifically, does not exist because ByteTrack is IoU-only throughout.

**Correction needed:**
The stage-aware characterization for ByteTrack should be more precise: both Stage 1 and Stage 2 of ByteTrack use IoU-only costs. The distinction is not in the *cost function* but in the *detection pool* (high-confidence vs. low-confidence detections) and the *track pool* (active vs. lost tracks). The claim "appearance and CMC components are not applied to low-confidence detections" is factually correct but misleading because ByteTrack never applies appearance or CMC — the restriction to IoU is tracker-wide, not stage-specific.

**Practical implication for the audit framework:**
The stage-aware cost breakdown for ByteTrack will show IoU-only for both stages. The key analytical value is in the detection confidence stratification and the track state stratification across stages, not in cost component differences. The paper should clarify this to avoid misleading readers into thinking Stage 2 is a degraded version of a multi-component Stage 1.

### 2.2 BoT-SORT Stage 2 Characterization

**What the BoT-SORT paper (Aharon et al., arXiv 2206.14651) actually says:**
BoT-SORT uses a two-stage association:
- **Stage 1:** High-confidence detections against all tracks. Cost = combined IoU + ReID appearance distance + (optionally) CMC-corrected bounding boxes. This is the "rich" stage.
- **Stage 2:** Unmatched tracks from Stage 1 against remaining (unmatched high-confidence) detections and **all low-confidence detections**. Cost = **IoU distance only** (the ReID features are not applied to unmatched tracks in Stage 2 of the reference implementation). The CMC correction may still be applied to track bounding boxes before IoU is computed.

**Assessment:**
The paper's description (line 410: "BoT-SORT: IoU + appearance (T1); Stage-2 IoU (T2); CMC/ECC (T3 proxy)") is **substantially correct** but is underspecified. The critical nuance is:

1. Whether CMC bounding-box correction is applied to Stage 2 bounding boxes before IoU computation. In the reference BoT-SORT implementation, the GMC (Global Motion Compensation) transform is applied to **all track predictions** at the start of each frame, before stage assignment. This means Stage 2 IoU is computed on CMC-corrected bounding boxes. The paper's notation places CMC at Tier 3 (proxy) which is fine for the audit layer, but Table 1 listing "CMC/ECC" only for BoT-SORT and StrongSORT without indicating it affects Stage 2 costs could mislead readers.

2. The paper is correct that Stage 2 of BoT-SORT is IoU-only (no appearance). This is an accurate description of the published reference code.

**Recommendation:** Add a footnote or parenthetical in the stage-aware analysis section clarifying that CMC in BoT-SORT is applied as a preprocessing step (modifying bounding-box positions before cost computation) rather than as a cost term, and therefore Stage 2 IoU in BoT-SORT is computed on CMC-corrected bounding boxes. This distinction matters for the audit proxy attribution methodology.

---

## 3. Failure Taxonomy Accuracy

### 3.1 Category Naming Inconsistency (Critical)

**Issue:** The paper uses two different names for the same categories in different sections.

In the **failure attribution section** (lines 446–448, Section 3.4, Audit Engine), the six IDSW/Frag categories are listed as:
1. `detection_miss`
2. `appearance_ambiguity`
3. `occlusion`
4. `threshold_mismatch`
5. `motion_surprise`
6. `confidence_drop`

In the **FAILURE_TAXONOMY_JUSTIFICATION.md** document (the canonical taxonomy), the 11 categories are:
- IS-1: `appearance_confusion` (not `appearance_ambiguity`)
- IS-2: `occlusion_idsw` (not `occlusion`)
- IS-4: `motion_ambiguity` (not `motion_surprise`)
- TL-4: `low_confidence_suppression` (not `confidence_drop`)

This is a **significant naming discrepancy** between the paper's Section 3.4 and the supporting taxonomy document. The paper uses a parallel set of names that is inconsistent with:
- The justification document
- The priority ordering listed in the justification document
- The failure profile table (Table 2, tab:failure_profiles) which uses `appearance_ambiguity` and `confidence_drop` as column headers

**The paper must adopt a single canonical set of names throughout.** The justification document's names (`appearance_confusion`, `occlusion_idsw`, `motion_ambiguity`, `low_confidence_suppression`) are more descriptive and precise. The paper's shorthand names (`appearance_ambiguity`, `occlusion`, `motion_surprise`, `confidence_drop`) should either be fully replaced or explicitly aliased.

Additionally: the paper's Section 3.4 lists **only 6 IDSW/Frag categories and 3 FP + 2 FN = 11 total**, but the mapping to the justification document's 4 IDSW + 4 TL + 3 FP = 11 is non-obvious. The paper collapses TL-1 through TL-4 (track loss) into what it calls FN, without noting that `out_of_frame` and `long_occlusion` are in the taxonomy. This is a structural inconsistency in the paper's presentation.

### 3.2 `motion_surprise` Threshold Calibration

**The paper states** (line 446): `motion_surprise` — "Kalman filter innovation norm > 3× innovation covariance."

This is the detection rule in the paper. The justification document calls this category `motion_ambiguity` (IS-4) with a different detection rule (IoU margin below 0.05). These are **two different phenomena**:

- `motion_surprise` (paper's name in Section 3.4): A Kalman filter innovation exceeding 3× covariance indicates the filter was *surprised* — the motion was more erratic than the process noise model predicted. This is a standard chi-squared outlier test (Mahalanobis distance > threshold), widely used in tracking literature as a gating criterion.
- `motion_ambiguity` (justification document IS-4): Two tracks have spatially similar IoU predictions, creating cost ambiguity. This is a *discrimination failure*, not a *filter surprise*.

**These are genuinely different failure modes.** The paper seems to have merged or confused them in the Section 3.4 listing. The correct interpretation depends on implementation:

- If `motion_surprise` fires when the Kalman innovation is anomalously large (Mahalanobis distance > 3σ equivalent), this captures non-linear or abrupt motion that the tracker cannot predict. This is a valid category distinct from IoU ambiguity. However, calling it `motion_surprise` in Section 3.4 and `motion_ambiguity` in Table 2 is inconsistent.

- The "3× innovation covariance" threshold in the paper deserves specific scrutiny. In standard Kalman filtering, the innovation covariance S = H*P*H^T + R (where P is the predicted state covariance and R is measurement noise). The condition `||innovation|| > 3 * S` is not dimensionally consistent as stated — innovation is a vector, S is a matrix. The correct chi-squared gate is the Mahalanobis distance: `innovation^T * S^{-1} * innovation > chi2_threshold(dof, p)` where for 4-DOF bounding-box state and p=0.95, the threshold is 9.49 (≈ 3.08σ). The paper's shorthand "3× innovation covariance" may be intended to mean the Mahalanobis distance exceeds 3 in standardized units, but this is imprecise. For a reviewer with Kalman filter expertise, this ambiguity will raise a flag.

**Recommendation:** In Section 3.4, define the `motion_surprise` / `motion_ambiguity` detection rule precisely as the Mahalanobis distance exceeding `sqrt(chi2_inv(0.95, 4)) ≈ 3.08` standard deviations, or cite the specific chi-squared threshold used. Clarify whether this is a gating violation (Mahalanobis gate) or a cost margin test (IoU margin). The two are complementary but distinct.

### 3.3 Remaining 11 Categories: Correctness Assessment

| Category | Assessment |
|----------|------------|
| `detection_miss` (TL-1) | Correct. Detection rule (max IoU with GT < 0.5) is standard TIDE-compatible. |
| `appearance_confusion` / `appearance_ambiguity` (IS-1) | Correct definition. Threshold 0.10 gap is reasonable for cosine distance spaces. Applicability condition (N/A for SORT/ByteTrack/OC-SORT) is correctly handled in Table 2. |
| `occlusion_idsw` / `occlusion` (IS-2) | Correct. GT visibility < 0.3 threshold is consistent with MOT annotation conventions (Dendorfer et al.). |
| `reentry_mismatch` (IS-3) | Correct. The distinction from `occlusion_idsw` via `time_since_update >= max_age` is well-defined and implementable. |
| `motion_ambiguity` (IS-4) | Correct concept (IoU margin < 0.05), but naming confusion with `motion_surprise` in Section 3.4 must be resolved. |
| `long_occlusion` (TL-2) | Correct. The co-condition of track death + GT visibility flagging is sound. |
| `out_of_frame` (TL-3) | Correct. Boundary margin of 20px is reasonable for standard 1920×1080 sequences. |
| `low_confidence_suppression` (TL-4) | Correct. The ByteTrack Stage 2 example in the justification doc is the canonical use case. |
| `ghost_track` (FP-1) | Correct. `time_since_update > 1` threshold is minimally conservative (1 missed frame is noise-tolerant). |
| `detector_false_positive` (FP-2) | Correct. IoU < 0.30 as FP boundary is appropriately permissive. |
| `fragmentation_fp` (FP-3) | Correct. Requires two active tracks on same GT, which is precisely defined. |

### 3.4 Priority Ordering

The priority ordering in the justification document is:
```
detection_miss > long_occlusion > out_of_frame > low_confidence_suppression >
occlusion_idsw > appearance_confusion > motion_ambiguity > reentry_mismatch >
ghost_track > detector_false_positive > fragmentation_fp
```

The ordering in Section 3.4 of the paper is:
```
detection_miss > occlusion > motion_surprise > appearance_ambiguity >
threshold_mismatch > confidence_drop
```

These are not the same ordering. The paper's partial ordering (for the 6 IDSW/Frag categories) places `motion_surprise` above `appearance_ambiguity`, while the justification document places `occlusion_idsw` before `appearance_confusion` before `motion_ambiguity`. The paper's ordering placing `motion_surprise` at priority 3 (between `occlusion` and `appearance_ambiguity`) is less well-justified than the justification document's causal primacy argument. The justification document's ordering is preferred from a MOT domain perspective and should be the canonical version.

---

## 4. CMC/ECC Description

### 4.1 Technical Accuracy

The paper describes CMC as a Tier-3 (proxy) attribution component for BoT-SORT, estimated via "before/after cost comparison" (pre/post correction IoU delta). This is technically sound. The proxy attribution approach works as follows:
1. Record the IoU between track predicted bounding box (pre-CMC) and detection.
2. Record the IoU between track CMC-corrected bounding box (post-CMC) and detection.
3. The delta IoU is attributed to the CMC plugin.

**Accuracy of the approach:** This proxy is a reasonable first-order estimate of CMC's contribution to association quality. However, there is a subtlety: because CMC transforms all track bounding boxes simultaneously (applying a rigid homography or affine transform), the delta IoU is not independent across tracks. A reviewer may note that the proxy is not additive — the total audit cost decomposition sum might not equal the combined cost if CMC shifts multiple tracks simultaneously.

The paper acknowledges the proxy nature (Tier 3) and does not claim structural faithfulness for this component, which is the correct framing.

### 4.2 ECC vs. GMC Terminology

**Issue:** The paper uses "CMC/ECC" as a label in Table 1 for both BoT-SORT and StrongSORT. However:
- BoT-SORT uses a **Generalized Motion Compensation (GMC)** module that can use multiple methods (ECC is one option, but Sparse Optical Flow and ORB-based homography are also supported). The BoT-SORT paper (Aharon et al.) refers to this as "Camera Motion Compensation (CMC)" and describes ECC as the default method for MOT benchmarks.
- StrongSORT explicitly uses **ECC (Enhanced Correlation Coefficient)** as its camera motion compensation method, following the BoT-SORT design.

The label "CMC/ECC" in the paper is technically acceptable as CMC is the generic name and ECC is the specific algorithm. However, the audit adapter (BoTSORTAdapter in Table S2) accesses `BoTSORT.gmc` which is the GMC module — not ECC specifically. The paper should note that the GMC module may use different algorithms (ECC by default for MOT benchmarks, Sparse OF for some configurations) and that the adapter captures whichever method is active.

**Minor but should be noted:** For the StrongSORT adapter (line 1394: `StrongSORT.tracker.tracks`, ECC), the adapter's access pattern implies direct ECC access, which is correct — StrongSORT's implementation of ECC is more directly accessible than BoT-SORT's GMC abstraction layer.

---

## 5. Benchmark Coverage

### 5.1 Adequacy for Cross-Domain Claims

The three benchmarks cover distinct failure regimes:

| Benchmark | Key property | Relevant failure modes exposed |
|-----------|-------------|-------------------------------|
| MOT17 | Pedestrian, mixed static/moving cameras, medium density | Baseline failure profile; all 11 categories expected |
| MOT20 | Dense crowds, stationary cameras | `long_occlusion`, `appearance_confusion`, `detection_miss` at high rate |
| DanceTrack | Uniform appearance, non-linear motion, non-pedestrian (dancers) | `motion_ambiguity`, `appearance_confusion` in appearance-based trackers |

**Assessment:** The combination of MOT17 + MOT20 + DanceTrack provides reasonable cross-domain coverage for the paper's core claims. Specifically:
- DanceTrack is the critical stress test for appearance-based trackers (DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT) because dancers wear similar clothing and exhibit highly non-linear motion.
- MOT20's crowd density tests the `long_occlusion` and `low_confidence_suppression` categories under maximum pressure.

**What is missing:**

1. **Moving camera sequences:** MOT17 includes 3 moving-camera sequences (MOT17-03, MOT17-04, MOT17-10) and 4 static sequences. MOT20 is all static. DanceTrack is all static. The CMC plugin for BoT-SORT and StrongSORT is primarily valuable for moving-camera scenarios, and the paper does not have a dedicated moving-camera stress test. This weakens the CMC proxy attribution validation claim. Adding 2–3 sequences from KITTI, Waymo, or SportsMOT (which has moving cameras) would strengthen the CMC analysis.

2. **Vehicle tracking:** All three benchmarks are exclusively or primarily pedestrian tracking. The paper claims the framework is tracker-agnostic (applicable to any SORT-family tracker) but validates only on pedestrian data. This is an acceptable scope limitation for WACV, but the paper should explicitly acknowledge it as a limitation.

3. **Non-MOTChallenge claim:** The cross-domain claim (Section 4.3) states that "failure profiles shift predictably across datasets with different scene characteristics." Three benchmarks is a minimal sample for this claim. The paper hedges this with "expected to" language throughout Table 2 (all entries are TBD), so the cross-domain claim is currently theoretical rather than validated. This is the most significant experimental gap.

**Recommendation:** The benchmark coverage is adequate for the stated claims, provided that the actual results (currently all TBD in the paper) show the predicted failure profile shifts. The paper should add one explicit note in the Discussion acknowledging the absence of moving-camera-dominant benchmark (e.g., KITTI) as a limitation for CMC evaluation specifically.

---

## 6. Plugin Taxonomy Table (New v7)

### 6.1 Four-Tier Framework Assessment

The four-tier classification framework is:
- Tier 1 (Native): Direct cost scalar
- Tier 2 (Stage-aware): Per-stage cost, structurally faithful
- Tier 3 (Proxy): Input modifier estimated via I/O delta
- Tier 4 (Surrogate): Opaque, post-hoc only

**Technical accuracy of tier assignments:**

| Plugin / Component | Paper assigns | MOT Expert assessment | Notes |
|-------------------|--------------|----------------------|-------|
| IoU distance | Tier 1 | Correct | Always a direct scalar in the cost matrix |
| Appearance (ReID cosine dist.) | Tier 1 | Correct | Direct cost term in DeepSORT/StrongSORT/BoT-SORT/Deep OC-SORT |
| ByteTrack Stage-2 IoU | Tier 2 | Correct | Stage-specific, structurally faithful |
| BoT-SORT Stage-2 IoU | Tier 2 | Correct | Same reasoning |
| Cascade matching (DeepSORT/StrongSORT) | Tier 2 (footnote) | Acceptable | Paper footnotes this as "multiple rounds within a single stage" — this is accurate; cascade matching is iterative assignment within one conceptual stage |
| CMC/ECC (BoT-SORT, StrongSORT) | Tier 3 | Correct | CMC modifies bounding box inputs, not cost directly |
| Observation-Centric Momentum (OC-SORT, Deep OC-SORT) | Tier 3 | Correct | OCM modifies the bounding box used for IoU, not the IoU cost weight itself |
| Mahalanobis gate (DeepSORT) | Not classified separately | Minor gap | The Mahalanobis gate in DeepSORT gates entire (track, detection) pairs before cost computation. It is effectively a binary mask on the cost matrix, not a cost term. The paper shows it in Table 1 row "Mahalanobis gate" with a checkmark only for DeepSORT but does not discuss its tier. This should be classified as Tier 1 (binary gating mask, structurally readable) or acknowledged as an architectural modifier. |

### 6.2 Claim: "All seven validated trackers use only Tier 1 and Tier 2 components"

**This claim is inaccurate.** The paper itself states that:
- BoT-SORT uses CMC/ECC which is **Tier 3 (proxy)**
- Deep OC-SORT uses observation-centric momentum which is **Tier 3 (proxy)**

The claim on line 406 ("All seven validated trackers use only Tier 1 and Tier 2 components") directly contradicts the per-tracker tier assignments on lines 408–412 which correctly classify CMC (BoT-SORT) and OCM (Deep OC-SORT) as Tier 3.

**This is a factual error in the paper text and must be corrected.** The correct claim is: "All seven validated trackers use Tier 1, Tier 2, and Tier 3 components only. No Tier 4 (Surrogate) components are required, preserving the empirical validation guarantee."

### 6.3 NSA Kalman and Feature Gallery — Tier 4 Assignment

The mission asks specifically about whether NSA Kalman and Feature Gallery would be Tier 4. These are StrongSORT-specific plugins:

**NSA Kalman (Noise State-Aware Kalman):** NSA Kalman modifies the Kalman filter's noise covariance matrices (Q and R) dynamically based on detection confidence. Specifically, it scales R (measurement noise) as a function of confidence score: `R = R_base * (1 - conf)^2`. This is a state-space modification, not a cost matrix modification. From the audit layer's perspective, NSA Kalman's effect is observable only through its downstream influence on track predictions (modified bounding boxes) and on the innovation covariance (which affects Mahalanobis gating in DeepSORT's gate). The adapter logs "NSA Kalman noise" (Table S2), suggesting it accesses the modified noise state.

**Tier assessment for NSA Kalman:** The paper places it at Tier 3 (proxy) via `mode=4 plugin attribution`. This is defensible: the before/after IoU comparison (comparing IoU with standard KF predictions vs. NSA-KF predictions) provides an empirical estimate of NSA Kalman's contribution. Tier 3 is the correct assignment — not Tier 4 — because the noise state is observable (logged) even if it does not contribute a direct cost scalar. A Tier 4 assignment would only be appropriate if the NSA Kalman state were completely inaccessible, which the adapter's access to `StrongSORT.tracker.tracks` and the KF state vectors disproves.

**Feature Gallery (StrongSORT):** StrongSORT maintains an exponential moving average feature gallery per track (EMA of ReID features over recent frames). The gallery modifies the appearance cost by providing a more temporally stable feature representation. From the audit layer's perspective, the gallery's contribution is observable through the appearance cost term (the gallery-averaged feature vector is the query for cosine distance). The effect of the gallery is fully captured by reading the appearance cost component — the gallery is a feature preprocessing step, not an independent cost term. Therefore, Feature Gallery is correctly classified as **Tier 1** (its output is directly visible in the appearance cost component) rather than Tier 4. It is not a separate cost term, but its presence is accounted for by reading the actual appearance cost.

The paper does not explicitly assign a tier to NSA Kalman and Feature Gallery in a dedicated table (the "10-plugin taxonomy table" mentioned in the mission prompt). The paper's inline tier assignments for the seven trackers do not enumerate all individual plugins with explicit tier labels. If such a table exists in v7, it was not found in the main LaTeX file — the paper describes the tier framework narratively in Section 3.3 and gives per-tracker summaries in the bullet list, but does not provide a formal 10-row plugin table. This may be a v7 development target that was planned but not yet implemented. If the table is intended for v7, it should be added.

**Recommendation:** Add a formal plugin taxonomy table (as described in the v7 sprint notes but apparently not yet present in the LaTeX) with columns: Plugin Name, Trackers Using It, Tier, Evidence Field, and Attribution Method.

---

## 7. Specific Technical Corrections

### 7.1 Error: Contradictory Tier Claim (High Priority — Must Fix)

**Location:** Section 3.3 (Plugin Taxonomy and Explanation Tiers), line 406.
**Current text:** "All seven validated trackers use only Tier 1 and Tier 2 components—structural faithfulness is preserved across the full tracker set."
**Correct text:** "All seven validated trackers use Tier 1, Tier 2, and Tier 3 components—no Tier 4 (surrogate) components are required. Tier 3 proxy components (CMC/ECC for BoT-SORT and StrongSORT; observation-centric momentum for OC-SORT and Deep OC-SORT) carry empirical rather than structural faithfulness guarantees, as noted in their respective tier descriptions."

### 7.2 Error: Naming Inconsistency (High Priority — Must Fix)

**Location:** Section 3.4 (Failure Attribution), line 446–450 vs. Table 2 column headers vs. FAILURE_TAXONOMY_JUSTIFICATION.md.
**Issue:** Three different naming conventions for the same categories appear in different parts of the paper. Canonical names from the justification document must be used uniformly.
**Required changes:**
- `appearance_ambiguity` → `appearance_confusion` (IS-1)
- `occlusion` → `occlusion_idsw` (IS-2)
- `motion_surprise` → `motion_ambiguity` (IS-4, but see caveat below)
- `confidence_drop` → `low_confidence_suppression` (TL-4)
- `threshold_mismatch` → either keep or map to `motion_ambiguity` after clarifying the intended concept

**Additionally:** The paper Section 3.4 lists only 6 categories for IDSW/Frag, but the justification document has 4 IDSW + 4 TL = 8 failure source categories. The paper's condensed 6-category presentation for Section 3.4 needs to either match the full 11-category taxonomy or explicitly state it is a subset.

### 7.3 Clarification Needed: `motion_surprise` vs. `motion_ambiguity` (Medium Priority)

**Location:** Section 3.4, line 446.
**Issue:** `motion_surprise` (Kalman innovation norm > 3× innovation covariance) is a filter surprise test, not a cost ambiguity test. `motion_ambiguity` (IS-4 in the justification doc, IoU margin < 0.05) is a cost discrimination test. These are two different things and may both be worth keeping as separate categories. If the paper intends `motion_surprise` as a distinct sixth category alongside the justification document's IS-4 `motion_ambiguity`, the taxonomy effectively has 12 categories (not 11) and the justification document needs updating.
**Recommendation:** Decide definitively: is this one category or two? If one, use the more precise name and definition from the justification doc (IS-4, IoU margin test). If two, add `motion_surprise` as IS-5 to the justification document and update all taxonomy tables.

### 7.4 ByteTrack Stage 2 Description (Medium Priority)

**Location:** Block 7 description (lines 819–820) and related stage-aware characterizations.
**Issue:** The description implies a cost-function contrast between Stage 1 (richer) and Stage 2 (IoU-only) for ByteTrack. For ByteTrack specifically, both stages are IoU-only — the distinction is purely in which detections and tracks enter each stage.
**Recommended fix:** Replace "Stage-2 associations... are expected to show higher rates of confidence\_drop" with more precise language: "Stage 2 in ByteTrack processes low-confidence detections against unmatched tracks using the same IoU-only cost function as Stage 1; the diagnostic value of the stage-aware analysis lies in the detection confidence stratification, not in cost component differences."

### 7.5 CMC in BoT-SORT Stage 2 (Minor)

**Location:** Stage-aware analysis (BoT-SORT) and Table 1/Table S2.
**Issue:** CMC in BoT-SORT is applied as a bounding-box preprocessing step at the start of each frame, before stage assignment. Stage 2 IoU in BoT-SORT is therefore computed on CMC-corrected boxes. The paper should note this explicitly to avoid implying Stage 2 is pure IoU-on-raw-boxes.

---

## 8. Assessment of Failure Taxonomy Adequacy

**Verdict: Adequate for SORT-family scope, with the naming corrections addressed.**

The 11-category taxonomy covers the relevant failure space for tracking-by-detection systems with explicit cost matrices. The categories map well to observable audit log fields, enabling automated classification. The AUROC targets (minimum 0.70) are modest but appropriate given the inherent ambiguity in multi-causal failures.

**Strengths:**
- The orthogonality between detection-level (`detection_miss`, `low_confidence_suppression`) and association-level (`appearance_confusion`, `motion_ambiguity`, `occlusion_idsw`) categories is well-maintained.
- The priority ordering from the justification document is causally principled.
- The multi-label attribution framework (with disallowed combinations) prevents spurious co-labels.
- The `reentry_mismatch` / `occlusion_idsw` boundary via track survival is precise and implementable.

**Weaknesses:**
- The `motion_surprise` vs. `motion_ambiguity` confusion needs resolution (see §7.3).
- The taxonomy has no category for **cascaded matching failure** — a failure mode specific to DeepSORT and StrongSORT where a track is matched in an early cascade round to the wrong detection because later rounds are not reached. This could be added as a category or acknowledged as a sub-case of `appearance_confusion`.
- The taxonomy has no category for **non-linear motion failure** under occlusion distinct from `motion_ambiguity`. OC-SORT and Deep OC-SORT specifically target this with OCM correction; a category that fires when OCM correction is insufficient (high angular velocity change exceeding the OCM model) would enable diagnosis of residual OC-SORT failures. This is an extension for future work, not a required fix.

---

## 9. Assessment of Coverage Completeness

**Completeness verdict: The 7-tracker set is representative but not exhaustive of the 2022–2023 SORT-family.**

The selected trackers represent the four major architectural sub-families:
1. IoU-only single-stage (SORT, OC-SORT)
2. IoU-only two-stage (ByteTrack)
3. IoU + appearance single-stage with cascade (DeepSORT, StrongSORT)
4. IoU + appearance two-stage with CMC (BoT-SORT)
5. IoU + appearance + OCM single-stage (Deep OC-SORT)

This coverage is sufficient for the paper's claims about the "SORT-family design space." The primary omission (FairMOT) is architecturally excluded by the adapter framework's assumptions, which is appropriate.

---

## 10. Summary of Required Changes

| Priority | Section | Issue | Fix Required |
|----------|---------|-------|-------------|
| CRITICAL | §3.3 (line 406) | False claim: "only Tier 1 and 2 components" | Correct to "Tier 1, 2, and 3; no Tier 4 required" |
| CRITICAL | §3.4 (lines 446–450) | Naming inconsistency: 4 categories named differently from taxonomy doc | Unify all names to canonical taxonomy doc names |
| HIGH | §3.4 | `motion_surprise` vs. `motion_ambiguity` confusion — two different failure modes | Decide: one category or two; define precisely with Mahalanobis or IoU margin |
| HIGH | §3.2 / Block 7 | ByteTrack Stage 2 IoU description misleadingly implies cost-function contrast | Clarify: both stages IoU-only; distinction is detection confidence stratification |
| MEDIUM | §3.3 + Table S2 | FairMOT, Hybrid-SORT, C-BIoU exclusion not justified | Add 3–4 sentence architectural exclusion rationale |
| MEDIUM | §3.3 / Stage analysis | CMC applies to Stage 2 BoT-SORT bboxes before IoU — not noted | Add note/footnote |
| MEDIUM | §3.3 | Plugin taxonomy table (promised in v7 sprint notes) not present | Add formal table with Tier column |
| LOW | §4 | No moving-camera-dominant benchmark for CMC evaluation | Add limitation note in Discussion |

---

## Overall Verdict: Minor Revision

The MOT domain accuracy is **strong** for tracker characterization, architecture description, and benchmark selection. The primary problems are editorial (naming inconsistency) and presentational (the Tier 1/2/3 confusion). Once the category naming is unified and the false "only Tier 1 and 2" claim is corrected, the paper will be technically accurate throughout.

The failure taxonomy is well-grounded in MOT literature, operationally defined, and appropriately scoped. The `motion_surprise` / `motion_ambiguity` ambiguity is the only substantive technical issue that affects the taxonomy's internal consistency.

No claims require withdrawal. No experiments require re-running. The corrections are text-level and structural.

**Score: 7.5 / 10**

---

*Review authored by: MOT Domain Reviewer (AuditTrack R7)*
*Date: 2026-04-25*
