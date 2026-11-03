#!/usr/bin/env python3
"""Score context descriptors, for guest and self-hosted scripts: record templates
in some runs and infer in another, or record and infer online within one
browsing session."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record

# Recording runs and the inference run, by launch number.
EXPERIMENTS = {'record 1, infer 2': ([1], 2)}
# A predictors.py beside this script replaces the default predictors; it can
# extend them by calling ion_context_predictors.register from its own register.
PREDICTORS = Path(__file__).resolve().parent / 'predictors.py'


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    directory = Path(report['directory'])
    context = record.capture.load(record.ANALYZERS[-1])
    predictors = context.load_predictors(PREDICTORS if PREDICTORS.exists() else None)

    def run(n, kind):
        return context.Run(sorted(record.launch_directory(directory, n).glob('trace*.moz_log')),
                           kind)

    # Guest and self-hosted scripts are scored separately, one kind at a
    # time, so that only one kind's runs are held at once.
    if report['variant'] in record.BROWSE:
        print(json.dumps({'online': {kind: context.evaluate_online(run(1, kind), predictors)
                                     for kind in context.KINDS_OF_SCRIPT}}, indent=2))
        return
    print(json.dumps({name: {kind: context.evaluate([run(n, kind) for n in recorded],
                                                    run(inferred, kind), predictors)
                             for kind in context.KINDS_OF_SCRIPT}
                      for name, (recorded, inferred) in EXPERIMENTS.items()}, indent=2))


if __name__ == '__main__':
    main()
