# AuditTrack Dataset Setup Guide

This guide covers how to download and set up the datasets used in AuditTrack experiments.

---

## Table of Contents

1. [MOT17](#1-mot17)
2. [MOT20](#2-mot20)
3. [DanceTrack](#3-dancetrack)
4. [Verification](#4-verification)
5. [Data Directory Configuration](#5-data-directory-configuration)

---

## 1. MOT17

### Download

**URL:** https://motchallenge.net/data/MOT17/

**Steps:**
1. Go to https://motchallenge.net/data/MOT17/
2. Accept the terms of use (registration required)
3. Download the training set: `MOT17.zip`
4. Extract to your data directory

```bash
# After downloading MOT17.zip:
unzip MOT17.zip -d /path/to/data/
```

### Expected Directory Structure

```
MOT17/
|-- train/
|   |-- MOT17-02-DPM/
|   |   |-- det/
|   |   |   |-- det.txt          # Public detections (DPM)
|   |   |-- gt/
|   |   |   |-- gt.txt           # Ground-truth annotations
|   |   |-- img1/
|   |   |   |-- 000001.jpg
|   |   |   |-- 000002.jpg
|   |   |   |-- ...
|   |   |-- seqinfo.ini          # Sequence metadata
|   |-- MOT17-02-FRCNN/
|   |-- MOT17-02-SDP/
|   |-- MOT17-04-DPM/
|   |-- MOT17-04-FRCNN/
|   |-- MOT17-04-SDP/
|   |-- MOT17-05-DPM/
|   |-- MOT17-05-FRCNN/
|   |-- MOT17-05-SDP/
|   |-- MOT17-09-DPM/
|   |-- MOT17-09-FRCNN/
|   |-- MOT17-09-SDP/
|   |-- MOT17-10-DPM/
|   |-- MOT17-10-FRCNN/
|   |-- MOT17-10-SDP/
|   |-- MOT17-11-DPM/
|   |-- MOT17-11-FRCNN/
|   |-- MOT17-11-SDP/
|   |-- MOT17-13-DPM/
|   |-- MOT17-13-FRCNN/
|   |-- MOT17-13-SDP/
|-- test/
|   |-- MOT17-01-DPM/
|   |-- ...                      # Same structure, no gt/ folder
```

### Ground-Truth Format (gt.txt)

Each line: `frame_id, track_id, x, y, w, h, conf, class_id, visibility`

- `frame_id`: 1-indexed frame number
- `track_id`: Unique track identity
- `x, y, w, h`: Bounding box (top-left corner, width, height)
- `conf`: Confidence flag (0 = ignore, 1 = active)
- `class_id`: Object class (1 = pedestrian for MOT17)
- `visibility`: Visibility ratio [0, 1]

### Detection Format (det.txt)

Each line: `frame_id, -1, x, y, w, h, conf, -1, -1, -1`

### Notes

- MOT17 provides three detector variants per sequence (DPM, FRCNN, SDP). For AuditTrack experiments, we typically use private detections (e.g., YOLOX-X) cached separately.
- The training set has 7 sequences; each appears three times (once per detector).
- Ground truth is available only for the training set.

---

## 2. MOT20

### Download

**URL:** https://motchallenge.net/data/MOT20/

**Steps:**
1. Go to https://motchallenge.net/data/MOT20/
2. Accept the terms of use (same account as MOT17)
3. Download the training set: `MOT20.zip`
4. Extract to your data directory

```bash
unzip MOT20.zip -d /path/to/data/
```

### Expected Directory Structure

```
MOT20/
|-- train/
|   |-- MOT20-01/
|   |   |-- det/
|   |   |   |-- det.txt
|   |   |-- gt/
|   |   |   |-- gt.txt
|   |   |-- img1/
|   |   |   |-- 000001.jpg
|   |   |   |-- ...
|   |   |-- seqinfo.ini
|   |-- MOT20-02/
|   |-- MOT20-03/
|   |-- MOT20-05/
|-- test/
|   |-- MOT20-04/
|   |-- MOT20-06/
|   |-- MOT20-07/
|   |-- MOT20-08/
```

### Notes

- MOT20 features crowded scenes with significantly more objects per frame than MOT17 (up to 170+ pedestrians).
- The ground-truth and detection formats are identical to MOT17.
- MOT20 does not have multiple detector variants per sequence.

---

## 3. DanceTrack

### Download

**URL:** https://dancetrack.github.io/

**Steps:**
1. Go to https://dancetrack.github.io/
2. Follow the download links (hosted on Google Drive or the project's GitHub)
3. Download and extract the dataset

```bash
# The dataset is typically provided as multiple zip files
unzip dancetrack.zip -d /path/to/data/
```

Alternatively, clone from GitHub:

```bash
# Check the official page for the latest download instructions
# The data may be hosted on Google Drive with direct download links
```

### Expected Directory Structure

```
dancetrack/
|-- train/
|   |-- dancetrack0001/
|   |   |-- img1/
|   |   |   |-- 00000001.jpg
|   |   |   |-- ...
|   |   |-- gt/
|   |   |   |-- gt.txt
|   |   |-- seqinfo.ini
|   |-- dancetrack0002/
|   |-- ...
|-- val/
|   |-- dancetrack0005/
|   |-- ...
|-- test/
|   |-- dancetrack0010/
|   |-- ...
```

### Notes

- DanceTrack features dancers with similar appearance and frequent occlusions, making it challenging for appearance-based trackers.
- Ground-truth format is compatible with MOT Challenge format.
- The validation set includes ground truth; the test set does not.

---

## 4. Verification

Use the following script to verify that datasets are correctly downloaded and structured.

### Quick Verification

```bash
# Run the verification script
python -c "
import os, sys

def verify_mot_sequence(seq_dir):
    checks = {
        'img1': os.path.isdir(os.path.join(seq_dir, 'img1')),
        'gt.txt': os.path.isfile(os.path.join(seq_dir, 'gt', 'gt.txt')),
        'det.txt': os.path.isfile(os.path.join(seq_dir, 'det', 'det.txt')),
        'seqinfo.ini': os.path.isfile(os.path.join(seq_dir, 'seqinfo.ini')),
    }
    n_images = len([f for f in os.listdir(os.path.join(seq_dir, 'img1'))
                     if f.endswith('.jpg')]) if checks['img1'] else 0
    return checks, n_images

data_root = sys.argv[1] if len(sys.argv) > 1 else './data'

for dataset in ['MOT17/train', 'MOT20/train', 'dancetrack/train', 'dancetrack/val']:
    dataset_dir = os.path.join(data_root, dataset)
    if not os.path.isdir(dataset_dir):
        print(f'[MISSING] {dataset}')
        continue
    seqs = sorted(os.listdir(dataset_dir))
    print(f'[OK] {dataset}: {len(seqs)} sequences')
    for seq in seqs[:3]:  # show first 3
        seq_path = os.path.join(dataset_dir, seq)
        if not os.path.isdir(seq_path):
            continue
        checks, n_imgs = verify_mot_sequence(seq_path)
        status = 'OK' if all(checks.values()) else 'PARTIAL'
        print(f'  [{status}] {seq}: {n_imgs} images, checks={checks}')
    if len(seqs) > 3:
        print(f'  ... and {len(seqs) - 3} more sequences')
" /path/to/data
```

### Full Verification Script

A more thorough verification script is available at `scripts/download_datasets.sh` (see the `--verify` option).

---

## 5. Data Directory Configuration

### Recommended Layout

```
/path/to/data/
|-- MOT17/
|   |-- train/
|   |-- test/
|-- MOT20/
|   |-- train/
|   |-- test/
|-- dancetrack/
|   |-- train/
|   |-- val/
|   |-- test/
|-- cached_detections/           # YOLOX-X outputs (created by export script)
|   |-- yolox_x/
|   |   |-- MOT17/
|   |   |-- MOT20/
|   |   |-- dancetrack/
|-- cached_reid/                 # BoT ReID features (created by export script)
|   |-- bot_reid/
|   |   |-- MOT17/
|   |   |-- MOT20/
|   |   |-- dancetrack/
```

### Setting the Data Root

The data root can be set via:

1. Command-line argument: `--data_root /path/to/data/`
2. Environment variable: `export AUDITTRACK_DATA_ROOT=/path/to/data/`
3. Config file: set `data_root` in your experiment YAML

### Caching Detections and ReID Features

Before running experiments, cache detector outputs and ReID features to disk:

```bash
# Cache YOLOX-X detections
python scripts/export_detections.py \
  --detector yolox_x \
  --data_root /path/to/data/ \
  --datasets MOT17 MOT20 dancetrack \
  --output /path/to/data/cached_detections/yolox_x/

# Cache BoT ReID features
python scripts/export_reid_features.py \
  --model bot_reid \
  --data_root /path/to/data/ \
  --datasets MOT17 MOT20 dancetrack \
  --output /path/to/data/cached_reid/bot_reid/
```

These cached files are used by all tracker adapters during experiments, ensuring consistent input across trackers.
