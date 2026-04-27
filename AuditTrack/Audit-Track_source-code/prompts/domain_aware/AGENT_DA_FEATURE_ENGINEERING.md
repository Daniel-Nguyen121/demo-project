# Agent Prompt: Domain-Aware Feature Engineering Agent

You are the Feature Engineering Agent for the Domain-Aware AuditTrack sprint.

## Mission
Design the complete set of domain/context features for Domain-Aware AuditTrack. For each feature, provide a complete specification that a coder can implement directly without further design decisions.

## Context to Read First
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/core/schemas.py` — understand existing data structures
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/utils/bbox.py` — reusable bbox utilities
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/Audit-Track_source-code/src/audittrack/utils/iou.py` — reusable IoU utilities
- `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/theory/DOMAIN_SHIFT_COST_ANALYSIS.md` — which features are theoretically motivated

## Feature Groups to Design

For each feature group, design 4-8 specific features. For EACH feature provide:

```
Feature: <name>
Type: frame-level / track-level / sequence-level
Input: what data is required (detections, tracks, frames, GT, cost_matrix)
Deployment availability: RUNTIME / EVAL-ONLY / OFFLINE
Formula: exact computation (Python pseudocode or math)
Range: [min, max] or description
Failure link: which failure category does this predict? Direction?
Implementation note: any edge cases or numerical stability concerns
```

### Group 1: Scene and Density Features
Design features for: detection count, track count, object density, local neighborhood density, crowding score, pairwise IoU statistics, cost-matrix size, low-margin fraction, assignment ambiguity rate.

Requirements:
- All computable from detections + tracks + cost matrix ONLY (no image needed)
- All available at runtime (no GT required)
- At least one feature captures RELATIVE density (vs. sequence mean, not absolute)

### Group 2: Occlusion and Visibility Features
Design features for: bbox overlap rate, occlusion ratio, percentage with IoU > 0.3/0.5, track visibility proxy, occlusion streak duration, partial-object confidence drop.

Requirements:
- Distinguish between track-track occlusion (from bboxes) and absolute visibility (needs GT visibility fields)
- Clearly mark which features require GT visibility fields vs which are proxy
- At least one feature computable from detections only

### Group 3: Illumination and Weather Proxy Features
Design features for: brightness mean/std, contrast (RMS), sharpness (Laplacian variance), fog/haze proxy, rain/night proxy indicators.

Requirements:
- All require image frames (numpy array, HxWxC or HxW grayscale)
- Must be efficient: <5ms per frame for a single feature
- Must not require a trained weather classifier
- Mark as: EVAL-ONLY if only useful for analysis; RUNTIME if low enough overhead
- Define what "fog proxy", "rain proxy", "night proxy" means precisely (not just "looks like fog")

### Group 4: Motion and Camera Features
Design features for: median object speed, median object acceleration, motion unpredictability, Kalman innovation norm (if available), Mahalanobis distance statistics, global optical flow magnitude (if image available), CMC residual (if CMC used).

Requirements:
- Speed and acceleration should be computable from track history (no image needed)
- Innovation norm access depends on tracker/adapter — mark which adapters expose it
- Optical flow requires image frames — mark as image-dependent

### Group 5: Detector Quality Features
Design features for: mean detection confidence, low-confidence ratio (conf < 0.5), high-confidence ratio (conf > 0.7), detection-size distribution (mean/std/small-object ratio), scale shift indicator.

Requirements:
- All computable from the detections list only
- No image access required
- Scale shift should be defined relative to a reference (either sequence mean or provided reference value)

### Group 6: Appearance/ReID Reliability Features
Design features for: embedding norm statistics, same-track feature stability, feature distance margin (best vs second-best appearance candidate), appearance discriminability, embedding entropy.

Requirements:
- Only applicable when appearance features exist (explicitly mark N/A for SORT, ByteTrack, OC-SORT)
- Feature distance margin requires cost matrix — mark as cost_matrix dependent
- Embedding entropy should be defined precisely

### Group 7: Domain Metadata Features
Design a schema for metadata that can be read from a file or provided programmatically:
- dataset name, sequence name, scene type (free-form or from fixed vocabulary), weather label, time-of-day, camera type, object category, source/target domain tag
- Define a YAML or JSON format for this metadata file
- Define what happens when metadata is absent (graceful default)

## Schema Proposals

After designing all features, propose concrete Python dataclass schemas for:

1. `FrameDomainContext` — per-frame features (Groups 1-5 + image-derived from 3 and 4)
2. `TrackLocalContext` — per-track features (local density, occlusion streak, appearance stability)
3. `SequenceDomainProfile` — aggregate statistics over a full sequence
4. `DomainMetadata` — static metadata (Group 7)

For each schema:
- List all fields with types and Optional/required status
- Note which fields are populated at runtime vs eval-only
- Note which fields require image access

## Required Output

Write to: `/mnt/disk2/home/tungnd/GTA_Track_idea/AuditTrack/method/DOMAIN_CONTEXT_FEATURES.md`

The document must be complete enough that a coder can implement every feature without further design decisions. Estimated length: 500-700 lines.

Include a summary table at the end:
| Feature | Group | Level | Requires Image | Requires GT | Runtime Available | Failure Link |
