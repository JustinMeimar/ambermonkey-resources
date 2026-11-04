#!/usr/bin/env python3
"""Simulate the template cache over each launch: launch 2 with an empty cache
and with launch 1's templates cached, and launch 1 with an empty cache."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record

savings = record.capture.load(record.ANALYZERS[-1])


def traces(directory, n):
    return [str(p) for p in sorted(record.launch_directory(directory, n).glob('trace*.moz_log'))]


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    directory = Path(report['directory'])
    out = directory / 'analysis'
    out.mkdir(exist_ok=True)
    summary = {'output': str(out)}
    # One launch at a time, so that only one profile is held.
    for launch, recorded in ((1, None), (2, traces(directory, 1))):
        profile = record.launch_directory(directory, launch) / 'profile.json'
        result = savings.run(traces(directory, launch), str(profile), recorded)
        (out / f'launch-{launch}.json').write_text(json.dumps(result, indent=1) + '\n')
        summary[f'launch-{launch}'] = {
            **{k: v for k, v in result.items() if k not in ('run', 'measured')},
            **{f'{scope} {point} {pool}': result[scope][point][pool]['implied']
               for scope in ('run', 'measured') if scope in result
               for point in savings.DECISION_POINTS
               for pool in ('online', 'recorded') if pool in result[scope][point]},
        }
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
