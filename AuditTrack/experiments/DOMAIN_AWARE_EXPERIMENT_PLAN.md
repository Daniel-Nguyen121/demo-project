# Domain-Aware Experiment Plan
## AuditTrack Phase 2 — Domain-Conditioned Failure Analysis

**Version:** 1.0
**Date:** 2026-04-27
**Status:** Experiments 0–3 ready to run (synthetic). Experiments 4–5 pending data acquisition.

> **Mandatory disclaimer (RULE.md Rule 9):** Domain-conditioned failure patterns are
> observational correlations derived from audit trail data. They do not imply causal
> mechanisms. All experiment outputs must be interpreted as correlation evidence, not proof
> of causation.

---

## Overview

This document specifies five experiments for the Domain-Aware sprint:

| Exp | Name | Data | Status |
|-----|------|------|--------|
| 0 | Smoke Test | Synthetic (200 frames) | COMPLETE |
| 1 | Tier A Feature Validation | Synthetic (controlled) | READY |
| 2 | Tier B Feature Response | Synthetic images | READY |
| 3 | Domain-Stratified Analysis | Synthetic sequences (3 types) | READY |
| 4 | Real Data Setup Guide | BDD100K | GUIDE WRITTEN, DATA PENDING |
| 5 | Cross-Tracker Domain Comparison | BDD100K | DESIGN ONLY |

---

## Experiment 0: Smoke Test (COMPLETE)

### Description

A 200-frame synthetic end-to-end pipeline test verifying that all domain module
components work together without errors.

**What was tested:**

1. `ByteTrackAdapter` (mock, no real library) processed 200 synthetic frames with 3–15
   random detections per frame across a 1920x1080 scene.
2. `DomainContextExtractor.extract_frame()` was called for each frame with detections,
   tracks, and cost matrix from the adapter (Tier A only — no image supplied).
3. The resulting `FrameDomainContext` was passed as `domain_context` to `engine.audit_frame()`.
4. `AuditEngine` stored the context in `DecisionTrace.domain_context` and the `AuditLogger`
   serialized it to a `"domain"` block in every JSONL line.
5. `DomainConditionedAnalyzer.compute_sequence_profile()` aggregated the 200 traces into a
   `SequenceDomainProfile`.
6. `DomainParameterRecommender.recommend()` evaluated the profile against 8 rules.

**Verification results (7/7 checks passed):**

| Check | Result |
|-------|--------|
| domain_context non-null in all traces | PASS (0/200 null) |
| Tier A fields populated in sample frame | PASS (0 missing fields) |
| JSONL contains "domain" block in all lines | PASS (200/200) |
| SequenceDomainProfile correctly computed | PASS (n_frames_with_domain=200) |
| DomainParameterRecommender returns list | PASS (1 recommendation fired) |
| tier field is "A" (no image supplied) | PASS |
| crowding_score non-null for >=2 dets | PASS (200/200) |

**Key profile values observed:**
- `mean_detection_count` = 8.625 (target 3–15, mean ~9 — confirmed)
- `mean_crowding_score` = 0.00665 (low — expected for spread-out random bboxes)
- `mean_low_margin_fraction` = 0.919 (high due to ambiguous mock IoU costs)
- `mean_detection_confidence` = 0.649 (target uniform [0.3, 1.0], mean ~0.65 — confirmed)

**Recommendation triggered:** Rule 7 (`two_stage_matching=True`), because
`mean_low_confidence_ratio=0.29 > 0.20`.

> **IMPORTANT NOTE (R2 fix — do not cite as validation evidence):** Rule 7 fired because
> synthetic confidence values were drawn uniformly from [0.3, 1.0], guaranteeing
> approximately 27% values below the 0.5 threshold by construction. This is an artifact
> of the synthetic data distribution, not a validation of the recommendation on real data.
> The fired recommendation does NOT demonstrate that the recommender correctly identifies
> a genuine tracker-relevant domain condition — it demonstrates only that the rule trigger
> fires correctly when the threshold criterion is arithmetically satisfied. No paper claim
> should cite the Experiment 0 fired recommendation as evidence that the recommender
> correctly identifies condition-appropriate settings.

**Run command:**
```bash
cd /mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code
PYTHONPATH=src python3 ../experiments/smoke_test_domain.py
```

**Result file:** `experiments/results/smoke_test_results.txt`

---

## Experiment 1: Tier A Feature Validation (No Real Data Required)

### Objective

Validate that Tier A features respond as expected to controlled variation in synthetic
detection inputs. This experiment verifies the mathematical correctness of the extractor
before any real-data experiment.

### Rationale

Before interpreting domain features on real data, we must establish that the features
compute correctly. This is a unit-level validation dressed as an experiment: each
sub-experiment is a controlled assertion.

### Design

Four sub-experiments, each with 50 frames of synthetically controlled input.

#### Sub-experiment 1.1: Detection count correlates with crowding_score

**Synthetic data generation:**
```python
# Low density: 2-4 detections, well-separated (non-overlapping bboxes)
# High density: 20-30 detections, some randomly overlapping
for trial in range(50):
    n_dets = random.choice([low=3, high=25])
    if n_dets == 3:
        # Place bboxes at corners (guaranteed non-overlapping)
        bboxes = [(0,0,50,50), (500,500,550,550), (1000,1000,1050,1050)]
    else:
        # Place bboxes randomly in a 400x400 region (forced overlap)
        bboxes = [random_bbox_in_region(center=960, radius=200) for _ in range(25)]
```

**Assertion to check:**
```python
assert mean(crowding_score | n_dets=25) > mean(crowding_score | n_dets=3)
# Expected: crowding_score_high > 0.05, crowding_score_low ≈ 0.0
```

**Expected output format:**
```json
{"n_dets": 25, "crowding_score": 0.12, "tier": "A"}
{"n_dets": 3,  "crowding_score": 0.00, "tier": "A"}
```

**Acceptance threshold:** `crowding_score_high / crowding_score_low > 5.0`

#### Sub-experiment 1.2: High density produces higher low_margin_fraction

**Synthetic data generation:**
- Build a `(N_tracks, N_dets)` cost matrix with N_tracks = 10, N_dets = 10
- Low ambiguity: matrix rows each have one clear minimum (gap > 0.30)
- High ambiguity: matrix rows each have top-2 gap < 0.10

```python
import numpy as np
# Low ambiguity matrix
mat_clear = np.ones((10, 10)) * 0.9
np.fill_diagonal(mat_clear, 0.1)  # strong minimum on diagonal

# High ambiguity matrix
mat_ambig = np.random.uniform(0.3, 0.4, (10, 10))
```

**Assertion:**
```python
ctx_clear = extractor._tier_a.extract(frame_id=0, detections=dets, tracks=tracks,
                                       cost_matrix=CostMatrix(combined=mat_clear, ...))
ctx_ambig = extractor._tier_a.extract(frame_id=0, detections=dets, tracks=tracks,
                                       cost_matrix=CostMatrix(combined=mat_ambig, ...))
assert ctx_ambig["low_margin_fraction"] > ctx_clear["low_margin_fraction"]
assert ctx_clear["low_margin_fraction"] < 0.10
assert ctx_ambig["low_margin_fraction"] > 0.80
```

#### Sub-experiment 1.3: Speed features computed from track velocity

**Synthetic data:** Create `Track` objects with known velocity fields.
```python
tracks_fast = [Track(track_id=i, velocity=(30.0, 20.0, 0.0, 0.0), ...) for i in range(5)]
tracks_slow = [Track(track_id=i, velocity=(1.0, 0.5, 0.0, 0.0),  ...) for i in range(5)]
```

**Assertion:**
```python
ctx_fast = tier_a.extract(frame_id=0, detections=[], tracks=tracks_fast)
ctx_slow = tier_a.extract(frame_id=0, detections=[], tracks=tracks_slow)

speed_fast = ctx_fast["median_object_speed"]  # expected: sqrt(30^2+20^2) ≈ 36.06
speed_slow = ctx_slow["median_object_speed"]  # expected: sqrt(1^2+0.5^2) ≈ 1.12

assert abs(speed_fast - 36.06) < 0.5
assert abs(speed_slow - 1.12) < 0.1
assert speed_fast > 10 * speed_slow
```

#### Sub-experiment 1.4: small_object_ratio responds to bbox area variation

**Synthetic data:** Vary bbox sizes across a range spanning the 32x32 = 1024 px² threshold.
```python
# Small objects: 20x20 = 400 px² (below threshold)
dets_small = [Detection(bbox=(0, 0, 20, 20), confidence=0.9) for _ in range(10)]

# Large objects: 100x100 = 10000 px² (above threshold)
dets_large = [Detection(bbox=(0, 0, 100, 100), confidence=0.9) for _ in range(10)]

# Mixed: 5 small + 5 large
dets_mixed = dets_small[:5] + dets_large[:5]
```

**Assertion:**
```python
assert ctx_small["small_object_ratio"] == 1.0   # all below 1024 px²
assert ctx_large["small_object_ratio"] == 0.0   # all above 1024 px²
assert abs(ctx_mixed["small_object_ratio"] - 0.5) < 0.01
```

### Expected Output

Results written to `experiments/results/exp1_tier_a_validation.txt` with the following
structure:
```
Exp 1.1 crowding vs density:   PASS | crowding_high=0.12, crowding_low=0.00, ratio=inf
Exp 1.2 low_margin_fraction:   PASS | clear=0.00, ambig=0.91
Exp 1.3 speed from velocity:   PASS | fast=36.1 px/fr, slow=1.12 px/fr
Exp 1.4 small_object_ratio:    PASS | small=1.0, large=0.0, mixed=0.5
```

### Claims Supported

- "TierAExtractor correctly computes density, ambiguity, motion, and size features from
  audit-log-only inputs."
- These are verification claims, not modeling claims. They support the implementation
  correctness prerequisite for all downstream experiments.

---

## Experiment 2: Tier B Feature Response (Controlled Corruption)

### Objective

Validate that Tier B image-based features (`sharpness_laplacian`, `brightness_mean`,
`fog_haze_proxy`, `night_proxy`, `rain_proxy`) respond monotonically to controlled
synthetic image corruption. This verifies that the extractor does not saturate or
invert under realistic degradation.

### Rationale

Tier B features are used in 3 of the 8 recommendation rules (Rules 3, 4, 6, 8). If the
features do not respond correctly to the corruption they are intended to detect, those
rules are miscalibrated.

### Design

Synthetic images are pure numpy arrays (no cv2, no file I/O required).

#### Sub-experiment 2.1: Sharpness responds to Gaussian blur

**Synthetic images:**
```python
# Base: high-frequency checkerboard (maximally sharp)
img_sharp = np.tile([[255, 0], [0, 255]], (240, 320)).astype(np.uint8)

# Blurred: average of neighborhoods to simulate Gaussian blur
def blur(img, radius):
    # Box blur approximation (no scipy required):
    # Convolve with [1/r^2] kernel using cumsum trick
    ...

images = [blur(img_sharp, r) for r in [0, 1, 2, 4, 8, 16]]
```

**Feature:** `sharpness_laplacian`

**Expected values (approximate):**
| Blur radius | sharpness_laplacian |
|-------------|---------------------|
| 0 (sharp)   | > 0.01              |
| 4           | ~0.005              |
| 16          | < 0.001             |

**Assertion:** Values are strictly decreasing as blur radius increases.
```python
vals = [extractor._tier_b.extract(img)["sharpness_laplacian"] for img in images]
assert all(vals[i] >= vals[i+1] for i in range(len(vals)-1)), f"Non-monotone: {vals}"
```

**Acceptance threshold:** Values at radius=0 must be > 10x values at radius=16.

#### Sub-experiment 2.2: Brightness features respond to luminance scaling

**Synthetic images:** Solid gray images at 10 brightness levels from 0 (black) to 255 (white).
```python
images = [np.full((480, 640, 3), level, dtype=np.uint8) for level in range(0, 256, 25)]
```

**Features:** `brightness_mean`, `night_proxy`

**Expected values:**
| Pixel value | brightness_mean | night_proxy |
|-------------|-----------------|-------------|
| 0           | 0.00            | ~1.0        |
| 127         | 0.498           | ~0.0        |
| 255         | 1.00            | ~0.0        |

**Assertions:**
```python
# brightness_mean must be linear in pixel value (normalized)
for img, level in zip(images, levels):
    ctx = extractor._tier_b.extract(img)
    expected_brightness = level / 255.0
    assert abs(ctx["brightness_mean"] - expected_brightness) < 0.01

# night_proxy must be high for dark images, low for bright
assert ctx_dark["night_proxy"] > 0.7
assert ctx_bright["night_proxy"] < 0.2
```

#### Sub-experiment 2.3: fog_proxy_score responds to high-brightness, low-contrast images

**Synthetic images:**
- Clear: random texture (varied pixel values, high contrast)
- Foggy: near-uniform high-brightness image (mean ~200/255, std <20)

```python
img_clear = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
img_foggy = np.random.normal(200, 10, (480, 640, 3)).clip(0, 255).astype(np.uint8)
```

**Assertion:**
```python
assert ctx_foggy["fog_haze_proxy"] > ctx_clear["fog_haze_proxy"]
assert ctx_foggy["fog_haze_proxy"] > 0.5  # Should trigger fog recommendation Rule 6
```

#### Sub-experiment 2.4: rain_proxy responds to directional gradient asymmetry

**Synthetic images:**
- Horizontal stripes (high horizontal gradient energy, low vertical)
- Vertical stripes (high vertical gradient energy — simulates rain streaks)

```python
img_hstripes = np.zeros((480, 640), dtype=np.uint8)
img_hstripes[::4, :] = 255  # horizontal stripes

img_vstripes = np.zeros((480, 640), dtype=np.uint8)
img_vstripes[:, ::4] = 255  # vertical stripes ("rain")
```

**Assertion:**
```python
assert ctx_vstripes["rain_proxy"] > ctx_hstripes["rain_proxy"]
# The rain_proxy formula: ratio = v_energy/h_energy; vertical stripes -> ratio > 1.5
```

### Expected Output

Results written to `experiments/results/exp2_tier_b_feature_response.txt`:
```
Exp 2.1 sharpness vs blur:      PASS | sharp=0.0156, blurred(r=16)=0.00008, ratio=195
Exp 2.2 brightness linearity:   PASS | max_err=0.004 (< 0.01 threshold)
Exp 2.2 night_proxy direction:  PASS | dark=0.89, bright=0.04
Exp 2.3 fog_proxy direction:    PASS | foggy=0.61, clear=0.15
Exp 2.4 rain_proxy direction:   PASS | vstripes=0.50, hstripes=0.00
```

### Claims Supported

- "Tier B image features correctly detect blur, darkness, fog-like conditions, and
  directional streak patterns from raw numpy arrays without OpenCV."
- These claims support the implementation correctness of TierBExtractor, which is a
  prerequisite for real-data Tier B experiments (Exp 4–5).

---

## Experiment 3: Domain-Stratified Analysis on Synthetic Sequences

### Objective

Verify that `DomainConditionedAnalyzer` produces meaningfully different
`SequenceDomainProfile` statistics across three synthetic sequences with different domain
conditions. This validates the sequence-level aggregation and demonstrates that the system
can discriminate between domain regimes.

### Rationale

If the system cannot distinguish between a low-density clean sequence and a high-density
crowded sequence using computed features, it cannot be used for domain-conditioned
analysis. This experiment establishes that the discriminative power of Tier A features
is sufficient for stratification.

### Design

Three 300-frame synthetic sequences, each processed with the ByteTrackMock adapter.

#### Sequence A: Low density, high confidence (clean)

```python
# Sequence A: 3–5 detections per frame, confidence in [0.80, 1.00]
# Bboxes placed far apart (no overlap)
def generate_seq_A(frame_id):
    n_dets = random.randint(3, 5)
    # Place bboxes in non-overlapping grid zones
    zones = [(100,100,200,200), (600,100,700,200), (1100,100,1200,200),
             (100,500,200,600), (600,500,700,600)]
    selected = random.sample(zones, n_dets)
    return [[*bbox, random.uniform(0.80, 1.00)] for bbox in selected]
```

**Expected profile:**
- `mean_detection_count` ≈ 4.0
- `mean_crowding_score` ≈ 0.0 (non-overlapping bboxes)
- `mean_detection_confidence` ≈ 0.90
- `mean_low_confidence_ratio` ≈ 0.0

#### Sequence B: High density, mixed confidence (crowded)

```python
# Sequence B: 15–25 detections per frame, confidence in [0.30, 0.90]
# Bboxes clustered in a 400x300 region (high overlap probability)
def generate_seq_B(frame_id):
    n_dets = random.randint(15, 25)
    return [[
        random.randint(760, 960),   # x1 in central strip
        random.randint(390, 490),   # y1
        random.randint(800, 1000),  # x2
        random.randint(430, 530),   # y2
        random.uniform(0.30, 0.90)  # confidence
    ] for _ in range(n_dets)]
```

**Expected profile:**
- `mean_detection_count` ≈ 20
- `mean_crowding_score` significantly > 0.05 (clustered bboxes overlap)
- `mean_detection_confidence` ≈ 0.60
- `mean_low_confidence_ratio` > 0.20 (many dets below 0.5)

#### Sequence C: Nighttime simulation (low density, low confidence)

Nighttime is simulated at the domain context level without images:
- Low detection count (detectors struggle at night)
- Low confidence scores (detector uncertainty in low-light conditions)
- Metadata sets `time_of_day = TimeOfDay.NIGHT`

For Tier B nighttime proxy: generate 100x100 grayscale images with mean pixel ~30/255.

```python
# Sequence C: 3–8 detections per frame, confidence in [0.30, 0.55]
def generate_seq_C(frame_id):
    n_dets = random.randint(3, 8)
    return [[
        random.randint(0, 1870), random.randint(0, 1030),
        random.randint(50, 1920), random.randint(50, 1080),
        random.uniform(0.30, 0.55)  # low confidence = night/dark simulation
    ] for _ in range(n_dets)]

# Tier B: dark synthetic image to activate night_proxy
img_night = np.full((100, 100, 3), 30, dtype=np.uint8)  # mean brightness ~0.12
```

**Expected profile:**
- `mean_detection_count` ≈ 5.5
- `mean_crowding_score` ≈ 0.0 (low density)
- `mean_detection_confidence` ≈ 0.42
- `mean_low_confidence_ratio` ≈ 0.70 (most dets below 0.5)
- `mean_brightness_mean` ≈ 0.12 (dark) — only if Tier B enabled
- `mean_night_proxy` > 0.6 — only if Tier B enabled

### Expected Outcome and Assertions

```python
# Cross-sequence comparisons (Tier A, always available):
assert profile_B.mean_detection_count > 3 * profile_A.mean_detection_count
assert profile_B.mean_crowding_score > profile_A.mean_crowding_score
assert profile_B.mean_crowding_score > 0.05  # crowding threshold

assert profile_C.mean_detection_confidence < profile_A.mean_detection_confidence
assert profile_C.mean_low_confidence_ratio > profile_A.mean_low_confidence_ratio

# Recommendation differentiation:
# Sequence A should trigger 0 recommendations (clean, low density, high conf)
# Sequence B should trigger at least: two_stage_matching, possibly max_age
# Sequence C should trigger at least: two_stage_matching (low conf ratio)
assert len(recs_A) == 0 or all(r.parameter not in ["iou_threshold"] for r in recs_A)
assert any(r.parameter == "two_stage_matching" for r in recs_B)
assert any(r.parameter == "two_stage_matching" for r in recs_C)
```

### Comparison Table (to be written to results)

File: `experiments/results/exp3_stratified_comparison.csv`

```
sequence,mean_det_count,mean_crowding,mean_conf,mean_low_conf_ratio,n_recs
seq_A_low_density,4.0,0.00,0.90,0.00,0
seq_B_high_density,20.0,0.08,0.60,0.28,2
seq_C_nighttime,5.5,0.00,0.42,0.70,1
```

### Claims Supported

- "DomainConditionedAnalyzer correctly discriminates between low-density clean sequences
  and high-density crowded sequences using Tier A features alone."
- "DomainParameterRecommender fires different rules for different sequence types."
  NOTE: The fact that different rules fire for Sequences A/B/C demonstrates that trigger
  conditions are arithmetically sensitive to domain profile differences. It does NOT
  demonstrate that the fired recommendations are appropriate for those conditions — all
  sequences use synthetic data and none is validated on real tracker performance outcomes.
  Do not use this as evidence of condition-appropriate recommendations in the paper.

### Limitations

All three sequences use synthetic data with random bbox placement. Real crowded scenes
have structured overlap (people walking close together), not uniformly random overlap.
The crowding_score values observed here are a lower bound on what real sequences produce.
Do not extrapolate exact threshold values to real datasets without Experiment 4–5 results.

---

## Experiment 4: Real Data Setup Guide (BDD100K)

### Objective

Provide a complete step-by-step guide for acquiring and formatting BDD100K tracking data
for use with AuditTrack. This is a setup guide only — no data is downloaded here.

### Why BDD100K

BDD100K is the primary real-data target because:
1. It has ground-truth weather and time-of-day annotations per sequence.
2. It contains sequences spanning day/night/rain/fog conditions.
3. Its tracking split has approximately 1400 training sequences across diverse conditions.
4. It is publicly accessible (academic license, free registration).

### Step 1: Register and Download

1. Go to: https://bdd-data.berkeley.edu/
2. Register for an account (free, academic license).
3. Navigate to "Download" → "BDD100K" → "Tracking" split.
4. Download the following files:
   - `bdd100k_mot17_labels_trainval.zip` (~2 GB) — ground truth tracking labels
   - `bdd100k_images_100k.zip` (~6 GB) — full-resolution images (optional for Tier B)
   - `bdd100k_det_20_labels_trainval.zip` — detection labels (optional, for recall proxy)

### Step 2: Extract to Standard Location

```bash
# Expected directory structure after extraction:
/mnt/disk2/home/tungnd/GTA_Track_idea/datasets/tracking/BDD100K/
├── images/
│   └── track/
│       ├── train/
│       │   └── <sequence_name>/
│       │       ├── 00000001.jpg
│       │       └── ...
│       └── val/
│           └── <sequence_name>/
│               └── ...
├── labels/
│   └── track/
│       ├── train/
│       │   └── <sequence_name>.json
│       └── val/
│           └── <sequence_name>.json
└── info/
    └── 100k/
        ├── train/
        │   └── <sequence_name>.json   # weather, timeofday metadata
        └── val/
            └── <sequence_name>.json
```

### Step 3: Extract Weather and Time-of-Day Metadata

Each `info/<split>/<sequence_name>.json` contains:
```json
{
    "name": "b1d6d0b2-00001c0c",
    "weather": "clear",      // "clear" | "foggy" | "rainy" | "snowy" | "partly cloudy" | "overcast"
    "scene": "highway",
    "timeofday": "daytime"   // "daytime" | "night" | "dawn/dusk"
}
```

**Extraction script sketch:**
```python
import json
from pathlib import Path
from audittrack.domain.schemas import DomainMetadata, WeatherLabel, TimeOfDay

def load_bdd_metadata(info_json_path: str) -> DomainMetadata:
    with open(info_json_path) as f:
        info = json.load(f)
    weather_map = {
        "clear": WeatherLabel.CLEAR,
        "foggy": WeatherLabel.FOG,
        "rainy": WeatherLabel.RAIN,
        "night": WeatherLabel.NIGHT,
    }
    tod_map = {
        "daytime": TimeOfDay.DAY,
        "night": TimeOfDay.NIGHT,
        "dawn/dusk": TimeOfDay.DUSK_DAWN,
    }
    return DomainMetadata(
        dataset_name="BDD100K",
        sequence_name=info.get("name"),
        weather_label=weather_map.get(info.get("weather", ""), WeatherLabel.UNKNOWN),
        time_of_day=tod_map.get(info.get("timeofday", ""), TimeOfDay.UNKNOWN),
    )
```

### Step 4: Convert BDD100K Format to AuditTrack Format

BDD100K tracking labels use the following format per sequence JSON:
```json
[
  {
    "name": "b1d6d0b2-00001c0c",
    "frameIndex": 0,
    "labels": [
      {
        "id": "1",
        "category": "pedestrian",
        "box2d": {"x1": 100.0, "y1": 200.0, "x2": 150.0, "y2": 300.0},
        "score": 0.95
      }
    ]
  }
]
```

**Converter sketch:**
```python
import numpy as np
from audittrack.core.schemas import Detection

def bdd_frame_to_detections(frame_record: dict) -> np.ndarray:
    """Convert one BDD100K frame record to AuditTrack detection array."""
    rows = []
    for lbl in frame_record.get("labels", []):
        b = lbl.get("box2d", {})
        score = float(lbl.get("score", 1.0))
        rows.append([b["x1"], b["y1"], b["x2"], b["y2"], score])
    return np.array(rows, dtype=np.float64) if rows else np.zeros((0, 5))
```

### Step 5: Run AuditTrack on a BDD100K Sequence

```python
from audittrack.adapters.bytetrack_adapter import ByteTrackAdapter
from audittrack.domain.extractors import DomainContextExtractor
from audittrack.domain.analysis import DomainConditionedAnalyzer
from audittrack.engine import AuditEngine
from audittrack.core.logger import AuditLogger, LogLevel
import cv2  # optional, for Tier B

adapter = ByteTrackAdapter(track_thresh=0.5, match_thresh=0.8)
logger = AuditLogger(
    log_dir="/mnt/disk2/home/tungnd/GTA_Track_idea/datasets/tracking/BDD100K/audit_logs",
    log_level=LogLevel.FULL,
    tracker_name="ByteTrack",
    dataset="BDD100K",
    sequence=sequence_name,
)
engine = AuditEngine(adapter, logger)
extractor = DomainContextExtractor()
metadata = load_bdd_metadata(info_json_path)
metadata.image_width = 1280
metadata.image_height = 720

engine.start()
for frame_id, frame_record in enumerate(sequence_frames):
    raw_dets = bdd_frame_to_detections(frame_record)
    img = cv2.imread(image_path)  # optional; enables Tier B
    adapter.process_frame(frame_id, raw_dets)
    domain_ctx = extractor.extract_frame(
        frame_id=frame_id,
        detections=adapter.get_detections(frame_id),
        tracks=adapter.get_tracks(),
        cost_matrix=adapter.get_cost_matrix(),
        image=img,  # pass None if images not available
        metadata=metadata,
    )
    engine.audit_frame(frame_id, domain_context=domain_ctx)
engine.finish()
```

### Expected File Locations

After running the above on BDD100K:
```
/mnt/disk2/home/tungnd/GTA_Track_idea/datasets/tracking/BDD100K/
└── audit_logs/
    └── ByteTrack/
        └── BDD100K/
            └── <sequence_name>/
                └── audit_full_<timestamp>.jsonl
```

### Status

PENDING manual data acquisition. No download has been attempted. The guide above is
sufficient for a researcher to reproduce the data setup independently.

---

## Experiment 5: Cross-Tracker Domain Comparison (Design Only)

### Objective

Compare how SORT, ByteTrack, and DeepSORT respond to domain conditions (low-density
clean, high-density crowded, nighttime) in terms of failure rate distributions and the
proportion of frames where recommendations are triggered.

### Status

DESIGN ONLY. To be run after BDD100K data is acquired (Experiment 4 complete).

### Trackers

| Tracker | Adapter | Key parameter |
|---------|---------|---------------|
| SORT | `SORTAdapter` | `iou_threshold=0.3` |
| ByteTrack | `ByteTrackAdapter` | `track_thresh=0.5, match_thresh=0.8` |
| DeepSORT | `DeepSORTAdapter` | `max_cosine_distance=0.2` |

### Domain Conditions (from BDD100K metadata)

| Condition | BDD100K filter | Expected sample size |
|-----------|---------------|----------------------|
| Low-density clean | weather=clear, timeofday=daytime, detection_count < 10 | ~200 sequences |
| High-density crowded | any weather, detection_count > 25 | ~100 sequences |
| Nighttime | timeofday=night | ~150 sequences |

### Metrics to Compare

For each (tracker, condition) cell:
- `mean_failure_rate_per_frame`: number of FailureRecords / number of frames
- `dominant_failure_cause`: most frequent cause from SequenceDomainProfile
- `recommendation_triggered_rate`: fraction of sequences where >= 1 recommendation fired
- `mean_crowding_score`: to verify condition assignment
- `mean_brightness_mean`: to verify nighttime condition (Tier B)

### Expected Output

File: `experiments/results/cross_tracker_domain.csv`

```csv
tracker,condition,mean_failure_rate,dominant_cause,rec_triggered_rate,mean_crowding,mean_brightness
SORT,low_density_clean,0.05,detection_miss,0.10,0.01,0.55
SORT,high_density_crowded,0.22,appearance_ambiguity,0.78,0.12,0.48
SORT,nighttime,0.18,detection_miss,0.62,0.02,0.15
ByteTrack,low_density_clean,0.04,detection_miss,0.08,0.01,0.55
ByteTrack,high_density_crowded,0.16,occlusion,0.65,0.12,0.48
ByteTrack,nighttime,0.15,detection_miss,0.55,0.02,0.15
DeepSORT,low_density_clean,0.06,appearance_ambiguity,0.05,0.01,0.55
DeepSORT,high_density_crowded,0.19,appearance_ambiguity,0.70,0.12,0.48
DeepSORT,nighttime,0.20,appearance_ambiguity,0.60,0.02,0.15
```

(Values above are hypothetical design targets, not measured results.)

### Hypotheses to Test (Correlation-Based Only)

1. **High density correlates with elevated failure rates across all trackers.** Expected:
   `mean_failure_rate(crowded) > mean_failure_rate(clean)` for all three trackers.
2. **ByteTrack's two-stage matching correlates with lower failure rates in crowded scenes
   compared to SORT.** Expected: `failure_rate_ByteTrack(crowded) < failure_rate_SORT(crowded)`.
3. **Nighttime conditions correlate with elevated `detection_miss` failures.** Expected:
   `failure_rate(detection_miss, night) > failure_rate(detection_miss, day)`.

These are CORRELATION HYPOTHESES. Alternative explanations (e.g., confounding between
density and weather; different object classes at night vs day) must be acknowledged.

### Causal Alternative Explanations to Rule Out

- Crowded scenes may have different object categories (pedestrians) than low-density
  scenes (vehicles), and category difficulty (not crowding per se) may drive failures.
- Nighttime sequences may have lower detector confidence due to model training domain
  mismatch, not scene illumination per se.
- Cross-tracker differences may reflect implementation quality differences, not
  algorithmic responses to domain conditions.

---

## Expected Claims from Experiments

### Claims Supportable from Experiments 0–3 Alone (Synthetic)

| Claim | Supporting Experiments | Evidence Strength |
|-------|----------------------|-------------------|
| "TierAExtractor correctly computes crowding_score, low_margin_fraction, speed, and small_object_ratio" | Exp 0, Exp 1 | HIGH (unit-level verification) |
| "TierBExtractor correctly responds to blur, darkness, fog, and rain-like patterns" | Exp 2 | HIGH (unit-level verification) |
| "DomainConditionedAnalyzer discriminates between low-density and high-density synthetic sequences" | Exp 3 | MODERATE (synthetic; may not transfer to real data) |
| "DomainParameterRecommender fires different rules for different synthetic domain profiles (trigger arithmetic is correct)" | Exp 0, Exp 3 | LOW — Rule 7 in Exp 0 is an artifact of uniform random confidence distribution; Exp 3 rules fire by construction of synthetic sequences. Not evidence of condition-appropriate recommendations without real-data validation. |
| "The domain pipeline adds negligible overhead (<5% of audit time)" | Exp 0 (elapsed=1.189s for 200 frames) | MODERATE (needs per-frame breakdown) |

### Claims Requiring Real Data (Experiments 4–5)

| Claim | Required Experiment | Blocker |
|-------|--------------------|----|
| "Domain features correlate with failure rates on real BDD100K sequences" | Exp 4, Exp 5 | BDD100K data acquisition |
| "ByteTrack outperforms SORT in crowded conditions (domain-stratified comparison)" | Exp 5 | BDD100K + DeepSORT setup |
| "Nighttime proxy triggers correct recommendations on real night sequences" | Exp 4 | BDD100K images (Tier B) |
| "Recommendations from DomainParameterRecommender improve tracker performance" | Future Exp 6 | Not designed yet |

### What Results Must Show to Support Each Claim

**Claim: "crowding_score predicts elevated failure rates (correlation)"**
- Required: Spearman correlation(crowding_score, failure_rate) > 0.3 (p < 0.05)
  across >= 50 sequences
- Alternative explanation to rule out: failure rate driven by object count, not overlap

**Claim: "DomainParameterRecommender improves tracking on recommended conditions"**
- Required: Tracker run with recommended parameters shows lower MOTA/IDF1 loss
  on the triggering condition than with default parameters
- Alternative explanation to rule out: performance gain from hyperparameter tuning, not
  domain-conditional selection

---

## Limitations

The following limitations apply to all experiments in this plan and must be stated
explicitly in any report or paper derived from these results.

### Synthetic Data Limitations (Experiments 0–3)

1. **Random bbox placement is not realistic.** Real scenes have structured object
   distributions (pedestrians cluster in walkable areas; vehicles follow lane geometry).
   Crowding_score values from synthetic data underestimate real crowded-scene values.
2. **Mock tracker is not a real tracker.** MockBYTETracker's greedy assignment does not
   reproduce real ByteTrack's Kalman filter predictions or appearance model. Feature
   values computed from mock tracker output may differ from real tracker output.
3. **High variance.** 200–300 frames is too short to draw statistically reliable
   conclusions about sequence-level statistics. Standard errors will be large.
4. **No GT labels.** Tier C features (gt_occlusion_ratio, recall_proxy) cannot be
   computed from synthetic data. Failure records cannot be validated without GT.

### Real Data Limitations (Experiments 4–5, when run)

5. **Correlation is not causation (RULE.md Rule 4, Rule 9).** All findings from domain-
   stratified analysis reflect observed co-occurrence patterns in the BDD100K data, not
   causal relationships. Alternative explanations (dataset bias, object category
   confounders, detector training domain mismatch) must be acknowledged.
6. **BDD100K weather labels are sequence-level, not frame-level.** A sequence labeled
   "clear" may contain frames with partial fog; a "night" sequence may include lit
   intersections. Tier B proxy scores provide frame-level granularity but are proxies,
   not ground truth labels.
7. **GPU-blocked.** Running real ByteTrack (with Kalman filter + YOLOx detector) on
   BDD100K requires GPU hardware. Experiments 4–5 are blocked pending GPU allocation.
8. **DeepSORT is not yet fully implemented.** The DeepSORT adapter exists but appearance
   features require a trained re-identification model (not included in this repository).

### Overclaiming Policy (RULE.md Rule 4)

All experiment reports must:
- Use "correlates with", "predicts (observationally)", "suggests", "may indicate"
- Never use "causes", "proves", "guarantees"
- Include the standard disclaimer: "Domain-conditioned failure patterns are observational
  correlations derived from audit trail data. They do not imply causal mechanisms."
- Label all domain explanations with `"faithfulness": "correlation-based"`

---

*End of DOMAIN_AWARE_EXPERIMENT_PLAN.md*
*AuditTrack Phase 2 — Domain-Aware Sprint*
