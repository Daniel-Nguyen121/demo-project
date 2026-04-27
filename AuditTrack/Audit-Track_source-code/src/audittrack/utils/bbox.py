"""Bounding box format conversion utilities."""

import numpy as np
from typing import Tuple, Union


def tlwh_to_tlbr(tlwh: Union[np.ndarray, Tuple]) -> np.ndarray:
    """Convert (top-left x, top-left y, width, height) to (x1, y1, x2, y2)."""
    tlwh = np.asarray(tlwh, dtype=np.float64)
    tlbr = tlwh.copy()
    tlbr[..., 2] = tlwh[..., 0] + tlwh[..., 2]
    tlbr[..., 3] = tlwh[..., 1] + tlwh[..., 3]
    return tlbr


def tlbr_to_tlwh(tlbr: Union[np.ndarray, Tuple]) -> np.ndarray:
    """Convert (x1, y1, x2, y2) to (top-left x, top-left y, width, height)."""
    tlbr = np.asarray(tlbr, dtype=np.float64)
    tlwh = tlbr.copy()
    tlwh[..., 2] = tlbr[..., 2] - tlbr[..., 0]
    tlwh[..., 3] = tlbr[..., 3] - tlbr[..., 1]
    return tlwh


def tlwh_to_xyah(tlwh: Union[np.ndarray, Tuple]) -> np.ndarray:
    """Convert (top-left x, top-left y, width, height) to (center x, center y, aspect ratio, height)."""
    tlwh = np.asarray(tlwh, dtype=np.float64)
    xyah = np.empty_like(tlwh)
    xyah[..., 0] = tlwh[..., 0] + tlwh[..., 2] / 2.0
    xyah[..., 1] = tlwh[..., 1] + tlwh[..., 3] / 2.0
    xyah[..., 2] = tlwh[..., 2] / np.maximum(tlwh[..., 3], 1e-6)
    xyah[..., 3] = tlwh[..., 3]
    return xyah


def xyah_to_tlwh(xyah: Union[np.ndarray, Tuple]) -> np.ndarray:
    """Convert (center x, center y, aspect ratio, height) to (top-left x, top-left y, width, height)."""
    xyah = np.asarray(xyah, dtype=np.float64)
    tlwh = np.empty_like(xyah)
    w = xyah[..., 2] * xyah[..., 3]
    tlwh[..., 0] = xyah[..., 0] - w / 2.0
    tlwh[..., 1] = xyah[..., 1] - xyah[..., 3] / 2.0
    tlwh[..., 2] = w
    tlwh[..., 3] = xyah[..., 3]
    return tlwh


def xyxy_to_xywh(xyxy: Union[np.ndarray, Tuple]) -> np.ndarray:
    """Convert (x1, y1, x2, y2) to (center x, center y, width, height)."""
    xyxy = np.asarray(xyxy, dtype=np.float64)
    xywh = np.empty_like(xyxy)
    xywh[..., 2] = xyxy[..., 2] - xyxy[..., 0]
    xywh[..., 3] = xyxy[..., 3] - xyxy[..., 1]
    xywh[..., 0] = xyxy[..., 0] + xywh[..., 2] / 2.0
    xywh[..., 1] = xyxy[..., 1] + xywh[..., 3] / 2.0
    return xywh


def xywh_to_xyxy(xywh: Union[np.ndarray, Tuple]) -> np.ndarray:
    """Convert (center x, center y, width, height) to (x1, y1, x2, y2)."""
    xywh = np.asarray(xywh, dtype=np.float64)
    xyxy = np.empty_like(xywh)
    xyxy[..., 0] = xywh[..., 0] - xywh[..., 2] / 2.0
    xyxy[..., 1] = xywh[..., 1] - xywh[..., 3] / 2.0
    xyxy[..., 2] = xywh[..., 0] + xywh[..., 2] / 2.0
    xyxy[..., 3] = xywh[..., 1] + xywh[..., 3] / 2.0
    return xyxy
