#!/usr/bin/env python3
"""Score context descriptors: record templates in some runs and infer in another,
or record and infer online within one browsing session."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record

# Recording runs and the inference run, by launch number.
EXPERIMENTS = {'record 1, infer 2': ([1], 2), 'record 1 and 2, infer 3': ([1, 2], 3)}
# A predictors.py beside this script replaces the default predictors; it can
# extend them by calling ion_context_predictors.register from its own register.
PREDICTORS = Path(__file__).resolve().parent / 'predictors.py'


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    directory = Path(report['directory'])
    context = record.capture.load(record.ANALYZERS[-1])
    predictors = context.load_predictors(PREDICTORS if PREDICTORS.exists() else None)
    runs = {n: context.Run(sorted(record.launch_directory(directory, n).glob('trace*.moz_log')))
            for n in range(1, record.launches(report['variant']) + 1)}
    if report['variant'] in record.BROWSE:
        print(json.dumps({'online': context.evaluate_online(runs[1], predictors)}, indent=2))
        return
    print(json.dumps({name: context.evaluate([runs[n] for n in recorded], runs[inferred], predictors)
                      for name, (recorded, inferred) in EXPERIMENTS.items()}, indent=2))


if __name__ == '__main__':
    main()
