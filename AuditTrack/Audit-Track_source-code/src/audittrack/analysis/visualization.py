"""
Visualization utilities for AuditTrack analysis.

Provides plotting functions for:
  - Failure profile bar charts
  - Decision margin distributions
  - Cost component heatmaps
  - Dominant factor pie charts
"""

from typing import List, Dict, Optional
from pathlib import Path

import numpy as np

from ..core.schemas import DecisionTrace, CostDecomposition, FailureRecord


def plot_dominant_distribution(
    traces: List[DecisionTrace],
    output_path: str,
    title: str = "Dominant Component Distribution",
) -> None:
    """Pie chart of how often each component is dominant."""
    import matplotlib.pyplot as plt

    counts: Dict[str, int] = {}
    for trace in traces:
        for stage in trace.stages:
            for decomp in stage.matches:
                dom = decomp.dominant_component
                counts[dom] = counts.get(dom, 0) + 1

    if not counts:
        return

    labels = list(counts.keys())
    values = [counts[k] for k in labels]

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
    ax.set_title(title)
    fig.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_margin_histogram(
    traces: List[DecisionTrace],
    output_path: str,
    bins: int = 50,
    title: str = "Decision Margin Distribution",
) -> None:
    """Histogram of decision margins for matched pairs."""
    import matplotlib.pyplot as plt

    margins = []
    for trace in traces:
        for stage in trace.stages:
            for decomp in stage.matches:
                if decomp.margin < float("inf"):
                    margins.append(decomp.margin)

    if not margins:
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(margins, bins=bins, edgecolor="black", alpha=0.7)
    ax.axvline(x=0.1, color="red", linestyle="--", label="Ambiguity threshold (0.1)")
    ax.set_xlabel("Decision Margin")
    ax.set_ylabel("Count")
    ax.set_title(title)
    ax.legend()
    fig.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_failure_distribution(
    records: List[FailureRecord],
    output_path: str,
    title: str = "Failure Cause Distribution",
) -> None:
    """Bar chart of failure cause distribution."""
    import matplotlib.pyplot as plt

    counts: Dict[str, int] = {}
    for rec in records:
        counts[rec.cause] = counts.get(rec.cause, 0) + 1

    if not counts:
        return

    causes = sorted(counts.keys())
    values = [counts[c] for c in causes]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(causes, values, edgecolor="black", alpha=0.7)
    ax.set_xlabel("Failure Cause")
    ax.set_ylabel("Count")
    ax.set_title(title)
    ax.set_xticklabels(causes, rotation=45, ha="right")
    fig.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_cost_heatmap(
    cost_matrix: np.ndarray,
    track_ids: List[int],
    detection_indices: List[int],
    output_path: str,
    title: str = "Cost Matrix Heatmap",
) -> None:
    """Heatmap of the cost matrix."""
    import matplotlib.pyplot as plt
    import seaborn as sns

    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(
        cost_matrix,
        xticklabels=detection_indices,
        yticklabels=track_ids,
        annot=cost_matrix.shape[0] * cost_matrix.shape[1] < 100,
        fmt=".2f" if cost_matrix.shape[0] * cost_matrix.shape[1] < 100 else "",
        cmap="YlOrRd",
        ax=ax,
    )
    ax.set_xlabel("Detection Index")
    ax.set_ylabel("Track ID")
    ax.set_title(title)
    fig.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
