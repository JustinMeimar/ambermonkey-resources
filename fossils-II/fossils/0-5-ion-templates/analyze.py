#!/usr/bin/env python3
"""Backend work of what each instance of the inference run installed, by how
the templates recorded for it relate to what it installed."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record

recurrence = record.capture.load(record.ANALYZERS[0])
replay = record.capture.load(record.ANALYZERS[-1])

# Recording runs and the inference run, by launch number.
EXPERIMENTS = {'record 1, infer 2': ([1], 2)}
# The inference run replayed on its own: templates installed earlier in the
# same runtime, process, or anywhere in the run.
ONLINE = ('runtime', 'process', 'run')


def launch(directory, n):
    records, _ = recurrence.read_traces(
        sorted(record.launch_directory(directory, n).glob('trace*.moz_log')))
    return [r for r in records if not r['system']]


def of_kind(records, self_hosted):
    return [r for r in records if bool(r['self_hosted']) == self_hosted]


def main():
    observation = json.load(sys.stdin)
    report = json.loads(observation['stdout'][-1])
    directory = Path(report['directory'])
    runs = {n: launch(directory, n) for n in range(1, record.LAUNCHES + 1)}
    out = {}
    for kind, self_hosted in (('guest', False), ('self_hosted', True)):
        out[kind] = {}
        for name, (recorded, inferred) in EXPERIMENTS.items():
            out[kind][name] = replay.analyze(
                of_kind(runs[inferred], self_hosted),
                [r for n in recorded for r in of_kind(runs[n], self_hosted)])
        _, inferred = EXPERIMENTS['record 1, infer 2']
        for scope in ONLINE:
            out[kind][f'online ({scope})'] = replay.analyze(
                of_kind(runs[inferred], self_hosted), scope=scope)
    inference = of_kind(runs[2], False)
    fingerprint = sum(r['described_us'] - r['ready_us'] for r in inference if r['ready_us'])
    cpu = sum(max(r['backend_cpu_us'], 0) for r in inference)
    out['fingerprint_overhead'] = fingerprint / cpu if cpu else 0
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
