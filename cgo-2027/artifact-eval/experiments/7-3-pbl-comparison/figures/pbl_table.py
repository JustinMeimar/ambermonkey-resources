#!/usr/bin/env python3
"""Emit Octane scores and speedups over each shell's interpreter, with AmberMonkey over PBL."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "figures"))
from figure_runtime import use_project_python

use_project_python()


import json
import statistics

from figure_data import parse_data, table_json

from common import run_values, validate_data  # noqa: E402


# Each variant is normalized to the interpreter of the binary it runs on.
BASELINE = {
    "interp-only": "interp-only",
    "pbl-interp-only": "pbl-interp-only",
    "pbl": "pbl-interp-only",
    "aot-corpus": "interp-only",
}

data = parse_data(json.load(sys.stdin))
validate_data(data)
scores = {v: run_values(data.columns[v], "score") for v in BASELINE}
mean = {v: statistics.fmean(s) for v, s in scores.items()}

columns = [
    {"key": "variant", "label": "Variant", "align": "left", "format": "str"},
    {"key": "score", "label": "Score", "align": "right", "format": "float"},
    {"key": "score_stdev", "label": "Score stdev", "align": "right", "format": "float"},
    {"key": "speedup", "label": "Speedup vs same-binary interpreter", "align": "right", "format": "float"},
]
rows = [
    [
        v,
        round(mean[v], 3),
        round(statistics.stdev(scores[v]) if len(scores[v]) > 1 else 0.0, 3),
        round(mean[v] / mean[base], 4),
    ]
    for v, base in BASELINE.items()
]

payload = json.loads(table_json(columns=columns, rows=rows))
payload["am_over_pbl"] = round(mean["aot-corpus"] / mean["pbl"], 4)
payload["pbl_interp_over_am_interp"] = round(mean["pbl-interp-only"] / mean["interp-only"], 4)
payload["source_fossil"] = Path(__file__).resolve().parents[1].name
payload["workload"] = "octane2"
payload["runs_per_variant"] = min(len(s) for s in scores.values())
(Path(sys.argv[1]) / "perf.json").write_text(
    json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
)
