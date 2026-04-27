"""IoU computation utilities."""

import numpy as np
from typing import Tuple


def iou_single(bbox_a: Tuple[float, float, float, float],
               bbox_b: Tuple[float, float, float, float]) -> float:
    """
    Compute IoU between two bboxes in (x1, y1, x2, y2) format.

    Parameters
    ----------
    bbox_a : tuple of 4 floats
        (x1, y1, x2, y2)
    bbox_b : tuple of 4 floats
        (x1, y1, x2, y2)

    Returns
    -------
    float
        Intersection-over-Union in [0, 1].
    """
    x1 = max(bbox_a[0], bbox_b[0])
    y1 = max(bbox_a[1], bbox_b[1])
    x2 = min(bbox_a[2], bbox_b[2])
    y2 = min(bbox_a[3], bbox_b[3])

    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, bbox_a[2] - bbox_a[0]) * max(0.0, bbox_a[3] - bbox_a[1])
    area_b = max(0.0, bbox_b[2] - bbox_b[0]) * max(0.0, bbox_b[3] - bbox_b[1])
    union = area_a + area_b - inter

    if union <= 0:
        return 0.0
    return inter / union


def iou_batch(bboxes_a: np.ndarray, bboxes_b: np.ndarray) -> np.ndarray:
    """
    Compute pairwise IoU between two sets of bboxes.

    Parameters
    ----------
    bboxes_a : np.ndarray, shape (N, 4)
        Bounding boxes in (x1, y1, x2, y2) format.
    bboxes_b : np.ndarray, shape (M, 4)
        Bounding boxes in (x1, y1, x2, y2) format.

    Returns
    -------
    np.ndarray, shape (N, M)
        Pairwise IoU matrix.
    """
    bboxes_a = np.asarray(bboxes_a, dtype=np.float64)
    bboxes_b = np.asarray(bboxes_b, dtype=np.float64)

    if bboxes_a.ndim == 1:
        bboxes_a = bboxes_a[np.newaxis, :]
    if bboxes_b.ndim == 1:
        bboxes_b = bboxes_b[np.newaxis, :]

    N = bboxes_a.shape[0]
    M = bboxes_b.shape[0]

    # Intersection
    x1 = np.maximum(bboxes_a[:, 0:1], bboxes_b[:, 0:1].T)  # (N, M)
    y1 = np.maximum(bboxes_a[:, 1:2], bboxes_b[:, 1:2].T)
    x2 = np.minimum(bboxes_a[:, 2:3], bboxes_b[:, 2:3].T)
    y2 = np.minimum(bboxes_a[:, 3:4], bboxes_b[:, 3:4].T)

    inter = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)

    area_a = ((bboxes_a[:, 2] - bboxes_a[:, 0]) *
              (bboxes_a[:, 3] - bboxes_a[:, 1]))[:, np.newaxis]  # (N, 1)
    area_b = ((bboxes_b[:, 2] - bboxes_b[:, 0]) *
              (bboxes_b[:, 3] - bboxes_b[:, 1]))[np.newaxis, :]  # (1, M)

    union = area_a + area_b - inter
    iou = np.where(union > 0, inter / union, 0.0)
    return iou
