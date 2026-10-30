#!/usr/bin/env python3
"""Re-score a capture's raw launches with the current context analyzer."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    splits = record.score(record.capture.load(record.ANALYZERS[-1]), Path(report['directory']))
    metrics = {}
    for split, result in splits.items():
        metrics[f'{split} verdict'] = result['verdict']
        for row in result['first_sight']:
            metrics[f'{split} {row["descriptor"]} accuracy'] = row['all']['accuracy']
            metrics[f'{split} {row["descriptor"]} ambiguous accuracy'] = row['ambiguous']['accuracy']
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
