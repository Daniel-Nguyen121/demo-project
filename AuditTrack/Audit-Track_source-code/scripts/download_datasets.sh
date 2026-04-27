#!/usr/bin/env bash
# ============================================================================
# AuditTrack — Dataset Download Helper
#
# Usage:
#   bash scripts/download_datasets.sh [--data_root DIR] [--verify]
#
# Datasets:
#   - MOT17: Requires manual download (login required at motchallenge.net)
#   - MOT20: Requires manual download (login required at motchallenge.net)
#   - DanceTrack: Can be downloaded automatically from public URLs
#
# Options:
#   --data_root DIR    Directory to store datasets (default: ./data)
#   --verify           Verify existing dataset structure without downloading
# ============================================================================

set -euo pipefail

# ---------------------------------------------------------------------------
# Parse arguments
# ---------------------------------------------------------------------------

DATA_ROOT="./data"
VERIFY_ONLY=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --data_root)
            DATA_ROOT="$2"
            shift 2
            ;;
        --verify)
            VERIFY_ONLY=true
            shift
            ;;
        -h|--help)
            head -n 15 "$0" | tail -n 13
            exit 0
            ;;
        *)
            echo "Unknown argument: $1"
            exit 1
            ;;
    esac
done

mkdir -p "$DATA_ROOT"
DATA_ROOT="$(cd "$DATA_ROOT" && pwd)"

echo "============================================"
echo "AuditTrack Dataset Setup"
echo "Data root: $DATA_ROOT"
echo "============================================"
echo ""

# ---------------------------------------------------------------------------
# Verification function
# ---------------------------------------------------------------------------

verify_mot_sequence() {
    local seq_dir="$1"
    local status="OK"
    local issues=""

    if [ ! -d "$seq_dir/img1" ]; then
        status="FAIL"
        issues="${issues} missing_img1"
    fi
    if [ ! -f "$seq_dir/gt/gt.txt" ]; then
        status="WARN"
        issues="${issues} missing_gt"
    fi
    if [ ! -f "$seq_dir/seqinfo.ini" ]; then
        status="WARN"
        issues="${issues} missing_seqinfo"
    fi

    local n_images=0
    if [ -d "$seq_dir/img1" ]; then
        n_images=$(find "$seq_dir/img1" -name "*.jpg" -o -name "*.png" 2>/dev/null | wc -l)
    fi

    echo "  [$status] $(basename "$seq_dir"): ${n_images} images${issues:+ ($issues)}"
    [ "$status" != "FAIL" ]
}

verify_dataset() {
    local dataset_dir="$1"
    local dataset_name="$2"

    if [ ! -d "$dataset_dir" ]; then
        echo "[MISSING] $dataset_name not found at $dataset_dir"
        return 1
    fi

    local n_seqs
    n_seqs=$(find "$dataset_dir" -mindepth 1 -maxdepth 1 -type d | wc -l)
    echo "[FOUND] $dataset_name: $n_seqs sequences in $dataset_dir"

    local all_ok=true
    for seq_dir in "$dataset_dir"/*/; do
        [ -d "$seq_dir" ] || continue
        verify_mot_sequence "$seq_dir" || all_ok=false
    done

    $all_ok
}

# ---------------------------------------------------------------------------
# Verification mode
# ---------------------------------------------------------------------------

if $VERIFY_ONLY; then
    echo "--- Verification Mode ---"
    echo ""

    all_ok=true

    echo "=== MOT17 ==="
    verify_dataset "$DATA_ROOT/MOT17/train" "MOT17-train" || all_ok=false
    echo ""

    echo "=== MOT20 ==="
    verify_dataset "$DATA_ROOT/MOT20/train" "MOT20-train" || all_ok=false
    echo ""

    echo "=== DanceTrack ==="
    for split in train val test; do
        verify_dataset "$DATA_ROOT/dancetrack/$split" "DanceTrack-$split" || all_ok=false
    done
    echo ""

    if $all_ok; then
        echo "All datasets verified successfully."
    else
        echo "Some datasets are missing or incomplete. See above for details."
    fi
    exit 0
fi

# ---------------------------------------------------------------------------
# MOT17 — Manual download required
# ---------------------------------------------------------------------------

echo "=== MOT17 ==="

if [ -d "$DATA_ROOT/MOT17/train" ]; then
    echo "[SKIP] MOT17 already exists at $DATA_ROOT/MOT17/"
    verify_dataset "$DATA_ROOT/MOT17/train" "MOT17-train" || true
else
    echo "[MANUAL DOWNLOAD REQUIRED]"
    echo ""
    echo "  MOT17 requires accepting terms of use at motchallenge.net."
    echo ""
    echo "  Steps:"
    echo "    1. Go to: https://motchallenge.net/data/MOT17/"
    echo "    2. Register or log in"
    echo "    3. Accept the terms of use"
    echo "    4. Download MOT17.zip"
    echo "    5. Extract to the data directory:"
    echo ""
    echo "       unzip MOT17.zip -d $DATA_ROOT/"
    echo ""
    echo "  Expected structure after extraction:"
    echo "    $DATA_ROOT/MOT17/train/MOT17-02-DPM/img1/"
    echo "    $DATA_ROOT/MOT17/train/MOT17-02-DPM/gt/gt.txt"
    echo "    ... (21 sequences total: 7 base x 3 detectors)"
    echo ""
fi
echo ""

# ---------------------------------------------------------------------------
# MOT20 — Manual download required
# ---------------------------------------------------------------------------

echo "=== MOT20 ==="

if [ -d "$DATA_ROOT/MOT20/train" ]; then
    echo "[SKIP] MOT20 already exists at $DATA_ROOT/MOT20/"
    verify_dataset "$DATA_ROOT/MOT20/train" "MOT20-train" || true
else
    echo "[MANUAL DOWNLOAD REQUIRED]"
    echo ""
    echo "  MOT20 requires accepting terms of use at motchallenge.net."
    echo ""
    echo "  Steps:"
    echo "    1. Go to: https://motchallenge.net/data/MOT20/"
    echo "    2. Register or log in (same account as MOT17)"
    echo "    3. Accept the terms of use"
    echo "    4. Download MOT20.zip"
    echo "    5. Extract to the data directory:"
    echo ""
    echo "       unzip MOT20.zip -d $DATA_ROOT/"
    echo ""
    echo "  Expected structure after extraction:"
    echo "    $DATA_ROOT/MOT20/train/MOT20-01/img1/"
    echo "    $DATA_ROOT/MOT20/train/MOT20-01/gt/gt.txt"
    echo "    ... (4 training sequences)"
    echo ""
fi
echo ""

# ---------------------------------------------------------------------------
# DanceTrack — Automated download (public)
# ---------------------------------------------------------------------------

echo "=== DanceTrack ==="

DANCETRACK_DIR="$DATA_ROOT/dancetrack"

if [ -d "$DANCETRACK_DIR/train" ] && [ -d "$DANCETRACK_DIR/val" ]; then
    echo "[SKIP] DanceTrack already exists at $DANCETRACK_DIR/"
    verify_dataset "$DANCETRACK_DIR/train" "DanceTrack-train" || true
else
    echo "Attempting to download DanceTrack..."
    echo ""
    echo "  DanceTrack is available from: https://dancetrack.github.io/"
    echo ""
    echo "  The dataset may be hosted on Google Drive. If automatic download"
    echo "  fails, please download manually from the project page."
    echo ""

    # Try to download using gdown if available
    if command -v gdown &> /dev/null; then
        echo "  gdown is available. Attempting automatic download..."
        echo ""

        mkdir -p "$DANCETRACK_DIR"

        # Note: These are placeholder IDs. Replace with actual Google Drive
        # file IDs from the DanceTrack project page.
        echo "  [INFO] Please check https://dancetrack.github.io/ for the"
        echo "         latest download links and replace the IDs in this script."
        echo ""
        echo "  Manual download steps:"
        echo "    1. Go to: https://dancetrack.github.io/"
        echo "    2. Download the train, val, and test splits"
        echo "    3. Extract to: $DANCETRACK_DIR/"
        echo ""
    else
        echo "  gdown not installed. Install it with: pip install gdown"
        echo ""
        echo "  Manual download steps:"
        echo "    1. Go to: https://dancetrack.github.io/"
        echo "    2. Follow the download links for train/val/test splits"
        echo "    3. Extract to: $DANCETRACK_DIR/"
        echo ""
        echo "  Expected structure:"
        echo "    $DANCETRACK_DIR/train/dancetrack0001/img1/"
        echo "    $DANCETRACK_DIR/train/dancetrack0001/gt/gt.txt"
        echo "    $DANCETRACK_DIR/val/..."
        echo "    $DANCETRACK_DIR/test/..."
        echo ""
    fi
fi
echo ""

# ---------------------------------------------------------------------------
# Create directory for cached detections and ReID features
# ---------------------------------------------------------------------------

echo "=== Cached Data Directories ==="

mkdir -p "$DATA_ROOT/cached_detections/yolox_x"
mkdir -p "$DATA_ROOT/cached_reid/bot_reid"

echo "[OK] Created cached_detections directory at $DATA_ROOT/cached_detections/"
echo "[OK] Created cached_reid directory at $DATA_ROOT/cached_reid/"
echo ""
echo "  After downloading datasets, cache detections and ReID features:"
echo ""
echo "    python scripts/export_detections.py \\"
echo "      --detector yolox_x \\"
echo "      --data_root $DATA_ROOT \\"
echo "      --datasets MOT17 MOT20 dancetrack \\"
echo "      --output $DATA_ROOT/cached_detections/yolox_x/"
echo ""
echo "    python scripts/export_reid_features.py \\"
echo "      --model bot_reid \\"
echo "      --data_root $DATA_ROOT \\"
echo "      --datasets MOT17 MOT20 dancetrack \\"
echo "      --output $DATA_ROOT/cached_reid/bot_reid/"
echo ""

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

echo "============================================"
echo "Setup Summary"
echo "============================================"
echo ""
echo "Data root: $DATA_ROOT"
echo ""

for ds in MOT17/train MOT20/train dancetrack/train dancetrack/val; do
    if [ -d "$DATA_ROOT/$ds" ]; then
        n=$(find "$DATA_ROOT/$ds" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
        echo "  [OK]      $ds ($n sequences)"
    else
        echo "  [MISSING] $ds"
    fi
done

echo ""
echo "To verify all datasets after download, run:"
echo "  bash scripts/download_datasets.sh --data_root $DATA_ROOT --verify"
echo ""
