# GTA_RESULT_INGESTION: Results-to-Paper Pipeline

**Document type:** Result ingestion and formatting specification
**Last updated:** 2026-04-21

**Fixes applied:**
- Edge model = YOLOv11-s (not -m)
- Failure taxonomy = 11 categories from XAI_MECHANISM
- Notation = w_iou / w_app / w_conf everywhere
- Server precision = FP16
- Server FPS = 90-120 on A100
- Calibration = 500 images

---

## 1. Overview

This document specifies how experimental results flow from raw outputs to the final paper. The pipeline is: **Experiment -> JSON -> Aggregation -> LaTeX Tables + Matplotlib Figures -> Paper.**

All intermediate representations are machine-readable JSON, enabling automated consistency checks and re-generation.

---

## 2. JSON Result Format

### 2.1 Per-Tracker Per-Dataset Result

Each tracker run produces one JSON file:

```json
{
  "tracker": "audittrack_full",
  "dataset": "mot17-test",
  "seed": 42,
  "timestamp": "2026-04-22T10:30:00Z",
  "config": {
    "detector": "yolov11m",
    "precision": "fp16",
    "appearance": true,
    "w_iou": 0.50,
    "w_app": 0.35,
    "w_conf": 0.15,
    "tau_high": 0.6,
    "tau_low": 0.1,
    "logging": "full"
  },
  "metrics": {
    "HOTA": 61.2,
    "DetA": 63.5,
    "AssA": 59.1,
    "MOTA": 76.8,
    "IDF1": 74.3,
    "IDSW": 1234,
    "FP": 5678,
    "FN": 12345,
    "Frag": 890,
    "FPS": 105
  },
  "per_sequence": {
    "MOT17-01": {
      "HOTA": 58.3,
      "DetA": 60.1,
      "AssA": 56.6,
      "MOTA": 73.2,
      "IDF1": 71.0,
      "IDSW": 45,
      "FP": 234,
      "FN": 567,
      "Frag": 32
    }
  }
}
```

**File naming convention:**
```
results/<tracker>/<dataset>_seed<S>/results.json
```

### 2.2 XAI Evaluation Result

```json
{
  "method": "audittrack_cost_decomposition",
  "dataset": "mot17-train",
  "timestamp": "2026-04-23T14:00:00Z",
  "metrics": {
    "ablation_rate": 0.67,
    "ablation_rate_by_margin": {
      "margin_0_0.1": 0.82,
      "margin_0.1_0.3": 0.61,
      "margin_0.3_plus": 0.43
    },
    "consistency_exact": 1.00,
    "consistency_perturbed": 0.96,
    "completeness": 0.74,
    "completeness_distribution": {
      "bin_0.33_0.40": 0.05,
      "bin_0.40_0.50": 0.21,
      "bin_0.50_0.60": 0.28,
      "bin_0.60_0.70": 0.22,
      "bin_0.70_0.80": 0.15,
      "bin_0.80_1.00": 0.09
    },
    "auroc": 0.71,
    "auprc": 0.34,
    "feature_importance": {
      "margin": 0.31,
      "dominant_fraction": 0.18,
      "iou_cost": 0.15,
      "appearance_cost": 0.12,
      "confidence_cost": 0.08,
      "is_stage2": 0.09,
      "track_age": 0.04,
      "detection_confidence": 0.03
    }
  }
}
```

### 2.3 Failure Analysis Result

```json
{
  "dataset": "mot17-train",
  "total_errors": 1847,
  "distribution": {
    "appearance_ambiguity": {"count": 312, "percent": 16.9},
    "track_crossing": {"count": 198, "percent": 10.7},
    "detector_noise": {"count": 87, "percent": 4.7},
    "threshold_mismatch": {"count": 65, "percent": 3.5},
    "detection_miss": {"count": 623, "percent": 33.7},
    "prolonged_occlusion": {"count": 189, "percent": 10.2},
    "scene_exit": {"count": 78, "percent": 4.2},
    "confidence_drop": {"count": 112, "percent": 6.1},
    "detector_hallucination": {"count": 98, "percent": 5.3},
    "double_detection": {"count": 45, "percent": 2.4},
    "background_confusion": {"count": 40, "percent": 2.2}
  },
  "per_sequence": {
    "MOT17-02": {
      "total_errors": 287,
      "distribution": { "...": "..." }
    }
  },
  "cause_prediction_auc": 0.68,
  "density_correlation": {
    "pearson_r": 0.72,
    "spearman_rho": 0.68,
    "p_value": 0.003
  }
}
```

### 2.4 Benchmark Result

```json
{
  "config": "edge_standard",
  "device": "orin_nano_15w",
  "detector": "yolov11s_int8",
  "dataset": "mot17-02",
  "warmup_frames": 100,
  "timed_frames": 1000,
  "num_runs": 3,
  "fps": {
    "mean": 31.2,
    "std": 0.8,
    "p50": 32.1,
    "p95": 27.3,
    "p99": 24.8,
    "min": 22.1,
    "max": 34.5
  },
  "latency_ms": {
    "detection": {"mean": 22.3, "std": 1.2},
    "kf_predict": {"mean": 0.05, "std": 0.01},
    "cost_matrix": {"mean": 0.8, "std": 0.2},
    "hungarian": {"mean": 0.3, "std": 0.1},
    "kf_update": {"mean": 0.04, "std": 0.01},
    "logging": {"mean": 0.7, "std": 0.1},
    "other": {"mean": 0.5, "std": 0.1},
    "total": {"mean": 24.7, "std": 1.3}
  },
  "memory_mb": {
    "gpu_peak": 1842,
    "rss_peak": 2345
  },
  "power_w": {
    "mean": 12.3,
    "peak": 14.8
  },
  "thermal": {
    "gpu_temp_start_c": 42,
    "gpu_temp_end_c": 68,
    "throttle_events": 0,
    "fps_at_1min": 32.5,
    "fps_at_5min": 31.8,
    "fps_at_10min": 30.9
  }
}
```

---

## 3. Aggregation Scripts

### 3.1 Mean/Std/CI Computation

```python
# scripts/aggregate_results.py
import json
import glob
import numpy as np
from scipy import stats

def aggregate_tracking_results(results_dir):
    """Aggregate tracking results across seeds."""
    aggregated = {}

    for tracker_dir in glob.glob(f"{results_dir}/*/"):
        tracker = tracker_dir.split('/')[-2]
        aggregated[tracker] = {}

        for dataset_dir in glob.glob(f"{tracker_dir}/*_seed*/"):
            result_file = f"{dataset_dir}/results.json"
            with open(result_file) as f:
                result = json.load(f)

            dataset = result['dataset']
            if dataset not in aggregated[tracker]:
                aggregated[tracker][dataset] = {'seeds': []}
            aggregated[tracker][dataset]['seeds'].append(result['metrics'])

        # Compute mean, std, CI for each dataset
        for dataset in aggregated[tracker]:
            seeds = aggregated[tracker][dataset]['seeds']
            metrics = {}
            for metric in seeds[0].keys():
                values = [s[metric] for s in seeds]
                metrics[metric] = {
                    'mean': np.mean(values),
                    'std': np.std(values, ddof=1),
                    'ci95_low': np.mean(values) - 1.96 * np.std(values, ddof=1) / np.sqrt(len(values)),
                    'ci95_high': np.mean(values) + 1.96 * np.std(values, ddof=1) / np.sqrt(len(values)),
                    'values': values
                }
            aggregated[tracker][dataset]['aggregated'] = metrics

    return aggregated

def save_aggregated(aggregated, output_path):
    """Save aggregated results to JSON."""
    # Convert numpy types to Python types for JSON serialization
    def convert(obj):
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.integer):
            return int(obj)
        return obj

    with open(output_path, 'w') as f:
        json.dump(aggregated, f, indent=2, default=convert)
```

### 3.2 Statistical Tests

```python
# scripts/statistical_tests.py
from scipy.stats import wilcoxon, ttest_rel
import numpy as np

def compare_trackers(tracker_a_results, tracker_b_results, metric='HOTA'):
    """
    Compare two trackers using paired t-test across seeds.
    Returns p-value and effect size (Cohen's d).
    """
    a_values = [r[metric] for r in tracker_a_results]
    b_values = [r[metric] for r in tracker_b_results]

    t_stat, p_value = ttest_rel(a_values, b_values)
    diff = np.array(a_values) - np.array(b_values)
    cohens_d = np.mean(diff) / np.std(diff, ddof=1) if np.std(diff) > 0 else 0

    return {
        'tracker_a_mean': np.mean(a_values),
        'tracker_b_mean': np.mean(b_values),
        'diff_mean': np.mean(diff),
        'diff_std': np.std(diff, ddof=1),
        't_statistic': t_stat,
        'p_value': p_value,
        'cohens_d': cohens_d,
        'significant_at_005': p_value < 0.05
    }
```

---

## 4. Table Generation (JSON -> LaTeX)

### 4.1 Table Generator

```python
# scripts/generate_latex_tables.py
import json

def generate_table1(aggregated_json_path, output_tex_path):
    """Generate Table 1: Tracking Performance Comparison."""
    with open(aggregated_json_path) as f:
        data = json.load(f)

    trackers = ['audittrack_full', 'audittrack_edge', 'bytetrack', 'ocsort', 'botsort']
    tracker_labels = ['AuditTrack-Full', 'AuditTrack-Edge', 'ByteTrack', 'OC-SORT', 'BoT-SORT']
    datasets = ['mot17-test', 'mot20-test', 'dancetrack-test', 'bdd100k-val']
    metrics = ['HOTA', 'DetA', 'AssA', 'MOTA', 'IDF1', 'IDSW', 'FPS']

    lines = []
    lines.append(r'\begin{table*}[t]')
    lines.append(r'\centering')
    lines.append(r'\caption{Tracking performance on four benchmarks. All server-variant trackers use the same YOLOv11-m FP16 detector. AuditTrack-Edge uses YOLOv11-s INT8. Best in \textbf{bold}, second \underline{underlined}. Mean $\pm$ std over 3 seeds.}')
    lines.append(r'\label{tab:tracking_performance}')
    lines.append(r'\resizebox{\textwidth}{!}{%')

    # Generate column spec
    col_spec = 'l|' + '|'.join(['ccccccc'] * len(datasets))
    lines.append(r'\begin{tabular}{' + col_spec + '}')
    lines.append(r'\toprule')

    # Dataset header
    header = r'\textbf{Tracker}'
    for ds in datasets:
        ds_label = ds.replace('-', ' ').replace('test', '').replace('val', '').strip()
        header += f' & \\multicolumn{{7}}{{c|}}{{\\textbf{{{ds_label}}}}}'
    lines.append(header + r' \\')

    # Metric sub-header
    sub_header = ''
    for ds in datasets:
        for m in metrics:
            arrow = r'$\downarrow$' if m == 'IDSW' else r'$\uparrow$'
            sub_header += f' & {m}{arrow}'
    lines.append(sub_header + r' \\')
    lines.append(r'\midrule')

    # Data rows
    for tracker, label in zip(trackers, tracker_labels):
        row = label
        for ds in datasets:
            agg = data[tracker][ds]['aggregated']
            for m in metrics:
                mean = agg[m]['mean']
                std = agg[m]['std']
                if m == 'IDSW':
                    row += f' & {int(mean)}$\\pm${int(std)}'
                elif m == 'FPS':
                    row += f' & {int(mean)}'
                else:
                    row += f' & {mean:.1f}$\\pm${std:.1f}'
        lines.append(row + r' \\')

    lines.append(r'\bottomrule')
    lines.append(r'\end{tabular}%')
    lines.append(r'}')
    lines.append(r'\end{table*}')

    with open(output_tex_path, 'w') as f:
        f.write('\n'.join(lines))

    # Also identify bold/underline (best/second-best per column)
    # Post-processing step: find max per column and format

def generate_table2(xai_json_path, output_tex_path):
    """Generate Table 2: XAI Evaluation."""
    with open(xai_json_path) as f:
        data = json.load(f)

    lines = []
    lines.append(r'\begin{table}[t]')
    lines.append(r'\centering')
    lines.append(r'\caption{Faithfulness evaluation of explanation methods on MOT17-train. AR = Ablation Rate, EC = Explanation Consistency, CP = Completeness, AUROC = failure prediction.}')
    lines.append(r'\label{tab:xai_eval}')
    lines.append(r'\begin{tabular}{lcccc}')
    lines.append(r'\toprule')
    lines.append(r'\textbf{Method} & AR$\uparrow$ & EC$\uparrow$ & CP$\uparrow$ & AUROC$\uparrow$ \\')
    lines.append(r'\midrule')

    for method_data in data['methods']:
        name = method_data['name']
        ar = format_metric(method_data.get('AR'))
        ec = format_metric(method_data.get('EC'))
        cp = format_metric(method_data.get('CP'))
        auroc = format_metric(method_data.get('AUROC'))
        lines.append(f'{name} & {ar} & {ec} & {cp} & {auroc} \\\\')

    lines.append(r'\bottomrule')
    lines.append(r'\end{tabular}')
    lines.append(r'\end{table}')

    with open(output_tex_path, 'w') as f:
        f.write('\n'.join(lines))

def format_metric(value):
    if value is None:
        return '--'
    return f'{value:.2f}'
```

### 4.2 Usage

```bash
# Generate all tables from JSON results
python scripts/generate_latex_tables.py \
  --tracking tables/table1_tracking_performance.json \
  --xai tables/table2_xai_comparison.json \
  --failure tables/table3_failure_distribution.json \
  --deployment tables/table4_deployment.json \
  --ablation tables/table5_ablations.json \
  --output_dir paper/tables/
```

---

## 5. Figure Generation (JSON -> matplotlib -> PDF)

### 5.1 Figure Generator

```python
# scripts/generate_figures.py
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import json

# Style configuration (consistent across all figures)
plt.rcParams.update({
    'font.size': 10,
    'font.family': 'serif',
    'axes.labelsize': 11,
    'axes.titlesize': 12,
    'legend.fontsize': 9,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.05,
})

# Color palette (colorblind-friendly)
COLORS = {
    'audittrack_full': '#4C72B0',
    'audittrack_edge': '#DD8452',
    'bytetrack': '#55A868',
    'ocsort': '#C44E52',
    'botsort': '#8172B3',
    'iou': '#4C72B0',
    'appearance': '#55A868',
    'confidence': '#C44E52',
}

def generate_all_figures(results_dir, output_dir):
    # Figure 3: Failure attribution
    generate_failure_figure(
        f"{results_dir}/failure_analysis/classified_errors.csv",
        f"{output_dir}/fig3_failure_attribution.pdf"
    )
    # Figure 4: Deployment
    generate_deployment_figure(
        f"{results_dir}/tables/table4_deployment.json",
        f"{output_dir}/fig4_deployment.pdf"
    )
    # Figure 5: Ablations
    generate_ablation_figure(
        f"{results_dir}/tables/table5_ablations.json",
        f"{output_dir}/fig5_ablations.pdf"
    )
```

### 5.2 Usage

```bash
# Generate all figures from JSON results
python scripts/generate_figures.py \
  --results_dir results/ \
  --output_dir paper/figures/
```

---

## 6. Placeholder Replacement Protocol

### 6.1 Placeholder Format

All paper text uses the following placeholder format:
```
[TBD:metric_name:tracker:dataset]
```

Examples:
```latex
AuditTrack-Full achieves [TBD:HOTA:audittrack_full:mot17-test] HOTA on MOT17-test.
The ablation rate is [TBD:AR:audittrack:mot17-train].
Edge deployment achieves [TBD:FPS:edge_standard:orin_nano] FPS on Jetson Orin Nano.
```

### 6.2 Replacement Script

```python
# scripts/replace_placeholders.py
import re
import json

def replace_placeholders(tex_file, results_json, output_file):
    """Replace [TBD:...] placeholders with actual measured values."""
    with open(results_json) as f:
        results = json.load(f)

    with open(tex_file) as f:
        content = f.read()

    # Find all placeholders
    pattern = r'\[TBD:(\w+):(\w+):(\w+(?:-\w+)*)\]'
    matches = re.finditer(pattern, content)

    replacements = {}
    missing = []

    for match in matches:
        placeholder = match.group(0)
        metric = match.group(1)
        tracker = match.group(2)
        dataset = match.group(3)

        try:
            value = results[tracker][dataset]['aggregated'][metric]['mean']
            if metric == 'IDSW' or metric == 'FPS':
                formatted = str(int(value))
            else:
                formatted = f'{value:.1f}'
            replacements[placeholder] = formatted
        except (KeyError, TypeError):
            missing.append(placeholder)

    # Apply replacements
    for placeholder, value in replacements.items():
        content = content.replace(placeholder, value)

    # Report missing
    if missing:
        print(f"WARNING: {len(missing)} placeholders could not be resolved:")
        for m in missing:
            print(f"  {m}")

    with open(output_file, 'w') as f:
        f.write(content)

    return len(replacements), len(missing)
```

### 6.3 Usage

```bash
# Replace all placeholders in the paper
python scripts/replace_placeholders.py \
  --tex paper/main.tex \
  --results tables/aggregated_all.json \
  --output paper/main_filled.tex

# Check for remaining TBD markers
grep -n "TBD" paper/main_filled.tex
```

### 6.4 Verification

After replacement, run automated checks:

```python
# scripts/verify_paper.py
import re

def verify_paper(tex_file):
    with open(tex_file) as f:
        content = f.read()

    issues = []

    # Check for remaining TBDs
    tbds = re.findall(r'\[TBD[^\]]*\]', content)
    if tbds:
        issues.append(f"Found {len(tbds)} unresolved TBD placeholders")

    # Check that table values match JSON
    # (requires parsing LaTeX tables -- simplified here)

    # Check figure references
    fig_refs = re.findall(r'\\ref\{fig:(\w+)\}', content)
    fig_labels = re.findall(r'\\label\{fig:(\w+)\}', content)
    missing_figs = set(fig_refs) - set(fig_labels)
    if missing_figs:
        issues.append(f"Missing figure labels: {missing_figs}")

    # Check table references
    tab_refs = re.findall(r'\\ref\{tab:(\w+)\}', content)
    tab_labels = re.findall(r'\\label\{tab:(\w+)\}', content)
    missing_tabs = set(tab_refs) - set(tab_labels)
    if missing_tabs:
        issues.append(f"Missing table labels: {missing_tabs}")

    return issues
```

---

## 7. End-to-End Pipeline

```
experiments/
  +-- run_all.sh                  # Master script to run all 5 blocks
  |
  +-- results/                    # Raw outputs from experiments
  |   +-- audittrack_full/        # Per-tracker directories
  |   +-- audittrack_edge/
  |   +-- bytetrack/
  |   +-- ocsort/
  |   +-- botsort/
  |   +-- xai_eval/
  |   +-- failure_analysis/
  |   +-- benchmark/
  |   +-- ablations/
  |
  +-- tables/                     # Aggregated JSON (intermediate)
  |   +-- table1_tracking_performance.json
  |   +-- table2_xai_comparison.json
  |   +-- table3_failure_distribution.json
  |   +-- table4_deployment.json
  |   +-- table5_ablations.json
  |   +-- aggregated_all.json     # Combined for placeholder replacement
  |
  +-- scripts/                    # Processing scripts
  |   +-- aggregate_results.py
  |   +-- generate_latex_tables.py
  |   +-- generate_figures.py
  |   +-- replace_placeholders.py
  |   +-- verify_paper.py
  |
  +-- paper/                      # Final paper artifacts
      +-- tables/                 # LaTeX table files (.tex)
      +-- figures/                # PDF/PNG figure files
      +-- main.tex                # Paper with placeholders
      +-- main_filled.tex         # Paper with measured values
```

### 7.1 Master Pipeline Script

```bash
#!/bin/bash
# scripts/run_pipeline.sh
# Run the complete results-to-paper pipeline

set -e

echo "=== Step 1: Aggregate raw results ==="
python scripts/aggregate_results.py \
  --results_dir results/ \
  --output tables/aggregated_all.json

echo "=== Step 2: Generate LaTeX tables ==="
python scripts/generate_latex_tables.py \
  --input tables/aggregated_all.json \
  --output_dir paper/tables/

echo "=== Step 3: Generate figures ==="
python scripts/generate_figures.py \
  --results_dir results/ \
  --output_dir paper/figures/

echo "=== Step 4: Replace placeholders ==="
python scripts/replace_placeholders.py \
  --tex paper/main.tex \
  --results tables/aggregated_all.json \
  --output paper/main_filled.tex

echo "=== Step 5: Verify paper ==="
python scripts/verify_paper.py \
  --tex paper/main_filled.tex

echo "=== Done ==="
echo "Check paper/main_filled.tex for the final paper."
```

### 7.2 Incremental Updates

When a single experiment is re-run (e.g., one tracker on one dataset):
1. Replace the corresponding `results.json` file
2. Re-run `aggregate_results.py` (fast, reads all JSONs)
3. Re-run `generate_latex_tables.py` (regenerates affected table)
4. Re-run `replace_placeholders.py` (updates affected numbers in paper)

The JSON intermediate layer ensures that updating one result does not require re-running unrelated experiments.

---

## 8. Consistency Checks

### 8.1 Automated Checks

```python
# scripts/consistency_checks.py

def check_detector_consistency(results):
    """All server trackers should use same detection counts."""
    for dataset in ['mot17-test', 'mot20-test']:
        det_counts = {}
        for tracker in ['audittrack_full', 'bytetrack', 'ocsort', 'botsort']:
            det_counts[tracker] = results[tracker][dataset].get('num_detections')
        if len(set(det_counts.values())) > 1:
            print(f"WARNING: Inconsistent detection counts on {dataset}: {det_counts}")

def check_fps_consistency(results):
    """FPS should not vary across seeds for same tracker+dataset (tracker is deterministic)."""
    for tracker in results:
        for dataset in results[tracker]:
            fps_values = [s['FPS'] for s in results[tracker][dataset]['seeds']]
            if max(fps_values) - min(fps_values) > 5:
                print(f"WARNING: Large FPS variance for {tracker}/{dataset}: {fps_values}")

def check_logging_invariance(ablation_results):
    """Logging level should not affect HOTA (only FPS)."""
    for level in ['full', 'compact', 'off']:
        hota = ablation_results['logging'][level]['HOTA']
    if max_hota - min_hota > 0.01:
        print(f"WARNING: Logging level affects HOTA: {ablation_results['logging']}")

def check_edge_vs_server(results):
    """Edge variant HOTA should be within 3 points of server."""
    for dataset in ['mot17-test', 'mot20-test']:
        server_hota = results['audittrack_full'][dataset]['aggregated']['HOTA']['mean']
        edge_hota = results['audittrack_edge'][dataset]['aggregated']['HOTA']['mean']
        drop = server_hota - edge_hota
        if drop > 3.0:
            print(f"WARNING: Large edge HOTA drop on {dataset}: {drop:.1f} points")
```

### 8.2 Manual Checklist

Before paper submission, verify:

- [ ] All [TBD] placeholders replaced with measured values
- [ ] Table values match JSON source files
- [ ] Figure data matches JSON source files
- [ ] Bold/underline in tables correctly mark best/second-best
- [ ] FPS numbers match claimed ranges in abstract/introduction
- [ ] Edge model correctly identified as YOLOv11-s (not -m) throughout
- [ ] Failure taxonomy consistently uses 11 categories throughout
- [ ] Cost weight notation is w_iou / w_app / w_conf throughout
- [ ] Server precision stated as FP16 throughout
- [ ] Calibration stated as 500 images throughout
- [ ] All seeds (42, 123, 456) have results for all experiments
- [ ] Statistical tests (p-values) included where comparisons are made

---

*End of result ingestion specification.*
