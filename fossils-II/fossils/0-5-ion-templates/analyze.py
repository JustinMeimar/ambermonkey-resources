#!/usr/bin/env python3
"""Export each launch's templates, compilations and profile relations, the
second launch's profiles also related to the first launch's templates, and
count templates per function in each launch and across both."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record

templates = record.capture.load(record.ANALYZERS[-1])


def traces(directory, n):
    return [str(p) for p in sorted(record.launch_directory(directory, n).glob('trace*.moz_log'))]


def per_function(path):
    """Distinct templates per function, as a distribution, and the set of
    template keys per function."""
    functions = json.loads(path.read_text())
    keys = {f: set(ts) for f, ts in functions.items()}
    return Counter(len(ts) for ts in keys.values()), keys


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    directory = Path(report['directory'])
    out = directory / 'analysis'
    checks = {}
    # One launch at a time, so that only one launch's records are held.
    checks['launch-1'] = templates.export(traces(directory, 1), None, str(out / 'launch-1'))
    checks['launch-2'] = templates.export(traces(directory, 2), traces(directory, 1),
                                          str(out / 'launch-2'))
    dist1, keys1 = per_function(out / 'launch-1' / 'templates.json')
    dist2, keys2 = per_function(out / 'launch-2' / 'templates.json')
    shared = keys1.keys() & keys2.keys()
    print(json.dumps({
        'output': str(out),
        'checks': checks,
        'templates_per_function': {'launch-1': dict(sorted(dist1.items())),
                                   'launch-2': dict(sorted(dist2.items()))},
        'functions': {'launch-1': len(keys1), 'launch-2': len(keys2), 'both': len(shared)},
        'templates_of_shared_functions': {
            'launch-1': sum(len(keys1[f]) for f in shared),
            'launch-2': sum(len(keys2[f]) for f in shared),
            'both': sum(len(keys1[f] & keys2[f]) for f in shared),
        },
        'shared_functions_with_equal_template_sets': sum(keys1[f] == keys2[f] for f in shared),
    }, indent=2))


if __name__ == '__main__':
    main()
