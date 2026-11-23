#!/usr/bin/env python3
"""Speedometer 3 score, total and per-workload totals of one launch, and for a
counted launch, the counts of its region sites, versions and exits."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
from ic_regions import regions


def speedometer3(results):
    with open(results) as f:
        suite = next(s for s in json.load(f)['suites'] if s['name'] == 'speedometer3')
    subtests = {t['name']: t['value'] for t in suite['subtests']}
    return {
        'score': subtests['score'],
        'total_ms': subtests['total'],
        'workloads_ms': {name.removesuffix('/total'): value
                         for name, value in subtests.items() if name.endswith('/total')},
    }


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    metrics = speedometer3(report['results'])
    if 'stats' in report:
        metrics['regions'] = regions(report['stats'])
    print(json.dumps(metrics))


if __name__ == '__main__':
    main()
