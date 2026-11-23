#!/usr/bin/env python3
"""Octane score and per-benchmark scores of one run, and for a counted run,
the counts of its region sites, versions and exits per benchmark."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
from ic_regions import regions, regions_by_signal


def score(log):
    lines = Path(log).read_text().splitlines()
    return int(lines[-1].rsplit(':', 1)[1])


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    benchmarks = {name: score(log) for name, log in report['logs'].items()}
    metrics = {
        'score': math.exp(sum(map(math.log, benchmarks.values())) / len(benchmarks)),
        'benchmarks': benchmarks,
    }
    if 'stats' in report:
        metrics['regions'] = {name: regions(Path(report['stats']) / name)
                              for name in benchmarks}
        metrics['signal'] = {name: regions_by_signal(Path(report['stats']) / name)
                             for name in benchmarks}
    print(json.dumps(metrics))


if __name__ == '__main__':
    main()
