"""Shared data extraction and validation helpers for the Octane fossil.

Mirrors 7-2-ambermonkey-perf-s3/figures/common.py in shape, but the
per-workload metric is ``workload_scores`` (higher is better) rather than
``workloads_ms`` (lower is better), and there is no ``page_cycles`` field
because Octane runs directly in jsshell.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "figures"))


import os

import matplotlib as mpl
from figure_data import FigureData, Metric


def child(metric: Metric, key: str) -> Metric:
    if metric.children is None or key not in metric.children:
        raise ValueError(f"missing metric path component {key!r}")
    return metric.children[key]


def tag_at(metric: Metric, *path: str) -> str:
    for key in path:
        metric = child(metric, key)
    if metric.tag is None:
        raise ValueError(f"metric {'.'.join(path)!r} is not a tag")
    return metric.tag


def scalar_at(metric: Metric, *path: str) -> float:
    for key in path:
        metric = child(metric, key)
    if metric.scalar is None:
        raise ValueError(f"metric {'.'.join(path)!r} is not scalar")
    return metric.scalar.mean


def run_values(column: Metric, *path: str) -> list[float]:
    runs = child(column, "runs")
    if not runs.children:
        raise ValueError("analysis contains no runs")

    values = []
    for run_name in sorted(runs.children):
        metric = runs.children[run_name]
        for key in path:
            metric = child(metric, key)
        if metric.scalar is None:
            raise ValueError(
                f"run metric {run_name}.{'.'.join(path)} is not scalar"
            )
        values.append(metric.scalar.mean)
    return values


def validate_data(data: FigureData, baseline: str = "interp-only") -> None:
    variants = data.column_names
    if baseline not in data.columns:
        raise ValueError(
            f"missing baseline variant {baseline!r}; found {sorted(variants)}"
        )

    commits = set()
    workload_names = None
    for variant in variants:
        column = data.columns[variant]
        run_values(column, "score")
        commits.add(tag_at(column, "meta", "commit"))
        workloads = set(child(column, "workload_scores").children or {})
        if not workloads:
            raise ValueError(f"{variant}: no workload_scores present")
        if workload_names is None:
            workload_names = workloads
        elif workloads != workload_names:
            missing = workload_names - workloads
            extra = workloads - workload_names
            raise ValueError(
                f"{variant}: workload set differs from other variants "
                f"(missing={sorted(missing)}, extra={sorted(extra)})"
            )

    # Bundled experiments have no Git checkout, so all commits may be empty.
    # Still reject mixed revisions, including known and unknown provenance.
    if commits == {""}:
        print("warning: source commit unavailable in bundled experiment records",
              file=sys.stderr)
    if len(commits) != 1:
        message = f"records do not share one source commit: {commits}"
        if os.environ.get("FOSSIL_FORCE") == "1":
            print(f"warning: {message} (FOSSIL_FORCE=1)", file=sys.stderr)
        else:
            raise ValueError(message)


def save_png_and_pdf(fig, output_path: str) -> None:
    path = Path(output_path)
    with mpl.rc_context({"savefig.bbox": None}):
        fig.savefig(path.with_suffix(".png"), dpi=300)
        fig.savefig(path.with_suffix(".pdf"))
