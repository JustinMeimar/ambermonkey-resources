#!/usr/bin/env python3
"""Speedometer 3 score, total and per-workload totals of one launch."""
import json
import sys


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    with open(report['results']) as results:
        suite = next(s for s in json.load(results)['suites'] if s['name'] == 'speedometer3')
    subtests = {t['name']: t['value'] for t in suite['subtests']}
    print(json.dumps({
        'score': subtests['score'],
        'total_ms': subtests['total'],
        'workloads_ms': {name.removesuffix('/total'): value
                         for name, value in subtests.items() if name.endswith('/total')},
    }))


if __name__ == '__main__':
    main()
